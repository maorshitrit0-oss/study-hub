#include <Arduino.h>
#include "soc/gpio_reg.h"        // GPIO_OUT_W1TS_REG, GPIO_OUT_W1TC_REG, GPIO_IN_REG (addresses of your chip)

#define LED_PIN 4                // pins below 32: their bit is in the first 32-bit registers
#define BTN_PIN 5
#define N 100000

int last = HIGH;                 // the previous reading (edge detection)
int presses = 0, edges = 0;
bool ledOn = false;

void setup() {
  Serial.begin(115200);
  delay(2000);
  pinMode(LED_PIN, OUTPUT);      // Arduino sets IO MUX + GPIO matrix + output enable for us
  pinMode(BTN_PIN, INPUT_PULLUP);

  // part 1: the same square wave, once with digitalWrite and once with W1TS / W1TC
  unsigned long t0 = micros();
  for (int i = 0; i < N; i++) { digitalWrite(LED_PIN, HIGH); digitalWrite(LED_PIN, LOW); }
  unsigned long t1 = micros();
  for (int i = 0; i < N; i++) {
    REG_WRITE(GPIO_OUT_W1TS_REG, BIT(LED_PIN));   // write 1 to set: only bit 4 changes
    REG_WRITE(GPIO_OUT_W1TC_REG, BIT(LED_PIN));   // write 1 to clear
  }
  unsigned long t2 = micros();
  Serial.printf("digitalWrite: %lu us   registers: %lu us\n", t1 - t0, t2 - t1);
}

void loop() {
  // part 2: count presses - edge detection + the lecture's debounce (wait 30 ms, read again)
  int now = (REG_READ(GPIO_IN_REG) >> BTN_PIN) & 1;          // = digitalRead(BTN_PIN)
  if (last == HIGH && now == LOW) {                          // falling edge
    edges++;
    delay(30);                                               // let the contact stop bouncing
    if (digitalRead(BTN_PIN) == LOW) {                       // still pressed -> a real press
      presses++;
      ledOn = !ledOn;
      REG_WRITE(ledOn ? GPIO_OUT_W1TS_REG : GPIO_OUT_W1TC_REG, BIT(LED_PIN));
      Serial.printf("press %d  (falling edges so far: %d)\n", presses, edges);
    }
    now = digitalRead(BTN_PIN);
  }
  last = now;
}
