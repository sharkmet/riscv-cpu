#include "lib.h"

void putchar(char c) {
    while (UART_STATUS & 1) {}     // busy-wait until the UART is free
    UART_TX = c;                   // a store to 0x10000000: send it
}

void puts(const char *s) {
    while (*s) putchar(*s++);
}

void print_int(int n) {
    char buf[12];
    int i = 0;
    unsigned int u = n;
    if (n < 0) { putchar('-'); u = -n; }
    do { buf[i++] = '0' + u % 10; u /= 10; } while (u);
    while (i) putchar(buf[--i]);
}

void print_hex(unsigned int n) {
    puts("0x");
    for (int shift = 28; shift >= 0; shift -= 4) {
        unsigned int d = (n >> shift) & 0xF;
        putchar(d < 10 ? '0' + d : 'a' + d - 10);
    }
}

unsigned int cycles(void) {
    return CYCLES;
}
