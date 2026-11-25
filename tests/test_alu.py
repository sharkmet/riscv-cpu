"""cocotb tests for the ALU.

Each test drives inputs, waits a moment for the combinational logic to
settle, then compares against a Python reference model.
"""

import random

import cocotb
from cocotb.triggers import Timer

MASK = 0xFFFFFFFF

OPS = {
    "ADD": 0b0000,
    "SUB": 0b1000,
    "SLL": 0b0001,
    "SLT": 0b0010,
    "SLTU": 0b0011,
    "XOR": 0b0100,
    "SRL": 0b0101,
    "SRA": 0b1101,
    "OR": 0b0110,
    "AND": 0b0111,
}


def to_signed(x):
    return x - (1 << 32) if x & 0x80000000 else x


def ref_model(op, a, b):
    """What the ALU should output, computed in Python."""
    sh = b & 0x1F
    if op == "ADD":
        return (a + b) & MASK
    if op == "SUB":
        return (a - b) & MASK
    if op == "SLL":
        return (a << sh) & MASK
    if op == "SLT":
        return int(to_signed(a) < to_signed(b))
    if op == "SLTU":
        return int(a < b)
    if op == "XOR":
        return a ^ b
    if op == "SRL":
        return a >> sh
    if op == "SRA":
        return (to_signed(a) >> sh) & MASK
    if op == "OR":
        return a | b
    if op == "AND":
        return a & b
    raise ValueError(op)


EDGE_VALUES = [0, 1, 2, 31, 32, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF, 0xDEADBEEF]


async def check(dut, op, a, b):
    dut.a.value = a
    dut.b.value = b
    dut.alu_op.value = OPS[op]
    await Timer(1, unit="ns")
    got = dut.result.value.to_unsigned()
    exp = ref_model(op, a, b)
    assert got == exp, f"{op}: a=0x{a:08x} b=0x{b:08x} -> got 0x{got:08x}, expected 0x{exp:08x}"
    assert dut.zero.value == int(exp == 0), f"{op}: zero flag wrong for result 0x{exp:08x}"


def make_op_test(op):
    async def _test(dut):
        # Edge cases first: these catch most sign and overflow bugs.
        for a in EDGE_VALUES:
            for b in EDGE_VALUES:
                await check(dut, op, a, b)
        # Then random values.
        rng = random.Random(1234)
        for _ in range(500):
            await check(dut, op, rng.getrandbits(32), rng.getrandbits(32))

    _test.__name__ = _test.__qualname__ = f"test_{op.lower()}"
    return cocotb.test()(_test)


# One test per op, so the results show exactly which ones you still need.
for _op in OPS:
    globals()[f"test_{_op.lower()}"] = make_op_test(_op)
