# RV32I RISC-V CPU

A 5-stage pipelined RV32I processor in SystemVerilog, verified with cocotb.

## Status

- [x] ALU
- [x] Register file
- [x] Instruction decoder / immediate generator
- [x] Single-cycle core
- [ ] riscv-tests compliance in CI
- [ ] 5-stage pipeline (forwarding, hazards, branch flush)
- [ ] SoC: memory, UART, timer
- [ ] SHA-256 accelerator

## Layout

```
rtl/     hardware (SystemVerilog)
tests/   cocotb testbenches + Makefile
docs/    diagrams and notes
```

## Compliance

The official [riscv-tests](https://github.com/riscv-software-src/riscv-tests) rv32ui suite
(40 tests) runs in CI with `make TEST=riscv`. `fence_i` and `ma_data` are skipped: this CPU
uses separate instruction and data memories and does not support misaligned access.
Prebuilt programs are in `riscv-tests/hex/`; `riscv-tests/build.py` rebuilds them.

## Running tests

Needs Icarus Verilog (v12+) and Python 3.

```
pip install -r requirements.txt
cd tests
make            # runs the ALU tests
```

Waveforms are written to `tests/sim_build/` and can be opened in GTKWave or Surfer.
