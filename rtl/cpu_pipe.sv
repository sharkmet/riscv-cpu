// 5-stage pipelined RV32I CPU: IF, ID, EX, MEM, WB.
// Hazards: forwarding (EX/MEM, MEM/WB, WB bypass), load-use stall, flush on taken branches/jumps.
// Memory map:  0x0000_0000  data memory (16 KB)
//              0x1000_0000  UART TX     (write: send the low byte)
//              0x1000_0004  UART status (read: bit 0 = busy)
//              0x1000_0008  cycle count (read: clock cycles since reset)
// Memories are block-RAM style (clocked reads), so the design maps onto an FPGA:
//   - instruction memory is read with the NEXT pc, so the instruction is ready in IF
//   - data memory is read in MEM, and the load value is picked out in WB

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

`define FWD_NONE 2'd0
`define FWD_MEM  2'd1
`define FWD_WB   2'd2

module cpu_pipe #(
    parameter int    UART_CLKS_PER_BIT = 434,  // 50 MHz / 115200 baud
    parameter        IMEM_INIT = "",           // program to preload (for the FPGA)
    parameter        DMEM_INIT = ""            // its data, loaded at 0x2000
) (
    input  logic clk,
    input  logic rst,
    output logic uart_txd
);

    // =======================================================================
    // IF
    // =======================================================================
    logic [31:0] pc, pc_next, if_instr;
    logic        ex_redirect;
    logic [31:0] ex_target;
    logic        stall, flush;

    assign flush = ex_redirect;

    always_ff @(posedge clk) begin
        if (rst)         pc <= 32'd0;
        else if (!stall) pc <= pc_next;
    end

    assign pc_next = ex_redirect ? ex_target : pc + 32'd4;

    logic [31:0] fetch_addr;

    assign fetch_addr = rst ? 32'd0 :
                        stall ? pc   :
                                pc_next;

    imem_bram #(.INIT_FILE(IMEM_INIT)) u_imem (.clk(clk), .addr(fetch_addr), .instr(if_instr));

    // IF/ID
    logic [31:0] if_id_pc, if_id_instr;

    always_ff @(posedge clk) begin
        if (rst || flush) begin
            if_id_pc    <= 32'd0;
            if_id_instr <= 32'h00000013;    // nop
        end else if (!stall) begin
            if_id_pc    <= pc;
            if_id_instr <= if_instr;
        end
    end

    // =======================================================================
    // ID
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

    logic        wb_reg_write;
    logic [4:0]  wb_rd;
    logic [31:0] wb_data;

    regfile u_regfile (
        .clk(clk),
        .rs1(id_rs1), .rs1_data(id_rs1_data),
        .rs2(id_rs2), .rs2_data(id_rs2_data),
        .we(wb_reg_write & ~rst), .rd(wb_rd), .rd_data(wb_data)
    );

    // WB bypass: WB writes the regfile at the end of this cycle, ID reads it now.
    logic [31:0] id_rs1_val, id_rs2_val;

    assign id_rs1_val = (wb_reg_write && wb_rd != 5'd0 && wb_rd == id_rs1) ? wb_data : id_rs1_data;
    assign id_rs2_val = (wb_reg_write && wb_rd != 5'd0 && wb_rd == id_rs2) ? wb_data : id_rs2_data;

    // ID/EX
    logic [31:0] id_ex_pc, id_ex_rs1_data, id_ex_rs2_data, id_ex_imm;
    logic [4:0]  id_ex_rd, id_ex_rs1, id_ex_rs2;
    logic [2:0]  id_ex_funct3;
    logic        id_ex_reg_write, id_ex_alu_src_b, id_ex_mem_read, id_ex_mem_write;
    logic        id_ex_branch, id_ex_jal, id_ex_jalr;
    logic [1:0]  id_ex_alu_src_a, id_ex_wb_sel;
    logic [3:0]  id_ex_alu_op;

    // Load-use hazard: the load in EX writes a register the instruction in ID reads.
    assign stall = id_ex_mem_read && id_ex_rd != 5'd0 && (id_ex_rd == id_rs1 || id_ex_rd == id_rs2);

    always_ff @(posedge clk) begin
        if (rst || stall || flush) begin    // bubble
            id_ex_reg_write <= 1'b0;
            id_ex_mem_read  <= 1'b0;
            id_ex_mem_write <= 1'b0;
            id_ex_branch    <= 1'b0;
            id_ex_jal       <= 1'b0;
            id_ex_jalr      <= 1'b0;
        end else begin
            id_ex_pc        <= if_id_pc;
            id_ex_rs1_data  <= id_rs1_val;
            id_ex_rs2_data  <= id_rs2_val;
            id_ex_imm       <= id_imm;
            id_ex_rd        <= id_rd;
            id_ex_rs1       <= id_rs1;
            id_ex_rs2       <= id_rs2;
            id_ex_funct3    <= id_funct3;
            id_ex_alu_src_a <= id_alu_src_a;
            id_ex_alu_src_b <= id_alu_src_b;
            id_ex_alu_op    <= id_alu_op;
            id_ex_branch    <= id_branch;
            id_ex_jal       <= id_jal;
            id_ex_jalr      <= id_jalr;
            id_ex_mem_read  <= id_mem_read;
            id_ex_mem_write <= id_mem_write;
            id_ex_reg_write <= id_reg_write;
            id_ex_wb_sel    <= id_wb_sel;
        end
    end

    // =======================================================================
    // EX
    // =======================================================================
    logic [31:0] ex_alu_a, ex_alu_b, ex_alu_result;
    logic        ex_alu_zero, ex_branch_taken;

    // Declared here because forwarding reads them.
    logic [31:0] ex_mem_alu_result, ex_mem_rs2_data, ex_mem_pc_plus4;
    logic [4:0]  ex_mem_rd;
    logic [2:0]  ex_mem_funct3;
    logic        ex_mem_reg_write, ex_mem_mem_read, ex_mem_mem_write;
    logic [1:0]  ex_mem_wb_sel;
    logic [31:0] mem_wb_alu_result, mem_wb_pc_plus4;
    logic [4:0]  mem_wb_rd;
    logic        mem_wb_reg_write;
    logic [1:0]  mem_wb_wb_sel;
    logic [2:0]  mem_wb_funct3;      // load size        (new: needed in WB now)
    logic [1:0]  mem_wb_byte_off;    // which byte/half  (new)
    logic        mem_wb_is_io;       // device load?     (new)
    logic [31:0] mem_wb_io_rdata;    // device value     (new)

    // Forwarding
    logic [31:0] ex_mem_fwd_value;
    logic [1:0]  fwd_a, fwd_b;
    logic [31:0] ex_rs1_val, ex_rs2_val;

    assign ex_mem_fwd_value = (ex_mem_wb_sel == `WB_PC4) ? ex_mem_pc_plus4 : ex_mem_alu_result;

    always_comb begin
        fwd_a = `FWD_NONE;
        fwd_b = `FWD_NONE;
        if (ex_mem_reg_write && ex_mem_rd != 5'd0 && ex_mem_rd == id_ex_rs1)      fwd_a = `FWD_MEM;
        else if (mem_wb_reg_write && mem_wb_rd != 5'd0 && mem_wb_rd == id_ex_rs1) fwd_a = `FWD_WB;
        if (ex_mem_reg_write && ex_mem_rd != 5'd0 && ex_mem_rd == id_ex_rs2)      fwd_b = `FWD_MEM;
        else if (mem_wb_reg_write && mem_wb_rd != 5'd0 && mem_wb_rd == id_ex_rs2) fwd_b = `FWD_WB;
    end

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

    // ALU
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

    // Branches and jumps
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

    // EX/MEM
    always_ff @(posedge clk) begin
        if (rst) begin
            ex_mem_reg_write  <= 1'b0;
            ex_mem_mem_read   <= 1'b0;
            ex_mem_mem_write  <= 1'b0;
        end else begin
            ex_mem_alu_result <= ex_alu_result;
            ex_mem_rs2_data   <= ex_rs2_val;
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
    // MEM: data memory and memory-mapped I/O
    // =======================================================================
    logic [31:0] dmem_word;      // data memory's read: the whole word, arrives in WB
    logic [31:0] io_rdata;       // what the devices read
    logic        is_io;          // this load/store is to a device, not memory

    assign is_io = ex_mem_alu_result[31:28] == 4'h1;

    dmem_bram #(.INIT_FILE(DMEM_INIT)) u_dmem (
        .clk(clk), .addr(ex_mem_alu_result), .funct3(ex_mem_funct3),
        .we(ex_mem_mem_write & ~rst & ~is_io), .wdata(ex_mem_rs2_data), .rdata(dmem_word)
    );

    logic [1:0]  io_reg;
    logic        uart_start, uart_busy;
    logic [31:0] cycle_count;

    assign io_reg = ex_mem_alu_result[3:2];

    assign uart_start = ex_mem_mem_write & is_io & (io_reg == 2'd0) & ~rst;

    uart_tx #(.CLKS_PER_BIT(UART_CLKS_PER_BIT)) u_uart (
        .clk(clk), .rst(rst), .data(ex_mem_rs2_data[7:0]), .start(uart_start),
        .txd(uart_txd), .busy(uart_busy)
    );

    always_ff @(posedge clk) begin
        if (rst) cycle_count <= 32'd0;
        else     cycle_count <= cycle_count + 32'd1;
    end

    // What a load from a device register returns.
    always_comb begin
        case (io_reg)
            2'd1:    io_rdata = {31'd0, uart_busy};   // 0x1000_0004: UART status
            2'd2:    io_rdata = cycle_count;          // 0x1000_0008: cycle counter
            default: io_rdata = 32'd0;
        endcase
    end

    // MEM/WB
    always_ff @(posedge clk) begin
        if (rst) begin
            mem_wb_reg_write  <= 1'b0;
        end else begin
            mem_wb_alu_result <= ex_mem_alu_result;
            mem_wb_pc_plus4   <= ex_mem_pc_plus4;
            mem_wb_funct3     <= ex_mem_funct3;
            mem_wb_byte_off   <= ex_mem_alu_result[1:0];
            mem_wb_is_io      <= is_io;
            mem_wb_io_rdata   <= io_rdata;
            mem_wb_rd         <= ex_mem_rd;
            mem_wb_reg_write  <= ex_mem_reg_write;
            mem_wb_wb_sel     <= ex_mem_wb_sel;
        end
    end

    // =======================================================================
    // WB
    // =======================================================================
    assign wb_reg_write = mem_wb_reg_write;
    assign wb_rd        = mem_wb_rd;

    // Pick a byte / half-word out of the loaded word and extend it to 32 bits
    // (this used to happen inside dmem; it moved here because the word now arrives in WB).
    logic [31:0] load_value, mem_wb_mem_rdata;
    logic [7:0]  ld_b;
    logic [15:0] ld_h;

    always_comb begin
        case (mem_wb_byte_off)
            2'd0:    ld_b = dmem_word[7:0];
            2'd1:    ld_b = dmem_word[15:8];
            2'd2:    ld_b = dmem_word[23:16];
            default: ld_b = dmem_word[31:24];
        endcase
        ld_h = mem_wb_byte_off[1] ? dmem_word[31:16] : dmem_word[15:0];
        case (mem_wb_funct3)
            3'b000:  load_value = {{24{ld_b[7]}},  ld_b};     // lb
            3'b001:  load_value = {{16{ld_h[15]}}, ld_h};     // lh
            3'b100:  load_value = {24'd0, ld_b};              // lbu
            3'b101:  load_value = {16'd0, ld_h};              // lhu
            default: load_value = dmem_word;                  // lw
        endcase
    end

    assign mem_wb_mem_rdata = mem_wb_is_io ? mem_wb_io_rdata: load_value;

    always_comb begin
        case (mem_wb_wb_sel)
            `WB_MEM: wb_data = mem_wb_mem_rdata;
            `WB_PC4: wb_data = mem_wb_pc_plus4;
            default: wb_data = mem_wb_alu_result;
        endcase
    end

endmodule

`default_nettype wire
