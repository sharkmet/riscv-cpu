# riscv-cpu

[![CI](https://github.com/sharkmet/riscv-cpu/actions/workflows/ci.yml/badge.svg)](https://github.com/sharkmet/riscv-cpu/actions/workflows/ci.yml)

A 5-stage pipelined RV32I processor in SystemVerilog. It passes the official riscv-tests suite, runs C programs compiled with GCC, and meets timing at 50 MHz on an Intel MAX 10 FPGA.

![Demo program output](docs/demo.png)

*`sw/demo.c` running on the CPU: benchmarks timed with the on-chip cycle counter, then a Mandelbrot set drawn over the UART with integer math only.*

## Results

| | |
|---|---|
| ISA | RV32I (all 37 base instructions) |
| Pipeline | IF, ID, EX, MEM, WB |
| Compliance | riscv-tests rv32ui, 40/40 |
| CPI | 1.14 over the riscv-tests suite |
| Fmax | 51.2 MHz on a MAX 10 10M50 (slow model, 85C) |
| Area | 3,308 LEs (7%), 1,594 registers |
| Memory | 16 KB instruction + 16 KB data in M9K block RAM |

## Block diagram

![Pipeline](docs/pipeline.svg)

## Design

**Hazards.** Results are forwarded from EX/MEM and MEM/WB into EX, and WB writes bypass the register file read in ID. Branches and jumps resolve in EX and flush the two younger instructions. An instruction that uses a load result waits in ID until the load reaches WB.

**Block RAM.** Both memories have clocked reads so they map onto FPGA block RAM. Instruction memory is addressed with the next PC, so each instruction arrives in the same cycle as its PC. Data memory returns the full word in WB, where the byte or halfword is selected and sign extended. Stores use byte enables.

**Timing closure.** The first build reached 44.05 MHz. The worst path in the timing report started at the data BRAM output and went through load extraction, the forwarding mux, the ALU and the branch redirect to the instruction BRAM address: 22.1 ns of logic for a 20 ns clock. Loads are no longer forwarded into EX. A dependent instruction stalls one more cycle and gets the value from the WB bypass instead, which takes the BRAM off the ALU path.

| | Fmax | CPI | Instructions/s |
|---|---|---|---|
| Load forwarding into EX | 44.05 MHz | 1.11 | 39.7 M |
| No load forwarding | 51.18 MHz | 1.14 | 44.9 M |

CPI went up 2.7% and the clock went up 16%, so the CPU is 13% faster overall.

## Memory map

The CPU has separate instruction and data memories (Harvard), both starting at address 0.

| Address | Description |
|---|---|
| `0x0000_0000` to `0x0000_3FFF` | Instruction memory: code |
| `0x0000_0000` to `0x0000_3FFF` | Data memory: globals from `0x2000`, stack grows down from `0x4000` |
| `0x1000_0000` | UART TX: write a byte to send it (115200 baud) |
| `0x1000_0004` | UART status: bit 0 is busy |
| `0x1000_0008` | Cycle counter since reset |
| `0x1000_000C` | Exit (simulation only) |

## Verification

Testbenches are written in Python with [cocotb](https://www.cocotb.org/) and run on Icarus Verilog. CI runs the unit, pipeline, riscv-tests and software checks on every push.

- **Unit tests** for the ALU, register file, immediate generator, control decoder and UART transmitter.
- **Pipeline tests** for forwarding, load-use stalls, branch flushes and memory-mapped I/O, using small assembled programs (`tests/rv_asm.py`).
- **riscv-tests**: the official rv32ui suite on both the single-cycle and pipelined cores. `fence_i` and `ma_data` are skipped because the memories are separate and misaligned access isn't supported.
- **Performance**: `tests/test_perf.py` runs the suite on both cores and reports CPI per test.
- **Software**: CI compiles `sw/hello.c` and `sw/fib.c` with GCC and checks the UART output.

## Running

Needs Icarus Verilog 12+ and Python 3. The C programs also need `gcc-riscv64-unknown-elf`.

```
pip install -r requirements.txt
cd tests
make TEST=pipe          # pipeline tests
make TEST=riscv_pipe    # riscv-tests on the pipelined core
```

Run a C program in simulation. The UART output prints to the terminal:

```
cd sw
make run PROG=demo      # also hello, fib, mandel
```

The FPGA project (DE10-Lite pinout) is in `fpga/`. Build the program with `make hex PROG=demo`, then open `fpga/riscv_cpu.qpf` in Quartus Prime Lite.

## Layout

```
rtl/          SystemVerilog (cpu_pipe.sv is the pipelined core, cpu.sv the single-cycle one)
tests/        cocotb testbenches and Makefile
riscv-tests/  test environment, linker script and prebuilt tests
sw/           C runtime (crt0, linker script, UART library) and programs
sim/          testbench for running programs
fpga/         Quartus project, top level and timing constraints
docs/         diagrams and images
```
