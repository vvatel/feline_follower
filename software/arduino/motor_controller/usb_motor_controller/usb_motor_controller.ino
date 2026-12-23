#include <SoftwareSerial.h>

const int PWM_A = 5; // Right Wheels Power (0-255)
const int A_IN_2 = 6;
const int A_IN_1 = 7;
const int STBY = 8;
const int B_IN_1 = 10;
const int B_IN_2 = 9;
const int PWM_B = 11;


void setup() {
  // put your setup code here, to run once:
  pinMode(STBY, OUTPUT);
  pinMode(PWM_A, OUTPUT);
  pinMode(PWM_B, OUTPUT);
  pinMode(A_IN_1, OUTPUT);
  pinMode(B_IN_1, OUTPUT);
  pinMode(A_IN_2, OUTPUT);
  pinMode(B_IN_2, OUTPUT);

  digitalWrite(STBY, HIGH);

  Serial.begin(9600);
  Serial.println("Ready for duty, sir!");
}

void loop() {
  // put your main code here, to run repeatedly:
  while (Serial.available() >= 3) {
    if (Serial.peek() != 0xFF) {
      Serial.read();
      continue;
    }

    Serial.read();
    int8_t left = (int8_t)Serial.read();
    int8_t right = (int8_t)Serial.read();

    if (left >= 0) {
      digitalWrite(A_IN_1, HIGH);
      digitalWrite(A_IN_2, LOW);
    }
    else {
      digitalWrite(A_IN_1, LOW);
      digitalWrite(A_IN_2, HIGH);
    }

    if (right >= 0) {
      digitalWrite(B_IN_1, HIGH);
      digitalWrite(B_IN_2, LOW);
    }
    else {
      digitalWrite(B_IN_1, LOW);
      digitalWrite(B_IN_2, HIGH);
    }


    analogWrite(PWM_B, map(abs(left), 0, 100, 0, 255));
    analogWrite(PWM_A, map(abs(right), 0, 100, 0, 255));

    Serial.print("Received Left PWM: ");
    Serial.print(left);
    Serial.print(" Received Right PWM: ");
    Serial.println(right);
  }
}



void handleCommands() {
  // Read new commands from the Serial Monitor
  // 
  
}

