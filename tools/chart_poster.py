#!/usr/bin/env python3
"""Draw Calder's chart as a poster: the world's coasts in ink on old folded
chart paper, her six marks with her pencil notes, and a painting of each
wreck along the bottom.

    curl -LO https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_land.geojson
    python3 tools/chart_poster.py ne_50m_land.geojson art/calder-chart.jpg

The coasts are Natural Earth's land at 1:50m (public domain). The paper is
art/chart-paper.png and the paintings art/wreck-*.png (art/README.md says how
they were made). The marks are where the web page and the game put them
(tools/views.py, CALDER). A3 at 300 dots an inch, landscape: 4961 by 3508.
Uses macOS's fonts through Pillow.
"""
import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from shapely.geometry import shape
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import views as V  # noqa: E402

W, H = 4961, 3508
NORTH, SOUTH = 78, -64
X0, Y0, X1 = 230, 470, W - 230
Y1 = Y0 + round((X1 - X0) * (NORTH - SOUTH) / 360)
INK, SEPIA, SEA, RED, LEAD = (38, 30, 24), (120, 78, 40), (52, 84, 104), (150, 34, 28), (70, 70, 74)
FONTS = "/System/Library/Fonts/Supplemental/"

# Each wreck: the line under its painting, her note (shortened from the
# manual's), and where her pencil writes beside the mark, in dots.
WRECKS = [
    ("Coral Sea · coastal steamer · 1931 · 30 m", "Pay chest still aboard. Take the harpoon.", (80, 20)),
    ("North Atlantic · lighthouse tender · 1958 · 60 m", "Black as a pocket. When you see its light, put yours out.",
     (60, 10)),
    ("Mediterranean · grain ship · 1949 · 40 m", "The way you came in may not be there when you turn back.",
     (-120, -175)),
    ("Indian Ocean · liner · 1924 · 55 m", "You will not hear the shark. Look.", (60, 20)),
    ("Pacific, the Galápagos · schooner · 1912 · 25 m", "Walk soft. One wakes, they all wake.", (-330, 50)),
    ("Southern Ocean · on no list · depth ?", "Corridors that join up wrong. Going down at first light.",
     (-620, -230)),
]


def font(name, size, index=0):
    path = name if name.startswith("/") else FONTS + name
    return ImageFont.truetype(path, size, index=index)


def face(name, size, want):
    """A face of a .ttc by its style's name, e.g. Italic."""
    for i in range(12):
        try:
            f = font(name, size, i)
        except OSError:
            break
        if f.getname()[1].lower() == want.lower():
            return f
    return font(name, size)


def xy(lon, lat):
    return X0 + (lon + 180) / 360 * (X1 - X0), Y0 + (NORTH - lat) / (NORTH - SOUTH) * (Y1 - Y0)


def rings(geom):
    """The outlines of a polygon or several, as lists of points on the poster."""
    polys = getattr(geom, "geoms", [geom])
    for p in polys:
        if p.is_empty:
            continue
        yield [xy(*c) for c in p.exterior.coords]
        for hole in p.interiors:
            yield [xy(*c) for c in hole.coords]


def paper():
    im = Image.open(os.path.join(ROOT, "art", "chart-paper.png")).convert("RGB")
    return im.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.2))


def ink(base, layer):
    """Lay an ink layer on the paper, darkening it as ink does."""
    return Image.alpha_composite(base.convert("RGBA"), layer).convert("RGB")


def coasts(base, land):
    clip = shape({"type": "Polygon", "coordinates": [[(-180, SOUTH), (180, SOUTH), (180, NORTH),
                                                       (-180, NORTH), (-180, SOUTH)]]})
    land = land.intersection(clip)
    big = unary_union([p for p in getattr(land, "geoms", [land]) if p.area > 3])     # not round every islet
    layer = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(layer)
    for dist, alpha in ((2.6, 40), (1.7, 60), (1.0, 85), (0.45, 110)):     # the water lines along the coasts
        for ring in rings(big.buffer(dist, 6).intersection(clip)):
            d.line(ring, fill=SEA + (alpha,), width=3)
    mask = Image.new("L", (W, H))
    m = ImageDraw.Draw(mask)
    for ring in rings(land):
        m.polygon(ring, fill=255)
    for p in getattr(land, "geoms", [land]):                # lakes and holes back to paper
        for hole in p.interiors:
            m.polygon([xy(*c) for c in hole.coords], fill=0)
    wash = Image.new("RGBA", (W, H), SEPIA + (70,))
    hatch = Image.new("RGBA", (W, H))
    hd = ImageDraw.Draw(hatch)
    for k in range(-H, W, 16):
        hd.line([(k, H), (k + H, 0)], fill=SEPIA + (90,), width=2)
    layer.paste(wash, (0, 0), mask)
    layer = Image.alpha_composite(layer, Image.composite(hatch, Image.new("RGBA", (W, H)), mask))
    d = ImageDraw.Draw(layer)
    for ring in rings(land):
        d.line(ring, fill=INK + (230,), width=4)
    return ink(base, layer)


def graticule(base):
    layer = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(layer)
    small = face("Baskerville.ttc", 40, "Italic")
    for lon in range(-150, 180, 30):
        x, _ = xy(lon, 0)
        for y in range(Y0, Y1, 24):
            d.line([(x, y), (x, min(y + 12, Y1))], fill=INK + (70,), width=2)
        label = f"{abs(lon)}°{'E' if lon > 0 else 'W' if lon < 0 else ''}"
        d.text((x, Y1 + 40), label, font=small, fill=INK + (200,), anchor="mt")
    for lat in range(-60, 80, 30):
        _, y = xy(0, lat)
        for x in range(X0, X1, 24):
            d.line([(x, y), (min(x + 12, X1), y)], fill=INK + ((110,) if lat == 0 else (70,)), width=2)
        label = "EQUATOR" if lat == 0 else f"{abs(lat)}°{'N' if lat > 0 else 'S'}"
        d.text((X0 - 30, y), label if lat else "0°", font=small, fill=INK + (200,), anchor="rm")
    # the frame: a double rule, with bars every 10 degrees between
    d.rectangle([X0 - 22, Y0 - 22, X1 + 22, Y1 + 22], outline=INK + (230,), width=4)
    d.rectangle([X0, Y0, X1, Y1], outline=INK + (230,), width=3)
    for lon in range(-180, 180, 10):
        if lon // 10 % 2:
            continue
        a, _ = xy(lon, 0)
        b, _ = xy(lon + 10, 0)
        d.rectangle([a, Y0 - 20, b, Y0 - 2], fill=INK + (200,))
        d.rectangle([a, Y1 + 2, b, Y1 + 20], fill=INK + (200,))
    for lat in range(SOUTH, NORTH, 10):
        if (lat - SOUTH) // 10 % 2:
            continue
        _, a = xy(0, min(lat + 10, NORTH))
        _, b = xy(0, lat)
        d.rectangle([X0 - 20, a, X0 - 2, b], fill=INK + (200,))
        d.rectangle([X1 + 2, a, X1 + 20, b], fill=INK + (200,))
    return ink(base, layer)


def rose(base, lon, lat, r):
    """A compass rose, with its rhumb lines across the whole chart."""
    cx, cy = xy(lon, lat)
    layer = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(layer)
    for k in range(32):
        a = k * math.pi / 16
        far = 6000
        d.line([(cx, cy), (cx + far * math.sin(a), cy - far * math.cos(a))],
               fill=(RED if k % 4 == 0 else INK) + (45 if k % 4 == 0 else 28,), width=2)
    sea = Image.new("L", (W, H))                             # the rhumbs stop at the frame
    ImageDraw.Draw(sea).rectangle([X0, Y0, X1, Y1], fill=255)
    layer = Image.composite(layer, Image.new("RGBA", (W, H)), sea)
    d = ImageDraw.Draw(layer)
    for rr, w in ((r * 1.05, 4), (r * 0.98, 2), (r * 0.42, 3)):
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=INK + (220,), width=w)
    for k in range(64):                                     # degree ticks
        a = k * math.pi / 32
        r0 = r * (0.9 if k % 2 else 0.86)
        d.line([(cx + r0 * math.sin(a), cy - r0 * math.cos(a)), (cx + r * 0.98 * math.sin(a),
                                                               cy - r * 0.98 * math.cos(a))],
               fill=INK + (200,), width=2)
    for k, (length, width) in sorted(enumerate([(1.0, 0.13), (0.55, 0.08), (0.75, 0.10), (0.55, 0.08)] * 4),
                                     key=lambda kv: -kv[1][0]):
        a = k * math.pi / 8
        tip = (cx + r * length * math.sin(a), cy - r * length * math.cos(a))
        for side, colour in ((1, INK + (235,)), (-1, (236, 222, 196, 255))):
            sa = a + side * math.pi / 2
            wing = (cx + r * width * math.sin(sa), cy - r * width * math.cos(sa))
            d.polygon([(cx, cy), wing, tip], fill=colour, outline=INK + (235,))
    d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=RED + (255,))
    d.text((cx, cy - r * 1.18), "N", font=font("Didot.ttc", 110), fill=INK + (240,), anchor="ms")
    return ink(base, layer)


def marks(base):
    layer = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(layer)
    num = font("Didot.ttc", 64)
    pencil = font("Bradley Hand Bold.ttf", 58)
    note = font("Bradley Hand Bold.ttf", 44)
    for n, ((name, lon, lat), (line, said, (dx, dy))) in enumerate(zip(V.CALDER, WRECKS)):
        x, y = xy(lon, lat)
        for rr, w in ((40, 6), (52, 3)):
            d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=RED + (235,), width=w)
        d.line([(x - 26, y - 26), (x + 26, y + 26)], fill=RED + (235,), width=6)
        d.line([(x - 26, y + 26), (x + 26, y - 26)], fill=RED + (235,), width=6)
        d.text((x + 50, y - 50), str(n + 1), font=num, fill=RED + (240,), anchor="ls")
        title = "No name" if n == 5 else name.title()
        d.text((x + dx, y + dy), title, font=pencil, fill=LEAD + (215,))
        depth = line.split(" · ")[-1]
        d.text((x + dx, y + dy + 70), depth if n < 5 else "depth ?", font=note, fill=LEAD + (200,))
        if n == 5:
            d.text((x + dx, y + dy + 130), "going down at first light", font=note, fill=LEAD + (200,))
    return ink(base, layer)


def title(base):
    layer = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(layer)
    big = font("Copperplate.ttc", 190)
    sub = face("Baskerville.ttc", 64, "Italic")
    hand = font("Bradley Hand Bold.ttf", 60)
    cx = W / 2
    d.text((cx, 230), "CALDER'S CHART", font=big, fill=INK + (240,), anchor="ms")
    d.text((cx, 330), "of six wrecks, marked in the order she dived them", font=sub, fill=INK + (220,),
           anchor="ms")
    w = d.textlength("CALDER'S CHART", font=big) / 2 + 80
    for k, yy in enumerate((120, 360)):
        d.line([(cx - w, yy), (cx + w, yy)], fill=INK + (200,), width=4 if k else 3)
    d.text((X0, 150), "R. Calder, salvage", font=hand, fill=LEAD + (210,))
    d.text((X1, 150), "keep this dry", font=hand, fill=LEAD + (200,), anchor="ra")
    return ink(base, layer)


def legend(base):
    """A painting of each wreck along the bottom, framed, with her name, the
    facts and Calder's note."""
    top, gap = Y1 + 140, 40
    pw = (X1 - X0 - 5 * gap) // 6
    ph = round(pw * 0.78)
    out = base.copy()
    layer = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(layer)
    name = font("Didot.ttc", 64)
    facts = face("Baskerville.ttc", 38, "Italic")
    hand = font("Bradley Hand Bold.ttf", 46)
    for n, (w, (line, said, _)) in enumerate(zip(V.WRECKS, WRECKS)):
        x = X0 + n * (pw + gap)
        im = Image.open(os.path.join(ROOT, "art", f"wreck-{w['name']}.png")).convert("RGB")
        im = im.crop((0, 0, im.width, round(im.height * 0.94)))         # the model's scribble
        scale = max(pw / im.width, ph / im.height)
        im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
        im = im.crop(((im.width - pw) // 2, (im.height - ph) // 2, (im.width - pw) // 2 + pw,
                      (im.height - ph) // 2 + ph))
        sepia = Image.blend(im, Image.new("RGB", im.size, (205, 180, 140)), 0.18)
        out.paste(sepia, (x, top))
        d.rectangle([x - 10, top - 10, x + pw + 10, top + ph + 10], outline=INK + (230,), width=4)
        d.rectangle([x, top, x + pw, top + ph], outline=INK + (230,), width=2)
        d.ellipse([x - 34, top - 34, x + 34, top + 34], fill=(236, 222, 196, 255), outline=RED + (240,), width=5)
        d.text((x, top + 4), str(n + 1), font=name, fill=RED + (250,), anchor="mm")
        label = "No name" if n == 5 else w["title"].title()
        d.text((x + pw / 2, top + ph + 70), label, font=name, fill=INK + (240,), anchor="ms")
        d.text((x + pw / 2, top + ph + 125), line, font=facts, fill=INK + (220,), anchor="ms")
        words, lines, cur = said.split(), [], ""
        for word in words:
            if d.textlength(cur + " " + word, font=hand) > pw - 20 and cur:
                lines.append(cur)
                cur = word
            else:
                cur = (cur + " " + word).strip()
        lines.append(cur)
        for k, text in enumerate(lines):
            d.text((x + pw / 2, top + ph + 200 + k * 58), text, font=hand, fill=LEAD + (215,), anchor="ms")
    small = face("Baskerville.ttc", 32, "Italic")
    d.text((W / 2, H - 70), "WAKE DIVER, for the Atari 2600 · RetroVerse Studios · coastlines from Natural Earth · "
           "story and art © Michael Borck, CC BY-NC-SA 4.0", font=small, fill=INK + (190,), anchor="ms")
    return ink(out, layer)


def main(src, dst):
    land = unary_union([shape(f["geometry"]) for f in json.load(open(src))["features"]])
    im = paper()
    im = coasts(im, land)
    im = graticule(im)
    im = rose(im, -140, -38, 230)
    im = marks(im)
    im = title(im)
    im = legend(im)
    im.save(dst, quality=92, dpi=(300, 300))
    print(f"{dst}: {W} by {H}, A3 at 300 dots an inch")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
