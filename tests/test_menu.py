"""Check the title's menu: the wreck, the level, the picture, the sound and how to play.

    python3 tests/test_menu.py [rom sym]

In the lab kit's cycle-exact 6507, at the title, up and down go round the
menu's five, named on the upper line (a sixth, a dive's log, is there once a
dive is done: tests/test_log.py). Left and right change the one it is on,
shown on the lower line: the wreck, round the six; the level, easy to hard;
the picture, the shimmer or steady; the sound, on or off. SELECT goes to the
level and round the three. Both lines must be right dot for dot. The right
difficulty switch still turns the picture over, from whatever the menu set.
Fire dives from any of the
first four, and on HOW TO PLAY opens the page, whose words and whose code for
the manual must be tools/how.py's. With the sound off nothing but 0 may reach
either channel's loudness, at the title or in a dive, and the dive must go
just as it does with the sound on. Every frame must be 262 lines.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "kit", "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from labtest import Lab, report  # noqa: E402
from test_dive import drifting  # noqa: E402
import how as H  # noqa: E402
import qr  # noqa: E402
import views as V  # noqa: E402

ROM, SYM = (sys.argv[1:3] if len(sys.argv) > 2
            else (os.path.join(ROOT, "build", "wake-diver.bin"), os.path.join(ROOT, "build", "wake-diver.sym")))
NAMES = [n for n, _ in V.MESSAGES]
TITLE = 0xFE
AUDV0, AUDV1 = 0x19, 0x1A
SET_COL = 0x1E
WRECK_COL = (0x9C, 0x3C, 0xCC, 0x6C, 0x5C, 0x0A)
LEVEL_COL = (0xCA, 0x1E, 0x46)
SKILLS = ("M_EASY", "M_NORMAL", "M_HARD")
WRECKS = ["M_W_" + w["name"].upper() for w in V.WRECKS]


class Rig:
    def __init__(self):
        self.lab = Lab(ROM, SYM)
        self.right_a = False
        self.loud = 0           # frames either channel was not silent
        self.frames = 0

    def go(self, n, **inputs):
        lab = self.lab
        for _ in range(n):
            lines = lab.run.frame(right_a=self.right_a, **inputs)
            if lines != 262:
                lab.bad_frames.append((lab.n, lines))
            lab.n += 1
            self.frames += 1
            self.loud += bool(lab.m.tia[AUDV0] or lab.m.tia[AUDV1])

    def tap(self, **inputs):
        """A push, then long enough for the lines to be written, or the title
        drawn again for another wreck."""
        self.go(3, **inputs)
        n = 0
        while self.lab.z("desc") != TITLE or self.lab.z("barpart") or n < 12:
            self.go(1)
            n += 1
            if n > 200:
                raise SystemExit("the title never came back")
        self.go(2)              # the colours follow the last line a frame later

    def lines(self):
        """The dots of the title's two lines, rows 64 to 79."""
        return {(x, y) for x, y in self.lab.picture(bank=self.lab.z("front")) if y >= 64}

    def shows(self, upper, lower):
        want = V.message_dots(NAMES.index(lower)) | V.message_dots(NAMES.index(upper), 65)
        return self.lines() == want


def main():
    r = []
    rig = Rig()
    lab = rig.lab
    z = lab.z
    rig.go(120)
    r.append((z("desc") == TITLE and rig.shows("M_WRECK", "M_W_KITTIWAKE") and z("item") == 0
              and z("zc", 8) == 0x0E and z("zc", 9) == WRECK_COL[0],
              "the title comes up with the menu on WRECK in white, and under it the Kittiwake"))

    # right goes round the six wrecks, and left back
    seen, cols = [], []
    for k in "R" * len(WRECKS) + "L":
        rig.tap(stick=k)
        seen.append(z("wreck") // 4)
        cols.append(z("zc", 9))
    r.append((cols == [WRECK_COL[w] for w in seen] and seen == [*range(1, len(WRECKS)), 0, len(WRECKS) - 1] and z("item") == 0
              and rig.shows("M_WRECK", WRECKS[-1]),
              f"on WRECK, right goes round the {len(WRECKS)} wrecks and left goes back, each in its colour: {seen}"))
    rig.tap(stick="R")

    # down: the level
    rig.tap(stick="D")
    at = z("item") == 1 and rig.shows("M_LEVEL", "M_NORMAL") and z("zc", 9) == LEVEL_COL[1]
    seen = []
    for k in "RRLLL":
        rig.tap(stick=k)
        seen.append(z("skill"))
    r.append((at and seen == [2, 2, 1, 0, 0] and rig.shows("M_LEVEL", "M_EASY") and z("wreck") == 0
              and z("zc", 9) == LEVEL_COL[0],
              f"down is LEVEL, in the level's colour; right and left set it and stop at the ends: {seen}"))

    # down again: the picture
    rig.tap(stick="D")
    at = z("item") == 2 and rig.shows("M_PICTURE", "M_STEADY") and z("flicker") == 0 and z("zc", 9) == SET_COL
    rig.tap(stick="R")
    solid = z("flicker") == 1 and rig.shows("M_PICTURE", "M_SHIMMER")
    rig.right_a = True              # the switch turns over what the menu set
    rig.tap()
    both = z("flicker") == 0 and rig.shows("M_PICTURE", "M_STEADY")
    rig.right_a = False
    rig.tap()
    back = z("flicker") == 1 and rig.shows("M_PICTURE", "M_SHIMMER")
    rig.tap(stick="L")
    lines = z("flicker") == 0 and rig.shows("M_PICTURE", "M_STEADY")
    rig.tap(stick="L")
    r.append((at and solid and both and back and lines and z("flicker") == 1 and rig.shows("M_PICTURE", "M_SHIMMER")
              and z("skill") == 0,
              "down is PICTURE: right and left change SCANLINES to SOLID and back, and so does the right"
              " difficulty switch, the line always saying what is drawn"))

    # down again: the sound
    rig.tap(stick="D")
    at = z("item") == 3 and rig.shows("M_SOUND", "M_ON")
    before = rig.loud
    rig.tap(stick="R")
    off = bool(z("opts") & 0x80) and rig.shows("M_SOUND", "M_OFF")
    quiet, since = rig.loud, rig.frames
    rig.go(300)
    rig.tap(stick="U")
    rig.tap(stick="D")
    r.append((at and off and rig.loud == quiet and before > 0,
              f"down is SOUND: right turns it OFF, and nothing is heard for {rig.frames - since} frames more,"
              f" the menu still moving ({before} frames had sound before)"))
    rig.tap(stick="L")
    on = not z("opts") & 0x80 and rig.shows("M_SOUND", "M_ON")
    rig.go(400)
    r.append((on and rig.loud > quiet, "left turns it ON, and it is heard again"))

    # round to the wreck, and SELECT
    rig.tap(stick="D")
    how = z("item") == 4 and rig.shows("M_HOW", "M_SHOW")
    rig.tap(stick="R")                  # nothing to change there
    how &= z("item") == 4 and rig.shows("M_HOW", "M_SHOW") and z("opts") & 0x81 == 1
    rig.tap(stick="D")
    round_ = how and z("item") == 0 and rig.shows("M_WRECK", "M_W_KITTIWAKE")
    rig.tap(stick="U")
    up = z("item") == 4 and rig.shows("M_HOW", "M_SHOW")
    rig.tap(stick="U")
    up &= z("item") == 3 and rig.shows("M_SOUND", "M_ON")
    rig.tap(select=True)
    sel = z("item") == 1 and z("skill") == 1 and rig.shows("M_LEVEL", "M_NORMAL")
    rig.tap(select=True)
    rig.tap(select=True)
    r.append((round_ and up and sel and z("skill") == 0 and rig.shows("M_LEVEL", "M_EASY"),
              "down from SOUND is HOW TO PLAY and then WRECK again, and up goes back; SELECT goes to LEVEL and round the three"))

    # how to play: the page, the manual's code, and back, with the level as it was
    rig.tap(stick="U")
    if z("item") != 4:
        while z("item") != 4:
            rig.tap(stick="D")
    rig.go(3, fire=True)
    rig.go(30)
    page = z("room") == 1 and z("howcode") == 0
    rig.go(3, stick="D")
    rig.go(20)
    page &= z("room") == 1 and z("howcode") != 0
    rig.go(3, fire=True)
    rig.go(5)
    page &= z("room") == 1 and z("howcode") == 0
    rig.go(3, fire=True)
    rig.go(120)
    r.append((page and z("room") == 0 and z("desc") == TITLE and z("item") == 0 and z("skill") == 0
              and rig.shows("M_WRECK", "M_W_KITTIWAKE"),
              "fire on HOW TO PLAY opens the page, down the manual's code, and fire goes back to each and then to"
              " the title, on WRECK, the level kept"))
    rom, sym = lab.rom, lab.sym
    at = sym["SL_HOW"] * 0x800 - 0xF000
    dots, ink = H.page(os.path.join(ROOT, "words", "how.txt"))
    words = all(rom[at + sym[f"How{s}"] + 79 - y] == int(dots[y][s * 8:s * 8 + 8].replace(".", "0").replace("#", "1"), 2)
                for s in range(12) for y in range(80))
    r.append((words and list(rom[at + sym["HowInk"]:][:80]) == ink[::-1]
              and list(rom[at + sym["HowCode"]:][:174]) == qr.playfield(H.code()),
              "the page's words and colours, and the manual's code, are tools/how.py's"))

    # RESET keeps what was set
    rig.go(3, reset=True)
    rig.go(120)
    r.append((z("desc") == TITLE and z("flicker") == 1 and z("opts") & 0x81 == 0x01 and z("skill") == 0,
              "RESET keeps the picture and the level as they were set"))

    # fire dives from any of the four, and the dive with the sound off is the
    # dive with it on but for the sound
    def dive(downs, mute):
        d = Rig()
        d.go(120)
        if mute:
            for k in "UUR" + "D" * (downs + 2):      # to SOUND, off, and round to where this dive starts
                d.tap(stick=k)
            title[0] = d.frames
        else:
            d.go(title[0] - d.frames)               # as long at the title
        mark = d.loud
        d.go(3, fire=True); d.go(40); d.go(3, fire=True); d.go(200)
        for k in "URUULU":
            d.go(3, stick=k); d.go(60)
        return d, d.loud - mark

    title = [0]
    dived = []
    for downs in range(4):
        muted, loud_m = dive(downs, True)
        dived.append(muted.lab.z("item") == downs and muted.lab.z("desc") == 0 and loud_m == 0)
        if downs == 0:
            plain, loud_p = dive(0, False)
            def still(d, b):            # the picture without its bubbles and silt, which wait for a frame with time to spare
                return d.lab.picture(bank=b) ^ (drifting(d.lab) if b == d.lab.z("front") else set())
            same = all(still(muted, b) == still(plain, b) for b in range(4))
            same &= all(muted.lab.z(k) == plain.lab.z(k) for k in ("pos", "facing", "air", "rnd", "msg"))
            lab.bad_frames += plain.lab.bad_frames
            lab.n += plain.lab.n
        lab.bad_frames += muted.lab.bad_frames
        lab.n += muted.lab.n
    r.append((all(dived), f"fire dives from each of the four, and with the sound off the dive is silent: {dived}"))
    r.append((same and loud_p > 0 and plain.lab.z("desc") == 0,
              f"a dive with the sound off goes as it does with it on ({loud_p} frames of sound): the same pictures,"
              " place, air and chance"))
    lab.finish(r)
    report(r)


if __name__ == "__main__":
    main()
