#!/usr/bin/env python3
"""Draw the manual's pictures from the cartridge itself.

    python3 tools/manual_pictures.py [out_dir]       (default manual/pictures)

The rules model in tests/test_dive.py plans a dive on Normal: take the
harpoon, spear the shark and the eel, take the chest and swim home. Then
6502.ts, the emulator the web page plays the game in, runs the cartridge
with those pushes on the stick and saves the frames. Each picture is two
frames laid over each other, as the eye sees the 30 Hz flicker.

Needs node and the atari-2600 skill's check.mjs, which has 6502.ts with it.
Set CHECK_MJS if it lives somewhere else. Run `make` first.
"""
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(ROOT, "tests"), HERE, os.path.join(ROOT, "kit", "tools")]
sys.dont_write_bytecode = True
import test_dive as T  # noqa: E402

CHECK = os.environ.get("CHECK_MJS", os.path.expanduser("~/.claude/skills/atari-2600/scripts/check.mjs"))
ROM = os.path.join(ROOT, "build", "wake-diver.bin")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "manual", "pictures")

START = 480         # the first frame in the wreck: fire at 150 sends the diver down
GAP = 34            # frames from one push to the next
MAP_HOLD = 90       # fire held this long, once, to show the map


def armed_plan():
    """Take the harpoon, spear the shark and the eel, then the chest and home."""
    m, script = T.Dive(), ""
    for want, left in ((lambda s: s.spears == 3, lambda s: T.distances(T.HARPOON)[s.pos]),
                       (lambda s: s.srest == T.DEAD, lambda s: 0),
                       (lambda s: s.eel == T.EEL_DEAD, lambda s: 0),
                       (lambda s: s.state == 2, T.homeward)):
        path, m = T.search(m, want, left)
        script += path
    return script


def says(m):
    """The words on screen in state m, which the search leaves unset."""
    c = m.clone()
    c.swum = set()
    c.look()
    return c.msg


def sights_plan():
    """Unarmed: past the eel's hole while its eyes show, to the chest, then
    in the shark's line."""
    m, script = T.Dive(), ""
    for msg in ("M_EYES", "M_GLINT", "M_SHARK"):
        path, m = T.search(m, lambda s, msg=msg: says(s) == msg, lambda s: 0)
        script += path
    return script


def states(script):
    """The words on screen after each push."""
    walk, out = T.Dive(), []
    for k in script:
        walk.push(k)
        out.append(walk.msg)
    return out


def capture(script, want, fixed=None, map_after=None):
    """Play script after the title and the descent. want: picture name ->
    the message whose first showing it catches. fixed: name -> frame.
    map_after: hold fire for the map after the push that first shows this
    message. -> {name: picture}"""
    said = states(script)
    taps = ["--tap", "fire@150"]
    t, at, shots = START, [], dict(fixed or {})
    for i, k in enumerate(script):
        name = dict(U="up", D="down", L="left", R="right", W="fire")[k]
        taps += ["--tap", f"{name}@{t}"]
        at.append(t + 28)
        t += GAP
        if map_after and said[i] == map_after and "map" not in shots:
            taps += ["--tap", f"fire@{t}-{t + MAP_HOLD}"]
            shots["map"] = t + MAP_HOLD - 10
            t += MAP_HOLD + 30
    for name, msg in want.items():
        if msg not in said:
            sys.exit(f"{name}: the plan never shows {msg}")
        shots[name] = at[said.index(msg)]
    end = max(shots.values()) + 10
    with tempfile.TemporaryDirectory() as run:
        rom = os.path.join(run, "wake-diver.bin")
        with open(ROM, "rb") as src, open(rom, "wb") as dst:
            dst.write(src.read())
        frames = ",".join(f"{f},{f + 1}" for f in sorted(shots.values()))
        log = subprocess.run(["node", CHECK, rom, "--cart", "3E", "--frames", str(end), "--shots", frames, *taps],
                             capture_output=True, text=True)
        if log.returncode:
            sys.exit(log.stdout + log.stderr)
        pictures = {}
        for name, f in shots.items():
            a = Image.open(os.path.join(run, f"wake-diver-f{f}.png")).convert("RGB")
            b = Image.open(os.path.join(run, f"wake-diver-f{f + 1}.png")).convert("RGB")
            pictures[name] = ImageChops.lighter(a, b).crop((96, 16, 544, 366))
    return pictures


def main():
    if not os.path.exists(ROM):
        sys.exit(f"{ROM}: run make first")
    armed = armed_plan()
    unarmed = sights_plan()
    pictures = capture(armed, {"jellyfish": "M_JELLY", "harpoon": "M_HARPOON", "fin": "M_FIN",
                               "spear": "M_HIT", "eel": "M_EEL", "salvage": "M_GOT", "hatch": "M_HATCH",
                               "home": "M_WIN"},
                       fixed={"title": 60, "descent": 236, "walk": 378, "door": 404, "inside": START - 20},
                       map_after="M_GOT")
    pictures.update(capture(unarmed, {"hole": "M_HOLE", "eyes": "M_EYES", "glint": "M_GLINT",
                                       "shark": "M_SHARK"}))
    os.makedirs(OUT, exist_ok=True)
    for name, im in pictures.items():
        im.save(os.path.join(OUT, f"{name}.png"), optimize=True)
    print(f"{len(pictures)} pictures in {os.path.relpath(OUT, ROOT)}, from {len(armed)} and {len(unarmed)} pushes")


if __name__ == "__main__":
    main()
