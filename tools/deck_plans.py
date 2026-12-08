#!/usr/bin/env python3
"""Draw Calder's plan of each wreck: her two decks from the game's own maze
(tools/views.py), in ink on old chart paper, with what is aboard marked and a
key in her pencil. They give the wreck away, so the web page offers them as
spoilers.

    python3 tools/deck_plans.py [out_dir]            (default build/plans)

Writes NAME-plan.pdf for each wreck, wake-diver-plans.pdf of all six, and
plans-small.jpg, a picture of them for the web page. A4 at 300 dots an inch,
upright: 2480 by 3508. The paper is art/chart-paper.png. Uses macOS's fonts
through Pillow, as tools/chart_poster.py does.
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import views as V  # noqa: E402

W, H, DPI = 2480, 3508, 300
SQ = 120                                    # dots a square of the maze
GX = 190                                    # the decks' left edge
TOPS = (530, 1640)                          # the top of each deck
INK, SEPIA, RED, LEAD, GREEN = (38, 30, 24), (120, 78, 40), (150, 34, 28), (70, 70, 74), (52, 96, 60)
FONTS = "/System/Library/Fonts/Supplemental/"

# Each wreck: the line under her name, what lies aboard and what she is dived
# for, Calder's note (the manual's, shortened), and a clean dive on Normal
# (tests/test_dive.py's solver, in docs/look-test.md).
FACTS = [
    ("Coral Sea · coastal steamer · sank 1931 · 30 metres", "the harpoon", "the pay chest",
     "Jellyfish on the main deck, wait for it. Eel below, go when the hole is quiet. Shark keeps the hold.",
     "119 pushes"),
    ("North Atlantic · lighthouse tender · sank 1958 · 60 metres", "a spare tank", "the lens",
     "Black as a pocket. Count your turns. Put the lamp out when you see its light.", "119 pushes"),
    ("Mediterranean · grain ship · sank 1949 · 40 metres", "a knife", "the ship's bell",
     "The way you came in may not be there when you turn back. Take the knife first.", "80 pushes"),
    ("Indian Ocean · liner · sank 1924 · 55 metres", "the harpoon", "the strongbox",
     "You will not hear the shark. Look. The hold is dark, and something hunts there by your lamp.",
     "78 pushes"),
    ("Pacific, the Galápagos · trading schooner · sank 1912 · 25 metres", "a knife", "the pay chest",
     "Walk soft. One wakes, they all wake. Step, wait, step near a sleeper.", "75 pushes"),
    ("Southern Ocean · on no list · depth ?", "a knife", "her tank",
     "Corridors that join up wrong. The doorways marked ? lead somewhere else, and not the same somewhere twice.",
     "about 60 pushes, or 100 with all of her trail"),
]


def font(name, size, index=0):
    return ImageFont.truetype(FONTS + name, size, index=index)


def face(name, size, want):
    for i in range(12):
        try:
            f = font(name, size, i)
        except OSError:
            break
        if f.getname()[1].lower() == want.lower():
            return f
    return font(name, size)


def paper():
    im = Image.open(os.path.join(ROOT, "art", "chart-paper.png")).convert("RGB").rotate(90, expand=True)
    return im.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.2))


# ------------------------------------------------------------------ the marks
# Each draws itself in the square whose top left is x, y.
def ladder(d, x, y, col=INK):
    for dx in (38, 82):
        d.line([x + dx, y + 16, x + dx, y + 104], fill=col + (235,), width=6)
    for dy in (32, 52, 72, 92):
        d.line([x + 38, y + dy, x + 82, y + dy], fill=col + (235,), width=5)


def arrow(d, x, y, up):
    a, b = (y + 30, y + 90) if up else (y + 90, y + 30)
    d.line([x + 104, b, x + 104, a], fill=INK + (235,), width=5)
    d.polygon([(x + 104, a + (-12 if up else 12)), (x + 94, a + (8 if up else -8)), (x + 114, a + (8 if up else -8))],
              fill=INK + (235,))


def cross(d, x, y):
    d.line([x + 30, y + 30, x + 90, y + 90], fill=RED + (240,), width=9)
    d.line([x + 90, y + 30, x + 30, y + 90], fill=RED + (240,), width=9)


def chest(d, x, y):
    d.ellipse([x + 22, y + 22, x + 98, y + 98], outline=RED + (240,), width=8)
    d.ellipse([x + 46, y + 46, x + 74, y + 74], fill=RED + (240,))


def hole(d, x, y):
    d.ellipse([x + 26, y + 26, x + 94, y + 94], fill=INK + (240,))
    d.ellipse([x + 44, y + 50, x + 56, y + 62], fill=(236, 222, 196, 255))
    d.ellipse([x + 64, y + 50, x + 76, y + 62], fill=(236, 222, 196, 255))


def jelly(d, x, y):
    d.pieslice([x + 28, y + 22, x + 92, y + 86], 180, 360, fill=SEPIA + (200,), outline=INK + (235,), width=4)
    for dx in (40, 53, 67, 80):
        d.line([x + dx, y + 54, x + dx - 4, y + 76, x + dx + 4, y + 98], fill=INK + (220,), width=4)


def fin(d, x, y):
    d.polygon([(x + 28, y + 92), (x + 64, y + 24), (x + 94, y + 92)], fill=RED + (225,))
    d.line([x + 16, y + 96, x + 104, y + 96], fill=RED + (225,), width=5)


def tuft(d, x, y, col, solid):
    for dx, top in ((34, 40), (50, 22), (66, 34), (84, 26)):
        pts = [(x + dx, y + 104), (x + dx - 8, y + 80), (x + dx + 6, y + 58), (x + dx - 2, y + top)]
        if solid:
            d.line(pts, fill=col + (240,), width=8, joint="curve")
        else:
            for a, b in zip(pts, pts[1:]):
                mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                d.line([a, mid], fill=col + (235,), width=6)


def letter(d, x, y, ch, col, f):
    d.text((x + SQ / 2, y + SQ / 2 + 4), ch, font=f, fill=col + (245,), anchor="mm")


def lamp(d, x, y):
    d.rectangle([x + 42, y + 44, x + 78, y + 96], outline=INK + (240,), width=6)
    d.arc([x + 46, y + 20, x + 74, y + 52], 180, 360, fill=INK + (240,), width=6)
    for k in range(3):
        d.line([x + 86, y + 54 + k * 14, x + 104, y + 46 + k * 18], fill=SEPIA + (230,), width=4)


def slate(d, x, y):
    d.rectangle([x + 32, y + 28, x + 88, y + 96], outline=INK + (240,), width=6)
    for dy in (46, 60, 74):
        d.line([x + 42, y + dy, x + 78, y + dy], fill=LEAD + (220,), width=3)


# ------------------------------------------------------------------ a deck
def deck(d, n, which, top, big):
    """Draw deck which (0 the main deck, 1 the hold) of the wreck in use, and
    return the marks it used, for the key."""
    w = V.WRECKS[n]
    rows = V.MAZE[which * 8:which * 8 + 8]
    used = []
    wet = [(x, y) for y, row in enumerate(rows) for x, ch in enumerate(row) if ch != "#"]
    x1, y1 = GX + 16 * SQ, top + 8 * SQ
    # the hull's outline: a square stern, and a bow past the maze's east end
    hull = [(GX, top), (x1, top), (x1 + 190, top + 4 * SQ), (x1, y1), (GX, y1)]
    d.polygon(hull, fill=SEPIA + (150,))
    d.line(hull + hull[:1], fill=INK + (240,), width=10, joint="curve")
    for x, y in wet:
        d.rectangle([GX + x * SQ, top + y * SQ, GX + (x + 1) * SQ, top + (y + 1) * SQ], fill=(240, 228, 204, 235))
    shaft = {p for p in V.shaft() if p >> 7 == which} if "J" in "".join(V.MAZE) else set()
    herd = {p for p in V.hush() if p >> 7 == which}
    for x, y in wet:
        ch, px, py = rows[y][x], GX + x * SQ, top + y * SQ
        p = (which * 8 + y) * 16 + x
        if V.sea()[p] == 0:                         # a shark's water, or the hunter's, or the roamer's
            for k in range(0, 2 * SQ, 24):
                a = (px + min(k, SQ), py + max(0, k - SQ))
                b = (px + max(0, k - SQ), py + min(k, SQ))
                d.line([a, b], fill=RED + (70,), width=4)
            used.append("water")
        if p in herd:
            d.rectangle([px + 6, py + 6, px + SQ - 6, py + SQ - 6], outline=LEAD + (90,), width=3)
            used.append("hush")
        if p in shaft:
            d.line([px + SQ / 2, py + 8, px + SQ / 2, py + SQ - 8], fill=SEPIA + (130,), width=4)
        if ch == "S":
            ladder(d, px, py, RED)
            used.append("S")
        elif ch in "DU":
            ladder(d, px, py)
            arrow(d, px, py, ch == "U")
            used.append("D")
        elif ch == "H":
            cross(d, px, py)
            used.append("H")
        elif ch == "$":
            chest(d, px, py)
            used.append("$")
        elif ch == "E":
            hole(d, px, py)
            used.append("E")
        elif ch == "J":
            jelly(d, px, py)
            used.append("J")
        elif ch == "L":
            if V.HERD:                              # the one that roams sleeps on its first lair
                if p == V.lairs()[0]:
                    letter(d, px, py, "Z", RED, big)
                    used.append("R")
            else:
                fin(d, px, py)
                used.append("L")
        elif ch == "w":
            tuft(d, px, py, GREEN, False)
            used.append("w")
        elif ch == "k":
            tuft(d, px, py, GREEN, True)
            used.append("k")
        elif ch == "Z":
            letter(d, px, py, "Z", INK, big)
            used.append("Z")
        elif ch == "x":
            letter(d, px, py, "?", RED, big)
            used.append("x")
        elif ch == "C":
            lamp(d, px, py)
            used.append("C")
        elif ch == "N":
            slate(d, px, py)
            used.append("N")
    # the walls between water and hull, in ink
    wetset = set(wet)
    for x, y in wet:
        px, py = GX + x * SQ, top + y * SQ
        for dx, dy, line in ((0, -1, [px, py, px + SQ, py]), (0, 1, [px, py + SQ, px + SQ, py + SQ]),
                             (-1, 0, [px, py, px, py + SQ]), (1, 0, [px + SQ, py, px + SQ, py + SQ])):
            if (x + dx, y + dy) not in wetset:
                d.line(line, fill=INK + (235,), width=6)
    return used


# ------------------------------------------------------------------ a page
def key_for(n, used):
    """The key's lines for the marks a wreck used: (mark, words)."""
    w = V.WRECKS[n]
    lies, salvage = FACTS[n][1], FACTS[n][2]
    dark = w["dark"]
    hunter = dark is True or dark == "hold"
    names = {
        "S": "the hatch: the way in, and the way home",
        "D": "the ladder between the decks",
        "H": f"{lies}, lying on the deck",
        "$": f"{salvage}: what you came for",
        "E": "the eel's hole: quiet, eyes, out. Cross on quiet",
        "J": "the jellyfish, and the passage it drifts along",
        "L": {"kittiwake": "the shark's lairs", "wick": "the hunter's lairs",
              "evensong": "lairs: a shark on the main deck, the hunter in the hold",
              "noname": "the hunter's lairs"}.get(w["name"], "lairs"),
        "water": {"dulcie": "where the one that gets up will roam"}.get(
            w["name"], "its water. It cannot leave it" if not (hunter and w["name"] == "evensong")
            else "their water. Neither can leave its own"),
        "w": "weed may grow here. A different set every dive",
        "k": "kelp. It stays put. The knife cuts it",
        "Z": "a sea lion asleep. It never leaves its square",
        "R": "the sea lion that gets up when they wake",
        "hush": "the hush: noise in these squares wakes them all",
        "x": "a doorway that leads somewhere else on this deck",
        "C": "her lamp",
        "N": "her slate",
    }
    order = ["S", "D", "H", "$", "C", "N", "E", "J", "L", "water", "w", "k", "Z", "R", "hush", "x"]
    return [(m, names[m]) for m in order if m in used]


def page(n, base):
    V.use(n)
    w = V.WRECKS[n]
    layer = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(layer)
    title = font("Copperplate.ttc", 150)
    sub = face("Baskerville.ttc", 50, "Italic")
    deckf = font("Didot.ttc", 62)
    hand = font("Bradley Hand Bold.ttf", 54)
    small = font("Bradley Hand Bold.ttf", 46)
    big = font("Didot.ttc", 96)
    tiny = face("Baskerville.ttc", 32, "Italic")
    name = "NO NAME" if w["name"] == "noname" else w["title"]
    d.text((W / 2, 265), name, font=title, fill=INK + (240,), anchor="ms")
    d.text((W / 2, 345), FACTS[n][0], font=sub, fill=INK + (225,), anchor="ms")
    for x0, x1 in ((GX, W / 2 - d.textlength(name, font=title) / 2 - 60),
                   (W / 2 + d.textlength(name, font=title) / 2 + 60, W - GX)):
        d.line([x0, 215, x1, 215], fill=INK + (220,), width=5)
    d.text((GX, 135), f"{n + 1}.", font=hand, fill=RED + (230,))
    d.text((W - GX, 135), "R. Calder, salvage", font=hand, fill=LEAD + (210,), anchor="ra")
    used = []
    dark = w["dark"]
    for which, top in enumerate(TOPS):
        label = ("Main deck", "The hold")[which]
        if dark is True or (dark == "hold" and which == 1):
            label += ", dark"
        d.text((GX, top - 40), label, font=deckf, fill=INK + (240,), anchor="ls")
        d.text((GX + 16 * SQ + 190, top - 40), "bow", font=small, fill=LEAD + (200,), anchor="rs")
        used += deck(d, n, which, top, big)
    # the key, in two columns, each mark drawn small beside its words
    lines = key_for(n, used)
    ky = TOPS[1] + 8 * SQ + 105
    half = (len(lines) + 1) // 2
    icon = Image.new("RGBA", (W, H))
    for k, (mark, words) in enumerate(lines):
        kx = GX + (0 if k < half else (W - 2 * GX) // 2 + 20)
        yy = ky + (k % half if k < half else k - half) * 70
        cell = Image.new("RGBA", (SQ, SQ))
        cd = ImageDraw.Draw(cell)
        if mark == "water":
            for j in range(0, 2 * SQ, 24):
                cd.line([(min(j, SQ), max(0, j - SQ)), (max(0, j - SQ), min(j, SQ))], fill=RED + (150,), width=5)
        elif mark == "hush":
            cd.rectangle([10, 10, SQ - 10, SQ - 10], outline=LEAD + (200,), width=6)
        elif mark == "S":
            ladder(cd, 0, 0, RED)
        elif mark == "D":
            ladder(cd, 0, 0)
            arrow(cd, 0, 0, False)
        elif mark in "ZRx":
            letter(cd, 0, 0, "?" if mark == "x" else "Z", RED if mark in "Rx" else INK, big)
        else:
            {"H": cross, "$": chest, "E": hole, "J": jelly, "L": fin, "C": lamp, "N": slate,
             "w": lambda a, b, c: tuft(a, b, c, GREEN, False), "k": lambda a, b, c: tuft(a, b, c, GREEN, True)}[mark](
                cd, 0, 0)
        icon.alpha_composite(cell.resize((60, 60), Image.LANCZOS), (kx, yy - 44))
        d.text((kx + 84, yy), words, font=small, fill=LEAD + (225,), anchor="ls")
    # her note, and a clean dive
    ny = ky + half * 70 + 45
    words, cur, out = FACTS[n][3].split(), "", []
    for word in words:
        if cur and d.textlength(cur + " " + word, font=hand) > W - 2 * GX - 40:
            out.append(cur)
            cur = word
        else:
            cur = (cur + " " + word).strip()
    out.append(cur)
    d.line([GX, ny - 70, GX, ny + len(out) * 66 - 30], fill=RED + (200,), width=6)
    for k, text in enumerate(out):
        d.text((GX + 36, ny + k * 66), text, font=hand, fill=LEAD + (230,), anchor="ls")
    d.text((GX + 36, ny + len(out) * 66 + 10), f"A clean dive on Normal: {FACTS[n][4]}.", font=small,
           fill=LEAD + (215,), anchor="ls")
    d.text((W / 2, H - 80), "Wake Diver · RetroVerse Studios · from the cartridge's own maze · "
           "story and art © Michael Borck, CC BY-NC-SA 4.0", font=tiny, fill=INK + (190,), anchor="ms")
    out_im = Image.alpha_composite(base.convert("RGBA"), layer)
    return Image.alpha_composite(out_im, icon).convert("RGB")


def main(out):
    os.makedirs(out, exist_ok=True)
    base = paper()
    pages = []
    for n, w in enumerate(V.WRECKS):
        im = page(n, base)
        im.save(os.path.join(out, f"{w['name']}-plan.pdf"), resolution=DPI)
        pages.append(im)
    pages[0].save(os.path.join(out, "wake-diver-plans.pdf"), resolution=DPI, save_all=True, append_images=pages[1:])
    # the picture: the top of each page, her name and her main deck, three across
    tw, cut = 520, TOPS[1] - 90
    th = round(tw * cut / W)
    sheet = Image.new("RGB", (3 * tw + 4 * 16, 2 * th + 3 * 16), (12, 18, 24))
    for k, im in enumerate(pages):
        tile = im.crop((0, 0, W, cut)).resize((tw, th), Image.LANCZOS)
        sheet.paste(tile, (16 + k % 3 * (tw + 16), 16 + k // 3 * (th + 16)))
    sheet.save(os.path.join(out, "plans-small.jpg"), quality=85)
    print(f"six deck plans and wake-diver-plans.pdf in {os.path.relpath(out, ROOT)}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "build", "plans"))
