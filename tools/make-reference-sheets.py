"""Lay the pictures from studio/sheets.py out as one reference sheet per character and per place."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from studio.profiles import CHARACTERS, PLACES
from studio.sheets_views import FACES, PLACE_VIEWS, TURN

INK, SKY, GOLD = (13, 18, 48), (223, 240, 255), (255, 200, 40)


def font(size):
    return ImageFont.truetype(str(ROOT / "assets/fonts/LilitaOne-Regular.ttf"), size)


def wrap(draw, text, face, width):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=face) > width and line:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line]


def sheet(title, text, swatches, rows, out):
    width, pad = 1600, 24
    top = 190
    tall = [round((width - pad * (len(r) + 1)) / len(r) / (r[0][1].width / r[0][1].height)) for r in rows]
    page = Image.new("RGB", (width, top + sum(h + 58 for h in tall) + 10), SKY)
    d = ImageDraw.Draw(page)
    d.text((pad, 18), title, font=font(64), fill=INK)
    for i, line in enumerate(wrap(d, text, font(25), width - 2 * pad - (90 * len(swatches) if swatches else 0))[:3]):
        d.text((pad, 96 + i * 30), line, font=font(25), fill=(50, 60, 100))
    for i, colour in enumerate(swatches):
        d.rounded_rectangle((width - pad - 84 * (len(swatches) - i), 26, width - pad - 84 * (len(swatches) - i) + 70, 96), 14, fill="#" + colour, outline=INK, width=4)
    y = top
    for row, h in zip(rows, tall):
        w = (width - pad * (len(row) + 1)) // len(row)
        for i, (name, image) in enumerate(row):
            x = pad + i * (w + pad)
            page.paste(image.convert("RGB").resize((w, h), Image.LANCZOS), (x, y))
            d.text((x + 4, y + h + 6), name.capitalize(), font=font(26), fill=INK)
        y += h + 58
    out.parent.mkdir(parents=True, exist_ok=True)
    page.save(out, quality=86)


if __name__ == "__main__":
    folder, dest = Path(sys.argv[1]), ROOT / "docs" / "reference"
    load = lambda kind, key, name: (name, Image.open(folder / f"{kind}-{key}-{name}.png"))
    from studio.people import CAST
    for key, about in CHARACTERS.items():
        if (folder / f"cast-{key}-annoyed.png").is_file():
            c = CAST[key]
            sheet(about["name"], about["look"] + ". " + about["use"], [c["skin"], c["hair"], c["shirt"], c["legs"]],
                  [[load("cast", key, n) for n, _ in TURN], [load("cast", key, n) for n, *_ in FACES]], dest / f"cast-{key}.jpg")
    for key, about in PLACES.items():
        if (folder / f"place-{key}-{PLACE_VIEWS[-1][0]}.png").is_file():
            views = [load("place", key, n) for n, *_ in PLACE_VIEWS]
            sheet(key.capitalize(), about, [], [views[:3], views[3:]], dest / f"place-{key}.jpg")
