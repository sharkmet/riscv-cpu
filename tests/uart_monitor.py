"""A UART receiver for tests: watches a txd wire and decodes the bytes on it."""

from cocotb.triggers import ClockCycles, FallingEdge, RisingEdge


async def receive_byte(clk, txd, clks_per_bit):
    """Wait for a start bit on txd, then sample the 8 data bits and the stop bit."""
    while int(txd.value) == 1:                 # idle: wait for the line to drop
        await RisingEdge(clk)
    await ClockCycles(clk, clks_per_bit // 2)  # middle of the start bit
    assert int(txd.value) == 0, "start bit glitch"
    value = 0
    for i in range(8):
        await ClockCycles(clk, clks_per_bit)   # middle of data bit i
        value |= int(txd.value) << i
    await ClockCycles(clk, clks_per_bit)       # middle of the stop bit
    assert int(txd.value) == 1, f"bad stop bit after byte 0x{value:02x}"
    return value


async def receive_text(clk, txd, clks_per_bit, length):
    return "".join([chr(await receive_byte(clk, txd, clks_per_bit)) for _ in range(length)])
