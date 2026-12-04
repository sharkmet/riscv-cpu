# Timing constraints: tell Quartus the clock is 50 MHz (a 20 ns period).
# The Timing Analyzer then reports whether the design is fast enough, and its
# maximum frequency (Fmax).

create_clock -name CLOCK_50 -period 20.000 [get_ports CLOCK_50]
derive_clock_uncertainty

# The button and the output pins aren't timed against the clock: the button is
# synchronised in fpga_top.sv, and UART/LED pins change far slower than 50 MHz.
set_false_path -from [get_ports KEY0]
set_false_path -to   [get_ports {UART_TXD LEDR[*]}]
