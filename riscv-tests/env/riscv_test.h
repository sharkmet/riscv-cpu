// Minimal test environment for our CPU.
//
// The official riscv-tests "p" environment sets up traps and CSRs (control and
// status registers), which RV32I base CPUs like ours don't have. This replaces it
// with the bare minimum:
//   - the test code starts at address 0
//   - PASS: store 1 to the TOHOST address, then loop forever
//   - FAIL: store (test_number << 1) | 1 to TOHOST, then loop forever
// The cocotb harness watches TOHOST to see the result.

#ifndef _ENV_MINIMAL_H
#define _ENV_MINIMAL_H

#define TOHOST 0x3ffc
#define TESTNUM gp

#define RVTEST_RV32U
#define RVTEST_RV64U

#define RVTEST_CODE_BEGIN       \
        .section .text.init;    \
        .globl _start;          \
_start:                         \
        li TESTNUM, 0;

#define RVTEST_CODE_END         \
1:      j 1b;

#define RVTEST_PASS             \
        li t0, TOHOST;          \
        li t1, 1;               \
        sw t1, 0(t0);           \
1:      j 1b;

#define RVTEST_FAIL             \
        li t0, TOHOST;          \
        slli t1, TESTNUM, 1;    \
        ori t1, t1, 1;          \
        sw t1, 0(t0);           \
1:      j 1b;

#define RVTEST_DATA_BEGIN .data; .align 4;
#define RVTEST_DATA_END

#endif
