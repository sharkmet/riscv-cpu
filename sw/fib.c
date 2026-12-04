#include "lib.h"

int fib(int n) {
    if (n < 2) return n;
    return fib(n - 1) + fib(n - 2);   // recursive on purpose: lots of calls and returns
}

int main(void) {
    for (int n = 0; n <= 15; n += 5) {
        unsigned int start = cycles();
        int result = fib(n);
        unsigned int took = cycles() - start;

        puts("fib(");
        print_int(n);
        puts(") = ");
        print_int(result);
        puts("   ");
        print_int(took);
        puts(" cycles\n");
    }
    return 0;
}
