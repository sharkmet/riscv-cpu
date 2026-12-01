"""Count cycles for each riscv-test on whichever CPU is the toplevel.

Counts clock cycles from reset release until the program stores its result to
TOHOST. Results are written to perf_<toplevel>.json; perf_report.py compares
the two CPUs and computes CPI.

The single-cycle CPU runs exactly 1 instruction per cycle, so its cycle count
is also the number of instructions the program executes.
"""

import json
import pathlib

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, RisingEdge

from test_riscv_tests import DATA_BASE, HEX_DIR, NOP, TESTS, TOHOST, read_hex

MAX_CYCLES = 20000


async def count_cycles(dut, name):
    text = read_hex(HEX_DIR / f"{name}.text.hex")
    data = read_hex(HEX_DIR / f"{name}.data.hex")
    for i, w in enumerate(text):
        dut.u_imem.mem[i].value = w
    for i in range(len(text), len(text) + 8):
        dut.u_imem.mem[i].value = NOP
    for i, w in enumerate(data):
        dut.u_dmem.mem[DATA_BASE // 4 + i].value = w
    dut.u_dmem.mem[TOHOST // 4].value = 0
    for r in range(32):
        dut.u_regfile.regs[r].value = 0

    dut.rst.value = 1
    await ClockCycles(dut.clk, 2)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    for cycle in range(1, MAX_CYCLES + 1):
        await RisingEdge(dut.clk)
        if int(dut.u_dmem.we.value) and int(dut.u_dmem.addr.value) == TOHOST:
            result = int(dut.u_dmem.wdata.value)
            assert result == 1, f"{name}: failed (case {result >> 1})"
            return cycle
    raise AssertionError(f"{name}: timed out")


@cocotb.test()
async def perf(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    results = {}
    for name in TESTS:
        results[name] = await count_cycles(dut, name)
        dut._log.info(f"{name:8s} {results[name]:6d} cycles")
    out = pathlib.Path(__file__).parent / f"perf_{dut._name}.json"
    out.write_text(json.dumps(results, indent=1))
    dut._log.info(f"wrote {out.name}")
