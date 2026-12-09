/* host simulation of the bare-metal question: the registers are a RAM array, W1TS/W1TC act like the chip */
#include <stdio.h>
#include <stdint.h>
static uint32_t out, en, in = 0xFFFFFFFFu;
#define LED_A 4
#define LED_B 5
#define BTN   14
static void w1ts(uint32_t v) { out |= v; }
static void w1tc(uint32_t v) { out &= ~v; }
static void step(void) {
    if ((in & (1u << BTN)) == 0) { w1ts(1u << LED_B); w1tc(1u << LED_A); }
    else                         { w1tc(1u << LED_B); w1ts(1u << LED_A); }
}
int main(void) {
    printf("line1 value 0x%X\n", (1u << LED_A) | (1u << LED_B));
    w1tc((1u << LED_A) | (1u << LED_B));
    en |= (1u << LED_A) | (1u << LED_B);
    w1ts(1u << LED_A);
    printf("after 3: OUT=0x%X EN=0x%X\n", out, en);
    in &= ~(1u << BTN); step(); printf("pressed: OUT=0x%X\n", out);
    in |= (1u << BTN);  step(); printf("released: OUT=0x%X\n", out);
    uint32_t r = 0x2B00; r = (r & ~(0x7u << 12)) | (1u << 12); printf("mux 0x%X\n", r);
    printf("addr4 0x%X addr10 0x%X matrix4 0x%X\n", 0x60009000u + 0x4 + 4*4, 0x60009000u + 0x4 + 4*10, 0x554 + 4*4);
    uint32_t o = 0xA5; o |= 0x18; printf("w1ts 0x%X ", o); o &= ~0x81u; printf("w1tc 0x%X\n", o);
    return 0;
}
