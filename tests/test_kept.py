"""Check that a wreck's map is kept when you come back without the salvage, and lost with you.

    python3 tests/test_kept.py       the Kittiwake; WRECK=1 to 5 for the others, as for test_dive.py

With the joystick in the lab kit's cycle-exact 6507, beside the rules in Python: swim out, come back, climb
out by a tap of fire, and dive again with those squares on both decks' maps. Then a dive left by RESET and
one that ends with no air, whose new squares must be gone, and one in another wreck, whose map must be its
own. Only the dives come back from may offer their log.
"""
import os
import random
import time

import test_dive as T
from test_dive import V

OPT_LOG = 4
T.TIMED.update({"Kept": "SL_LIFE", "Hatch": "SL_LIFE"})


def maps(rig, what):
    """Both decks' maps, whichever you are on, against the model's."""
    m = rig.model
    for deck in (0, 1):
        want = V.map_base(deck)
        for p in m.swum:
            if p >> 7 == deck:
                want |= V.map_cell(p)
        got = {(x, y) for x, y in rig.lab.picture(bank=T.MAP_BANK + deck) if y < 64}
        want = {(x, y) for x, y in want if y < 64}
        if got != want:
            rig.wrong.append((what, "deck", deck, len(got - want), len(want - got), sorted(got ^ want)[:6]))


def note(rig, what):
    """On the way, the rules only: tests/test_dive.py compares the pictures."""
    rig.settle()
    rig.differ(what, 0, 0, rig.state())


def say(what, start=time.time()):
    """How long it has taken so far, with TIMES set."""
    if os.environ.get("TIMES"):
        print(f"{time.time() - start:6.1f}  {what}", flush=True)


def explore(rig, q, turns, home=True):
    """Swim to one new square after another, then back to the hatch. -> the dive's squares, or None if it ended."""
    goal, m = None, rig.model
    for n in range(turns):
        if m.state:
            return None
        if goal is None or m.pos == goal:
            far = T.distances(m.pos)
            new = [p for p in far if 3 < far[p] < 10 and p not in m.swum and p not in (T.CHEST, T.START)]
            goal = q.choice(sorted(new)) if new else T.LADDER_D
        if m.event in ("M_BITE", "M_STUNG", "M_BARGE"):
            goal = q.choice(sorted(p for p in T.distances(m.pos) if p not in (T.CHEST, T.START, m.pos)))      # leave it be
        try:
            k = T.route(m, goal)
        except ValueError:                      # nowhere to go from here
            k = q.choice("LR")
        rig.push(k if k != "W" or m.grown() else "L")
        note(rig, f"exploring, push {n} {k}")
    while home and not rig.model.state and rig.model.pos != T.START:
        for _ in range(q.randrange(1, 4) if rig.model.event in ("M_BITE", "M_STUNG", "M_BARGE") else 0):
            if not rig.model.state and rig.model.pos != T.START:
                rig.push("W")                   # let whatever it was go by
                note(rig, "waiting")
        if rig.model.state:
            return None
        rig.push(T.route(rig.model, T.START))
        note(rig, "back to the hatch")
    return None if rig.model.state else set(rig.model.swum)


def main():
    rig, r, q = T.Rig(scramble=11), [], random.Random(40 + T.WRECK)
    log = lambda: bool(rig.z("opts") & OPT_LOG)     # noqa: E731
    rig.climbs = False
    rig.title()
    rig.choose(T.EASY)
    rig.restart()
    maps(rig, "the first dive's maps")
    rig.push("W")
    rig.check("fire at the hatch as the dive starts")
    r.append((rig.model.state == 0 and rig.model.swum == {T.START},
              "with the RAM scrambled the first maps are blank, and fire at the hatch as a dive starts takes nobody up"))

    ups, grown, tries = 0, [], 0
    say('first dive')
    while ups < 3 and tries < 9:
        tries += 1
        got = explore(rig, q, 14 + 7 * ups)
        say(f'explored {got and len(got)}, state {rig.model.state}, at {rig.model.pos}')
        if got is None:
            rig.restart(fire=True)
            maps(rig, "after a dive that ended")
            continue
        rig.chart("the map at the hatch")
        offered = rig.model.msg == "M_CLIMB"
        rig.push("L" if ups else "R")           # turned round there, it is offered still
        rig.check("turned at the hatch")
        if rig.model.state or not offered or rig.model.msg != "M_CLIMB":
            rig.restart()
            continue
        rig.push("W")
        rig.check("up without the salvage")
        if rig.z("state") != 3 or not log():
            rig.wrong.append(("climbing out", rig.z("state"), rig.z("opts"), 0, []))
        ups += 1
        rig.restart(fire=True)
        maps(rig, f"after coming up {ups} times")
        if rig.model.air != T.AIR_FULL and rig.z("air") < T.AIR_FULL - 2:
            rig.wrong.append(("the tank is not full", rig.z("air"), 0, 0, []))
        rig.chart("the map of a new dive")
        grown.append(len(rig.model.swum))
    r.append((ups == 3 and (grown == [1, 1, 1] if V.DOORS else grown[0] > 1 and grown == sorted(grown)),
              f"up three times without the salvage, on a tap of fire at the hatch, the tank full again and {grown} squares on the "
              "map as the next dive starts" + (": hers is always blank" if V.DOORS else "")))

    kept = set(rig.model.swum)
    way = [p for p, hull in enumerate(T.GRID) if not hull and p not in kept and p not in (T.CHEST, T.START)]
    def astray():                               # to a square not on the map yet, past no creature that stays put
        for _ in range(60):
            m = rig.model
            if m.state or m.pos not in kept:
                return
            keep_off = {T.EEL} | set(m.grown())
            far = {p: T.distances(p, keep_off) for p in way if p not in keep_off}
            goal = min((p for p in far if m.pos in far[p]), key=lambda p: far[p][m.pos])
            d = min((d for d in range(4) if not T.GRID[m.pos + V.STEP[d]]),
                    key=lambda d: far[goal].get(V.lands(m.pos + V.STEP[d]), 999) if m.pos + V.STEP[d] not in keep_off else 999)
            rig.push("W" if m.red and d == m.facing and m.pos != T.START else "URDL"[(d - m.facing) % 4])
            note(rig, "to somewhere new")

    for how in ("RESET", "no air"):
        for _ in range(6):
            astray()
            if rig.model.pos not in kept:
                break
            rig.restart(fire=True) if rig.model.state else None
        new = len(rig.model.swum - kept)
        say(f'astray, {new} new')
        if how == "RESET":
            rig.restart()
        else:
            rig.lab.m.ram[rig.lab.sym["air"] & 0x7F] = rig.model.air = 3      # nearly gone: the rest by the clock
            n = 0
            while not rig.model.state and n < 2000:
                rig.frame()
                n += 1
            rig.settle()
            rig.frame()
            offered = log()
            rig.restart(fire=True)
            r.append((not offered and not log(), "a dive you do not come back from is not offered as a log"))
        maps(rig, f"after {how}")
        r.append((new > 0 and set(rig.model.swum) == kept, f"after {how}, that dive's {new} new squares are gone and the {len(kept)} from before are there"))

    say('lost')
    # another wreck, and back: each has its own map
    rig.begin()
    before = {b: bytes(rig.lab.m.e3ram[b]) for b in (6, 7)}
    n = (T.WRECK // 4, T.WRECK % 4)
    page = before[6 + n[0]][n[1] * 256:n[1] * 256 + 256]
    here = {p for p in range(256) if page[p] & 0x80}
    for _ in range(3):
        rig.frame(stick="R")
    for _ in range(200):
        rig.frame()
    rig.fire()
    rig.fire()
    while rig.z("desc") or rig.z("unit") != 0xFF:
        rig.frame()
    other = (T.WRECK + 1) % len(V.WRECKS)
    V.use(other)
    blank = all({(x, y) for x, y in rig.lab.picture(bank=2 + d) if y < 64}
                == {(x, y) for x, y in V.map_base(d) | (V.map_cell(V.find("S")) if V.find("S") >> 7 == d else set()) if y < 64} for d in (0, 1))
    V.use(T.WRECK)
    rig.frame(reset=True)
    rig.restart()
    maps(rig, "back from another wreck")
    r.append((blank and (here | {T.START}) == kept, "another wreck's map is its own, still blank, and this one's is as it was after it"))

    r.append((not rig.wrong, f"{rig.compared} views and {rig.charts} maps match the model{'; NOT: ' + str(rig.wrong[:4]) if rig.wrong else ''}"))
    r.append((rig.longest["Hatch"] < 330, f"Hatch: {rig.longest['Hatch']} cycles at most; Kept: {rig.longest['Kept']} in a spell"))
    rig.lab.finish(r)
    T.report(r)


if __name__ == "__main__":
    main()
