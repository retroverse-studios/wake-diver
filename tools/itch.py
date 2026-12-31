#!/usr/bin/env python3
"""Make what an itch.io page needs, in build/itch: `make itch`.

    wake-diver-itch.zip   the browser version, to upload as the HTML game
    cover.png             the cover, 630 by 500
    wake-diver.bin        the cartridge file, to offer as a download
    manual.pdf            the manual, the same
    pictures/             six screenshots

The page is itch/index.html. The player, the cartridge and the manual are the
site's own, so make the site first if they have changed.
"""
import shutil
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SITE, OUT = ROOT / "site", ROOT / "build" / "itch"
TTC = "/System/Library/Fonts/HelveticaNeue.ttc"
SHOTS = ("title", "inside", "jellyfish", "evensong-inside", "chart", "map")


def face(*want):
    for i in range(24):
        try:
            f = ImageFont.truetype(TTC, 40, index=i)
        except OSError:
            break
        if all(w.lower() in f.getname()[1].lower() for w in want):
            return i
    return 0


def cover():
    """The box painting, cropped to the diver, with the title over the dark at its top."""
    w, h, k = 630, 500, 2                      # drawn at twice the size, then brought down
    art = Image.open(ROOT / "art" / "boxart.png").convert("RGB")
    crop_h = round(art.width * h / w)
    top = 18                                   # keeps the shark below the title
    img = art.crop((0, top, art.width, top + crop_h)).resize((w * k, h * k), Image.LANCZOS)
    shade = Image.new("L", (1, h * k), 0)
    for y in range(h * k):
        up, down = max(0, 1 - y / (h * k * 0.40)), max(0, (y / (h * k) - 0.80) / 0.20)
        shade.putpixel((0, y), round(235 * max(up ** 0.8, down * 0.9)))
    img.paste(Image.new("RGB", img.size, (6, 10, 16)), mask=shade.resize(img.size))
    d = ImageDraw.Draw(img)
    size, pad = 300, 28 * k
    while d.textlength("WAKE DIVER", font=ImageFont.truetype(TTC, size, index=face("Condensed", "Bold"))) > w * k - 2 * pad:
        size -= 2
    title = ImageFont.truetype(TTC, size, index=face("Condensed", "Bold"))
    box = d.textbbox((0, 0), "WAKE DIVER", font=title)
    d.text((pad, 24 * k - box[1]), "WAKE DIVER", font=title, fill=(242, 238, 228))
    small = ImageFont.truetype(TTC, 21 * k, index=face("Medium"))
    d.text((pad, h * k - 44 * k), "SIX WRECKS. ONE TANK OF AIR.", font=small, fill=(232, 184, 74))
    right = "ATARI 2600"
    d.text((w * k - pad - d.textlength(right, font=small), h * k - 44 * k), right, font=small, fill=(242, 238, 228))
    img.resize((w, h), Image.LANCZOS).save(OUT / "cover.png", optimize=True)


def main():
    (OUT / "pictures").mkdir(parents=True, exist_ok=True)
    files = {
        "index.html": ROOT / "itch" / "index.html",
        "title.png": SITE / "pictures" / "title.png",
        "wake-diver.bin": SITE / "wake-diver.bin",
        "player/player.js": SITE / "player" / "player.js",
        "player/report-button.js": SITE / "player" / "report-button.js",
        "player/report-worker.js": SITE / "player" / "report-worker.js",
        "player/report.json": SITE / "player" / "report.json",
    }
    with zipfile.ZipFile(OUT / "wake-diver-itch.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for name, path in files.items():
            z.write(path, name)
    for name in ("wake-diver.bin", "manual.pdf"):
        shutil.copyfile(SITE / name, OUT / name)
    for name in SHOTS:                         # 3 times the size, with hard edges
        p = Image.open(SITE / "pictures" / f"{name}.png").convert("RGB")
        k = max(1, round(1280 / p.width))
        p.resize((p.width * k, p.height * k), Image.NEAREST).save(OUT / "pictures" / f"{name}.png", optimize=True)
    cover()
    for p in sorted(OUT.rglob("*")):
        if p.is_file() and not p.name.startswith("._"):
            print(f"{p.stat().st_size:>9}  {p.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
