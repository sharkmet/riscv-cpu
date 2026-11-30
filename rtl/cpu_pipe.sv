// 5-stage pipelined RV32I CPU.  STEP 2: forwarding.
//
//   IF   fetch the instruction at PC
//   ID   decode: control, immgen, read registers
//   EX   ALU; decide branches and jumps
//   MEM  data memory
//   WB   write the result into rd
//
// Between the stages are PIPELINE REGISTERS (IF/ID, ID/EX, EX/MEM, MEM/WB).
// On every clock edge, each instruction moves one stage to the right, carrying
// with it everything the later stages will need.
//
// Naming: a signal called  ex_mem_rd  is "the rd value held in the EX/MEM register",
// i.e. the rd of the instruction that is currently in the MEM stage.
//
// STEP 1 (done): the pipeline registers.
//
// STEP 2 (now): FORWARDING. A result is usually ready long before it reaches the
// register file. Forwarding grabs it from wherever it currently sits:
//   - the EX/MEM tray   (the instruction 1 ahead of the one in EX)
//   - the MEM/WB tray   (the instruction 2 ahead)
//   - a "WB bypass" in ID for the instruction 3 ahead (done for you, see ID)
// After this step, dependent instructions can run back to back with no nops.
//
// STILL NOT HANDLED (later steps):
//   - load-use: using a LOADED value in the very next instruction (step 3)
//   - after a taken branch or jump, the 2 instructions behind it still run (step 4)
//
// YOUR TASK: TODO 1, 2 and 3 below. Then run `make TEST=pipe`.

`default_nettype none

`include "alu_pkg.sv"
`include "riscv_pkg.sv"

`ifndef A_RS1
`define A_RS1  2'd0
`define A_PC   2'd1
`define A_ZERO 2'd2
`define WB_ALU 2'd0
`define WB_MEM 2'd1
`define WB_PC4 2'd2
`endif

module cpu_pipe (
    input  logic clk,
    input  logic rst
);

    // =======================================================================
    // IF: fetch
    // =======================================================================
    logic [31:0] pc, pc_next, if_instr;
    logic        ex_redirect;           // from EX: a taken branch or a jump
    logic [31:0] ex_target;             // from EX: where to jump to

    always_ff @(posedge clk) begin
        if (rst) pc <= 32'd0;
        else     pc <= pc_next;
    end

    // Normally fetch the next instruction. If the instruction in EX is a taken
    // branch or a jump, go to its target instead.
    assign pc_next = ex_redirect ? ex_target : pc + 32'd4;

    imem u_imem (.addr(pc), .instr(if_instr));

    // ---------------- IF/ID register (example) ----------------
    // ID needs the instruction, and its PC (for auipc, jal, branches).
    logic [31:0] if_id_pc, if_id_instr;

    always_ff @(posedge clk) begin
        if (rst) begin
            if_id_pc    <= 32'd0;
            if_id_instr <= 32'h00000013;        // nop
        end else begin
            if_id_pc    <= pc;
            if_id_instr <= if_instr;
        end
    end

    // =======================================================================
    // ID: decode and read registers
    // =======================================================================
    logic [4:0]  id_rs1, id_rs2, id_rd;
    logic [2:0]  id_funct3;
    logic        id_reg_write, id_alu_src_b, id_mem_read, id_mem_write;
    logic        id_branch, id_jal, id_jalr;
    logic [1:0]  id_alu_src_a, id_wb_sel;
    logic [3:0]  id_alu_op;
    logic [31:0] id_imm, id_rs1_data, id_rs2_data;

    control u_control (
        .instr(if_id_instr),
        .rs1(id_rs1), .rs2(id_rs2), .rd(id_rd), .funct3(id_funct3),
        .reg_write(id_reg_write), .alu_src_a(id_alu_src_a), .alu_src_b(id_alu_src_b),
        .alu_op(id_alu_op), .mem_read(id_mem_read), .mem_write(id_mem_write),
        .wb_sel(id_wb_sel), .branch(id_branch), .jal(id_jal), .jalr(id_jalr)
    );

    immgen u_immgen (.instr(if_id_instr), .imm(id_imm));

    // Written by the WB stage (see the bottom of the file).
    logic        wb_reg_write;
    logic [4:0]  wb_rd;
    logic [31:0] wb_data;

    regfile u_regfile (
        .clk(clk),
        .rs1(id_rs1), .rs1_data(id_rs1_data),
        .rs2(id_rs2), .rs2_data(id_rs2_data),
        .we(wb_reg_write & ~rst), .rd(wb_rd), .rd_data(wb_data)
    );

    // ---------------- WB bypass (new in step 2, done for you) ----------------
    // The instruction in WB writes the regfile at the END of this cycle, but the
    // instruction in ID reads it NOW, so ID would get the old value.
    // Fix: if WB is writing the exact register ID is reading, use wb_data directly.
    // (Never for x0: writes to x0 are ignored, so it must always read 0.)
    logic [31:0] id_rs1_val, id_rs2_val;

    assign id_rs1_val = (wb_reg_write && wb_rd != 5'd0 && wb_rd == id_rs1) ? wb_data : id_rs1_data;
    assign id_rs2_val = (wb_reg_write && wb_rd != 5'd0 && wb_rd == id_rs2) ? wb_data : id_rs2_data;

    // ---------------- ID/EX register (example) ----------------
    // Everything EX, MEM and WB will need about this instruction.
    logic [31:0] id_ex_pc, id_ex_rs1_data, id_ex_rs2_data, id_ex_imm;
    logic [4:0]  id_ex_rd;
    logic [4:0]  id_ex_rs1, id_ex_rs2;   // new in step 2: WHICH registers this instruction reads
    logic [2:0]  id_ex_funct3;
    logic        id_ex_reg_write, id_ex_alu_src_b, id_ex_mem_read, id_ex_mem_write;
    logic        id_ex_branch, id_ex_jal, id_ex_jalr;
    logic [1:0]  id_ex_alu_src_a, id_ex_wb_sel;
    logic [3:0]  id_ex_alu_op;

    always_ff @(posedge clk) begin
        if (rst) begin
            // A "bubble": all control signals off, so it does nothing.
            id_ex_reg_write <= 1'b0;
            id_ex_mem_read  <= 1'b0;
            id_ex_mem_write <= 1'b0;
            id_ex_branch    <= 1'b0;
            id_ex_jal       <= 1'b0;
            id_ex_jalr      <= 1'b0;
        end else begin
            // data the instruction carries
            id_ex_pc        <= if_id_pc;
            id_ex_rs1_data  <= id_rs1_val;      // step 2: the WB-bypassed values
            id_ex_rs2_data  <= id_rs2_val;
            id_ex_imm       <= id_imm;
            id_ex_rd        <= id_rd;
            id_ex_funct3    <= id_funct3;
            id_ex_rs1       <= id_rs1;
            id_ex_rs2       <= id_rs2;
            id_ex_alu_src_a <= id_alu_src_a;
            id_ex_alu_src_b <= id_alu_src_b;
            id_ex_alu_op    <= id_alu_op;
            id_ex_branch    <= id_branch;
            id_ex_jal       <= id_jal;
            id_ex_jalr      <= id_jalr;
            // control signals for MEM
            id_ex_mem_read  <= id_mem_read;
            id_ex_mem_write <= id_mem_write;
            // control signals for WB
            id_ex_reg_write <= id_reg_write;
            id_ex_wb_sel    <= id_wb_sel;
        end
    end

    // =======================================================================
    // EX: ALU, branches and jumps   (same logic as your single-cycle CPU)
    // =======================================================================
    logic [31:0] ex_alu_a, ex_alu_b, ex_alu_result;
    logic        ex_alu_zero, ex_branch_taken;

    // The later trays, declared here (instead of next to their always_ff blocks)
    // because the forwarding unit below reads them, and a signal must be
    // declared before it's used.
    logic [31:0] ex_mem_alu_result, ex_mem_rs2_data, ex_mem_pc_plus4;
    logic [4:0]  ex_mem_rd;
    logic [2:0]  ex_mem_funct3;
    logic        ex_mem_reg_write, ex_mem_mem_read, ex_mem_mem_write;
    logic [1:0]  ex_mem_wb_sel;
    logic [31:0] mem_wb_alu_result, mem_wb_mem_rdata, mem_wb_pc_plus4;
    logic [4:0]  mem_wb_rd;
    logic        mem_wb_reg_write;
    logic [1:0]  mem_wb_wb_sel;

    logic [31:0] ex_mem_fwd_value;
    assign ex_mem_fwd_value = (ex_mem_wb_sel == `WB_PC4) ? ex_mem_pc_plus4 : ex_mem_alu_result;

    `define FWD_NONE 2'd0     // no one ahead writes it: use id_ex_rs1_data (the register file)
    `define FWD_MEM  2'd1     // take ex_mem_fwd_value   (instruction 1 ahead)
    `define FWD_WB   2'd2     // take wb_data            (instruction 2 ahead)

    logic [1:0] fwd_a, fwd_b;   // where rs1 / rs2 should come from

    always_comb begin
        fwd_a = `FWD_NONE;
        fwd_b = `FWD_NONE;
        // rs1
        if (ex_mem_reg_write && ex_mem_rd != 5'd0 && ex_mem_rd == id_ex_rs1)
            fwd_a = `FWD_MEM;
        else if (mem_wb_reg_write && mem_wb_rd != 5'd0 && mem_wb_rd == id_ex_rs1)
            fwd_a = `FWD_WB;
        // rs2
        if (ex_mem_reg_write && ex_mem_rd != 5'd0 && ex_mem_rd == id_ex_rs2)
            fwd_b = `FWD_MEM;
        else if (mem_wb_reg_write && mem_wb_rd != 5'd0 && mem_wb_rd == id_ex_rs2)
            fwd_b = `FWD_WB;
    end

    // The forwarding muxes: up-to-date values of rs1 and rs2.
    logic [31:0] ex_rs1_val, ex_rs2_val;

    always_comb begin
        case (fwd_a)
            `FWD_MEM: ex_rs1_val = ex_mem_fwd_value;
            `FWD_WB:  ex_rs1_val = wb_data;
            default:  ex_rs1_val = id_ex_rs1_data;
        endcase
    end

    always_comb begin
        case (fwd_b)
            `FWD_MEM: ex_rs2_val = ex_mem_fwd_value;
            `FWD_WB:  ex_rs2_val = wb_data;
            default:  ex_rs2_val = id_ex_rs2_data;
        endcase
    end

    // ---------------- ALU (now uses the forwarded values) ----------------
    always_comb begin
        case (id_ex_alu_src_a)
            `A_PC:   ex_alu_a = id_ex_pc;
            `A_ZERO: ex_alu_a = 32'd0;
            default: ex_alu_a = ex_rs1_val;
        endcase
    end

    assign ex_alu_b = id_ex_alu_src_b ? id_ex_imm : ex_rs2_val;

    alu u_alu (.a(ex_alu_a), .b(ex_alu_b), .alu_op(id_ex_alu_op),
               .result(ex_alu_result), .zero(ex_alu_zero));

    always_comb begin
        ex_branch_taken = 1'b0;
        if (id_ex_branch) begin
            case (id_ex_funct3)
                3'b000, 3'b101, 3'b111: ex_branch_taken = ex_alu_zero;     // beq, bge, bgeu
                default:                ex_branch_taken = ~ex_alu_zero;    // bne, blt, bltu
            endcase
        end
    end

    assign ex_redirect = id_ex_jal | id_ex_jalr | ex_branch_taken;
    assign ex_target   = id_ex_jal  ? ex_alu_result :
                         id_ex_jalr ? {ex_alu_result[31:1], 1'b0} :
                                      id_ex_pc + id_ex_imm;

    // ---------------- EX/MEM register ----------------
    // (its signals are declared at the top of EX, because forwarding uses them)

    always_ff @(posedge clk) begin
        if (rst) begin
            ex_mem_reg_write  <= 1'b0;
            ex_mem_mem_read   <= 1'b0;
            ex_mem_mem_write  <= 1'b0;
        end else begin
            ex_mem_alu_result <= ex_alu_result;
            ex_mem_rs2_data   <= ex_rs2_val;           // step 2: the FORWARDED value (for stores)
            ex_mem_pc_plus4   <= id_ex_pc + 32'd4;
            ex_mem_rd         <= id_ex_rd;
            ex_mem_funct3     <= id_ex_funct3;
            ex_mem_mem_read   <= id_ex_mem_read;
            ex_mem_mem_write  <= id_ex_mem_write;
            ex_mem_reg_write  <= id_ex_reg_write;
            ex_mem_wb_sel     <= id_ex_wb_sel;
        end
    end

    // =======================================================================
    // MEM: data memory
    // =======================================================================
    logic [31:0] mem_rdata;

    dmem u_dmem (
        .clk(clk), .addr(ex_mem_alu_result), .funct3(ex_mem_funct3),
        .we(ex_mem_mem_write & ~rst), .wdata(ex_mem_rs2_data), .rdata(mem_rdata)
    );

    // ---------------- MEM/WB register ----------------
    // (its signals are declared at the top of EX, because forwarding uses them)

    always_ff @(posedge clk) begin
        if (rst) begin
            mem_wb_reg_write  <= 1'b0;
        end else begin
            mem_wb_alu_result <= ex_mem_alu_result;
            mem_wb_mem_rdata  <= mem_rdata;
            mem_wb_pc_plus4   <= ex_mem_pc_plus4;
            mem_wb_rd         <= ex_mem_rd;
            mem_wb_reg_write  <= ex_mem_reg_write;
            mem_wb_wb_sel     <= ex_mem_wb_sel;
        end
    end

    // =======================================================================
    // WB: write back
    // =======================================================================
    assign wb_reg_write = mem_wb_reg_write;
    assign wb_rd        = mem_wb_rd;

    always_comb begin
        case (mem_wb_wb_sel)
            `WB_MEM: wb_data = mem_wb_mem_rdata;
            `WB_PC4: wb_data = mem_wb_pc_plus4;
            default: wb_data = mem_wb_alu_result;
        endcase
    end

endmodule

`default_nettype wire
