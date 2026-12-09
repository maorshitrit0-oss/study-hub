#include <stdio.h>
#include <stdint.h>
int main(void) {
    uint8_t c = 250;
    int8_t  s = 120;
    for (int i = 0; i < 10; i++) { c++; s++; }
    printf("%u %d\n", c, s);
    return 0;
}
