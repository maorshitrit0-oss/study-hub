#include <stdio.h>
void swap_v(int a, int b)   { int t = a;  a = b;   b = t; }
void swap_p(int *a, int *b) { int t = *a; *a = *b; *b = t; }
int main(void) {
    int x = 3, y = 8;
    swap_v(x, y);    printf("%d %d\n", x, y);
    swap_p(&x, &y);  printf("%d %d\n", x, y);
    int *p = &x;
    *p += y;         printf("%d %d\n", x, *p);
    return 0;
}
