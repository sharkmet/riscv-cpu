"""cocotb tests for the control decoder.

For every RV32I instruction we build the real 32-bit encoding (rv_asm.py),
feed it in, and compare ALL control outputs against the expected values.
Signals not mentioned in `expect(...)` must be 0.
"""

import random

import cocotb
from cocotb.triggers import Timer

import rv_asm as A

ALU = {"ADD": 0b0000, "SUB": 0b1000, "SLL": 0b0001, "SLT": 0b0010, "SLTU": 0b0011,
       "XOR": 0b0100, "SRL": 0b0101, "SRA": 0b1101, "OR": 0b0110, "AND": 0b0111}
A_RS1, A_PC, A_ZERO = 0, 1, 2
WB_ALU, WB_MEM, WB_PC4 = 0, 1, 2

SIGNALS = ["reg_write", "alu_src_a", "alu_src_b", "alu_op", "mem_read",
           "mem_write", "wb_sel", "branch", "jal", "jalr"]


def expect(**kw):
    """All control signals default to 0; override the ones that should be set."""
    e = {s: 0 for s in SIGNALS}
    e.update(kw)
    return e


async def check(dut, instr, exp, label, fields=None):
    dut.instr.value = instr
    await Timer(1, unit="ns")
    wrong = []
    for sig, want in exp.items():
        got = int(getattr(dut, sig).value)
        if got != want:
            wrong.append(f"{sig}={got} (expected {want})")
    for sig, want in (fields or {}).items():
        got = int(getattr(dut, sig).value)
        if got != want:
            wrong.append(f"{sig}={got} (expected {want})")
    assert not wrong, f"{label} [0x{instr:08x}]: " + ", ".join(wrong)


@cocotb.test()
async def test_fields(dut):
    """rs1, rs2, rd and funct3 come straight out of the instruction."""
    rng = random.Random(1)
    for _ in range(200):
        rd, rs1, rs2 = rng.randrange(32), rng.randrange(32), rng.randrange(32)
        name, (f7, f3) = rng.choice(list(A.R_OPS.items()))
        await check(dut, A.r_type(f7, rs2, rs1, f3, rd), {}, name,
                    fields={"rd": rd, "rs1": rs1, "rs2": rs2, "funct3": f3})


@cocotb.test()
async def test_r_type(dut):
    """add, sub, and, ... : rd = rs1 OP rs2"""
    for name, (f7, f3) in A.R_OPS.items():
        exp = expect(reg_write=1, alu_op=ALU[name.upper()])
        await check(dut, A.r_type(f7, 3, 2, f3, 1), exp, name)


@cocotb.test()
async def test_load(dut):
    """lb, lh, lw, lbu, lhu : rd = memory[rs1 + imm]"""
    for name, f3 in A.LOADS.items():
        for imm in (0, 8, -4, 2047, -2048):
            exp = expect(reg_write=1, alu_src_b=1, alu_op=ALU["ADD"], mem_read=1, wb_sel=WB_MEM)
            await check(dut, A.i_type(imm, 2, f3, 1, A.OP_LOAD), exp, f"{name} imm={imm}")


@cocotb.test()
async def test_i_alu(dut):
    """addi, andi, slli, srai, ... : rd = rs1 OP imm"""
    names = {"addi": "ADD", "slti": "SLT", "sltiu": "SLTU", "xori": "XOR", "ori": "OR", "andi": "AND"}
    # Negative immediates set bit 30. That must NOT turn addi into SUB.
    for name, f3 in A.I_OPS.items():
        for imm in (0, 1, 10, -1, -2048, 2047, -1024):
            exp = expect(reg_write=1, alu_src_b=1, alu_op=ALU[names[name]])
            await check(dut, A.i_type(imm, 2, f3, 1, A.OP_IMM), exp, f"{name} imm={imm}")
    shifts = {"slli": "SLL", "srli": "SRL", "srai": "SRA"}
    for name, (f7, f3) in A.SHIFT_I_OPS.items():
        for shamt in (0, 1, 5, 31):
            instr = A.i_type((f7 << 5) | shamt, 2, f3, 1, A.OP_IMM)
            exp = expect(reg_write=1, alu_src_b=1, alu_op=ALU[shifts[name]])
            await check(dut, instr, exp, f"{name} shamt={shamt}")


@cocotb.test()
async def test_store(dut):
    """sb, sh, sw : memory[rs1 + imm] = rs2"""
    for name, f3 in A.STORES.items():
        for imm in (0, 8, -4, 2047, -2048):
            exp = expect(alu_src_b=1, alu_op=ALU["ADD"], mem_write=1)
            await check(dut, A.s_type(imm, 3, 2, f3), exp, f"{name} imm={imm}")


@cocotb.test()
async def test_branch(dut):
    """beq, bne, blt, bge, bltu, bgeu : compare rs1 and rs2"""
    ops = {"beq": "SUB", "bne": "SUB", "blt": "SLT", "bge": "SLT", "bltu": "SLTU", "bgeu": "SLTU"}
    for name, f3 in A.BRANCHES.items():
        for imm in (8, -8, 4094, -4096):
            exp = expect(alu_op=ALU[ops[name]], branch=1)
            await check(dut, A.b_type(imm, 3, 2, f3), exp, f"{name} imm={imm}")


@cocotb.test()
async def test_lui(dut):
    """lui : rd = 0 + imm"""
    exp = expect(reg_write=1, alu_src_a=A_ZERO, alu_src_b=1, alu_op=ALU["ADD"])
    for v in (0x12345000, 0xFFFFF000, 0):
        await check(dut, A.u_type(v, 5, A.OP_LUI), exp, f"lui 0x{v:08x}")


@cocotb.test()
async def test_auipc(dut):
    """auipc : rd = PC + imm"""
    exp = expect(reg_write=1, alu_src_a=A_PC, alu_src_b=1, alu_op=ALU["ADD"])
    for v in (0x12345000, 0xFFFFF000, 0):
        await check(dut, A.u_type(v, 5, A.OP_AUIPC), exp, f"auipc 0x{v:08x}")


@cocotb.test()
async def test_jal(dut):
    """jal : rd = PC + 4, jump to PC + imm"""
    exp = expect(reg_write=1, alu_src_a=A_PC, alu_src_b=1, alu_op=ALU["ADD"], wb_sel=WB_PC4, jal=1)
    for imm in (16, -16, 2048, -(1 << 20)):
        await check(dut, A.j_type(imm, 1), exp, f"jal imm={imm}")


@cocotb.test()
async def test_jalr(dut):
    """jalr : rd = PC + 4, jump to rs1 + imm"""
    exp = expect(reg_write=1, alu_src_b=1, alu_op=ALU["ADD"], wb_sel=WB_PC4, jalr=1)
    for imm in (0, 4, -4, 2047, -2048):
        await check(dut, A.i_type(imm, 1, 0, 0, A.OP_JALR), exp, f"jalr imm={imm}")


@cocotb.test()
async def test_unknown_is_safe(dut):
    """An invalid opcode must not write registers or memory."""
    exp = expect()
    await check(dut, 0x00000000, exp, "all-zero instruction")
    await check(dut, 0xFFFFFFFF, exp, "all-ones instruction")
