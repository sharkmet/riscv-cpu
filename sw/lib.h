// A tiny library for programs running on the CPU (no standard C library).
#ifndef LIB_H
#define LIB_H

// Device registers (see the memory map in rtl/cpu_pipe.sv).
// "volatile" tells the compiler every access really must happen: without it,
// it might read the status register once and reuse the value forever.
#define UART_TX     (*(volatile unsigned int *)0x10000000)
#define UART_STATUS (*(volatile unsigned int *)0x10000004)
#define CYCLES      (*(volatile unsigned int *)0x10000008)

void putchar(char c);
void puts(const char *s);          // prints s (no newline added)
void print_int(int n);             // prints n in decimal
void print_hex(unsigned int n);    // prints n as 0x........
unsigned int cycles(void);         // clock cycles since reset

#endif
