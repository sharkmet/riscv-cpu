"""Turn a raw binary (from objcopy) into a hex file: one 32-bit word per line,
the format $readmemh expects. RISC-V is little-endian, so byte 0 is the lowest byte."""

import sys

raw = open(sys.argv[1], "rb").read()
raw += b"\0" * (-len(raw) % 4)
# Optional 3rd argument: pad to this many words, so $readmemh fills its whole range
# (and doesn't warn that the file is shorter than the memory).
if len(sys.argv) > 3:
    raw += b"\0" * (int(sys.argv[3]) * 4 - len(raw))
with open(sys.argv[2], "w") as f:
    for i in range(0, len(raw), 4):
        f.write(f"{int.from_bytes(raw[i:i + 4], 'little'):08x}\n")
