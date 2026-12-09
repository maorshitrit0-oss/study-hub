#include <stdio.h>
int main(void) {
    char ch = 'A' + 3;
    ch |= 0x20;
    printf("%c %d\n", ch, ch - '0');
    return 0;
}
