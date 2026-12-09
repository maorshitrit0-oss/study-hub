#include <Arduino.h>

// prints a byte as hex and as binary, in two groups of 4 bits
static void show8(const char *name, uint8_t v) {
  Serial.printf("%-3s = 0x%02X = ", name, v);
  for (int b = 7; b >= 0; b--) {
    Serial.print((v >> b) & 1);
    if (b == 4) Serial.print(' ');
  }
  Serial.println();
}

void setup() {
  Serial.begin(115200);
  delay(2000);                                 // time to open the Serial Monitor

  uint8_t x = 0x5A;                       show8("x0", x);
  x = (uint8_t)((x << 2) | (x >> 6));     show8("x1", x);
  x &= ~(1u << 3);                        show8("x2", x);
  x ^= 0xF0;                              show8("x3", x);
  Serial.printf("n = %u\n", (unsigned)((x >> 4) & 0x7));

  uint8_t c = 250;
  for (int i = 0; i < 10; i++) c++;
  Serial.printf("c = %u\n", (unsigned)c);

  Serial.printf("sizeof: int=%u long=%u ptr=%u float=%u double=%u\n",
                (unsigned)sizeof(int), (unsigned)sizeof(long), (unsigned)sizeof(void *),
                (unsigned)sizeof(float), (unsigned)sizeof(double));
}

void loop() {}
