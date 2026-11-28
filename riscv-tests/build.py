"""Build the official rv32ui riscv-tests into hex files for our CPU.

Needs: the RISC-V GCC toolchain (riscv64-unknown-elf-gcc) and a clone of
https://github.com/riscv-software-src/riscv-tests (with its env submodule).

Usage:  python3 build.py /path/to/riscv-tests

For each test it writes hex/<name>.text.hex and hex/<name>.data.hex:
one 32-bit word per line, in hex. The cocotb harness loads these into imem/dmem.
The prebuilt hex files are committed, so you only need this to rebuild them.
"""

import pathlib
import subprocess
import sys

# fence_i needs self-modifying code (writing instructions as data) and ma_data
# needs misaligned access support; our Harvard, aligned-only CPU supports neither.
TESTS = [
    "simple", "add", "addi", "and", "andi", "auipc",
    "beq", "bge", "bgeu", "blt", "bltu", "bne",
    "jal", "jalr", "lb", "lbu", "lh", "lhu", "lw", "ld_st", "lui",
    "or", "ori", "sb", "sh", "sw", "st_ld",
    "sll", "slli", "slt", "slti", "sltiu", "sltu",
    "sra", "srai", "srl", "srli", "sub", "xor", "xori",
]

PREFIX = "riscv64-unknown-elf-"
HERE = pathlib.Path(__file__).resolve().parent


def run(cmd):
    subprocess.run(cmd, check=True)


def to_words(raw):
    raw += b"\0" * (-len(raw) % 4)
    return [int.from_bytes(raw[i:i + 4], "little") for i in range(0, len(raw), 4)]


def main(src):
    src = pathlib.Path(src)
    out = HERE / "hex"
    build = HERE / "build"
    out.mkdir(exist_ok=True)
    build.mkdir(exist_ok=True)
    for t in TESTS:
        elf = build / f"{t}.elf"
        run([
            PREFIX + "gcc", "-march=rv32i", "-mabi=ilp32", "-static", "-nostdlib",
            "-nostartfiles", "-I", str(HERE / "env"), "-I", str(src / "isa/macros/scalar"),
            "-T", str(HERE / "env/link.ld"), str(src / f"isa/rv32ui/{t}.S"), "-o", str(elf),
        ])
        for sec in ("text", "data"):
            binf = build / f"{t}.{sec}.bin"
            run([PREFIX + "objcopy", "-O", "binary", "-j", f".{sec}", str(elf), str(binf)])
            words = to_words(binf.read_bytes())
            (out / f"{t}.{sec}.hex").write_text("".join(f"{w:08x}\n" for w in words))
        print(f"{t:8s} text={len((out / f'{t}.text.hex').read_text().split())} words")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "riscv-tests")
