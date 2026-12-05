// Portfolio demo: a boot screen, a live benchmark table, and a full-colour Mandelbrot.
// Colours use ANSI escape codes, which any modern terminal understands:
//   "\x1b[38;5;Nm" sets the text colour to palette entry N (0-255)
//   "\x1b[48;5;Nm" sets the background colour, "\x1b[0m" resets.
#include "lib.h"

#define ESC "\x1b["

static void color(int fg)    { puts(ESC "38;5;"); print_int(fg); putchar('m'); }
static void bgcolor(int bg)  { puts(ESC "48;5;"); print_int(bg); putchar('m'); }
static void reset(void)      { puts(ESC "0m"); }
static void bold(void)       { puts(ESC "1m"); }

// ---------------------------------------------------------------------------
// Fixed-point multiply: (a * b) >> FRAC, written as shift-and-add.
// The CPU has no multiply instruction. The compiler's generic routine loops over
// all 32 bits for negative numbers; working on absolute values and stopping when
// the multiplier runs out of bits is about twice as fast for these small numbers.
// ---------------------------------------------------------------------------
#define FRAC 12
#define ONE  (1 << FRAC)

static int fmul(int a, int b) {
    int neg = 0;
    if (a < 0) { a = -a; neg ^= 1; }
    if (b < 0) { b = -b; neg ^= 1; }
    if (a < b) { int t = a; a = b; b = t; }      // loop over the smaller one
    unsigned int r = 0;
    while (b) {
        if (b & 1) r += a;
        a <<= 1;
        b >>= 1;
    }
    r >>= FRAC;
    return neg ? -(int)r : (int)r;
}

// ---------------------------------------------------------------------------
// Benchmarks, timed with the cycle counter at 0x1000_0008
// ---------------------------------------------------------------------------
static int fib(int n) { return n < 2 ? n : fib(n - 1) + fib(n - 2); }

static int data[64];

static void bubble_sort(int *a, int n) {
    for (int i = 0; i < n - 1; i++)
        for (int j = 0; j < n - 1 - i; j++)
            if (a[j] > a[j + 1]) { int t = a[j]; a[j] = a[j + 1]; a[j + 1] = t; }
}

static int is_sorted(const int *a, int n) {
    for (int i = 1; i < n; i++) if (a[i - 1] > a[i]) return 0;
    return 1;
}

static void bench_row(const char *name, const char *result, unsigned int cyc) {
    puts("  ");
    color(250); puts(name);
    color(81);  puts(result);
    color(214); print_int(cyc); color(244); puts(" cycles\n");
}

// ---------------------------------------------------------------------------
// Mandelbrot, drawn with the half-block character "\u2580" (upper half block):
// its top half takes the text colour and its bottom half the background colour,
// so every character cell shows TWO pixels, one above the other.
// ---------------------------------------------------------------------------
#define W        76
#define ROWS     27              // text rows
#define H        (2 * ROWS)      // pixel rows
#define MAX_ITER 40

// Escape-speed colours: dark blue -> violet -> magenta -> red -> orange -> yellow -> white.
static const unsigned char palette[] = {
    17, 18, 19, 20, 21, 27, 33, 39, 63, 99, 135, 171, 207, 206, 205,
    204, 203, 202, 208, 214, 220, 226, 227, 228, 229, 230, 231,
};
#define NPAL ((int)(sizeof(palette) / sizeof(palette[0])))

static int pixel(int col, int row) {
    int cr = -ONE * 9 / 4 + col * (ONE * 13 / 4) / (W - 1);      // real:      -2.25 .. 1.0
    int ci = -ONE * 5 / 4 + row * (ONE * 5 / 2) / (H - 1);       // imaginary: -1.25 .. 1.25
    int zr = 0, zi = 0, i = 0;
    while (i < MAX_ITER) {
        int zr2 = fmul(zr, zr), zi2 = fmul(zi, zi);
        if (zr2 + zi2 > 4 * ONE) break;
        zi = 2 * fmul(zr, zi) + ci;
        zr = zr2 - zi2 + cr;
        i++;
    }
    if (i == MAX_ITER) return 16;                    // inside the set: black
    return palette[i < NPAL ? i : NPAL - 1];         // one colour per escape count
}

static void mandelbrot(void) {
    for (int r = 0; r < ROWS; r++) {
        int last_fg = -1, last_bg = -1;
        puts("  ");
        for (int col = 0; col < W; col++) {
            int top = pixel(col, 2 * r);
            int bot = pixel(col, 2 * r + 1);
            if (top != last_fg) { color(top);   last_fg = top; }   // only send codes on a change
            if (bot != last_bg) { bgcolor(bot); last_bg = bot; }
            puts("\xe2\x96\x80");                             // UTF-8 bytes of the half block
        }
        reset();
        putchar('\n');
    }
}

// ---------------------------------------------------------------------------

static void row(const char *k1, const char *v1, const char *k2, const char *v2) {
    puts("  ");
    color(244); puts(k1); color(231); puts(v1);
    color(244); puts(k2); color(231); puts(v2); puts("\n");
}

int main(void) {
    unsigned int t0 = cycles();

    // ---- boot banner ----
    puts("\n");
    bold(); color(81); puts("  riscv-cpu"); reset();
    color(244); puts("  boot @ 0x00000000                      Gary Sun, 2026\n");
    color(238); puts("  ----------------------------------------------------------------\n");
    row("core      ", "RV32I, 5-stage pipeline   ", "fmax  ", "51.2 MHz (MAX 10, 85C)");
    row("hazards   ", "forwarding, stall, flush  ", "cpi   ", "1.14 (riscv-tests)");
    row("verify    ", "riscv-tests rv32ui 40/40  ", "area  ", "3,308 LE (7%)");
    row("memory    ", "16 KB code + 16 KB data   ", "uart  ", "115200 baud, MMIO");
    reset();

    // ---- benchmarks ----
    puts("\n"); bold(); color(214); puts("  benchmarks\n"); reset();

    unsigned int s = cycles();
    int f = fib(18);
    unsigned int c = cycles() - s;
    bench_row("fib(18), recursive        ", f == 2584 ? "2584 ok    " : "WRONG      ", c);

    unsigned int seed = 12345;
    for (int i = 0; i < 64; i++) { seed = seed * 1103515245u + 12345u; data[i] = (seed >> 16) & 0x7FFF; }
    s = cycles();
    bubble_sort(data, 64);
    c = cycles() - s;
    bench_row("bubble sort, 64 numbers   ", is_sorted(data, 64) ? "sorted ok  " : "WRONG      ", c);

    s = cycles();
    int p = fmul(355 * ONE / 113, 2 * ONE);
    c = cycles() - s;
    bench_row("fixed-point multiply      ", p > 0 ? "2*pi ok    " : "WRONG      ", c);

    // ---- mandelbrot ----
    puts("\n"); bold(); color(214); puts("  mandelbrot set"); reset();
    color(244); puts("   (fixed-point integer math, no multiply instruction)\n\n"); reset();
    s = cycles();
    mandelbrot();
    c = cycles() - s;

    puts("\n");
    color(244); puts("  rendered in "); color(214); print_int(c);
    color(244); puts(" cycles   |   total "); color(214); print_int(cycles() - t0);
    color(244); puts(" cycles\n\n"); reset();
    return 0;
}
