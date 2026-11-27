// Single-cycle RV32I CPU.
//
// Every clock cycle, ONE whole instruction runs start to finish:
//   1. FETCH      read the instruction at address PC from instruction memory
//   2. DECODE     control + immgen work out what it means; register file reads rs1, rs2
//   3. EXECUTE    ALU does the math
//   4. MEMORY     loads read / stores write data memory
//   5. WRITEBACK  result goes into register rd
//   ...and on the clock edge, PC moves to the next instruction.
//
// The blocks you built are connected below. YOUR TASK is the 5 TODOs:
// the muxes and logic that join them together. Then run `make TEST=cpu`.

`default_nettype none
`include "alu_pkg.sv"
`include "riscv_pkg.sv"

// (Defined in control.sv; repeated here only if missing, with the same values.)
`ifndef A_RS1
`define A_RS1  2'd0
`define A_PC   2'd1
`define A_ZERO 2'd2
`define WB_ALU 2'd0
`define WB_MEM 2'd1
`define WB_PC4 2'd2
`endif

module cpu (
    input  logic clk,
    input  logic rst         // 1 = reset: PC goes back to 0
);

    logic [31:0] pc, pc_next, pc_plus4;
    logic [31:0] instr;
    logic [31:0] imm;

    logic [4:0]  rs1, rs2, rd;
    logic [2:0]  funct3;
    logic        reg_write, alu_src_b, mem_read, mem_write, branch, jal, jalr;
    logic [1:0]  alu_src_a, wb_sel;
    logic [3:0]  alu_op;

    logic [31:0] rs1_data, rs2_data;
    logic [31:0] alu_a, alu_b, alu_result;
    logic        alu_zero;
    logic [31:0] mem_rdata;
    logic [31:0] wb_data;
    logic        branch_taken;

    always_ff @(posedge clk) begin
        if (rst) pc <= 32'd0;
        else     pc <= pc_next;
    end

    assign pc_plus4 = pc + 32'd4;

    imem u_imem (.addr(pc), .instr(instr));

    control u_control (
        .instr(instr),
        .rs1(rs1), .rs2(rs2), .rd(rd), .funct3(funct3),
        .reg_write(reg_write), .alu_src_a(alu_src_a), .alu_src_b(alu_src_b),
        .alu_op(alu_op), .mem_read(mem_read), .mem_write(mem_write),
        .wb_sel(wb_sel), .branch(branch), .jal(jal), .jalr(jalr)
    );

    immgen u_immgen (.instr(instr), .imm(imm));

    regfile u_regfile (
        .clk(clk),
        .rs1(rs1), .rs1_data(rs1_data),
        .rs2(rs2), .rs2_data(rs2_data),
        .we(reg_write & ~rst), .rd(rd), .rd_data(wb_data)   // no writes during reset
    );

    always_comb begin
        case (alu_src_a)
            `A_RS1:     alu_a = rs1_data;
            `A_PC:      alu_a = pc;
            default:    alu_a = 32'd0;
        endcase
    end

    assign alu_b = alu_src_b ? imm : rs2_data;

    alu u_alu (.a(alu_a), .b(alu_b), .alu_op(alu_op), .result(alu_result), .zero(alu_zero));

    dmem u_dmem (
        .clk(clk), .addr(alu_result), .funct3(funct3),
        .we(mem_write & ~rst), .wdata(rs2_data), .rdata(mem_rdata)
    );

    always_comb begin
        case (wb_sel)
            `WB_ALU:     wb_data = alu_result;
            `WB_MEM:     wb_data = mem_rdata;
            default:     wb_data = pc_plus4;
        endcase
    end

    always_comb begin
        branch_taken = 1'b0;                
        if (branch == 1) begin
            case (funct3)
                3'b000:  branch_taken = alu_zero;     
                3'b001:  branch_taken = ~alu_zero;    
                3'b100:  branch_taken = ~alu_zero;          
                3'b101:  branch_taken = alu_zero;          
                3'b110:  branch_taken = ~alu_zero;          
                3'b111:  branch_taken = alu_zero;          
                default: branch_taken = 1'b0;
            endcase
        end
    end

    assign pc_next = jal          ? alu_result :
                    jalr         ? {alu_result[31:1], 1'b0} :
                    branch_taken ? pc + imm :
                                    pc_plus4;

endmodule
