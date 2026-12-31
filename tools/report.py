"""What a dive's link holds: the letters after the # in a dive log's address.

    https://reports.retroverse.studio/#W...

The cartridge writes down every turn of a dive as it is taken, and at the end
packs the list into letters and draws them as a QR code. The page
(reports/site/wake-diver/link.js) reads the same letters. This file says what
each bit is, and packs a dive in Python for the tests and the simulated dives.

A letter W says the game. The rest are fives of bits, as 0 to 9 and A to V, so
that the QR code can hold them as capital letters. In them, the highest bit
first:

    3   the edition of the wrecks' plans, EDITION
    3   the wreck, in the order of the chart
    2   the level
    1   got home (0: out of air)
    1   the salvage was aboard
    8   the air left
    4   how often the lamp was put out, 15 for 15 or more
    1   the current was running (the Plenty, the left difficulty switch at A)
    1   the list below was too long, and its end was left out: nothing more goes on
        it once 111 bytes are full
    5   the last wreck only: how its doorways were wired, 3 bits, and its depth, 2
    then the turns, in the order they were taken, each a run of bits from CODES
    8   a sum of the bytes before it, and the last five is filled up with 0s

The turns say which way you went by the last step, because most steps go on
the way the last one went, and then a step is one bit. The first is read as if
you had come in heading north. Turns on the spot are not in the list: the game
does not count them as turns either.
"""
EDITION = 1
GAME = "W"
LETTERS = "0123456789ABCDEFGHIJKLMNOPQRSTUV"
MOST = 184                          # letters, with the W: what a QR code of 45 squares has room for after the address
SUM = 0x5A
FULL = 111                          # whole bytes, after which nothing more goes on the list
OUT, HOME = 0, 1
NOWIRE = 5                          # the wreck whose doorways are wired

# What can happen in a dive, one a turn or more
N, E, S, W = 0, 1, 2, 3             # a step, by its true direction
WAIT = 4                            # a tap of fire that did nothing else
HAPPENED = 8                        # and up, three bits: what happened to you, or what your spear did
STUNG, FIRST, SECOND, EEL, SPEARED_EEL, SPEARED_FIRST, SPEARED_SECOND, WOKE = range(HAPPENED, HAPPENED + 8)
CUT = 16                            # and up, two bits: weed or kelp cut, by its true direction
AIR = 20                            # the air fell into the sixteenth below. A spare tank puts it up without a word
STEP = {-16: N, 1: E, 16: S, -1: W}


def code(what, way):
    """The bits of one thing on the list. `way`: how the last step went."""
    if what < 4:
        return {0: "0", 3: "100", 1: "101", 2: "1100"}[(what - way) & 3]
    if what == WAIT:
        return "1101"
    if what < CUT:
        return "1110" + f"{what - HAPPENED:03b}"
    if what < AIR:
        return "11110" + f"{what - CUT:02b}"
    return "111110"


END = "111111"


def pack(d):
    """The link of a dive: a dict with wreck, level, home, got, air, lamp, current, wiring, depth and turns."""
    head = f"{EDITION:03b}{d['wreck']:03b}{d['level']:02b}{d['home']:b}{d['got']:b}{d['air']:08b}{min(15, d['lamp']):04b}{d['current']:b}"
    more = f"{d['wiring']:03b}{d['depth']:02b}" if d["wreck"] == NOWIRE else ""
    body, way, short = "", N, 0
    for what in d["turns"]:
        bits = code(what, way)
        if len(head) + 1 + len(more) + len(body) >= FULL * 8:
            short = 1
            break
        body += bits
        way = what if what < 4 else way
    bits = head + f"{short}" + more + body + END
    bits += "0" * (-len(bits) % 8)
    data = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    bits += f"{SUM + sum(data) & 255:08b}"
    bits += "0" * (-len(bits) % 5)
    return GAME + "".join(LETTERS[int(bits[i:i + 5], 2)] for i in range(0, len(bits), 5))


def happened(before, after, k, V):
    """What one push of the tests' model of the rules puts on the list, but for the air.
    before, after: copies of the model (tests/test_dive.py's Dive). k: U, D, L, R or W. V: tools/views.py."""
    new = {w for w in after.counts if after.counts[w] > before.counts[w]}
    way = before.facing if k != "D" else before.facing ^ 2
    out = []
    speared = next((c for w, c in (("speared the eel", SPEARED_EEL), ("speared the shark", SPEARED_FIRST), ("speared the second shark", SPEARED_SECOND)) if w in new), None)
    if "cut weed" in new:
        out.append(CUT + way)
    elif speared:
        out.append(speared)
    elif k == "W":
        out.append(WAIT)
    elif after.air < before.air and not new & {"swam at the shark", "swam at the eel", "jelly in the way"}:
        out.append(way)
    elif after.pos != before.pos:           # onto a spare tank: the air went up
        out.append(way)
    if "woke them" in new:
        out.append(WOKE)
    if new & {"jelly in the way", "jelly drifted in"}:
        out.append(STUNG)
    if new & {"swam at the eel", "the eel came out"}:
        out.append(EEL)
    # both sharks have one name in the tally: the one that bit has gone off to lie still
    if new & {"swam at the shark", "the shark came"}:
        second = V.SHARK2 and not after.pos & 128
        out.append(SECOND if second else FIRST)
    return out


class Log:
    """The list as the cartridge keeps it. Feed it each push, and each time the air goes by the clock."""

    def __init__(self, V, skill):
        self.turns, self.band, self.V, self.skill = [], 15, V, skill

    def push(self, before, after, k):
        self.turns += happened(before, after, k, self.V)
        if after.counts["took the tank"] > before.counts["took the tank"]:
            self.band = min(15, self.band + self.V.TANK_AIR[self.skill] // 16)
        self.fell(after)

    def fell(self, now):
        while now.air >> 4 < self.band:
            self.band -= 1
            self.turns.append(AIR)


def unpack(link):
    """A dive from its link, as pack() was given it, with `short` if its end was left out."""
    if link[0] != GAME:
        raise ValueError("another game")
    bits = "".join(f"{LETTERS.index(c):05b}" for c in link[1:])
    bits = bits[:len(bits) // 8 * 8]
    data = [int(bits[i:i + 8], 2) for i in range(0, len(bits), 8)]
    if (SUM + sum(data[:-1])) & 255 != data[-1]:
        raise ValueError("not a whole link")
    at, bits = 0, bits[:-8]

    def n(k):
        nonlocal at
        if at + k > len(bits):
            raise ValueError("the link stops before the dive does")
        at += k
        return int(bits[at - k:at], 2)
    if n(3) != EDITION:
        raise ValueError("another edition")
    d = dict(wreck=n(3), level=n(2), home=n(1), got=n(1), air=n(8), lamp=n(4), current=n(1), short=n(1), wiring=0, depth=0)
    if d["wreck"] == NOWIRE:
        d["wiring"], d["depth"] = n(3), n(2)
    d["turns"], way = [], N
    while True:
        ones = 0
        while ones < 6 and n(1):
            ones += 1
        if ones == 6:
            return d
        if ones == 0:
            what = way
        elif ones == 1:
            what = way + (1 if n(1) else 3) & 3
        elif ones == 2:
            what = WAIT if n(1) else way ^ 2
        elif ones == 3:
            what = HAPPENED + n(3)
        elif ones == 4:
            what = CUT + n(2)
        else:
            what = AIR
        d["turns"].append(what)
        way = what if what < 4 else way
