// Instruction memory, block-RAM style: the read happens ON THE CLOCK EDGE.
// Give it an address during a cycle; the instruction comes out after the next edge.
// FPGA block RAM only works this way, so Quartus can place this in block RAM.

module imem_bram #(
    parameter int    WORDS     = 4096,     // 16 KB
    parameter        INIT_FILE = ""        // program to preload (hex, one word per line)
) (
    input  logic        clk,
    input  logic [31:0] addr,
    output logic [31:0] instr
);

    logic [31:0] mem [0:WORDS-1];

    initial begin
        for (int i = 0; i < WORDS; i++) mem[i] = 32'h00000013;    // nop
        if (INIT_FILE != "") $readmemh(INIT_FILE, mem);
    end

    always_ff @(posedge clk)
        instr <= mem[addr[$clog2(WORDS)+1:2]];

endmodule
