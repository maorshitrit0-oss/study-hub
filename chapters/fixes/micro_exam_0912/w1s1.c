#include <stdio.h>
#include <stdint.h>
int main(void) {
    uint8_t x = 0x5A;
    x = (uint8_t)((x << 2) | (x >> 6));   /* (1) */
    printf("1: 0x%02X\n", x);
    x &= ~(1u << 3);                      /* (2) */
    printf("2: 0x%02X\n", x);
    x ^= 0xF0;                            /* (3) */
    printf("3: 0x%02X\n", x);
    uint8_t n = (x >> 4) & 0x7;           /* (4) */
    printf("4: %u\n", n);
    return 0;
}
