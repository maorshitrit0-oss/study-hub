#include <stdio.h>
#include <stdint.h>

#define GAIN_MASK 0x07u
#define ON_BIT    3
#define CH_POS    4
#define CH_MASK   (0x0Fu << CH_POS)

typedef struct { uint8_t data; } sensor_t;

void s_set_on(sensor_t *s, int on) {
    if (on) s->data |= (1u << ON_BIT);
    else    s->data &= ~(1u << ON_BIT);
}

int s_set_gain(sensor_t *s, unsigned g) {
    if (g > 7) return -1;
    s->data = (s->data & ~GAIN_MASK) | g;
    return 0;
}

void s_set_ch(sensor_t *s, unsigned ch) {
    s->data |= (ch << CH_POS);          /* !!! */
}

unsigned s_get_ch(const sensor_t *s)   { return (s->data & CH_MASK) >> CH_POS; }
unsigned s_get_gain(const sensor_t *s) { return s->data & GAIN_MASK; }

int main(void) {
    sensor_t s = { 0 };
    s_set_ch(&s, 5);
    s_set_gain(&s, 6);
    s_set_on(&s, 1);
    printf("1: 0x%02X ch=%u gain=%u\n", s.data, s_get_ch(&s), s_get_gain(&s));
    int r = s_set_gain(&s, 9);
    printf("2: r=%d gain=%u\n", r, s_get_gain(&s));
    s_set_ch(&s, 10);
    printf("3: 0x%02X ch=%u\n", s.data, s_get_ch(&s));
    s_set_on(&s, 0);
    printf("4: 0x%02X\n", s.data);
    return 0;
}
