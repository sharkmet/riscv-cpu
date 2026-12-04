"""Tests for uart_tx on its own. The Makefile sets CLKS_PER_BIT = 8 to keep it fast."""

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, RisingEdge, Timer

from uart_monitor import receive_byte

CLKS_PER_BIT = 8


async def setup(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.start.value = 0
    dut.data.value = 0
    dut.rst.value = 1
    await ClockCycles(dut.clk, 2)
    dut.rst.value = 0
    await RisingEdge(dut.clk)


async def send(dut, byte):
    await Timer(1, unit="ns")                # let this edge's updates settle before reading busy
    while int(dut.busy.value):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
    dut.data.value = byte
    dut.start.value = 1
    await RisingEdge(dut.clk)
    dut.start.value = 0


@cocotb.test(timeout_time=50, timeout_unit="us")
async def test_idle_high(dut):
    """After reset, the line idles at 1 and busy is 0."""
    await setup(dut)
    await ClockCycles(dut.clk, 20)
    assert int(dut.txd.value) == 1, "line should idle high"
    assert int(dut.busy.value) == 0, "busy should be 0 when idle"


@cocotb.test(timeout_time=50, timeout_unit="us")
async def test_one_byte(dut):
    """Send 0x55 (alternating bits) and decode it from the wire."""
    await setup(dut)
    rx = cocotb.start_soon(receive_byte(dut.clk, dut.txd, CLKS_PER_BIT))
    await send(dut, 0x55)
    got = await rx
    assert got == 0x55, f"received 0x{got:02x}, expected 0x55"


@cocotb.test(timeout_time=50, timeout_unit="us")
async def test_busy_timing(dut):
    """busy must stay high for exactly 10 bit times (start + 8 data + stop)."""
    await setup(dut)
    await send(dut, 0xA3)
    await Timer(1, unit="ns")
    cycles = 0
    while int(dut.busy.value):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        cycles += 1
    assert cycles == 10 * CLKS_PER_BIT, f"busy for {cycles} cycles, expected {10 * CLKS_PER_BIT}"


@cocotb.test(timeout_time=50, timeout_unit="us")
async def test_string(dut):
    """Send a string, byte after byte, and decode all of it."""
    await setup(dut)
    message = "Hello, RISC-V!"

    async def receiver():
        return "".join([chr(await receive_byte(dut.clk, dut.txd, CLKS_PER_BIT)) for _ in message])

    rx = cocotb.start_soon(receiver())
    for ch in message:
        await send(dut, ord(ch))
    got = await rx
    assert got == message, f"received {got!r}, expected {message!r}"


@cocotb.test(timeout_time=50, timeout_unit="us")
async def test_start_ignored_while_busy(dut):
    """A start pulse while busy must not corrupt the byte being sent."""
    await setup(dut)
    rx = cocotb.start_soon(receive_byte(dut.clk, dut.txd, CLKS_PER_BIT))
    await send(dut, 0x41)                     # 'A'
    await ClockCycles(dut.clk, 3 * CLKS_PER_BIT)
    dut.data.value = 0xFF                     # try to interrupt it
    dut.start.value = 1
    await RisingEdge(dut.clk)
    dut.start.value = 0
    got = await rx
    assert got == 0x41, f"received 0x{got:02x}, expected 0x41"
