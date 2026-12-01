#!/usr/bin/env python3
"""Draw the web page's chart of the world as dots, 96 across like the game's
picture, from Natural Earth's land at 1:110m (public domain), as world-atlas
publishes it.

    npm install world-atlas@2.0.2 topojson-client@3.1.0
    node -e "const t=require('topojson-client'),w=require('world-atlas/land-110m.json');
      require('fs').writeFileSync('land.geojson',JSON.stringify(t.feature(w,w.objects.land)))"
    python3 tools/world_chart.py land.geojson site/assets/chart.js

Writes the rows of the chart, one string a row, # for land, as a script that
sets window.WAKE_CHART. Latitude 78 north to 62 south, plain equirectangular.
"""
import json
import sys

from PIL import Image, ImageDraw

COLS, NORTH, SOUTH = 96, 78, -62
SCALE = 8                           # draw finer, then count each dot's land
ROWS = round(COLS * (NORTH - SOUTH) / 360 / 0.75)   # dots a little taller than wide, like the 2600's


def main(src, out):
    land = json.load(open(src))
    w, h = COLS * SCALE, ROWS * SCALE
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)

    def xy(lon, lat):
        return (lon + 180) / 360 * w, (NORTH - lat) / (NORTH - SOUTH) * h

    for f in land["features"]:
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for poly in polys:
            d.polygon([xy(*p) for p in poly[0]], fill=255)
            for hole in poly[1:]:
                d.polygon([xy(*p) for p in hole], fill=0)
    small = im.resize((COLS, ROWS), Image.BOX)
    rows = ["".join("#" if small.getpixel((x, y)) > 90 else "." for x in range(COLS)) for y in range(ROWS)]
    with open(out, "w") as f:
        f.write("// The world as dots: tools/world_chart.py, from Natural Earth (public domain).\n")
        f.write(f"window.WAKE_CHART = {{north: {NORTH}, south: {SOUTH}, rows: [\n")
        f.write(",\n".join(f'"{r}"' for r in rows))
        f.write("\n]};\n")
    print("\n".join(rows))


if __name__ == "__main__":
    main(*sys.argv[1:3])
