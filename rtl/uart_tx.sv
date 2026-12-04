// UART transmitter: sends one byte as  start bit (0), 8 data bits LSB first, stop bit (1).
// The line idles at 1. Each bit is held for CLKS_PER_BIT clock cycles.
//   e.g. 50 MHz clock / 115200 baud = 434 clocks per bit.
//
// To send: when busy == 0, put the byte on `data` and pulse `start` for one cycle.

`default_nettype none

module uart_tx #(
    parameter int CLKS_PER_BIT = 434
) (
    input  logic       clk,
    input  logic       rst,
    input  logic [7:0] data,
    input  logic       start,
    output logic       txd,      // the serial line
    output logic       busy
);

    // The 10 bits to send, in order from bit 0: start(0), data[0..7], stop(1).
    // Each bit time, the frame shifts right by one, and txd outputs frame[0].
    logic [9:0]  frame;
    logic [3:0]  bits_left;      // bits still to send (10 down to 0)
    logic [15:0] clk_count;      // counts clocks within the current bit

    assign busy = (bits_left != 0);
    assign txd  = busy ? frame[0] : 1'b1;    // idle high

    always_ff @(posedge clk) begin
        if (rst) begin
            bits_left <= 0;
            clk_count <= 0;
        end else if (!busy && start == 1'b1) begin
            frame     <= {1'b1, data, 1'b0};
            bits_left <= 10;
            clk_count <= 0;
        end else if (busy) begin
            if (clk_count == CLKS_PER_BIT - 1) begin
                clk_count <= 0;
                frame     <= frame >> 1;
                bits_left <= bits_left - 1;
            end else begin
                clk_count <= clk_count + 1;
            end
        end
        
    end

endmodule

`default_nettype wire
