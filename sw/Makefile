# Compile a C program and run it on the pipelined CPU in simulation.
#
#   make run PROG=hello       (or fib, mandel, or any other .c file here)
#   make dump PROG=hello      show the compiled assembly
#   make hex PROG=demo        just build the hex files (e.g. for the FPGA)
#
# Needs: riscv64-unknown-elf-gcc (sudo apt install gcc-riscv64-unknown-elf) and iverilog.

PROG ?= hello

CC      = riscv64-unknown-elf-gcc
OBJCOPY = riscv64-unknown-elf-objcopy
OBJDUMP = riscv64-unknown-elf-objdump

# rv32i/ilp32: only the base instructions. -nostdlib: no C library, we have lib.c.
# libgcc (-lgcc) supplies multiply and divide as software routines.
CFLAGS = -march=rv32i -mabi=ilp32 -O2 -ffreestanding -nostdlib -fno-builtin \
         -fno-tree-loop-distribute-patterns -Wall

RTL = ../rtl
RTL_SRC = $(RTL)/alu.sv $(RTL)/regfile.sv $(RTL)/immgen.sv $(RTL)/control.sv \
          $(RTL)/imem_bram.sv $(RTL)/dmem_bram.sv $(RTL)/uart_tx.sv $(RTL)/cpu_pipe.sv

B = build

.PHONY: run hex dump clean

hex: $(B)/$(PROG).text.hex $(B)/$(PROG).data.hex

run: $(B)/$(PROG).text.hex $(B)/$(PROG).data.hex $(B)/sim.vvp
	vvp -n $(B)/sim.vvp +text=$(B)/$(PROG).text.hex +data=$(B)/$(PROG).data.hex

$(B)/$(PROG).elf: crt0.S lib.c lib.h $(PROG).c link.ld | $(B)
	$(CC) $(CFLAGS) -T link.ld crt0.S lib.c $(PROG).c -lgcc -o $@

$(B)/%.text.hex: $(B)/%.elf
	$(OBJCOPY) -O binary -j .text $< $(B)/$*.text.bin
	python3 elf2hex.py $(B)/$*.text.bin $@ 4096

$(B)/%.data.hex: $(B)/%.elf
	$(OBJCOPY) -O binary -j .data $< $(B)/$*.data.bin
	python3 elf2hex.py $(B)/$*.data.bin $@ 2048

$(B)/sim.vvp: $(RTL_SRC) ../sim/tb_run.sv | $(B)
	iverilog -g2012 -I$(RTL) -o $@ $(RTL_SRC) ../sim/tb_run.sv

dump: $(B)/$(PROG).elf
	$(OBJDUMP) -d $<

$(B):
	mkdir -p $(B)

clean:
	rm -rf $(B)
