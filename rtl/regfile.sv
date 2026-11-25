// RV32I register file: 32 registers (x0..x31), each 32 bits.
//
// - 2 read ports: combinational (output changes as soon as rs1/rs2 change)
// - 1 write port: synchronous (value is stored on the rising clock edge)
// - x0 is hardwired to 0: writes to it are ignored, reads always return 0

module regfile (
    input  logic        clk,

    // Read port 1
    input  logic [4:0]  rs1,        // which register to read (0..31)
    output logic [31:0] rs1_data,

    // Read port 2
    input  logic [4:0]  rs2,
    output logic [31:0] rs2_data,

    // Write port
    input  logic        we,         // write enable: only write when 1
    input  logic [4:0]  rd,         // which register to write
    input  logic [31:0] rd_data     // value to write
);

    // The storage: an array of 32 registers, each 32 bits wide.
    logic [31:0] regs [0:31];

    // Start every register at 0 (simulation only; real hardware ignores this).
    initial begin
        for (int i = 0; i < 32; i++) regs[i] = 32'd0;
    end

    always_ff @(posedge clk) begin
        if ((we == 1) && (rd != 5'd0)) begin
            regs[rd] <= rd_data;
        end
    end

    assign rs1_data = (rs1 != 4'h0) ? regs[rs1] : 32'd0;
    assign rs2_data = (rs2 != 4'h0) ? regs[rs2] : 32'd0;

endmodule
