"""Tests for the pipelined CPU, STEP 1 (no hazard handling yet).

Every program is written with spaced(): each instruction is followed by 3 nops.
That keeps dependent instructions far enough apart that step 1 works without
any hazard hardware. (Steps 2-4 add that hardware, and then the nops can go.)

Because of the spacing, each "line" of a program is 4 instructions = 16 bytes,
so branch and jump offsets are written as  STEP * n  ("n lines away").
"""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, Timer

from rv_asm import (
    add, addi, auipc, beq, bge, bgeu, blt, bltu, bne, halt, jal, jalr,
    lb, lbu, lh, lhu, lui, lw, sb, sh, sub, sw,
)

MASK = 0xFFFFFFFF
NOP = 0x00000013
STEP = 16          # bytes per spaced line: 1 instruction + 3 nops


def spaced(*instrs):
    out = []
    for i in instrs:
        out += [i, NOP, NOP, NOP]
    return out


async def run(dut, program, cycles=300):
    for r in range(32):
        dut.u_regfile.regs[r].value = 0
    for i, instr in enumerate(program):
        dut.u_imem.mem[i].value = instr & MASK
    for i in range(len(program), len(program) + 8):
        dut.u_imem.mem[i].value = halt() if i == len(program) else NOP
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.rst.value = 1
    await ClockCycles(dut.clk, 2)
    dut.rst.value = 0
    await ClockCycles(dut.clk, cycles)
    await Timer(1, unit="ns")


def reg(dut, n):
    return int(dut.u_regfile.regs[n].value) & MASK


def check_regs(dut, expected):
    wrong = [
        f"x{r} = 0x{reg(dut, r):08x} ({reg(dut, r)}), expected 0x{v & MASK:08x} ({v})"
        for r, v in expected.items() if reg(dut, r) != v & MASK
    ]
    assert not wrong, "\n".join(wrong)


@cocotb.test()
async def test_01_independent(dut):
    """Instructions that don't depend on each other: no nops needed even in step 1."""
    await run(dut, [addi(1, 0, 1), addi(2, 0, 2), addi(3, 0, 3), addi(4, 0, -4), lui(5, 0x12345000)])
    check_regs(dut, {1: 1, 2: 2, 3: 3, 4: -4, 5: 0x12345000})


@cocotb.test()
async def test_02_dependent_spaced(dut):
    """Dependent instructions, kept 3 nops apart."""
    await run(dut, spaced(
        addi(1, 0, 12),
        addi(2, 0, 5),
        add(3, 1, 2),          # 17
        sub(4, 3, 2),          # 12
        lui(5, 0x12345000),
        addi(5, 5, 0x678),     # 0x12345678
        auipc(6, 0),           # PC of this instruction = 6 lines * 16 = 96
    ))
    check_regs(dut, {3: 17, 4: 12, 5: 0x12345678, 6: 96})


@cocotb.test()
async def test_03_load_store(dut):
    """Stores and loads, all sizes."""
    await run(dut, spaced(
        addi(1, 0, 100),
        addi(2, 0, -2),            # 0xfffffffe
        sw(2, 0, 1),
        lw(3, 0, 1),               # 0xfffffffe
        sb(2, 8, 1),
        lb(4, 8, 1),               # -2
        lbu(5, 8, 1),              # 254
        sh(2, 12, 1),
        lh(6, 12, 1),              # -2
        lhu(7, 12, 1),             # 65534
    ))
    check_regs(dut, {3: 0xFFFFFFFE, 4: -2, 5: 254, 6: -2, 7: 65534})


@cocotb.test()
async def test_04_branches(dut):
    """Taken branches skip one line; not-taken ones fall through."""
    await run(dut, spaced(
        addi(1, 0, -1),
        addi(2, 0, 1),
        beq(1, 1, STEP * 2), addi(10, 0, 1),     # taken: x10 stays 0
        bne(1, 2, STEP * 2), addi(11, 0, 1),     # taken
        blt(1, 2, STEP * 2), addi(12, 0, 1),     # taken (signed -1 < 1)
        bge(2, 1, STEP * 2), addi(13, 0, 1),     # taken
        bltu(2, 1, STEP * 2), addi(14, 0, 1),    # taken (unsigned 1 < 0xffffffff)
        bgeu(1, 2, STEP * 2), addi(15, 0, 1),    # taken
        beq(1, 2, STEP * 2), addi(16, 0, 1),     # NOT taken: x16 = 1
        blt(2, 1, STEP * 2), addi(17, 0, 1),     # NOT taken: x17 = 1
    ))
    check_regs(dut, {10: 0, 11: 0, 12: 0, 13: 0, 14: 0, 15: 0, 16: 1, 17: 1})


@cocotb.test()
async def test_05_loop(dut):
    """1 + 2 + 3 + 4 + 5 with a backwards branch."""
    await run(dut, spaced(
        addi(1, 0, 0),
        addi(2, 0, 5),
        add(1, 1, 2),              # loop:
        addi(2, 2, -1),
        bne(2, 0, -STEP * 2),      # back 2 lines to "loop"
    ))
    check_regs(dut, {1: 15, 2: 0})


@cocotb.test()
async def test_06_function_call(dut):
    """jal calls, jalr returns."""
    await run(dut, spaced(
        addi(10, 0, 7),            # line 0
        jal(1, STEP * 3),          # line 1: call line 4, x1 = return address (line 1 + 4 bytes)
        addi(11, 10, 0),           # line 2: x11 = result
        halt(),                    # line 3
        add(10, 10, 10),           # line 4: function body
        jalr(0, 1, 0),             # line 5: return to x1 (jal's first nop, then line 2)
    ))
    check_regs(dut, {1: STEP * 1 + 4, 10: 14, 11: 14})
