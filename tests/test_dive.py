"""Swim the dive with the joystick in the lab kit's cycle-exact 6507, beside a
Python model of its rules, and compare the pictures dot for dot: the title at
each level, the descent and the walk into the wreck, then after every push the
view, the bottom bar, the words and the map. A solver shows the dive can be won
unhurt at each level, with the harpoon or without, and the cartridge is driven
along its answers. Then each piece of work's time is checked against what is
asked for.

    python3 tests/test_dive.py              the Kittiwake
    WRECK=1 python3 tests/test_dive.py      the Wick, chosen on the title

Each wreck has its own copy of the rules, so each is tested on its own.
"""
import heapq
import itertools
import os
import random
import sys
from collections import Counter, deque

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "kit", "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from labtest import Lab, report  # noqa: E402
import views as V  # noqa: E402

NAMES = [n for n, _ in V.MESSAGES]
WRECK = V.WRECK                 # tools/views.py takes it from the environment
RULES = 16 * WRECK              # the slice of the wreck's rules
NEWVIEW = "NewView" + ("" if WRECK == 0 else "_W")
SHARK_SAID = ("M_JAWS", "M_LURE") if V.DARK else ("M_SHARK", "M_FIN")
GRID, SEA = V.cells(), V.sea()
START, CHEST, EEL, HARPOON = (V.find(c) for c in "S$EH")
LADDER_D, LADDER_U = V.ladders()
LAIRS = V.lairs()
HOLD, MAP_BANK, AIR_FULL = 20, 2, V.AIR_FULL
TITLE = 0xFE
DEAD, EEL_DEAD, LYING = 0xFF, 0x80, 0xFF
REST = 3
EASY, NORMAL, HARD = 0, 1, 2
LEVELS = ("easy", "normal", "hard")
HURT, SPEARS, SIGHT = (24, 40, 60), (3, 3, 2), (3, 6, 6)     # by level
AIR_TIME = V.air_time()         # frames for each 1 of air that time takes, by level: less, deeper
AIR_LOW = 64
LEVEL_COL, SKIPS_COL = (0xCA, 0x1E, 0x46), 0x08              # the title's bottom line


class Dive:
    """The rules, as src/dive.inc has them."""

    def __init__(self, skill=NORMAL, lamp=True):
        self.skill, self.lamp = skill, lamp
        self.pos, self.facing = START, V.START_DIR
        self.jpos, self.jdir, self.jwait = V.find("J"), V.STEP[V.JELLY_DIR], 0
        self.spos, self.sdir, self.srest = LAIRS[0], V.LAIR_DIRS[0], 0
        self.eel, self.spears = 0, LYING
        self.state, self.got, self.air, self.event = 0, 0, AIR_FULL, None
        self.counts = Counter()
        self.swum = set()
        self.look()

    def clone(self):
        """A copy for the solver, which keeps no map and no tallies."""
        other = Dive.__new__(Dive)
        other.__dict__.update(self.__dict__)
        other.counts = Counter(self.counts)
        return other

    def key(self):
        return (self.pos, self.facing, self.jpos, self.jdir, self.jwait, self.spos, self.sdir, self.srest,
                self.eel if EEL else 0, self.spears, self.got, self.state, self.lamp)

    @property
    def hurts(self):
        return sum(self.counts[k] for k in ("jelly in the way", "jelly drifted in", "swam at the shark",
                                              "the shark came", "swam at the eel", "the eel came out"))

    def spend(self, n):
        self.air = max(0, self.air - n)
        if not self.air:
            self.state = 1

    def tick(self):
        self.spend(1)
        if self.state:
            self.look()

    def hurt(self, what, message="M_BITE"):
        self.counts[what] += 1
        self.event = message
        self.spend(HURT[self.skill])

    def jelly_stings(self, what):
        self.jwait = 0
        self.hurt(what, "M_STUNG")

    def shark_bites(self, what):
        lair = 1 if self.pos // 16 < V.LAIR_SPLIT else 0
        self.spos, self.sdir, self.srest = LAIRS[lair], V.LAIR_DIRS[lair], REST
        self.hurt(what)

    def jelly_turn(self):
        self.jwait ^= 1
        if self.jwait:
            return
        n = self.jpos + self.jdir
        if GRID[n]:
            self.jdir = -self.jdir
            n = self.jpos + self.jdir
            if GRID[n]:
                return
        if n == self.pos:
            self.jdir = -self.jdir
            self.jelly_stings("jelly drifted in")
        else:
            self.jpos = n

    def shark_turn(self):
        if self.srest == DEAD:
            return
        if self.srest:
            self.srest -= 1
            return
        way = None
        sees = self.lamp or not V.DARK      # a dark wreck's hunter sees only your light
        for d in (3, 2, 1, 0) if sees else ():          # does it see you down a straight run of its water?
            p = self.spos
            for _ in range(SIGHT[self.skill]):
                p += V.STEP[d]
                if SEA[p]:
                    break
                if p == self.pos:
                    way = d
                    break
            if way is not None:
                self.counts["the shark saw you"] += 1
                break
        if way is None:                 # no: right, ahead, left, back
            for turn in (1, 0, 3, 2):
                d = (self.sdir + turn) & 3
                if not SEA[self.spos + V.STEP[d]]:
                    way = d
                    break
            else:
                return
        self.sdir = way
        n = self.spos + V.STEP[way]
        if n == self.pos:
            self.shark_bites("the shark came")
        else:
            self.spos = n

    def eel_turn(self):
        if self.eel == EEL_DEAD:
            return
        self.eel = (self.eel + 1) % 3
        if self.eel == 2 and self.pos == EEL:
            self.eel = 0
            self.hurt("the eel came out")

    def creatures(self):
        self.jelly_turn()
        self.shark_turn()
        self.eel_turn()

    def aim(self):
        """What a spear would hit: the first shark, or eel with its head up,
        straight ahead. The hull and the jellyfish stop it."""
        p = self.pos
        for _ in range(3):
            p += V.STEP[self.facing]
            if GRID[p] or p == self.jpos:
                return None
            if p == self.spos and self.srest != DEAD:
                return "shark"
            if p == EEL and self.eel in (1, 2):
                return "eel"
        return None

    def act(self, k):
        """A push of the stick, U D L R, or W: a tap of fire."""
        if k == "W":
            target = self.aim() if self.spears in (1, 2, 3) else None
            if target:
                if target == "shark":
                    self.srest = DEAD
                else:
                    self.eel = EEL_DEAD
                self.counts["speared the " + target] += 1
                self.spears -= 1
                self.event = "M_HIT"
            else:
                self.event = "M_WAIT"
                self.counts["waits"] += 1
            self.spend(1)
            self.creatures()
        elif k in "LR":
            self.facing = (self.facing + (1 if k == "R" else 3)) % 4
            self.event = None
        else:
            t = self.pos + V.STEP[self.facing if k == "U" else self.facing ^ 2]
            if GRID[t]:
                self.event = "M_BUMP"
                self.counts["bumps"] += 1
            elif t == self.jpos:
                self.jelly_stings("jelly in the way")
            elif t == self.spos and self.srest != DEAD:
                self.shark_bites("swam at the shark")
            elif t == EEL and self.eel == 2:
                self.eel = 0
                self.hurt("swam at the eel")
            else:
                self.move(t)

    def move(self, t):
        self.pos, self.event = t, None
        self.spend(1 + self.got)
        self.creatures()
        if self.pos in (LADDER_D, LADDER_U):
            self.pos ^= 128
            down = bool(self.pos & 128)
            self.event = "M_INTO" if down else "M_ONTO"
            self.counts["climbed down" if down else "climbed up"] += 1
            return
        if self.spears == LYING and self.pos == HARPOON:
            if V.TANK:
                self.spears, self.event = 0, "M_TANK"
                self.air = min(AIR_FULL, self.air + V.TANK_AIR[self.skill])
                self.counts["took the tank"] += 1
            else:
                self.spears, self.event = SPEARS[self.skill], "M_HARPOON"
                self.counts["took the harpoon"] += 1
        if not self.got:
            if self.pos == CHEST:
                self.got, self.event = 1, "M_GOT"
        elif self.pos == START and not self.state:
            self.state = 2

    def push(self, k):
        self.act(k)
        self.look()

    def where(self):
        """The squares of what can be seen, in views.look()'s order."""
        return [self.jpos, None if self.srest == DEAD else self.spos, None if self.eel == EEL_DEAD else EEL,
                None if self.got else CHEST, HARPOON if self.spears == LYING else None, START,
                LADDER_U if self.pos & 128 else LADDER_D]

    def look(self):
        self.swum.add(self.pos)
        eel = 0 if self.eel == EEL_DEAD else self.eel
        *view, seen = V.look(self.pos, self.facing, self.where(), eel, self.lamp)
        self.seen = view
        jelly, shark, hole, chest, harpoon, hatch, ladder = seen
        self.red = 0
        if self.state == 1:
            self.msg, self.red = "M_OUT", 1
        elif self.state == 2:
            self.msg = "M_WIN"
        else:
            self.red = int(jelly == 1 or shark == 1 or (hole == 1 and eel == 2))
            event = self.event
            if event == "M_WAIT" and (jelly or shark or hole):
                event = None            # what is ahead says more
            self.msg = event or (
                SHARK_SAID[0 if shark == 1 else 1] if shark else
                ("M_HOLE", "M_EYES", "M_EEL")[eel] if hole else
                ("M_JELLY" if jelly == 1 else "M_MOVES") if jelly else
                "M_GLINT" if chest else "M_METAL" if harpoon else
                "M_HATCH" if self.got and hatch else
                ("M_UP" if self.pos & 128 else "M_DOWN") if ladder else
                "M_BACK" if self.got else
                ("M_HUNTS" if V.DARK else "M_FIND") if self.pos == START else
                "M_CALM" if self.air >= 128 else "M_HALF" if self.air >= AIR_LOW else "M_LOW")

    def set_lamp(self, on):
        """The Colour/B&W switch: not a turn."""
        self.lamp, self.event = on, "M_LAMP" if on else "M_DARK"
        self.look()

    def shown_spears(self):
        return 0 if self.spears == LYING else self.spears

    def picture(self):
        dots = V.scene(*self.seen)
        dots |= V.bar_dots(self.air, self.shown_spears())
        dots |= V.message_dots(NAMES.index(self.msg))
        return dots

    def deck(self):
        return self.pos >> 7

    def chart(self, marked):
        """The map of your deck."""
        dots = V.map_base(self.deck()) | V.bar_dots(self.air, self.shown_spears())
        for p in self.swum:
            if p >> 7 == self.deck():
                dots |= V.map_cell(p)
        if marked:
            dots ^= V.map_mark(self.pos, self.facing)
        return dots


FROM = {}                       # square -> the squares one swim from which ends there
for _p in (p for p, hull in enumerate(GRID) if not hull):
    for _q in V.moves(_p):
        FROM.setdefault(_q, set()).add(_p)


def distances(goal):
    """Swims from everywhere to goal, the ladder too."""
    far, todo = {goal: 0}, deque([goal])
    while todo:
        q = todo.popleft()
        for p in FROM.get(q, ()):
            if p not in far:
                far[p] = far[q] + 1
                todo.append(p)
    return far


def search(model, want, left, banned=(), hurt=False, limit=2_000_000):
    """The fewest pushes from model to a state want() accepts, without being
    hurt unless asked. left(m) must never be more than the pushes still needed.
    -> the pushes and the state, or None, None."""
    start = model.clone()
    order = itertools.count()
    todo = [(left(start), 0, next(order), start, "")]
    best = {start.key(): 0}
    while todo and len(best) < limit:
        _, spent, _, m, path = heapq.heappop(todo)
        if want(m):
            return path, m
        for k in "ULRDW":
            n = m.clone()
            n.act(k)
            if n.state == 1 or n.pos in banned or (not hurt and n.hurts != model.hurts):
                continue
            key = n.key()
            if best.get(key, 1 << 30) > spent + 1:
                best[key] = spent + 1
                heapq.heappush(todo, (spent + 1 + left(n), spent + 1, next(order), n, path + k))
    return None, None


TO_CHEST, TO_START = distances(CHEST), distances(START)


def homeward(m):
    """Squares still to swim, at least."""
    if m.state == 2:
        return 0
    return TO_START[m.pos] if m.got else TO_CHEST[m.pos] + TO_START[CHEST]


def solve(banned=(), skill=NORMAL):
    """The fewest pushes that win unhurt. -> the pushes, the dive."""
    return search(Dive(skill), lambda m: m.state == 2, homeward, banned)


def drifting(lab):
    """The dots the bubbles and silt have turned over, from their variables."""
    out = set()
    for i, col in enumerate((2, 3, 9, 8)):
        row = lab.z("pb", i)
        if row & 0x80:
            row &= 0x7F
            w = row >> 3 & 1
            end, mid = (0x30, 0x48) if w else (0x60, 0x90)
            for r, bits in zip(range(row, row + 4), (end, mid, mid, end)):
                out ^= {(col * 8 + b, r) for b in range(8) if bits & (0x80 >> b)}
    for i in range(4):
        row = lab.z("ps", i)
        if row & 0x80:
            out ^= {(lab.z("px", i), row & 0x7F)}
    return out


PIECES = ["DropUnit", "Show", "BaseUnit", "CellUnit", "ViewUnit", "ObjUnit", "BarUnit", "WordUnit", "Flip",
          "CutUnit", "CBarUnit", "CWordUnit", "CShow", "ChartUnit"]
TIMED = {name: 8 for name in PIECES + ["BarPart", "MapBlink", "MarkXor", "Lower", "LineUnit"]}
TIMED["Drift"] = 9              # name: its slice
TIMED[NEWVIEW] = RULES
if WRECK:
    TIMED["SwitchWreck"] = 0    # the title chose this wreck, from the first's rules
LOOK_TICKS = 48                 # the second spell of a frame has 52


class Rig:
    def __init__(self, scramble=None):
        self.lab = Lab(os.path.join(ROOT, "build", "wake-diver.bin"), os.path.join(ROOT, "build", "wake-diver.sym"))
        if scramble is not None:    # a real cartridge's RAM holds anything at power on
            q = random.Random(scramble)
            for bank in self.lab.m.e3ram:
                bank[:] = bytes(q.randrange(256) for _ in range(len(bank)))
        self.longest = {}
        self.redraws = []
        self.wrong = []
        self.compared = self.charts = self.drops = 0
        self.blinks = set()
        self.marks = set()
        self.watch()
        self.model = None
        self.tick = 0
        self.dives = []
        self.skill = NORMAL
        self.bw = False             # the Colour/B&W switch: in B&W a dark wreck's lamp is out
        self.hidden = 0             # frames the bottom line has been black
        self.slow = []              # turns that took long to draw, and where
        self.places = []            # (down, place) of the diver on the ladder, each frame of a climb
        self.cuts = 0

    def watch(self):
        """Time every piece of work, from its first instruction to its return."""
        m, sym = self.lab.m, self.lab.sym
        step, open_ = m.step, []
        names = {(sym[n], sl): n for n, sl in TIMED.items()}

        def timed():
            if m.e3bank is None and (m.pc, m.e3slice) in names:
                open_.append((names[m.pc, m.e3slice], m.clk, m.sp))
            step()
            while open_ and m.sp > open_[-1][2]:
                key, start, _ = open_.pop()
                self.longest[key] = max(self.longest.get(key, 0), m.clk - start)

        m.step = timed

    def z(self, name, i=0):
        return self.lab.z(name, i)

    def frame(self, stick="", fire=False, reset=False, select=False):
        lab = self.lab
        lines = lab.run.frame(stick=stick, fire=fire, reset=reset, select=select, bw=self.bw)
        if lines != 262:
            lab.bad_frames.append((lab.n, lines))
        lab.n += 1
        t = self.z("airtick")
        if self.model and not self.model.state and t < self.tick:
            self.model.tick()
        self.tick = t
        c = self.z("climb")
        if 0 < c < V.CLIMB:         # the ship cut open, the diver on the ladder: rows 0-63 and the words
            down = bool(self.z("pos") & 128)
            place = V.climb_place(V.CLIMB - 1 - c, down)
            got = {(x, y) for x, y in self.lab.picture(bank=self.z("front")) if y < 64 or y >= 72}
            want = V.cut_dots(place) | V.message_dots(NAMES.index("M_INTO" if down else "M_ONTO"))
            self.cuts += 1
            if got != want:
                self.wrong.append(("the climb", place, len(got - want), len(want - got), sorted(got ^ want)[:6]))
            self.places.append((down, place))

    def mapon(self):
        return bool(self.z("front") & MAP_BANK)

    def settle(self, **inputs):
        n = 0
        while self.z("unit") != 0xFF or self.z("barpart") or (self.z("mark") and not self.mapon()):
            self.frame(**inputs)
            n += 1
            if n > 90:
                raise SystemExit("the drawing never ended")

    def differ(self, what, got, want, state):
        diff = {k: (self.z(k), v) for k, v in state.items() if self.z(k) != v}
        if got != want or diff:
            self.wrong.append((what, diff, len(got - want), len(want - got), sorted(got ^ want)[:6]))

    def state(self):
        m = self.model
        return {"pos": m.pos, "facing": m.facing, "jpos": m.jpos, "jdir": m.jdir & 255, "jwait": m.jwait,
                "spos": m.spos, "sdir": m.sdir, "srest": m.srest, "eel": m.eel, "spears": m.spears,
                "state": m.state, "got": m.got, "air": m.air, "desc": 0, "msg": NAMES.index(m.msg) | m.red << 7,
                "skill": m.skill, "lamp": 8 if m.lamp else 0, "wreck": RULES}

    def check(self, what):
        self.settle()
        got = self.lab.picture(bank=self.z("front")) ^ drifting(self.lab)
        self.compared += 1
        self.differ(what, got, self.model.picture(), self.state())

    def push(self, key):
        """One push of the stick, or W, a tap of fire. -> frames from when it
        counts to the finished picture."""
        if key == "W":
            for _ in range(3):
                self.frame(fire=True)
            held = {}
        else:
            held = {"stick": key}
        playing = not self.model.state
        self.frame(**held)
        if playing:
            self.model.push(key)
        frames = 1
        while self.z("unit") != 0xFF:
            self.frame(**(held if frames < 3 else {}))
            frames += 1
        for _ in range(3 - frames):
            self.frame(**held)
        self.frame()
        self.frame()
        if self.model.msg in ("M_INTO", "M_ONTO") or (playing and self.model.state == 1):
            return None             # a climb is shown, not drawn; and air running out mid-turn starts it again
        if frames > 18:
            self.slow.append((frames, key, self.model.msg, self.model.pos, self.model.event))
        return frames

    def words(self, what, title):
        """The title blinks "press fire" over the level, in the level's colour.
        The descent shows "fire skips" under a black line. The bottom line is
        black while it is written, and no longer."""
        upper, lower = self.z("zc", 8), self.z("zc", 9)
        want = LEVEL_COL[self.skill] if title else SKIPS_COL
        self.hidden = 0 if lower else self.hidden + 1
        if not (upper in (0x0E, 0x06) if title else upper == 0) or lower not in (want, 0) or self.hidden > 4:
            self.wrong.append((what, "the lines of words", upper, lower, [self.hidden]))
        if title:
            self.blinks.add(upper)

    def title_check(self, what, wreck=WRECK):
        """Compare the title on screen: the diver at the top, legs kicking."""
        legs = 1 if self.z("frame") & 32 else 0
        got = self.lab.picture(bank=self.z("front")) ^ drifting(self.lab)
        self.words(what, title=True)
        want = V.descent_dots(0, legs, self.skill, wreck)
        if got != want or self.z("skill") != self.skill:
            self.wrong.append((what, "the title", len(got - want), len(want - got), sorted(got ^ want)[:6]))
        self.drops += 1
        return legs

    def begin(self, **how):
        """A new dive: RESET, or fire once a dive is over. -> at the title."""
        how = how or {"reset": True}
        old, self.model = self.model, None
        if old:
            self.dives.append(old)
        for _ in range(3):
            self.frame(**how)
        self.title()

    def title(self):
        """Wait for the title to be up, its lines written, and this test's
        wreck chosen."""
        n = 0
        while self.z("desc") != TITLE or self.z("barpart") or self.z("wreck") != RULES:
            if self.z("desc") == TITLE and not self.z("barpart") and self.z("wreck") != RULES:
                for _ in range(3):
                    self.frame(stick="D")   # the other wreck
            self.frame()
            n += 1
            if n > 300:
                raise SystemExit("no title")
        self.frame()
        self.frame()
        self.hidden = 0

    def lamp(self, on, what):
        """Turn the Colour/B&W switch, and compare the view it gives."""
        self.bw = not on
        self.frame()
        if not self.model.state:
            self.model.set_lamp(on)
        self.check(what)

    def choose(self, level):
        """At the title, push the stick until the level is this one."""
        while self.skill != level:
            step = 1 if level > self.skill else -1
            for _ in range(3):
                self.frame(stick="R" if step > 0 else "L")
            for _ in range(9):
                self.frame()
            self.skill += step
        self.title_check(f"the title at {LEVELS[level]}")

    def fire(self):
        for _ in range(3):
            self.frame(fire=True)
        self.frame()

    def land(self):
        """Wait out the descent, to the first view. -> frames it took."""
        n = 0
        while self.z("desc") or self.z("unit") != 0xFF:
            self.frame()
            n += 1
            if n > 700:
                raise SystemExit("the descent never ended")
        self.model, self.tick = Dive(self.skill, not self.bw), self.z("airtick")
        self.frame()
        return n

    def restart(self, **how):
        """A new dive: past the title, the descent skipped."""
        self.begin(**how)
        self.fire()                 # over the side
        self.fire()                 # and cut it short
        self.land()
        self.check("a new dive")

    def watch_descent(self, what, stick="", fire_after=None):
        """From the title: press fire and sit through the descent and the walk,
        comparing every frame of them. fire_after: press fire again after this many frames.
        -> frames to the first view, and the steps seen."""
        n, steps, wrong = 0, set(), 0
        bubble, still = None, 0
        while self.z("desc") or self.z("unit") != 0xFF:
            fire = n < 3 or (fire_after is not None and fire_after <= n < fire_after + 3)
            self.frame(stick=stick if n >= 8 and n % 8 < 4 else "", fire=fire)
            n += 1
            d = self.z("desc")
            if 0 < d < V.DESC_END and (fire_after is None or n <= fire_after):
                got = self.lab.picture(bank=self.z("front")) ^ drifting(self.lab)
                want = V.descent_dots(d, wreck=WRECK)
                if self.z("barpart"):       # "fire skips" part written, "press fire" not yet gone: leave them
                    got = {dot for dot in got if dot[1] < 72 and not (11 <= dot[1] <= 15 and dot[0] >= 48)}
                    want = {dot for dot in want if dot[1] < 72 and not (11 <= dot[1] <= 15 and dot[0] >= 48)}
                    if d > 3:
                        self.wrong.append((what, "the bottom line is late", d, 0, []))
                if got != want:
                    wrong += 1
                    if wrong < 3:
                        self.wrong.append((f"{what}, frame {n}, step {d}", len(got - want), len(want - got),
                                           sorted(got ^ want)[:6]))
                self.drops += 1
                steps.add(d)
                row = self.z("pb", 1)       # the one beside the line: it must not hang there
                still = still + 1 if row == bubble and row & 0x80 else 0
                bubble = row
                if still == 24:
                    self.wrong.append((what, "a bubble has stopped", d, row & 0x7F, []))
                if d > 3:
                    self.words(f"{what}, step {d}", title=False)
                if self.z("air") != AIR_FULL or self.z("pos") != START or self.mapon() or self.z("skill") != self.skill:
                    self.wrong.append((what, "something happened on the way down", self.z("air"), self.z("pos"), []))
            if n > 700:
                raise SystemExit("the descent never ended")
        self.model, self.tick = Dive(self.skill, not self.bw), self.z("airtick")
        self.frame()
        return n, steps

    def chart(self, what, linger=0, stick=""):
        """Hold fire, look at the map, let go, look at the view again."""
        for _ in range(HOLD + 3):
            self.frame(fire=True)
        for i in range(linger):
            self.frame(fire=True, stick=stick if i % 8 < 4 else "")
        while self.z("barpart"):
            self.frame(fire=True)
        if not self.mapon():
            self.wrong.append((what, "the map did not open", self.z("front"), 0, []))
        marked = self.z("mark")
        self.marks.add(marked)
        self.charts += 1
        if self.z("front") != MAP_BANK + self.model.deck():
            self.wrong.append((what, "the map of the other deck", self.z("front"), 0, []))
        self.differ(what + ": the map", self.lab.picture(bank=MAP_BANK + self.model.deck()),
                    self.model.chart(marked), self.state())
        self.frame()
        self.frame()
        if self.mapon():
            self.wrong.append((what, "the map did not close", 1, 0, []))
        self.check(what + ": the view after the map")


def route(model, goal=None):
    """The next push towards a square: unless told, the salvage, or home with it."""
    if goal is None:
        goal = START if model.got else CHEST
    far = distances(goal)
    if model.pos == goal:
        return "W"
    t = min((model.pos + s for s in V.STEP if not GRID[model.pos + s] and V.lands(model.pos + s) in far),
            key=lambda q: far[V.lands(q)])
    d = V.STEP.index(t - model.pos)
    turn = (d - model.facing) % 4
    return "U" if turn == 0 else "D" if turn == 2 else "R" if turn == 1 else "L"


def drive(rig, way, what, charts=0):
    """Drive the cartridge along a solver's pushes, comparing after each."""
    for n, k in enumerate(way):
        rig.redraws.append(rig.push(k))
        rig.check(f"{what} push {n} {k}")
        if charts and n % charts == charts - 1:
            rig.chart(f"after {what} push {n}", linger=n % 37)


def hunt(rig, q, prey, pushes, armed):
    """Go after a creature, waiting in its path now and then, armed or not."""
    rig.restart()
    for n in range(pushes):
        m = rig.model
        if m.state:
            rig.restart(fire=True)
            continue
        at = m.jpos if prey == "jelly" else EEL if prey == "eel" else m.spos
        if (prey == "shark" and m.srest == DEAD) or (prey == "eel" and m.eel == EEL_DEAD):
            rig.restart()
            continue
        near = distances(at).get(m.pos, 99) <= (1 if prey != "shark" else 3)
        if armed and m.spears == LYING:
            k = route(m, HARPOON)
        elif armed and m.aim() and q.random() < 0.5:
            k = "W"
        elif near and q.random() < 0.5:
            k = "W" if prey != "eel" or q.random() < 0.5 else route(m, at)
        else:
            k = route(m, at) if q.random() < 0.85 else q.choice("ULRDW")
        rig.redraws.append(rig.push(k))
        rig.check(f"{LEVELS[rig.skill]}, hunting the {prey}, push {n} {k}")
        m = rig.model
        if m.pos == m.jpos or (m.pos == m.spos and m.srest != DEAD):
            rig.wrong.append((f"hunting the {prey}, push {n}", "sharing a square with a creature", 0, 0, []))


def armed(rig, results):
    """Fetch the harpoon, spear the shark, spear the eel if there is one, and
    go home. Or in a wreck with a spare tank, fetch it and go home."""
    if V.TANK:
        return tanked(rig, results)
    legs, m = [], Dive(rig.skill)
    for name, want, left in (
            ("the harpoon", lambda s: s.spears == SPEARS[s.skill], lambda s: distances(HARPOON)[s.pos]),
            ("the shark speared", lambda s: s.srest == DEAD, lambda s: 0),
            *((("the eel speared", lambda s: s.eel == EEL_DEAD, lambda s: 0),) if EEL else ()),
            ("home", lambda s: s.state == 2, homeward)):
        path, m = search(m, want, left)
        if path is None:
            results.append((False, f"{LEVELS[rig.skill]}: no unhurt way to {name}"))
            return
        legs.append(path)
    rig.restart()
    for n, path in enumerate(legs):
        drive(rig, path, f"{LEVELS[rig.skill]}, armed leg {n}", charts=9)
    c = rig.model.counts
    spare = SPEARS[rig.skill] - (2 if EEL else 1)
    results.append((rig.z("state") == 2 and rig.z("srest") == DEAD and (rig.z("eel") == EEL_DEAD or not EEL)
                    and rig.z("spears") == spare and c["speared the shark"] == 1
                    and c["speared the eel"] == (1 if EEL else 0),
                    f"{LEVELS[rig.skill]}: armed, it spears the shark" + (" and the eel" if EEL else "")
                    + f" and gets home, in {sum(map(len, legs))} pushes, with {spare} spears left"))


def tanked(rig, results):
    legs, m = [], Dive(rig.skill)
    for name, want, left in (                   # the salvage first: the tank never fills past full
            ("the salvage", lambda s: s.got, lambda s: 0),
            ("the tank", lambda s: s.spears == 0, lambda s: distances(HARPOON)[s.pos]),
            ("home", lambda s: s.state == 2, homeward)):
        path, m = search(m, want, left)
        if path is None:
            results.append((False, f"{LEVELS[rig.skill]}: no unhurt way to {name}"))
            return
        legs.append(path)
    rig.restart()
    before = None
    for n, path in enumerate(legs):
        drive(rig, path, f"{LEVELS[rig.skill]}, tank leg {n}", charts=9)
        before = rig.z("air") if before is None else before
    c = rig.model.counts
    results.append((rig.z("state") == 2 and rig.z("spears") == 0 and c["took the tank"] == 1,
                    f"{LEVELS[rig.skill]}: it takes the salvage, then the spare tank ({V.TANK_AIR[rig.skill]} air), and gets home, "
                    f"in {sum(map(len, legs))} pushes, with {rig.z('air')} air left"))


def longest_look():
    """Run NewView by itself from every square and facing, with the jellyfish
    and the shark on each square ahead or away. -> its longest, in cycles, and
    how many looks."""
    lab = Lab(os.path.join(ROOT, "build", "wake-diver.bin"), os.path.join(ROOT, "build", "wake-diver.sym"))
    m, sym = lab.m, lab.sym
    back, longest, looks = 0xFFF0, 0, 0
    for pos in (p for p, hull in enumerate(GRID) if not hull):
        for facing in range(4):
            ahead, p = [START], pos
            while len(ahead) < 4 and not GRID[p + V.STEP[facing]]:
                p += V.STEP[facing]
                ahead.append(p)
            for jpos, spos, got, eel, lamp in itertools.product(ahead, ahead, (0, 1), (0, 2, EEL_DEAD),
                                                                 (8, 0) if V.DARK else (8,)):
                for name, value in (("pos", pos), ("facing", facing), ("jpos", jpos), ("spos", spos),
                                    ("srest", 0), ("got", got), ("eel", eel), ("spears", LYING), ("state", 0),
                                    ("desc", 0), ("event", 0xFF), ("curslice", RULES), ("wreck", RULES),
                                    ("lamp", lamp)):
                    m.ram[sym[name] & 0x7F] = value
                m.e3slice, m.e3bank = RULES, None
                m.sp = 0xFD
                m.ram[0x7F], m.ram[0x7E] = (back - 1) >> 8, (back - 1) & 255
                m.pc = sym[NEWVIEW]
                start = m.clk
                while m.pc != back:
                    m.step()
                longest = max(longest, m.clk - start)
                looks += 1
    return longest, looks


def eager():
    """Fire pressed on each of the first frames after power on: whenever it
    lands, the title, the view and the map must come out whole. -> what went
    wrong."""
    wrong = []
    for at in range(24):
        rig = Rig(scramble=100 + at)
        for n in range(40):
            rig.frame(fire=at <= n < at + 3)
        if rig.z("desc") == TITLE:          # too early to count
            rig.title_check(f"fire on frame {at}")
            rig.fire()
        rig.fire()
        rig.land()
        rig.check(f"fire on frame {at}")
        rig.chart(f"fire on frame {at}")
        if rig.lab.bad_frames:
            wrong.append((at, "long frames", rig.lab.bad_frames[:3]))
        wrong += rig.wrong
    return wrong


def main():
    rig = Rig(scramble=5)
    results = []

    # the title waits
    rig.title()
    legs, still = set(), True
    for n in range(700):
        rig.frame()
        legs.add(rig.title_check(f"the title, frame {n}"))
        still &= rig.z("desc") == TITLE and rig.z("air") == AIR_FULL and rig.z("pos") == START
    results.append((still and legs == {0, 1} and rig.blinks == {0x0E, 0x06},
                    "the title waits for fire, with the cartridge's RAM scrambled, the diver's legs kick and "
                    "the wreck's name blinks"))

    # up and down choose the wreck: the title is drawn again for it, and kept
    # on screen meanwhile
    shown, before = [], len(rig.wrong)
    for k in "DU":
        for _ in range(3):
            rig.frame(stick=k)
        n = 0
        while rig.z("desc") != TITLE or rig.z("barpart"):
            rig.frame()
            n += 1
            if n > 120:
                raise SystemExit("the title never came back")
        rig.frame()
        rig.frame()
        shown.append(rig.z("wreck") // 16)
        rig.title_check(f"the title after {k}", shown[-1])
    results.append((shown == [1 - WRECK, WRECK] and len(rig.wrong) == before,
                    f"up and down at the title choose the wreck, and the title names it: {shown}"))

    # the stick and SELECT set the level, and only that
    chosen, before = True, len(rig.wrong)
    for how, level in ((dict(stick="R"), HARD), (dict(stick="R"), HARD), (dict(stick="L"), NORMAL),
                       (dict(stick="L"), EASY), (dict(stick="L"), EASY), (dict(select=True), NORMAL),
                       (dict(select=True), HARD), (dict(select=True), EASY),
                       (dict(select=True), NORMAL), (dict(select=True), HARD), (dict(select=True), EASY)):
        for _ in range(3):
            rig.frame(**how)
        for _ in range(9):
            rig.frame()
        rig.skill = level
        for n in range(40):
            rig.title_check(f"the level after {how}, frame {n}")
            rig.frame()
        chosen &= rig.z("skill") == level and rig.z("desc") == TITLE
    rig.begin()                         # RESET keeps it
    rig.title_check("the level after a RESET")
    rig.choose(NORMAL)
    results.append((chosen and len(rig.wrong) == before,
                    "at the title the stick and SELECT set the level, shown under \"press fire\", and RESET keeps it"))

    # fire starts down: all of it, and the walk, with the stick pushed at it
    n, steps = rig.watch_descent("the first descent", stick="R")
    rig.check("the first view")
    results.append((steps == set(range(1, V.DESC_END)),
                    f"fire plays every one of the {V.DESC_END - 1} steps of the descent and the walk into the wreck, "
                    f"and the view follows {n / 60:.1f} seconds later"))
    rig.chart("the map at the start", linger=5)

    # fire again cuts it short, part way and at once
    rig.begin()
    n, _ = rig.watch_descent("a skipped descent", fire_after=90)
    rig.check("the view after a skip")
    quick = n - 90
    rig.begin()
    at = 4 * V.WALK_FROM + 30
    n, steps = rig.watch_descent("a skipped walk", fire_after=at)
    rig.check("the view after a skip on the walk")
    walking, mid = n - at, max(steps)
    rig.begin()
    rig.fire()
    rig.fire()
    early = rig.land()
    rig.check("the view after fire twice")
    results.append((quick < 45 and V.WALK_FROM < mid < V.DESC_END and walking < 45 and early < 90 and not rig.mapon(),
                    f"fire again cuts it short: frames to the view {quick} on the way down, {walking} on the walk, "
                    f"{early + 8} from the first of two quick presses"))

    # fire held at the title shows Calder's chart, the wreck's mark blinking,
    # until it is let go; then the title again, and a tap still dives
    rig.begin()
    x, y = V.chart_marks()[WRECK]
    mark = {(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)}
    want, seen, shown, before = V.chart_dots(WRECK), set(), None, len(rig.wrong)
    for n in range(240):
        rig.frame(fire=True)
        if rig.z("chart") == 2:
            shown = n if shown is None else shown
            got = rig.lab.picture(bank=rig.z("front"))
            seen.add(len(got & mark))
            if (got ^ want) - mark:
                rig.wrong.append(("the chart", n, len(got - want), len(want - got), sorted((got ^ want) - mark)[:6]))
    still = rig.z("desc") == TITLE and rig.z("air") == AIR_FULL
    for _ in range(40):
        rig.frame()
    rig.title_check("the title after the chart")
    rig.fire()
    rig.land()
    rig.check("the first view after the chart")
    results.append((shown is not None and shown < 60 and seen == {0, 9} and still and len(rig.wrong) == before,
                    f"fire held at the title shows Calder's chart {shown} frames after the press, the wreck's "
                    f"mark blinking, then the title again; a tap still dives"))

    # RESET on the way down goes back to the title
    rig.begin()
    rig.fire()
    for _ in range(80):
        rig.frame()
    deep = rig.z("desc")
    rig.begin()
    for _ in range(30):
        rig.frame()
    back = rig.z("desc") == TITLE
    n, steps = rig.watch_descent("down again after a RESET")
    rig.check("the view after a RESET on the way down")
    results.append((deep > 5 and back and min(steps) == 1, "RESET on the way down goes back to the title"))

    # the solver's way, with the map looked at on the road
    rig.restart()
    way, end = solve()
    results.append((way is not None, f"a solver wins unhurt in {len(way or '')} pushes, "
                    f"{(way or '').count('W')} of them waits, with {end.air if end else 0} air to spare"))
    drive(rig, way or "", "solver", charts=6)
    results.append((rig.z("state") == 2 and not rig.model.hurts, "the cartridge, driven that way, wins"))
    downs = [p for d, p in rig.places if d]
    ups = [p for d, p in rig.places if not d]
    results.append((downs and ups and downs[0] == 0 and max(downs) == V.CUT_TRAVEL - 1 and ups[0] == V.CUT_TRAVEL - 1
                    and min(ups) == 0,
                    f"a climb shows the ship cut open and the diver on the ladder, {V.CUT_TRAVEL} places from deck "
                    f"to deck, down to the hold and up from it"))
    rig.push("U")
    rig.check("a push after the end does nothing")
    rig.restart(fire=True)
    bare, _ = solve(banned={HARPOON})
    results.append((bare is not None, f"and it can be won leaving the {'tank' if V.TANK else 'harpoon'} where it "
                    f"lies, in {len(bare or '')}"))

    armed(rig, results)

    # the stick does nothing while the map is up
    rig.restart()
    rig.push("U")
    rig.chart("pushing the stick at the map", linger=60, stick="U")

    # a long random swim, new dives as they end
    q = random.Random(7)
    rig.restart()
    for n in range(500):
        if rig.model.state:
            rig.restart(fire=True)
            continue
        k = route(rig.model) if q.random() < 0.35 else q.choice("UUUULRDWW")
        rig.redraws.append(rig.push(k))
        rig.check(f"swim push {n} {k}")
        if q.random() < 0.04 and not rig.model.state:
            rig.chart(f"after swim push {n}", linger=q.randrange(50))

    # a dark wreck: the lamp turned off and on as you swim, and with it off the
    # hunter never sees you
    if V.DARK:
        for n in range(300):
            if rig.model.state:
                rig.restart(fire=True)
                continue
            if q.random() < 0.15:
                rig.lamp(not rig.model.lamp, f"the lamp at swim push {n}")
                continue
            k = route(rig.model) if q.random() < 0.35 else q.choice("UUUULRDWW")
            rig.redraws.append(rig.push(k))
            rig.check(f"lamp swim push {n} {k}")
        rig.bw = True
        before = sum((d.counts for d in rig.dives), Counter())["the shark saw you"] + rig.model.counts["the shark saw you"]
        hunt(rig, q, "shark", 300, False)
        hunt(rig, q, "shark", 200, True)
        after = sum((d.counts for d in rig.dives), Counter())["the shark saw you"] + rig.model.counts["the shark saw you"]
        rig.bw = False
        rig.begin()
        results.append((after == before, "with the lamp out the hunter never sees you, over 500 pushes after it"))

    # go after each creature, waiting in its path now and then, armed or not
    for prey, pushes, spear in (("jelly", 150, False), ("eel", 150, False), ("shark", 250, False),
                                ("eel", 150, True), ("shark", 350, True)):
        if prey != "eel" or EEL:
            hunt(rig, q, prey, pushes, spear)

    # the easy and the hard dive: won, armed, and the creatures met
    for level in (EASY, HARD):
        rig.begin()
        rig.choose(level)
        way, end = solve(skill=level)
        bare, _ = solve(banned={HARPOON}, skill=level)
        rig.restart()
        drive(rig, way or "", f"{LEVELS[level]} solver", charts=9)
        results.append((way is not None and bare is not None and rig.z("state") == 2 and not rig.model.hurts,
                        f"{LEVELS[level]}: won unhurt in {len(way or '')} pushes with {end.air if end else 0} air "
                        f"to spare, and in {len(bare or '')} leaving the harpoon; at a push a second, time "
                        f"takes {len(way or '') * 60 // AIR_TIME[level]} more"))
        armed(rig, results)
        rig.restart()                   # left alone, the air goes at the level's pace
        ticks, n, last, gaps = 0, 0, rig.z("airtick"), set()
        while ticks < 4:
            rig.frame()
            n += 1
            t = rig.z("airtick")
            if t < last:
                if ticks:
                    gaps.add(n)
                ticks, n = ticks + 1, 0
            last = t
        results.append((gaps == {AIR_TIME[level]} and rig.z("air") == AIR_FULL - 4,
                        f"{LEVELS[level]}: left alone, the air goes 1 every {sorted(gaps)} frames"))
        for prey, pushes, spear in (("jelly", 60, False), ("eel", 80, True), ("shark", 150, False),
                                    ("shark", 150, True)):
            if prey != "eel" or EEL:
                hunt(rig, q, prey, pushes, spear)
    rig.begin()
    rig.choose(NORMAL)

    # RESET with the map up
    rig.restart()
    rig.push("U")
    for _ in range(HOLD + 10):
        rig.frame(fire=True)
    rig.restart(reset=True, fire=True)
    rig.chart("the map after a RESET at the map", linger=3)

    # pushes while a view is still being drawn
    rig.restart()
    for k in "LRLRUUDD":
        rig.frame(stick=k)
        rig.frame(fire=True)
        rig.frame()
    for _ in range(40):
        rig.frame()
    rig.model = None
    rig.settle()
    results.append((rig.z("unit") == 0xFF, "hammering the stick and fire leaves the drawing finished"))

    # air runs out by itself, with the map up
    rig.restart()
    rig.push("U")
    opened = False
    for _ in range((AIR_FULL + 1) * AIR_TIME[rig.skill] + 90):
        rig.frame(fire=True)
        opened |= rig.mapon()
    rig.frame()
    rig.check("left at the map until the air is gone")
    results.append((opened and rig.model.state == 1 and not rig.mapon(),
                    "left at the map, the air runs out and the map closes"))
    rig.begin(fire=True)
    results.append((rig.z("desc") == TITLE, "fire after a dive ends goes back to the title"))

    results.append((not rig.wrong, f"{rig.drops} pictures of the title and the descent, {rig.compared} views, "
                    f"{rig.charts} maps and {rig.cuts} of climbs match the model, dot for dot"
                    + (f"; NOT: {len(rig.wrong)}, first {rig.wrong[:3]}" if rig.wrong else "")))
    results.append((rig.marks == {0, 1}, f"your mark on the map was seen on and off: {sorted(rig.marks)}"))
    c = sum((d.counts for d in rig.dives), Counter())
    wanted = ["jelly in the way", "jelly drifted in", "swam at the shark", "the shark came", "the shark saw you",
              "swam at the eel", "the eel came out", "took the harpoon", "speared the shark", "speared the eel",
              "bumps", "waits", "climbed down", "climbed up"]
    if V.TANK:
        wanted = [k for k in wanted if "speared" not in k and "harpoon" not in k] + ["took the tank"]
    if not EEL:
        wanted = [k for k in wanted if "eel" not in k]
    results.append((all(c[k] for k in wanted), f"over {len(rig.dives)} dives: "
                    + ", ".join(f"{k} {c[k]}" for k in wanted)))

    r = sorted(n for n in rig.redraws if n is not None)
    results.append((r[-1] <= 18, f"a turn is drawn in {r[0]} to {r[-1]} frames, half within {r[len(r) // 2]} "
                    f"(a frame is a sixtieth of a second)" + (f"; slow: {rig.slow[:5]}" if rig.slow else "")))

    sym, rom = rig.lab.sym, rig.lab.rom
    table = 8 * 2048 + sym["UnitTime"] - 0xF000
    asked = {name: rom[table + i] for i, name in enumerate(PIECES)}
    asked.update({"Drift": sym.get("DRIFT_TICKS", 24), "MapBlink": 34, "MarkXor": sym.get("MARK_TICKS", 34),
                  "BarPart": sym.get("BAR_TICKS", 32), "Lower": sym.get("LOWER_TICKS", 24),
                  "LineUnit": sym.get("LINE_TICKS", 30), NEWVIEW: LOOK_TICKS,
                  "SwitchWreck": sym.get("SWITCH_TICKS", 24)})
    short = [(k, -(-c // 64) + 2, asked[k]) for k, c in rig.longest.items() if -(-c // 64) + 2 > asked[k]]
    missing = sorted(set(TIMED) - set(rig.longest))
    worst = max(rig.longest.items(), key=lambda kv: kv[1])
    results.append((not short and not missing,
                    f"every piece fits the time it asks for; the longest, {worst[0]}, {worst[1] / 64:.1f} ticks"
                    + (f"; NOT (piece, needs, asks): {sorted(short)}" if short else "")
                    + (f"; never ran: {missing}" if missing else "")))

    if WRECK == 0:                      # power on is the first wreck's
        wrong = eager()
        results.append((not wrong, "fire on any of the first 24 frames after power on leaves title, view and "
                        "map whole" + (f"; NOT: {wrong[:3]}" if wrong else "")))

    longest, looks = longest_look()
    results.append((-(-longest // 64) + 2 <= LOOK_TICKS,
                    f"looking round fits its spell: {longest / 64:.1f} of 52 ticks at the longest, "
                    f"over {looks} looks"))

    rig.lab.finish(results)
    report(results)


if __name__ == "__main__":
    main()
