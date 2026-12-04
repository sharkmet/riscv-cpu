# Building for an FPGA

Targets the MAX 10 on a Terasic DE10-Lite. No board is needed to get the speed
and size numbers: Quartus compiles for the chip and analyses timing either way.

## 1. Make the program files (in WSL)

```
cd ~/riscv-cpu/sw
make hex PROG=demo
cp build/demo.text.hex build/demo.data.hex ../fpga/
```

## 2. Copy the repo somewhere Windows Quartus can open it

Quartus runs on Windows and doesn't like opening projects inside WSL, so copy it over:

```
cp -r ~/riscv-cpu /mnt/c/Users/garys/riscv-cpu-fpga
```

## 3. Compile in Quartus Prime Lite

1. File > Open Project > `C:\Users\garys\riscv-cpu-fpga\fpga\riscv_cpu.qpf`
2. Processing > Start Compilation (a few minutes)

## 4. Read the numbers

- **Fmax:** Timing Analyzer > `Slow 1200mV 85C Model` > `Fmax Summary`.
  Use the slow-corner number: it's the guaranteed one.
- **Size:** Compilation Report > Flow Summary:
  Total logic elements, Total registers, Total memory bits.
- **Did it meet 50 MHz?** Timing Analyzer > Slow 1200mV 85C Model > Setup Summary:
  a positive slack for CLOCK_50 means yes.
