// ASCII Mandelbrot set, using fixed-point integers (the CPU has no floating point).
// A number x is stored as x * 2^12, so 1.0 = 4096.
#include "lib.h"

#define W        64
#define H        24
#define MAX_ITER 24
#define FRAC     12
#define ONE      (1 << FRAC)

int main(void) {
    const char *shades = " .:-=+*#%@";
    unsigned int start = cycles();

    for (int row = 0; row < H; row++) {
        int ci = -ONE + row * (2 * ONE) / (H - 1);              // imaginary part: -1.0 .. 1.0
        for (int col = 0; col < W; col++) {
            int cr = -2 * ONE + col * (3 * ONE) / (W - 1);      // real part: -2.0 .. 1.0
            int zr = 0, zi = 0, i = 0;
            while (i < MAX_ITER) {
                int zr2 = (zr * zr) >> FRAC;
                int zi2 = (zi * zi) >> FRAC;
                if (zr2 + zi2 > 4 * ONE) break;                 // escaped: |z| > 2
                zi = ((2 * zr * zi) >> FRAC) + ci;
                zr = zr2 - zi2 + cr;
                i++;
            }
            putchar(i == MAX_ITER ? '@' : shades[i * 9 / MAX_ITER]);
        }
        putchar('\n');
    }

    puts("\n");
    print_int(cycles() - start);
    puts(" cycles\n");
    return 0;
}
