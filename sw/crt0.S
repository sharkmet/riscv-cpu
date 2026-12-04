# Startup code: the first instructions the CPU runs after reset (at address 0).
# C can't run until the stack pointer is set, and global variables in .bss must
# start at zero, so this does that, calls main(), then reports the exit code.

    .section .text.init
    .globl _start
_start:
    la   sp, _stack_top          # stack pointer = top of data memory (the stack grows down)

    la   t0, _bss_start          # zero the .bss section (uninitialised globals)
    la   t1, _bss_end
1:  bgeu t0, t1, 2f
    sw   zero, 0(t0)
    addi t0, t0, 4
    j    1b
2:
    call main                    # return value comes back in a0

    li   t0, 0x1000000C          # "exit" register: the simulator stops when it sees this store
    sw   a0, 0(t0)               # (real hardware just ignores it)
3:  j    3b                      # then loop forever
