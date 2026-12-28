"""Draw the picture for sharing (1200 by 675) of found stories into site/cards/: large words, and under them a strip of the old page with the marked line, or a sentence from it when the page is only linked.
tools/pages/build.py starts it when a story is new or its words, its strip or the look have changed; which ones were drawn stands in site/cards/found.json."""
import io, json, re, sys
from pathlib import Path
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[2]; W, H, M = 1200, 675, 56
C = dict(re.findall(r"--(\w+):(#[0-9a-f]{6})", (ROOT / "tools/look.css").read_text()))


def face(name, size, weight):
    f = TTFont(ROOT / f"site/history/fonts/{name}.woff2"); f.flavor = None; b = io.BytesIO(); f.save(b); b.seek(0); t = ImageFont.truetype(b, size); t.set_variation_by_axes([weight]); return t


def lines(d, text, f, width):
    o = [""]
    for w in text.split():
        if o[-1] and d.textlength(o[-1] + " " + w, font=f) > width: o.append(w)
        else: o[-1] = (o[-1] + " " + w).strip()
    return o


for name, s in json.loads(sys.argv[1]).items():
    c = s["share"]; im = Image.new("RGB", (W, H), "white"); d = ImageDraw.Draw(im)
    if "strip" in c:
        old = Image.open(ROOT / s["file"]).convert("RGB").crop(c["strip"]); h = round(old.height * W / old.width); im.paste(old.resize((W, h), Image.LANCZOS), (0, H - h))
    else:
        f = face("besley", 40, 400); L = lines(d, f"“{c['say']}”", f, W - 2 * M); h = 56 * len(L) + 76; d.rectangle([0, H - h, W, H], fill=C["paper"])
        for k, x in enumerate(L): d.text((M, H - h + 78 + k * 56), x, font=f, fill=C["ink"], anchor="ls")
    room = H - h - 24; size = 104
    while True:      # the words as large as they fit above it
        f = face("besley", size, 700); L = c["words"]; top = 92; gap = size * 1.08
        if max(d.textlength(x, font=f) for x in L) <= W - 2 * M and top + gap * len(L) <= room: break
        size -= 2
    top += (room - top - gap * len(L)) / 2      # the words stand in the middle of their room
    d.text((M, 62), s["at"], font=face("public-sans", 32, 500), fill=C["soft"], anchor="ls"); d.text((W - M, 62), s["name"], font=face("besley", 32, 700), fill=C["fire"], anchor="rs")
    for k, x in enumerate(L): d.text((M, top + k * gap + size * .86), x, font=f, fill=C["ink"], anchor="ls")
    o = ROOT / f"site/cards/{name}.png"; im.quantize(200, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(o, optimize=True); print("drawn:", o.name, o.stat().st_size // 1000, "kB")
