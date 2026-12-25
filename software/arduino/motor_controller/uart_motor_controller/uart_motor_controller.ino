// Receives wheel velocity commands from uart_bridge.py and holds each wheel at
// its target speed with feedforward + PI control on encoder feedback. Sends each wheel's
// running tick total back to the Pi for odometry.

#include <avr/interrupt.h>

enum Wheel { FL, RL, FR, RR, NUM_WHEELS };

const uint8_t PWM_PIN[NUM_WHEELS] = {5, 6, 11, 3};
const uint8_t DIR_PIN[NUM_WHEELS] = {8, 7, 12, 4};
// NOTE(claude): Forward levels come from the DRI0039 wiki table (M3 LOW, M4 HIGH, M2 HIGH, M1 LOW).
const uint8_t DIR_FORWARD[NUM_WHEELS] = {HIGH, LOW, HIGH, LOW};
const int8_t ENC_SIGN[NUM_WHEELS] = {-1, -1, 1, 1};

const uint8_t ENC_A_PIN[NUM_WHEELS] = {A0, A1, A2, A3};
const uint8_t ENC_B_PIN[NUM_WHEELS] = {A4, A5, 9, 10};

const long BAUD = 57600;
const uint8_t HEADER_0 = 0xAA;
const uint8_t HEADER_1 = 0x55;
const unsigned long CMD_TIMEOUT_MS = 500;
const unsigned long CONTROL_PERIOD_US = 20000;

const float TICKS_PER_REV = 1080.0;
const float WHEEL_DIAMETER_M = 0.062;
const float M_PER_TICK = PI * WHEEL_DIAMETER_M / TICKS_PER_REV;

const float MAX_SPEED = 0.45;  // measured top speed at 255 PWM
const float KP = 300.0;  // PWM counts per m/s of error. Tuned with feedback_controller_test (12/19/26).
const float KI = 200.0;  // PWM counts per m/s of error, per second. Tuned with feedback_controller_test (12/19/26).
const float I_LIMIT = 255.0;  // max PWM the integral term can add or remove
const float VEL_FILTER_ALPHA = 0.5;
const int PWM_MIN = 64;  // ~25%, below which the motors stall.
const float STOP_EPS = 0.01;

// Feedforward seeds the output; the PI terms correct what it gets wrong.
// Open-loop test on the current motors (12/19/26, kp = ki = 0): PWM sent -> wheel speed read.
// Top speed (255) measured at ~0.45 m/s.
const uint8_t FF_POINTS = 7;
const float FF_SPEED[FF_POINTS] = {0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.45};
const float FF_PWM[FF_POINTS] = {64, 91, 121, 146, 170, 231, 255};

volatile int16_t tickCount[NUM_WHEELS];
volatile uint8_t prevPortC;
int32_t totalTicks[NUM_WHEELS];

float leftTarget = 0;
float rightTarget = 0;
float measuredVel[NUM_WHEELS];
float integral[NUM_WHEELS];  // accumulated I term per wheel, in PWM counts
int8_t lastDir[NUM_WHEELS];
unsigned long lastCmdMs = 0;
unsigned long lastControlUs = 0;

// NOTE(claude): All four A channels share PCINT1, so the ISR reads ports directly to stay
// short; at full speed it fires tens of thousands of times a second.
ISR(PCINT1_vect) {
  uint8_t c = PINC;
  uint8_t rising = c & ~prevPortC & 0x0F;
  prevPortC = c;
  if (!rising) return;
  uint8_t b = PINB;
  if (rising & _BV(0)) tickCount[FL] += (c & _BV(4)) ? 1 : -1;
  if (rising & _BV(1)) tickCount[RL] += (c & _BV(5)) ? 1 : -1;
  if (rising & _BV(2)) tickCount[FR] += (b & _BV(1)) ? 1 : -1;
  if (rising & _BV(3)) tickCount[RR] += (b & _BV(2)) ? 1 : -1;
}

void setup() {
  for (uint8_t i = 0; i < NUM_WHEELS; i++) {
    pinMode(PWM_PIN[i], OUTPUT);
    pinMode(DIR_PIN[i], OUTPUT);
    analogWrite(PWM_PIN[i], 0);
    pinMode(ENC_A_PIN[i], INPUT_PULLUP);
    pinMode(ENC_B_PIN[i], INPUT_PULLUP);
  }

  Serial.begin(BAUD);

  prevPortC = PINC;
  PCMSK1 = 0x0F;
  PCIFR = _BV(PCIF1);
  PCICR |= _BV(PCIE1);

  lastControlUs = micros();
}

void loop() {
  readSerial();

  if (millis() - lastCmdMs > CMD_TIMEOUT_MS) {
    leftTarget = 0;
    rightTarget = 0;
  }

  unsigned long now = micros();
  unsigned long elapsed = now - lastControlUs;
  if (elapsed >= CONTROL_PERIOD_US) {
    lastControlUs = now;
    updateControl(elapsed * 1e-6);
    sendTickTotals();
  }
}

void readSerial() {
  static uint8_t buf[8];
  static uint8_t idx = 0;
  static uint8_t state = 0;

  while (Serial.available()) {
    uint8_t in = Serial.read();
    switch (state) {
      case 0:
        if (in == HEADER_0) state = 1;
        break;
      case 1:
        if (in == HEADER_1) { state = 2; idx = 0; }
        else if (in != HEADER_0) state = 0;
        break;
      case 2:
        buf[idx++] = in;
        if (idx == sizeof(buf)) state = 3;
        break;
      case 3: {
        if (checksum(buf, sizeof(buf)) == in) applyCommand(buf);
        state = 0;
        break;
      }
    }
  }
}

uint8_t checksum(const uint8_t *bytes, uint8_t size) {
  uint8_t sum = 0;
  for (uint8_t i = 0; i < size; i++) sum += bytes[i];
  return sum;
}

void sendTickTotals() {
  const uint8_t *payload = (const uint8_t *)totalTicks;
  Serial.write(HEADER_0);
  Serial.write(HEADER_1);
  Serial.write(payload, sizeof(totalTicks));
  Serial.write(checksum(payload, sizeof(totalTicks)));
}

void applyCommand(const uint8_t *buf) {
  float l, r;
  memcpy(&l, buf, 4);
  memcpy(&r, buf + 4, 4);
  if (isnan(l) || isnan(r) || isinf(l) || isinf(r)) return;

  // If either side is over the limit, scale both down by the same factor. Keeping the
  // left/right ratio keeps the turn radius, so the robot follows the commanded path
  // slower instead of clamping each side separately and turning wider (or not at all).
  float biggest = max(fabs(l), fabs(r));
  if (biggest > MAX_SPEED) {
    float scale = MAX_SPEED / biggest;
    l *= scale;
    r *= scale;
  }
  leftTarget = l;
  rightTarget = r;
  lastCmdMs = millis();
}

void updateControl(float dt) {
  int16_t ticks[NUM_WHEELS];
  noInterrupts();
  for (uint8_t i = 0; i < NUM_WHEELS; i++) {
    ticks[i] = tickCount[i];
    tickCount[i] = 0;
  }
  interrupts();

  for (uint8_t i = 0; i < NUM_WHEELS; i++) {
    int16_t forwardTicks = ENC_SIGN[i] * ticks[i];
    totalTicks[i] += forwardTicks;
    float raw = forwardTicks * M_PER_TICK / dt;
    measuredVel[i] += VEL_FILTER_ALPHA * (raw - measuredVel[i]);

    float target = (i == FL || i == RL) ? leftTarget : rightTarget;
    driveWheel(i, computePwm(i, target, measuredVel[i], dt));
  }
}

int computePwm(uint8_t i, float target, float measured, float dt) {
  if (fabs(target) < STOP_EPS) {
    integral[i] = 0;
    return 0;
  }

  int8_t dir = target > 0 ? 1 : -1;
  if (dir != lastDir[i]) {  // reversing: the old correction no longer applies
    integral[i] = 0;
    lastDir[i] = dir;
  }

  // Error in the commanded direction: positive means the wheel needs more power
  float err = dir * (target - measured);
  float u = feedforward(fabs(target)) + KP * err + integral[i];

  // Anti-windup: don't integrate while the output is pinned at a limit and the
  // error would only push it further past it
  bool pinnedHigh = u >= 255 && err > 0;
  bool pinnedLow = u <= PWM_MIN && err < 0;
  if (!pinnedHigh && !pinnedLow) {
    integral[i] = constrain(integral[i] + KI * err * dt, -I_LIMIT, I_LIMIT);
  }

  // NOTE(claude): Held at PWM_MIN or above in the commanded direction; anything lower only
  // hums, so commands slower than ~0.1 m/s run at the slowest speed the motors can manage.
  int mag = constrain((int)u, PWM_MIN, 255);
  return dir > 0 ? mag : -mag;
}

float feedforward(float speed) {
  if (speed <= FF_SPEED[0]) return FF_PWM[0];
  for (uint8_t i = 1; i < FF_POINTS; i++) {
    if (speed <= FF_SPEED[i]) {
      float t = (speed - FF_SPEED[i - 1]) / (FF_SPEED[i] - FF_SPEED[i - 1]);
      return FF_PWM[i - 1] + t * (FF_PWM[i] - FF_PWM[i - 1]);
    }
  }
  return 255;
}

void driveWheel(uint8_t i, int pwm) {
  bool forward = pwm >= 0;
  digitalWrite(DIR_PIN[i], forward ? DIR_FORWARD[i] : !DIR_FORWARD[i]);
  analogWrite(PWM_PIN[i], abs(pwm));
}
