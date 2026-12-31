"""Check the log of a dive and its QR code, against tools/report.py.

    python3 tests/test_log.py [dives [first]]       the Kittiwake; WRECK=1 to 5 for the others, as for test_dive.py

Whole dives are swum with the joystick in the lab kit's cycle-exact 6507 beside the rules in Python, at
each level: some straight for the salvage and home, some at random, some after the creatures, and some
out for a look and back up without the salvage. A dive that runs out of air must offer no log. From the
model come the letters the log should be. Then fire goes to the title, on YOUR DIVE LOG, and fire again
shows the QR code: the cartridge's letters must be those, and its squares those of the same code made in
Python. Fire goes back, and the next dive is swum. Every piece of work's time is checked against what is
asked for.
The dives are numbered, so that several runs can share them out: `make test` runs one dive of each kind.
"""
import os
import random
import sys
from collections import Counter
from types import SimpleNamespace

import test_dive as T
from test_dive import V, ROOT
import report as R      # noqa: E402  (tools/)
import send as Q        # noqa: E402

OPT_LOG = 4
RAM_LOG, RAM_QR = 4, 5
DONE = 6
PIECES = {"LogWork": "SL_LOG", "CdWords": "SL_CODE", "CdCopy": "SL_CODE", "CdWalk": "SL_CODE",
          "PackStep": "SL_MESS", "MsText": "SL_MESS", "PkFix": "SL_MESS"}
NEEDS = {"CdWords": ("CdNeed", 0), "CdCopy": ("CdNeed", 1), "CdWalk": ("CdNeed", 5),
         "PackStep": ("MsNeed", 0), "MsText": ("MsNeed", 1), "PkFix": ("MsNeed", 2)}
T.TIMED.update(PIECES)


class Rig(T.Rig):
    """test_dive.py's, writing the log beside the cartridge."""

    log, first, climbs = None, False, False      # test_dive.py checks the climbs, and they are slow to

    def frame(self, **inputs):
        air = self.model.air if self.model else 0
        super().frame(**inputs)
        if self.log and self.model and self.model.air != air and not self.first:
            self.log.fell(self.model)       # the clock's. In a push's own frame, the turn goes first
        self.first = False

    def push(self, key):
        self.first = key != "W"
        return super().push(key)

    def dive(self):
        super().dive()
        m = self.model
        self.log, self.lamps, real = R.Log(V, m.skill), 0, m.push

        def push(key, *rest):
            before = SimpleNamespace(facing=m.facing, air=m.air, pos=m.pos, counts=Counter(m.counts))
            over = m.state
            real(key, *rest)
            if not over and m.state != 3:       # climbing out is no turn
                self.log.push(before, m, key)
        m.push = push

    def link(self):
        """The letters this dive should have."""
        m = self.model
        return R.pack(dict(wreck=T.WRECK, level=m.skill, home=m.state >= 2, got=m.got, air=m.air, lamp=self.lamps,
                           current=self.current and V.WEED, wiring=m.jdir >> 3 if V.DOORS else 0,
                           depth=m.jwait // 3 if V.DOORS else 0, turns=self.log.turns))

    def letters(self):
        """What the cartridge has, once its code is made."""
        ram = self.lab.m.e3ram[RAM_QR]
        return R.GAME + "".join(R.LETTERS[ram[i]] for i in range(self.z("PKLEN") - 1))

    def squares(self):
        lit = self.lab.m.e3ram[0]
        out = []
        for y in range(Q.N):
            row = []
            for s in range(6):
                b = lit[(s // 3) * 256 + (s % 3) * 81 + 16 + Q.N - 1 - y]
                row += [bool(b >> 7 - i & 1) for i in range(8)]
            out.append(row[Q.DOT:Q.DOT + Q.N])
        return out

    def code(self):
        """From the dive's end: the title, the code, and back. -> what is wrong, and the frames it took."""
        for _ in range(6):
            self.frame()
        self.keep(self.model)
        self.model = self.log = None
        self.fire()
        n = 0
        while self.z("desc") != T.TITLE or self.z("barpart"):
            self.frame()
            n += 1
        on = self.z("item")
        self.frame()
        self.fire()
        n = 0
        while self.z("room") != 2 or self.z("clearing") or self.z("QST") != DONE:
            self.frame()
            n += 1
            if n > 900:
                raise SystemExit(f"the code was never made: room {self.z('room')}, step {self.z('QST')}")
        got = self.letters(), self.squares()
        for _ in range(20):
            self.frame()
        self.fire()
        for _ in range(12):
            self.frame()
        return on, got, n


def play(rig, q, how):
    """One dive to its end."""
    m = rig.model
    hold = 0
    while not m.state:
        if V.DARK and q.random() < .06 and how != "home":
            rig.bw = not rig.bw
            rig.frame()
            m.set_lamp(not rig.bw)
            rig.lamps += rig.bw
            rig.settle()
        armed = m.spears == T.LYING and (how != "home" or V.KNIFE)
        if how == "long":                       # to and fro, breathing slowly
            k = "UD"[hold % 2] if m.air > 60 else T.route(m)
            hold += 1
        elif how == "look":                     # out for a while, then back to the hatch and up
            hold += 1
            k = q.choice("UUUULRD") if hold < 22 else "W" if m.pos == T.START else T.route(m, T.START)
            if hold == 1:
                k = T.route(m)
        elif armed and T.HARPOON:
            k = T.route(m, T.HARPOON)
        elif how == "hunt" and hasattr(m, "aim") and V.HAS_SHARK and m.aim() and q.random() < .8:
            k = "W"
        elif how == "hunt" and q.random() < .6:
            at = q.choice([p for p in (m.spos if V.HAS_SHARK else 0, T.EEL, m.jpos if V.HAS_JELLY or V.SHARK2 else 0) if p])
            try:
                k = T.route(m, at)
            except ValueError:
                k = q.choice("ULRDW")
        elif how == "home" or q.random() < .55:
            k = T.route(m)
        else:
            k = q.choice("UUULRDDWW")
        rig.push(k)
        for _ in range(q.choice((0, 0, 0, 0, 7, 20))):
            rig.frame()
        m = rig.model


def main(dives, start):
    rig, r, seen, wrong, took, longest = Rig(scramble=3), [], Counter(), [], [], 0
    rig.title()
    r.append((not rig.z("opts") & OPT_LOG, "at power on there is no log to show"))
    for n in range(start, start + dives):
        q = random.Random(100 * T.WRECK + n)
        how = ("home", "swim", "hunt", "look")[n % 4]
        rig.current = V.WEED and n % 2 == 1
        rig.bw = False
        level = (1, 2, 2, 0, 2, 1, 2, 1, 0)[n % 9]
        if n > start:
            rig.title()
        if rig.skill != level:
            rig.choose(level)
        rig.fire()
        rig.fire()
        rig.land()
        play(rig, q, how)
        rig.settle()
        m, want, kinds = rig.model, rig.link(), Counter(rig.log.turns)
        seen += Counter({k: kinds[k] for k in kinds}) + Counter({("no air", "home", "up without it")[m.state - 1]: 1, "lamp": rig.lamps})
        longest = max(longest, len(want))
        turns = rig.log.turns
        if m.state == 1:                        # not one to keep: the title does not offer it
            rig.keep(m)
            rig.model = rig.log = None
            rig.fire()
            while rig.z("desc") != T.TITLE or rig.z("barpart"):
                rig.frame()
            if rig.z("opts") & OPT_LOG or rig.z("item"):
                wrong.append((n, "a dive with no air left was offered as a log", rig.z("item")))
            continue
        if os.environ.get("LINKS"):
            print("link", want)
        on, (letters, squares), frames = rig.code()
        took.append(frames)
        if on != T.ITEM_LOG:
            wrong.append((n, "the title was not on the log", on))
        if letters != want:
            a, b = (R.unpack(x) if x[1:] else {} for x in (want, letters)) if len(letters) > 9 else ({}, {})
            at = next((i for i, (x, y) in enumerate(zip(a.get("turns", []), b.get("turns", []))) if x != y), None)
            wrong.append((n, how, {k: (a[k], b[k]) for k in a if k != "turns" and a[k] != b.get(k)}, at,
                          a.get("turns", [])[max(0, (at or 0) - 4):(at or 0) + 6], b.get("turns", [])[max(0, (at or 0) - 4):(at or 0) + 6]))
        if squares != Q.squares(want):
            wrong.append((n, "the squares", len(letters)))
        if [rig.z("room"), rig.z("item")] != [0, 0] or rig.z("skill") != rig.skill or rig.z("wreck") != T.RULES:
            wrong.append((n, "back at the title", rig.z("room"), rig.z("item"), rig.z("skill"), rig.z("wreck")))
        del turns
    names = {v: k for k, v in vars(R).items() if isinstance(v, int) and k in
             ("WAIT", "STUNG", "FIRST", "SECOND", "EEL", "SPEARED_EEL", "SPEARED_FIRST", "SPEARED_SECOND", "WOKE", "AIR")}
    tally = Counter()
    for k, c in seen.items():
        tally[names.get(k, "steps" if isinstance(k, int) and k < 4 else "cuts" if isinstance(k, int) else k)] += c
    r.append((not wrong, f"{dives} dives: the log and every square of its code are tools/report.py's and tools/send.py's; "
              + ", ".join(f"{k.lower()} {c}" for k, c in sorted(tally.items()) if c) + f"; the longest log {longest} letters of {R.MOST}"
              + "".join(f"\n        {w}" for w in wrong[:6])))
    r.append((not rig.wrong, f"the title, its menu and the dives as test_dive.py has them{'; NOT: ' + str(rig.wrong[:4]) if rig.wrong else ''}"))
    if took:
        r.append((max(took) < 300, f"the code is drawn {max(took) / 60:.1f} seconds after fire, at most"))
    else:
        print("  --    no diver came back, so no code was drawn and none was timed")
    z, rom = rig.lab.sym, rig.lab.rom
    for name, (table, i) in NEEDS.items() if took else ():
        need = rom[z[PIECES[name]] * 0x800 + z[table] - 0xF000 + i]
        ticks = rig.longest.get(name, 0) / 64
        r.append((0 < ticks + 1 <= need, f"{name}: {ticks:.1f} ticks at most, and {need} asked for"))
    r.append((True, f"LogWork: {rig.longest.get('LogWork', 0)} cycles at most"))
    rig.lab.finish(r)
    T.report(r)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 4, int(sys.argv[2]) if len(sys.argv) > 2 else 0)
