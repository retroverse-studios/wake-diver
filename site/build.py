#!/usr/bin/env python3
"""Builds the web page's generated parts.

    make site        (which runs make, tools/manual_pictures.py and this)

Writes site/manual.html from MANUAL.md, copies in the manual's pictures and
the cartridge, and makes the paintings the size the page shows them. The
page itself, site/index.html, is written by hand. The browser player in
site/player is built separately: site/player-src, `npm install && npm run build`.
"""
import os
import re
import shutil
import sys

import markdown

SITE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SITE)

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Wake Diver manual</title>
<meta name="description" content="The instruction booklet for Wake Diver, a first-person salvage game for the Atari 2600: the story, the chart of wrecks, the controls and the creatures.">
<link rel="icon" href="assets/icon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Big+Shoulders+Display:wght@800;900&family=Caveat:wght@500&family=IBM+Plex+Mono:wght@400;600&display=swap">
<link rel="stylesheet" href="assets/site.css">
</head>
<body>
<header class="bar solid"><div class="wrap">
  <a class="brand" href="./">Wake Diver</a>
  <nav>
    <a href="./#play">Play</a>
    <a href="./#chart">The chart</a>
    <a href="manual.html" aria-current="page">Manual</a>
    <a href="./#download">Download</a>
  </nav>
</div></header>
<main class="manual">
<a class="pdf" href="manual.pdf" download>Download the manual (PDF)</a>
{body}
</main>
<footer><div class="wrap">
  <p>Story, text and paintings © Michael Borck, CC BY-NC-SA 4.0. Code under the MIT licence. Atari and Atari 2600 are trademarks of Atari Interactive, Inc. This is an independent project, not made or endorsed by Atari.</p>
  <p><a href="https://retroverse.studio">RetroVerse Studios</a></p>
</div></footer>
</body>
</html>
"""

ART = {                                 # painting: (page file, width, trim off the bottom)
    "poster.png": ("poster.jpg", 1344, 0.0),
    "box-front.png": ("box-front.jpg", 900, 0.0),
    "wreck-kittiwake.png": ("wreck-kittiwake.jpg", 900, 0.06),
    "wreck-wick.png": ("wreck-wick.jpg", 900, 0.06),
    "wreck-plenty.png": ("wreck-plenty.jpg", 900, 0.06),
    "wreck-evensong.png": ("wreck-evensong.jpg", 900, 0.06),
    "wreck-dulcie.png": ("wreck-dulcie.jpg", 900, 0.06),
    "wreck-noname.png": ("wreck-noname.jpg", 900, 0.06),
}


def manual_page():
    text = open(os.path.join(ROOT, "MANUAL.md"), encoding="utf-8").read()
    text = re.sub(r"<!--.*?-->\n*", "", text, flags=re.S)        # notes for the author
    text = text.replace("manual/pictures/", "pictures/").replace("art/box-front.png", "art/box-front.jpg")
    body = markdown.markdown(text, extensions=["tables"], output_format="html")
    return PAGE.replace("{body}", body)


def art(src, dst, width, trim):
    """A painting, at the size the page shows it, as a JPEG. The model leaves
    a scribble like a signature in a bottom corner, and trim cuts it off."""
    from PIL import Image
    im = Image.open(src).convert("RGB")
    im = im.crop((0, 0, im.width, round(im.height * (1 - trim))))
    im.thumbnail((width, width * 4), Image.LANCZOS)
    im.save(dst, quality=84, optimize=True, progressive=True)
    return im.size


def main():
    os.makedirs(os.path.join(SITE, "art"), exist_ok=True)
    os.makedirs(os.path.join(SITE, "pictures"), exist_ok=True)
    for src, (dst, width, trim) in ART.items():
        size = art(os.path.join(ROOT, "art", src), os.path.join(SITE, "art", dst), width, trim)
        print(f"art/{dst}: {size[0]} by {size[1]}")
    with open(os.path.join(SITE, "manual.html"), "w", encoding="utf-8") as f:
        f.write(manual_page())
    pics = os.path.join(ROOT, "manual", "pictures")
    n = 0
    for name in sorted(os.listdir(pics)):
        if name.endswith(".png") and not name.startswith("._"):
            shutil.copyfile(os.path.join(pics, name), os.path.join(SITE, "pictures", name))
            n += 1
    shutil.copyfile(os.path.join(ROOT, "manual", "dive.gif"), os.path.join(SITE, "pictures", "dive.gif"))
    rom = os.path.join(ROOT, "build", "wake-diver.bin")
    if not os.path.exists(rom) or os.path.getsize(rom) != 262144:
        sys.exit(f"{rom}: build the game first, and it must be 262,144 bytes")
    shutil.copyfile(rom, os.path.join(SITE, "wake-diver.bin"))
    print(f"manual.html, {n} pictures, dive.gif, wake-diver.bin")


if __name__ == "__main__":
    main()
