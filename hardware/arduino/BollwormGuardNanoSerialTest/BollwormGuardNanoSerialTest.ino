const unsigned long BAUD_RATE = 9600;
const int TIMER_TRIGGER_PIN = 2;
const unsigned long TIMER_PULSE_MS = 250;
String commandBuffer;

void blinkTestLed() {
  for (int i = 0; i < 3; i++) {
    digitalWrite(LED_BUILTIN, HIGH);
    delay(150);
    digitalWrite(LED_BUILTIN, LOW);
    delay(150);
  }
}

void setup() {
  pinMode(LED_BUILTIN, OUTPUT);
  digitalWrite(LED_BUILTIN, LOW);

  pinMode(TIMER_TRIGGER_PIN, INPUT);

  Serial.begin(BAUD_RATE);
  commandBuffer.reserve(32);
  Serial.println("BULLGUARD_NANO_READY");
}

void loop() {
  while (Serial.available() > 0) {
    char c = static_cast<char>(Serial.read());

    if (c == '\n' || c == '\r') {
      if (commandBuffer.length() > 0) {
        commandBuffer.trim();

        if (commandBuffer == "PING") {
          Serial.println("PONG");
        } else if (commandBuffer == "STATUS") {
          Serial.println("STATUS:READY");
        } else if (commandBuffer == "ALERT") {
          blinkTestLed();
          Serial.println("ALERT_RECEIVED");
        } else if (commandBuffer == "ALERT_TEST") {
          blinkTestLed();
          Serial.println("ALERT_TEST_RECEIVED");
        } else if (commandBuffer == "TIMER_TRIGGER") {
          pinMode(TIMER_TRIGGER_PIN, OUTPUT);
          digitalWrite(TIMER_TRIGGER_PIN, LOW);
          delay(50);

          digitalWrite(TIMER_TRIGGER_PIN, HIGH);
          delay(TIMER_PULSE_MS);

          digitalWrite(TIMER_TRIGGER_PIN, LOW);
          pinMode(TIMER_TRIGGER_PIN, INPUT);

          Serial.println("TIMER_TRIGGERED");
        } else {
          Serial.println("ERROR:UNKNOWN_COMMAND");
        }

        commandBuffer = "";
      }
    } else if (commandBuffer.length() < 31) {
      commandBuffer += c;
    } else {
      commandBuffer = "";
      Serial.println("ERROR:COMMAND_TOO_LONG");
    }
  }
}
