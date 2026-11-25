# Run with:  make            (ALU tests, default)
#            make TEST=alu   (same thing)
# Add new blocks by adding a section below.

SIM ?= icarus
TOPLEVEL_LANG = verilog
WAVES ?= 1

RTL = $(PWD)/../rtl
COMPILE_ARGS += -g2012 -I$(RTL)

TEST ?= alu

ifeq ($(TEST),alu)
    VERILOG_SOURCES = $(RTL)/alu.sv
    COCOTB_TOPLEVEL = alu
    COCOTB_TEST_MODULES = test_alu
endif

include $(shell cocotb-config --makefiles)/Makefile.sim
