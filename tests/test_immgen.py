"""cocotb tests for the immediate generator.

The encode_* functions below build real RV32I instructions in Python (like a
tiny assembler). We put a known immediate in, feed the 32-bit instruction to
the hardware, and check the same immediate comes back out.
"""

import random

import cocotb
from cocotb.triggers import Timer

MASK = 0xFFFFFFFF

OP_REG = 0b0110011
OP_IMM = 0b0010011
OP_LOAD = 0b0000011
OP_JALR = 0b1100111
OP_STORE = 0b0100011
OP_BRANCH = 0b1100011
OP_LUI = 0b0110111
OP_AUIPC = 0b0010111
OP_JAL = 0b1101111


def bits(x, hi, lo):
    """Return bits hi..lo of x (like x[hi:lo] in Verilog)."""
    return (x >> lo) & ((1 << (hi - lo + 1)) - 1)


def encode_i(op, imm, rd=1, rs1=2, f3=0):
    return (bits(imm, 11, 0) << 20) | (rs1 << 15) | (f3 << 12) | (rd << 7) | op


def encode_s(imm, rs1=2, rs2=3, f3=2):
    return (
        (bits(imm, 11, 5) << 25) | (rs2 << 20) | (rs1 << 15) | (f3 << 12)
        | (bits(imm, 4, 0) << 7) | OP_STORE
    )


def encode_b(imm, rs1=2, rs2=3, f3=0):
    return (
        (bits(imm, 12, 12) << 31) | (bits(imm, 10, 5) << 25) | (rs2 << 20)
        | (rs1 << 15) | (f3 << 12) | (bits(imm, 4, 1) << 8)
        | (bits(imm, 11, 11) << 7) | OP_BRANCH
    )


def encode_u(op, imm, rd=1):
    return (bits(imm, 31, 12) << 12) | (rd << 7) | op


def encode_j(imm, rd=1):
    return (
        (bits(imm, 20, 20) << 31) | (bits(imm, 10, 1) << 21)
        | (bits(imm, 11, 11) << 20) | (bits(imm, 19, 12) << 12) | (rd << 7) | OP_JAL
    )


async def check(dut, instr, expected, label):
    dut.instr.value = instr & MASK
    await Timer(1, unit="ns")
    got = dut.imm.value.to_unsigned()
    exp = expected & MASK
    assert got == exp, (
        f"{label}: instr=0x{instr & MASK:08x} -> imm 0x{got:08x}, expected 0x{exp:08x} ({expected})"
    )


@cocotb.test()
async def test_i_type(dut):
    """addi / lw / jalr: 12-bit signed immediate."""
    # Real instruction: addi x1, x2, 10  ->  0x00a10093
    await check(dut, 0x00A10093, 10, "addi x1,x2,10")
    rng = random.Random(1)
    edges = [0, 1, -1, 2047, -2048]
    for op in (OP_IMM, OP_LOAD, OP_JALR):
        for imm in edges + [rng.randint(-2048, 2047) for _ in range(300)]:
            await check(dut, encode_i(op, imm), imm, f"I-type op=0b{op:07b} imm={imm}")


@cocotb.test()
async def test_s_type(dut):
    """sw / sh / sb: 12-bit signed immediate split into two pieces."""
    # Real instruction: sw x4, 8(x2)  ->  0x00412423
    await check(dut, 0x00412423, 8, "sw x4,8(x2)")
    rng = random.Random(2)
    for imm in [0, 1, -1, 2047, -2048, 31, 32] + [rng.randint(-2048, 2047) for _ in range(300)]:
        await check(dut, encode_s(imm), imm, f"S-type imm={imm}")


@cocotb.test()
async def test_b_type(dut):
    """beq / bne / ...: 13-bit signed, always even, scrambled."""
    # Real instruction: beq x1, x2, +8  ->  0x00208463
    await check(dut, 0x00208463, 8, "beq x1,x2,+8")
    rng = random.Random(3)
    for imm in [0, 2, -2, 4094, -4096, 2048, -2048] + [rng.randint(-2048, 2047) * 2 for _ in range(300)]:
        await check(dut, encode_b(imm), imm, f"B-type imm={imm}")


@cocotb.test()
async def test_u_type(dut):
    """lui / auipc: upper 20 bits, lower 12 bits zero."""
    # Real instruction: lui x5, 0x12345  ->  0x123452b7
    await check(dut, 0x123452B7, 0x12345000, "lui x5,0x12345")
    rng = random.Random(4)
    for op in (OP_LUI, OP_AUIPC):
        for v in [0, 0xFFFFF000, 0x80000000, 0x00001000] + [rng.getrandbits(32) for _ in range(300)]:
            await check(dut, encode_u(op, v), v & 0xFFFFF000, f"U-type op=0b{op:07b} value=0x{v:08x}")


@cocotb.test()
async def test_j_type(dut):
    """jal: 21-bit signed, always even, scrambled."""
    # Real instruction: jal x1, +16  ->  0x010000ef
    await check(dut, 0x010000EF, 16, "jal x1,+16")
    rng = random.Random(5)
    edges = [0, 2, -2, (1 << 20) - 2, -(1 << 20), 2048, -2048]
    for imm in edges + [rng.randint(-(1 << 19), (1 << 19) - 1) * 2 for _ in range(300)]:
        await check(dut, encode_j(imm), imm, f"J-type imm={imm}")


@cocotb.test()
async def test_r_type_zero(dut):
    """R-type (add, sub, ...) has no immediate: output must be 0."""
    # add x7, x3, x5  ->  0x005183b3
    await check(dut, 0x005183B3, 0, "add x7,x3,x5")
