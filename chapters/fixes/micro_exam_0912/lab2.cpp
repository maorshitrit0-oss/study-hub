#include <Arduino.h>

#define LED_PIN 4      // LED (long leg) -> 220-330 ohm resistor -> GND
#define BTN_PIN 5      // button between the pin and GND, no external resistor

void setup() {
  Serial.begin(115200);
  delay(2000);
  pinMode(LED_PIN, OUTPUT);
  pinMode(BTN_PIN, INPUT_PULLUP);              // released = HIGH, pressed = LOW

  // part 1: 3 blinks, 150 ms on / 350 ms off  ->  T = 500 ms, f = 2 Hz, duty 30%
  for (int i = 0; i < 3; i++) {
    digitalWrite(LED_PIN, HIGH); delay(150);
    digitalWrite(LED_PIN, LOW);  delay(350);
  }
  Serial.println("blink done");
}

void loop() {
  // part 2: the LED is on while the button is held
  int b = digitalRead(BTN_PIN);
  digitalWrite(LED_PIN, b == LOW ? HIGH : LOW);
  Serial.printf("btn=%d led=%d\n", b, b == LOW ? 1 : 0);
  delay(200);
}
