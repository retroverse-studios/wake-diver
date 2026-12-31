"""Swim the dive with the joystick in the lab kit's cycle-exact 6507, beside a
Python model of its rules, and compare the pictures dot for dot: the title at
each level, the descent and the walk into the wreck, then after every push the
view, the bottom bar, the words and the map. A solver shows the dive can be won
unhurt at each level, with the harpoon or without, and the cartridge is driven
along its answers. Then each piece of work's time is checked against what is
asked for.

    python3 tests/test_dive.py              the Kittiwake
    WRECK=1 python3 tests/test_dive.py      the Wick, chosen on the title
    WRECK=2 python3 tests/test_dive.py      the Plenty
    WRECK=3 python3 tests/test_dive.py      the Evensong
    WRECK=4 python3 tests/test_dive.py      the Dulcie May
    WRECK=5 python3 tests/test_dive.py      the last wreck, with no name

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
RULES = 4 * WRECK               # the slice of the wreck's rules
NEWVIEW = "NewView" + ("", "_W", "_P", "_S", "_M", "_Q")[WRECK]
SHARK_SAID = ("M_JAWS", "M_LURE") if V.DARK else ("M_LION", "M_COMES") if V.HERD else ("M_SHARK", "M_FIN")
GRID, SEA = V.cells(), V.sea()
START, CHEST, EEL, HARPOON = (V.find(c) for c in "S$EH")
LADDER_D, LADDER_U = V.ladders()
SHARKS = V.sharks()             # each shark's lairs, the way it faces in each, and its split
HOLD, MAP_BANK, AIR_FULL = 20, 2, V.AIR_FULL
TITLE = 0xFE
ITEM_LOG = 5                    # the title's menu: the last dive's log
DEAD, EEL_DEAD, LYING = 0xFF, 0x80, 0xFF
REST = 3
EASY, NORMAL, HARD = 0, 1, 2
LEVELS = ("easy", "normal", "hard")
HURT, SPEARS, SIGHT = (24, 40, 60), (3, 3, 2), (3, 6, 6)     # by level
GROW, CHANCE, SWAY, CUT = (64, 85, 128), (4, 5, 8), (6, 4, 3), (3, 4, 6)    # the weed's, by level
FLOWS, LULLS = (6, 7, 8), (4, 3, 2)     # turns the current flows, and slackens, by level
QUIET = (4, 6, 8)                       # quiet turns before the Dulcie May's herd settles, by level
HUSH = V.hush() if V.HERD else set()
KELP = V.kelp() if V.KELP else []
WIRES = V.wirings()                     # the last wreck's ways to wire its doorways
LAMP, SLATE = (V.find("C"), V.find("N")) if V.FINDS else (None, None)
UPSTREAM = V.STEP[V.FLOW ^ 2] if V.FLOW is not None else None          # a step against the current
SPOTS = V.weed_spots() if V.WEED else [0] * 16       # the square weed grows on, by its spot


def lfsr(r):
    """The cartridge's random numbers: the next after r."""
    return r >> 1 ^ (0xB8 if r & 1 else 0)
AIR_TIME = V.air_time(V.DEPTHS[0] if V.DEPTHS else None)   # frames for each 1 of air that time takes,
                                # by level: less, deeper. Where the depth is chosen each dive, the model has it
AIR_LOW = 64
LEVEL_COL, SKIPS_COL = (0xCA, 0x1E, 0x46), 0x08              # the title's bottom line, on the level
WRECK_COL = (0x9C, 0x3C, 0xCC, 0x6C, 0x5C, 0x0A)             # on the wreck, in the order of WRECKS
SET_COL = 0x1E                  # and on anything else


class Dive:
    """The rules, as src/dive.inc has them."""

    def __init__(self, skill=NORMAL, lamp=True, current=False, rnd=None, kept=()):
        """rnd: the cartridge's random number as the dive starts, which sows
        the weed. current: the left difficulty switch at A. kept: squares on the
        map from the dives before."""
        self.skill, self.lamp, self.current = skill, lamp, current
        self.pos, self.facing = START, V.START_DIR
        self.jpos, self.jdir, self.jwait = V.find("J"), V.STEP[V.JELLY_DIR] if V.HAS_JELLY else 0, 0
        if V.SHARK2:                    # the second shark, in the jellyfish's place
            self.jpos, self.jdir = SHARKS[1][0][0], SHARKS[1][1][0]
        self.spos, self.sdir, self.srest = (SHARKS[0][0][0], SHARKS[0][1][0], 0) if V.HAS_SHARK else (0, 0, 0)
        self.tide = 0                   # the current: turns it has flowed, or bit 7 and turns slack
        self.trail = 0                  # Calder's: 1 her lamp found, 2 her slate
        if V.KELP:                      # the kelp all standing, no step taken, the herd asleep
            self.jpos, self.jdir, self.jwait = (1 << len(KELP)) - 1, 0, 0
        if V.HERD:
            self.srest = DEAD           # the one that roams, asleep on its lair
        self.air_time = AIR_TIME
        self.eel, self.spears = 0, LYING
        self.state, self.got, self.air, self.event = 0, 0, AIR_FULL, None
        self.weed = 0                   # a bit a spot, 1 grown
        self.counts = Counter()
        self.swum, self.left = set(kept), False         # left: you have swum off the hatch's square
        self.look()                     # the first view is drawn before the weed grows
        if V.WEED and rnd is not None:
            for k in range(16):
                rnd = lfsr(rnd)
                self.weed |= (rnd < GROW[skill]) << (15 - k)
        if V.DOORS and rnd is not None:  # the doorways wired and the depth chosen, then a new view
            rnd = lfsr(rnd)
            self.jdir = (rnd & 7) * 8
            rnd = lfsr(rnd)
            self.jwait = (rnd & 3) * 3
            self.depth = V.DEPTHS[rnd & 3]
            self.air_time = V.air_time(self.depth)
            self.event = f"M_AT{self.depth}"
            self.look()

    def wired(self, t):
        """Where a swim onto square t comes out: elsewhere, if it is a doorway."""
        if not V.DOORS:
            return t
        out = WIRES[self.jdir >> 3].get(t, t)
        self.counts["led elsewhere"] += out != t
        return out

    def grown(self):
        """The squares weed has grown on, or kelp or a sea lion fills."""
        if V.KELP:
            return set(self.blockers())
        return {q for i, q in enumerate(SPOTS) if q and self.weed >> i & 1}

    def blockers(self):
        """The kelp and the sea lions: what fills each square, as the overlay it shows."""
        out = {q: V.K_WEED for i, q in enumerate(KELP) if self.jpos >> i & 1}
        lion = V.K_WAKES if self.jwait else V.K_SLEEPS
        out.update({z: lion for z in V.sleepers() if z != SHARKS[0][0][0] or not self.jwait})
        return out

    def noise(self):
        """Noise where you are: in the hush round a sleeper it wakes them all,
        or keeps them up longer."""
        if self.pos not in HUSH:
            return
        if not self.jwait:
            self.event, self.srest = "M_WOKE", 0
            self.counts["woke them"] += 1
        self.jwait = QUIET[self.skill]

    def soft(self):
        """A step into the hush straight after another is noise."""
        if self.pos not in HUSH:
            self.jdir = 0
        elif self.jdir:
            self.noise()
        else:
            self.jdir = 1

    def herd_turn(self):
        if not self.jwait:
            return
        self.jwait -= 1
        if self.jwait:
            return
        if self.pos == SHARKS[0][0][0]:
            self.jwait = 1              # not onto you: a turn more
            return
        self.spos, self.sdir, self.srest = SHARKS[0][0][0], SHARKS[0][1][0], DEAD
        self.event = "M_SETTLE"
        self.counts["the herd settled"] += 1

    def clone(self):
        """A copy for the solver, which keeps no map and no tallies."""
        other = Dive.__new__(Dive)
        other.__dict__.update(self.__dict__)
        other.counts = Counter(self.counts)
        return other

    def key(self):
        return (self.pos, self.facing, self.jpos, self.jdir, self.jwait, self.spos, self.sdir, self.srest,
                self.eel if EEL else 0, self.spears, self.got, self.state, self.lamp, self.weed, self.tide,
                self.trail)

    @property
    def hurts(self):
        return sum(self.counts[k] for k in ("jelly in the way", "jelly drifted in", "swam at the shark",
                                              "the shark came", "swam at the eel", "the eel came out", "woke them"))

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

    NAMES = (("spos", "sdir", "srest"), ("jpos", "jdir", "jwait"))     # each shark's variables

    def shark(self, n):
        return [getattr(self, v) for v in self.NAMES[n]]

    def set_shark(self, n, pos, way, rest):
        for v, x in zip(self.NAMES[n], (pos, way, rest)):
            setattr(self, v, x)

    def shark_bites(self, what, n=0, rnd=None):
        (lairs, ways, split) = SHARKS[n]
        lair = 1 if self.pos // 16 < split else 0
        self.set_shark(n, lairs[lair], ways[lair], REST)
        if V.HERD:                      # a sea lion barges you round, to face any way
            self.facing = (rnd or 0) & 3
            self.hurt(what, "M_BARGE")
        else:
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

    def shark_turn(self, n=0, rnd=None):
        """Shark n's turn: the first, or the second in the jellyfish's place."""
        spos, sdir, srest = self.shark(n)
        if srest == DEAD:
            return
        if srest:
            self.set_shark(n, spos, sdir, srest - 1)
            return
        way = None
        sees = self.lamp or not V.DARK or n       # the hunter sees only your light
        for d in (3, 2, 1, 0) if sees else ():          # does it see you down a straight run of its water?
            p = spos
            for _ in range(SIGHT[self.skill]):
                p += V.STEP[d]
                if SEA[p]:
                    break
                if p == self.pos:
                    way = d
                    break
            if way is not None:
                self.counts["the second shark saw you" if n else "the shark saw you"] += 1
                break
        if way is None:                 # no: right, ahead, left, back
            for turn in (1, 0, 3, 2):
                d = (sdir + turn) & 3
                if not SEA[spos + V.STEP[d]]:
                    way = d
                    break
            else:
                return
        q = spos + V.STEP[way]
        if q == self.pos:
            self.set_shark(n, spos, way, srest)
            self.shark_bites("the shark came", n, rnd)
        else:
            self.set_shark(n, q, way, srest)

    def tide_turn(self):
        """The current: it flows, then slackens, a number of turns each."""
        self.tide += 1
        if self.tide & 0x80:
            if self.tide & 0x7F >= LULLS[self.skill]:
                self.tide = 0
        elif self.tide >= FLOWS[self.skill]:
            self.tide = 0x80
            self.counts["lulls"] += 1

    def eel_turn(self):
        if self.eel == EEL_DEAD:
            return
        self.eel = (self.eel + 1) % 3
        if self.eel == 2 and self.pos == EEL:
            self.eel = 0
            self.hurt("the eel came out")

    def sway(self, rnd):
        """The current: every few turns one spot, chosen at random, may grow or
        wither, never onto you. rnd: the cartridge's random number this turn."""
        if not self.current:
            return
        self.jwait += 1
        if self.jwait < SWAY[self.skill]:
            return
        self.jwait = 0
        r = lfsr(rnd)
        i = r & 15
        if not SPOTS[i] or SPOTS[i] == self.pos:
            return
        if (r >> 4 < CHANCE[self.skill]) != bool(self.weed >> i & 1):
            self.weed ^= 1 << i
            self.counts["the weed grew" if self.weed >> i & 1 else "the weed withered"] += 1

    def creatures(self, rnd=None):
        if V.HAS_JELLY:
            self.jelly_turn()
        if V.HAS_SHARK:
            self.shark_turn(0, rnd)
        if V.SHARK2:
            self.shark_turn(1)
        if V.WEED:
            self.sway(rnd)
        if V.FLOW is not None:
            self.tide_turn()
        if V.HERD:
            self.herd_turn()
        self.eel_turn()

    def aim(self):
        """What a spear would hit: the first shark, or eel with its head up,
        straight ahead. The hull and the jellyfish stop it."""
        p = self.pos
        for _ in range(3):
            p += V.STEP[self.facing]
            if GRID[p] or (V.HAS_JELLY and p == self.jpos):
                return None
            if V.SHARK2 and p == self.jpos and self.jwait != DEAD:
                return "second shark"
            if p == self.spos and self.srest != DEAD:
                return "shark"
            if p == EEL and self.eel in (1, 2):
                return "eel"
        return None

    def act(self, k, rnd=None):
        """A push of the stick, U D L R, or W: a tap of fire. rnd: the
        cartridge's random number as it is taken, for the current."""
        ahead = self.pos + V.STEP[self.facing]
        if k == "W" and V.KNIFE and self.spears == 0 and ahead in self.grown() and (
                not V.HERD or self.blockers()[ahead] == V.K_WEED):
            if V.KELP:
                self.jpos ^= 1 << KELP.index(ahead)
            else:
                self.weed ^= 1 << V.spot_of(ahead)
            self.counts["cut weed"] += 1
            self.event = "M_CUT"
            if V.HERD:
                self.noise()            # cutting is noise
            self.spend(CUT[self.skill])
            self.creatures(rnd)
        elif k == "W":
            target = self.aim() if self.spears in (1, 2, 3) else None
            if target:
                if target == "shark":
                    self.srest = DEAD
                elif target == "second shark":
                    self.jwait = DEAD
                else:
                    self.eel = EEL_DEAD
                self.counts["speared the " + target] += 1
                self.spears -= 1
                self.event = "M_HIT"
            else:
                self.event = "M_WAIT"
                self.counts["waits"] += 1
                self.jdir = 0 if V.HERD else self.jdir      # a pause
            self.spend(1)
            self.creatures(rnd)
        elif k in "LR":
            self.facing = (self.facing + (1 if k == "R" else 3)) % 4
            self.event = None
        else:
            t = self.pos + V.STEP[self.facing if k == "U" else self.facing ^ 2]
            if GRID[t]:
                self.event = "M_BUMP"
                self.counts["bumps"] += 1
                if V.HERD:
                    self.noise()
            elif t in self.grown():
                kelp = not V.HERD or self.blockers()[t] == V.K_WEED
                self.event = "M_TANGLE" if kelp else "M_AWAKE"
                self.counts["tangled in weed" if kelp else "bumped a sea lion"] += 1
                if V.HERD:
                    self.noise()
            elif V.HAS_JELLY and t == self.jpos:
                self.jelly_stings("jelly in the way")
            elif V.SHARK2 and t == self.jpos and self.jwait != DEAD:
                self.shark_bites("swam at the shark", 1)
            elif V.HAS_SHARK and t == self.spos and self.srest != DEAD:
                self.shark_bites("swam at the shark", 0, rnd)
            elif t == EEL and self.eel == 2:
                self.eel = 0
                self.hurt("swam at the eel")
            else:
                self.move(t, rnd)

    def move(self, t, rnd=None):
        t = self.wired(t)
        against = t - self.pos == UPSTREAM and not self.tide & 0x80      # against the current as it flows
        self.counts["against the current"] += against
        self.pos, self.event = t, None
        self.spend(1 + self.got + against)
        if V.HERD:
            self.soft()
        self.creatures(rnd)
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
            elif V.KNIFE:
                self.spears, self.event = 0, "M_KNIFE"
                self.counts["took the knife"] += 1
            else:
                self.spears, self.event = SPEARS[self.skill], "M_HARPOON"
                self.counts["took the harpoon"] += 1
        if V.FINDS:
            for bit, at, said, what in ((1, LAMP, "M_HERLAMP", "found her lamp"),
                                        (2, SLATE, "M_HERSLATE", "found her slate")):
                if self.pos == at and not self.trail & bit:
                    self.trail |= bit
                    self.event = said
                    self.counts[what] += 1
                    return
        if not self.got:
            if self.pos == CHEST:
                self.got, self.event = 1, V.SALVAGE_SAYS
        elif self.pos == START and not self.state:
            self.state = 2

    def push(self, k, rnd=None):
        if k == "W" and self.msg == "M_CLIMB" and not self.state:
            self.state = 3              # up, without the salvage: no turn is taken
            self.counts["climbed out"] += 1
        else:
            self.act(k, rnd)
        self.look()

    def where(self):
        """The squares of what can be seen, in views.look()'s order."""
        hold = bool(self.pos & 128)
        return [self.jpos if V.HAS_JELLY or (V.SHARK2 and self.jwait != DEAD) else
                SLATE if V.FINDS and hold and not self.trail & 2 else None,
                None if self.srest == DEAD or not V.HAS_SHARK else self.spos,
                None if self.eel == EEL_DEAD else EEL,
                (None if self.trail & 1 else LAMP) if V.FINDS and not hold else None if self.got else CHEST,
                HARPOON if self.spears == LYING else None, START,
                LADDER_U if hold else LADDER_D]

    def look(self):
        self.swum.add(self.pos)
        self.left |= self.pos != START
        eel = 0 if self.eel == EEL_DEAD else self.eel
        blocks = self.blockers() if V.KELP else self.grown()
        *view, seen = V.look(self.pos, self.facing, self.where(), eel, self.lamp, blocks)
        self.seen = view
        jelly, shark, hole, chest, harpoon, hatch, ladder = seen
        self.red = 0
        if self.state == 1:
            self.msg, self.red = "M_OUT", 1
        elif self.state == 2:
            self.msg = ("M_END0", "M_END1", "M_END1", "M_END2")[self.trail] if V.FINDS else "M_WIN"
        elif self.state == 3:
            self.msg = "M_UPSAFE" if V.DOORS else "M_KEPT"
        else:
            self.red = int(((V.HAS_JELLY or V.SHARK2) and jelly == 1) or shark == 1 or (hole == 1 and eel == 2))
            event = self.event
            if event == "M_WAIT" and (jelly or shark or hole):
                event = None            # what is ahead says more
            self.msg = event or (
                SHARK_SAID[0 if shark == 1 else 1] if shark else
                ("M_HOLE", "M_EYES", "M_EEL")[eel] if hole else
                ("M_SLATE" if V.FINDS and self.pos & 128 else
                 ("M_TANGLE" if jelly == 1 else "M_WEED")
                 if V.WEED or (V.KELP and blocks[self.pos + jelly * V.STEP[self.facing]] == V.K_WEED) else
                 ("M_AWAKE" if self.jwait else "M_SLEEPS") if V.HERD else
                 ("M_SHARK" if jelly == 1 else "M_FIN") if V.SHARK2 else
                 ("M_JELLY" if jelly == 1 else "M_MOVES")) if jelly else
                "M_GLINT" if chest else "M_METAL" if harpoon else
                "M_HATCH" if self.got and hatch else
                ("M_UP" if self.pos & 128 else "M_DOWN") if ladder else
                "M_BACK" if self.got else
                V.START_SAYS if self.pos == START else
                "M_CALM" if self.air >= 128 else "M_HALF" if self.air >= AIR_LOW else "M_LOW")
            if self.pos == START and self.left and not self.got and not self.red:
                self.msg = "M_CLIMB"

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


def distances(goal, banned=()):
    """Swims from everywhere to goal, the ladder too, keeping out of banned."""
    far, todo = {goal: 0}, deque([goal])
    while todo:
        q = todo.popleft()
        for p in FROM.get(q, ()):
            if p not in far and p not in banned:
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


def solve(start, banned=()):
    """The fewest pushes that win unhurt, from the dive start. Still water: in
    a current the weed moves by numbers the solver cannot know.
    -> the pushes, the dive."""
    return search(start, lambda m: m.state == 2, homeward, banned)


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


PIECES = ["DropUnit", "Show", "BaseUnit", "KeptUnit", "CellUnit", "ViewUnit", "ObjUnit", "BarUnit", "WordUnit", "Flip",
          "CutUnit", "CBarUnit", "CWordUnit", "CShow", "ChartUnit"]
TIMED = {name: "SL_PAINT" for name in PIECES + ["BarPart", "MapBlink", "MarkXor", "LineUnit"]}
del TIMED["KeptUnit"]           # never run: Kept, in the life's slice, does its work
TIMED["Drift"] = TIMED["Lower"] = "SL_LIFE"     # name: its slice, or the build's name for it
TIMED[NEWVIEW] = RULES
if WRECK:
    TIMED["SwitchWreck"] = 0    # the title chose this wreck, from the first's rules
LOOK_TICKS = 48                 # the second spell of a frame has 52


class Rig:
    climbs = True                   # compare every frame of a climb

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
        self.kept = set()           # this wreck's squares, from the dives you came back from
        self.tick = 0
        self.dives = []
        self.skill = NORMAL
        self.item = 0               # where the title's menu is: the wreck, the level, the picture, the sound
        self.bw = False             # the Colour/B&W switch: in B&W a dark wreck's lamp is out
        self.current = False        # the left difficulty switch at A: the Plenty's current runs
        self.hidden = 0             # frames the bottom line has been black
        self.slow = []              # turns that took long to draw, and where
        self.places = []            # (down, place) of the diver on the ladder, each frame of a climb
        self.cuts = 0
        self.rewired = Counter()    # the last wreck's dives: (wiring, depth)

    def watch(self):
        """Time every piece of work, from its first instruction to its return."""
        m, sym = self.lab.m, self.lab.sym
        step, open_ = m.step, []
        names = {(sym[n], sym.get(sl, sl)): n for n, sl in TIMED.items()}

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
        lines = lab.run.frame(stick=stick, fire=fire, reset=reset, select=select, bw=self.bw, left_a=self.current)
        if lines != 262:
            lab.bad_frames.append((lab.n, lines))
        lab.n += 1
        if V.DOORS and self.z("jdir") == 0xFF:
            self.unwired = self.z("rnd")            # the doorways are wired in the frame after the last of these
        t = self.z("airtick")
        if self.model and not self.model.state and t < self.tick:
            self.model.tick()
        self.tick = t
        c = self.z("climb")
        if self.climbs and 0 < c < V.CLIMB:         # the ship cut open, the diver on the ladder: rows 0-63 and the words
            down = bool(self.z("pos") & 128)
            place = V.climb_place(V.CLIMB - 1 - c, down)
            got = {(x, y) for x, y in self.lab.picture(bank=self.z("front")) if y < 64 or y >= 72}
            want = V.cut_dots(place) | V.message_dots(NAMES.index("M_INTO" if down else "M_ONTO"))
            gone = V.cut_dots(place) | V.message_dots(NAMES.index("M_OUT"))     # the last breath, on the ladder
            self.cuts += 1
            if got != want and not (self.z("state") == 1 and got == gone):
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
        spos, sdir = (m.weed & 255, m.weed >> 8) if V.WEED else (m.spos, m.sdir)   # the weed in the shark's place
        return {"pos": m.pos, "facing": m.facing, "jpos": m.jpos, "jdir": m.jdir & 255, "jwait": m.jwait,
                "spos": spos, "sdir": sdir, "srest": m.srest, "eel": m.eel, "spears": m.spears,
                "state": m.state, "got": m.got, "air": m.air, "desc": 0, "msg": NAMES.index(m.msg) | m.red << 7,
                "skill": m.skill, "lamp": 8 if m.lamp else 0, "wreck": RULES,
                "chart": m.trail if V.FINDS else m.tide}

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
        rnd = self.z("rnd")             # as the turn is taken
        self.frame(**held)
        if playing:
            self.model.push(key, rnd)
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
        """The title has the menu's line in white over what it is set to: a wreck
        or a level in a colour of its own, anything else in yellow.
        The descent shows "fire skips" under a black line. The bottom line is
        black while it is written, and no longer."""
        upper, lower = self.z("zc", 8), self.z("zc", 9)
        want = ((WRECK_COL[self.z("wreck") // 4], LEVEL_COL[self.skill], SET_COL)[min(self.item, 2)]
                if title else SKIPS_COL)
        self.hidden = 0 if lower else self.hidden + 1
        if not (upper == 0x0E if title else upper == 0) or lower not in (want, 0) or self.hidden > 4:
            self.wrong.append((what, "the lines of words", upper, lower, [self.hidden]))
        if title:
            self.blinks.add(upper)

    def title_check(self, what, wreck=WRECK):
        """Compare the title on screen: the diver at the top, legs kicking."""
        legs = 1 if self.z("frame") & 32 else 0
        got = self.lab.picture(bank=self.z("front")) ^ drifting(self.lab)
        self.words(what, title=True)
        want = V.descent_dots(0, legs, self.skill, wreck, self.item)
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
            self.keep(old)
        for _ in range(3):
            self.frame(**how)
        self.title()

    def keep(self, dive):
        """What a dive leaves on this wreck's map. The last wreck's doorways move, so nothing."""
        if dive.state >= 2 and not V.DOORS:
            self.kept = set(dive.swum)

    def title(self):
        """Wait for the title to be up, its lines written, and this test's
        wreck chosen."""
        n = 0
        while self.z("desc") != TITLE or self.z("barpart") or self.z("wreck") != RULES or self.z("item") == ITEM_LOG:
            if self.z("desc") == TITLE and not self.z("barpart") and self.z("wreck") != RULES:
                for _ in range(3):
                    self.frame(stick="R")   # the next wreck: the menu starts on WRECK
            elif self.z("desc") == TITLE and not self.z("barpart") and self.z("item") == ITEM_LOG:
                for _ in range(3):
                    self.frame(stick="D")   # after a dive the menu is on its log: round to WRECK
            self.frame()
            n += 1
            if n > 300:
                raise SystemExit("no title")
        self.frame()
        self.frame()
        self.item = self.z("item")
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
        while self.item != 1:           # down the menu to LEVEL
            for _ in range(3):
                self.frame(stick="D")
            for _ in range(9):
                self.frame()
            self.item = self.z("item")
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
        self.dive()
        return n

    def dive(self):
        """The descent is over: the model starts, and the weed grows, this frame."""
        # A descent cut short at its very end is over before fire is let go: the doorways are wired already.
        rnd = self.unwired if V.DOORS and self.z("jdir") != 0xFF else self.z("rnd")
        self.model = Dive(self.skill, not self.bw, self.current, rnd, self.kept)
        if V.DOORS:
            self.rewired[self.model.jdir >> 3, self.model.depth] += 1
        self.tick = self.z("airtick")
        self.frame()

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
                want = V.descent_dots(d, wreck=WRECK, item=self.item)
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
        self.dive()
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
    """The next push towards a square: unless told, the salvage, or home with
    it. Round the weed if there is a way, or else through it: fire cuts it with
    the knife, or waits for the current."""
    if goal is None:
        goal = START if model.got else CHEST
    if model.pos == goal:
        return "W"
    weed = model.grown()
    far = distances(goal, weed)
    if model.pos not in far:
        far = distances(goal)
    t = min((model.pos + s for s in V.STEP if not GRID[model.pos + s] and V.lands(model.pos + s) in far),
            key=lambda q: far[V.lands(q)])
    d = V.STEP.index(t - model.pos)
    if t in weed and d == model.facing:
        return "W"
    turn = (d - model.facing) % 4
    return "U" if turn == 0 else "D" if turn == 2 else "R" if turn == 1 else "L"


def drive(rig, way, what, charts=0):
    """Drive the cartridge along a solver's pushes, comparing after each."""
    for n, k in enumerate(way):
        rig.redraws.append(rig.push(k))
        rig.check(f"{what} push {n} {k}")
        if charts and n % charts == charts - 1 and not rig.model.state:     # fire after the end starts again
            rig.chart(f"after {what} push {n}", linger=n % 37)


def hunt(rig, q, prey, pushes, armed):
    """Go after a creature, waiting in its path now and then, armed or not."""
    rig.restart()
    for n in range(pushes):
        m = rig.model
        if m.state:
            rig.restart(fire=True)
            continue
        at = m.jpos if prey in ("jelly", "second shark") else EEL if prey == "eel" else m.spos
        if ((prey == "shark" and m.srest == DEAD) or (prey == "eel" and m.eel == EEL_DEAD)
                or (prey == "second shark" and m.jwait == DEAD)):
            rig.restart()
            continue
        near = distances(at).get(m.pos, 99) <= (3 if "shark" in prey else 1)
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
        if ((m.pos == m.jpos and (V.HAS_JELLY or (V.SHARK2 and m.jwait != DEAD)))
                or (m.pos == m.spos and m.srest != DEAD)):
            rig.wrong.append((f"hunting the {prey}, push {n}", "sharing a square with a creature", 0, 0, []))


def armed(rig, results):
    """Fetch the harpoon, spear the shark, spear the eel if there is one, and
    go home. Or in a wreck with a spare tank, fetch it and go home."""
    if V.TANK:
        return tanked(rig, results)
    if V.KNIFE:
        return knifed(rig, results)
    rig.restart()
    legs, m = [], rig.model
    spears = SPEARS[rig.skill]
    second = V.SHARK2                   # a second shark to spear, and the eel if a spear is left for it
    eel = EEL and spears > 1 + second
    for name, want, left in (
            ("the harpoon", lambda s: s.spears == SPEARS[s.skill], lambda s: distances(HARPOON)[s.pos]),
            ("the shark speared", lambda s: s.srest == DEAD, lambda s: 0),
            *((("the second shark speared", lambda s: s.jwait == DEAD, lambda s: 0),) if second else ()),
            *((("the eel speared", lambda s: s.eel == EEL_DEAD, lambda s: 0),) if eel else ()),
            ("home", lambda s: s.state == 2, homeward)):
        path, m = search(m, want, left)
        if path is None:
            results.append((False, f"{LEVELS[rig.skill]}: no unhurt way to {name}"))
            return
        legs.append(path)
    for n, path in enumerate(legs):
        drive(rig, path, f"{LEVELS[rig.skill]}, armed leg {n}", charts=9)
    c = rig.model.counts
    spare = spears - 1 - second - eel
    results.append((rig.z("state") == 2 and rig.z("srest") == DEAD and (rig.z("eel") == EEL_DEAD or not eel)
                    and (rig.z("jwait") == DEAD or not second) and rig.z("spears") == spare
                    and c["speared the shark"] == 1 and c["speared the second shark"] == second
                    and c["speared the eel"] == eel,
                    f"{LEVELS[rig.skill]}: armed, it spears the shark" + (" and the second shark" if second else "")
                    + (" and the eel" if eel else "")
                    + f" and gets home, in {sum(map(len, legs))} pushes, with {spare} spears left"))


def tanked(rig, results):
    rig.restart()
    legs, m = [], rig.model
    for name, want, left in (                   # the salvage first: the tank never fills past full
            ("the salvage", lambda s: s.got, lambda s: 0),
            ("the tank", lambda s: s.spears == 0, lambda s: distances(HARPOON)[s.pos]),
            ("home", lambda s: s.state == 2, homeward)):
        path, m = search(m, want, left)
        if path is None:
            results.append((False, f"{LEVELS[rig.skill]}: no unhurt way to {name}"))
            return
        legs.append(path)
    before = None
    for n, path in enumerate(legs):
        drive(rig, path, f"{LEVELS[rig.skill]}, tank leg {n}", charts=9)
        before = rig.z("air") if before is None else before
    c = rig.model.counts
    results.append((rig.z("state") == 2 and rig.z("spears") == 0 and c["took the tank"] == 1,
                    f"{LEVELS[rig.skill]}: it takes the salvage, then the spare tank ({V.TANK_AIR[rig.skill]} air), and gets home, "
                    f"in {sum(map(len, legs))} pushes, with {rig.z('air')} air left"))


def knifed(rig, results):
    """Fetch the knife, then the salvage and home, cutting what weed is in the
    way. Still water: the weed is as it grew."""
    rig.restart()
    legs, m = [], rig.model
    if V.KELP:
        standing = sum(m.jpos >> i & 1 for i in range(len(KELP)))
        grown = f"{standing} of the {len(KELP)} squares of kelp standing"
    else:
        grown = f"{len(m.grown())} of the 16 squares of weed grown"
    for name, want, left in (
            ("the knife", lambda s: s.spears == 0, lambda s: distances(HARPOON)[s.pos]),
            ("home", lambda s: s.state == 2, homeward)):
        path, m = search(m, want, left)
        if path is None:
            results.append((False, f"{LEVELS[rig.skill]}: no unhurt way to {name}"))
            return
        legs.append(path)
    for n, path in enumerate(legs):
        drive(rig, path, f"{LEVELS[rig.skill]}, knife leg {n}", charts=9)
    c = rig.model.counts
    results.append((rig.z("state") == 2 and rig.z("spears") == 0 and c["took the knife"] == 1,
                    f"{LEVELS[rig.skill]}: with {grown}, it takes the knife and "
                    f"gets home in {sum(map(len, legs))} pushes, cutting {c['cut weed']}{' kelp' if V.KELP else ''} ({CUT[rig.skill]} air "
                    f"each), with {rig.z('air')} air left"))


def trailed(rig, results):
    """The whole of Calder's trail: the knife, her lamp, a square of kelp cut
    on the way, her slate, then her tank and home, to the fullest of the
    three endings."""
    rig.restart()
    legs, m = [], rig.model
    for name, want, left in (
            ("the knife", lambda s: s.spears == 0, lambda s: distances(HARPOON)[s.pos]),
            ("her lamp", lambda s: s.trail & 1, lambda s: distances(LAMP)[s.pos]),
            ("a cut", lambda s: s.counts["cut weed"], lambda s: 0),
            ("her slate", lambda s: s.trail & 2, lambda s: distances(SLATE)[s.pos]),
            ("home", lambda s: s.state == 2, homeward)):
        path, m = search(m, want, left)
        if path is None:
            results.append((False, f"{LEVELS[rig.skill]}: no unhurt way to {name}"))
            return
        legs.append(path)
    for n, path in enumerate(legs):
        drive(rig, path, f"{LEVELS[rig.skill]}, trail leg {n}", charts=9)
    results.append((rig.z("state") == 2 and rig.z("chart") == 3 and rig.z("msg") & 127 == NAMES.index("M_END2"),
                    f"{LEVELS[rig.skill]}: it follows Calder's whole trail, her lamp, her slate and her tank, "
                    f"cutting kelp {rig.model.counts['cut weed']} time{'' if rig.model.counts['cut weed'] == 1 else 's'}, "
                    f"home in {sum(map(len, legs))} pushes to the fullest ending, with {rig.z('air')} air left"))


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
            if V.KELP:                  # the kelp, none or all, and the one that roams
                pairs = [(k, s) for k in (0, (1 << len(KELP)) - 1) for s in ahead]
            elif V.WEED:                # the weed in the shark's place: none, or all of it
                pairs = [(0, w) for w in (0, 0xFF)]
            else:
                pairs = [(j, s) for j in ahead for s in ahead]
            for (jpos, spos), got, eel, lamp in itertools.product(pairs, (0, 1), (0, 2, EEL_DEAD),
                                                                   (8, 0) if V.DARK else (8,)):
                for name, value in (("pos", pos), ("facing", facing), ("jpos", jpos), ("spos", spos),
                                    ("sdir", spos if V.WEED else 0), ("jdir", 0),
                                    ("srest", 0), ("jwait", 0), ("chart", 0),
                                    ("got", got), ("eel", eel), ("spears", LYING), ("state", 0),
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
    results.append((still and legs == {0, 1} and rig.blinks == {0x0E},
                    "the title waits for fire, with the cartridge's RAM scrambled, the diver's legs kick and "
                    "the menu's line is white"))

    # on WRECK, right and left choose the wreck: the title is drawn again for
    # it, and kept on screen meanwhile
    shown, before = [], len(rig.wrong)
    for k in "RL":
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
        shown.append(rig.z("wreck") // 4)
        rig.title_check(f"the title after {k}", shown[-1])
    results.append((shown == [(WRECK + 1) % len(V.WRECKS), WRECK] and len(rig.wrong) == before,
                    f"right and left at the title choose the wreck, and the title names it: {shown}"))

    # down the menu to LEVEL: there the stick and SELECT set the level, and only that
    chosen, before = True, len(rig.wrong)
    for _ in range(3):
        rig.frame(stick="D")
    for _ in range(9):
        rig.frame()
    rig.item = 1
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
                    "at the title, on LEVEL, the stick and SELECT set the level, shown under it, and RESET keeps it"))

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
    way, end = solve(rig.model)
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
    bare, _ = solve(rig.model, banned={HARPOON})
    if V.KNIFE:                         # the weed as it grew may need cutting
        if V.KELP:
            what = f"{sum(rig.model.jpos >> i & 1 for i in range(len(KELP)))} squares of kelp"
        else:
            what = f"{len(rig.model.grown())} squares of weed"
        results.append((True, f"and this dive, with {what}, "
                        + (f"can be won leaving the knife where it lies, in {len(bare)}" if bare else
                           "needs the knife")))
    else:
        results.append((bare is not None, f"and it can be won leaving the {'tank' if V.TANK else 'harpoon'} "
                        f"where it lies, in {len(bare or '')}"))

    armed(rig, results)
    if V.FINDS:
        trailed(rig, results)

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

    # swim at a sea lion on purpose: the random swim does not always meet one
    if V.HERD:
        rig.restart()
        for n in range(120):
            m = rig.model
            if m.state or m.counts["bumped a sea lion"]:
                break
            lions = [z for z, what in m.blockers().items() if what != V.K_WEED]
            far = distances(m.pos, m.grown())
            lion, by = min(((z, z - s) for z in lions for s in V.STEP if z - s in far),
                           key=lambda zb: far[zb[1]])
            if m.pos == by:
                turn = (V.STEP.index(lion - by) - m.facing) % 4
                k = "U" if turn == 0 else "R" if turn == 1 else "L"
            else:
                k = route(m, by)
            rig.redraws.append(rig.push(k))
            rig.check(f"at a sea lion, push {n} {k}")

    # weed: in still water it stays as it grew, but for what is cut. In the
    # current it grows and withers, never onto you
    if V.WEED:
        still = sum((d.counts for d in rig.dives), Counter()) + rig.model.counts
        before = len(rig.wrong)
        rig.current = True
        rig.restart()
        for n in range(500):
            if rig.model.state:
                rig.restart(fire=True)
                continue
            k = route(rig.model) if q.random() < 0.6 else q.choice("UUUULRDWW")
            rig.redraws.append(rig.push(k))
            rig.check(f"current swim push {n} {k}")
            if rig.model.pos in rig.model.grown():
                rig.wrong.append((f"current swim push {n}", "weed grew onto the diver", 0, 0, []))
        rig.current = False
        moved = sum((d.counts for d in rig.dives), Counter()) + rig.model.counts
        rig.begin()
        results.append((not still["the weed grew"] and not still["the weed withered"] and moved["the weed grew"]
                        and moved["the weed withered"] and len(rig.wrong) == before,
                        f"in still water the weed stays as it grew; in the current, over 500 pushes, it grew "
                        f"{moved['the weed grew']} times and withered {moved['the weed withered']}, never onto you"))
        sown = Counter()
        for level in (EASY, NORMAL, HARD):
            for r in range(1, 256):
                sown[level] += bin(Dive(level, rnd=r).weed).count("1")
        results.append((sown[EASY] < sown[NORMAL] < sown[HARD],
                        "a dive starts with weed on " + ", ".join(f"{sown[lv] / 255:.1f} squares at {LEVELS[lv]}"
                                                                  for lv in (EASY, NORMAL, HARD))
                        + " of 16, on average over every random start"))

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
                                ("eel", 150, True), ("shark", 350, True), ("second shark", 250, False),
                                ("second shark", 250, True)):
        if {"eel": EEL, "jelly": V.HAS_JELLY, "shark": V.HAS_SHARK, "second shark": V.SHARK2}[prey]:
            hunt(rig, q, prey, pushes, spear)

    # the easy and the hard dive: won, armed, and the creatures met
    for level in (EASY, HARD):
        rig.begin()
        rig.choose(level)
        rig.restart()
        way, end = solve(rig.model)
        bare, _ = solve(rig.model, banned={HARPOON})
        drive(rig, way or "", f"{LEVELS[level]} solver", charts=9)
        results.append((way is not None and (bare is not None or V.KNIFE) and rig.z("state") == 2
                        and not rig.model.hurts,
                        f"{LEVELS[level]}: won unhurt in {len(way or '')} pushes with {end.air if end else 0} air "
                        f"to spare, and " + (f"in {len(bare)} leaving the {'tank' if V.TANK else 'knife' if V.KNIFE else 'harpoon'}" if bare
                           else "not without it")
                        + f"; at a push a second, time takes {len(way or '') * 60 // rig.model.air_time[level]} more"))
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
        results.append((gaps == {rig.model.air_time[level]} and rig.z("air") == AIR_FULL - 4,
                        f"{LEVELS[level]}: left alone, the air goes 1 every {sorted(gaps)} frames"))
        for prey, pushes, spear in (("jelly", 60, False), ("eel", 80, True), ("shark", 150, False),
                                    ("shark", 150, True), ("second shark", 120, True)):
            if {"eel": EEL, "jelly": V.HAS_JELLY, "shark": V.HAS_SHARK, "second shark": V.SHARK2}[prey]:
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
    for _ in range((AIR_FULL + 1) * rig.model.air_time[rig.skill] + 90):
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
    if V.TANK or V.KNIFE:
        wanted = [k for k in wanted if "speared" not in k and "harpoon" not in k]
        wanted += ["took the tank"] if V.TANK else ["took the knife", "cut weed", "tangled in weed"]
        wanted += ["the weed grew", "the weed withered"] if V.WEED else []
    if not EEL:
        wanted = [k for k in wanted if "eel" not in k]
    if not V.HAS_JELLY:
        wanted = [k for k in wanted if "jelly" not in k]
    if not V.HAS_SHARK:
        wanted = [k for k in wanted if "shark" not in k]
    if V.SHARK2:
        wanted += ["the second shark saw you", "speared the second shark"]
    if V.FLOW is not None:
        wanted += ["lulls", "against the current"]
    if V.HERD:
        wanted += ["woke them", "the herd settled", "bumped a sea lion"]
    if V.FINDS:
        wanted += ["led elsewhere", "found her lamp", "found her slate"]

    def named(k):                       # the Dulcie May's shark is a sea lion; kelp is weed
        k = k.replace("weed", "kelp") if V.KELP else k
        return k.replace("the shark", "the sea lion") if V.HERD else k
    results.append((all(c[k] for k in wanted), f"over {len(rig.dives)} dives: "
                    + ", ".join(f"{named(k)} {c[k]}" for k in wanted)))

    if V.DOORS:
        depths = sorted({d for _, d in rig.rewired})
        results.append((len({w for w, _ in rig.rewired}) == V.WIRINGS and depths == list(V.DEPTHS),
                        f"over {sum(rig.rewired.values())} dives her doorways were wired "
                        f"{len({w for w, _ in rig.rewired})} ways of {V.WIRINGS}, and she lay at {depths} m"))

    r = sorted(n for n in rig.redraws if n is not None)
    results.append((r[-1] <= 18, f"a turn is drawn in {r[0]} to {r[-1]} frames, half within {r[len(r) // 2]} "
                    f"(a frame is a sixtieth of a second)" + (f"; slow: {rig.slow[:5]}" if rig.slow else "")))

    sym, rom = rig.lab.sym, rig.lab.rom
    table = sym["SL_PAINT"] * 2048 + sym["UnitTime"] - 0xF000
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
