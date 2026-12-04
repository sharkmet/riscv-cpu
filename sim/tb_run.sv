// Runs a compiled program on the pipelined CPU and prints whatever it sends
// over the UART, like a serial terminal.
//
//   vvp sim.vvp +text=prog.text.hex +data=prog.data.hex
//
// The program ends by storing its exit code to 0x1000_000C (see sw/crt0.S).

`timescale 1ns/1ps

module tb_run;

    localparam int  CLKS_PER_BIT = 4;            // fast UART for simulation
    localparam int  DATA_BASE    = 32'h2000;     // where link.ld puts the data
    localparam longint MAX_CYCLES = 200_000_000;

    logic clk = 1'b0;
    logic rst = 1'b1;
    wire  txd;

    cpu_pipe #(.UART_CLKS_PER_BIT(CLKS_PER_BIT)) dut (.clk(clk), .rst(rst), .uart_txd(txd));

    always #5 clk = ~clk;

    // ---------------- load the program, then release reset ----------------
    string text_file, data_file;
    longint cycle = 0;

    initial begin
        if (!$value$plusargs("text=%s", text_file)) $fatal(1, "missing +text=<file>");
        if (!$value$plusargs("data=%s", data_file)) $fatal(1, "missing +data=<file>");
        #1;     // after imem/dmem's own initial blocks have filled them
        $readmemh(text_file, dut.u_imem.mem);
        $readmemh(data_file, dut.u_dmem.mem, DATA_BASE / 4);
        repeat (3) @(posedge clk);
        rst = 1'b0;
    end

    always @(posedge clk) if (!rst) cycle <= cycle + 1;

    // ---------------- UART receiver: decode txd and print each byte ----------------
    logic [7:0] rx_byte;

    initial begin
        wait (!rst);
        forever begin
            @(negedge txd);                                    // start bit
            repeat (CLKS_PER_BIT / 2) @(posedge clk);          // middle of the start bit
            for (int i = 0; i < 8; i++) begin
                repeat (CLKS_PER_BIT) @(posedge clk);          // middle of data bit i
                rx_byte[i] = txd;
            end
            repeat (CLKS_PER_BIT) @(posedge clk);              // stop bit
            $write("%c", rx_byte);
            $fflush();
        end
    end

    // ---------------- stop when the program exits ----------------
    int exit_code;

    always @(posedge clk) begin
        if (!rst && dut.ex_mem_mem_write && dut.ex_mem_alu_result == 32'h1000_000C) begin
            exit_code = dut.ex_mem_rs2_data;
            repeat (20 * CLKS_PER_BIT) @(posedge clk);         // let the last character finish
            $display("\n[sim] program exited with code %0d after %0d cycles", exit_code, cycle);
            $finish;
        end
        if (cycle == MAX_CYCLES) begin
            $display("\n[sim] stopped: no exit after %0d cycles (PC = 0x%08h)", cycle, dut.pc);
            $finish;
        end
    end

endmodule
