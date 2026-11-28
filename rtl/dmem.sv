// Data memory: what loads (lb/lh/lw/lbu/lhu) and stores (sb/sh/sw) use.
//
// Memory is byte-addressed (every byte has its own address), but stored here
// as 32-bit words. So:
//   word number   = addr[..:2]   (which 4-byte word)
//   byte in word  = addr[1:0]    (which of its 4 bytes: 0, 1, 2 or 3)
//
// RISC-V is LITTLE-ENDIAN: byte 0 of a word is its lowest 8 bits [7:0],
// byte 3 is its highest 8 bits [31:24].
//
// funct3 (from the instruction) says the size:
//   000 lb / sb     1 byte, sign-extended on load
//   001 lh / sh     2 bytes, sign-extended on load
//   010 lw / sw     4 bytes
//   100 lbu         1 byte, zero-extended
//   101 lhu         2 bytes, zero-extended
//
// Reads are combinational. Writes happen on the rising clock edge.

module dmem #(
    parameter int WORDS = 4096          // 16 KB of data
) (
    input  logic        clk,
    input  logic [31:0] addr,
    input  logic [2:0]  funct3,
    input  logic        we,             // write enable (stores)
    input  logic [31:0] wdata,          // value to store (from rs2)
    output logic [31:0] rdata           // loaded value, already sized and extended
);

    logic [31:0] mem [0:WORDS-1];

    initial begin
        for (int i = 0; i < WORDS; i++) mem[i] = 32'd0;
    end

    logic [$clog2(WORDS)-1:0] word;
    logic [1:0]               byte_off;
    logic [31:0]              word_data;

    assign word      = addr[$clog2(WORDS)+1:2];
    assign byte_off  = addr[1:0];
    assign word_data = mem[word];

    // ---------------- loads ----------------
    logic [7:0]  b;
    logic [15:0] h;

    always_comb begin
        // Pick out the right byte / half-word from the 32-bit word.
        case (byte_off)
            2'd0: b = word_data[7:0];
            2'd1: b = word_data[15:8];
            2'd2: b = word_data[23:16];
            default: b = word_data[31:24];
        endcase
        h = byte_off[1] ? word_data[31:16] : word_data[15:0];

        case (funct3)
            3'b000:  rdata = {{24{b[7]}},  b};    // lb:  sign-extend byte
            3'b001:  rdata = {{16{h[15]}}, h};    // lh:  sign-extend half
            3'b100:  rdata = {24'd0, b};          // lbu: zero-extend byte
            3'b101:  rdata = {16'd0, h};          // lhu: zero-extend half
            default: rdata = word_data;           // lw
        endcase
    end

    // ---------------- stores ----------------
    // Only change the bytes being stored; leave the rest of the word alone.
    always_ff @(posedge clk) begin
        if (we) begin
            case (funct3[1:0])
                2'b00: case (byte_off)                         // sb
                    2'd0: mem[word][7:0]   <= wdata[7:0];
                    2'd1: mem[word][15:8]  <= wdata[7:0];
                    2'd2: mem[word][23:16] <= wdata[7:0];
                    default: mem[word][31:24] <= wdata[7:0];
                endcase
                2'b01: if (byte_off[1]) mem[word][31:16] <= wdata[15:0];   // sh
                       else             mem[word][15:0]  <= wdata[15:0];
                default: mem[word] <= wdata;                   // sw
            endcase
        end
    end

endmodule
