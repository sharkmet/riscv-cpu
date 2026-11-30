"""Tests for the pipelined CPU, STEP 3 (load-use stall).

Loaded values are used by the very next instruction, with no nops.
(Taken branches still need 2 nops after them until step 4.)
"""

import cocotb

from rv_asm import add, addi, beq, bne, lb, lw, sw
from test_pipe import NOP, check_regs, run


@cocotb.test()
async def test_load_01_use_as_rs1(dut):
    """lw, then use the loaded value right away (as rs1)."""
    await run(dut, [
        addi(1, 0, 100),
        addi(2, 0, 7),
        sw(2, 0, 1),          # memory[100] = 7
        lw(3, 0, 1),          # x3 = 7
        addi(4, 3, 1),        # needs x3 immediately: 8
    ])
    check_regs(dut, {3: 7, 4: 8})


@cocotb.test()
async def test_load_02_use_as_rs2(dut):
    """lw, then use the loaded value right away (as rs2)."""
    await run(dut, [
        addi(1, 0, 100),
        addi(2, 0, 9),
        sw(2, 0, 1),
        lw(3, 0, 1),          # x3 = 9
        add(4, 1, 3),         # rs2 = x3: 100 + 9 = 109
    ])
    check_regs(dut, {4: 109})


@cocotb.test()
async def test_load_03_store_loaded_value(dut):
    """Copy a word: load it, then store it straight away somewhere else."""
    await run(dut, [
        addi(1, 0, 100),
        addi(2, 0, 55),
        sw(2, 0, 1),          # memory[100] = 55
        lw(3, 0, 1),          # x3 = 55
        sw(3, 4, 1),          # memory[104] = x3 (store DATA is the loaded value)
        lw(4, 4, 1),          # x4 = 55
        add(5, 4, 4),         # 110
    ])
    check_regs(dut, {3: 55, 4: 55, 5: 110})


@cocotb.test()
async def test_load_04_pointer_chase(dut):
    """The loaded value is the ADDRESS of the next load."""
    await run(dut, [
        addi(1, 0, 200),
        addi(2, 0, 300),
        sw(2, 0, 1),          # memory[200] = 300  (a "pointer")
        addi(3, 0, 77),
        sw(3, 0, 2),          # memory[300] = 77
        lw(4, 0, 1),          # x4 = 300
        lw(5, 0, 4),          # address comes from x4 right away: x5 = 77
    ])
    check_regs(dut, {4: 300, 5: 77})


@cocotb.test()
async def test_load_05_branch_on_loaded_value(dut):
    """A branch that compares a value loaded just before it.
    (Without the stall, the branch would see the load's ADDRESS, 100, instead of 0.)"""
    await run(dut, [
        addi(1, 0, 100),
        addi(2, 0, 0),
        sw(2, 0, 1),          # memory[100] = 0
        lw(3, 0, 1),          # 12: x3 = 0
        beq(3, 0, 16),        # 16: 0 == 0, taken, to 32
        NOP,                  # 20 (still runs: step 4)
        NOP,                  # 24 (still runs: step 4)
        addi(10, 0, 1),       # 28: skipped
        addi(11, 0, 1),       # 32
    ])
    check_regs(dut, {10: 0, 11: 1})


@cocotb.test()
async def test_load_06_back_to_back_loads(dut):
    """Two loads in a row, then an add using both."""
    await run(dut, [
        addi(1, 0, 100),
        addi(2, 0, 3),
        addi(3, 0, 4),
        sw(2, 0, 1),
        sw(3, 4, 1),
        lw(4, 0, 1),          # x4 = 3
        lw(5, 4, 1),          # x5 = 4
        add(6, 4, 5),         # needs x5 right away (and x4, 2 ahead): 7
    ])
    check_regs(dut, {6: 7})


@cocotb.test()
async def test_load_07_signed_byte(dut):
    """lb (sign-extended) used immediately."""
    await run(dut, [
        addi(1, 0, 100),
        addi(2, 0, -3),
        sw(2, 0, 1),
        lb(3, 0, 1),          # x3 = -3
        addi(4, 3, 10),       # 7
    ])
    check_regs(dut, {3: -3, 4: 7})


@cocotb.test()
async def test_load_08_sum_array(dut):
    """Sum 5 numbers from memory in a loop with no nops (except after the branch)."""
    prog = [addi(1, 0, 100)]                  # x1 = address of the array
    for i, v in enumerate([10, 20, 30, 40, 50]):
        prog += [addi(2, 0, v), sw(2, 4 * i, 1)]
    prog += [
        addi(3, 0, 0),        # sum = 0
        addi(4, 0, 5),        # count = 5
        lw(5, 0, 1),          # loop: x5 = *x1
        add(3, 3, 5),         #       sum += x5   (uses the load immediately)
        addi(1, 1, 4),        #       x1 += 4
        addi(4, 4, -1),       #       count -= 1
        bne(4, 0, -16),       #       back to the lw
        NOP,
        NOP,
    ]
    await run(dut, prog, cycles=400)
    check_regs(dut, {3: 150, 4: 0})
