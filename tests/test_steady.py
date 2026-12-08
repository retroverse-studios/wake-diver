"""Check the steady picture against the shimmer, dot for dot and colour for colour.

    python3 tests/test_steady.py build/wake-diver.bin build/steady-test.bin

The right difficulty switch chooses the picture: B draws half the columns a
frame (the shimmer), A draws all of them on every frame in scanlines. The
second ROM is the same cartridge built with -DFORCE_STEADY=1, which keeps the
steady picture whatever the switch says, because the checker cannot move the
switch. Both are played the same way in the atari-2600 skill's checker.

At each scene two frames running are looked at. A shimmer frame shows the
even 8-dot strips or the odd ones, on both lines of each row. The steady
frame of the same number must show the same strips in the same colours, the
even ones on each row's top line and the odd ones on its bottom line, and
between the two frames every strip is checked. Outside the picture both must
be black. Every frame of both must be 262 lines.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

CHECK = Path.home() / ".claude/skills/atari-2600/scripts/check.mjs"
# name: (presses, the first of the two frames to look at)
SCENES = {
    "the title": ([], 300),
    "the title, another wreck": (["right@300"], 420),
    "the title, the menu on the level": (["down@300"], 420),
    "Calder's chart": (["fire@300-520"], 500),
    "the descent": (["fire@300"], 400),
    "inside the wreck": (["fire@300", "fire@340"], 560),
    "after a step and a turn": (["fire@300", "fire@340", "up@560", "right@620"], 720),
}
X0, Y0 = 32, 16                      # the picture's left edge and first line, in TIA dots and lines
LINES = 212


def run(rom, out, taps, f):
    """Play the ROM; return its timing line and the frames f and f + 1."""
    copy = os.path.join(out, "rom.bin")      # the checker saves its shots beside the ROM
    Path(copy).write_bytes(Path(rom).read_bytes())
    args = ["node", str(CHECK), copy, "--cart", "3E", "--frames", str(f + 5), "--shots", f"{f},{f + 1}"]
    for t in taps:
        args += ["--tap", t]
    res = subprocess.run(args, capture_output=True, text=True)
    timing = next((l for l in res.stdout.splitlines() if l.startswith("TIMING")), res.stdout + res.stderr)
    return timing, [Image.open(os.path.join(out, f"rom-f{n}.png")).convert("RGB") for n in (f, f + 1)]


def dot(im, x, line):
    """The colour of TIA dot x on scanline `line`; screenshots are 4 by 2 per dot."""
    return im.getpixel((4 * x + 1, 2 * line))


BLACK = (0, 0, 0)


def main(flick_rom, steady_rom):
    results = []
    for name, (taps, f) in SCENES.items():
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            t_f, flicks = run(flick_rom, a, taps, f)
            t_s, steadies = run(steady_rom, b, taps, f)
        results.append(("TIMING OK" in t_f, f"{name}, shimmer: {t_f}"))
        results.append(("TIMING OK" in t_s, f"{name}, steady: {t_s}"))
        wrong, lit, parities = [], 0, set()
        for fl, st in zip(flicks, steadies):
            # which strips this shimmer frame shows: the others are all black
            shown = {((x - X0) // 8) & 1 for row in range(80) for x in range(X0, X0 + 96)
                     if dot(fl, x, Y0 + 2 * row) != BLACK}
            if len(shown) > 1:
                wrong.append(("a shimmer frame shows both kinds of strip",))
                continue
            parities |= shown
            for line in range(LINES):
                for x in range(160):
                    got = dot(st, x, line)
                    inside = X0 <= x < X0 + 96 and Y0 <= line < Y0 + 160
                    if not inside:
                        want = BLACK
                        if dot(fl, x, line) != BLACK:
                            wrong.append((x, line, "shimmer lit outside the picture"))
                    else:
                        row, half = divmod(line - Y0, 2)
                        strip = ((x - X0) // 8) & 1
                        if strip != half:
                            want = BLACK                    # not this strip's line
                        elif strip in shown:
                            want = dot(fl, x, Y0 + 2 * row)
                            if dot(fl, x, Y0 + 2 * row + 1) != want:
                                wrong.append((x, line, "shimmer's two lines differ"))
                            lit += want != BLACK
                        else:
                            continue                        # the other frame checks this strip
                    if got != want:
                        wrong.append((x, line, got, want))
        results.append((parities == {0, 1}, f"{name}: the two shimmer frames show the even strips and the odd"))
        results.append((not wrong and lit > 200,
                        f"{name}: every dot of the steady picture as the shimmer has it, {lit} lit"
                        f" ({len(wrong)} wrong, first {wrong[:3]})"))
    for ok, what in results:
        print(f"  {'ok  ' if ok else 'FAIL'}  {what}")
    good = all(ok for ok, _ in results)
    print("ALL PASS" if good else "FAILED")
    sys.exit(0 if good else 1)


if __name__ == "__main__":
    main(*sys.argv[1:3])
