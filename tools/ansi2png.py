"""Render a terminal capture with 256-colour ANSI codes to a PNG (for the README).

Usage:  cd sw && make run PROG=demo > demo.out && python3 ../tools/ansi2png.py demo.out ../docs/demo.png
Needs Pillow (pip install pillow) and the DejaVu Sans Mono font.
"""
import re, sys
from PIL import Image, ImageDraw, ImageFont

def xterm256(n):
    base = [(0,0,0),(205,49,49),(13,188,121),(229,229,16),(36,114,200),(188,63,188),(17,168,205),(229,229,229),
            (102,102,102),(241,76,76),(35,209,139),(245,245,67),(59,142,234),(214,112,214),(41,184,219),(255,255,255)]
    if n < 16: return base[n]
    if n < 232:
        n -= 16; lv = [0,95,135,175,215,255]
        return (lv[n//36], lv[(n//6)%6], lv[n%6])
    g = 8 + (n-232)*10; return (g,g,g)

text = open(sys.argv[1], encoding="utf-8", errors="replace").read()
text = text.split("[sim]")[0].rstrip() + "\n"
BG = (24, 24, 28); FG = (220, 220, 220)
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 16)
font_b = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 16)
cw = int(font.getlength("M")); ch = 20
lines = text.split("\n")
cols = max(len(re.sub(r"\x1b\[[0-9;]*m", "", l)) for l in lines) + 2
img = Image.new("RGB", (cols*cw + 20, len(lines)*ch + 20), BG)
d = ImageDraw.Draw(img)
for y, line in enumerate(lines):
    fg, bg, bold, x = FG, None, False, 0
    for tok in re.split(r"(\x1b\[[0-9;]*m)", line):
        if tok.startswith("\x1b["):
            p = [int(v) for v in tok[2:-1].split(";") if v != ""] or [0]
            i = 0
            while i < len(p):
                if p[i] == 0: fg, bg, bold = FG, None, False
                elif p[i] == 1: bold = True
                elif p[i] == 38 and p[i+1] == 5: fg = xterm256(p[i+2]); i += 2
                elif p[i] == 48 and p[i+1] == 5: bg = xterm256(p[i+2]); i += 2
                i += 1
            continue
        for c in tok:
            px, py = 10 + x*cw, 10 + y*ch
            if bg: d.rectangle([px, py, px+cw, py+ch], fill=bg)
            if c == "\u2580":                      # upper half block: top half fg, bottom half bg
                d.rectangle([px, py, px+cw, py+ch//2], fill=fg)
            elif c != " ": d.text((px, py+1), c, fill=fg, font=font_b if bold else font)
            x += 1
img.save(sys.argv[2])
print(img.size)
