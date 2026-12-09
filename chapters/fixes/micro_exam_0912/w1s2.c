#include <stdio.h>
int main(void) {
    int a = 7, b = 2;
    float f = a / b;
    float g = (float)a / b;
    printf("%.1f %.1f %d\n", f, g, a % b);
    return 0;
}
