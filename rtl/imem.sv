// Instruction memory (read-only from the CPU's point of view).
//
// Holds the program. The CPU gives it the PC, and it returns the 32-bit
// instruction stored at that address.
//
// Memory is an array of 32-bit words. Addresses count BYTES, and each
// instruction is 4 bytes, so word number = address / 4 = addr[..:2].
// (Dropping the bottom 2 bits is the same as dividing by 4.)
//
// The tests load programs by writing straight into `mem`.

module imem #(
    parameter int WORDS = 4096          // 4096 words = 16 KB of program space
) (
    input  logic [31:0] addr,
    output logic [31:0] instr
);

    logic [31:0] mem [0:WORDS-1];

    initial begin
        for (int i = 0; i < WORDS; i++) mem[i] = 32'h00000013;  // fill with "nop" (addi x0, x0, 0)
    end

    assign instr = mem[addr[$clog2(WORDS)+1:2]];

endmodule
