"""Compare cycle counts of the single-cycle and pipelined CPUs.

Run first:  make TEST=perf_cpu  and  make TEST=perf_pipe
Then:       python3 perf_report.py
"""

import json
import pathlib

HERE = pathlib.Path(__file__).parent
single = json.loads((HERE / "perf_cpu.json").read_text())
pipe = json.loads((HERE / "perf_cpu_pipe.json").read_text())

print(f"{'test':8s} {'instructions':>12s} {'pipe cycles':>12s} {'CPI':>6s}")
print("-" * 42)
for name, instrs in single.items():
    cycles = pipe[name]
    print(f"{name:8s} {instrs:12d} {cycles:12d} {cycles / instrs:6.2f}")

total_i = sum(single.values())
total_c = sum(pipe.values())
print("-" * 42)
print(f"{'TOTAL':8s} {total_i:12d} {total_c:12d} {total_c / total_i:6.2f}")
