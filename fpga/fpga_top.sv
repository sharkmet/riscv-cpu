// FPGA top level: connects the CPU to the board's pins.
//   CLOCK_50   50 MHz board clock
//   KEY0       push button (pressed = 0): hold to reset the CPU
//   UART_TXD   serial output, to a USB-to-serial adapter (115200 baud)
//   LEDR[0]    blinks about twice a second: "the clock is running"
//
// The program is baked into the memories at compile time from demo.text.hex and
// demo.data.hex (copy them into this folder first, see README.md).

module fpga_top (
    input  logic       CLOCK_50,
    input  logic       KEY0,
    output logic       UART_TXD,
    output logic [9:0] LEDR
);

    // ---- reset: synchronise the button to the clock, and reset at power-up ----
    // The button can change at any moment, so it passes through two flip-flops
    // first (a "synchroniser") to avoid a half-changed value reaching the CPU.
    logic       btn_meta, btn_sync;
    logic [7:0] por_count = 8'd0;        // power-on reset: hold reset for 255 cycles at startup
    logic       rst;

    always_ff @(posedge CLOCK_50) begin
        btn_meta <= ~KEY0;
        btn_sync <= btn_meta;
        if (por_count != 8'hFF) por_count <= por_count + 8'd1;
    end

    assign rst = btn_sync | (por_count != 8'hFF);

    // ---- the CPU ----
    cpu_pipe #(
        .UART_CLKS_PER_BIT(434),               // 50 MHz / 115200 baud
        .IMEM_INIT("demo.text.hex"),
        .DMEM_INIT("demo.data.hex")
    ) u_cpu (
        .clk(CLOCK_50),
        .rst(rst),
        .uart_txd(UART_TXD)
    );

    // ---- heartbeat LED ----
    logic [24:0] blink;
    always_ff @(posedge CLOCK_50) blink <= blink + 25'd1;

    assign LEDR = {9'd0, blink[24]};

endmodule
