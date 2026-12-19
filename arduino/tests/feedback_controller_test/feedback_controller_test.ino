// Feedback controller test (USB Serial Plotter version of uart_motor_controller).
//
// Same encoder reading and feedforward + PI control as uart_motor_controller.ino, but:
//   - commands are typed into the Serial Plotter's message box instead of the Pi's binary packets
//   - every control sample plots all four wheel velocities and both desired velocities
//   - L_pwm / R_pwm plot each side's average PWM as a fraction of full power (1.0 = 255),
//     so you can see when the controller is maxed out
//   - there is no command timeout: the last typed target is held until you change it
//   - an optional square wave on the desired velocity, for checking step response
//
// Usage (Tools > Serial Plotter at 115200 baud, line ending "New Line" or "Both NL & CR"):
//   0.3 0.3     -> left = 0.3 m/s, right = 0.3 m/s   (space or comma separated)
//   -0.2,0.2    -> spin in place
//   0 0  or  s  -> stop
//   kp 200      -> set the proportional gain (PWM counts per m/s of error)
//   ki 300      -> set the integral gain (PWM counts per m/s of error, per second)
//   a 0.1       -> square wave amplitude in m/s (0 = off)
//   f 0.5       -> square wave frequency in Hz
//   n 4         -> plot every Nth control sample (1 = every 20 ms sample)
//
// Square wave example: "0.3 0.3", "a 0.1", "f 0.5" -> desired speed alternates between
// 0.4 and 0.2, holding each for 1 s (one full 0.4/0.2 cycle every 2 s). The amplitude
// is applied to each side's speed magnitude, so reverse targets work too and the wave
// never flips a wheel's direction or exceeds MAX_SPEED. A stopped side stays stopped.
//
// The IDE 2 Serial Plotter always shows the last 50 points, so the visible window is
// 50 x n x 20 ms: n 1 = 1 s, n 4 = 4 s (default, two cycles at 0.5 Hz), n 10 = 10 s.
// The controller still runs every 20 ms; only plotting is thinned out, so larger n
// shows more time but less detail on each step.
//
// Only plot data is printed (no text), so nothing pollutes the graph. Invalid
// commands are silently ignored.
//
// Disconnect the Pi's wires from pins 0/1 first; they share the USB serial lines.

#include <avr/interrupt.h>
#include <stdlib.h>

enum Wheel { FL, RL, FR, RR, NUM_WHEELS };

// ---- Keep these in sync with uart_motor_controller.ino ----
const uint8_t PWM_PIN[NUM_WHEELS] = {5, 6, 11, 3};
const uint8_t DIR_PIN[NUM_WHEELS] = {8, 7, 12, 4};
const uint8_t DIR_FORWARD[NUM_WHEELS] = {HIGH, LOW, HIGH, LOW};
const int8_t ENC_SIGN[NUM_WHEELS] = {-1, -1, 1, 1};

const uint8_t ENC_A_PIN[NUM_WHEELS] = {A0, A1, A2, A3};
const uint8_t ENC_B_PIN[NUM_WHEELS] = {A4, A5, 9, 10};

const unsigned long CONTROL_PERIOD_US = 20000;

const float TICKS_PER_REV = 1080.0;
const float WHEEL_DIAMETER_M = 0.062;
const float M_PER_TICK = PI * WHEEL_DIAMETER_M / TICKS_PER_REV;

const float MAX_SPEED = 0.45;  // measured top speed at 255 PWM
float kp = 300.0;  // starts at uart_motor_controller's KP; change with "kp <value>"
float ki = 200.0;  // starts at uart_motor_controller's KI; change with "ki <value>"
const float I_LIMIT = 255.0;  // max PWM the integral term can add or remove
const float VEL_FILTER_ALPHA = 0.5;  // set to 1.0 to print unfiltered per-sample velocity
const int PWM_MIN = 64;
const float STOP_EPS = 0.01;

// Open-loop test on the current motors (12/19/26, kp = ki = 0): PWM sent -> wheel speed read.
// Top speed (255) measured at ~0.45 m/s.
const uint8_t FF_POINTS = 7;
const float FF_SPEED[FF_POINTS] = {0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.45};
const float FF_PWM[FF_POINTS] = {64, 91, 121, 146, 170, 231, 255};
// ------------------------------------------------------------

const long BAUD = 115200;  // USB only, so faster than the Pi link to keep up with plotting
uint8_t plotEvery = 4;     // plot every Nth control sample, set with "n <value>"

volatile int16_t tickCount[NUM_WHEELS];
volatile uint8_t prevPortC;

float leftBase = 0;     // speeds typed in, before the square wave
float rightBase = 0;
float amplitude = 0;    // m/s, set with "a <value>"
float frequency = 0.5;  // Hz, set with "f <value>"
unsigned long waveStartMs = 0;
float leftTarget = 0;   // what the controller actually tracks (base +/- amplitude)
float rightTarget = 0;
float measuredVel[NUM_WHEELS];
float integral[NUM_WHEELS];  // accumulated I term per wheel, in PWM counts
int8_t lastDir[NUM_WHEELS];
int lastPwm[NUM_WHEELS];  // last output per wheel, for plotting
unsigned long lastControlUs = 0;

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
  readCommands();

  unsigned long now = micros();
  unsigned long elapsed = now - lastControlUs;
  if (elapsed >= CONTROL_PERIOD_US) {
    lastControlUs = now;
    updateTargets();
    updateControl(elapsed * 1e-6);

    static uint8_t sinceLastPlot = 0;
    if (++sinceLastPlot >= plotEvery) {
      sinceLastPlot = 0;
      printSample();
    }
  }
}

// Collects characters until newline, then parses "left right" or "left,right"
void readCommands() {
  static char line[32];
  static uint8_t len = 0;

  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\r') continue;
    if (c != '\n') {
      if (len < sizeof(line) - 1) line[len++] = c;
      continue;
    }
    line[len] = '\0';
    len = 0;
    parseCommand(line);
  }
}

void parseCommand(char *line) {
  if (line[0] == 'k' || line[0] == 'K') {
    char gain = line[1] | 0x20;  // lowercase
    char *start = line + 2;
    char *end;
    float value = strtod(start, &end);
    if (end == start || value < 0) return;
    if (gain == 'p') kp = value;
    else if (gain == 'i') ki = value;
    return;
  }

  if (line[0] == 's' || line[0] == 'S') {
    setTargets(0, 0);
    return;
  }

  char cmd = line[0] | 0x20;  // lowercase
  if (cmd == 'n') {
    long n = strtol(line + 1, NULL, 10);
    if (n >= 1 && n <= 255) plotEvery = n;
    return;
  }

  if (cmd == 'a' || cmd == 'f') {
    char *start = line + 1;
    char *end;
    float value = strtod(start, &end);
    if (end == start || value < 0) return;
    if (cmd == 'a') amplitude = value;
    else frequency = value;
    waveStartMs = millis();  // restart the wave so it begins on its high half
    return;
  }

  char *end;
  float l = strtod(line, &end);
  if (end == line) return;

  char *p = end;
  while (*p == ' ' || *p == ',' || *p == '\t') p++;
  float r = strtod(p, &end);
  if (end == p) return;

  setTargets(l, r);
}

void setTargets(float l, float r) {
  // Same proportional scaling as applyCommand() in uart_motor_controller.ino
  float biggest = max(fabs(l), fabs(r));
  if (biggest > MAX_SPEED) {
    float scale = MAX_SPEED / biggest;
    l *= scale;
    r *= scale;
  }
  leftBase = l;
  rightBase = r;
  waveStartMs = millis();
}

// Square wave: +amplitude for the first half of each period, -amplitude for the second
void updateTargets() {
  float offset = 0;
  if (amplitude > 0 && frequency > 0) {
    float cycles = (millis() - waveStartMs) * 0.001 * frequency;
    offset = (cycles - floor(cycles) < 0.5) ? amplitude : -amplitude;
  }
  leftTarget = applyWave(leftBase, offset);
  rightTarget = applyWave(rightBase, offset);
}

float applyWave(float base, float offset) {
  if (fabs(base) < STOP_EPS) return 0;  // a stopped side stays stopped
  float mag = constrain(fabs(base) + offset, 0, MAX_SPEED);  // never flips direction
  return base > 0 ? mag : -mag;
}

void printSample() {
  Serial.print(F("FL:"));      Serial.print(measuredVel[FL], 3);
  Serial.print(F(" RL:"));     Serial.print(measuredVel[RL], 3);
  Serial.print(F(" FR:"));     Serial.print(measuredVel[FR], 3);
  Serial.print(F(" RR:"));     Serial.print(measuredVel[RR], 3);
  Serial.print(F(" L_des:"));  Serial.print(leftTarget, 3);
  Serial.print(F(" R_des:"));  Serial.print(rightTarget, 3);
  // 8 series total: the IDE 2 plotter only shows (and colors) the first 8 labels
  Serial.print(F(" L_pwm:"));  Serial.print((lastPwm[FL] + lastPwm[RL]) / 510.0, 3);
  Serial.print(F(" R_pwm:"));  Serial.println((lastPwm[FR] + lastPwm[RR]) / 510.0, 3);
}

// ---- Control code below matches uart_motor_controller.ino (except KP/KI -> kp/ki) ----

void updateControl(float dt) {
  int16_t ticks[NUM_WHEELS];
  noInterrupts();
  for (uint8_t i = 0; i < NUM_WHEELS; i++) {
    ticks[i] = tickCount[i];
    tickCount[i] = 0;
  }
  interrupts();

  for (uint8_t i = 0; i < NUM_WHEELS; i++) {
    float raw = ENC_SIGN[i] * ticks[i] * M_PER_TICK / dt;
    measuredVel[i] += VEL_FILTER_ALPHA * (raw - measuredVel[i]);

    float target = (i == FL || i == RL) ? leftTarget : rightTarget;
    lastPwm[i] = computePwm(i, target, measuredVel[i], dt);
    driveWheel(i, lastPwm[i]);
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
  float u = feedforward(fabs(target)) + kp * err + integral[i];

  // Anti-windup: don't integrate while the output is pinned at a limit and the
  // error would only push it further past it
  bool pinnedHigh = u >= 255 && err > 0;
  bool pinnedLow = u <= PWM_MIN && err < 0;
  if (!pinnedHigh && !pinnedLow) {
    integral[i] = constrain(integral[i] + ki * err * dt, -I_LIMIT, I_LIMIT);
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
