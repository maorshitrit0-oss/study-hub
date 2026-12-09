#include <Arduino.h>

// measures how long 100 characters take on the wire: 100 x (1 start + 8 data + 1 stop) = 1000 bits
#define BAUD 9600        // set monitor_speed in platformio.ini to the same value!

void setup() {
  Serial.begin(BAUD);
  delay(2000);
  Serial.println("start");
  Serial.flush();                                // wait until "start" has left

  unsigned long t0 = micros();
  for (int i = 0; i < 100; i++) Serial.write('U');   // 'U' = 0x55 = 0101 0101
  Serial.flush();                                // returns only when the last bit was sent
  unsigned long t1 = micros();

  Serial.printf("\n100 chars took %lu us, expected %lu us\n", t1 - t0, 100UL * 10 * 1000000UL / BAUD);
}

void loop() {}
