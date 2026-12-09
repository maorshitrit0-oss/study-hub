#include <stdio.h>
#include <stdint.h>
int main(void) {
    uint16_t reg = 0xB6D;
    unsigned a = (reg >> 4) & 0xF;
    unsigned b = (reg >> 8) & 0xF;
    reg = (uint16_t)((reg & ~(0xFu << 4)) | (0x3u << 4));
    printf("%X %X 0x%X\n", a, b, reg);
    unsigned long long m = (1ULL << 2) | (1ULL << 40);
    printf("0x%016llX\n", m);
    return 0;
}
