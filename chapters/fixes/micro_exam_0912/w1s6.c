#include <stdio.h>
#include <stdint.h>
int main(void) {
    uint16_t arr[4] = {0x1234, 0xABCD, 0x00FF, 0x8000};
    uint16_t *p = arr;
    p += 2;
    printf("%u %X %d %d\n", (unsigned)sizeof(arr), *p, (int)(p - arr), (int)((char *)p - (char *)arr));
    printf("%X\n", *(p + 1) >> 12);
    return 0;
}
