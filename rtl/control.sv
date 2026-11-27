// Control decoder.
//
// Reads one 32-bit instruction and produces the CONTROL SIGNALS: the
// "switch settings" that tell the rest of the CPU what to do this cycle.
// (The immediate generator handles the constant; this handles everything else.)
//
// ---------------------------------------------------------------------------
// The control signals, and what each one switches
// ---------------------------------------------------------------------------
//   reg_write  1 = write a result into register rd at the end of this instruction
//   alu_src_a  which value goes into the ALU's "a" input:
//                 `A_RS1  = value of register rs1      (most instructions)
//                 `A_PC   = the current PC (address of this instruction)
//                 `A_ZERO = the number 0
//   alu_src_b  which value goes into the ALU's "b" input:
//                 0 = value of register rs2
//                 1 = the immediate
//   alu_op     which ALU operation (the `ALU_* codes from alu_pkg.sv)
//   mem_read   1 = this instruction reads data memory (loads)
//   mem_write  1 = this instruction writes data memory (stores)
//   wb_sel     what gets written into rd (only matters if reg_write = 1):
//                 `WB_ALU = the ALU result
//                 `WB_MEM = the value read from memory
//                 `WB_PC4 = PC + 4 (the address of the next instruction)
//   branch     1 = this is a conditional branch (beq, bne, ...)
//   jal        1 = this is jal
//   jalr       1 = this is jalr
//
// RULE: every signal starts at 0 (see "defaults" below). In each case you only
// set the signals that need to be something other than 0.
//
// YOUR TASK: R-type and loads are done as examples. Fill in the other 7 cases.
// Then run `make TEST=control` in tests/.

`include "alu_pkg.sv"
`include "riscv_pkg.sv"

`define A_RS1  2'd0
`define A_PC   2'd1
`define A_ZERO 2'd2

`define WB_ALU 2'd0
`define WB_MEM 2'd1
`define WB_PC4 2'd2

module control (
    input  logic [31:0] instr,

    // Fields pulled straight out of the instruction (same spot in every format)
    output logic [4:0]  rs1,
    output logic [4:0]  rs2,
    output logic [4:0]  rd,
    output logic [2:0]  funct3,

    // Control signals
    output logic        reg_write,
    output logic [1:0]  alu_src_a,
    output logic        alu_src_b,
    output logic [3:0]  alu_op,
    output logic        mem_read,
    output logic        mem_write,
    output logic [1:0]  wb_sel,
    output logic        branch,
    output logic        jal,
    output logic        jalr
);

    logic [6:0] opcode;
    logic       funct7_5;   // bit 30: the one funct7 bit RV32I actually uses (SUB vs ADD, SRA vs SRL)

    assign opcode   = instr[6:0];
    assign rd       = instr[11:7];
    assign funct3   = instr[14:12];
    assign rs1      = instr[19:15];
    assign rs2      = instr[24:20];
    assign funct7_5 = instr[30];

    always_comb begin
        // ---- defaults: everything off ----
        reg_write = 1'b0;
        alu_src_a = `A_RS1;
        alu_src_b = 1'b0;
        alu_op    = `ALU_ADD;
        mem_read  = 1'b0;
        mem_write = 1'b0;
        wb_sel    = `WB_ALU;
        branch    = 1'b0;
        jal       = 1'b0;
        jalr      = 1'b0;

        case (opcode)

            // add x7, x3, x5   ->   x7 = x3 + x5
            // Both inputs are registers; the op comes straight from funct7 and funct3.
            `OP_REG: begin
                reg_write = 1'b1;
                alu_op    = {funct7_5, funct3};
            end

            // lw x4, 8(x2)   ->   x4 = memory[x2 + 8]
            // ALU adds rs1 + immediate to get the address; memory's output goes into rd.
            `OP_LOAD: begin
                reg_write = 1'b1;
                alu_src_b = 1'b1;
                alu_op    = `ALU_ADD;
                mem_read  = 1'b1;
                wb_sel    = `WB_MEM;
            end

            // addi x1, x2, 10   ->   x1 = x2 + 10   (also andi, slli, srai, ...)
            // Like OP_REG, but b is the immediate.
            // CAREFUL: for most of these, instr[30] is part of the immediate, NOT funct7.
            //          It only means "arithmetic shift" when funct3 is 3'b101 (srli/srai).
            //          Otherwise addi with a negative immediate would turn into a SUB!
            `OP_IMM: begin
                reg_write = 1'b1;
                alu_src_b = 1'b1;
                alu_op  = {(funct3 == 3'b101) ? funct7_5 : 1'b0, funct3};
            end

            // sw x4, 8(x2)   ->   memory[x2 + 8] = x4
            // ALU computes the address. Nothing is written to a register.
            `OP_STORE: begin
                alu_src_b = 1'b1;
                alu_op    = `ALU_ADD;
                mem_write = 1'b1;
            end

            // beq x1, x2, label   ->   if (x1 == x2) jump to label
            // The ALU does the comparison; the CPU looks at the result to decide.
            // Pick the ALU op from funct3:
            //   beq (000), bne (001)   -> SUB   (equal when result is zero)
            //   blt (100), bge (101)   -> SLT   (signed less-than)
            //   bltu(110), bgeu(111)   -> SLTU  (unsigned less-than)
            // Hint: funct3[2:1] tells you which pair it is.
            `OP_BRANCH: begin
                case (funct3[2:1])
                    2'b00 : alu_op   = `ALU_SUB;
                    2'b10 : alu_op    = `ALU_SLT;
                    default: alu_op = `ALU_SLTU;
                endcase
                branch = 1'b1;
            end

            // lui x5, 0x12345   ->   x5 = 0x12345000
            // rd = 0 + immediate.
            `OP_LUI: begin
                reg_write = 1'b1;
                alu_src_a = `A_ZERO;
                alu_src_b = 1'b1;
                alu_op    = `ALU_ADD;
            end

            // auipc x5, 0x12345   ->   x5 = PC + 0x12345000
            `OP_AUIPC: begin
                reg_write = 1'b1;
                alu_src_a = `A_PC;
                alu_src_b = 1'b1;
                alu_op    = `ALU_ADD;
            end

            // jal x1, label   ->   x1 = PC + 4, then jump to PC + immediate
            // The ALU computes the jump target (PC + imm). rd gets PC + 4.
            `OP_JAL: begin
                reg_write = 1'b1;
                alu_src_a = `A_PC;
                alu_src_b = 1'b1;
                wb_sel    = `WB_PC4;
                jal       = 1'b1;
            end

            // jalr x0, 0(x1)   ->   rd = PC + 4, then jump to rs1 + immediate
            // (This is how a function returns.) The ALU computes rs1 + imm.
            `OP_JALR: begin
                reg_write = 1'b1;
                alu_src_b = 1'b1;
                wb_sel    = `WB_PC4;
                jalr      = 1'b1;
            end

            default: ; // unknown instruction: everything stays off
        endcase
    end

endmodule
