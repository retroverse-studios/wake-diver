"""Draw the dive's pictures at build time and pack them for the cartridge.

    python3 tools/views.py OUTDIR [--sheet SHEET.png]

The view is 96 dots by 64 rows. It is made of twelve columns, 8 dots wide,
and each column depends on very little: how far off the wall ahead is, and
whether the side at its own depth is open. So every look of every column is
drawn here once (42 strips of 64 bytes), and the cartridge picks twelve of
them for each step. Creatures and treasure are laid over the strips with a
mask. The bottom 16 rows are the air bar and one line of words.

Also drawn here: the map screens, one for each deck, as they are before
anywhere has been swum, the descent from the boat, and the ship cut open with
the diver on the ladder, for a climb.

Writes views.bin and over.bin (2 slices each), hud.bin (5 and part of the next), charts.bin (3, two
charts to a slice), drop.bin, cut.bin and each wreck's map_NAME.bin, its two
decks' maps (1 slice each), coretab_NAME.inc (the maze and the rules' numbers) and
painttab.inc (the drawing's tables). The test imports this module and compares
the cartridge's pictures with scene(), bar_dots(), message_dots(), the map's
and the descent's, dot for dot.
"""
import itertools
import os
import re
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "kit", "tools"))
from make_font import G as FONT  # noqa: E402

SLICE = 2048

# ------------------------------------------------------------------ the maze
# Two decks, 16 squares by 8 each, one above the other in a grid of 256: the
# main deck in rows 0 to 7 and the hold in rows 8 to 15, with hull between, so
# nothing passes from one to the other but by the ladder. A square on the main
# deck and the one under it in the hold differ by 128, bit 7 of the square.
#
# '#' hull, '.' water, S the hatch (start, facing north), J a jellyfish, H the
# harpoon, E the eel's hole, o water a shark can swim, L a shark's lair (it
# starts in the first), $ the salvage, which lies in shark water. D the ladder
# down and U, under it, the ladder up: to swim onto either is to climb it, to
# the other.
#
# w is a square weed can grow on (the Plenty's): water until it grows. Z a
# sea lion asleep and k kelp (the Dulcie May's; the last wreck has kelp too).
# x a doorway that leads elsewhere on its deck (the last wreck's), in a
# corridor that runs east and west. C and N, Calder's lamp and slate.
#
# A wreck may lack the eel, the jellyfish or the shark. build() checks what the
# rules need of each: a longer way round the jellyfish's shaft, the eel (if
# any) on every way to the salvage, and shark water that holds its lairs, goes
# round in a ring, and keeps clear of the start, the jellyfish, the eel and the
# ladder. Weed must keep off the things, out of the first view, and off a way
# to what lies aboard, and no one square of it may cut anything off.
# tests/test_dive.py shows each can be won unhurt.
NORTH, EAST, SOUTH, WEST = range(4)
STEP = [-16, 1, 16, -1]
DECKS = ("MAIN DECK", "THE HOLD")
WRECKS = [
    {"name": "kittiwake", "title": "KITTIWAKE", "dark": False, "depth": 30, "tank": False, "sea": "CORAL SEA", "start_dir": NORTH, "jelly_dir": SOUTH,
     "lair_dirs": [EAST, WEST],     # which way the shark faces in each lair
     "lair_split": 11,              # bitten above this row it goes to the second lair, else the first
     "maze": [
         # the main deck
         "################",
         "#H.......#.....#",
         "###.###..#.###.#",
         "#...###.##.#...#",
         "#.###...##.#.#.#",
         "#.....J...#..#D#",
         "#S#####.....####",
         "################",
         # the hold
         "################",
         "#Loooooo#......#",
         "#o##o##o#.####.#",
         "#o$#o##oE......#",
         "#o##o##o#.##.#.#",
         "#oooooLo#....#U#",
         "#########.##...#",
         "################",
     ]},
    # The Wick is dark. Your lamp lights your square and the next; past them
    # you see only the hunter, by the light it carries. The Colour/B&W switch
    # puts the lamp out, and then the hunter cannot see you, nor you anything.
    # The shark's water is the hunter's, and its lens is the salvage.
    {"name": "wick", "title": "WICK", "dark": True, "depth": 60, "tank": True, "sea": "NORTH ATLANTIC", "start_dir": NORTH, "jelly_dir": SOUTH,
     "lair_dirs": [WEST, SOUTH], "lair_split": 11,
     "maze": [
         # the main deck
         "################",
         "#.....#.......H#",
         "#.###.#..###.###",
         "#...#.##.###...#",
         "#.#.#.##...###.#",
         "#D#..#...J.....#",
         "####.....#####S#",
         "################",
         # the hold
         "################",
         "#.......#oooooL#",
         "#.#####.#o##o#o#",
         "#.#...#..o##o$o#",
         "#.#.#.#.#o#L##o#",
         "#U..#...#oooooo#",
         "#..#######.....#",
         "################",
     ]},
    # The Plenty is the weed wreck. Weed grows on the w squares, a random set
    # of them each dive, and with the current (the left difficulty switch at
    # A) it grows and withers as you go. A knife lies aboard to cut it. It
    # has one eel, and no shark or jellyfish. Its salvage is the ship's bell.
    {"name": "plenty", "title": "PLENTY", "dark": False, "depth": 40, "tank": False, "knife": True, "bell": True,
     "sea": "MEDITERRANEAN", "start_dir": NORTH, "jelly_dir": NORTH, "lair_dirs": [], "lair_split": 0,
     "maze": [
         # the main deck
         "################",
         "#.w...#.w...#H.#",
         "#.##w##.###.##.#",
         "#.....w....w...#",
         "#.##w###.##.##.#",
         "#.w.....w......#",
         "#D##########S###",
         "################",
         # the hold
         "################",
         "#..w...w...#E.$#",
         "#.###.###.##.###",
         "#...#..w.......#",
         "###w#.###.##.#w#",
         "#.....w..w..w#.#",
         "#U##########...#",
         "################",
     ]},
    # The Evensong sings: a current runs through her one way, and while it
    # flows her song covers every creature's sound. In its lulls you hear
    # them again. A shark keeps her main deck, and her hold is dark, with the
    # Wick's hunter in it: the lamp matters there. An eel, and the harpoon.
    {"name": "evensong", "title": "EVENSONG", "dark": "hold", "depth": 55, "tank": False,
     "sea": "INDIAN OCEAN", "start_dir": NORTH, "jelly_dir": NORTH, "flow": WEST,
     "start_says": "M_SINGS",
     # the sharks, in lairs() order: the main deck's two lairs, then the hold's.
     # The hold's hunter is the first shark of the rules, the main deck's the second
     "lair_dirs": [EAST, WEST, EAST, NORTH], "lair_split": 11, "lair_split2": 3,
     "maze": [
         # the main deck
         "################",
         "#H..#.Looooo#..#",
         "#.#...o#..#o#.##",
         "#.#.#.o#.##o...#",
         "#...#.oooooL#.##",
         "###.#.#..#....D#",
         "#......S...#..##",
         "################",
         # the hold
         "################",
         "#Looooooo#.....#",
         "#o##o###o#.###.#",
         "#o$#o###oE...#.#",
         "#o##o###o#.#.#.#",
         "#ooooooLo#.#..U#",
         "#########..#####",
         "################",
     ]},
    # The Dulcie May: sea lions sleep in her (Z), and noise near one wakes
    # them all. One of them, asleep on the first lair L, then roams its water
    # as a shark does, barging into you, until they settle again. Kelp (k)
    # stands in her and stays put, and a knife lies aboard to cut it: cutting
    # is noise too. An eel, on the way to the salvage.
    {"name": "dulcie", "title": "DULCIE MAY", "dark": False, "depth": 25, "tank": False, "knife": True,
     "sea": "GALAPAGOS", "start_dir": NORTH, "jelly_dir": NORTH, "start_says": "M_HUSH",
     "lair_dirs": [EAST, WEST], "lair_split": 12,
     "maze": [
         # the main deck
         "################",
         "#...k...#.....H#",
         "#.##.##.#.####.#",
         "#.........##...#",
         "#.###Z##.##.##.#",
         "#D.....k.......#",
         "##########S#####",
         "################",
         # the hold
         "################",
         "#.....#Looooooo#",
         "#.###.#o######o#",
         "#.#.Z##o######o#",
         "#......oooooLoo#",
         "#U###.#.##E#####",
         "#....Z...#$#####",
         "################",
     ]},
    # The last mark, on no list. Her doorways x lead elsewhere on their deck,
    # wired afresh each dive, and the view never shows it. Her hold is dark,
    # with the Wick's hunter in it; kelp k on her main deck, and a knife.
    # Calder's trail: her lamp C, her slate N, and her tank, the salvage. Her
    # depth is chosen as you go down.
    {"name": "noname", "title": "NO NAME", "dark": "hold", "depth": "?", "depths": (50, 60, 70, 80),
     "tank": False, "knife": True, "sea": "SOUTHERN OCEAN", "start_dir": NORTH, "jelly_dir": NORTH,
     "start_says": "M_CALDER", "salvage_says": "M_HERTANK",
     "lair_dirs": [SOUTH, NORTH], "lair_split": 11,
     "maze": [
         # the main deck
         "################",
         "#H..x..#....x..#",
         "#.###.##.##.##.#",
         "#...k..x.......#",
         "###.##.##.##.#.#",
         "#D..x...C.k....#",
         "#######S########",
         "################",
         # the hold
         "################",
         "#....x....#oooL#",
         "#.##.###.##o##o#",
         "#.N...#...Eo$#o#",
         "#.#.#.#.#.#o##o#",
         "#U..x.....#Looo#",
         "################",
         "################",
     ]},
]


def use(n):
    """Make wreck n the one the functions below describe."""
    global WRECK, MAZE, START_DIR, JELLY_DIR, LAIR_DIRS, LAIR_SPLIT, DARK, DEPTH, TANK, KNIFE, BELL, WEED
    global HAS_JELLY, HAS_SHARK, SHARK2, FLOW, LAIR_SPLIT2, START_SAYS, HERD, KELP, DOORS, FINDS, DEPTHS
    global SALVAGE_SAYS
    w = WRECKS[n]
    TANK = w["tank"]            # what lies aboard at H: a spare tank, a knife, or the harpoon
    KNIFE = w.get("knife", False)
    BELL = w.get("bell", False)         # the salvage: the bell, or the chest
    WEED = any("w" in row for row in w["maze"])
    HERD = any("Z" in row for row in w["maze"])         # sea lions asleep, and kelp
    KELP = any("k" in row for row in w["maze"])
    DOORS = [y * 16 + x for y, row in enumerate(w["maze"]) for x, ch in enumerate(row) if ch == "x"]
    FINDS = any("C" in row for row in w["maze"])        # Calder's trail
    DEPTHS = w.get("depths")                            # a depth chosen each dive, from these
    SALVAGE_SAYS = w.get("salvage_says", "M_GOT")
    HAS_JELLY = any("J" in row for row in w["maze"])
    HAS_SHARK = any("L" in row for row in w["maze"])
    SHARK2 = sum(row.count("L") for row in w["maze"]) == 4     # a second shark, in the jellyfish's place
    WRECK, MAZE, START_DIR, JELLY_DIR = n, w["maze"], w["start_dir"], w["jelly_dir"]
    LAIR_DIRS, LAIR_SPLIT, DEPTH = w["lair_dirs"], w["lair_split"], w["depth"]
    LAIR_SPLIT2 = w.get("lair_split2", 0)
    DARK = {False: 0, True: 1, "hold": 2}[w["dark"]]    # 2: the hold only
    FLOW = w.get("flow")                # the way the current runs, if one does
    START_SAYS = w.get("start_says", "M_HUNTS" if DARK else "M_FIND")


def dark_at(pos):
    """Is square pos where the lamp is all the light there is?"""
    return DARK == 1 or (DARK == 2 and bool(pos & 128))


# Frames for each 1 of air that time takes, by level, at 30 metres. Deeper, a
# breath holds more air: at d metres the water presses (d + 10) / 10 times as
# hard as at the surface, so the tank lasts 40 / (d + 10) as long as at 30.
AIR_TIME_30 = (150, 150, 100)


TANK_AIR = (128, 112, 96)        # what the spare tank gives, by level


def air_time(depth=None):
    """Frames for each 1 of air, by level. depth: where the wreck lies, if
    not always at DEPTH (DEPTHS)."""
    depth = DEPTH if depth is None else depth
    return tuple(round(t * 40 / (depth + 10)) for t in AIR_TIME_30)


def deck_name(deck):
    """The map's words: the deck and the wreck's depth."""
    return f"{DECKS[deck]}. {DEPTH} M"


use(int(os.environ.get("WRECK", "0")))
SHARK_WATER = "oL$"


def find(ch):
    for y, row in enumerate(MAZE):
        if ch in row:
            return y * 16 + row.index(ch)
    if ch in "EJ":
        return 0                # no eel or jellyfish: square 0 is hull, and nobody is ever there
    raise ValueError(ch)


def cells():
    """One byte a cell, 16 cells a row: 1 is hull."""
    return [1 if ch == "#" else 0 for row in MAZE for ch in row]


def blocks():
    """The squares that kelp or a sea lion can fill: 1 for each."""
    out = set(kelp()) | set(sleepers())
    return [1 if p in out else 0 for p in range(256)]


def sea():
    """The same, for the shark: 0 where it can swim. The salvage is in its
    water when it lies beside it."""
    flat = "".join(MAZE)
    return [0 if ch in "oL" or (ch == "$" and any(flat[p + d] in "oL" for d in STEP)) else 1
            for p, ch in enumerate(flat)]


def weed_spots():
    """The squares weed grows on, by their spot: (square ^ square >> 4) & 15,
    the column and the row together, which src/dive.inc works out to find a
    square's spot. 0 where no square has that spot."""
    out = [0] * 16
    for p in (y * 16 + x for y, row in enumerate(MAZE) for x, ch in enumerate(row) if ch == "w"):
        if out[(p ^ p >> 4) & 15]:
            raise SystemExit(f"the maze: two weed squares have spot {(p ^ p >> 4) & 15}")
        out[(p ^ p >> 4) & 15] = p
    return out


def kelp():
    """The kelp, in the order of its bits."""
    return [y * 16 + x for y, row in enumerate(MAZE) for x, ch in enumerate(row) if ch == "k"]


def sleepers():
    """Where the sea lions sleep: the Z squares, and the first lair, where the
    one that roams sleeps while the herd does."""
    if not HERD:
        return []
    return [y * 16 + x for y, row in enumerate(MAZE) for x, ch in enumerate(row) if ch == "Z"] + lairs()[:1]


def hush():
    """The squares where noise wakes them: two squares or less, across and
    down, from a sleeper on the same deck."""
    near = set()
    for z in sleepers():
        for p in range(256):
            if p >> 7 == z >> 7 and abs(p % 16 - z % 16) + abs((p & 127) // 16 - (z & 127) // 16) <= 2:
                near.add(p)
    return near


def spot_of(p):
    return (p ^ p >> 4) & 15


def sharks():
    """Each shark's two lairs, the way it faces in each, and its split: the
    first is the rules' shark (spos), the second the one in the jellyfish's
    place (jpos). Bitten above the split, a shark goes to its second lair."""
    found = lairs()
    if not found:
        return []
    if len(found) == 2:
        return [(found, LAIR_DIRS, LAIR_SPLIT)]
    return [(found[2:], LAIR_DIRS[2:], LAIR_SPLIT), (found[:2], LAIR_DIRS[:2], LAIR_SPLIT2)]


def lairs():
    return [y * 16 + x for y, row in enumerate(MAZE) for x, ch in enumerate(row) if ch == "L"]


def shaft():
    """The jellyfish's run: the water straight above and below it."""
    grid, out = cells(), {find("J")}
    for step in (-16, 16):
        p = find("J") + step
        while not grid[p]:
            out.add(p)
            p += step
    return out


def ladders():
    """The ladder's two squares: down from the main deck, and up from the hold."""
    return find("D"), find("U")


def lands(q):
    """Where a swim onto square q ends: up or down the ladder, or there."""
    return q ^ 128 if q in ladders() else q


def moves(p):
    """The squares one swim from p can end on."""
    grid = cells()
    return [lands(p + s) for s in STEP if not grid[p + s]]


def distance(a, b, banned=()):
    """Swims from cell a to cell b, keeping out of the banned cells."""
    seen, todo = {a: 0}, deque([a])
    while todo:
        p = todo.popleft()
        for q in moves(p):
            if q not in seen and q not in banned:
                seen[q] = seen[p] + 1
                todo.append(q)
    return seen.get(b)


# The last wreck's doorways. Swimming onto one puts you on the one it is
# wired to, facing as you were, so the corridor seems to go on. Each dive
# chooses one of WIRINGS ways to wire them: on the main deck every doorway
# leads somewhere else, in the hold they may or may not. Every wiring must
# let the dive be won (wired_ok).
WIRINGS = 8


def wired(q, wire):
    """Where a swim onto square q ends, with the doorways wired as wire has it."""
    return lands(wire.get(q, q)) if wire else lands(q)


def reached(a, wire, banned=()):
    """Everywhere swims from a reach, through the doorways as wired."""
    grid, seen, todo = cells(), {a}, [a]
    while todo:
        p = todo.pop()
        for s in STEP:
            if grid[p + s]:
                continue
            q = wired(p + s, wire)
            if q not in seen and q not in banned:
                seen.add(q)
                todo.append(q)
    return seen


def wired_ok(wire):
    """Can the dive be won with the doorways wired so? The knife without
    cutting, then everything with it; the eel on every way to the tank; and
    from anywhere you can get to, the way back to the hatch."""
    start, chest, eel, knife = (find(c) for c in "S$EH")
    things = {chest, knife, ladders()[0], find("C"), find("N")}
    if knife not in reached(start, wire, set(kelp()) | {eel}) or chest in reached(start, wire, {eel}):
        return False
    swum = reached(start, wire)
    return things <= swum and all(start in reached(p, wire) for p in swum)


def wirings():
    """The ways the doorways can be wired: each a dict, doorway to doorway."""
    if not DOORS:
        return []
    main, hold = [p for p in DOORS if not p & 128], [p for p in DOORS if p & 128]
    out = []
    for m in itertools.permutations(main):
        if any(a == b for a, b in zip(main, m)):
            continue
        for h in itertools.permutations(hold):
            wire = dict(zip(main + hold, m + h))
            if wired_ok(wire):
                out.append(wire)
    if len(out) < WIRINGS:
        raise SystemExit(f"the maze: only {len(out)} ways to wire the doorways let the dive be won")
    return [out[i * len(out) // WIRINGS] for i in range(WIRINGS)]


# ------------------------------------------------------------------ geometry
HALF_W = [48, 32, 16, 8, 4]     # half widths of the five frames, nearest first
HALF_H = [32, 21, 11, 5, 3]     # and half heights
COL_DEPTH = [0, 0, 1, 1, 2, 3, 3, 2, 1, 1, 0, 0]
WALL_SHADE = [9, 6, 4, 3]       # lit dots in 16
FRONT_SHADE = [6, 5, 3, 2]
OPEN_SHADE = [4, 3, 2, 1]
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def variants(c):
    d = COL_DEPTH[c]
    return d + 2 + (2 if d == 3 else 0)


COL_FIRST = [sum(variants(i) for i in range(c)) for c in range(12)]
STRIPS = sum(variants(c) for c in range(12))


def variant_of(c, front, open_left, open_right):
    """Which look column c has. front is 0 to 3, or 4 for open water."""
    d = COL_DEPTH[c]
    if front < d:
        return front
    opened = (open_left if c < 6 else open_right) >> d & 1
    return d + opened + (2 if d == 3 and front == 4 else 0)


def ellipse(x, y, cx, cy, rx, ry):
    return ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2


def floor_dot(x, y):
    """Silt on the deck, with a dotted seam at each square's edge."""
    for k in (1, 2, 3):
        if y == 31 + HALF_H[k]:
            return x % 3 == 0
    return y > 38 and (x * 7 + y * 13) % 23 == 0


def ceiling_dot(x, y):
    for k in (1, 2):
        if y == 32 - HALF_H[k]:
            return x % 5 == 2
    return False


def dot(c, v, x, y):
    """Is dot (x, y) of column c lit in variant v?"""
    d = COL_DEPTH[c]
    left = c < 6
    mx = x if left else 95 - x          # distance in from the screen's edge
    shaded = lambda s: BAYER[y % 4][x % 4] < s
    outside = lambda top, bot: floor_dot(x, y) if y > bot else ceiling_dot(x, y)

    if v < d:                            # the wall ahead, at the far side of square v
        h = HALF_H[v + 1]
        top, bot = 32 - h, 31 + h
        if y < top or y > bot:
            return outside(top, bot)
        if y in (top, bot):
            return True
        if v < 2:                        # a round hatch in the middle of near walls
            r = ellipse(x, y, 48, 32, 7 - 2 * v, 10 - 3 * v)
            if r <= 1:
                return r > 0.55
        if (y - top) % max(4, h // 3) == 0:
            return False                 # plank seams
        return shaded(FRONT_SHADE[v])

    opened = (v - d) & 1
    dark = d == 3 and v - d >= 2
    far_x = 48 - HALF_W[d + 1]           # where this square ends, from the edge
    near_x = 48 - HALF_W[d]

    if d == 3 and mx >= far_x:           # inside the last frame
        h = HALF_H[4]
        top, bot = 32 - h, 31 + h
        if dark:
            return False
        if y < top or y > bot:
            return outside(top, bot)
        return y in (top, bot) or shaded(FRONT_SHADE[3])

    if opened:                           # a side passage: its facing wall, set back
        h = HALF_H[d + 1]
        top, bot = 32 - h, 31 + h
        if mx == near_x and 32 - HALF_H[d] <= y <= 31 + HALF_H[d]:
            return True                  # the near corner
        if mx == far_x - 1 and top <= y <= bot:
            return True
        if y < top or y > bot:
            return outside(top, bot)
        return y in (top, bot) or shaded(OPEN_SHADE[d])

    t = (mx + 0.5 - near_x) / (far_x - near_x)
    h = round(HALF_H[d] + (HALF_H[d + 1] - HALF_H[d]) * t)
    top, bot = 32 - h, 31 + h
    if y < top or y > bot:
        return outside(top, bot)
    if y in (top, bot) or mx == far_x - 1:
        return True                      # the edges, and a rib at the far end
    if mx == far_x - 2:
        return False
    if left and d == 0:                  # a porthole
        r = ellipse(x, y, 7, 28, 5, 8)
        if r <= 1.35:
            return 0.55 < r <= 1
    if not left and d == 0 and mx in (10, 11) and y % 9 == 4:
        return mx == 10                  # rivets
    if not left and d == 0 and mx in (9, 12) and y % 9 == 4:
        return False
    if not left and d == 1:              # a hanging strand of weed
        wx = 74 + [0, 1, 1, 2, 1, 1, 0, -1, -1, 0][y % 10]
        if y < 34:
            if x in (wx, wx + 1) or (y % 6 == 2 and x == wx + 2) or (y % 6 == 3 and x == wx + 3):
                return True
            if x in (wx - 1, wx + 2):
                return False
    return shaded(WALL_SHADE[d])


def strip(c, v):
    """64 bytes, bottom row first: the order the kernel counts."""
    out = []
    for y in range(63, -1, -1):
        b = 0
        for i in range(8):
            if dot(c, v, c * 8 + i, y):
                b |= 0x80 >> i
        out.append(b)
    return out


# ------------------------------------------------------------------ overlays
def art(text):
    rows = text.strip("\n").split("\n")
    w = max(map(len, rows))
    return [r.ljust(w, ".") for r in rows]


JELLY = [
    art("""
..........########..........
.......##############.......
.....###..############......
....##..###################.
...##..#####################
..##..######################
..#..###....######....######
.###.###....######....######
.###.###....######....######
.###########################
.###########################
..##.###.###.###.###.###.##.
...#..#...#...#...#...#..#..
...#..#...#..#....#...#..#..
..#...#...#..#.....#..#...#.
..#..#.....#.#.....#...#..#.
.#...#.....#..#...#....#..#.
.#....#...#...#...#...#....#
......#...#..#.....#..#.....
.....#.....#.#.....#.......#
.....#.....#..#...#........#
....#.........#...#.........
....#............#..........
"""),
    art("""
.....####.....
...########...
..##.#######..
.##..########.
.#..##..##..##
.##.##..##..##
.#############
..#.##.##.##..
..#..#..#..#..
.#...#..#...#.
.#..#....#..#.
....#....#....
...#......#...
"""),
    art("""
..###..
.#####.
##.#.##
#######
.#.#.#.
.#.#.#.
#..#..#
"""),
]
SHARK = [               # head on
    art("""
.............##.............
.............##.............
............####............
............####............
...........######...........
.......##############.......
.....##################.....
...######################...
..####..############..####..
.#####..############..#####.
.##########################.
############################
#####..................#####
####.#.#.#.#.##.#.#.#.#.####
###......................###
####.#.#.#.#.##.#.#.#.#.####
.##########################.
...######################...
......################......
..##.....##########.....##..
.###........####........###.
##........................##
"""),
    art("""
......##......
......##......
.....####.....
...########...
..##########..
.##.######.##.
##############
##.#.#..#.#.##
##..........##
.##.#.##.#.##.
..##########..
"""),
    art("""
...#...
..###..
.#####.
##.#.##
#.....#
.#####.
"""),
]
EEL_QUIET = [           # its hole in the deck
    art("""
.....############.....
..###............###..
.##................##.
##..................##
.##................##.
..###............###..
.....############.....
"""),
    art("""
...######...
.##......##.
##........##
..########..
"""),
    art("""
.####.
#....#
.####.
"""),
]
EEL_EYES = [
    art("""
.....############.....
..###............###..
.##...###....###...##.
##....#.#....#.#....##
.##...###....###...##.
..###............###..
.....############.....
"""),
    art("""
...######...
.##.#..#.##.
##..#..#..##
..########..
"""),
    art("""
.####.
#.##.#
.####.
"""),
]
EEL_OUT = [
    art("""
......#########.......
....#############.....
...####..##########...
...####..###########..
...#################..
...########...........
....####...#.#.#.#....
....###...............
....####..#.#.#.#.....
.....############.....
......##########......
.........#######......
..........######......
...........######.....
...........######.....
..........######......
.........######.......
........######........
.......######.........
.......######.........
.......######.........
........######........
.........######.......
.....############.....
..###..########..###..
.##....########....##.
##.....########.....##
.##....########....##.
..###..########..###..
.....############.....
"""),
    art("""
..#####.....
.##.######..
.##########.
.####.......
..##.#.#.#..
..########..
.....####...
......###...
.....###....
....###.....
....###.....
...######...
.##.####.##.
##..####..##
..########..
"""),
    art("""
.###..
##.##.
####..
..##..
.##...
..##..
######
.####.
"""),
]
HARPOON = [             # a speargun lying on the deck
    art("""
.........................#..
##........................##
############################
##.#####################..##
...####..##..............#..
..####....##................
..###.......................
"""),
    art("""
............#.
##############
.####.##....#.
.##...........
"""),
    art("""
#######
.##..#.
.#.....
"""),
]
CHEST = [
    art("""
.....##################.....
...##..................##...
..#...##############.....#..
.##########################.
############################
##.......##########.......##
##.......##......##.......##
###########..##..###########
###########..##..###########
##.......##......##.......##
##.......##########.......##
##........................##
##..##..##..##..##..##....##
############################
.##......................##.
"""),
    art("""
..##########..
.#..........#.
##############
##############
#....####....#
#....#..#....#
#....####....#
##############
"""),
    art("""
.######.
########
#..##..#
#..##..#
########
"""),
]
HATCH = [               # a ladder up, and the way home
    art("""
##..........##
##..........##
##############
##..........##
##..........##
##..........##
##..........##
##############
##..........##
##..........##
##..........##
##..........##
##############
##..........##
##..........##
##..........##
##..........##
##############
##..........##
##..........##
##..........##
##..........##
##############
##..........##
##..........##
##..........##
##..........##
##############
##..........##
##..........##
##..........##
##..........##
"""),
    art("""
#......#
########
#......#
#......#
#......#
########
#......#
#......#
#......#
########
#......#
#......#
#......#
########
#......#
#......#
#......#
"""),
    art("""
#....#
######
#....#
#....#
######
#....#
#....#
######
#....#
"""),
]
DOWN = [                # a ladder down, its rails standing out of a dark opening in the deck. 'o' is dark
    art("""
.....##............##.....
.....##............##.....
.....################.....
.....##............##.....
.....##............##.....
.....################.....
.....##............##.....
..######################..
.##oo##oooooooooooo##oo##.
##ooo################ooo##
##ooo##oooooooooooo##ooo##
.##oo##oooooooooooo##oo##.
..######################..
"""),
    art("""
...##....##...
...########...
...##....##...
.############.
##o##oooo##o##
##o########o##
.############.
"""),
    art("""
..#..#..
..####..
.######.
#o#oo#o#
.######.
"""),
]
TANK_ART = [            # a spare air tank standing on the deck, its valve on top
    art("""
....####....
....#..#....
....####....
.....##.....
...######...
.##########.
.#.########.
.#.########.
.#.########.
.#.########.
.##########.
.#........#.
.##########.
.#.########.
.#.########.
.#.########.
.#.########.
.#.########.
.##########.
..########..
"""),
    art("""
..##..
..##..
.####.
######
#.####
#.####
######
#.####
#.####
.####.
"""),
    art("""
.##.
.##.
####
#.##
####
.##.
"""),
]
ANGLER = [              # the Wick's hunter, head on: a light on a stalk over a mouth full of teeth
    art("""
............###.............
...........#####............
............###.............
.............#..............
..............#.............
..............#.............
........############........
......################......
.....###..########..###.....
....####..########..####....
...######################...
..#.#.#.#.#.#.#.#.#.#.#.#...
.##......................##.
.#.#.#.#.#.#.#.#.#.#.#.#.#..
..######################....
....##################......
......##############........
"""),
    art("""
......##......
.....####.....
......#.......
.......#......
...########...
..##.####.##..
.############.
.#.#.#.#.#.#..
.#..........#.
..#.#.#.#.#.#.
...########...
"""),
    art("""
...#...
..###..
...#...
.#####.
##.#.##
#.#.#.#
.#####.
"""),
]
WEED_ART = [           # a clump of weed grown up from the deck, filling the way
    art("""
.....##..........##.........
....##..........##.....##...
...##....##.....##....##....
...##...##.......##...##....
....##..##.......##....##...
....##...##.....##.....##...
...##....##.....##....##....
..##....##.......##...##....
..##....##.......##....##...
...##...##..##...##....##...
...##....##.##..##....##....
....##...##..##.##...##.....
....##..##...##..##..##.....
...##...##..##...##...##....
...##....##.##....##..##....
..##.....##..##...##...##...
..##....##...##..##....##...
...##...##..##...##...##....
...##....##.##....##..##....
....##...##..##...##.##.....
....##..##...##..##..##.....
.....##.##..##...##.##......
.....##..##.##..##..##......
......##.##..##.##.##.......
......##..##.##.##.##.......
.......##.##.####.##........
.......#######.#####........
......###############.......
....###################.....
..########################..
"""),
    art("""
..##.....##...
..#.....##..#.
.##..#..#..##.
.#..##..##.#..
.##..#...#.##.
..#..##.##..#.
.##...#..#.##.
.#...##..##.#.
.##..#...#..#.
..#..##.##.##.
..##..#.#..#..
...#.##.##.#..
...##.#.#.##..
....#######...
..##########..
.############.
"""),
    art("""
.#..#..
#..#.#.
.#.#..#
#..#.#.
.#.#.#.
..###..
.#####.
#######
"""),
]
KNIFE_ART = [          # a diver's knife lying on the deck, the blade to the right
    art("""
..................####......
..####...#.############.....
.######.##################..
.######.###################.
.######.##################..
..####...#..................
"""),
    art("""
.....######.
####.#######
####.#####..
"""),
    art("""
##.###
##.##.
"""),
]
BELL_ART = [           # the ship's bell, standing on the deck
    art("""
.......####.......
.......#..#.......
......######......
.....########.....
....##########....
....###.######....
....###.######....
....###.######....
...####.#######...
...####.#######...
...####.#######...
..#####.########..
..#####.########..
.######.#########.
##################
##################
.################.
........##........
.......####.......
"""),
    art("""
....##....
...####...
..######..
..#.####..
..#.####..
.##.#####.
.##.#####.
##########
##########
....##....
"""),
    art("""
..#..
.###.
.###.
#####
..#..
"""),
]
SLEEPS_ART = [          # a sea lion asleep on the deck, its head on its flippers
    art("""
....#######.................
..###########...............
.##.######.###########......
.#######################....
################.#########..
.#########################..
..##########################
...####..##########..######.
....##....########....###...
"""),
    art("""
..#####.......
.##.######....
.############.
##############
.###..#####.##
"""),
    art("""
.##....
#######
.#####.
"""),
]
WAKES_ART = [           # a sea lion awake, its head up and its whiskers out
    art("""
..........########..........
........############........
.......###..####..###.......
.......###..####..###.......
.......##############.......
........######..####........
....#...###.####.###...#....
.....#...##########...#.....
......#....######....#......
..........########..........
.........##########.........
........############........
.......##############.......
......################......
.....##################.....
....###.############.###....
...###..############..###...
..###...############...###..
.###....############....###.
........############........
.......##############.......
......################......
"""),
    art("""
.....####.....
....#.##.#....
....######....
..#..####..#..
.....####.....
....######....
...########...
..##.####.##..
.##..####..##.
....######....
...########...
"""),
    art("""
..##..
.####.
..##..
.####.
######
.####.
"""),
]
LAMP_ART = [            # Calder's lamp, lying on the deck, switched off, its lens to the right
    art("""
.................#######
.###############.#.....#
#...............##.....#
#.##.##.........##.....#
#...............##.....#
.###############.#.....#
.................#######
"""),
    art("""
.........###
.#######.#.#
#.#.....##.#
.#######.###
"""),
    art("""
####.#
####.#
"""),
]
SLATE_ART = [           # Calder's slate, standing on the deck, written on
    art("""
.....####.....
.....#..#.....
.############.
#............#
#.####.###...#
#............#
#.###.#####..#
#............#
#.#####.##...#
#............#
#.###.####...#
#............#
.############.
"""),
    art("""
...##...
.######.
#......#
#.##.#.#
#......#
#.###..#
.######.
"""),
    art("""
####
#.##
##.#
####
"""),
]
# The overlays, by kind: the jellyfish, the shark, the eel's hole quiet, with
# eyes in it and with the eel out of it, the chest, the harpoon, the ladder up
# (the hatch is one), the ladder down, the Wick's hunter, the spare tank, and
# the Plenty's weed, knife and bell, the Dulcie May's sea lions asleep and awake,
# and Calder's lamp and slate.
PICTURES = [JELLY, SHARK, EEL_QUIET, EEL_EYES, EEL_OUT, CHEST, HARPOON, HATCH, DOWN, ANGLER, TANK_ART,
            WEED_ART, KNIFE_ART, BELL_ART, SLEEPS_ART, WAKES_ART, LAMP_ART, SLATE_ART]
(JELLYFISH, K_SHARK, K_HOLE, K_EYES, K_OUT, K_CHEST, K_HARPOON, K_HATCH, K_DOWN, K_ANGLER, K_TANK,
 K_WEED, K_KNIFE, K_BELL, K_SLEEPS, K_WAKES, K_LAMP, K_SLATE) = range(18)
# For each size: the row the picture's top goes on. The jellyfish and the shark
# float. The rest stand on the deck, whose rows at the three sizes are these.
DECK = [48, 41, 37]


def top_of(kind, dist):
    if kind == JELLYFISH:
        return [15, 25, 28][dist - 1]
    if kind == K_SHARK:
        return [21, 27, 29][dist - 1]
    if kind == K_ANGLER:
        return [14, 24, 28][dist - 1]
    return DECK[dist - 1] - len(PICTURES[kind][dist - 1])


KINDS = len(PICTURES)


def overlay(kind, dist):
    """kind as in PICTURES; dist 1 to 3 squares.
    -> first column, columns, top row, rows, and per column (mask, image)."""
    pic = PICTURES[kind][dist - 1]
    top = top_of(kind, dist)
    w, h = len(pic[0]), len(pic)
    x0 = 48 - w // 2
    lit, hole = set(), set()
    for j, row in enumerate(pic):
        on = [i for i, ch in enumerate(row) if ch == "#"]
        if on:
            lit.update((x0 + i, top + j) for i in on)
            if kind in (K_HATCH, K_DOWN):   # what is behind a ladder shows between its rungs
                hole.update((x0 + i + k, top + j) for i in on for k in (-1, 0, 1))
                hole.update((x0 + i, top + j) for i, ch in enumerate(row) if ch == "o")
            else:
                hole.update((x0 + i, top + j) for i in range(on[0] - 1, on[-1] + 2))
    c0 = min(x for x, _ in hole) // 8
    c1 = max(x for x, _ in hole) // 8
    cols = []
    for c in range(c0, c1 + 1):
        mask, img = [], []
        for y in range(top + h - 1, top - 1, -1):
            m = sum(0x80 >> i for i in range(8) if (c * 8 + i, y) not in hole)
            p = sum(0x80 >> i for i in range(8) if (c * 8 + i, y) in lit)
            mask.append(m)
            img.append(p)
        cols.append((mask, img))
    assert h <= 32, "an overlay column is one unit of at most 32 rows"
    assert c1 - c0 < 4, f"overlay {kind} at {dist} is over 4 columns wide"
    return c0, c1 - c0 + 1, top, h, cols


# ------------------------------------------------------------------ words
MESSAGES = [
    ("M_CALM", "LISTEN. MOVE SLOWLY."),
    ("M_GLINT", "SOMETHING GLINTS"),
    ("M_MOVES", "SOMETHING MOVES"),
    ("M_JELLY", "JELLYFISH. FIRE WAITS"),
    ("M_STUNG", "STUNG. AIR LOST."),
    ("M_GOT", "SALVAGE. IT IS HEAVY."),
    ("M_BUMP", "THE HULL HOLDS."),
    ("M_BACK", "BACK TO THE HATCH"),
    ("M_OUT", "NO AIR. PRESS FIRE"),
    ("M_WIN", "ABOARD! PRESS FIRE"),
    ("M_WAIT", "YOU HOLD STILL."),
    ("M_HATCH", "THE HATCH IS AHEAD"),
    ("M_FIND", "FIND THE SALVAGE"),
    ("M_SHARK", "SHARK! GET CLEAR"),
    ("M_FIN", "A SHARK IS NEAR"),
    ("M_BITE", "BITTEN. AIR LOST."),
    ("M_HOLE", "A HOLE IN THE DECK"),
    ("M_EYES", "EYES IN THE HOLE"),
    ("M_EEL", "THE EEL IS OUT"),
    ("M_METAL", "METAL ON THE DECK"),
    ("M_HARPOON", "YOU HAVE A HARPOON"),
    ("M_HIT", "THE SPEAR STRIKES"),
    ("M_DOWN", "A LADDER DOWN"),
    ("M_UP", "A LADDER UP"),
    ("M_INTO", "DOWN INTO THE HOLD"),
    ("M_ONTO", "UP TO THE MAIN DECK"),
    ("M_JAWS", "JAWS! GET CLEAR"),
    ("M_LURE", "A LIGHT IN THE DARK"),
    ("M_LAMP", "LAMP ON. IT CAN SEE."),
    ("M_DARK", "LAMP OUT. UNSEEN."),
    ("M_TANK", "SPARE TANK. MORE AIR."),     # the Wick's M_HARPOON
    ("M_HUNTS", "IT HUNTS BY YOUR LIGHT"),   # the Wick's M_FIND
    # in place of M_CALM as the tank empties
    ("M_LOW", "AIR LOW. HURRY."),
    ("M_HALF", "HALF YOUR AIR IS GONE"),      # M_LOW's next: src/dive.inc counts on it
    # the Plenty's: its knife, and its weed close by, further off, and cut
    ("M_KNIFE", "A KNIFE. FIRE CUTS WEED"),
    ("M_TANGLE", "WEED BLOCKS THE WAY"),
    ("M_WEED", "WEED AHEAD"),
    ("M_CUT", "YOU CUT THROUGH"),
    ("M_SINGS", "SHE SINGS. LOOK."),          # the Evensong's M_FIND
    # the Dulcie May's: her start, the herd asleep and up, the one that roams
    # near and far, waking them, its barge, and their settling again
    ("M_HUSH", "HUSH. THEY SLEEP."),
    ("M_SLEEPS", "A SEA LION SLEEPS"),
    ("M_AWAKE", "THE SEA LIONS ARE UP"),
    ("M_LION", "SEA LION! GET CLEAR"),
    ("M_COMES", "A SEA LION COMES"),
    ("M_WOKE", "YOU WOKE THEM!"),
    ("M_BARGE", "BARGED! WHICH WAY?"),
    ("M_SETTLE", "THEY SETTLE AGAIN"),
    # the last wreck's: her start, how deep she lies this dive (in order),
    # Calder's lamp found, her slate seen and found, her tank, and the three
    # endings, by how much of the trail you found (in order)
    ("M_CALDER", "CALDER CAME THIS WAY"),
    ("M_AT50", "SHE LIES AT 50 M"),
    ("M_AT60", "SHE LIES AT 60 M"),
    ("M_AT70", "SHE LIES AT 70 M"),
    ("M_AT80", "SHE LIES AT 80 M"),
    ("M_HERLAMP", "HER LAMP POINTS DOWN"),
    ("M_SLATE", "A SLATE ON THE DECK"),
    ("M_HERSLATE", "SLATE: THE DOORS LIE"),
    ("M_HERTANK", "HER TANK. EMPTY. SHUT."),
    ("M_END0", "ABOARD. NO SIGN OF HER"),
    ("M_END1", "ABOARD. SHE WENT ON."),
    ("M_END2", "SHE MEANT TO GO ON."),
    # back at the hatch without the salvage, and up: the map of the last wreck is never kept
    ("M_CLIMB", "FIRE: CLIMB OUT"),
    ("M_KEPT", "MAP KEPT. PRESS FIRE"),
    ("M_UPSAFE", "BACK UP. PRESS FIRE"),
    # the title's bottom line: the level, in the order of the levels, and what
    # takes its place on the way down. The spaces keep the word in the middle.
    ("M_EASY", "  EASY >"),
    ("M_NORMAL", "< NORMAL >"),
    ("M_HARD", "< HARD  "),
    ("M_SKIPS", "FIRE SKIPS"),
    # the wrecks, in the order of WRECKS: the title's lower line while its
    # menu is on WRECK
    *((f"M_W_{w['name'].upper()}", "< " + w["title"] + " >") for w in WRECKS),
    # the title's upper line: its menu, in the order of the variable item.
    # { and } are arrows, up and down. Then what the last two are set to
    ("M_WRECK", "{ WRECK }"),
    ("M_LEVEL", "{ LEVEL }"),
    ("M_PICTURE", "{ PICTURE }"),
    ("M_SOUND", "{ SOUND }"),
    ("M_HOW", "{ HOW TO PLAY }"),
    ("M_LOG", "{ YOUR DIVE LOG }"),
    ("M_SHIMMER", "< SOLID >"),
    ("M_STEADY", "< SCANLINES >"),
    ("M_ON", "< ON >"),
    ("M_OFF", "< OFF >"),
    ("M_SHOW", "FIRE: SHOW ME"),              # for how to play, and the log
]


NAMES = [name for name, _ in MESSAGES]


# At 3 dots wide the kit's M and W look like H, so these are 5 wide. All words
# here are drawn at build time, so each letter can take just the room it needs.
WIDE = {
    "M": ["#...#", "##.##", "#.#.#", "#...#", "#...#"],
    "W": ["#...#", "#...#", "#.#.#", "##.##", "#...#"],
    "{": ["..#..", ".###.", "#.#.#", "..#..", "..#.."],
    "}": ["..#..", "..#..", "#.#.#", ".###.", "..#.."],
}


def glyph(ch):
    return WIDE[ch] if ch in WIDE else FONT[ch]


def dots_wide(s):
    return sum(len(glyph(ch)[0]) + 1 for ch in s) - 1


def text_dots(s, x, y):
    out = set()
    for ch in s:
        rows = glyph(ch)
        for j, row in enumerate(rows):
            out.update((x + i, y + j) for i, p in enumerate(row) if p == "#")
        x += len(rows[0]) + 1
    return out


def pack(dots, c, top, bottom):
    """Column c of rows top to bottom, bottom row first."""
    return [sum(0x80 >> i for i in range(8) if (c * 8 + i, y) in dots) for y in range(bottom, top - 1, -1)]


def message_dots(n, y=73):
    """Message n on the bottom line, or with y=65 on the line above it."""
    s = MESSAGES[n][1]
    if dots_wide(s) > 96:
        raise SystemExit(f"too long for a line: {s}")
    return text_dots(s, (96 - dots_wide(s)) // 2, y)


SPEARS = 3
SPEAR = [".#.", "###", ".#.", ".#.", ".#."]


def spear_dots(n):
    """The spears left, at the right of the bar."""
    return {(82 + 5 * k + i, 65 + j) for k in range(n) for j, row in enumerate(SPEAR)
            for i, ch in enumerate(row) if ch == "#"}


AIR_FULL = 255


def bar_dots(air, spears=0):
    """The air bar and the spears, rows 64 to 71: air 0 to 255, spears 0 to 3."""
    n = air >> 2
    out = text_dots("AIR", 0, 65)
    for i in range(64):
        if i < n and i % 4 != 3:
            out.update((16 + i, y) for y in range(65, 70))
        out.add((16 + i, 69))
    return out | spear_dots(spears)


# ------------------------------------------------------------------ a whole view
def unlit(c, front, reach):
    """Is column c dark, the lamp lighting reach squares? What a column shows
    lies at its own depth, or at the wall ahead if that is nearer."""
    return min(front, COL_DEPTH[c]) >= reach


def scene(front, open_left, open_right, objects=(), reach=4):
    """The dots of the top 64 rows. objects: (kind, dist), far ones first.
    reach: squares the lamp lights, 4 for all of them."""
    dots = set()
    for c in range(12):
        if unlit(c, front, reach):
            continue
        v = variant_of(c, front, open_left, open_right)
        dots.update((x, y) for y in range(64) for x in range(c * 8, c * 8 + 8) if dot(c, v, x, y))
    for kind, dist in objects:
        c0, n, top, h, cols = overlay(kind, dist)
        for j, (mask, img) in enumerate(cols):
            for r in range(h):
                y = top + h - 1 - r
                for i in range(8):
                    x, bit = (c0 + j) * 8 + i, 0x80 >> i
                    if not mask[r] & bit:
                        dots.discard((x, y))
                    if img[r] & bit:
                        dots.add((x, y))
    return dots


# What can be seen, in the order it is wanted when there is not room for all:
# the jellyfish, the shark, the eel, the chest, the harpoon, the hatch, the
# ladder. The ladder is the one on your deck: down from the main deck, up from
# the hold, and looks so.
KIND_OF = [JELLYFISH, K_SHARK, K_HOLE, K_CHEST, K_HARPOON, K_HATCH, K_DOWN]
THINGS = len(KIND_OF)


def reach(lamp=True, pos=0):
    """Squares the lamp lights from square pos: all of them where it is not dark."""
    return 2 if lamp and dark_at(pos) else 0 if dark_at(pos) else 4


def kinds():
    """The overlay of each thing seen, in the order of where (look())."""
    return [K_WEED if WEED or HERD else K_SLATE if FINDS else K_SHARK if SHARK2 else JELLYFISH,
            K_ANGLER if DARK else K_WAKES if HERD else K_SHARK, K_HOLE,
            K_TANK if FINDS else K_BELL if BELL else K_CHEST, K_TANK if TANK else K_KNIFE if KNIFE else K_HARPOON,
            K_HATCH, K_DOWN]


def look(pos, facing, where, eel=0, lamp=True, weed=()):
    """What is seen from square pos. where: the seven things' squares, None for
    not there. eel: 0 quiet, 1 eyes, 2 out. lamp: on, in a dark wreck. weed:
    the squares it has grown on, or a dict of what fills each square and the
    overlay it shows as (the Dulcie May's kelp and sea lions). -> front,
    open_left, open_right, objects,
    the lamp's reach, and each thing's distance. Out of the lamp's reach only
    the hunter is seen. Weed is seen in the jellyfish's place, in the wrecks
    that have weed and no jellyfish: nothing past it, and its square's sides
    shut. Out of sight, three squares off, it is not seen at all."""
    grid = cells()
    ahead, left = STEP[facing], STEP[(facing - 1) & 3]
    front, ol, orr, seen = 4, 0, 0, [0] * THINGS
    p, block = pos, None
    for d in range(4):
        if d:
            for n, at in enumerate(where):
                if p == at:
                    seen[n] = d
        if not grid[p + left]:
            ol |= 1 << d
        if not grid[p - left]:
            orr |= 1 << d
        if grid[p + ahead]:
            front = d
            break
        if p + ahead in weed and d < 3:
            front = seen[0] = d + 1
            block = p + ahead
            break
        p += ahead
    r = reach(lamp, pos)
    seen = [d if n == 1 or d < r else 0 for n, d in enumerate(seen)]
    # the nearest three, then drawn from the far end of that list
    kind = kinds()[:6] + [K_HATCH if pos & 128 else K_DOWN]
    if isinstance(weed, dict) and block is not None:
        kind[0] = weed[block]
    if FINDS and not pos & 128:
        kind[3] = K_LAMP                # on the main deck, the salvage's place is her lamp's
    near = [(kind[n] + (eel if n == 2 else 0), d) for d in (1, 2, 3) for n in range(THINGS) if seen[n] == d][:3]
    return front, ol, orr, near[::-1], r, seen


# ------------------------------------------------------------------ the map
# Each deck has a map of its own. A square of the maze is 6 dots by 5 rows. It
# is drawn when it is swum, with the hull on the sides that have it. These must
# agree with CellXY, CellUnit and MarkXor in src/paint.inc.
MAP_TOP = 12                    # the row a deck's top row of squares starts on
MARKS = [       # you, facing north, east, south, west: a solid wedge in the three rows inside a square.
    [0x30, 0x10, 0x78],     # These dots are turned over. The middle rows leave out $20, the square's own
    [0x60, 0x58, 0x60],     # dot, which is lit already and stays so.
    [0x78, 0x10, 0x30],
    [0x18, 0x58, 0x18],
]


def cell_at(pos):
    row, col = divmod(pos & 127, 16)
    return col * 6 - 3, row * 5 + MAP_TOP


def bits_at(x, y, bits):
    return {(x + i, y) for i in range(8) if bits & (0x80 >> i)}


def walls(pos):
    """A bit for each side with hull: 1 north, 2 east, 4 south, 8 west."""
    grid = cells()
    return sum(1 << i for i, step in enumerate(STEP) if grid[pos + step])


def map_cell(pos):
    x, y = cell_at(pos)
    w = walls(pos)
    out = bits_at(x, y + 2, 0x20)
    if w & 1:
        out |= bits_at(x, y, 0xFC)
    if w & 4:
        out |= bits_at(x, y + 4, 0xFC)
    side = (0x80 if w & 8 else 0) | (0x04 if w & 2 else 0)
    for r in range(5):
        out |= bits_at(x, y + r, side)
    return out


def map_mark(pos, facing):
    x, y = cell_at(pos)
    out = set()
    for r, bits in enumerate(MARKS[facing]):
        out |= bits_at(x, y + 1 + r, bits)
    return out


RUNGS = [0x84, 0xFC, 0x84, 0xFC, 0x84]     # a ladder up, and the hatch
OPENING = [0xFC, 0x84, 0xB4, 0x84, 0xFC]   # a ladder down


def map_base(deck=0):
    """A deck's map before anything is swum: the ship's outline, its ladders,
    the hatch on the main deck, and the deck's name. Rows 0 to 79."""
    out = set()
    top, bottom = MAP_TOP + 1, MAP_TOP + 39
    hull = [(0, top), (86, top), (95, (top + bottom) // 2), (86, bottom), (0, bottom), (0, top)]
    for (x0, y0), (x1, y1) in zip(hull, hull[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0))
        out.update((round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)) for i in range(n + 1))
    marks = [(find("S"), RUNGS), (ladders()[0], OPENING)] if deck == 0 else [(ladders()[1], RUNGS)]
    for at, rows in marks:
        x, y = cell_at(at)
        for r, bits in enumerate(rows):
            out |= bits_at(x, y + r, bits)
    out |= text_dots(deck_name(deck), (96 - dots_wide(deck_name(deck))) // 2, 73)
    return out


# ------------------------------------------------------------------ the descent
# A boat on the surface, a line, a diver paid out down it to the sea bed, and
# the wreck. On the way down the diver and the line live in one byte column,
# rows 24 to 55: a 32-row window of a taller strip, so that moving down is only
# reading it from further on. Then the diver walks off into a break in the
# wreck's hull: each pace is a ready-made picture of the three columns they
# cross, laid on at build time. Lower in src/life.inc must agree with these
# numbers.
TRAVEL = 22                     # rows the diver goes down
DIVER_COL, DIVER_TOP, WINDOW = 2, 24, 32
LINE_X = 19
STRIP_LEN = WINDOW + TRAVEL
DIVER = [
    ["...##...", "..####..", "..####..", "...##...", ".######.", "#.####.#", "...##...", "..####..",
     "..#..#..", ".#....#."],
    ["...##...", "..####..", "..####..", "...##...", "..####..", ".#.##.#.", "...##...", "...##...",
     "..#..#..", "..#..#.."],
]
# Side on, walking to the right, an air tank on the back: a stride, and a step.
WALKER = [
    ["...###..", "..#####.", "..###.#.", "...###..", "######..", "##.##.#.", "...##...", "..####..",
     ".##..##.", ".#....##"],
    ["...###..", "..#####.", "..###.#.", "...###..", "######..", "##.###..", "...##...", "...##...",
     "...##...", "...###.."],
]
WALK_TOP = DIVER_TOP + TRAVEL   # the row of their head on the sea bed
WALK_ROWS = len(WALKER[0])
DOOR_X = 40                     # the break in the hull: past here they are inside
WALK_COLS = (DOOR_X - 8 * DIVER_COL) // 8
PACE = 2                        # dots a pace
WALK_PACES = (DOOR_X - 8 * DIVER_COL) // PACE + 1      # the last shows them gone
WALK_FROM = 2 * TRAVEL + 4      # steps of 4 frames: a row every 2, a rest,
DESC_END = WALK_FROM + 2 * WALK_PACES + 4              # a pace every 2, a rest
SKILLS = ("M_EASY", "M_NORMAL", "M_HARD")


def diver_row(frame, v):
    """The byte of row v of the tall strip: line, then diver, then water."""
    if v < TRAVEL:
        return 0x80 >> (LINE_X - 8 * DIVER_COL) if v % 2 == 0 else 0
    pic = DIVER[frame]
    if v - TRAVEL < len(pic):
        return sum(0x80 >> i for i, ch in enumerate(pic[v - TRAVEL]) if ch == "#")
    return 0


def diver_strip(frame):
    """Bottom row of the strip first, as the kernel counts."""
    return [diver_row(frame, STRIP_LEN - 1 - k) for k in range(STRIP_LEN)]


def segment(x0, y0, x1, y1):
    n = max(abs(x1 - x0), abs(y1 - y0))
    return {(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)) for i in range(n + 1)}


def path(*points):
    out = set()
    for a, b in zip(points, points[1:]):
        out |= segment(*a, *b)
    return out


def big(words, y):
    """Words centred, every dot drawn two by two."""
    left = (96 - 2 * dots_wide(words)) // 2
    return {(left + 2 * x + i, y + 2 * r + j) for x, r in text_dots(words, 0, 0) for i in (0, 1) for j in (0, 1)}


PRESS = (50, 11)                # "press fire", in the sky: on the title only (SkyOff in src/paint.inc)


def press_dots():
    return text_dots("PRESS FIRE", *PRESS)


def sea_scene():
    """All of the title's and the descent's picture that does not move. The
    two lines under it are written as the cartridge runs (LineUnit in
    src/paint.inc): the wreck, and the level or "fire skips"."""
    out = big("WAKE DIVER", 0)
    # the boat, its mast and flag
    for y, (x0, x1) in zip(range(17, 22), [(8, 31), (8, 31), (9, 30), (11, 28), (13, 26)]):
        out.update((x, y) for x in range(x0, x1 + 1))
    out.update((x, 16) for x in range(14, 26))
    out |= segment(19, 12, 19, 15)
    for y, w in ((12, 6), (13, 4)):
        out.update((x, y) for x in range(20, 20 + w))
    # the surface
    for x in range(96):
        if not 6 <= x <= 33:
            out.add((x, 20 + (x // 4) % 2))
    out.add((LINE_X, 22))
    # the wreck, lying a little on its side, with a broken mast, portholes and
    # a doorway in the near end, down on the sand
    out |= path((34, 55), (36, 50), (43, 43), (56, 42), (66, 40), (78, 37), (92, 33), (95, 38), (88, 53),
                (72, 55), (34, 55))
    # the doorway: past its left post they are out of sight
    out |= path((DOOR_X, 55), (DOOR_X, 49), (DOOR_X + 2, 47), (DOOR_X + 5, 47), (DOOR_X + 7, 49),
                (DOOR_X + 7, 55))
    out |= segment(DOOR_X + 1, 49, DOOR_X + 1, 55)
    out |= path((58, 41), (54, 28)) | segment(49, 32, 61, 30) | path((80, 36), (84, 29), (88, 28))
    out |= segment(43, 43, 46, 38) | segment(46, 38, 55, 37) | segment(55, 37, 56, 42)
    for x, y in ((55, 50), (65, 48), (75, 46), (84, 43)):
        out |= {(x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1)}
    # the sea bed, in the band of rows 56 to 63 and its own colour. They walk on it
    for y in range(58, 63):
        out.update((x, y) for x in range(96) if (x * 5 + y * 11) % (13 - (y - 57)) == 0)
    out |= segment(0, 57, 39, 56) | segment(88, 56, 95, 57)
    # the moving column is drawn from the strip
    return {(x, y) for x, y in out
            if not (8 * DIVER_COL <= x < 8 * DIVER_COL + 8 and DIVER_TOP <= y < DIVER_TOP + WINDOW)}


def walk_dots(pace):
    """The columns the diver crosses, at a pace from 0 to WALK_PACES - 1: the
    picture behind, and the diver in front of it, as far as the break."""
    left = 8 * DIVER_COL
    out = {(x, y) for x, y in sea_scene()
           if left <= x < left + 8 * WALK_COLS and WALK_TOP <= y < WALK_TOP + WALK_ROWS}
    for r, row in enumerate(WALKER[pace & 1]):
        out.update((left + PACE * pace + i, WALK_TOP + r) for i, ch in enumerate(row)
                   if ch == "#" and left + PACE * pace + i < DOOR_X)
    return out


def descent_dots(step, legs=None, skill=1, wreck=0, item=0, lower=None):
    """The picture at a step of the descent, 0 to DESC_END. Step 0 is the title,
    where the legs (0 or 1) kick on their own time, "press fire" is in the sky
    and the two lines are the menu: the upper says which of its four it is on
    (item: the wreck, the level, the picture, the sound) and the lower what
    that is set to, the wreck's name, the level 0 to 2, or for the last two
    the message `lower`. On the way down the lower is "fire skips", and the
    upper, still there, is drawn in black. wreck None: neither line."""
    p = min(step >> 1, TRAVEL)
    frame = (1 if step & 4 else 0) if legs is None else legs
    out = sea_scene() | (press_dots() if step == 0 else set())
    for y in range(DIVER_TOP, DIVER_TOP + WINDOW):
        b = diver_row(frame, y - DIVER_TOP + TRAVEL - p)
        out.update((8 * DIVER_COL + i, y) for i in range(8) if b & (0x80 >> i))
    if step >= WALK_FROM:       # off the line, which stays hanging
        out = {(x, y) for x, y in out
               if not (8 * DIVER_COL <= x < 8 * (DIVER_COL + WALK_COLS) and WALK_TOP <= y < WALK_TOP + WALK_ROWS)}
        out |= walk_dots(min((step - WALK_FROM) // 2, WALK_PACES - 1))
    if wreck is None:
        return out
    if step:
        line = "M_SKIPS"
    else:
        line = lower or ("M_W_" + WRECKS[wreck]["name"].upper(), SKILLS[skill], None, None, "M_SHOW", "M_SHOW")[item]
    upper = ("M_WRECK", "M_LEVEL", "M_PICTURE", "M_SOUND", "M_HOW", "M_LOG")[item]
    return out | message_dots(NAMES.index(line)) | message_dots(NAMES.index(upper), 65)


# ------------------------------------------------------------------ the chart
# Calder's chart, shown on the title while fire is held: the world as
# tools/world_chart.py drew it for the web page, 96 dots across, under its
# name, with a mark for each of her six wrecks in the order she marked them.
# A wreck in the cartridge is a square, one still to come a cross. The wreck
# chosen blinks (src/life.inc), and the lines under the chart name it.
CHART_TOP = 10                  # the row under the first zone's (ZoneOf, src/cart_fixed.inc)
CALDER = [("KITTIWAKE", 152, -18), ("WICK", -50, 46), ("PLENTY", 15, 36.5), ("EVENSONG", 62, -24),
          ("DULCIE MAY", -91, -1), ("NO NAME", 128, -57)]      # as on the web page


def world():
    """The chart's rows, # for land, from the web page's script."""
    text = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site", "assets", "chart.js")).read()
    m = re.search(r"north: *(-?[\d.]+), *south: *(-?[\d.]+)", text)
    rows = re.findall(r'"([.#]+)"', text)
    assert len(rows[0]) == 96 and CHART_TOP + len(rows) <= 64
    return rows, float(m.group(1)), float(m.group(2))


def chart_marks():
    """Each of Calder's wrecks: the middle of its mark, kept inside one byte
    column so that the mark can blink with one write a row."""
    rows, north, south = world()
    out = []
    for name, lon, lat in CALDER:
        x = round((lon + 180) / 360 * 96)
        y = CHART_TOP + round((north - lat) / (north - south) * len(rows))
        if (x - 1) % 8 > 5:
            x -= (x - 1) % 8 - 5
        assert (x - 1) // 8 == (x + 1) // 8, name
        out.append((x, y))
    return out


def chart_dots(wreck):
    """The chart with wreck chosen: its whole picture, rows 0 to 79."""
    rows, _, _ = world()
    out = {(x, CHART_TOP + y) for y, row in enumerate(rows) for x, ch in enumerate(row) if ch == "#"}
    out |= text_dots("CALDER'S CHART", (96 - dots_wide("CALDER'S CHART")) // 2, 0)
    for n, (x, y) in enumerate(chart_marks()):
        out -= {(x + i, y + j) for i in range(-2, 3) for j in range(-2, 3)}     # clear water round it
        if n < len(WRECKS):
            out |= {(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)}
        else:
            out |= {(x, y - 1), (x - 1, y), (x, y), (x + 1, y), (x, y + 1)}
    w = WRECKS[wreck]
    for s, y in ((f"{wreck + 1}. {w['title']}. {w['depth']} M", 65), (w["sea"], 73)):
        out |= text_dots(s, (96 - dots_wide(s)) // 2, y)
    return out


def chart_blink(wreck):
    """The chosen wreck's mark: the byte column, its bits and its rows."""
    x, y = chart_marks()[wreck]
    return (x - 1) // 8, 0xE0 >> (x - 1) % 8, (y - 1, y, y + 1)


# ------------------------------------------------------------------ the climb
# Swimming onto the ladder shows the ship cut open from the side: the main
# deck above, the hold below, the ladder through the deck between, and your
# diver climbing it. The diver keeps to one byte column, CUT_COL: each place
# on the way is a ready-made window of 16 rows of it, with the ladder behind
# them, laid on as they move. Climber in src/paint.inc must agree with these.
CUT_COL = 5                     # the diver's column, dots 40 to 47; the rungs cross it
CUT_TOP = 18                    # the diver's top row, standing on the main deck (feet on row 27)
CUT_TRAVEL = 35                 # places, a row apart, down to the hold's floor
CUT_WAIT = 8                    # frames still at each end
CLIMB = CUT_WAIT + CUT_TRAVEL + CUT_WAIT
DECK_ROW = 28                   # the deck between: rows 28 to 31. The hold is below it
RAILS = (38, 39, 48, 49)


def cut_scene():
    """The cutaway, rows 0 to 63, without the diver."""
    out = segment(0, 0, 86, 0) | segment(0, 0, 0, 63) | segment(86, 0, 95, 31) | segment(95, 32, 86, 63)
    out |= segment(0, 63, 86, 63)
    gap = range(34, 54)                 # the hatch the ladder goes through
    for x in range(1, 92):
        if x in gap or x > 86 + (31 - abs(31 - DECK_ROW)) * 9 // 31:
            continue
        out |= {(x, DECK_ROW), (x, DECK_ROW + 3)}
        if x % 2:
            out |= {(x, DECK_ROW + 1)}
        else:
            out |= {(x, DECK_ROW + 2)}
    for x in range(1, 87):              # silt on the hold's floor
        if (x * 7) % 5 == 0:
            out.add((x, 62))
    for x in RAILS:
        out |= segment(x, 14, x, 61)
    for y in range(16, 62, 6):
        out |= segment(RAILS[1] + 1, y, RAILS[2] - 1, y)
    out |= text_dots("MAIN DECK", 4, 5) | text_dots("THE HOLD", 4, 37)
    return out


def cut_diver(place):
    """The diver's dots at a place, 0 on the main deck to CUT_TRAVEL - 1 on the
    hold's floor, legs changing every fourth row."""
    pic, top = DIVER[(place >> 2) & 1], CUT_TOP + place
    return {(8 * CUT_COL + i, top + r) for r, row in enumerate(pic) for i, ch in enumerate(row) if ch == "#"}


def cut_dots(place):
    """The cutaway with the diver at a place: in their rows they hide the ladder."""
    top = CUT_TOP + place
    rows = range(top, top + len(DIVER[0]))
    under = {(x, y) for x, y in cut_scene() if not (8 * CUT_COL <= x < 8 * CUT_COL + 8 and y in rows)}
    return under | cut_diver(place)


def cut_window(place):
    """Rows CUT_TOP + place - 4 to + 11 of the diver's column, bottom first."""
    top = CUT_TOP + place
    return pack(cut_dots(place), CUT_COL, top - 4, top + 11)


def climb_place(step, down):
    """Where the diver is on step 0 to CLIMB - 1 of a climb."""
    p = min(max(step - CUT_WAIT, 0), CUT_TRAVEL - 1)
    return p if down else CUT_TRAVEL - 1 - p


# ------------------------------------------------------------------ output
def padded(data, slices, name):
    if len(data) > slices * SLICE:
        raise SystemExit(f"{name} is {len(data)} bytes, over {slices} slices")
    return bytes(data) + b"\xff" * (slices * SLICE - len(data))


def byte_lines(values, per=16):
    values = list(values)
    return "".join("        .byte " + ",".join(f"${v:02X}" for v in values[i:i + per]) + "\n"
                   for i in range(0, len(values), per))


def checks():
    """What the rules need of the maze. -> the way to the salvage, and round
    the jellyfish or the weed."""
    grid, water = cells(), sea()
    start, jelly, chest, eel, harpoon = (find(c) for c in "SJ$EH")
    out_trip = distance(start, chest)
    if out_trip is None or (HAS_JELLY and distance(start, jelly) is None) or distance(start, harpoon) is None:
        raise SystemExit("the maze: the salvage, the jellyfish or the harpoon cannot be reached")
    round_trip = out_trip
    if HAS_JELLY:
        round_trip = distance(start, chest, shaft())
        if round_trip is None or round_trip <= out_trip:
            raise SystemExit("the maze: there must be a longer way round the jellyfish's shaft")
    if eel and distance(start, chest, {eel}) is not None:
        raise SystemExit("the maze: the eel must be on every way to the salvage")
    if distance(start, harpoon, {eel} | {p for p in range(len(grid)) if not water[p]}) is None:
        raise SystemExit("the maze: the harpoon must lie this side of the eel and the shark")
    down, up = ladders()
    if (len(grid) != 256 or start & 128 or down & 128 or up != down + 128
            or sum(row.count(c) for row in MAZE for c in "DU") != 2):
        raise SystemExit("the maze: two decks of 128 squares, the hatch and the ladder down on the main "
                         "deck, and the ladder up right under it in the hold")
    if {down, up} & ((shaft() if HAS_JELLY else set()) | {eel, start, chest, harpoon}):
        raise SystemExit("the maze: the ladder must keep clear of the jellyfish, the eel and the things")
    if HAS_SHARK:
        swim = {p for p in range(len(grid)) if not water[p]}
        if swim & ((shaft() if HAS_JELLY else set()) | {start, eel, down, up}):
            raise SystemExit("the maze: the shark must keep clear of the start, the jellyfish, the eel and "
                             "the ladder")
        pieces = []
        for (a, b), _, split in sharks():
            if not a // 16 < split <= b // 16:
                raise SystemExit("the maze: a shark's first lair above its split and the second below")
            seen, todo = {a}, [a]
            while todo:
                p = todo.pop()
                for step in STEP:
                    if p + step in swim and p + step not in seen:
                        seen.add(p + step)
                        todo.append(p + step)
            links = sum(1 for p in seen for step in (1, 16) if p + step in seen)
            if b not in seen or links < len(seen):
                raise SystemExit("the maze: each shark's water must hold its lairs and go round in a ring")
            pieces.append(seen)
        if set().union(*pieces) != swim or (len(pieces) == 2 and pieces[0] & pieces[1]):
            raise SystemExit("the maze: each shark has water of its own, and there is no other")
    elif any(c in row for row in MAZE for c in "o"):
        raise SystemExit("the maze: shark water needs two lairs")
    if KELP:
        k, z = set(kelp()), set(sleepers())
        if len(k) > 8 or k & {start, chest, eel, harpoon, down, up} or z & {start, chest, eel, harpoon, down, up}:
            raise SystemExit("the maze: at most 8 kelp, and kelp and sea lions off the things and ladders")
        if HERD and (z - {lairs()[0]}) & {p for p in range(len(grid)) if not water[p]}:
            raise SystemExit("the maze: the sea lions sleep out of the water the one that roams swims")
        if not DOORS and distance(start, harpoon, k | z | {eel}) is None:
            raise SystemExit("the maze: there must be a way to the knife with no kelp or sea lion on it")
        if HERD and (distance(start, chest, z) is None or start in hush()):
            raise SystemExit("the maze: a way to the salvage past no sea lion, and quiet at the start")
    if FINDS:                           # her lamp takes the salvage's place on the main deck, her slate
        lamp, slate = find("C"), find("N")      # the kelp's in the hold
        if lamp & 128 or not slate & 128 or not chest & 128 or any(p & 128 for p in kelp()):
            raise SystemExit("the maze: her lamp and the kelp on the main deck, her slate and tank in the hold")
        if {lamp, slate} & ({start, eel, harpoon, down, up} | set(kelp())) or not water[slate]:
            raise SystemExit("the maze: her lamp and slate off the things, and out of the hunter's water")
    if DOORS:
        for p in DOORS:
            if not (grid[p - 16] and grid[p + 16]) or grid[p - 1] or grid[p + 1]:
                raise SystemExit("the maze: a doorway that leads elsewhere lies in a corridor running east "
                                 "and west")
            if {p - 1, p + 1} & set(DOORS) or not water[p] or p in {start, eel, harpoon, chest, down, up}:
                raise SystemExit("the maze: doorways apart, out of the hunter's water and off the things")
            if FINDS and p in {find("C"), find("N")} | set(kelp()):
                raise SystemExit("the maze: doorways off Calder's things and the kelp")
        if len(DOORS) > 8 or len([p for p in DOORS if not p & 128]) < 2:
            raise SystemExit("the maze: at most 8 doorways, and at least 2 on the main deck")
        wirings()
    if WEED:
        spots = {p for p in weed_spots() if p}
        first, p = set(), start         # the first view is drawn before the weed grows
        while len(first) < 4 and not grid[p + STEP[START_DIR]]:
            p += STEP[START_DIR]
            first.add(p)
        if spots & (first | {start, chest, eel, harpoon, down, up}):
            raise SystemExit("the maze: weed must keep off the things, the ladder and the first view")
        if distance(start, harpoon, spots | {eel}) is None:
            raise SystemExit("the maze: there must be a way to the knife with no weed on it")
        swum = set(distance_all(start))
        for q in spots:
            if set(distance_all(start, {q})) | {q} != swum:
                raise SystemExit(f"the maze: the weed on square {q} would cut the wreck in two")
        round_trip = distance(start, chest, spots)
        if round_trip is not None:
            raise SystemExit("the maze: every way to the salvage should pass weed")
        round_trip = len(spots)
    return out_trip, round_trip


def distance_all(a, banned=()):
    """Swims from a to everywhere it reaches, keeping out of the banned cells."""
    seen, todo = {a: 0}, deque([a])
    while todo:
        p = todo.popleft()
        for q in moves(p):
            if q not in seen and q not in banned:
                seen[q] = seen[p] + 1
                todo.append(q)
    return seen


def overlays():
    """The overlays packed into slices. -> the bytes, and a row of tables each."""
    over, table = [], []
    for kind in range(KINDS):
        for dist in (1, 2, 3):
            c0, n, top, h, cols = overlay(kind, dist)
            data = [b for mask, img in cols for b in mask + img]
            if len(over) % SLICE + len(data) > SLICE:       # a picture lies in one slice
                over += [0xFF] * (SLICE - len(over) % SLICE)
            at = len(over)
            over += data
            table.append((at % SLICE & 255, (0xF000 + at % SLICE) >> 8, at // SLICE, c0, n,
                          79 - (top + h - 1), h))
    return over, table


def build(out):
    trips = []
    for n in range(len(WRECKS)):
        use(n)
        trips.append(checks())
    use(0)
    views = []
    for c in range(12):
        for v in range(variants(c)):
            views += strip(c, v)
    dark_strip = len(views) // 64
    views += [0] * 64                   # out of the lamp's reach

    over, table = overlays()

    # hud.bin, five slices and the start of the next: each message is 12 columns of 8 rows (72 to 79),
    # bottom first, padded to 128 bytes. After the overlays go the bar's label,
    # and its two right-hand columns for 0 to 3 spears.
    hud = []
    for n in range(len(MESSAGES)):
        d = message_dots(n)
        for c in range(12):
            hud += pack(d, c, 72, 79)
        hud += [0xFF] * 32
    assert 5 * SLICE < len(hud) <= 6 * SLICE
    hud_end = len(hud) - 5 * SLICE
    extra = len(over) // SLICE
    assert len(over) + 80 <= (extra + 1) * SLICE <= 2 * SLICE
    label = len(over) - extra * SLICE
    d = text_dots("AIR", 0, 65)
    for c in range(2):
        over += pack(d, c, 64, 71)
    spears = len(over) - extra * SLICE
    for n in range(SPEARS + 1):
        d = bar_dots(0, n)
        for c in (10, 11):
            over += pack(d, c, 64, 71)

    # map.bin and drop.bin: rows 0 to 63 by columns, bottom first, then rows 64
    # to 79. drop.bin goes on with the diver's two strips.
    def screen(dots):
        data = []
        for c in range(12):
            data += pack(dots, c, 0, 63)
        for c in range(12):
            data += pack(dots, c, 64, 79)
        return data

    def pairs(pictures):    # two pictures to a slice, the second from its middle
        return b"".join(bytes(p) + b"\xff" * (SLICE // 2 - len(p)) for p in pictures)

    drop = screen(descent_dots(0, wreck=None))
    diver = len(drop)
    drop += diver_strip(0) + diver_strip(1)
    walk = len(drop)
    for pace in range(WALK_PACES):      # 32 bytes each: three columns, and two spare
        d = walk_dots(pace)
        for c in range(WALK_COLS):
            drop += pack(d, DIVER_COL + c, WALK_TOP, WALK_TOP + WALK_ROWS - 1)
        drop += [0] * (32 - WALK_COLS * WALK_ROWS)

    os.makedirs(out, exist_ok=True)
    cut = screen(cut_scene())
    windows = len(cut)
    for place in range(CUT_TRAVEL):
        cut += cut_window(place)
    assert CUT_TOP - 4 >= 0 and CUT_TOP + CUT_TRAVEL - 1 + 11 <= 63

    files = [("views.bin", views, 2), ("over.bin", over, 2), ("hud.bin", hud, 6), ("drop.bin", drop, 1),
             ("cut.bin", cut, 1)]
    files.append(("charts.bin", pairs([screen(chart_dots(n)) for n in range(len(WRECKS))]), len(WRECKS) // 2))
    with open(os.path.join(out, "charttab.inc"), "w") as f:
        f.write("; Made by tools/views.py. Do not edit. Each wreck's mark on the chart: its\n"
                "; byte column, its bits, and the kernel's index of its lowest row.\n")
        marks = [chart_blink(n) for n in range(len(WRECKS))]
        f.write("ChartCol .byte " + ", ".join(str(c) for c, _, _ in marks) + "\n")
        f.write("ChartBits .byte " + ", ".join(f"${b:02X}" for _, b, _ in marks) + "\n")
        f.write("ChartLow .byte " + ", ".join(str(79 - r[-1]) for _, _, r in marks) + "\n")
    for n, w in enumerate(WRECKS):
        use(n)
        files.append((f"map_{w['name']}.bin", pairs([screen(map_base(deck)) for deck in (0, 1)]), 1))
    use(0)
    with open(os.path.join(out, "views_end.inc"), "w") as f:
        f.write(f"; Made by tools/views.py. Do not edit. Where the views end in their second slice: code follows.\nVIEWS_END = {len(views) - SLICE}\n"
                f"; And where the words end in their sixth: code follows there too.\nHUD_END = {hud_end}\n")
    for name, data, slices in files:
        with open(os.path.join(out, name), "wb") as f:
            f.write(bytes(data) if name in ("views.bin", "hud.bin") else padded(data, slices, name))

    def bits(solid):        # a bit a square, the leftmost of eight in bit 7
        return [sum(0x80 >> i for i in range(8) if solid[at + i]) for at in range(0, len(solid), 8)]

    # What every slice may use: the messages' numbers and the descent's
    # sizes. Then each wreck's own, for its copy of src/dive.inc.
    with open(os.path.join(out, "common.inc"), "w") as f:
        f.write("; Made by tools/views.py. Do not edit.\n")
        for n, (name, _) in enumerate(MESSAGES):
            f.write(f"{name:<12}= {n}\n")
        f.write(f"MAP_TOP   = {MAP_TOP}\nDIVE_TRAVEL = {TRAVEL}\nDESC_END  = {DESC_END}\n"
                f"WRECKS    = {len(WRECKS)}\n")
        for w in WRECKS:            # the way each current runs, for the silt (src/life.inc)
            if w.get("flow") is not None:
                f.write(f"FLOW_{w['name'].upper()} = {w['flow']}\n")
    for n, w in enumerate(WRECKS):
        use(n)
        with open(os.path.join(out, f"coretab_{w['name']}.inc"), "w") as f:
            f.write(f"; Made by tools/views.py. Do not edit. The {w['title'].title()}.\n")
            f.write(f"START_POS = {find('S')}\nSTART_DIR = {START_DIR}\n")
            f.write(f"JELLY_POS = {find('J')}\nJELLY_DIR = {STEP[JELLY_DIR] & 255}\nCHEST_POS = {find('$')}\n")
            f.write(f"EEL_POS   = {find('E')}\nHARP_POS  = {find('H')}\n")
            f.write(f"LADDER_D  = {ladders()[0]}\nLADDER_U  = {ladders()[1]}\n")
            two = sharks() + [((0, 0), (0, 0), 0)] * (2 - len(sharks()))
            for n, ((a, b), (da, db), split) in enumerate(two):
                for name, at, d in zip("AB" if n == 0 else "CD", (a, b), (da, db)):
                    f.write(f"LAIR_{name}    = {at}\nLAIR_{name}_DIR = {d}\n")
                f.write(f"LAIR_ROW{'' if n == 0 else '2'} = {split * 16}\n")
            # the words for what is seen, by the wreck's creatures and things
            said = {"M_NEAR1": "M_JAWS" if DARK else "M_LION" if HERD else "M_SHARK",
                    "M_FAR1": "M_LURE" if DARK else "M_COMES" if HERD else "M_FIN",
                    "M_NEAR0": "M_TANGLE" if WEED or KELP else "M_SHARK" if SHARK2 else "M_JELLY",
                    "M_FAR0": "M_WEED" if WEED or KELP else "M_FIN" if SHARK2 else "M_MOVES",
                    "M_ITEM": "M_TANK" if TANK else "M_KNIFE" if KNIFE else "M_HARPOON", "M_START": START_SAYS,
                    "M_SALVAGE": SALVAGE_SAYS}
            f.write("".join(f"{k:<9} = {NAMES.index(v)}\n" for k, v in said.items()))
            f.write(f"SHARK2    = {int(SHARK2)}\nHUNTER    = {int(bool(DARK))}\n"
                    f"FLOW      = {int(FLOW is not None)}\nUPSTREAM  = {STEP[FLOW ^ 2] & 255 if FLOW is not None else 0}\n")
            f.write(f"DARK      = {DARK}\n"
                    f"TANK      = {int(TANK)}\nKNIFE     = {int(KNIFE)}\nWEED      = {int(WEED)}\n"
                    f"JELLY     = {int(HAS_JELLY)}\nSHARK     = {int(HAS_SHARK)}\n")
            # the overlay of each thing seen, in NewView's order (look() above)
            f.write(f"K_UP      = {K_HATCH}\n")
            f.write("KindOf  .byte " + ", ".join(map(str, kinds())) + "\n")
            f.write(f"HERD      = {int(HERD)}\nKELP      = {int(KELP)}\nK_WEED    = {K_WEED}\n"
                    f"K_SLEEPS  = {K_SLEEPS}\nK_WAKES   = {K_WAKES}\nK_LAMP    = {K_LAMP}\n")
            if KELP:
                k = kelp()
                f.write(f"KELPS     = {len(k)}\nKELP_ALL  = {(1 << len(k)) - 1}\n")
                f.write("KelpSq  .byte " + ", ".join(map(str, k)) + "\n")
            if HERD:
                f.write("Block\n" + byte_lines(bits(blocks()), 2))
                f.write("Hush\n" + byte_lines(bits([1 if p in hush() else 0 for p in range(256)]), 2))
            elif KELP:                  # kelp alone: looked for square by square
                assert len(kelp()) == 2, "kelp without sea lions: two squares of it"
                f.write(f"KELP_A    = {kelp()[0]}\nKELP_B    = {kelp()[1]}\n")
            # the last wreck's: has it doorways (doortab.inc), Calder's
            # things, and the air's pace at each depth
            f.write(f"DOORS     = {len(DOORS)}\nFINDS     = {int(FINDS)}\nDEPTHS    = {int(bool(DEPTHS))}\n")
            if DOORS:
                with open(os.path.join(out, "doortab.inc"), "w") as g:
                    g.write(f"; Made by tools/views.py. Do not edit. The {w['title'].title()}'s doorways that lead\n"
                            "; elsewhere, and the ways a dive may wire them, 8 bytes each (src/doors.inc).\n")
                    g.write(f"DOOR_COUNT = {len(DOORS)}\n")
                    g.write("DoorSq  .byte " + ", ".join(map(str, DOORS)) + "\n")
                    g.write("Wire\n" + "".join(byte_lines([wire[p] for p in DOORS] + [0] * (8 - len(DOORS)), 8)
                                               for wire in wirings()))
            if FINDS:
                f.write(f"LAMP_POS  = {find('C')}\nSLATE_POS = {find('N')}\n")
            if DEPTHS:
                f.write("DepthTime .byte " + ", ".join(str(t) for d in DEPTHS for t in air_time(d)) + "\n")
            if WEED:
                f.write("WeedSq\n" + byte_lines(weed_spots()))
                f.write("WeedOf\n" + byte_lines(spot_of(p) + 1 if p in weed_spots() and p else 0
                                                  for p in range(256)))
            f.write("".join(f"TANK_{k} = {v}\n" for k, v in zip("ENH", TANK_AIR)))
            f.write("".join(f"TIME_{k} = {v}\n" for k, v in zip("ENH", air_time(DEPTHS[0] if DEPTHS else None))))
            f.write("Maze\n" + byte_lines(bits(cells()), 2))
            f.write("Sea\n" + byte_lines(bits(sea()), 2))
    use(0)

    with open(os.path.join(out, "painttab.inc"), "w") as f:
        f.write("; Made by tools/views.py. Do not edit.\n")
        f.write(f"HUD_LABEL = $F000 + {label}\nHUD_SPEARS = $F000 + {spears}\nHUD_EXTRA = {extra}\n")
        f.write(f"DARK_STRIP = {dark_strip}\nPRESS_COL = {PRESS[0] // 8}\nPRESS_LOW = {79 - (PRESS[1] + 4)}\n")
        f.write(f"DIVER_STRIPS = $F000 + {diver}\nSTRIP_LEN = {STRIP_LEN}\nDIVER_COL = {DIVER_COL}\n")
        f.write(f"DIVER_LOW = {79 - (DIVER_TOP + WINDOW - 1)}\nDIVER_ROWS = {WINDOW}\n")
        f.write(f"WALK_FRAMES = $F000 + {walk}\nWALK_LOW = {79 - (WALK_TOP + WALK_ROWS - 1)}\n")
        f.write(f"WALK_ROWS = {WALK_ROWS}\nWALK_COLS = {WALK_COLS}\nWALK_FROM = {WALK_FROM}\n"
                f"WALK_PACES = {WALK_PACES}\n")
        f.write(f"CUT_WINDOWS = $F000 + {windows}\nCUT_COL = {CUT_COL}\nCUT_TOP = {CUT_TOP}\n"
                f"CUT_TRAVEL = {CUT_TRAVEL}\nCUT_WAIT = {CUT_WAIT}\nCLIMB = {CLIMB}\n")
        f.write("ColDepth\n" + byte_lines(COL_DEPTH))
        f.write("ColFirst\n" + byte_lines(COL_FIRST))
        for i, name in enumerate(("OvLo", "OvHi", "OvSl", "OvCol", "OvCols", "OvY", "OvRows")):
            f.write(name + "\n" + byte_lines(t[i] for t in table))
        for i, marks in enumerate(MARKS):
            f.write(("MarkBits\n" if not i else "") + byte_lines(marks))
    print(f"views: {STRIPS} strips, {len(views)} bytes; overlays {len(over)} bytes; words {len(hud)} bytes; "
          + "; ".join(f"{w['title'].title()}: salvage {a} squares from the hatch, "
                      + (f"{b} squares of weed" if w["name"] == "plenty" else f"{b} the way round"
                         if b != a else "")
                      for w, (a, b) in zip(WRECKS, trips)))


def sheet(path):
    """A look at some views, in one colour, at the picture's shape."""
    from PIL import Image, ImageDraw
    shots = [(4, 0b0001, 0b0100, [(k, d)]) for k in range(KINDS) for d in (1, 2, 3)]  # noqa: E501
    sx, sy = 4, 5
    im = Image.new("RGB", (3 * (96 * sx + 16), KINDS * (64 * sy + 16)), (40, 40, 40))
    draw = ImageDraw.Draw(im)
    for n, s in enumerate(shots):
        ox, oy = 8 + (n % 3) * (96 * sx + 16), 8 + (n // 3) * (64 * sy + 16)
        draw.rectangle([ox, oy, ox + 96 * sx - 1, oy + 64 * sy - 1], fill=(0, 0, 0))
        for x, y in scene(*s):
            draw.rectangle([ox + x * sx, oy + y * sy, ox + x * sx + sx - 1, oy + y * sy + sy - 1],
                           fill=(100, 180, 215))
    im.save(path)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    build(sys.argv[1])
    if "--sheet" in sys.argv:
        sheet(sys.argv[sys.argv.index("--sheet") + 1])
