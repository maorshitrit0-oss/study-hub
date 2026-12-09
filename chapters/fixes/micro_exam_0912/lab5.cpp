#include <Arduino.h>

#define NUM 2
#define LEN 4
#define POT_PIN 1                          // ESP32-S3: GPIO1. Plain ESP32 DevKit: 34
int leds[NUM] = {4, 16};                   // red, green (each with a 220-330 ohm resistor to GND)
int btns[NUM] = {5, 17};                   // each button to GND
int seq[LEN];

static void setLed(int pin, bool on) { digitalWrite(pin, on ? HIGH : LOW); }
static bool isPressed(int pin) { return digitalRead(pin) == LOW; }

// blocks until one button is pressed and released; returns its index
static int waitForButton() {
  while (true) {
    for (int i = 0; i < NUM; i++) {
      if (isPressed(btns[i])) {
        delay(30);                             // debounce
        if (!isPressed(btns[i])) continue;
        setLed(leds[i], true);
        while (isPressed(btns[i])) delay(10);  // wait for release
        setLed(leds[i], false);
        delay(30);
        return i;
      }
    }
    delay(10);
  }
}

void setup() {
  Serial.begin(115200);
  delay(2000);
  for (int i = 0; i < NUM; i++) {
    pinMode(leds[i], OUTPUT);
    pinMode(btns[i], INPUT_PULLUP);
  }
  analogReadResolution(12);
  randomSeed(analogRead(POT_PIN) ^ micros());
  Serial.println("Simon ready");
}

void loop() {
  int raw = analogRead(POT_PIN);
  int onMs = map(raw, 0, 4095, 150, 800);      // the potentiometer sets the speed
  Serial.printf("pot=%d -> %d ms per color\r\n", raw, onMs);

  for (int k = 0; k < LEN; k++) {              // show a new random sequence
    seq[k] = random(NUM);
    setLed(leds[seq[k]], true);  delay(onMs);
    setLed(leds[seq[k]], false); delay(onMs / 2);
  }
  for (int k = 0; k < LEN; k++) {              // the player repeats it
    int got = waitForButton();
    if (got != seq[k]) {
      Serial.printf("wrong at step %d: pressed %d, expected %d\r\n", k + 1, got, seq[k]);
      for (int i = 0; i < 3; i++) { setLed(leds[0], true); setLed(leds[1], true); delay(150);
                                    setLed(leds[0], false); setLed(leds[1], false); delay(150); }
      delay(1000);
      return;                                  // loop() starts a new round
    }
  }
  Serial.println("well done!");
  delay(1000);
}
