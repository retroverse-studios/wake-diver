"""Check the title's list: the six wrecks, then the picture and the sound.

    python3 tests/test_menu.py [rom sym]

In the lab kit's cycle-exact 6507, at the title, up and down go round the
list. On a wreck, left and right set the level. On PICTURE they, SELECT and a
tap of fire change the shimmer for the steady picture and back; on SOUND, the
sound on and off. The two lines under the picture must say where the list is
and what it is set to, dot for dot. The right difficulty switch still turns
the picture over, from whatever the list set. With the sound off nothing but
0 may reach either channel's loudness, at the title or in a dive, and the
dive must go just as it does with the sound on. Every frame must be 262 lines.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "kit", "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from labtest import Lab, report  # noqa: E402
import views as V  # noqa: E402

ROM, SYM = (sys.argv[1:3] if len(sys.argv) > 2
            else (os.path.join(ROOT, "build", "wake-diver.bin"), os.path.join(ROOT, "build", "wake-diver.sym")))
NAMES = [n for n, _ in V.MESSAGES]
TITLE = 0xFE
AUDV0, AUDV1 = 0x19, 0x1A
SET_COL = 0x0C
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
    r.append((z("desc") == TITLE and rig.shows("M_W_KITTIWAKE", "M_NORMAL") and z("item") == 0,
              "the title comes up on the Kittiwake at normal"))

    # down goes round the whole list and back to where it began
    seen = []
    for _ in range(len(WRECKS) + 2):
        rig.tap(stick="D")
        seen.append((z("wreck") // 16, z("item")))
    want = [(w, 0) for w in range(1, len(WRECKS))] + [(len(WRECKS) - 1, 1), (len(WRECKS) - 1, 2), (0, 0)]
    r.append((seen == want and rig.shows("M_W_KITTIWAKE", "M_NORMAL"),
              f"down goes through the {len(WRECKS)} wrecks, the picture, the sound and round to the first: {seen}"))

    # up from the first wreck: the sound
    rig.tap(stick="U")
    r.append((z("item") == 2 and z("wreck") == 0 and rig.shows("M_SOUND", "M_ON") and z("zc", 9) == SET_COL,
              "up from the first wreck is SOUND, and under it ON"))
    before = rig.loud
    rig.tap(stick="R")
    off = z("opts") & 0x80 and rig.shows("M_SOUND", "M_OFF")
    quiet, since = rig.loud, rig.frames
    rig.go(300)
    rig.tap(stick="U")
    rig.tap(stick="D")
    r.append((bool(off) and rig.loud == quiet and before > 0,
              f"right turns it OFF, and nothing is heard for {rig.frames - since} frames more, the list still moving"
              f" ({before} frames had sound before)"))
    rig.tap(stick="L")
    on = not z("opts") & 0x80 and rig.shows("M_SOUND", "M_ON")
    rig.go(400)
    heard = rig.loud > quiet
    rig.tap(select=True)
    sel = z("opts") & 0x80 and rig.shows("M_SOUND", "M_OFF")
    rig.tap(fire=True)
    r.append((on and heard and bool(sel) and not z("opts") & 0x80 and rig.shows("M_SOUND", "M_ON")
              and z("desc") == TITLE,
              "left turns it ON and it is heard again; SELECT and a tap of fire change it too, and fire does not dive"))

    # the picture
    rig.tap(stick="U")
    r.append((z("item") == 1 and rig.shows("M_PICTURE", "M_SHIMMER") and z("flicker") == 1,
              "up again is PICTURE, and under it SHIMMER"))
    rig.tap(stick="R")
    steady = z("flicker") == 0 and rig.shows("M_PICTURE", "M_STEADY")
    rig.right_a = True              # the switch turns over what the list set
    rig.tap()
    both = z("flicker") == 1 and rig.shows("M_PICTURE", "M_SHIMMER")
    rig.tap(fire=True)
    fired = z("flicker") == 0 and rig.shows("M_PICTURE", "M_STEADY") and z("desc") == TITLE
    rig.right_a = False
    rig.tap()
    back = z("flicker") == 1 and rig.shows("M_PICTURE", "M_SHIMMER")
    rig.tap(stick="L")
    r.append((steady and both and fired and back and z("flicker") == 0 and rig.shows("M_PICTURE", "M_STEADY"),
              "right, left and fire change it to STEADY and back, and so does the right difficulty switch,"
              " the line always saying what is drawn"))

    # back on a wreck, the stick sets the level again and fire dives
    rig.tap(stick="U")
    r.append((z("item") == 0 and z("wreck") == 16 * (len(WRECKS) - 1) and rig.shows(WRECKS[-1], "M_NORMAL")
              and z("zc", 9) == LEVEL_COL[1],
              "up from PICTURE is the last wreck, with the level under it"))
    rig.tap(stick="D")
    rig.tap(stick="D")
    rig.tap(stick="D")
    rig.tap(stick="R")
    r.append((z("item") == 0 and z("wreck") == 0 and z("skill") == 2 and rig.shows("M_W_KITTIWAKE", "M_HARD")
              and z("opts") & 0x81 == 0x01,
              "down three times is the Kittiwake again, right sets the level to hard, and the picture stays steady"))
    rig.tap(stick="L")

    # RESET keeps what was set
    rig.go(3, reset=True)
    rig.go(120)
    r.append((z("desc") == TITLE and z("flicker") == 0 and z("opts") & 0x81 == 0x01,
              "RESET keeps the picture as it was set"))

    # a dive with the sound off against one with it on: the same but for the sound
    def dive(mute):
        d = Rig()
        d.go(120)
        if mute:
            d.tap(stick="U")
            d.tap(stick="R")
            d.tap(stick="D")
        else:
            d.go(d_frames[0] - d.frames)        # the same frames at the title
        d_frames[0] = d.frames
        mark = d.loud
        d.go(3, fire=True); d.go(40); d.go(3, fire=True); d.go(200)
        for k in "URUULU":
            d.go(3, stick=k); d.go(60)
        return d, d.loud - mark

    d_frames = [0]
    muted, loud_m = dive(True)
    plain, loud_p = dive(False)
    same = all(muted.lab.picture(bank=b) == plain.lab.picture(bank=b) for b in range(4))
    r.append((loud_m == 0 and loud_p > 0 and plain.lab.z("desc") == 0,
              f"a dive with the sound off is silent ({loud_p} frames have sound with it on)"))
    r.append((same and all(muted.lab.z(k) == plain.lab.z(k) for k in ("pos", "facing", "air", "rnd", "msg")),
              "and goes as it does with the sound on: the same pictures, place, air and chance"))
    for other in (muted.lab, plain.lab):
        lab.bad_frames += other.bad_frames
        lab.n += other.n
    lab.finish(r)
    report(r)


if __name__ == "__main__":
    main()
