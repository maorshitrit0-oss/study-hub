#include <stdio.h>

void minmax(const int *a, int n, int *mn, int *mx) {
    *mn = *mx = a[0];
    for (int i = 1; i < n; i++) {
        if (a[i] < *mn) *mn = a[i];
        if (a[i] > *mx) *mx = a[i];
    }
}

void reverse(int *a, int n) {
    int *l = a, *r = a + n - 1;
    while (l < r) { int t = *l; *l++ = *r; *r-- = t; }
}

int main(void) {
    int v[] = {4, -2, 9, 7, 0};
    int n = sizeof(v) / sizeof(v[0]);
    int lo, hi;
    minmax(v, n, &lo, &hi);
    printf("n=%d lo=%d hi=%d\n", n, lo, hi);
    reverse(v, n);
    for (int i = 0; i < n; i++) printf("%d ", v[i]);
    printf("\n%d %d\n", *(v + 1), v[n / 2] / 2);
    return 0;
}
