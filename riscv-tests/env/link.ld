/* Harvard layout: code in instruction memory from 0, data in data memory at 0x2000. */
OUTPUT_ARCH("riscv")
ENTRY(_start)
SECTIONS
{
  . = 0x0;
  .text : { *(.text.init) *(.text) *(.text.*) }
  . = 0x2000;
  .data : { *(.data) *(.data.*) *(.sdata) *(.sdata.*) *(.rodata) *(.rodata.*) }
  .bss  : { *(.bss) *(.bss.*) *(.sbss) *(.sbss.*) }
}
