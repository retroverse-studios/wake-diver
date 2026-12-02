#!/usr/bin/env python3
"""Make the things to print: the box's back, the cartridge's labels, and
PDFs of them to print at 100%.

    python3 tools/compose_print.py OUT_DIR

Writes, in OUT_DIR:
  box-back.png            the box's back, 1500 by 2000, beside art/box-front.png
  wake-diver-box.pdf      the box's front and back, 5 by 6 2/3 inches a page
  label-front.png         the cartridge's front label, 2 3/4 by 3 3/8 inches
  label-end.png           its end label, 2 3/4 by 9/16 inches
  wake-diver-labels-letter.pdf, wake-diver-labels-a4.pdf
                          both labels with crop marks, on US Letter or A4
  calder-chart.jpg, calder-chart.pdf
                          Calder's chart, the poster, A3, from art/calder-chart.jpg
                          (tools/chart_poster.py), and a small one for the web page
All at 300 dots an inch. The labels have 1/8 inch of bleed round them, as
cartridge makers ask for (AtariAge's custom cartridges, for one); the crop
marks show the trim. The style is tools/compose_box.py's: the same ink,
paper and three rules, in macOS's Helvetica Neue.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from compose_box import AMBER, BLUE, DIM, INK, PAPER, RED, TTC, face  # noqa: E402

DPI = 300
ART = os.path.join(ROOT, "art")
PICS = os.path.join(ROOT, "manual", "pictures")


def font(size, *want):
    return ImageFont.truetype(TTC, size, index=face(*want))


def fit(d, text, start, width, *want):
    size = start
    while d.textlength(text, font=font(size, *want)) > width:
        size -= 2
    return font(size, *want)


def window(path, w, h, focus=0.45, trim=0.06):
    """A painting cut to w by h, its bottom trimmed of the model's scribble."""
    art = Image.open(path).convert("RGB")
    art = art.crop((0, 0, art.width, round(art.height * (1 - trim))))
    s = max(w / art.width, h / art.height)
    art = art.resize((round(art.width * s), round(art.height * s)), Image.LANCZOS)
    cx = art.width // 2
    cy = min(art.height - h // 2, max(h // 2, int(art.height * focus)))
    return art.crop((cx - w // 2, cy - h // 2, cx - w // 2 + w, cy - h // 2 + h))


def rules(d, x0, x1, y, thick, gap):
    for i, c in enumerate((BLUE, AMBER, RED)):
        d.rectangle([x0, y + i * gap, x1, y + i * gap + thick], fill=c)


def wrap(d, text, f, width):
    lines, cur = [], ""
    for word in text.split():
        if cur and d.textlength(cur + " " + word, font=f) > width:
            lines.append(cur)
            cur = word
        else:
            cur = (cur + " " + word).strip()
    return lines + [cur]


def box_back():
    W, H, pad = 1500, 2000, 70
    img = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(img)
    d.text((pad, 60), "RETROVERSE STUDIOS", font=font(34, "Medium"), fill=PAPER)
    d.text((pad, 150), "WAKE DIVER", font=font(120, "Condensed", "Bold"), fill=PAPER)
    rules(d, pad, W - pad, 300, 10, 20)
    story = ("Ruth Calder was the best salvage diver on any coast. She left a chart of six wrecks, "
             "each with a few lines in pencil, and she did not come back from the last. Take her chart, "
             "a boat, a line and one tank of air, and go down after her.")
    f = font(40, "Medium")
    y = 380
    for line in wrap(d, story, f, W - 2 * pad):
        d.text((pad, y), line, font=f, fill=PAPER)
        y += 54
    # six views from the game, one from each wreck
    shots = [("inside", "THE KITTIWAKE"), ("wick-lure", "THE WICK"), ("plenty-weed", "THE PLENTY"),
             ("evensong-fin", "THE EVENSONG"), ("dulcie-woke", "THE DULCIE MAY"), ("noname-depth", "NO NAME")]
    cols, gap = 3, 30
    sw = (W - 2 * pad - (cols - 1) * gap) // cols
    sh = round(sw * 350 / 448)
    y += 40
    for n, (name, label) in enumerate(shots):
        x, yy = pad + n % cols * (sw + gap), y + n // cols * (sh + 70)
        shot = Image.open(os.path.join(PICS, name + ".png")).convert("RGB").resize((sw, sh), Image.LANCZOS)
        img.paste(shot, (x, yy))
        d.rectangle([x, yy, x + sw, yy + sh], outline=DIM, width=2)
        d.text((x, yy + sh + 12), label, font=font(28, "Medium"), fill=AMBER)
    y += 2 * (sh + 70) + 20
    points = ["Six wrecks on Calder's chart, each with its own danger: sharks, the dark, weed, a song, "
              "sleeping sea lions, and corridors that join up wrong.",
              "Find your way through a flooded wreck in first person, deck by deck, with a map of where "
              "you have been.",
              "Every step costs air. Three levels. Her trail ends one of three ways."]
    f = font(36, "Medium")
    for p, c in zip(points, (BLUE, AMBER, RED)):
        d.rectangle([pad, y + 10, pad + 22, y + 32], fill=c)
        for line in wrap(d, p, f, W - 2 * pad - 50):
            d.text((pad + 50, y), line, font=f, fill=PAPER)
            y += 48
        y += 22
    ff = font(30, "Medium")
    for k, (line, col) in enumerate((("1 PLAYER  ·  JOYSTICK  ·  256K CARTRIDGE, 3E", PAPER),
                                     ("© 2026 MICHAEL BORCK  ·  RETROVERSE STUDIOS  ·  WAKE-DIVER.RETROVERSE.STUDIO", DIM),
                                     ("FOR THE ATARI 2600  ·  NOT MADE OR ENDORSED BY ATARI", DIM))):
        b = d.textlength(line, font=ff)
        d.text(((W - b) / 2, H - 190 + 46 * k), line, font=ff, fill=col)
    return img


def label_front():
    """2 3/4 by 3 3/8 inches, with 1/8 inch of bleed all round."""
    bleed = DPI // 8
    W, H = round(2.75 * DPI) + 2 * bleed, round(3.375 * DPI) + 2 * bleed
    img = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(img)
    safe = bleed + DPI // 8                     # keep the type an 1/8 inch inside the trim
    d.text((safe, safe), "RETROVERSE STUDIOS", font=font(26, "Medium"), fill=DIM)
    tf = fit(d, "WAKE DIVER", 160, W - 2 * safe, "Condensed", "Bold")
    tb = d.textbbox((0, 0), "WAKE DIVER", font=tf)
    ty = safe + 44
    d.text((safe, ty - tb[1]), "WAKE DIVER", font=tf, fill=PAPER)
    ry = ty + tb[3] - tb[1] + 22
    rules(d, safe, W - safe, ry, 7, 14)
    top, bottom = ry + 60, H - safe - 70
    img.paste(window(os.path.join(ART, "boxart.png"), W - 2 * safe, bottom - top), (safe, top))
    d.rectangle([safe, top, W - safe, bottom], outline=PAPER, width=3)
    line = "FOR THE ATARI 2600"
    f = font(28, "Medium")
    d.text(((W - d.textlength(line, font=f)) / 2, H - safe - 44), line, font=f, fill=PAPER)
    return img


def label_end():
    """2 3/4 by 9/16 inches, with 1/8 inch of bleed all round: the title as
    it shows on a shelf."""
    bleed = DPI // 8
    W, H = round(2.75 * DPI) + 2 * bleed, round(0.5625 * DPI) + 2 * bleed
    img = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(img)
    rules(d, 0, W, H - bleed - 26, 4, 9)
    tf = fit(d, "WAKE DIVER", 96, W - 2 * bleed - 140, "Condensed", "Bold")
    tb = d.textbbox((0, 0), "WAKE DIVER", font=tf)
    d.text((bleed + 40, (H - 30 - (tb[3] - tb[1])) / 2 - tb[1]), "WAKE DIVER", font=tf, fill=PAPER)
    f = font(22, "Medium")
    d.text((W - bleed - 40, H / 2 - 22), "2600", font=f, fill=AMBER, anchor="rm")
    return img


def crops(d, x, y, w, h, bleed):
    """Crop marks at the trim of a label pasted at x, y with its bleed."""
    L, gap = 60, 12
    for cx, cy in ((x + bleed, y + bleed), (x + w - bleed, y + bleed), (x + bleed, y + h - bleed),
                   (x + w - bleed, y + h - bleed)):
        sx = -1 if cx < x + w / 2 else 1
        sy = -1 if cy < y + h / 2 else 1
        d.line([(cx + sx * (bleed + gap), cy), (cx + sx * (bleed + gap + L), cy)], fill=(0, 0, 0), width=2)
        d.line([(cx, cy + sy * (bleed + gap)), (cx, cy + sy * (bleed + gap + L))], fill=(0, 0, 0), width=2)


def sheet(size, front, end):
    """The labels on a page, twice over, with crop marks and a note."""
    W, H = size
    page = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(page)
    f = font(34, "Medium")
    d.text((150, 150), "WAKE DIVER: CARTRIDGE LABELS", font=font(44, "Condensed", "Bold"), fill=(0, 0, 0))
    d.text((150, 215), "Print at 100% (actual size). Cut on the crop marks. Front 2 3/4 x 3 3/8 in, "
           "end 2 3/4 x 9/16 in.", font=f, fill=(60, 60, 60))
    bleed = DPI // 8
    for k in range(2):
        x = 150 + k * (front.width + 200)
        y = 420
        page.paste(front, (x, y))
        crops(d, x, y, front.width, front.height, bleed)
        y2 = y + front.height + 200
        page.paste(end, (x, y2))
        crops(d, x, y2, end.width, end.height, bleed)
    return page


def main(out):
    os.makedirs(out, exist_ok=True)
    back = box_back()
    back.save(os.path.join(out, "box-back.png"))
    front = Image.open(os.path.join(ART, "box-front.png")).convert("RGB")
    front.save(os.path.join(out, "wake-diver-box.pdf"), resolution=DPI, save_all=True, append_images=[back])
    lf, le = label_front(), label_end()
    lf.save(os.path.join(out, "label-front.png"), dpi=(DPI, DPI))
    le.save(os.path.join(out, "label-end.png"), dpi=(DPI, DPI))
    for name, size in (("letter", (2550, 3300)), ("a4", (2480, 3508))):
        sheet(size, lf, le).save(os.path.join(out, f"wake-diver-labels-{name}.pdf"), resolution=DPI)
    chart = Image.open(os.path.join(ART, "calder-chart.jpg")).convert("RGB")
    chart.save(os.path.join(out, "calder-chart.jpg"), quality=90, dpi=(DPI, DPI))
    chart.save(os.path.join(out, "calder-chart.pdf"), resolution=DPI)
    chart.resize((1400, round(1400 * chart.height / chart.width)), Image.LANCZOS).save(
        os.path.join(out, "calder-chart-small.jpg"), quality=85)
    back.resize((600, 800), Image.LANCZOS).save(os.path.join(out, "box-back-small.jpg"), quality=85)

    print(f"box back, labels and their PDFs in {os.path.relpath(out, ROOT)}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
