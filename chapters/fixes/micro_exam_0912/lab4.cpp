#include <Arduino.h>

#define POT_PIN 1        // ESP32-S3: GPIO1 (ADC1). Plain ESP32 DevKit: use 34
#define LED_PIN 4
#define ON_BELOW  1450   // hysteresis: two thresholds
#define OFF_ABOVE 1550

bool ledOn = false;

void setup() {
  Serial.begin(115200);
  delay(2000);
  pinMode(LED_PIN, OUTPUT);
  analogReadResolution(12);                      // 0..4095
}

void loop() {
  int raw = analogRead(POT_PIN);
  float v = raw * 3.3f / 4096;                   // the lecture's formula: V = code * Vref / 2^n
  int mv = analogReadMilliVolts(POT_PIN);        // the core's calibrated reading, for comparison

  if (!ledOn && raw < ON_BELOW)  ledOn = true;   // "dark" -> on
  if (ledOn  && raw > OFF_ABOVE) ledOn = false;  // clearly "light" -> off
  digitalWrite(LED_PIN, ledOn ? HIGH : LOW);

  Serial.printf("raw=%4d  v=%.3f V  calibrated=%4d mV  led=%d\n", raw, v, mv, ledOn ? 1 : 0);
  delay(300);
}
