// Data memory, block-RAM style: reads AND writes happen on the clock edge.
// The read returns the whole 32-bit word; picking out a byte or half-word and
// sign-extending it happens in the CPU's WB stage, one cycle later.
//
// Byte and half-word stores use BYTE ENABLES: a 4-bit mask saying which of the
// word's 4 bytes to change. Each word is stored as 4 separate bytes ([3:0][7:0]),
// which is the coding style Quartus recognises as byte-enabled block RAM.

module dmem_bram #(
    parameter int WORDS     = 4096,        // 16 KB
    parameter int INIT_BASE = 2048,        // word where INIT_FILE is loaded (0x2000 / 4)
    parameter     INIT_FILE = ""
) (
    input  logic        clk,
    input  logic [31:0] addr,
    input  logic [2:0]  funct3,      // 000 byte, 001 half, 010 word
    input  logic        we,
    input  logic [31:0] wdata,
    output logic [31:0] rdata        // the whole word at addr, one cycle later
);

    logic [3:0][7:0] mem [0:WORDS-1];      // each word = 4 bytes

    initial begin
        for (int i = 0; i < WORDS; i++) mem[i] = 32'd0;
        if (INIT_FILE != "") $readmemh(INIT_FILE, mem, INIT_BASE);
    end

    logic [$clog2(WORDS)-1:0] word;
    logic [1:0]               off;
    logic [3:0]               be;        // byte enables
    logic [31:0]              wd;        // write data, moved into the right byte lanes

    assign word = addr[$clog2(WORDS)+1:2];
    assign off  = addr[1:0];

    always_comb begin
        case (funct3[1:0])
            2'b00:   begin be = 4'b0001 << off;                   wd = {4{wdata[7:0]}};  end   // sb
            2'b01:   begin be = off[1] ? 4'b1100 : 4'b0011;       wd = {2{wdata[15:0]}}; end   // sh
            default: begin be = 4'b1111;                          wd = wdata;            end   // sw
        endcase
    end

    always_ff @(posedge clk) begin
        if (we) begin
            if (be[0]) mem[word][0] <= wd[7:0];
            if (be[1]) mem[word][1] <= wd[15:8];
            if (be[2]) mem[word][2] <= wd[23:16];
            if (be[3]) mem[word][3] <= wd[31:24];
        end
        rdata <= mem[word];
    end

endmodule
