# Run with:  make              (ALU tests, default)
#            make TEST=alu
#            make TEST=regfile
#            make TEST=immgen
#            make TEST=control
#            make TEST=uart
#            make TEST=cpu
#            make TEST=riscv     (official RISC-V compliance tests)
#            make TEST=pipe      (pipelined CPU)
#            make TEST=riscv_pipe (compliance tests on the pipelined CPU)
#            make TEST=perf_cpu / perf_pipe, then python3 perf_report.py  (CPI)
# Add new blocks by adding a section below.

SIM ?= icarus
TOPLEVEL_LANG = verilog
WAVES ?= 1

RTL = $(PWD)/../rtl
COMPILE_ARGS += -g2012 -I$(RTL)

TEST ?= alu
SIM_BUILD = sim_build_$(TEST)

ifeq ($(TEST),alu)
    VERILOG_SOURCES = $(RTL)/alu.sv
    COCOTB_TOPLEVEL = alu
    COCOTB_TEST_MODULES = test_alu
endif

ifeq ($(TEST),regfile)
    VERILOG_SOURCES = $(RTL)/regfile.sv
    COCOTB_TOPLEVEL = regfile
    COCOTB_TEST_MODULES = test_regfile
endif

ifeq ($(TEST),immgen)
    VERILOG_SOURCES = $(RTL)/immgen.sv
    COCOTB_TOPLEVEL = immgen
    COCOTB_TEST_MODULES = test_immgen
endif

ifeq ($(TEST),control)
    VERILOG_SOURCES = $(RTL)/control.sv
    COCOTB_TOPLEVEL = control
    COCOTB_TEST_MODULES = test_control
endif

ifeq ($(TEST),uart)
    VERILOG_SOURCES = $(RTL)/uart_tx.sv
    COCOTB_TOPLEVEL = uart_tx
    COCOTB_TEST_MODULES = test_uart_tx
    COMPILE_ARGS += -Puart_tx.CLKS_PER_BIT=8
endif

ifeq ($(TEST),cpu)
    VERILOG_SOURCES = $(RTL)/alu.sv $(RTL)/regfile.sv $(RTL)/immgen.sv $(RTL)/control.sv \
                      $(RTL)/imem.sv $(RTL)/dmem.sv $(RTL)/cpu.sv
    COCOTB_TOPLEVEL = cpu
    COCOTB_TEST_MODULES = test_cpu
endif

ifeq ($(TEST),riscv)
    VERILOG_SOURCES = $(RTL)/alu.sv $(RTL)/regfile.sv $(RTL)/immgen.sv $(RTL)/control.sv \
                      $(RTL)/imem.sv $(RTL)/dmem.sv $(RTL)/cpu.sv
    COCOTB_TOPLEVEL = cpu
    COCOTB_TEST_MODULES = test_riscv_tests
endif

ifeq ($(TEST),pipe)
    VERILOG_SOURCES = $(RTL)/alu.sv $(RTL)/regfile.sv $(RTL)/immgen.sv $(RTL)/control.sv \
                      $(RTL)/imem_bram.sv $(RTL)/dmem_bram.sv $(RTL)/uart_tx.sv $(RTL)/cpu_pipe.sv
    COCOTB_TOPLEVEL = cpu_pipe
    COCOTB_TEST_MODULES = test_pipe,test_pipe_fwd,test_pipe_load,test_pipe_flush,test_mmio
    COMPILE_ARGS += -Pcpu_pipe.UART_CLKS_PER_BIT=8
endif

ifeq ($(TEST),riscv_pipe)
    VERILOG_SOURCES = $(RTL)/alu.sv $(RTL)/regfile.sv $(RTL)/immgen.sv $(RTL)/control.sv \
                      $(RTL)/imem_bram.sv $(RTL)/dmem_bram.sv $(RTL)/uart_tx.sv $(RTL)/cpu_pipe.sv
    COCOTB_TOPLEVEL = cpu_pipe
    COCOTB_TEST_MODULES = test_riscv_tests
endif

ifeq ($(TEST),perf_cpu)
    VERILOG_SOURCES = $(RTL)/alu.sv $(RTL)/regfile.sv $(RTL)/immgen.sv $(RTL)/control.sv \
                      $(RTL)/imem.sv $(RTL)/dmem.sv $(RTL)/cpu.sv
    COCOTB_TOPLEVEL = cpu
    COCOTB_TEST_MODULES = test_perf
endif

ifeq ($(TEST),perf_pipe)
    VERILOG_SOURCES = $(RTL)/alu.sv $(RTL)/regfile.sv $(RTL)/immgen.sv $(RTL)/control.sv \
                      $(RTL)/imem_bram.sv $(RTL)/dmem_bram.sv $(RTL)/uart_tx.sv $(RTL)/cpu_pipe.sv
    COCOTB_TOPLEVEL = cpu_pipe
    COCOTB_TEST_MODULES = test_perf
endif

include $(shell cocotb-config --makefiles)/Makefile.sim
