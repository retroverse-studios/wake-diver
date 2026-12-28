"""Check that the air bar and the words are never in a colour the maze uses,
and that the band of light never turns a row into another hue.

    python3 tests/test_colours.py

Reads the colour tables out of the built cartridge. A colour's high four bits
are its hue. Hue 0 is grey: white words may share it with the last wreck's dark
grey hold, if they are far brighter.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM = open(os.path.join(ROOT, "build", "wake-diver.bin"), "rb").read()
SYM = {}
for line in open(os.path.join(ROOT, "build", "wake-diver.sym"), encoding="utf-8"):
    m = re.match(r"(\S+)\s+([0-9a-f]{4})\b", line)
    if m:
        SYM[m[1]] = int(m[2], 16)
WRECKS = SYM["WRECKS"]


def table(name, n):
    at = SYM["SL_LIFE"] * 2048 + SYM[name] - 0xF000
    return list(ROM[at:at + n])


maze = {SYM["CHART_COL"], *table("Water", 8 * WRECKS), *table("Hold", 8 * WRECKS),
        *table("CutCol", 8), *table("Blood", 8)}
maze |= {(c + 2) & 0xFF for c in table("Water", 8 * WRECKS)}     # the band of light
text = {SYM[n] for n in ("BAR_COL", "BAR_LOW", "BAR_DIM", "WORD_COL")} | set(table("MsgColour", SYM["M_EASY"]))


def clash(t, m):
    return t >> 4 == m >> 4 and (t >> 4 != 0 or (t & 15) - (m & 15) < 6)


bad = sorted((t, m) for t in text for m in maze if clash(t, m))
print("maze hues:", " ".join(f"{h:X}" for h in sorted({c >> 4 for c in maze})),
      "  bar and words:", " ".join(f"${c:02X}" for c in sorted(text)))
for t, m in bad:
    print(f"FAIL: ${t:02X} below the picture is too like ${m:02X} in it")
wraps = [c for c in table("Water", 8 * WRECKS) if (c + 2) >> 4 != c >> 4]
for c in wraps:
    print(f"FAIL: the band of light turns ${c:02X} into ${(c + 2) & 0xFF:02X}, another hue")
bad += wraps
print("FAIL" if bad else "ok: the bar and the words share no colour with the maze, and the light keeps to its hue")
sys.exit(bool(bad))
