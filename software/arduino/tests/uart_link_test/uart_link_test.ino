const uint8_t MOTOR_PWM_PINS[] = {3, 5, 6, 11};

const long BAUD = 57600;
const uint8_t HEADER = 0xAA;
const uint8_t DATA_FRAME = 0x55;
const uint8_t HEARTBEAT_FRAME = 0x56;
const uint8_t PAYLOAD_SIZE = 8;
const uint8_t FRAME_SIZE = PAYLOAD_SIZE + 3;
const unsigned long HEARTBEAT_PERIOD_MS = 1000;

uint8_t received[FRAME_SIZE];
uint32_t heartbeatCount = 0;
unsigned long lastHeartbeatMs = 0;

void setup() {
  for (uint8_t pin : MOTOR_PWM_PINS) {
    pinMode(pin, OUTPUT);
    digitalWrite(pin, LOW);
  }
  Serial.begin(BAUD);
}

void loop() {
  while (Serial.available()) {
    memmove(received, received + 1, FRAME_SIZE - 1);
    received[FRAME_SIZE - 1] = Serial.read();
    if (isValidDataFrame()) replyInverted();
  }

  if (millis() - lastHeartbeatMs >= HEARTBEAT_PERIOD_MS) {
    lastHeartbeatMs = millis();
    sendHeartbeat();
  }
}

uint8_t checksum(const uint8_t *payload) {
  uint8_t sum = 0;
  for (uint8_t i = 0; i < PAYLOAD_SIZE; i++) sum += payload[i];
  return sum;
}

bool isValidDataFrame() {
  return received[0] == HEADER && received[1] == DATA_FRAME &&
         received[FRAME_SIZE - 1] == checksum(received + 2);
}

void replyInverted() {
  uint8_t payload[PAYLOAD_SIZE];
  for (uint8_t i = 0; i < PAYLOAD_SIZE; i++) payload[i] = ~received[i + 2];
  memset(received, 0, FRAME_SIZE);
  sendFrame(DATA_FRAME, payload);
}

void sendHeartbeat() {
  uint8_t payload[PAYLOAD_SIZE] = {0};
  memcpy(payload, &heartbeatCount, sizeof(heartbeatCount));
  heartbeatCount++;
  sendFrame(HEARTBEAT_FRAME, payload);
}

void sendFrame(uint8_t type, const uint8_t *payload) {
  Serial.write(HEADER);
  Serial.write(type);
  Serial.write(payload, PAYLOAD_SIZE);
  Serial.write(checksum(payload));
}
