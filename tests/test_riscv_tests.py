"""Run the official RISC-V compliance tests (riscv-tests, rv32ui) on the CPU.

Each test is a program from the RISC-V organization that checks one instruction
against many tricky cases. When it finishes it stores a result to the TOHOST
address in data memory:
    1                    -> PASS
    (n << 1) | 1, n > 0  -> FAIL at test case n (look for TEST_CASE n in the .S file)

The programs are prebuilt into riscv-tests/hex/ (see riscv-tests/build.py).
"""

import pathlib

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles

HEX_DIR = pathlib.Path(__file__).resolve().parent.parent / "riscv-tests" / "hex"
DATA_BASE = 0x2000          # where the linker puts .data (see riscv-tests/env/link.ld)
TOHOST = 0x3FFC             # see riscv-tests/env/riscv_test.h
MAX_CYCLES = 20000
NOP = 0x00000013

TESTS = [
    "simple", "add", "addi", "and", "andi", "auipc",
    "beq", "bge", "bgeu", "blt", "bltu", "bne",
    "jal", "jalr", "lb", "lbu", "lh", "lhu", "lw", "ld_st", "lui",
    "or", "ori", "sb", "sh", "sw", "st_ld",
    "sll", "slli", "slt", "slti", "sltiu", "sltu",
    "sra", "srai", "srl", "srli", "sub", "xor", "xori",
]


def read_hex(path):
    return [int(line, 16) for line in path.read_text().split()]


async def run_test(dut, name):
    text = read_hex(HEX_DIR / f"{name}.text.hex")
    data = read_hex(HEX_DIR / f"{name}.data.hex")

    # Load the program and its data; clear anything left by the previous test.
    for i, w in enumerate(text):
        dut.u_imem.mem[i].value = w
    for i in range(len(text), len(text) + 8):
        dut.u_imem.mem[i].value = NOP
    for i, w in enumerate(data):
        dut.u_dmem.mem[DATA_BASE // 4 + i].value = w
    dut.u_dmem.mem[TOHOST // 4].value = 0
    for r in range(32):
        dut.u_regfile.regs[r].value = 0

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.rst.value = 1
    await ClockCycles(dut.clk, 2)
    dut.rst.value = 0

    for _ in range(MAX_CYCLES // 50):
        await ClockCycles(dut.clk, 50)
        result = int(dut.u_dmem.mem[TOHOST // 4].value)
        if result != 0:
            break
    else:
        pc = int(dut.pc.value)
        raise AssertionError(
            f"{name}: timed out after {MAX_CYCLES} cycles without reporting a result "
            f"(PC = 0x{pc:08x}). The program probably jumped somewhere wrong or a store failed."
        )

    assert result == 1, (
        f"{name}: FAILED at test case {result >> 1}. "
        f"Look for TEST_CASE {result >> 1} (or TEST_..._OP( {result >> 1}, ...) "
        f"in riscv-tests isa/rv64ui/{name}.S to see what it checks."
    )


def make_test(name):
    async def _test(dut):
        await run_test(dut, name)

    _test.__name__ = _test.__qualname__ = f"rv32ui_{name}"
    _test.__doc__ = f"riscv-tests rv32ui-{name}"
    return cocotb.test()(_test)


for _name in TESTS:
    globals()[f"rv32ui_{_name}"] = make_test(_name)
