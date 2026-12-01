"""Tests for the pipelined CPU, STEP 4 (flush on taken branches and jumps).

No nops anywhere. The instructions right after a taken branch or jump are
real instructions that must NOT take effect.
"""

import cocotb

from rv_asm import add, addi, beq, bne, blt, halt, jal, jalr, lw, sw
from test_pipe import check_regs, run


@cocotb.test()
async def test_flush_01_taken_branch(dut):
    """The 2 instructions after a taken branch must not run."""
    await run(dut, [
        beq(0, 0, 12),        # 0: always taken, to 12
        addi(10, 0, 1),       # 4: must be flushed
        addi(11, 0, 1),       # 8: must be flushed
        addi(12, 0, 1),       # 12: target
    ])
    check_regs(dut, {10: 0, 11: 0, 12: 1})


@cocotb.test()
async def test_flush_02_not_taken_branch(dut):
    """A NOT-taken branch flushes nothing: the next instructions run normally."""
    await run(dut, [
        addi(1, 0, 1),
        bne(1, 1, 12),        # 1 != 1? no: not taken
        addi(10, 0, 1),       # runs
        addi(11, 0, 1),       # runs
    ])
    check_regs(dut, {10: 1, 11: 1})


@cocotb.test()
async def test_flush_03_jal(dut):
    """jal: skips the 2 instructions after it, and still writes the return address."""
    await run(dut, [
        jal(1, 12),           # 0: x1 = 4, jump to 12
        addi(10, 0, 1),       # 4: flushed
        addi(11, 0, 1),       # 8: flushed
        addi(12, 1, 100),     # 12: x12 = x1 + 100 = 104  (x1 forwarded from jal)
    ])
    check_regs(dut, {1: 4, 10: 0, 11: 0, 12: 104})


@cocotb.test()
async def test_flush_04_function_call(dut):
    """Call and return with no nops."""
    await run(dut, [
        addi(10, 0, 7),       # 0
        jal(1, 16),           # 4:  call 20, x1 = 8
        addi(11, 10, 0),      # 8:  after return: x11 = 14
        halt(),               # 12
        addi(13, 0, 1),       # 16: never runs (flushed by jal, skipped)
        add(10, 10, 10),      # 20: function body: x10 = 14
        jalr(0, 1, 0),        # 24: return to 8
        addi(14, 0, 1),       # 28: flushed by jalr
        addi(15, 0, 1),       # 32: flushed by jalr
    ])
    check_regs(dut, {1: 8, 10: 14, 11: 14, 13: 0, 14: 0, 15: 0})


@cocotb.test()
async def test_flush_05_loop(dut):
    """1+2+3+4+5, no nops at all. The instruction after bne is real and must
    only run once, when the loop finally exits."""
    await run(dut, [
        addi(1, 0, 0),        # 0
        addi(2, 0, 5),        # 4
        add(1, 1, 2),         # 8:  loop
        addi(2, 2, -1),       # 12
        bne(2, 0, -8),        # 16: back to 8
        addi(3, 3, 1),        # 20: counts how many times it runs: must be 1
    ])
    check_regs(dut, {1: 15, 2: 0, 3: 1})


@cocotb.test()
async def test_flush_06_branch_on_load(dut):
    """Load, then a branch on the loaded value: stall AND flush in sequence."""
    await run(dut, [
        addi(1, 0, 100),
        addi(2, 0, 4),
        sw(2, 0, 1),
        lw(3, 0, 1),          # 12: x3 = 4
        blt(0, 3, 12),        # 16: 0 < 4: taken (needs a stall first), to 28
        addi(10, 0, 1),       # 20: flushed
        addi(11, 0, 1),       # 24: flushed
        addi(12, 0, 1),       # 28
    ])
    check_regs(dut, {10: 0, 11: 0, 12: 1})


@cocotb.test()
async def test_flush_07_branch_behind_branch(dut):
    """A taken branch followed by another branch: the second one must be
    flushed, NOT allowed to redirect the PC."""
    await run(dut, [
        beq(0, 0, 12),        # 0: taken, to 12
        beq(0, 0, 100),       # 4: flushed (would jump far away if it ran)
        addi(10, 0, 1),       # 8: flushed
        addi(11, 0, 1),       # 12: target
    ])
    check_regs(dut, {10: 0, 11: 1})


@cocotb.test()
async def test_flush_08_store_after_branch(dut):
    """A flushed store must not write memory."""
    await run(dut, [
        addi(1, 0, 100),
        addi(2, 0, 9),
        sw(0, 0, 1),          # memory[100] = 0
        beq(0, 0, 12),        # 12: taken, to 24
        sw(2, 0, 1),          # 16: flushed: must NOT write 9
        addi(10, 0, 1),       # 20: flushed
        lw(3, 0, 1),          # 24: x3 must be 0
    ])
    check_regs(dut, {3: 0, 10: 0})
