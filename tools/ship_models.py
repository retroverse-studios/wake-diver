#!/usr/bin/env python3
# /// script
# dependencies = ["manifold3d>=3", "numpy", "pillow"]
# ///
"""Make a 3D-printable model of each of Calder's six ships, twice: as she
was, a waterline model on a plinth, and as a wreck, listing and half sunk in
the sand on the same plinth. Each plinth has a plaque with her name, sea and
year, raised in the game's own letters.

    uv run tools/ship_models.py [out_dir]            (default build/ships)

Writes NAME-ship.stl and NAME-wreck.stl for each wreck, wake-diver-ships.zip
of all twelve, and ships-small.jpg, a picture of them for the web page.

The ships are built from simple solids, joined with manifold3d so that each
model is one closed mesh. They are not to scale with each other: each is
grown by a quarter, or to 170 mm if that is less, to fit a 180 mm bed. Nothing in the game says
how they looked, so they follow the paintings (art/) and Calder's notes:
- the Kittiwake, a little coastal steamer with one tall funnel;
- the Wick, a lighthouse tender, with buoys and a derrick forward;
- the Plenty, a grain ship, hatches the length of her well deck;
- the Evensong, a liner with four funnels;
- the Dulcie May, a two-masted trading schooner with a bowsprit;
- the last, of no known kind, her hull twisting along her length.
All of them print flat, plinth down, with no supports: nothing overhangs
more than a short span.
"""
import math
import os
import struct
import sys
import zipfile

import numpy as np
from manifold3d import CrossSection, Manifold

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import views as V  # noqa: E402

SEG = 40                        # segments round a cylinder
PLINTH_H = 6                    # mm
PLINTH_W = 50
GROW = 1.25                     # the ships are built small and grown to print: by this much,
LONGEST = 170                   # or to this length in mm if that is less, to fit a 180 mm bed


# ------------------------------------------------------------------ parts
def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def post(x, y, z, h, r, r_top=None, lean=0.0, ellipse=1.0):
    """An upright cylinder from (x, y, z), h tall, leaning lean degrees: a
    positive lean takes its top aft (towards -x)."""
    c = Manifold.cylinder(h, r, r if r_top is None else r_top, SEG)
    if ellipse != 1.0:
        c = c.scale([ellipse, 1, 1])
    return c.rotate([0, -lean, 0]).translate([x, y, z])


def spar(a, b, r):
    """A round spar from point a to point b."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    n = float(np.linalg.norm(d))
    c = Manifold.cylinder(n, r, r, 16)
    pitch = math.degrees(math.atan2(math.hypot(d[0], d[1]), d[2]))
    yaw = math.degrees(math.atan2(d[1], d[0]))
    return c.rotate([0, pitch, 0]).rotate([0, 0, yaw]).translate(list(a))


def boat(x, y, z, length, beam):
    """A lifeboat, sitting on a deck at z, sunk a little into it."""
    half = Manifold.sphere(1, 24).scale([length / 2, beam / 2, beam * 0.55])
    return (half ^ box(-length, length, -beam, beam, -0.6, beam)).translate([x, y, z])


class Ship:
    """A hull, L long and B wide, its deck F above the water at its lowest,
    rising by sheer at the ends; stern at -L/2, bow at +L/2. fine: how sharp
    the bow is, 1 full to 3 very fine."""

    def __init__(self, L, B, F, sheer=0.25, fine=1.6, stern=0.10, flare=0.82):
        self.L, self.B, self.F, self.sheer = L, B, F, sheer
        pts = []
        for i in range(61):
            t = i / 60
            pts.append((t * L - L / 2, self.half(t, fine, stern)))
        outline = [(x, -y) for x, y in pts] + [(x, y) for x, y in reversed(pts)]     # anticlockwise
        self.plan = CrossSection([outline]).offset(-0.8)       # what a deckhouse must keep inside
        hull = CrossSection([outline]).extrude(F).refine_to_length(3)

        def shape(v):
            x, y, z = v
            k = z / F
            return [x, y * (flare + (1 - flare) * k), z * (1 + sheer * (2 * x / L) ** 2)]
        self.solid = hull.warp(shape)

    def half(self, t, fine, stern):
        B = self.B / 2
        if t < stern:
            return max(B * math.sqrt(max(0.0, 1 - ((stern - t) / stern) ** 2)), 0.6)
        if t > 0.55:
            return max(B * (1 - ((t - 0.55) / 0.45) ** fine), 0.4)
        return B

    def deck(self, x):
        """The deck's height at x."""
        return self.F * (1 + self.sheer * (2 * x / self.L) ** 2)

    def width(self, x):
        return 2 * self.half((x + self.L / 2) / self.L, 1.6, 0.10)

    def on(self, part, x):
        """Set a part, built from z = 0, on the deck at x, sunk a little into it."""
        return part.translate([0, 0, self.deck(x) - 0.6])

    def house(self, x0, x1, w, h, z=None):
        """A deckhouse from x0 to x1, w wide and h tall, on the deck (or at z)."""
        base = min(self.deck(x0), self.deck(x1)) - 0.6 if z is None else z
        return box(x0, x1, -w / 2, w / 2, base, base + h) ^ self.plan.extrude(200).translate([0, 0, -50])

    def add(self, *parts):
        for p in parts:
            self.solid = self.solid + p
        return self


def kittiwake():
    s = Ship(118, 20, 9, sheer=0.35, fine=1.7)
    s.add(s.house(40, 56, 14, 5.0),                         # forecastle
          s.house(-12, 16, 13, 6), s.house(-6, 10, 11, 12),   # midships house, bridge
          s.house(-52, -36, 15, 4.5))                         # poop
    s.add(post(-1, 0, s.deck(0) + 10, 24, 3.4, 3.2, lean=8, ellipse=1.25))
    s.add(post(30, 0, s.deck(30) - 1, 44, 1.1, 0.8, lean=4), post(-30, 0, s.deck(-30) - 1, 36, 1.1, 0.8, lean=4))
    for y in (-5.5, 5.5):
        s.add(boat(-14, y, s.deck(-14) + 5.5, 11, 3.6))
    return s


def wick():
    s = Ship(110, 22, 9.5, sheer=0.3, fine=1.5)
    s.add(s.house(-24, 6, 15, 6), s.house(-14, 0, 12, 12),  # house and bridge, aft of midships
          s.house(-50, -38, 16, 4))
    s.add(post(-18, 0, s.deck(-18) + 10, 20, 3.6, 3.4, lean=6, ellipse=1.2))
    mast = post(22, 0, s.deck(22) - 1, 42, 1.3, 0.9)
    s.add(mast, spar((22, 0, s.deck(22) + 6), (44, 0, s.deck(22) + 22), 0.9))    # the derrick
    for x, y in ((34, -4.5), (31, 5)):                                           # buoys on the foredeck
        s.add(Manifold.sphere(3.6, 32).scale([1, 1, 1.25]).translate([x, y, s.deck(x) + 3.2]))
    s.add(post(-6, 0, s.deck(-6) + 10.8, 4.6, 2.4))         # the lens's lantern on the bridge
    return s


def plenty():
    s = Ship(150, 20, 9, sheer=0.25, fine=2.0)
    s.add(s.house(56, 72, 14, 5),                            # forecastle
          s.house(-8, 10, 15, 7), s.house(-4, 8, 12, 13),     # midships bridge
          s.house(-73, -46, 16, 6), s.house(-70, -56, 13, 10))
    for x in (40, 24, -20, -34):                             # grain hatches
        s.add(s.house(x - 5, x + 5, 10, 2.2))
    s.add(post(-62, 0, s.deck(-62) + 9, 18, 3.0, 2.8, lean=8, ellipse=1.25))
    for x in (32, -27):
        s.add(post(x, 0, s.deck(x) - 1, 34, 1.1, 0.8))
        s.add(spar((x, 0, s.deck(x) + 4), (x + (9 if x > 0 else -9), 0, s.deck(x) + 15), 0.7))
    return s


def evensong():
    s = Ship(158, 20, 12, sheer=0.12, fine=2.2, stern=0.08)
    s.add(s.house(-56, 52, 15, 5), s.house(-48, 44, 13, 10), s.house(-38, 34, 11, 15),
          s.house(26, 36, 12, 18))                          # three decks of house, and the bridge
    for x in (22, 6, -10, -26):                              # four funnels
        s.add(post(x, 0, s.deck(x) + 14, 18, 3.2, 3.0, lean=6, ellipse=1.3))
    for x in (60, -64):
        s.add(post(x, 0, s.deck(x) - 1, 30, 1.0, 0.7, lean=4))
    for x in (-32, -18, -4, 10):
        for y in (-6.6, 6.6):
            s.add(boat(x, y, s.deck(x) + 9.4, 8, 2.6))
    return s


def dulcie():
    s = Ship(112, 22, 8, sheer=0.55, fine=1.5, stern=0.14, flare=0.75)
    s.add(s.house(-34, -18, 10, 5), s.house(12, 22, 8, 4))  # her cabin and the forward house
    fore, main = (26, 0, s.deck(26) - 1), (-12, 0, s.deck(-12) - 1)
    s.add(post(*fore, 70, 1.3, 0.8, lean=4), post(*main, 76, 1.4, 0.8, lean=4))
    s.add(spar((52, 0, s.deck(52) - 1), (78, 0, s.deck(52) + 7), 1.0))         # the bowsprit
    for (x, y, z), length in ((fore, 30), (main, 40)):
        s.add(spar((x - 1, 0, z + 9), (x - length, 0, z + 11), 0.8))          # booms
        s.add(spar((x - 1, 0, z + 48), (x - length * 0.6, 0, z + 60), 0.7))   # gaffs
    s.add(s.house(-56, -50, 6, 6))                          # the wheel's box
    return s


def noname():
    """No ship of this shape was ever registered: the hull twists and bends
    along its length, and there is a door, lit, where no door should be."""
    s = Ship(140, 22, 11, sheer=0.1, fine=1.3, flare=0.7)
    top = s.house(-40, 30, 14, 12) + s.house(-30, 10, 10, 26) + s.house(-20, 0, 6, 40)
    top = top - box(-8, -2, -8, -4, s.deck(0) + 1, s.deck(0) + 9)                  # the door
    s.add(top, post(-10, 0, s.deck(0) + 38, 22, 1.4, 0.3))                          # its spire
    for x in (48, -58):
        s.add(s.house(x - 6, x + 6, 12, 6))

    def bend(v):
        x, y, z = v
        t = (x + 70) / 140
        a = math.radians(26 * (t - 0.5))                    # a twist along her length
        y2, z2 = y * math.cos(a) - (z - 6) * math.sin(a), y * math.sin(a) + (z - 6) * math.cos(a) + 6
        return [x, y2 + 6 * math.sin(math.pi * t * 1.5), z2]     # and a bend in her line
    s.solid = s.solid.refine_to_length(4).warp(bend)
    return s


SHIPS = [kittiwake, wick, plenty, evensong, dulcie, noname]
# for each: sea, year
FACTS = [("CORAL SEA", "1931"), ("NORTH ATLANTIC", "1958"), ("MEDITERRANEAN", "1949"), ("INDIAN OCEAN", "1924"),
         ("GALAPAGOS", "1912"), ("SOUTHERN OCEAN", "ON NO LIST")]


# ------------------------------------------------------------------ the plinth
def letters(text, dot, x, y, z, h):
    """text in the game's letters, dot mm a dot, its top left at x, y, raised h
    from z. Each row's run of dots is one block."""
    dots = V.text_dots(text, 0, 0)
    out = []
    for row in sorted({r for _, r in dots}):
        xs = sorted(c for c, r in dots if r == row)
        run = [xs[0]]
        for c in xs[1:] + [None]:
            if c is not None and c == run[-1] + 1:
                run.append(c)
                continue
            out.append(box(x + run[0] * dot, x + (run[-1] + 1) * dot, y - (row + 1) * dot, y - row * dot, z - 0.2,
                           z + h))
            if c is not None:
                run = [c]
    return Manifold.batch_boolean(out, __import__("manifold3d").OpType.Add) if out else Manifold()


def plinth(length, name, sea, year):
    """The plinth, length long, its top at z = PLINTH_H, with the plaque on
    the front half: the ship's name, and her sea and year."""
    base = CrossSection.square([length - 8, PLINTH_W - 8], True).offset(4, CrossSection.JoinType.Round if hasattr(
        CrossSection, "JoinType") else 2)
    body = base.extrude(PLINTH_H, scale_top=[1 - 3 / length, 1 - 3 / PLINTH_W])
    plate_w = max(V.dots_wide(name) * 1.4, V.dots_wide(f"{sea} . {year}") * 0.9) + 8
    y_front = -PLINTH_W / 2 + 4
    plate = box(-plate_w / 2, plate_w / 2, y_front, y_front + 14, PLINTH_H - 0.2, PLINTH_H + 0.6)
    body = body + plate
    body = body + letters(name, 1.4, -V.dots_wide(name) * 0.7, y_front + 12.5, PLINTH_H + 0.6, 0.8)
    line = f"{sea} . {year}"
    body = body + letters(line, 0.9, -V.dots_wide(line) * 0.45, y_front + 4.8, PLINTH_H + 0.6, 0.8)
    return body


def model(n, wreck):
    s = SHIPS[n]()
    ship = s.solid
    (x0, y0, z0, x1, y1, z1) = ship.bounding_box()
    grow = min(GROW, LONGEST / (x1 - x0))
    ship = ship.scale([grow, grow, grow])
    (x0, y0, z0, x1, y1, z1) = ship.bounding_box()
    length = x1 - x0 + 6
    w = V.WRECKS[n]
    name = "NO NAME" if w["name"] == "noname" else w["title"]
    base = plinth(length, name, *FACTS[n])
    sit = PLINTH_H + 0.6                                     # for the wreck: the sand's top, about
    y_ship = 9
    if not wreck:
        ship = ship.translate([-(x0 + x1) / 2, y_ship, PLINTH_H - 0.4])     # into the plinth a little
        return base + ship
    # the wreck: she lists to port, her bow down, half in a bank of sand
    ship = ship.translate([-(x0 + x1) / 2, 0, 0]).rotate([-24, 0, 0]).rotate([0, 5, 0])
    ship = ship.translate([0, y_ship + 1, sit - s.F * grow * 0.9])
    sand = Manifold.sphere(1, 64).scale([length / 2 - 2, 15, 7]).translate([0, y_ship, PLINTH_H - 1])
    ship = ship.trim_by_plane([0, 0, 1], PLINTH_H)
    return base + sand.trim_by_plane([0, 0, 1], PLINTH_H - 1) + ship


# ------------------------------------------------------------------ output
def write_stl(path, m, name):
    mesh = m.to_mesh()
    v = np.array(mesh.vert_properties, dtype=np.float32)[:, :3]
    t = np.array(mesh.tri_verts, dtype=np.int64)
    a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]
    n = np.cross(b - a, c - a)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(len(t), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = n, np.stack([a, b, c], axis=1)
    with open(path, "wb") as f:
        f.write(f"Wake Diver: {name}".encode()[:80].ljust(80, b" "))
        f.write(struct.pack("<I", len(t)))
        f.write(rec.tobytes())
    return v, t


def render(v, t, size=(520, 300), view=(145, 55)):
    """A quick picture of a mesh: lit, from the front and above, in a z-buffer."""
    from PIL import Image
    az, el = (math.radians(a) for a in view)
    rz = np.array([[math.cos(az), -math.sin(az), 0], [math.sin(az), math.cos(az), 0], [0, 0, 1]])
    rx = np.array([[1, 0, 0], [0, math.cos(el), -math.sin(el)], [0, math.sin(el), math.cos(el)]])
    p = v @ rz.T @ rx.T
    lo, hi = p.min(0), p.max(0)
    s = min((size[0] - 20) / (hi[0] - lo[0]), (size[1] - 20) / (hi[1] - lo[1]))
    px = (p[:, 0] - lo[0]) * s + (size[0] - (hi[0] - lo[0]) * s) / 2
    py = (p[:, 1] - lo[1]) * s + (size[1] - (hi[1] - lo[1]) * s) / 2       # screen y runs down
    depth = p[:, 2]
    zbuf = np.full(size[::-1], -1e9)
    img = np.zeros(size[::-1] + (3,))
    nrm = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
    light = np.array([-0.4, 0.5, 0.75])
    light /= np.linalg.norm(light)
    shade = np.clip(nrm @ light, 0, 1) * 0.75 + 0.2
    for i in range(len(t)):
        xs, ys, zs = px[t[i]], py[t[i]], depth[t[i]]
        x0, x1 = int(max(xs.min(), 0)), int(min(xs.max() + 1, size[0]))
        y0, y1 = int(max(ys.min(), 0)), int(min(ys.max() + 1, size[1]))
        if x1 <= x0 or y1 <= y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        d = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
        if abs(d) < 1e-9:
            continue
        w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / d
        w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / d
        w2 = 1 - w0 - w1
        inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        z = w0 * zs[0] + w1 * zs[1] + w2 * zs[2]
        sub = zbuf[y0:y1, x0:x1]
        upd = inside & (z > sub)
        sub[upd] = z[upd]
        img[y0:y1, x0:x1][upd] = shade[i]
    out = np.where(zbuf[..., None] > -1e9, img * np.array([232, 224, 208]), np.array([12, 18, 24]))
    return Image.fromarray(out.astype(np.uint8)).transpose(Image.FLIP_LEFT_RIGHT)     # the projection mirrors


def main():
    from PIL import Image
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "build", "ships")
    os.makedirs(out, exist_ok=True)
    pictures, names = [], []
    for n, w in enumerate(V.WRECKS):
        for wreck in (False, True):
            m = model(n, wreck)
            kind = "wreck" if wreck else "ship"
            path = os.path.join(out, f"{w['name']}-{kind}.stl")
            v, t = write_stl(path, m, f"{w['title'].title()}, {kind}")
            x0, y0, z0, x1, y1, z1 = m.bounding_box()
            print(f"{os.path.relpath(path, ROOT)}: {len(t)} triangles, {x1 - x0:.0f} by {y1 - y0:.0f} by "
                  f"{z1 - z0:.0f} mm, {m.volume() / 1000:.0f} cm3, genus {m.genus()}")
            pictures.append(render(v, t))
            names.append(path)
    tw, th = pictures[0].size
    sheet = Image.new("RGB", (4 * tw, 3 * th), (12, 18, 24))
    for k, im in enumerate(pictures):
        sheet.paste(im, (k % 4 * tw, k // 4 * th))
    sheet.save(os.path.join(out, "ships-small.jpg"), quality=85)
    with zipfile.ZipFile(os.path.join(out, "wake-diver-ships.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for p in names:
            z.write(p, "wake-diver-" + os.path.basename(p))


if __name__ == "__main__":
    main()
