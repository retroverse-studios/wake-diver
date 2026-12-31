#!/usr/bin/env python3
"""Draw the manual's pictures from the cartridge itself.

    python3 tools/manual_pictures.py [out_dir]       (default manual/pictures)
    WRECK=1 python3 tools/manual_pictures.py         the Wick's, named wick-*.png
    WRECK=2 python3 tools/manual_pictures.py         the Plenty's, named plenty-*.png
    WRECK=3 python3 tools/manual_pictures.py         the Evensong's, named evensong-*.png
    WRECK=4 python3 tools/manual_pictures.py         the Dulcie May's, named dulcie-*.png
    WRECK=5 python3 tools/manual_pictures.py         the last wreck's, named noname-*.png

Also draws manual/dive.gif: the title, the descent, the walk in and the whole
armed dive, a picture for each turn.

The rules model in tests/test_dive.py plans a dive on Normal: take the
harpoon, go down to the hold, spear the shark and the eel, take the chest and
swim home. Then
6502.ts, the emulator the web page plays the game in, runs the cartridge
with those pushes on the stick and saves the frames. Each picture is two
frames laid over each other, as the eye sees the 30 Hz flicker.

Needs node and the atari-2600 skill's check.mjs, which has 6502.ts with it.
Set CHECK_MJS if it lives somewhere else. `make manual` builds the ROM it plays.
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
ROM = os.path.join(ROOT, "build", "solid-test.bin")     # SOLID: no dark lines, which prints better
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "manual", "pictures")

FIRE = (150, 180, 300, 400, 500, 600)[T.WRECK]   # fire sends the diver down, after right at 100, 200... chose the wreck
CHOOSE = [f"right@{100 * (n + 1)}" for n in range(T.WRECK)]
WEED = 0            # the Plenty's weed as the dive starts (sown())
WIRED = None        # the last wreck's wiring and depth as the dive starts (watched())
START = FIRE + 340  # the first frame in the wreck: a tap of fire dives as it is let go, 10 frames on
GAP = 34            # frames from one push to the next
MAP_HOLD = 90       # fire held this long, once, to show the map


def fresh():
    """A new dive in the model, with the weed the cartridge grew."""
    m = T.Dive()
    m.weed = WEED
    if WIRED:
        m.jdir, m.jwait = WIRED
        m.depth = T.V.DEPTHS[m.jwait // 3]
        m.air_time = T.V.air_time(m.depth)
    return m


def armed_plan():
    """Take the harpoon, spear the shark and the eel, then the chest and home."""
    m, script = fresh(), ""
    for want, left in ((lambda s: s.spears == 3, lambda s: T.distances(T.HARPOON)[s.pos]),
                       (lambda s: s.srest == T.DEAD, lambda s: 0),
                       (lambda s: s.eel == T.EEL_DEAD or not T.EEL, lambda s: 0),
                       (lambda s: s.got and says(s) == "M_HATCH", lambda s: 0),
                       (lambda s: s.state == 2, T.homeward)):
        path, m = T.search(m, want, left)
        script += path
    return script


def tank_plan():
    """The Wick's: face the spare tank from the square before it, take it,
    then the lens and home. -> the pushes, and which shows the tank close."""
    m, script = fresh(), ""
    path, m = T.search(m, lambda s: s.spears == T.LYING and s.pos + T.V.STEP[s.facing] == T.HARPOON
                       and says(s) == "M_METAL", lambda s: 0)
    script += path
    close = len(script) - 1
    for want, left in ((lambda s: s.spears == 0, lambda s: T.distances(T.HARPOON)[s.pos]),
                       (lambda s: s.got and says(s) == "M_HATCH", lambda s: 0),
                       (lambda s: s.state == 2, T.homeward)):
        path, m = T.search(m, want, left)
        script += path
    return script, close


def says(m):
    """The words on screen in state m, which the search leaves unset."""
    c = m.clone()
    c.swum = set()
    c.look()
    return c.msg


def sights_plan():
    """Unarmed: in sight of the ladder down, past the eel's hole while its
    eyes show, to the chest, in the shark's line, then in sight of the ladder
    up."""
    m, script = fresh(), ""
    for msg in (("M_FIN", "M_DOWN", "M_LURE", "M_JAWS") if T.V.SHARK2 else ("M_DOWN", "M_LURE", "M_JAWS") if T.V.DARK
                else ("M_DOWN", "M_EYES", "M_GLINT", "M_SHARK", "M_UP")):
        path, m = T.search(m, lambda s, msg=msg: says(s) == msg, lambda s: 0)
        script += path
    return script


def states(script):
    """The words on screen after each push."""
    walk, out = fresh(), []
    for k in script:
        walk.push(k)
        out.append(walk.msg)
    return out


def capture(script, want, fixed=None, map_after=None, turns=None, pushes=None, chart=None):
    """Play script after the title and the descent. want: picture name ->
    the message whose first showing it catches. fixed: name -> frame.
    map_after: hold fire for the map after the push that first shows this
    message. turns: a list, given the names of every turn's picture and the
    map's, in the order they come. pushes: name -> the push whose picture it
    catches. chart: instead of diving, hold fire at the title over these
    frames, first and last. -> {name: picture}"""
    said = states(script)
    taps = ["--tap", f"fire@{chart[0]}-{chart[1]}" if chart else f"fire@{FIRE}"]
    for c in CHOOSE:
        taps += ["--tap", c]
    t, at, shots = START, [], dict(fixed or {})
    for i, k in enumerate(script):
        name = dict(U="up", D="down", L="left", R="right", W="fire")[k]
        taps += ["--tap", f"{name}@{t}"]
        at.append(t + 28)
        t += GAP
        if said[i] in ("M_INTO", "M_ONTO"):     # the climb is shown before the next push counts
            t += T.V.CLIMB
        if map_after and said[i] == map_after and "map" not in shots:
            taps += ["--tap", f"fire@{t}-{t + MAP_HOLD}"]
            shots["map"] = t + MAP_HOLD - 10
            t += MAP_HOLD + 30
    if turns is not None:
        for i, f in enumerate(at):
            shots[f"turn{i:03}"] = f
        turns += sorted((n for n in shots if n.startswith("turn") or n == "map"), key=shots.get)
    for name, i in (pushes or {}).items():
        shots[name] = at[i]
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


def animation(script, path):
    """The title, the way down and the walk in, then a picture for each turn."""
    descent = {f"down{f:03}": f for f in range(150, START, 8)}
    turns = []
    pictures = capture(script, {}, fixed={"title": 60, **descent}, map_after="M_GOT", turns=turns)
    names = ["title", *sorted(descent), *turns]
    times = [1500] + [130] * len(descent) + [1500 if n == "map" else 260 for n in turns]
    times[-1] = 2500
    quiet = [pictures[n].quantize(16, dither=Image.Dither.NONE) for n in names]
    quiet[0].save(path, save_all=True, append_images=quiet[1:], duration=times, loop=0, optimize=True)


def wick():
    """The Wick's: the title with it chosen, the dark, the hunter's light and
    its jaws, the lens and the hold's map."""
    (tanked, close), unarmed = tank_plan(), sights_plan()
    pictures = capture(tanked, {"took": "M_TANK", "lens": "M_GOT", "hatch": "M_HATCH"},
                       fixed={"title": 170, "inside": START - 20}, map_after="M_GOT", pushes={"tank": close})
    pictures.update(capture(unarmed, {"down": "M_DOWN", "lure": "M_LURE", "jaws": "M_JAWS"}))
    pictures.update(capture("", {}, fixed={"chart": 270}, chart=(200, 280)))
    os.makedirs(OUT, exist_ok=True)
    for name, im in pictures.items():
        im.save(os.path.join(OUT, f"wick-{name}.png"), optimize=True)
    print(f"{len(pictures)} pictures of the Wick in {os.path.relpath(OUT, ROOT)}")


def sown(names=("spos", "sdir")):
    """Run the cartridge to the start of the Plenty's dive, and read the weed
    it grew there: the same inputs give the same weed every run. Or other
    variables: names, the two to read."""
    with tempfile.TemporaryDirectory() as run:
        rom = os.path.join(run, "wake-diver.bin")
        with open(ROM, "rb") as src, open(rom, "wb") as dst:
            dst.write(src.read())
        with open(ROM[:-4] + ".sym", "rb") as src, open(rom[:-4] + ".sym", "wb") as dst:
            dst.write(src.read())
        taps = [a for c in CHOOSE for a in ("--tap", c)] + ["--tap", f"fire@{FIRE}"]
        log = subprocess.run(["node", CHECK, rom, "--cart", "3E", "--frames", str(START), "--watch", ",".join(names),
                              *taps], capture_output=True, text=True)
    weed = {}
    for line in log.stdout.splitlines():
        words = line.replace(":", " ").split()
        if len(words) >= 4 and words[0] == "frame" and words[2] in names:
            weed[words[2]] = int(words[-1])
    return weed.get(names[0], 0) | weed.get(names[1], 0) << 8


def knife_plan():
    """The Plenty's: face the knife from the square before it, take it, find
    weed in the way and cut it, then the bell and home. -> the pushes, and
    which shows the knife close."""
    m, script = fresh(), ""
    path, m = T.search(m, lambda s: s.spears == T.LYING and s.pos + T.V.STEP[s.facing] == T.HARPOON
                       and says(s) == "M_METAL", lambda s: 0)
    script += path
    close = len(script) - 1
    for want, left in ((lambda s: s.spears == 0, lambda s: T.distances(T.HARPOON)[s.pos]),
                       (lambda s: says(s) == "M_TANGLE", lambda s: 0),
                       (lambda s: s.counts["cut weed"], lambda s: 0),
                       (lambda s: says(s) == "M_GLINT", lambda s: 0),
                       (lambda s: s.got and says(s) == "M_HATCH", lambda s: 0),
                       (lambda s: s.state == 2, T.homeward)):
        path, m = T.search(m, want, left)
        if path is None:
            sys.exit("no way to the Plenty's pictures with this weed")
        script += path
    return script, close


def plenty():
    """The Plenty's: the title with it chosen, the knife, weed in the way, the
    bell and the hold's map."""
    global WEED
    WEED = sown()
    script, close = knife_plan()
    pictures = capture(script, {"took": "M_KNIFE", "weed": "M_TANGLE", "cut": "M_CUT", "bell": "M_GLINT"},
                       fixed={"title": FIRE - 10, "inside": START - 20}, map_after="M_GOT",
                       pushes={"knife": close})
    pictures.update(capture("", {}, fixed={"chart": FIRE + 90}, chart=(FIRE + 20, FIRE + 100)))
    os.makedirs(OUT, exist_ok=True)
    for name, im in pictures.items():
        im.save(os.path.join(OUT, f"plenty-{name}.png"), optimize=True)
    print(f"{len(pictures)} pictures of the Plenty in {os.path.relpath(OUT, ROOT)}, "
          f"with weed on {bin(WEED).count('1')} squares")


def evensong():
    """The Evensong's: the title with her chosen, the main deck's shark, the
    ladder, the hunter's light in the dark hold, and the chart."""
    unarmed = sights_plan()
    pictures = capture(unarmed, {"fin": "M_FIN", "down": "M_DOWN", "lure": "M_LURE", "jaws": "M_JAWS"},
                       fixed={"title": FIRE - 10, "inside": START - 20})
    pictures.update(capture("", {}, fixed={"chart": FIRE + 90}, chart=(FIRE + 20, FIRE + 100)))
    os.makedirs(OUT, exist_ok=True)
    for name, im in pictures.items():
        im.save(os.path.join(OUT, f"evensong-{name}.png"), optimize=True)
    print(f"{len(pictures)} pictures of the Evensong in {os.path.relpath(OUT, ROOT)}")


def dulcie():
    """The Dulcie May's: the title, a sea lion asleep, the knife, kelp in the
    way and cut, then the herd woken and the one that roams coming."""
    m, script = fresh(), ""
    path, m = T.search(m, lambda s: s.spears == T.LYING and s.pos + T.V.STEP[s.facing] == T.HARPOON
                       and says(s) == "M_METAL", lambda s: 0)
    script += path
    close = len(script) - 1
    for want, hurt in ((lambda s: s.spears == 0, False),
                       (lambda s: says(s) == "M_SLEEPS", False),
                       (lambda s: says(s) == "M_TANGLE", False),
                       (lambda s: s.counts["cut weed"], False),
                       (lambda s: s.counts["woke them"], True),
                       (lambda s: says(s) in ("M_COMES", "M_LION"), True)):
        path, m = T.search(m, want, lambda s: 0, hurt=hurt)
        if path is None:
            sys.exit("no way to the Dulcie May's pictures")
        script += path
    said = states(script)
    roams = next(n for n in ("M_COMES", "M_LION") if n in said)
    pictures = capture(script, {"took": "M_KNIFE", "sleeps": "M_SLEEPS", "kelp": "M_TANGLE", "cut": "M_CUT",
                                "woke": "M_WOKE", "comes": roams},
                       fixed={"title": FIRE - 10, "inside": START - 20}, pushes={"knife": close})
    pictures.update(capture("", {}, fixed={"chart": FIRE + 90}, chart=(FIRE + 20, FIRE + 100)))
    os.makedirs(OUT, exist_ok=True)
    for name, im in pictures.items():
        im.save(os.path.join(OUT, f"dulcie-{name}.png"), optimize=True)
    print(f"{len(pictures)} pictures of the Dulcie May in {os.path.relpath(OUT, ROOT)}")


def noname():
    """The last wreck's: the title, her depth, Calder's lamp seen and found, the
    main deck's map after a doorway that led elsewhere, her slate seen, the
    hunter's light and her tank. The plan goes on to the fullest ending."""
    global WIRED
    both = sown(("jdir", "jwait"))
    WIRED = both & 255, both >> 8
    m, script = fresh(), ""
    for want, hurt in ((lambda s: says(s) == "M_GLINT" and not s.pos & 128, False),
                       (lambda s: s.trail & 1, False),
                       (lambda s: s.spears == 0, False),
                       (lambda s: says(s) == "M_SLATE", False),
                       (lambda s: s.trail & 2, False),
                       (lambda s: says(s) == "M_LURE", False),
                       (lambda s: s.got, False),
                       (lambda s: s.state == 2, False)):
        path, m = T.search(m, want, lambda s: 0, hurt=hurt)
        if path is None:
            sys.exit("no way to the last wreck's pictures")
        script += path
    pictures = capture(script, {"lamp": "M_GLINT", "found": "M_HERLAMP", "slate": "M_SLATE",     # not what her
                                "lure": "M_LURE", "tank": "M_HERTANK"},     # slate says, nor the ending

                       fixed={"title": FIRE - 10, "inside": START - 20, "depth": START - 5}, map_after="M_KNIFE")
    pictures.update(capture("", {}, fixed={"chart": FIRE + 90}, chart=(FIRE + 20, FIRE + 100)))
    os.makedirs(OUT, exist_ok=True)
    for name, im in pictures.items():
        im.save(os.path.join(OUT, f"noname-{name}.png"), optimize=True)
    print(f"{len(pictures)} pictures of the last wreck in {os.path.relpath(OUT, ROOT)}, wired "
          f"{WIRED[0] >> 3}, at {T.V.DEPTHS[WIRED[1] // 3]} m")


def main():
    if not os.path.exists(ROM):
        sys.exit(f"{ROM}: run make first")
    if T.WRECK == 5:
        return noname()
    if T.WRECK == 4:
        return dulcie()
    if T.WRECK == 3:
        return evensong()
    if T.WRECK == 2:
        return plenty()
    if T.WRECK:
        return wick()
    armed = armed_plan()
    unarmed = sights_plan()
    pictures = capture(armed, {"jellyfish": "M_JELLY", "harpoon": "M_HARPOON", "fin": "M_FIN",
                               "spear": "M_HIT", "eel": "M_EEL", "salvage": "M_GOT", "hatch": "M_HATCH",
                               "home": "M_WIN", "into": "M_INTO", "onto": "M_ONTO"},
                       fixed={"title": 60, "descent": FIRE + 96, "walk": FIRE + 238, "door": FIRE + 264,
                              "inside": START - 20},
                       map_after="M_GOT")
    pictures.update(capture(unarmed, {"hole": "M_HOLE", "eyes": "M_EYES", "glint": "M_GLINT",
                                       "shark": "M_SHARK", "down": "M_DOWN", "up": "M_UP"}))
    pictures.update(capture("UD", {"climb-out": "M_CLIMB"}))
    pictures.update(capture("", {}, fixed={"chart": 150}, chart=(80, 160)))
    os.makedirs(OUT, exist_ok=True)
    for name, im in pictures.items():
        im.save(os.path.join(OUT, f"{name}.png"), optimize=True)
    animation(armed, os.path.join(ROOT, "manual", "dive.gif"))
    print(f"{len(pictures)} pictures in {os.path.relpath(OUT, ROOT)}, from {len(armed)} and {len(unarmed)} pushes")


if __name__ == "__main__":
    main()
