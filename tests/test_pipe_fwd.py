"""Tests for the pipelined CPU, STEP 2 (forwarding).

No nops between dependent instructions any more, except:
  - 1 nop after a LOAD before its value is used (load-use: step 3)
  - 2 nops after a taken branch or jump (they still run: step 4)
"""

import cocotb

from rv_asm import add, addi, bne, jal, lw, sub, sw
from test_pipe import NOP, check_regs, run


@cocotb.test()
async def test_fwd_01_back_to_back(dut):
    """Each instruction uses the result of the one right before it (forward from EX/MEM)."""
    await run(dut, [
        addi(1, 0, 1),
        addi(2, 1, 1),        # x2 = 2
        addi(3, 2, 1),        # x3 = 3
        add(4, 3, 3),         # x4 = 6
    ])
    check_regs(dut, {1: 1, 2: 2, 3: 3, 4: 6})


@cocotb.test()
async def test_fwd_02_two_apart(dut):
    """Producer 2 instructions ahead (forward from MEM/WB)."""
    await run(dut, [
        addi(1, 0, 5),
        addi(9, 0, 0),        # unrelated
        add(2, 1, 1),         # x2 = 10
    ])
    check_regs(dut, {2: 10})


@cocotb.test()
async def test_fwd_03_three_apart(dut):
    """Producer 3 instructions ahead (the WB bypass in ID)."""
    await run(dut, [
        addi(1, 0, 7),
        NOP,
        NOP,
        add(2, 1, 1),         # x2 = 14
    ])
    check_regs(dut, {2: 14})


@cocotb.test()
async def test_fwd_04_both_operands(dut):
    """rs1 and rs2 forwarded from different places at the same time."""
    await run(dut, [
        addi(1, 0, 3),
        addi(2, 0, 4),
        sub(3, 2, 1),         # rs1=x2 from EX/MEM, rs2=x1 from MEM/WB: 4 - 3 = 1
        sub(4, 1, 2),         # 3 - 4 = -1
    ])
    check_regs(dut, {3: 1, 4: -1})


@cocotb.test()
async def test_fwd_05_newest_wins(dut):
    """Two instructions ahead both write x1: the NEWER value must be used."""
    await run(dut, [
        addi(1, 0, 1),
        addi(1, 0, 2),
        add(2, 1, 0),         # must see 2, not 1
    ])
    check_regs(dut, {1: 2, 2: 2})


@cocotb.test()
async def test_fwd_06_x0_never_forwards(dut):
    """Writing x0 is ignored, so nothing may be forwarded from it."""
    await run(dut, [
        addi(0, 0, 5),        # tries to write x0: ignored
        add(1, 0, 0),         # x0 + x0 must be 0
    ])
    check_regs(dut, {1: 0})


@cocotb.test()
async def test_fwd_07_store_data(dut):
    """A store's address AND data come from the instructions right before it."""
    await run(dut, [
        addi(1, 0, 100),
        addi(2, 0, 42),
        sw(2, 0, 1),          # memory[100] = 42
        lw(3, 0, 1),
        NOP,                  # load-use gap (step 3)
        add(4, 3, 0),         # x4 = 42
    ])
    check_regs(dut, {3: 42, 4: 42})


@cocotb.test()
async def test_fwd_08_branch_on_fresh_values(dut):
    """A branch comparing values computed right before it.
    (With stale values x1 = x2 = 0, bne would NOT be taken, so this catches missing forwarding.)"""
    await run(dut, [
        addi(1, 0, 3),        # 0
        addi(2, 0, 5),        # 4
        bne(1, 2, 16),        # 8: 3 != 5, taken, to 24
        NOP,                  # 12 (still runs: step 4)
        NOP,                  # 16 (still runs: step 4)
        addi(10, 0, 1),       # 20: skipped
        addi(11, 0, 1),       # 24
    ])
    check_regs(dut, {10: 0, 11: 1})


@cocotb.test()
async def test_fwd_09_jal_result(dut):
    """jal's return address (PC + 4) used soon after."""
    await run(dut, [
        jal(5, 12),           # 0: x5 = 4, jump to 12
        NOP,                  # 4 (still runs)
        NOP,                  # 8 (still runs)
        addi(6, 5, 1),        # 12: x6 = 5
    ])
    check_regs(dut, {5: 4, 6: 5})


@cocotb.test()
async def test_fwd_10_loop(dut):
    """The 1+2+3+4+5 loop with no nops inside the body."""
    await run(dut, [
        addi(1, 0, 0),        # 0
        addi(2, 0, 5),        # 4
        add(1, 1, 2),         # 8:  loop
        addi(2, 2, -1),       # 12
        bne(2, 0, -8),        # 16: back to 8
        NOP,                  # 20 (runs after every bne: step 4)
        NOP,                  # 24
    ])
    check_regs(dut, {1: 15, 2: 0})
