"""cocotb tests for the whole single-cycle CPU.

Each test:
  1. writes a small program into instruction memory
  2. resets the CPU and runs it for a number of clock cycles
  3. checks the final register (and memory) values

Programs end with halt() (jump to itself forever), so running extra cycles is harmless.
"""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, RisingEdge, Timer

from rv_asm import (
    add, addi, and_, andi, auipc, beq, bge, bgeu, blt, bltu, bne, halt, jal, jalr,
    lb, lbu, lh, lhu, lui, lw, or_, sb, sh, sll, slli, slt, sltu, sra, srai, srl, sub,
    sw, xor,
)

MASK = 0xFFFFFFFF


async def run(dut, program, cycles=100):
    """Load the program, reset, and run."""
    # Tests share one simulation, so clear registers left over from the previous test.
    for r in range(32):
        dut.u_regfile.regs[r].value = 0
    for i, instr in enumerate(program):
        dut.u_imem.mem[i].value = instr & MASK
    for i in range(len(program), len(program) + 4):
        dut.u_imem.mem[i].value = halt()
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
async def test_01_addi(dut):
    """addi: put constants in registers (needs ALU b = immediate, writeback = ALU)."""
    await run(dut, [
        addi(1, 0, 5),        # x1 = 5
        addi(2, 0, -3),       # x2 = -3
        addi(3, 1, 10),       # x3 = x1 + 10 = 15
    ])
    check_regs(dut, {1: 5, 2: -3, 3: 15})


@cocotb.test()
async def test_02_r_type(dut):
    """Register-register math (needs ALU b = rs2)."""
    await run(dut, [
        addi(1, 0, 12),
        addi(2, 0, 5),
        add(3, 1, 2),         # 17
        sub(4, 1, 2),         # 7
        and_(5, 1, 2),        # 12 & 5 = 4
        or_(6, 1, 2),         # 13
        xor(7, 1, 2),         # 9
        sll(8, 1, 2),         # 12 << 5 = 384
        slt(9, 2, 1),         # 5 < 12 = 1
        addi(10, 0, -16),
        sra(11, 10, 2),       # -16 >> 5 (arith) = -1
        srl(12, 10, 2),       # logical
        sltu(13, 10, 1),      # 0xfffffff0 < 12 unsigned? no = 0
        slli(14, 2, 3),       # 40
        srai(15, 10, 2),      # -4
        andi(16, 1, 6),       # 4
    ])
    check_regs(dut, {3: 17, 4: 7, 5: 4, 6: 13, 7: 9, 8: 384, 9: 1, 11: -1,
                     12: 0xFFFFFFF0 >> 5, 13: 0, 14: 40, 15: -4, 16: 4})


@cocotb.test()
async def test_03_lui_auipc(dut):
    """lui (ALU a = 0) and auipc (ALU a = PC)."""
    await run(dut, [
        lui(1, 0x12345000),           # x1 = 0x12345000
        addi(1, 1, 0x678),            # x1 = 0x12345678   (how big constants are built)
        auipc(2, 0x00001000),         # at PC 8:  x2 = 8 + 0x1000
    ])
    check_regs(dut, {1: 0x12345678, 2: 0x1008})


@cocotb.test()
async def test_04_load_store(dut):
    """sw/lw and byte/half versions (needs writeback = memory)."""
    await run(dut, [
        addi(1, 0, 100),              # x1 = base address 100
        lui(2, 0x80000000),
        addi(2, 2, -1),               # x2 = 0x7fffffff
        sw(2, 0, 1),                  # mem[100] = x2
        lw(3, 0, 1),                  # x3 = mem[100]
        addi(4, 0, -2),               # x4 = 0xfffffffe
        sb(4, 8, 1),                  # byte at 108 = 0xfe
        lb(5, 8, 1),                  # sign-extended: -2
        lbu(6, 8, 1),                 # zero-extended: 254
        sh(4, 12, 1),                 # half at 112 = 0xfffe
        lh(7, 12, 1),                 # -2
        lhu(8, 12, 1),                # 65534
        sw(2, -4, 1),                 # negative offset: mem[96]
        lw(9, -4, 1),
    ])
    check_regs(dut, {3: 0x7FFFFFFF, 5: -2, 6: 254, 7: -2, 8: 65534, 9: 0x7FFFFFFF})


@cocotb.test()
async def test_05_beq_bne(dut):
    """beq/bne (needs branch logic and PC + imm)."""
    await run(dut, [
        addi(1, 0, 3),
        addi(2, 0, 3),
        beq(1, 2, 8),                 # equal -> skip next instruction
        addi(10, 0, 99),              #   (skipped)
        addi(11, 0, 1),
        bne(1, 2, 8),                 # equal -> don't jump
        addi(12, 0, 1),               #   (runs)
        addi(13, 0, 1),
    ])
    check_regs(dut, {10: 0, 11: 1, 12: 1, 13: 1})


@cocotb.test()
async def test_06_loop(dut):
    """The 1+2+3+4+5 loop: a backwards branch."""
    await run(dut, [
        addi(1, 0, 0),                # sum = 0
        addi(2, 0, 5),                # i = 5
        add(1, 1, 2),                 # loop: sum += i
        addi(2, 2, -1),               #       i -= 1
        bne(2, 0, -8),                #       if i != 0 goto loop
    ])
    check_regs(dut, {1: 15, 2: 0})


@cocotb.test()
async def test_07_all_branches(dut):
    """blt/bge/bltu/bgeu, signed vs unsigned. Each taken branch skips a 'fail' marker."""
    await run(dut, [
        addi(1, 0, -1),               # x1 = -1 (0xffffffff)
        addi(2, 0, 1),                # x2 = 1
        blt(1, 2, 8),                 # -1 < 1 signed: taken
        addi(10, 0, 1),
        bge(2, 1, 8),                 # 1 >= -1 signed: taken
        addi(11, 0, 1),
        bltu(2, 1, 8),                # 1 < 0xffffffff unsigned: taken
        addi(12, 0, 1),
        bgeu(1, 2, 8),                # 0xffffffff >= 1 unsigned: taken
        addi(13, 0, 1),
        blt(2, 1, 8),                 # 1 < -1? not taken
        addi(14, 0, 1),               #   runs
        bltu(1, 2, 8),                # 0xffffffff < 1 unsigned? not taken
        addi(15, 0, 1),               #   runs
    ])
    check_regs(dut, {10: 0, 11: 0, 12: 0, 13: 0, 14: 1, 15: 1})


@cocotb.test()
async def test_08_function_call(dut):
    """jal calls a function, jalr returns. rd gets PC + 4."""
    await run(dut, [
        addi(10, 0, 7),               # 0:  argument = 7
        jal(1, 12),                   # 4:  call function at 16, x1 = 8
        addi(11, 10, 0),              # 8:  after return: x11 = result
        halt(),                       # 12
        add(10, 10, 10),              # 16: function: x10 = x10 * 2
        jalr(0, 1, 0),                # 20: return to x1
    ])
    check_regs(dut, {1: 8, 10: 14, 11: 14})
