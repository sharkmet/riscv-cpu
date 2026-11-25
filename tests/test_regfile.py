"""cocotb tests for the register file.

A Python list of 32 ints is used as the reference model: every write we do
to the hardware we also do to the list, then check the hardware matches.
"""

import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


async def setup(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    dut.we.value = 0
    dut.rd.value = 0
    dut.rd_data.value = 0
    dut.rs1.value = 0
    dut.rs2.value = 0
    await RisingEdge(dut.clk)


async def write(dut, rd, value):
    """Drive one write, wait for the clock edge that stores it, then turn we off."""
    dut.we.value = 1
    dut.rd.value = rd
    dut.rd_data.value = value
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.we.value = 0


async def read(dut, rs1, rs2):
    dut.rs1.value = rs1
    dut.rs2.value = rs2
    await Timer(1, unit="ns")
    return dut.rs1_data.value.to_unsigned(), dut.rs2_data.value.to_unsigned()


@cocotb.test()
async def test_write_then_read(dut):
    """Write a value to each register x1..x31, then read it back on both ports."""
    await setup(dut)
    for r in range(1, 32):
        await write(dut, r, 0x1000 + r)
    for r in range(1, 32):
        a, b = await read(dut, r, r)
        assert a == 0x1000 + r, f"rs1 port: x{r} = 0x{a:08x}, expected 0x{0x1000 + r:08x}"
        assert b == 0x1000 + r, f"rs2 port: x{r} = 0x{b:08x}, expected 0x{0x1000 + r:08x}"


@cocotb.test()
async def test_x0_is_zero(dut):
    """Writing to x0 must be ignored; x0 always reads as 0."""
    await setup(dut)
    await write(dut, 0, 0xDEADBEEF)
    a, b = await read(dut, 0, 0)
    assert a == 0, f"x0 read as 0x{a:08x} on rs1 after a write, should always be 0"
    assert b == 0, f"x0 read as 0x{b:08x} on rs2 after a write, should always be 0"


@cocotb.test()
async def test_write_enable(dut):
    """When we=0, nothing should change, even if rd and rd_data are set."""
    await setup(dut)
    await write(dut, 5, 0x11111111)
    dut.we.value = 0
    dut.rd.value = 5
    dut.rd_data.value = 0x22222222
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    a, _ = await read(dut, 5, 0)
    assert a == 0x11111111, f"x5 changed to 0x{a:08x} while we=0, should still be 0x11111111"


@cocotb.test()
async def test_two_ports_independent(dut):
    """The two read ports must return different registers at the same time."""
    await setup(dut)
    await write(dut, 3, 0xAAAA0003)
    await write(dut, 7, 0xBBBB0007)
    a, b = await read(dut, 3, 7)
    assert (a, b) == (0xAAAA0003, 0xBBBB0007), f"read x3,x7 -> 0x{a:08x}, 0x{b:08x}"
    a, b = await read(dut, 7, 3)
    assert (a, b) == (0xBBBB0007, 0xAAAA0003), f"read x7,x3 -> 0x{a:08x}, 0x{b:08x}"


@cocotb.test()
async def test_random(dut):
    """Random writes and reads, checked against a Python model."""
    await setup(dut)
    # Earlier tests left values behind (they share one simulation), so clear first.
    for r in range(1, 32):
        await write(dut, r, 0)
    model = [0] * 32
    rng = random.Random(42)
    for _ in range(1000):
        if rng.random() < 0.5:
            rd = rng.randrange(32)
            val = rng.getrandbits(32)
            await write(dut, rd, val)
            if rd != 0:
                model[rd] = val
        else:
            r1, r2 = rng.randrange(32), rng.randrange(32)
            a, b = await read(dut, r1, r2)
            assert a == model[r1], f"x{r1}: got 0x{a:08x}, expected 0x{model[r1]:08x}"
            assert b == model[r2], f"x{r2}: got 0x{b:08x}, expected 0x{model[r2]:08x}"
