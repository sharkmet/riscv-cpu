# RV32I RISC-V CPU

A 5-stage pipelined RV32I processor in SystemVerilog, verified with cocotb.

## Status

- [x] ALU
- [x] Register file
- [x] Instruction decoder / immediate generator
- [ ] Single-cycle core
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

## Running tests

Needs Icarus Verilog (v12+) and Python 3.

```
pip install -r requirements.txt
cd tests
make            # runs the ALU tests
```

Waveforms are written to `tests/sim_build/` and can be opened in GTKWave or Surfer.
