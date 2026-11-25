// Immediate generator.
//
// Many instructions carry a constant ("immediate") inside their 32 bits,
// e.g. the 10 in `addi x1, x2, 10`. RISC-V scatters those bits around the
// instruction differently for each format. This block gathers them back
// into a normal 32-bit signed number.
//
// Bit layouts (imm[N] means "bit N of the immediate"):
//
//   I-type: imm[11:0]  = instr[31:20]
//   S-type: imm[11:5]  = instr[31:25],  imm[4:0] = instr[11:7]
//   B-type: imm[12]    = instr[31],     imm[11]   = instr[7],
//           imm[10:5]  = instr[30:25],  imm[4:1]  = instr[11:8],   imm[0] = 0
//   U-type: imm[31:12] = instr[31:12],  imm[11:0] = 0
//   J-type: imm[20]    = instr[31],     imm[19:12] = instr[19:12],
//           imm[11]    = instr[20],     imm[10:1]  = instr[30:21], imm[0] = 0
//
// Sign extension: the top bit of every immediate is ALWAYS instr[31].
// To sign-extend, copy instr[31] into all the upper bits: {N{instr[31]}}
// makes N copies of it.
//
// YOUR TASK: I-type is done as an example. Fill in S, B, U and J,
// then run `make TEST=immgen` in tests/.

`include "riscv_pkg.sv"

module immgen (
    input  logic [31:0] instr,
    output logic [31:0] imm
);

    logic [6:0] opcode;
    assign opcode = instr[6:0];

    always_comb begin
        case (opcode)
            // I-type: 12-bit immediate, sign-extended to 32 bits (20 copies + 12 bits)
            `OP_IMM, `OP_LOAD, `OP_JALR:
                imm = {{20{instr[31]}}, instr[31:20]};

            // S-type: 12-bit immediate, split into two pieces
            `OP_STORE:
                imm = {{20{instr[31]}}, instr[31:25], instr[11:7]};

            // B-type: 13-bit immediate (bit 0 is always 0), scrambled
            `OP_BRANCH:
                imm = {{19{instr[31]}}, instr[31], instr[7], instr[30:25], instr[11:8], 1'b0};

            // U-type: top 20 bits, bottom 12 bits are zero (no sign extension needed)
            `OP_LUI, `OP_AUIPC:
                imm = {instr[31:12], 12'b0};

            // J-type: 21-bit immediate (bit 0 is always 0), scrambled
            `OP_JAL:
                imm = {{11{instr[31]}}, instr[31], instr[19:12], instr[20], instr[30:21], 1'b0};

            // R-type has no immediate
            default:
                imm = 32'd0;
        endcase
    end

endmodule
