"""Draw the pictures for link previews (1200 by 630, one for each kind of page, each with the name of the site) and the icon, into site/cards/.
tools/pages/build.py starts it when the name, the count, the colours or the first thing on the front page has changed. No browser: Pillow draws, with the site's own typefaces.
By hand: uv run --no-project --with pillow,fonttools,brotli,pyyaml python tools/site/cards.py '<the words, as in site/cards/made.json>'"""
import io, json, re, sys
from pathlib import Path
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "site/cards"; sys.path.insert(0, str(ROOT / "tools/tree"))
import build as B
W, H, X = 1200, 630, 2      # drawn twice as large, then made smaller
want = json.loads(sys.argv[1]); nodes = B.read(); N = {n["id"]: n for n in nodes}
look = (ROOT / "tools/look.css").read_text(); C = dict(re.findall(r"--(\w+):(#[0-9a-f]{6})", look))      # the site's colours, from the one place where they stand
WHITE, BLACK, FIRE, GREY = "#ffffff", C["ink"], C["fire"], C["soft"]


def face(name, size, weight):
    f = TTFont(ROOT / f"site/history/fonts/{name}.woff2"); f.flavor = None; b = io.BytesIO(); f.save(b); b.seek(0); t = ImageFont.truetype(b, int(size * X)); t.set_variation_by_axes([weight]); return t
heavy, bold, plain, sans = (lambda s: face("besley", s, 700)), (lambda s: face("besley", s, 700)), (lambda s: face("besley", s, 400)), (lambda s: face("public-sans", s, 400))


def say(d, way, top, size, width=1088, gap=1.24):
    """The way back to fire as one sentence, as on the front page: the things heavy, the last one red."""
    W_ = want["says"]; up = lambda t: t[0].upper() + t[1:]; bits = []
    for k, i in enumerate(way):
        w = W_.get(i, N[i]["name"]); bits += [] if not k else [("needed" if k == 1 else "which needed", 0)]
        bits.append((up(w) if not k else w, 2 if i == want["back"] else 1))
    while True:
        F = [plain(size), heavy(size), heavy(size)]; sp = d.textlength(" ", font=F[0]); x, y, out = 0, 0, []
        for k, (t, z) in enumerate(bits):
            tail = "." if k == len(bits) - 1 else "," if z and k else ""
            for n, w in enumerate(t.split()):
                w += tail if n == len(t.split()) - 1 else ""; l = d.textlength(w, font=F[z])
                if x and x + l > width * X: x = 0; y += 1
                out.append((x, y, w, z)); x += l + sp
        if top + (y + 1) * size * gap <= H - 30: break
        size -= 2
    for x, y, w, z in out: d.text((56 * X + x, (top + size + y * size * gap) * X), w, font=F[z], fill=FIRE if z == 2 else BLACK, anchor="ls")


def wrap(d, text, font, width):
    o = [""]
    for w in text.split():
        if o[-1] and d.textlength(o[-1] + " " + w, font=font) > width * X: o.append(w)
        else: o[-1] = (o[-1] + " " + w).strip()
    return o


def write(d, at, text, make, size, width, most, fill, gap=1.08):
    """Letters as large as they can be in this many lines. Returns where the words end."""
    while True:
        f = make(size); L = wrap(d, text, f, width)
        if len(L) <= most and all(d.textlength(l, font=f) <= width * X for l in L): break
        size -= 2
    x, y = at
    for l in L: d.text((x * X, y * X), l, font=f, fill=fill, anchor="ls"); y += size * gap
    return y - size * gap


def save(im, name): im.resize((im.width // X, im.height // X), Image.LANCZOS).quantize(200, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(OUT / name, optimize=True)


OUT.mkdir(exist_ok=True)
def card(name, small, way, big=""):
    im = Image.new("RGB", (W * X, H * X), WHITE); d = ImageDraw.Draw(im); way = next(w for w in want["ways"] if w[0] == way)      # only ways that were chosen by hand in site.yaml, for the names stand on them
    write(d, (56, 78), want["name"], bold, 38, 1080, 1, BLACK); y = write(d, (56, 126), small, sans, 27, 1084, 1, GREY)
    say(d, way, y + 34, 82); save(im, name + ".png")


card("site", want["sentence"], want["ways"][0][0])      # the way that is chosen in site.yaml
card("trip", "A short trip through the tree of inventions, one stop at a time.", "plane")
card("story", "A story from the tree of inventions, step by step.", "safety-bicycle")
card("page", "One invention, what it had to wait for, and the source of each fact.", "computer")
# the puzzle: three of its own stamps
im = Image.new("RGB", (W * X, H * X), WHITE); d = ImageDraw.Draw(im)
write(d, (56, 78), want["name"], bold, 38, 1080, 1, BLACK); y = write(d, (54, 176), want["game"], heavy, 92, 1092, 1, BLACK); write(d, (58, y + 58), "Put the oldest first. A small puzzle, new every day.", sans, 30, 1084, 1, GREY); d.rectangle([0, 262 * X, W * X, H * X], fill=C["paper"])
for k, (i, t) in enumerate((("playing-cards", "Playing cards"), ("safety-pin", "Safety pin"), ("smartphone", "iPhone"))):
    w, h = 340, 300; s = Image.new("RGBA", (w * X, h * X), (0, 0, 0, 0)); e = ImageDraw.Draw(s); e.rectangle([0, 0, w * X, h * X], fill=WHITE)
    for a in range(0, w + 1, 17):
        for b in (0, h): e.ellipse([(a - 5) * X, (b - 5) * X, (a + 5) * X, (b + 5) * X], fill=(0, 0, 0, 0))
    for b in range(0, h + 1, 15):
        for a in (0, w): e.ellipse([(a - 5) * X, (b - 5) * X, (a + 5) * X, (b + 5) * X], fill=(0, 0, 0, 0))
    e.rectangle([14 * X, 14 * X, (w - 14) * X, (h - 14) * X], outline=BLACK, width=3 * X)
    art = Image.open(ROOT / f"site/first/art/{i}.webp").convert("RGBA").split()[3]; z = min(250 * X / art.width, 160 * X / art.height); art = art.resize((int(art.width * z), int(art.height * z)), Image.LANCZOS)
    s.paste(Image.new("RGB", art.size, BLACK), ((w * X - art.width) // 2, 38 * X + (160 * X - art.height) // 2), art); e.text((w * X / 2, 254 * X), t, font=bold(33), fill=BLACK, anchor="ms")
    s = s.rotate((2, -1.5, 1.6)[k], expand=True, resample=Image.BICUBIC); im.paste(s, ((56 + k * 370) * X, 292 * X), s)
save(im, "game.png")
# the icon, as in the bar of the browser
Z = 720; u = Z / 32; im = Image.new("RGB", (Z, Z), WHITE); d = ImageDraw.Draw(im); P = [(6, 25), (14, 25), (13, 10), (22, 10)]
at = lambda t: tuple(((1 - t) ** 3 * P[0][k] + 3 * (1 - t) ** 2 * t * P[1][k] + 3 * (1 - t) * t * t * P[2][k] + t ** 3 * P[3][k]) * u for k in (0, 1))
for q in range(301): x, y = at(q / 300); r = 1.7 * u; d.ellipse([x - r, y - r, x + r, y + r], fill=BLACK)
for x, y, r, c in ((6, 25, 4, BLACK), (22, 10, 8, FIRE)): d.ellipse([(x - r) * u, (y - r) * u, (x + r) * u, (y + r) * u], fill=c)
im.resize((180, 180), Image.LANCZOS).save(OUT / "icon.png", optimize=True)
(OUT / "made.json").write_text(json.dumps(want, ensure_ascii=False, indent=1) + "\n")
print("drawn:", ", ".join(f"{f.name} {f.stat().st_size // 1000} kB" for f in sorted(OUT.glob("*.png"))))
