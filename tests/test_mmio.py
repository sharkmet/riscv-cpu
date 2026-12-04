"""Tests for memory-mapped I/O on the pipelined CPU.
The Makefile sets UART_CLKS_PER_BIT = 8 so the UART is fast in simulation."""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, Timer

from rv_asm import addi, bne, halt, lui, lw, sub, sw
from test_pipe import check_regs
from uart_monitor import receive_text

CLKS_PER_BIT = 8
UART = 0x10000000      # x10 holds this in the programs below


def print_char(ch):
    """Wait until the UART isn't busy, then send one character (uses x11, x12)."""
    return [
        lw(11, 4, 10),        # x11 = UART status
        bne(11, 0, -4),       # busy? check again
        addi(12, 0, ord(ch)),
        sw(12, 0, 10),        # send it
    ]


async def start(dut, program):
    for r in range(32):
        dut.u_regfile.regs[r].value = 0
    for i, instr in enumerate(program):
        dut.u_imem.mem[i].value = instr & 0xFFFFFFFF
    for i in range(len(program), len(program) + 8):
        dut.u_imem.mem[i].value = halt() if i == len(program) else 0x13
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.rst.value = 1
    await ClockCycles(dut.clk, 2)
    dut.rst.value = 0


@cocotb.test(timeout_time=100, timeout_unit="us")
async def test_mmio_01_one_char(dut):
    """A single store to 0x1000_0000 sends one character out the UART."""
    prog = [lui(10, UART), addi(12, 0, ord("A")), sw(12, 0, 10)]
    rx = cocotb.start_soon(receive_text(dut.clk, dut.uart_txd, CLKS_PER_BIT, 1))
    await start(dut, prog)
    got = await rx
    assert got == "A", f"UART sent {got!r}, expected 'A'"


@cocotb.test(timeout_time=100, timeout_unit="us")
async def test_mmio_02_hello(dut):
    """Print a string, waiting on the busy bit between characters."""
    message = "Hello, RISC-V!\n"
    prog = [lui(10, UART)]
    for ch in message:
        prog += print_char(ch)
    rx = cocotb.start_soon(receive_text(dut.clk, dut.uart_txd, CLKS_PER_BIT, len(message)))
    await start(dut, prog)
    got = await rx
    assert got == message, f"UART sent {got!r}, expected {message!r}"


@cocotb.test(timeout_time=100, timeout_unit="us")
async def test_mmio_03_status_busy(dut):
    """Right after sending, the status register reads busy = 1."""
    await start(dut, [
        lui(10, UART),
        addi(12, 0, ord("x")),
        sw(12, 0, 10),
        lw(5, 4, 10),         # status right after the send: busy
    ])
    await ClockCycles(dut.clk, 30)
    await Timer(1, unit="ns")
    check_regs(dut, {5: 1})


@cocotb.test(timeout_time=100, timeout_unit="us")
async def test_mmio_04_io_store_skips_memory(dut):
    """A store to the UART must NOT also write data memory.
    (0x1000_0000 would land on data memory address 0 if it weren't blocked.)"""
    await start(dut, [
        addi(1, 0, 123),
        sw(1, 0, 0),          # data memory[0] = 123
        lui(10, UART),
        addi(12, 0, ord("z")),
        sw(12, 0, 10),        # to the UART: must not touch data memory[0]
        lw(2, 0, 0),          # x2 = data memory[0]: still 123
    ])
    await ClockCycles(dut.clk, 40)
    await Timer(1, unit="ns")
    check_regs(dut, {2: 123})


@cocotb.test(timeout_time=100, timeout_unit="us")
async def test_mmio_05_cycle_counter(dut):
    """The cycle counter goes up, and a load from it isn't data memory."""
    await start(dut, [
        lui(10, UART),
        lw(5, 8, 10),         # cycles now
        addi(0, 0, 0),
        addi(0, 0, 0),
        addi(0, 0, 0),
        lw(6, 8, 10),         # cycles 4 instructions later
        sub(7, 6, 5),         # difference
    ])
    await ClockCycles(dut.clk, 40)
    await Timer(1, unit="ns")
    check_regs(dut, {7: 4})
