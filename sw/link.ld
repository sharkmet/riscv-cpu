/* Where the compiled program goes in memory.
 *   Code  (.text)                 -> instruction memory, starting at 0 (where the PC starts)
 *   Data  (.data, .rodata, .bss)  -> data memory, starting at 0x2000
 *   Stack                         -> top of data memory (0x4000), growing down
 */
OUTPUT_ARCH("riscv")
ENTRY(_start)

SECTIONS
{
  . = 0x0;
  .text : {
    *(.text.init)              /* crt0 first, so it's at address 0 */
    *(.text .text.*)
  }

  . = 0x2000;
  .data : {
    *(.rodata .rodata.* .srodata .srodata.*)   /* constants, e.g. string literals */
    *(.data .data.* .sdata .sdata.*)           /* initialised globals */
  }
  .bss (NOLOAD) : {
    . = ALIGN(4);              /* crt0 clears .bss a word at a time, so it must start word-aligned */
    _bss_start = .;
    *(.bss .bss.* .sbss .sbss.* COMMON)        /* globals that start at zero */
    . = ALIGN(4);
    _bss_end = .;
  }

  _stack_top = 0x4000;
}
