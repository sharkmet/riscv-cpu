// RV32I opcodes: the bottom 7 bits of every instruction (instr[6:0]).
// The opcode says which *kind* of instruction it is, and therefore which
// format (R, I, S, B, U, J) its bits are laid out in.

`ifndef RISCV_PKG_SV
`define RISCV_PKG_SV

`define OP_REG    7'b0110011  // R-type: add, sub, and, or ...      (no immediate)
`define OP_IMM    7'b0010011  // I-type: addi, andi, slli ...
`define OP_LOAD   7'b0000011  // I-type: lb, lh, lw, lbu, lhu
`define OP_JALR   7'b1100111  // I-type: jalr
`define OP_STORE  7'b0100011  // S-type: sb, sh, sw
`define OP_BRANCH 7'b1100011  // B-type: beq, bne, blt, bge, bltu, bgeu
`define OP_LUI    7'b0110111  // U-type: lui
`define OP_AUIPC  7'b0010111  // U-type: auipc
`define OP_JAL    7'b1101111  // J-type: jal

`endif
