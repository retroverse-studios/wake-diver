#!/usr/bin/env python3
"""Make a 3D-printable model of each wreck from its maze.

    python3 tools/wreck_models.py [out_dir]          (default build/models)

Each wreck is two plates, the one above the other on the bed: her main deck and
her hold, each the maze of tools/views.py with its hull raised as walls on a
base shaped like the map's outline, with a bow. Print them flat, no
supports. The main deck sits on the hold's walls, the one stacked on the
other as in the ship, and the ladder's hole goes through both in the same
place. The salvage is a block on the hold's deck, the eel's lair a hole in
it, and the wreck's name and the deck's are raised on a strip along the
bottom. Writes one binary STL a wreck, NAME.stl, and all six in wake-diver-wrecks.zip.

The model is built from 1 mm cubes. Their outside is merged into rectangles,
each fanned from its middle so that neighbours share their edges and the
mesh is closed.
"""
import os
import struct
import sys
import zipfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import views as V  # noqa: E402

SQ = 6          # mm a maze square
BASE = 2        # mm of base under everything
WALL = 6        # mm the walls stand above it
TEXT = 1        # mm the letters stand above it
BOW = 3         # squares of bow past the maze's east end
STRIP = 9       # mm of strip along the bottom, for the names
GAP = 8         # mm between the two plates


def plate(n, deck):
    """Wreck n's deck as a grid of 1 mm cubes: [x, y, z], True for solid.
    y runs north to south, as the maze's rows do."""
    V.use(n)
    rows = V.MAZE[deck * 8:deck * 8 + 8]
    w, d = 16 * SQ + BOW * SQ, 8 * SQ + STRIP
    g = np.zeros((w, d, BASE + WALL), bool)
    mid = 8 * SQ / 2
    for x in range(w):                              # the base: the hull's outline, with a bow
        for y in range(8 * SQ):
            if x < 16 * SQ or abs(y + 0.5 - mid) <= mid * (w - x) / (BOW * SQ):
                g[x, y, :BASE] = True
    g[:16 * SQ, 8 * SQ:, :BASE] = True              # the strip for the names
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            x, y = c * SQ, r * SQ
            if ch == "#":
                g[x:x + SQ, y:y + SQ, BASE:] = True
            elif ch in "DU":                        # the ladder: through the base
                g[x + 1:x + SQ - 1, y + 1:y + SQ - 1, :] = False
            elif ch == "E":                         # the eel's lair: a hole
                g[x + 2:x + SQ - 2, y + 2:y + SQ - 2, :] = False
            elif ch == "$":                         # the salvage: a block
                g[x + 1:x + SQ - 1, y + 1:y + SQ - 1, BASE:BASE + 3] = True
    for x in range(16 * SQ, w):                     # the bow's rim, where the hull's ring meets it
        for y in range(8 * SQ):
            if g[x, y, 0] and not all(0 <= x + dx < w and 0 <= y + dy < 8 * SQ and g[x + dx, y + dy, 0]
                                      for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                g[x, y, BASE:BASE + 2] = True
    words = f"{V.WRECKS[n]['title']} . {V.DECKS[deck]}"
    x0 = (16 * SQ - V.dots_wide(words)) // 2
    for x, y in V.text_dots(words, x0, 8 * SQ + 2):  # 1 mm a dot: raised on the strip
        g[x, y, BASE:BASE + TEXT] = True
    return joined(g)


def joined(g):
    """Fill in where two cubes meet only at an edge, as the letters' dots do,
    so that every edge of the mesh belongs to two faces."""
    while True:
        a, b, c, d = g[:-1, :-1], g[1:, :-1], g[:-1, 1:], g[1:, 1:]
        one, other = a & d & ~b & ~c, b & c & ~a & ~d
        if not one.any() and not other.any():
            return g
        g[1:, :-1] |= one                           # fill an empty corner of each
        g[:-1, :-1] |= other


def faces(g):
    """The outside of the solid cubes as rectangles: (axis, sign, layer, a0, a1, b0, b1)."""
    out = []
    for axis in range(3):
        moved = np.moveaxis(g, axis, 0)
        n = moved.shape[0]
        for sign in (-1, 1):
            for k in range(n):
                nb = moved[k + sign] if 0 <= k + sign < n else np.zeros_like(moved[0])
                face = moved[k] & ~nb
                layer = k + (1 if sign > 0 else 0)
                out += [(axis, sign, layer, *r) for r in rectangles(face)]
    return out


def rectangles(mask):
    """Cover a 2D mask with rectangles, greedily: (a0, a1, b0, b1), ends exclusive."""
    mask = mask.copy()
    out = []
    na, nb = mask.shape
    for a in range(na):
        b = 0
        while b < nb:
            if not mask[a, b]:
                b += 1
                continue
            b1 = b
            while b1 < nb and mask[a, b1]:
                b1 += 1
            a1 = a + 1
            while a1 < na and mask[a1, b:b1].all():
                a1 += 1
            mask[a:a1, b:b1] = False
            out.append((a, a1, b, b1))
            b = b1
    return out


def triangles(g, dy=0.0):
    """The cubes' outside as triangles, in mm, y turned so that north is away
    from you on the bed. Each rectangle is fanned from its middle to every
    corner of any rectangle that lies on its edges, so that neighbours share
    their edges exactly and the mesh is closed."""
    rects = []
    for axis, sign, layer, a0, a1, b0, b1 in faces(g):
        u, v = [i for i in range(3) if i != axis]
        def at(a, b):
            p = [0, 0, 0]
            p[axis], p[u], p[v] = layer, a, b
            return tuple(p)
        rects.append((axis, sign, [at(a0, b0), at(a1, b0), at(a1, b1), at(a0, b1)]))
    lines = {}                  # an axis-aligned line -> the points on it
    for _, _, corners in rects:
        for p in corners:
            for t in range(3):
                key = (t,) + tuple(p[i] for i in range(3) if i != t)
                lines.setdefault(key, set()).add(p[t])
    h = g.shape[1]
    tris = []
    for axis, sign, corners in rects:
        ring = []
        for p, q in zip(corners, corners[1:] + corners[:1]):
            t = next(i for i in range(3) if p[i] != q[i])
            key = (t,) + tuple(p[i] for i in range(3) if i != t)
            lo, hi = sorted((p[t], q[t]))
            between = sorted(c for c in lines[key] if lo < c < hi)
            ring.append(p)
            for c in (between if p[t] < q[t] else between[::-1]):
                r = list(p)
                r[t] = c
                ring.append(tuple(r))
        mid = tuple(sum(c[i] for c in corners) / 4 for i in range(3))
        want = [0, 0, 0]
        want[axis] = sign
        want[1] = -want[1]                          # y is turned
        def place(p):
            return (p[0], h - p[1] + dy, p[2])
        for p, q in zip(ring, ring[1:] + ring[:1]):
            t = (place(mid), place(p), place(q))
            if np.dot(np.cross(np.subtract(t[1], t[0]), np.subtract(t[2], t[0])), want) < 0:
                t = (t[0], t[2], t[1])
            tris.append(t)
    return tris


def normal(t):
    a, b, c = (np.array(p, float) for p in t)
    n = np.cross(b - a, c - a)
    s = np.linalg.norm(n)
    return n / s if s else n


def write(path, tris, name):
    with open(path, "wb") as f:
        f.write(f"Wake Diver: {name}".encode()[:80].ljust(80, b" "))
        f.write(struct.pack("<I", len(tris)))
        for t in tris:
            f.write(struct.pack("<3f", *normal(t)))
            for p in t:
                f.write(struct.pack("<3f", *p))
            f.write(b"\0\0")


def relief(g, scale=4):
    """A picture of a plate from above, lit from the north-west, scale dots a mm."""
    from PIL import Image
    height = np.where(g.any(axis=2), g.shape[2] - np.argmax(g[:, :, ::-1], axis=2), 0).T.astype(float)
    gy, gx = np.gradient(height)
    shade = np.clip(0.36 + 0.08 * height - 0.12 * gx - 0.12 * gy, 0, 1)    # the floor darker than the walls
    rgb = np.stack([shade * 232, shade * 226, shade * 214], axis=2)
    rgb[height == 0] = (12, 18, 24)
    im = Image.fromarray(rgb.astype(np.uint8))
    return im.resize((im.width * scale, im.height * scale), Image.NEAREST)


def preview(path):
    """The six wrecks' main decks and holds, three across, for the web page."""
    from PIL import Image
    tiles = []
    for n in range(len(V.WRECKS)):
        top, hold = relief(plate(n, 0)), relief(plate(n, 1))
        tile = Image.new("RGB", (top.width, top.height + hold.height + 16), (12, 18, 24))
        tile.paste(top, (0, 0))
        tile.paste(hold, (0, top.height + 16))
        tiles.append(tile)
    tw, th, gap = tiles[0].width, tiles[0].height, 40
    sheet = Image.new("RGB", (3 * tw + 4 * gap, 2 * th + 3 * gap), (12, 18, 24))
    for n, t in enumerate(tiles):
        sheet.paste(t, (gap + n % 3 * (tw + gap), gap + n // 3 * (th + gap)))
    sheet.resize((1200, round(1200 * sheet.height / sheet.width)), Image.LANCZOS).save(path, quality=85)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "build", "models")
    os.makedirs(out, exist_ok=True)
    for n, w in enumerate(V.WRECKS):
        main_deck, hold = plate(n, 0), plate(n, 1)
        tris = triangles(main_deck, dy=hold.shape[1] + GAP) + triangles(hold)
        path = os.path.join(out, f"{w['name']}.stl")
        write(path, tris, w["title"].title())
        print(f"{os.path.relpath(path, ROOT)}: {len(tris)} triangles, "
              f"{main_deck.shape[0]} by {2 * main_deck.shape[1] + GAP} by {BASE + WALL} mm")
    preview(os.path.join(out, "wrecks-small.jpg"))
    with zipfile.ZipFile(os.path.join(out, "wake-diver-wrecks.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for w in V.WRECKS:
            z.write(os.path.join(out, f"{w['name']}.stl"), f"wake-diver-{w['name']}.stl")


if __name__ == "__main__":
    main()
