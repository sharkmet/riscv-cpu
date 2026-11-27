"""A tiny RV32I assembler for tests: builds 32-bit instructions from fields.

Example:  asm.addi(rd=1, rs1=2, imm=10)  ->  0x00a10093
"""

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
    return (x >> lo) & ((1 << (hi - lo + 1)) - 1)


def r_type(f7, rs2, rs1, f3, rd, op=OP_REG):
    return (f7 << 25) | (rs2 << 20) | (rs1 << 15) | (f3 << 12) | (rd << 7) | op


def i_type(imm, rs1, f3, rd, op):
    return (bits(imm, 11, 0) << 20) | (rs1 << 15) | (f3 << 12) | (rd << 7) | op


def s_type(imm, rs2, rs1, f3, op=OP_STORE):
    return (bits(imm, 11, 5) << 25) | (rs2 << 20) | (rs1 << 15) | (f3 << 12) | (bits(imm, 4, 0) << 7) | op


def b_type(imm, rs2, rs1, f3, op=OP_BRANCH):
    return (
        (bits(imm, 12, 12) << 31) | (bits(imm, 10, 5) << 25) | (rs2 << 20) | (rs1 << 15)
        | (f3 << 12) | (bits(imm, 4, 1) << 8) | (bits(imm, 11, 11) << 7) | op
    )


def u_type(imm, rd, op):
    return (bits(imm, 31, 12) << 12) | (rd << 7) | op


def j_type(imm, rd, op=OP_JAL):
    return (
        (bits(imm, 20, 20) << 31) | (bits(imm, 10, 1) << 21) | (bits(imm, 11, 11) << 20)
        | (bits(imm, 19, 12) << 12) | (rd << 7) | op
    )


# name: (funct7, funct3) for R-type
R_OPS = {
    "add": (0b0000000, 0b000), "sub": (0b0100000, 0b000),
    "sll": (0b0000000, 0b001), "slt": (0b0000000, 0b010),
    "sltu": (0b0000000, 0b011), "xor": (0b0000000, 0b100),
    "srl": (0b0000000, 0b101), "sra": (0b0100000, 0b101),
    "or": (0b0000000, 0b110), "and": (0b0000000, 0b111),
}

# name: funct3 for I-type ALU ops (shifts handled separately)
I_OPS = {"addi": 0b000, "slti": 0b010, "sltiu": 0b011, "xori": 0b100, "ori": 0b110, "andi": 0b111}
SHIFT_I_OPS = {"slli": (0b0000000, 0b001), "srli": (0b0000000, 0b101), "srai": (0b0100000, 0b101)}

LOADS = {"lb": 0b000, "lh": 0b001, "lw": 0b010, "lbu": 0b100, "lhu": 0b101}
STORES = {"sb": 0b000, "sh": 0b001, "sw": 0b010}
BRANCHES = {"beq": 0b000, "bne": 0b001, "blt": 0b100, "bge": 0b101, "bltu": 0b110, "bgeu": 0b111}


# ---------------------------------------------------------------------------
# Readable helpers, so test programs look like assembly.
#   addi(1, 0, 5)  is  addi x1, x0, 5
# ---------------------------------------------------------------------------

def _r(name):
    f7, f3 = R_OPS[name]
    return lambda rd, rs1, rs2: r_type(f7, rs2, rs1, f3, rd)


add, sub, sll, slt, sltu = _r("add"), _r("sub"), _r("sll"), _r("slt"), _r("sltu")
xor, srl, sra, or_, and_ = _r("xor"), _r("srl"), _r("sra"), _r("or"), _r("and")


def _i(name):
    return lambda rd, rs1, imm: i_type(imm, rs1, I_OPS[name], rd, OP_IMM)


addi, slti, sltiu, xori, ori, andi = (_i(n) for n in ("addi", "slti", "sltiu", "xori", "ori", "andi"))


def _sh(name):
    f7, f3 = SHIFT_I_OPS[name]
    return lambda rd, rs1, shamt: i_type((f7 << 5) | shamt, rs1, f3, rd, OP_IMM)


slli, srli, srai = _sh("slli"), _sh("srli"), _sh("srai")


def _ld(name):
    return lambda rd, imm, rs1: i_type(imm, rs1, LOADS[name], rd, OP_LOAD)


lb, lh, lw, lbu, lhu = (_ld(n) for n in ("lb", "lh", "lw", "lbu", "lhu"))


def _st(name):
    return lambda rs2, imm, rs1: s_type(imm, rs2, rs1, STORES[name])


sb, sh, sw = (_st(n) for n in ("sb", "sh", "sw"))


def _br(name):
    return lambda rs1, rs2, offset: b_type(offset, rs2, rs1, BRANCHES[name])


beq, bne, blt, bge, bltu, bgeu = (_br(n) for n in ("beq", "bne", "blt", "bge", "bltu", "bgeu"))


def lui(rd, value):
    return u_type(value, rd, OP_LUI)


def auipc(rd, value):
    return u_type(value, rd, OP_AUIPC)


def jal(rd, offset):
    return j_type(offset, rd)


def jalr(rd, rs1, imm):
    return i_type(imm, rs1, 0, rd, OP_JALR)


def halt():
    """jal x0, 0: jump to itself forever. Marks the end of a test program."""
    return jal(0, 0)
