"""The report as a QR code: the tables code.inc and message.inc beside this
use, and the same code made here, for the tests.

    python3 tools/send.py tools/report.py OUT.inc

The code is version 7, level L, 45 squares across (qr.py says how one is
made). The link is in three pieces: the page's address in capitals, a #, and
the report's letters, which are capitals and digits and so go two to eleven
bits. The console starts from the code of a message with no 1 in it, and
turns over a square for each 1. From our Keepers games.
"""
import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qr       # noqa: E402

KIND = (7, "L")
N = 45
BLOCK, EC = 78, 20                              # two blocks, of so many bytes each and so many more to correct them
DOT = 1                                         # the code's first square in the 48 dots
WORDS = ("SCAN ADDS IT TO YOUR LOG", "       FIRE: BACK       ")
HEAD = 28                                       # the message's bytes before the count of letters


def bits(link):
    return qr.alnum(qr.SITE) + qr.octets("#") + qr.alnum(link)


def message(link):
    """The 156 bytes of the message."""
    b = bits(link)
    assert len(b) <= 2 * BLOCK * 8, "too long for the code"
    b += "0" * min(4, 2 * BLOCK * 8 - len(b))
    b += "0" * (-len(b) % 8)
    d = [int(b[i:i + 8], 2) for i in range(0, len(b), 8)]
    return d + [(0xEC, 0x11)[i % 2] for i in range(2 * BLOCK - len(d))]


def squares(link):
    """The code as rows of squares, True for dark."""
    return qr.code(KIND, bits(link))


def fixed():
    """The empty code, and which squares are not the message's: eyes, lines, level and version."""
    a, b = [], []
    keep, real = qr.number, qr.correction
    try:                                        # the message all 0 and all 1: what stays the same is fixed
        qr.correction = lambda p, n: [0] * n
        for out, v in ((a, "0" * 8), (b, "1" * 8)):
            qr.number = lambda n, bits, v=v: v if bits == 8 else keep(n, bits)
            out += qr.code(KIND, "")
    finally:
        qr.number, qr.correction = keep, real
    return a, [[p == q for p, q in zip(r, s)] for r, s in zip(a, b)]


def strips(rows):
    """Six strips of 8 dots, from the bottom row up."""
    out = [[] for _ in range(6)]
    for row in reversed(rows):
        line = [False] * DOT + list(row) + [False] * (48 - DOT - N)
        for s in range(6):
            out[s].append(sum(0x80 >> i for i in range(8) if line[s * 8 + i]))
    return out


def main(report_path, path):
    spec = importlib.util.spec_from_file_location("report", report_path)
    report = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(report)
    lines = ["; Made by tools/send.py. Do not edit."]

    def table(name, values):
        lines.append(name)
        lines.extend("        .byte " + ",".join(map(str, values[i:i + 15])) for i in range(0, len(values), 15))

    def macro(name, *tables):
        lines.append(f"        MAC {name}")
        for t in tables:
            table(*t)
        lines.append("        ENDM")

    base, still = fixed()
    assert sum(not v for r in still for v in r) == 8 * 2 * (BLOCK + EC)
    g = [1]
    for i in range(EC):
        g = [a ^ qr.mul(b, qr.EXP[i]) for a, b in zip(g + [0], [0] + g)]
    head = (qr.alnum(qr.SITE) + qr.octets("#") + "0010")
    assert len(head) == 8 * HEAD and report.MOST + 1 < 256
    lines += [f"QR_N = {N}", f"QR_BLOCK = {BLOCK}", f"QR_EC = {EC}", f"QR_DOT = {DOT}", f"MS_HEAD = {HEAD}",
              f"PK_EDITION = {report.EDITION}", f"PK_MOST = {report.MOST}", f"PK_SUM = {report.SUM}", f"PK_GAME = {qr.ALNUM.index(report.GAME)}"]
    macro("QR_BASE_TABLE", *((f"QBase{i}", s) for i, s in enumerate(strips(base))))
    macro("QR_FIXED_TABLE", *((f"QFix{i}", s) for i, s in enumerate(strips(still))))
    macro("QR_SUMS_TABLE", ("QExp", [qr.EXP[i % 255] for i in range(256)]), ("QLog", [qr.LOG.get(i, 0) for i in range(256)]))
    macro("QR_GEN_TABLE", ("QGen", [qr.LOG[v] for v in g[1:]]), ("MsHead", [int(head[i:i + 8], 2) for i in range(0, len(head), 8)]),
          ("Ms45Lo", [45 * i & 255 for i in range(33)]), ("Ms45Hi", [45 * i >> 8 for i in range(33)]))
    assert all(len(w) == 24 for w in WORDS)
    lines += ["        MAC QR_WORDS_TABLE"] + [("CdText" if i == 0 else "      ") + f'  .byte "{w}"' for i, w in enumerate(WORDS)] + ["        ENDM"]
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
