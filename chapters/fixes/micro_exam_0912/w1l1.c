#include <stdio.h>
#include <stdint.h>

#define EN_BIT    7
#define ERR_BIT   6
#define MODE_POS  4
#define MODE_MASK (0x3u << MODE_POS)
#define CNT_MASK  0x0Fu

static void set_mode(uint8_t *r, uint8_t m) {
    *r = (uint8_t)((*r & ~MODE_MASK) | ((m << MODE_POS) & MODE_MASK));
}

static int count_ones(uint8_t v) {
    int c = 0;
    while (v) { c += v & 1; v >>= 1; }
    return c;
}

int main(void) {
    uint8_t reg = 0x00;
    reg |= (1u << EN_BIT);                   /* A */
    set_mode(&reg, 2);                       /* B */
    reg = (uint8_t)((reg & ~CNT_MASK) | 9);  /* C */
    printf("A-C: 0x%02X\n", reg);
    set_mode(&reg, 5);                       /* D */
    printf("D: 0x%02X mode=%u\n", reg, (reg & MODE_MASK) >> MODE_POS);
    if (reg & (1u << ERR_BIT)) printf("error\n"); else printf("ok\n");
    printf("ones=%d\n", count_ones(reg));
    return 0;
}
