#!/usr/bin/env python3
"""Build the whole site as plain files: the tree in front, the reading pages, the puzzle, about, credits and the lists. Out of the records.

  build.py                  out/site/ is the folder to publish or to look at; out/site-lists/ holds the table of old addresses and the forwards
  build.py --fresh          the same after a record was changed: writes the tree out of the records first. Needs no web
  build.py --all            the same after records were added or joined: checks them and builds the tree again first (one command for everything)
  build.py --found          the same with the "Found" pages (tree/found/), also while they are not public yet
  also: [--out out/site] [--address https://name.example/]

The name, the address and the maker stand in site.yaml and nowhere else. What gets a page stands in tree/pages.txt. The words come from
tree/f-*.txt, tree/trips.yaml and tree/threads.yaml, so a correction there corrects the page. Each page is written twice from the same
blocks: git/index.html and git.md. Nothing is sent anywhere. Links between the files are relative, so the folder works under any address;
only the canonical addresses are full. The build stops when a page is too thin, a link leads nowhere, an old address has no new one,
a page has not one h1, or a private address or any mail address is in a file."""
import argparse, collections, datetime, functools, hashlib, html, importlib.util, json, re, shutil, subprocess, sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, urlsplit
import yaml
ROOT, HERE = Path(__file__).resolve().parents[2], Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools/tree"))
import build as B
import trips as TR
import missed
import says as SAY
import shared
import explore, made
_s = importlib.util.spec_from_file_location("site_build", ROOT / "tools/site/build.py"); SITE = importlib.util.module_from_spec(_s); _s.loader.exec_module(SITE)
try: import ours      # a file of the site at its own address: old forwards and the settings of its host. No other copy needs it
except ImportError: ours = None

SET = yaml.safe_load((ROOT / "site.yaml").read_text())
TITLE, GAME, MAKER = SET["name"], SET["game"], SET["maker"]
for _k in ("name", "game", "sentence"):
    if re.search(r"[\\'\"`<>&$]", SET[_k]): raise SystemExit(f"site.yaml: {_k} stands inside programs too, so it cannot have quotes, a backslash or one of < > & $")
TREE, E = ROOT / "tree", html.escape
MIN_WORDS, KIDS = 250, 14
SHUT = {"medicine", "body", "war"}
copy = lambda url: url[:-1] + ".md" if url != ADDRESS else url + "index.md"      # the Markdown copy of a page
MADE = (f"Made by {MAKER}, who runs ", (SET["runs"], SET["runs_site"]), ".")
WHO = {"@type": "Person", "@id": SET["maker_site"] + "#person", "name": MAKER, "url": SET["maker_site"]}
SAID = {"site": "One sentence that follows a thing back to fire: each thing needed the one before it", "trip": "A trip through the tree of inventions", "story": "A story through the tree of inventions",
        "page": "What came before one invention, in the tree of inventions", "game": "Three inventions on stamps, waiting to be put in order"}
words = lambda t: len(re.findall(r"[\w'’.,%-]*\w[\w'’.,%-]*", t))
MONTHS = "January February March April May June July August September October November December".split()
day = lambda d: f"{int(d[8:])} {MONTHS[int(d[5:7]) - 1]} {d[:4]}"


# ---- what there is

if __name__ == "__main__" and ({"--all", "--fresh"} & set(sys.argv) or not (ROOT / "site/history/index.html").exists()):                       # before the records are read: the game's own checks and files
    for step in (["check", "--strict"], ["trips"], ["titles"], ["page"]) if "--all" in sys.argv else (["check", "--strict", "--no-quotes"], ["page"]):
        print("tools/tree/build.py " + " ".join(step), flush=True)
        if subprocess.run([sys.executable, str(ROOT / "tools/tree/build.py"), *step], stdin=subprocess.DEVNULL).returncode: raise SystemExit("stopped: nothing was built")

nodes = B.read(); N = {n["id"]: n for n in nodes}; CASE = {c["id"]: c for c in B.cases(nodes)}      # CASE: what stands as an example in another record; its old address and its picture stay
PHOTOS = {k: v for k, v in json.loads((TREE / "pictures.json").read_text()).items() if (k in N or k in CASE) and (B.SITE / "img" / v["f"]).exists()}
PIECES = [(o["name"], o["pic"]) for o in missed.once([]) if o["pic"]]      # the pictures of real cases on the page of missed things that have no record
DRAWN = {k: v for k, v in json.loads((TREE / "drawings.json").read_text()).items() if k in N or k in CASE}
PICS = DRAWN | PHOTOS                                 # the one picture of a thing where there is room for one
where = lambda v: v["f"] if "/" in v["f"] else "img/" + v["f"]
SHARED = shared.read([]); FORMS, ABOVE = SAY.forms(nodes), explore.problems(SHARED)
KID, WISHED = collections.defaultdict(list), collections.defaultdict(list)      # what each thing made possible, and what people wanted because of it
for _n in nodes:
    for _l in _n["needs"]: KID[_l["f"]].append((_n, _l))
    for _l in _n["wants"]: WISHED[_l["f"]].append((_n, _l))


def the_list():
    out = dict(trip=[], theme=[], soft=[], day={}, leave=set(), leaf=set(), say={})
    for no, raw in enumerate((TREE / "pages.txt").read_text().splitlines(), 1):
        if not raw.strip() or raw.startswith("#"): continue
        p = [x.strip() for x in raw.split("|")]
        if p[0] == "day": out["day"][p[1]] = p[2]
        elif p[0] in ("leave", "leaf"): out[p[0]].add(p[1])
        elif p[0] == "say": out["say"][p[1]] = p[2]
        elif p[0] in ("trip", "theme"): out[p[0]].append((p[1], p[2]))
        elif len(p) == 4: out["soft"].append(p)
        else: raise SystemExit(f"pages.txt:{no}: a page needs id | address | name | title")
    d = out["day"]
    if "release" not in d or set(d) - {"release", "updated"}: raise SystemExit("pages.txt: it needs one line day | release | <the day, or: not set>, and at most one day | updated | <a later day>")
    if d["release"] == "not set":
        if "updated" in d: raise SystemExit("pages.txt: day | updated stands there without a day of release")
        out["day"] = None
        return out
    for k, v in d.items():
        try: ok = datetime.date.fromisoformat(v).isoformat() == v
        except ValueError: ok = False
        if not ok: raise SystemExit(f"pages.txt: day | {k} is not a day like 2027-01-31: {v}")
    out["day"] = dict(published=d["release"], updated=d.get("updated", d["release"]))
    if out["day"]["updated"] < out["day"]["published"]: raise SystemExit("pages.txt: updated is before the day of release")
    return out


LIST = the_list()
DAY = LIST["day"]      # None until the day of release is set: then no page, copy or list names a day
NAME = {i: name for i, _, name, _ in LIST["soft"]}; SLUG = {i: s for i, s, _, _ in LIST["soft"]}
SAYS = SAY.forms(nodes)      # how the front page's sentence says each thing
shown = lambda n: n["field"] not in SHUT and n["line"] != "war" and n["id"] not in LIST["leave"]


@functools.lru_cache(None)
def corpus():
    t = " ".join([n["what"] + " " + " ".join(x["t"] for x in n["story"] + n["doubt"]) + " " + " ".join(l["w"] for l in n["needs"]) for n in nodes])
    mid = re.findall(r"(?<=[a-z,;] )[\w'.-]+", t)
    return collections.Counter(mid)


def low(name):
    """A name as it stands in the middle of a sentence. The records themselves say if its first word is a name: Unix stays, Database does not."""
    a = re.split(r"[ ,]", name)[0]
    if re.search(r"[A-Z].*[A-Z]|\d", a): return name
    small = a[0].lower() + a[1:]
    return name if corpus()[a] > corpus()[small] else small + name[len(a):]


def said(i): return NAME.get(i) or LIST["say"].get(i) or low(N[i]["name"])      # inside a sentence
def cap(t): return t if re.match(r"[a-z]\w*[A-Z]|chroot|llama\.cpp", t) else t[0].upper() + t[1:]
def common(i): return cap(NAME.get(i) or LIST["say"].get(i) or N[i]["name"])      # as a heading
def when(n): return n["when"][0].lower() + n["when"][1:] if n["when"].split()[0] in ("About", "Between", "Built", "Winter", "Idea", "In", "Before", "By", "After", "Early", "Late", "Around", "From", "Published") else n["when"]
def and_(L): return L[0] if len(L) == 1 else ", ".join(L[:-1]) + " and " + L[-1]
def stop(t): return t if t[-1] in ".?!" else t + "."


# ---- one page, written twice

class Page:
    """Blocks go in once and come out as HTML and as Markdown. A text is a string or a list of strings and (words, address) pairs."""
    def __init__(s, slug, title, desc="", kind="Article"):
        s.slug, s.title, s.desc, s.kind, s.h, s.m, s.own, s.pics = slug, title, desc, kind, [], [], 0, []
        s.up = "../" if slug else ""; s.age = 0

    def rel(s, a): return a if re.match(r"https?:|#", a) else (s.up or "./") + "#" + a[1:] if a[0] == "@" else (s.up + a) or "./"

    def text(s, t, count=True):
        t = [t] if isinstance(t, str) else t
        if count: s.own += sum(words(x) for x in t if isinstance(x, str)) + sum(words(x[0]) for x in t if not isinstance(x, str))
        h = "".join(E(x, quote=False) if isinstance(x, str) else f'<a href="{E(s.rel(x[1]))}"{" rel=noopener" if x[1].startswith("http") else ""}>{E(x[0], quote=False)}</a>' for x in t)
        esc = lambda x: re.sub(r"([\\*_\[\]<>`])", r"\\\1", x)
        m = "".join(esc(x) if isinstance(x, str) else f"[{esc(x[0])}]({s.full(x[1])})" for x in t)
        return h, m

    def full(s, a): return a if re.match(r"https?:", a) else ADDRESS + "#" + a[1:] if a[0] == "@" else ADDRESS + (s.slug + "/" if a[0] == "#" else "") + a

    def p(s, t, cls="", count=True):
        h, m = s.text(t, count); s.h.append(f'<p{f" class={cls}" if cls else ""}>{h}</p>'); s.m.append(m)

    def head(s, t, level=2, id=""):
        w = max(map(len, re.split(r"[\s-]+", t)))      # a title with a very long word gets smaller letters on a phone, so that the word is never cut
        s.h.append(f'<h{level}{f" id={id}" if id else ""}{f" style=--w:{w}" if level == 1 and w > 11 else ""}>{E(t, quote=False)}</h{level}>'); s.m.append("#" * level + " " + t)

    def raw(s, h, m=None):
        s.h.append(h)
        if m: s.m.append(m)

    def ul(s, L, cls="", count=True):
        T = [s.text(t, count) for t in L]
        s.h.append(f'<ul{f" class={cls}" if cls else ""}>' + "".join(f"<li>{h}</li>" for h, _ in T) + "</ul>"); s.m.append("\n".join("- " + m for _, m in T))

    def pic(s, i, first=False, small=False, v=None):
        v = v or PICS[i]; s.pics.append(v); c = credit(v)
        img = f'<img src="{s.up}{where(v)}"{" class=ink" if v["alt"].startswith("Drawing: ") else ""} width="{v["w"]}" height="{v["h"]}" alt="{E(v["alt"])}"{"" if first else " loading=lazy"}>'
        s.h.append(f'<figure{" class=small" if small else ""}>{img}<figcaption>{s.text(c, False)[0]}</figcaption></figure>')
        s.m.append(f'![{v["alt"]}]({ADDRESS}{where(v)})\n\n{s.text(c, False)[1]}')

    def proof(s, cs, field):
        """The words of each source, and where they stand."""
        for r, q, _ in cs:
            name, url = B.cite(r, field); s.own += words(q)
            s.h.append(f'<p class=src><q>{E(q, quote=False)}</q> <a href="{E(url)}" rel=noopener>{E(name, quote=False)}</a></p>'); s.m.append(f'> "{q}"\n> [{name}]({url})')


def credit(v, tile=False):
    who = re.sub(r", (public domain|CC [^,]+|free with this credit|BSD|Copyrighted free use), (?:Wikimedia Commons|Flickr)$", "", v["c"], flags=re.I)
    if v["lic"] not in SITE.LAW: raise SystemExit(f"{v['f']}: a license that this build does not know: {v['lic']}")
    cut = re.search(r",? cropped", who, re.I); who = re.sub(r",? cropped", "", who, flags=re.I)
    cut = cut or tile                                                     # a tile of the front page shows a part of its picture
    law, u = SITE.SAY.get(v["lic"], v["lic"]), SITE.LAW[v["lic"]]
    old = v["alt"].startswith("Drawing: ") and v["lic"] != "own"
    o = [stop(v["alt"]) + (" From: " if old else " " if v["lic"] == "own" else " Picture: "), (who, v["u"]), *([" after ", tuple(v["s"])] if v.get("s") else []), ", ", (law, u) if u else law]
    if v["lic"].startswith("CC BY"): o.append(", cropped and made smaller" if cut else ", made smaller")
    elif cut: o.append(", cropped")
    return o + ["."]


REPO = (SET.get("repo") or "").rstrip("/")
if REPO and not re.fullmatch(r"https://github\.com/[\w.-]+/[\w.-]+", REPO): raise SystemExit("site.yaml: repo is the address of the repository on GitHub, or empty")


def wrong(i):
    """The address of the form for a mistake, with the thing filled in. tree-extra.js makes the same one for the tree."""
    q = lambda t: quote(t, safe="")
    return f"{REPO}/issues/new?template=wrong.yml&title={q('Wrong: ' + N[i]['name'])}&thing={q(N[i]['name'] + ' (' + i + ')')}"


def ref(i, page=None):
    """The address of one invention: its page when it has one, else its place in the tree."""
    return SLUG[i] + "/" if i in SLUG and i != page else f"@i/{i}"


def all_cites(n, needs=True):
    seen, out = set(), []
    L = [n["whatc"], n["dates"], *(x["c"] for x in n["story"]), *([n["wait"]["c"]] if n["wait"] else []), *(x["c"] for x in n["doubt"]), *((x["c"] for x in n["needs"] + n["wants"]) if needs else [])]
    for cs in L:
        for c in cs:
            if (c[0], c[1]) not in seen: seen.add((c[0], c[1])); out.append(c)
    return out


def sources(pg, L):
    """Every source once, with all the words that were used from it."""
    by = {}
    for n in L:
        for r, q, _ in all_cites(n):
            name, url = B.cite(r, n["field"]); d = by.setdefault(url, [name, []])
            if q not in d[1]: d[1].append(q)
    pg.head("Sources", id="sources")
    pg.p("Each fact here has a source, and these are the words we took from it.", count=False)
    h, m = [], []
    for url, (name, qs) in by.items():
        pg.own += sum(words(q) for q in qs) if len(L) == 1 else 0
        h.append(f'<li><a href="{E(url)}" rel=noopener>{E(name, quote=False)}</a>' + "".join(f"<q>{E(q, quote=False)}</q>" for q in qs) + "</li>")
        m.append(f"- [{name}]({url})" + "".join(f'\n  - "{q}"' for q in qs))
    full = f"<ol class=sources>{''.join(h)}</ol>"
    pg.raw(full if len(L) == 1 else f"<details><summary>Show the {len(by)} sources and their words</summary>{full}</details>", "\n".join(m))
    return len(by)


def end(pg, game, label):
    pg.raw('<div class=way>'); pg.p([(label, game)], "go", False); pg.raw("</div>")


# ---- trips and themes

def drawing(t):
    """What fed what, as one picture that works without a script. Its words are the list under it."""
    S = {s["id"]: s for s in t["stops"]}; goal = t["stops"][-1]["id"]
    rows = max(s["at"][1] for s in t["stops"][:-1]) + 1; bw, bh, rh = 92, 62, 104; H = rows * rh + 84; o = []
    xy = {i: (s["at"][0] * 100 + 50, s["at"][1] * rh + 40) if i != goal else (200, rows * rh + 40) for i, s in S.items()}
    for i, s in S.items():
        for f in s.get("needs", []):
            (x, y), (X, Y) = xy[f], xy[i]
            if i == goal: X = 200 + (x - 200) * .75
            o.append(f'<path d="M{x:g} {y + bh / 2:g}C{x:g} {(y + Y) / 2:g} {X:g} {(y + Y) / 2:g} {X:g} {Y - bh / 2 - 3:g}"/>')
    for i, (x, y) in xy.items():
        w = 300 if i == goal else bw; per = 34 if i == goal else 11; L = [""]
        for a in N[i]["name"].split():
            if L[-1] and len(L[-1]) + 1 + len(a) > per: L.append(a)
            else: L[-1] = (L[-1] + " " + a).strip()
        L.append(str(short(N[i]))); a = age(N[i]); y0 = y - (len(L) - 1) * 7.5 + 4.5
        o.append(f'<g class="a{a}"><rect x="{x - w / 2:g}" y="{y - bh / 2:g}" width="{w}" height="{bh}"/><text x="{x:g}" y="{y0:g}">' +
                 "".join(f'<tspan x="{x:g}" dy="{0 if k == 0 else 15}"{" class=y" if k == len(L) - 1 else ""}>{E(z)}</tspan>' for k, z in enumerate(L)) + "</text></g>")
    return f'<svg class=map viewBox="0 0 400 {H:g}" role=img aria-label="A drawing of which stop needed which. The same is said in words at each stop.">{"".join(o)}</svg>'


def age(n): return max(k for k, a in enumerate(B.AGES) if n["y"] >= a[0])
def short(n): return re.sub(r"^About ", "about ", re.sub(r"^Between (?:about )?(.+?) and ", r"\1 to ", n["when"])) if len(n["when"]) < 16 else (f"{-n['y']} BC" if n["y"] < 0 else str(n["y"]))


def road(kind, id, slug):
    """A trip or a theme: one step after the other, each with the reason why it had to wait."""
    trip = kind == "trip"
    t = next((x for x in (TR.read() if trip else B.threads()["threads"]) if x["id"] == id), None)
    if not t: raise SystemExit(f"pages.txt: no {kind} {id}")
    steps = t["stops"] if trip else t["steps"]; S = [N[s["id"]] for s in steps]; ids = [n["id"] for n in S]; last = S[-1]
    face = t.get("face", last["id"]) if trip else t["pic"]
    if face not in PICS: face = next((n["id"] for n in S if n["id"] in PICS), None)      # none at all: the page and its card on the front page stand without one
    ask = t["ask"] if trip else t["intro"].strip()
    if trip:
        ask = " ".join(x for x in re.split(r"(?<=[.?!]) ", ask) if not x.endswith("?"))
        lead = [ask, f" {cap(said(last['id']))} had to wait for {len(steps) - 1} earlier inventions. What it needed in the end: ", *links_of(steps[-1]["needs"]), "."]
    else: lead = [t["tease"]]
    plain = "".join(x if isinstance(x, str) else x[0] for x in lead)
    pg = Page(slug, t["name"], clip(plain if trip else t["tease"] + " " + ask))
    pg.head(t["name"], 1); pg.raw(f'<div class="intro{" pic" if face else ""}"><div class=words>'); pg.p(lead, "lead")
    if not trip: pg.p(ask)
    pg.p([f"{len(steps)} steps, from {short(S[0])} to {short(last)}. Each one says what it had to wait for, with its source."], "soft", False)
    pg.raw("</div>")
    if face: pg.pic(face, first=True)
    pg.raw("</div>")
    used = {face}
    pg.raw("<ol class=road>")
    line = None
    for k, (s, n) in enumerate(zip(steps, S)):
        new = trip and s.get("line") != line
        if new:
            line = s.get("line"); lab = f"Line {line} of {len(t['lines'])}: {t['lines'][line - 1]}" if line else "Here the lines meet"
            pg.raw(f'<li class=line>{E(lab)}</li>', f"**{lab}**")
        own = n["id"] in PICS and n["id"] not in used
        pg.raw(f'<li class="step{" pic" if own else ""}" id="{n["id"]}"><div class="sign">')
        pg.head(n["name"], 2); pg.p([f"{n['when']}. {n['where']}."], "yr"); pg.raw("</div>")
        if own: used.add(n["id"]); pg.pic(n["id"])
        pg.raw("<div class=words>"); pg.p(s["t"])
        back = [l for l in n["needs"] if l["f"] in ids[:k]] or ([l for l in n["needs"] if shown(N[l["f"]])][:1])
        if trip and not s.get("needs"): back = [l for l in n["needs"] if shown(N[l["f"]])][:1]
        for l in back:
            p = N[l["f"]]
            pg.p(["It had to wait for ", (said(p["id"]), "#" + p["id"] if p["id"] in ids[:k] else ref(p["id"])), f" ({short(p)}). {l['w']}"], "why")
            pg.proof(l["c"][:1], n["field"])
        pg.p([("All about " + said(n["id"]), ref(n["id"]))] if n["id"] in SLUG else [("Open it in the tree", f"@i/{n['id']}")], "more", False)
        pg.raw("</div></li>")
    pg.raw(f'</ol>\n<div class=tail>')
    pg.head("How it ends"); pg.p(t["end"])
    if trip: pg.raw(f"<figure class=drawn>{drawing(t)}<figcaption>What fed what. Every line runs from a thing to the next one that needed it.</figcaption></figure>")
    doubt = [(n, d) for n in S for d in n["doubt"]]
    pg.head("What is disputed", id="disputed")
    if doubt: pg.ul([[(n["name"], "#" + n["id"]), ". " + d["t"]] for n, d in doubt])
    else: pg.p("Our records hold no dispute about these steps.", count=False)
    pg.nsrc = sources(pg, S)
    end(pg, f"@t/{id}/start" if trip else f"@thread/{id}", "Walk it step by step")
    pg.raw("</div>"); pg.age = age(S[0]); pg.last = age(last)
    pg.group, pg.id, pg.tease = kind, id, (ask if trip else t["tease"]); pg.face = face; pg.steps = len(steps)
    return pg


def clip(t, n=158):
    if len(t) <= n: return t
    keep = ""
    for s in re.split(r"(?<=[.?!]) ", t):
        if len(keep) + len(s) + 1 > n: break
        keep = (keep + " " + s).strip()
    return keep if len(keep) > 60 else t[:n - 3].rsplit(" ", 1)[0].rstrip(",;:") + "..."


def by_need(needs):
    """The links as the page of the tree says them: what the thing needs itself, each shared need (tree/needs.txt), and what it grew out of."""
    o = [("", [l for l in needs if not l["need"] and not l["aside"]])]
    for i in dict.fromkeys(l["need"] for l in needs if l["need"]): o.append((f"It needed {made.need_said(SHARED[i])}. Here it came from:", [l for l in needs if l["need"] == i]))
    say = {"grew out of": "It grew out of:", "helped by": "It was helped by:", "made for": "It was made for:", "in place of": "It took the place of:"}
    return [x for x in [*o, *((w, [l for l in needs if l["aside"] == k]) for k, w in say.items())] if x[1]]


def made_from(pg, n):
    """What it is made from, and the problem that it answers, as the page of the tree says them (tools/tree/made.py). Nothing for a thing that nobody has judged."""
    m = made.of(n, N, SHARED, FORMS); to = lambda w: (w[0], ref(w[1]))
    for k, h in enumerate(made.SAY):
        L = [p for p in m["parts"] if p["kind"] == k] if m else []
        if not L: continue
        pg.head(h); rows = []
        for p in L:
            name = cap(p["name"]); row = [(name, f"@need/{p['need']}") if p["need"] else (name, ref(p["thing"])) if p["thing"] else name]
            if p["ways"]:
                row += [": ", to(p["ways"][0])]
                if p["ways"][1:] or p["more"]: row.append(" in the first one built")
                for w in p["ways"][1:]: row += [", or " if w is p["ways"][1] else " or ", to(w)]
                if p["more"]: row += [", or ", (f"{p['more']} other ways to get it", f"@need/{p['need']}")]
            if p["note"]: row.append(f". {p['note']}")
            rows.append(row)
        pg.ul(rows, "mfrom", False)
        if k == 0 and m["how"]: pg.p(m["how"], count=False)
    if m and m["missing"]:
        if not m["parts"]: pg.head(made.SAY[0])
        pg.p(m["missing"], "soft", False)
    Q = made.problems(n, N, SHARED, FORMS, ABOVE)
    if Q: pg.head("The problem it solves")
    for d, old, new in Q:
        pg.p(d["what"], count=False)
        for h, L in (("Before it: ", old), ("After it: ", new)):
            if L: pg.p([h, *[x for i, w in enumerate(L) for x in ([", "] if i else []) + [to(w)]], "."], count=False)
        pg.p([("All answers, the oldest first", f"@need/{d['id']}")], "more", False)


def links_of(L):
    o = []
    for k, i in enumerate(L):
        if k: o.append(" and " if k == len(L) - 1 else ", ")
        o += [(said(i), ref(i)), f" ({short(N[i])})"]
    return o


# ---- one invention

def invention(id, slug, name, title):
    if id not in N: raise SystemExit(f"pages.txt: no record {id}")
    n = N[id]; bad = []
    needs, wants = ([l for l in n[k] if shown(N[l["f"]])] for k in ("needs", "wants")); kids = [(k, l) for k, l in KID[id] if shown(k)]
    if sum(bool(s["c"]) for s in n["story"]) < 3: bad.append("under three cited story sentences")
    if len(needs) < 1 or len(needs + wants) < 2: bad.append("under two links, or none that made it possible")
    if bool(kids) == (id in LIST["leaf"]): bad.append("something came of it: take out its leaf line" if kids else "nothing came of it, and no leaf line says so")
    hay = " ".join([n["name"], n["also"], n.get("eg", ""), n["what"], *(s["t"] for s in n["story"] + n["doubt"]), *(l["w"] for l in n["needs"] + n["wants"]), *(B.cite(r, n["field"])[0] + " " + q for r, q, _ in all_cites(n))]).lower()
    for w in re.findall(r"\b[A-Z][\w-]*", name):
        if w.lower() not in hay: bad.append(f"the name {w} is not in the record")
    came = links_of([l["f"] for l in needs])
    what = stop(n["what"]); inside = stop(low(what)); before = [f"Before {name} ({when(n)}) came ", *came, "."]
    lead = [what + " ", *before] if title.startswith("How") else [*before, f" {cap(name)} in one sentence: {inside}"]
    plain = "".join(a if isinstance(a, str) else a[0] for a in lead)
    pg = Page(slug, title, clip(plain)); pg.raw(f'<div class="sign">'); pg.head(title, 1); pg.raw("</div>")
    pg.raw(f'<div class="intro{" pic" if id in PICS else ""}"><div class=words>'); pg.p(lead, "lead"); pg.raw("</div>")
    if id in PICS: pg.pic(id, first=True)
    pg.raw("</div>")
    if id in PHOTOS and id in DRAWN: pg.pic(id, v=DRAWN[id])
    made_from(pg, n)
    pg.head("When and where")
    pg.ul([["When: " + n["when"]], ["Where: " + n["where"]], *([["For example: " + n["eg"]]] if n.get("eg") else []), *([[": ".join(B.SORTS[n["sort"][0]])]] if n.get("sort") else []), *([["In our tree it is called: " + n["name"]]] if n["name"].lower() != re.sub("^the ", "", name).lower() else [])], "facts", False)
    if id in FOUND_OF: pg.p([FOUND_OF[id]["line"] + " ", (FOUND_OF[id]["title"], FOUND_OF[id]["address"] + "/"), "."], "earlier", False)
    pg.head("The story"); pg.p(" ".join(stop(s["t"]) for s in n["story"]))
    if n["wait"]: pg.p([f"It could have come {B.number(n['wait']['n'])} years sooner. {n['wait']['t']}"])
    def card(l, cls=""):
        p = N[l["f"]]; pg.raw(f'<section class="card{cls}">')
        pg.head(common(p["id"]), 3); pg.p([f"{p['when']}. ", stop(p["what"])], "yr", False); pg.p(l["w"]); pg.proof(l["c"][:1], n["field"]); 
        pg.own -= sum(words(q) for _, q, _ in l["c"][:1])       # the same words stand once more in the list of sources
        pg.p([("What came before it?" if p["id"] in SLUG else "Open it in the tree", ref(p["id"]))], "more", False); pg.raw("</section>")
    pg.raw("<div class=kinds>"); pg.head("What made it possible"); pg.p("Without these it could not have been made in this way.", count=False)
    for say, L in by_need(needs):
        if say: pg.p(say, count=False)
        for l in L: card(l)
    if wants:
        pg.raw("<div class=want>"); pg.head("Why people wanted it"); pg.p(f"It could have been { {'found': 'found', 'thought': 'thought up'}.get((n.get('sort') or [''])[0], 'built')} without {'this' if len(wants) == 1 else 'these'}, but here is the reason why somebody did.", count=False)
        for l in wants: card(l)
        pg.raw("</div>")
    pg.raw("</div>")
    pg.head("What came of it")
    if not kids: pg.p("Nothing in our tree has had to wait for it so far.", count=False)
    kids.sort(key=lambda k: (k[0]["id"] not in SLUG, k[0]["y"])); show = sorted(kids[:KIDS], key=lambda k: k[0]["y"])
    if kids: pg.ul([[(common(k["id"]), ref(k["id"])), f" ({short(k)}). {l['w']}"] for k, l in show], "kids")
    if len(kids) > KIDS: pg.p([f"{len(kids) - KIDS} more things that needed it are ", ("in the tree", f"@i/{id}"), "."], "soft", False)
    wished = sorted([(k, l) for k, l in WISHED[id] if shown(k)], key=lambda k: k[0]["y"])
    if wished: pg.head("What people wanted because of it"); pg.ul([[(common(k["id"]), ref(k["id"])), f" ({short(k)}). {l['w']}"] for k, l in wished[:KIDS]], "kids")
    pg.head("What is disputed", id="disputed")
    if n["doubt"]:
        for d in n["doubt"]: pg.p(d["t"])
    else: pg.p("Our record holds no dispute about this.", count=False)
    pg.nsrc = sources(pg, [n])
    if REPO: pg.p([("Something wrong?", wrong(id)), " Tell us, with a link to a better source if you have one. The form is on GitHub and needs a free account there."], "wrong", False)
    end(pg, f"@i/{id}", "See it in the tree")
    if pg.own < MIN_WORDS: bad.append(f"{pg.own} words of its own, not {MIN_WORDS}")
    pg.age = age(n); pg.group, pg.id, pg.bad, pg.face, pg.name, pg.field = "soft", id, bad, id if id in PICS else None, cap(name), n["field"]
    return pg


# ---- the first inventions in depth: what people who made the thing again found out

def the_deep():
    """tree/deep/LIST.txt: (id, record in the tree or "", address, name)."""
    L = [[x.strip() for x in l.split("|")] for l in (TREE / "deep/LIST.txt").read_text().splitlines() if l.strip() and l[0] != "#"]
    if (x := {p.stem for p in (TREE / "deep").glob("*.yaml")} ^ {l[0] for l in L}): raise SystemExit(f"tree/deep: not both in LIST.txt and a file: {x}")
    if (x := [t for _, t, _, _ in L if t != "-" and t not in N]): raise SystemExit(f"tree/deep/LIST.txt: no record {x}")
    return [(i, "" if t == "-" else t, s, n) for i, t, s, n in L]


def deep(id, tree, slug, name):
    d = yaml.safe_load((TREE / f"deep/{id}.yaml").read_text()); src = d["sources"]
    say = lambda t: re.sub(r"(?<=\d|d) (?:degrees )?C\b", " °C", re.sub(r"\b(\d) (?=\d{3}\b)", r"\1,", " ".join(str(t).split())))
    def known(t):
        """What is said after "not known", or nothing."""
        t = re.sub(r"^not (?:known|given)[^.;:(]*[.;:]?\s*", "", say(t or ""), flags=re.I); t = t[1:-1] if t[:1] == "(" and t[-1:] == ")" else t
        return stop(t[0].upper() + t[1:]) if len(t) > 3 else ""
    by = lambda e: [" (", (src[e["src"]]["name"], src[e["src"]]["url"]), ")"]
    lead = stop(say(d["one_line"])); title = f"{name}: how it is done, and how it goes wrong"
    pg = Page(slug, title, clip(lead if len(lead) > 60 else lead + " " + stop(say(d["failures"][0]["see"])))); pg.raw('<div class="sign">'); pg.head(name, 1); pg.raw("</div>")
    pg.raw(f'<div class="intro{" pic" if tree in PICS else ""}"><div class=words>'); pg.p(lead, "lead"); pg.p("People have made it again with old means and written down what happened. These are their numbers and their mistakes.", count=False); pg.raw("</div>")
    if tree in PICS: pg.pic(tree, first=True)
    pg.raw("</div>")
    pg.head("How it goes wrong")
    for f in d["failures"]:
        pg.raw('<section class="card">'); pg.head(say(f["name"]), 3); pg.p([stop(say(f["see"])), *by(f)])
        if (t := known(f["why"])): pg.p(["Why: " + t])
        if (t := known(f["cure"])): pg.p(["What helps: " + t])
        pg.raw("</section>")
    pg.head("What it is made of")
    for e in d["made_of"]:
        pg.p([stop(say(e["text"])), *by(e)]); more = " ".join(x for x in (known(e["found"]), known(e["instead"])) if x)
        if more: pg.p(more, "soft")
    for k, h in (("heat", "How hot"), ("time", "How long"), ("strength", "How strong")):
        L = d.get(k) or []
        if L: pg.head(h); pg.ul([[stop(say(e["text"])), *by(e), *([" An estimate, not measured."] if e["measured"] is False else [])] for e in L])
    pg.head("Who noticed it first?"); w = d["noticed"]
    pg.p([stop(say(w["text"])), *(by(w) if w.get("src") else [])] if known(w["text"]) else "Nobody knows. We found no source that says it.")
    if d["disagree"]: pg.head("Where the sources do not agree", id="disputed"); pg.ul([stop(say(x["text"])) for x in d["disagree"]])
    qs = collections.OrderedDict()
    for e in [*d["made_of"], *d["heat"], *d["time"], *(d.get("strength") or []), *d["failures"], *([w] if w.get("quote") else [])]:
        for x in [e, *(e.get("more") or [])]:
            if x["quote"] not in qs.setdefault(x["src"], []): qs[x["src"]].append(x["quote"])
    pg.head("Sources", id="sources"); pg.p("Each number here has a source, and these are the words we took from it.", count=False); pg.nsrc = len(qs)
    h = "".join(f'<li><a href="{E(src[k]["url"])}" rel=noopener>{E(src[k]["name"] + ": " + str(src[k]["title"]), quote=False)}</a>' + "".join(f"<q>{E(' '.join(q.split()), quote=False)}</q>" for q in v) + "</li>" for k, v in qs.items())
    pg.raw(f"<details><summary>Show the {len(qs)} sources and their words</summary><ol class=sources>{h}</ol></details>", "\n".join(f"- [{src[k]['name']}: {src[k]['title']}]({src[k]['url']})" + "".join(f'\n  - "{" ".join(q.split())}"' for q in v) for k, v in qs.items()))
    if tree: end(pg, f"@i/{tree}", "See it in the tree")
    pg.age = age(N[tree]) if tree else 0; pg.group, pg.id, pg.bad, pg.face, pg.name, pg.card = "deep", tree, [], None, name, "page"
    return pg


# ---- the front page, stories, about, credits

WEAK = re.compile(r"\b(?:probably|perhaps|maybe|may have|might have|may be|might|possibly|likely|seems?|appears?|thought to|believed)\b", re.I)
weak = lambda l: any(WEAK.search(t) for t in (l["w"], *(c[1] for c in l["c"])))      # its sentence or a quote says so


@functools.lru_cache(None)
def gone_back(firm=False):
    """How many inventions lead back to the record `back_to` of site.yaml. firm: without the links whose sentence says probably, perhaps or may have."""
    got = {SET["back_to"]}
    if SET["back_to"] not in N: raise SystemExit(f"site.yaml: back_to is no record of the tree: {SET['back_to']}")
    todo = [SET["back_to"]]
    while todo:
        for k, l in KID[todo.pop()]:
            if firm and re.search(r"\b(?:probably|perhaps|may have)\b", l["w"], re.I): continue
            if k["id"] not in got: got.add(k["id"]); todo.append(k["id"])
    return len(got) - 1


# ---- found: what we found in old newspapers ourselves. One file for each story: tree/found/<address>.md; found.yaml says how it is written

NUMBER = lambda k: "One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve".split()[k - 1] if k < 13 else str(k)


def the_found():
    """The stories, the oldest find first. Nothing of them is built before found.yaml says `public: true`, or with --found, to look at."""
    F = yaml.safe_load((TREE / "found/found.yaml").read_text()); out = []
    if not (F["public"] is True or "--found" in sys.argv): return []
    for file in sorted((TREE / "found").glob("*.md")):
        say = lambda x: SystemExit(f"found/{file.name}: {x}")
        m = re.fullmatch(r"---\n(.*?)\n---\n(.*?)\n## How we know\n(.*)", file.read_text(), re.S)
        if not m: raise say("it starts with '---', what the page needs, and '---', and ends with '## How we know'")
        f = yaml.safe_load(m[1]); L = [x.strip() for x in m[2].split("\n\n") if x.strip()]; top = L[0].splitlines(); know = [x.strip() for x in m[3].split("\n\n") if x.strip()]
        if lack := [k for k in ("year", "day", "thing", "name", "line", "at", "tease", "share", "quotes", "sources") if not f.get(k)]: raise say(f"it has no {', '.join(lack)}")
        if len(top) != 2 or not top[0].startswith("# ") or not top[1].startswith("Description: ") or not know: raise say("after the second '---' come '# ' and a title and a line 'Description: '")
        f.update(slug=file.stem, title=top[0][2:], desc=top[1][13:], words=L[1:], know=know, picture=f.get("picture"), address="found-" + file.stem, day=dict(published=str(f["day"]), updated=str(f.get("updated") or f["day"])))
        tags = re.findall(r"\[(q\d+)\]", m[2])
        if (x := set(tags) ^ set(f["quotes"])) or len(tags) != len(set(tags)): raise say(f"the quotes of the story and of its head are not the same: {sorted(x) or 'a tag stands twice'}")
        if L.count("[picture]") != bool(f["picture"]): raise say("a story with a picture needs one line [picture], and one without needs none")
        if seen_here(f) and (lack := [k for k in ("w", "h", "lic", "c", "who", "u", "alt", "say") if not f["picture"].get(k)]): raise say(f"the picture has no {', '.join(lack)}")
        if f["thing"] not in N and not all(i in N for i in f.get("near") or [""]): raise say("its thing is not in the tree, and neither is what is near it")
        out.append(f)
    for f in out: f["intro"] = F["intro"] | dict(desc=F["intro"]["desc"].replace("{n} things", NUMBER(len(out)) + (" things" if len(out) != 1 else " thing")))
    return sorted(out, key=lambda f: (f["year"], f["slug"]))


def seen_here(f): return bool(f["picture"] and f["picture"].get("f"))      # else the old page is linked and not shown, because its library was not asked yet


def linked(t):
    """A paragraph with Markdown links, as the parts that Page.text takes."""
    M = r"(\[[^\]]+\]\([^)\s]+\))"
    return [tuple(x[1:-1].split("](")) if re.fullmatch(M, x) else x for x in re.split(M, t) if x]


def proof_picture(pg, f, first=False):
    """The old page itself. A touch opens it large, so that it can be read."""
    v = f["picture"]
    if not seen_here(f): pg.p([(v["link"], v["u"]), ": " + stop(v["say"])], "see", False); return
    pg.pics.append(v); src = f"{pg.up}{where(v)}"; cap_ = [stop(v["say"]) + " ", ("See it at the library", v["u"]), ". Picture: " + stop(v["who"])]
    pg.raw(f'<figure class=old><a href="{src}"><img src="{src}" width="{v["w"]}" height="{v["h"]}" alt="{E(v["alt"])}"{"" if first else " loading=lazy"}></a><figcaption>{pg.text(cap_, False)[0]}</figcaption></figure>',
           f'![{v["alt"]}]({ADDRESS}{where(v)})\n\n{pg.text(cap_, False)[1]}')


# Every story says at its top what is certain and what is not (the owner, 28 December 2026)
GUESS = "The old page is real, and you can read it below. That this is the earliest one, and that it really happened as the page says, is not proven."


def found_story(f):
    pg = Page(f["address"], f["title"], f["desc"]); pg.head(f["title"], 1); pg.p(f["at"], "yr", False); lead = True
    pg.raw(f'<p class=guess><b>Speculative.</b> {E(GUESS)}</p>', f"**Speculative.** {GUESS}")
    for t in f["words"]:
        if t == "[picture]": proof_picture(pg, f); continue
        if t.startswith("## "): pg.head(t[3:]); continue
        tags = re.findall(r"\[(q\d+)\]", t); t = linked(re.sub(r"\s?\[q\d+\]", "", t))
        if tags: pg.raw("<div class=said>")
        pg.p(t, "lead" if lead else ""); lead = False
        if tags:
            pg.raw("<div class=orig>")
            for q in tags: q = f["quotes"][q]; pg.raw(f'<p lang={q["lang"]}><q>{E(q["t"], quote=False)}</q></p>', f'> {q["t"]}')
            pg.raw("</div></div>")
    pg.head("How we know", id="how")
    for t in f["know"]: pg.p(linked(t))
    pg.head("Read it yourself"); pg.ul([[tuple(s[:2]), ". " + stop(s[2])] for s in f["sources"]], "small", False)
    pg.head("In the tree"); own = f["thing"] in N
    pg.p([(common(f["thing"]), ref(f["thing"])), " has its place there, with what it had to wait for.", *([" Near it: ", *links_of(f["near"]), "."] if f.get("near") else [])] if own else [f"{f['name']} is not in the tree yet. Near it: ", *links_of(f["near"]), "."], count=False)
    if len(FOUND) > 1: pg.head("More that we found"); pg.ul([[(o["title"], o["address"] + "/"), f" ({o['at']})"] for o in FOUND if o is not f], "kids", False)
    pg.group, pg.id, pg.card, pg.face, pg.tease, pg.day = "found", "", f["address"], None, f["tease"], f["day"]
    return pg


def found_front():
    pg = Page("found", "Found in old newspapers and magazines", FOUND[0]["intro"]["desc"], "CollectionPage"); pg.head("Found", 1)
    pg.p(FOUND[0]["intro"]["lead"], "lead"); pg.raw("<div class=finds>")
    for k, f in enumerate(FOUND):
        v = f["picture"] if seen_here(f) else None; face = ""
        if v: pg.pics.append(v); face = f'<a class=face href="../{f["address"]}/" tabindex=-1 aria-hidden=true><img src="../{where(v)}" width="{v["w"]}" height="{v["h"]}" alt="{E(v["alt"])}"{" loading=lazy" if k else ""}></a>'
        pg.raw(f'<article>{face}<div><p class=yr>{E(f["at"])}<span class=guess>Speculative</span></p><h2><a href="../{f["address"]}/">{E(f["title"])}</a></h2>', f"## [{f['title']}]({ADDRESS}{f['address']}/)\n\n{f['at']}. Speculative.")
        pg.p(f["tease"])
        if v: pg.p("Picture: " + stop(v["who"]), "credit", False)
        pg.raw("</div></article>")
    pg.raw("</div>"); pg.head("How we look"); pg.p(FOUND[0]["intro"]["how"])
    pg.group, pg.id, pg.card, pg.day = "found", "", FOUND[0]["address"], dict(published=min(f["day"]["published"] for f in FOUND), updated=max(f["day"]["updated"] for f in FOUND))
    return pg


FOUND = the_found(); FOUND_OF = {f["thing"]: f for f in FOUND}
for _f in FOUND: SAID[_f["address"]] = _f["title"]


def ways():
    """The ways of the front page, chosen by hand in site.yaml. Each link has to be in the tree and firm."""
    W = SET["follow"]
    for w in W:
        if (x := [i for i in w if i not in N]): raise SystemExit(f"site.yaml: follow names no record of the tree: {x}")
        if w[-1] != SET["back_to"] or not 5 <= len(w) <= 8: raise SystemExit(f"site.yaml: the way of {w[0]} has to end at {SET['back_to']} after four to seven steps")
        for a, b in zip(w, w[1:]):
            l = next((l for l in N[a]["needs"] if l["f"] == b), None)
            if not l: raise SystemExit(f"site.yaml: follow: the tree has no link from {a} to {b}")
            if weak(l): raise SystemExit(f"site.yaml: follow: the link from {a} to {b} is not firm: {l['w']}")
    if len({w[0] for w in W}) != len(W): raise SystemExit("site.yaml: follow names a thing twice")
    if "More than eight in ten" in SET["sentence"] and not all(.8 < gone_back(f) / len(nodes) < .9 for f in (False, True)): raise SystemExit(f"site.yaml: not more than eight in ten: {gone_back():,} or, firm, {gone_back(True):,} of {len(nodes):,}")
    return W


def sentence(): return SET["sentence"].replace("{n}", f"{len(nodes):,}").replace("{k}", f"{gone_back():,}")
num = lambda pages, g: NUMBER(sum(p.group == g for p in pages))


def front(pages):
    """The words of the front page for a reader without the program: a search engine, an AI, an old browser. The program puts the tree in their place."""
    pg = Page("", f"{TITLE}: what came before every invention", sentence(), "CollectionPage"); pg.head(TITLE, 1); pg.p(sentence(), "lead")
    pg.raw("<div class=nojs>")
    pg.p("The picture of the tree needs JavaScript. These pages do not."); pg.p([("All stories and pages", "stories/")])
    for g, h in (("trip", "trips"), ("theme", "stories")): pg.head(f"{num(pages, g)} {h}"); pg.ul([[(p.title, p.slug + "/"), ". " + p.desc] for p in pages if p.group == g])
    if FOUND: pg.head("Found in old newspapers and magazines"); pg.ul([[(f["title"], f["address"] + "/"), ". " + f["desc"]] for f in FOUND])
    pg.head("What came before it?"); pg.ul([[(p.name, p.slug + "/")] for p in pages if p.group == "soft"])
    pg.raw("</div>"); pg.group, pg.id, pg.card = "front", "", "site"
    return pg


def stories(pages):
    """All that can be read: the trips, the stories and the inventions that have a page."""
    pg = Page("stories", "Stories from the tree of inventions", f"{num(pages, 'trip')} trips and {num(pages, 'theme').lower()} stories through the history of inventions, and {sum(p.group == 'soft' for p in pages)} pages that each say what one thing had to wait for.", "CollectionPage")
    pg.head("Stories", 1); pg.p("Each one starts with a thing you know and asks what it was waiting for.", "lead")

    def cards(L):
        pg.raw("<div class=cards>")
        for q in L:
            pg.raw('<article class=tile>')
            v = PICS.get(q.face)
            if v: pg.pics.append(v); pg.raw(f'<a class=face href="../{q.slug}/" tabindex=-1 aria-hidden=true><img src="../{where(v)}" width="{v["w"]}" height="{v["h"]}" alt="{E(v["alt"])}" loading=lazy></a>')
            pg.raw(f'<div><h3><a href="../{q.slug}/">{E(q.title)}</a></h3>', f"### [{q.title}]({ADDRESS}{q.slug}/)")
            pg.p(q.tease)
            if v: pg.p(credit(v, True), "credit", False)
            pg.raw("</div></article>")
        pg.raw("</div>")
    pg.head(num(pages, "trip") + " trips"); pg.p("Each trip asks what one thing was waiting for, and walks there step by step."); cards([p for p in pages if p.group == "trip"])
    pg.head(num(pages, "theme") + " stories"); pg.p("One thread through the tree at a time."); cards([p for p in pages if p.group == "theme"])
    if FOUND: pg.head("Found in old newspapers and magazines"); pg.p(FOUND[0]["intro"]["lead"]); pg.ul([[(f["title"], f["address"] + "/"), f" ({f['at']})"] for f in FOUND], "kids"); pg.p([("How we look for them", "found/")], "more", False)
    made = [p for p in pages if p.group == "soft"]; soft = [p for p in made if p.field not in MACHINES]; hard = [p for p in made if p.field in MACHINES]
    pg.head("What came before your software?", id="software"); pg.p(f"{len(soft)} programs and ideas, each with what it needed and what came of it so far.")
    by = collections.OrderedDict()
    for p in soft: by.setdefault(SHELF(p), []).append(p)
    pg.raw("<div class=shelves>")
    for f in sorted(by, key=list(B.FIELDS).index):
        pg.raw("<section>"); pg.head(B.FIELDS[f], 3)
        pg.ul([[(p.name, p.slug + "/"), f" ({short(N[p.id])})"] for p in sorted(by[f], key=lambda p: N[p.id]["y"])]); pg.raw("</section>")
    pg.raw("</div>")
    if hard:
        pg.head("And before the computer itself?"); pg.p(f"{len(hard)} machines and parts, each with its story.")
        pg.ul([[(p.name, p.slug + "/"), f" ({short(N[p.id])})"] for p in sorted(hard, key=lambda p: N[p.id]["y"])], "row")
    first = [p for p in pages if p.group == "deep"]
    if first:
        pg.head(f"The first {len(first)}, by those who made them again", id="first"); pg.p("How hot, how long, out of what, and above all how it goes wrong: told by people who tried it with old means.")
        pg.ul([[(p.name, p.slug + "/")] for p in first], "row")
    end(pg, "@", "Open the whole tree")
    pg.group, pg.id, pg.card = "stories", "", "site"
    return pg


def about():
    n = len(nodes); links = sum(len(x["needs"]) + len(x["wants"]) for x in nodes); src = B.count(nodes)["sources"]
    pg = Page("about", f"About {TITLE}", f"What this map of {n:,} inventions is, who made it, how its facts are checked, and what the site knows about you.", "AboutPage")
    pg.head("About", 1); pg.p(sentence(), "lead"); pg.p(list(MADE))
    pg.head("What a link means"); pg.p("A link says one of two things. What made it possible: the later invention could not have been made in that way without the earlier one. Why people wanted it: it could have been built without the earlier one, but that one gave the reason. A gas lamp burns gas that came out of coal, so the coal mine made it possible. Nobody would dig for coal without a fire to burn it in, so fire is why people wanted the mine.")
    pg.p("The front page, the trips, the stories and the puzzle follow only what made a thing possible. A person who paid for it, or a tale about it, is in the story and not in the links."+(f" {left:,} links, most of them about medicine and war, have not been sorted yet; they stand with what made a thing possible." if (left := B.count(nodes)["not_sorted"]) else ""))
    by = collections.Counter(x["sort"][0] for x in nodes if x.get("sort"))
    pg.head("Found, made or thought up", id="sorts"); pg.p(f"Each entry says which of three it is. {by['found']:,} were found: nature does it already, and somebody noticed, as when light changed how selenium lets electricity through. {by['made']:,} were made: a thing, or a way to make one, such as a pot, a kiln or a light bulb. {by['thought']:,} were thought up: a rule or a way of doing things, such as the alphabet, the credit card or the co-op shop.")
    pg.p(f"What people needed is no entry. It is the reason for one, and stands under \"Why people wanted it\". Two AI readers sorted every entry without seeing each other's answer, and a third decided where they differed. {len(nodes) - sum(by.values()):,} entries, most of them about medicine, living things and war, have not been sorted.")
    pg.head("How it is made and checked")
    pg.p(f"The tree holds {n:,} inventions, {links:,} links between them and {src:,} sources. AI agents write the records. Each fact, each date and each link has a source, with the words that were taken from it. A program checks that those words are on the page they came from.")
    pg.p("Each record that has a page here, or a place in a trip or a story, was read again against its sources by a second agent that did not write it. The second reading found mistakes, and they were mended. There will be more. Where historians disagree, the page says so.")
    pg.head("If something is wrong", id="wrong"); pg.p([*(["On the page of each invention, ", ("Something wrong?", REPO + "/issues/new/choose"), " opens a short form on GitHub. "] if REPO else []), f"The way to write to {MAKER.split()[0]} is on ", (re.sub(r"^https?://|/$", "", SET["maker_site"]), SET["maker_site"]), ". A link to a better source helps."])
    pg.head("Never built"); pg.p(["One part of the tree is not history. ", ("Never built", "@missed"), " holds things that people could have made much sooner, because every part was there. That is our own idea. It stands in gray with a broken line round it, and you can switch it off there. The page starts with things that somebody did build: a Greek machine with bronze wheels, and then short pieces about things that were made earlier than the usual story says. It also says which ones we had wrong, and for which ones there is a hint that somebody made them."])
    pg.head("The puzzle"); pg.p([(GAME, "game/"), " is four short rounds for every day. Which of two things is older? Put five in order. How many years lie between two? And which one was never built? Its facts are records of the tree."])
    pg.head("What the site knows about you"); pg.p("Nothing. There is no account, no advertising and no counting of visitors. Your answers in the puzzle stay in your own browser. The company that hosts the site sees the usual request for each page, as any web host does.")
    pg.head("Pictures and lettering"); pg.p(["Every picture has its maker and its license beside it, and all of them stand together on the page of ", ("credits", "credits/"), "."])
    pg.group, pg.id, pg.card = "about", "", "site"
    return pg


def credits():
    art = json.loads((ROOT / "tools/first/art.json").read_text())
    pg = Page("credits", "Credits: pictures and lettering", f"Who made the {len(PHOTOS)} pictures and {len(DRAWN)} drawings in the tree and the {len(art)} drawings in the puzzle, under which license each is free to use.", "WebPage")
    pg.head("Credits", 1); pg.p("Every picture here is free to use, and each one names its maker, if anybody knows who it was.", "lead")
    pg.head("Pictures in the tree"); pg.p(f"{len(PHOTOS)} photographs and old pictures were made by other people, and each stays under the license of its maker. Every field has a page that lists its pictures, with the maker, the license and the place where the picture comes from.")
    pg.ul([[(name, f"credits-{f}/"), f", {count(len(L), 'picture')}"] for f, name, L in photo_fields()], "small", False)
    if PIECES:
        pg.head("Pictures of what was made earlier", id="earlier"); pg.p([f"{len(PIECES)} pictures stand only on the page ", ("What everyone missed", "@missed"), "."]); pg.ul([[name, ": ", *credit(v)] for name, v in PIECES], "small", False)
    mine = [v for v in DRAWN.values() if v.get("s")]; turned = [(i, v) for i, v in DRAWN.items() if v["f"].startswith("ink-")]
    pg.head("Drawings made for the tree", id="made"); pg.p(f"{len(mine)} drawings in the tree were made for this site, by a program that an AI wrote, from the words of the source beside each. A drawing shows how a thing works. It is not a record of what one of them looked like. {len(turned)} were drawn from our own 3D models, and {len(DRAWN) - len(mine) - len(turned)} more are drawings of the puzzle; both stand below.")
    pg.ul([credit(v) for v in mine], "small", False)
    if old := [f for f in FOUND if f["picture"]]:
        pg.head("Old pages in the stories that we found", id="found"); pg.p(["Each of these stories, ", ("Found", "found/"), ", rests on a page of a newspaper or a magazine from before 1931. Those pages are in the public domain. We cut out the part that matters and marked a line in pale red." + ("" if all(map(seen_here, old)) else " A page that we only link is not shown here.")])
        pg.ul([[(f["title"], f["address"] + "/"), ": ", *([stop(f["picture"]["alt"]) + " Picture: ", (f["picture"]["c"].removesuffix(", public domain"), f["picture"]["u"]), ", public domain."] if seen_here(f) else ["not shown. " + stop(f["picture"]["say"]) + " ", (f["picture"]["link"], f["picture"]["u"]), "."])] for f in old], "small", False)
    turns = B.models()
    pg.head("3D models", id="models"); pg.p([f"{len(turns)} things in the tree have a model that you can turn. The models were made for this site, by a program that an AI wrote. You may use and change them for anything, also in things that you sell, under the license ", ("CC BY 4.0", SITE.LAW["CC BY 4.0"]), f". Give this credit: {TITLE}, with a link to {ADDRESS}.", *([" The files are ", ("on GitHub", REPO + "/tree/main/site/history/models"), "."] if REPO else [])])
    pg.p(["A model is turned by ", ("three.js", "https://threejs.org/"), ", which is free under the MIT license."])
    pg.p(f"{len(turned)} drawings in the tree show a model of ours in ink, on the page of a thing that has no other picture. Some of these models were built only for the drawing and cannot be turned here. They are not records of a real object: the shapes are ours.")
    pg.ul([[(N[i]["name"], f"@i/{i}"), ": ", *credit(v)] for i, v in turned], "small", False)
    pg.head("Drawings in the puzzle", id="drawings"); pg.p("Some drawings on the stamps are patent drawings and engravings from before 1931, or pictures of the United States government; all of those are free to use. The others were drawn for this puzzle. In the round of the things that were never built, all three stamps are drawn by the same hand, so a drawing gives nothing away. Where a thing has no body, such as a postcode, something stands for it. Numbers and dates were taken off, and all were made smaller.")
    pg.ul([[stop(v["what"]) + " ", (v["src"], v["url"])] if v.get("url") else [stop(v["what"]) + " " + stop(v["src"])] for v in art.values()], "small", False)
    pg.head("Lettering"); pg.p([("Besley", "fonts/OFL-besley.txt"), " and ", ("Public Sans", "fonts/OFL-public-sans.txt"), ", both under the SIL Open Font License."])
    pg.group, pg.id, pg.card = "about", "", "site"
    return pg


def count(n, thing): return f"{n} {thing}" + "s" * (n != 1)


def photo_fields():
    """The photographs by field, in the order of the fields: (key, name, their records from the oldest on)."""
    at = collections.defaultdict(list)
    for i in PHOTOS: n = N.get(i) or CASE[i]; at[B.shelf_of(n)].append(n)
    return [(f, name, sorted(at[f], key=lambda n: (n["y"], n["id"]))) for f, name in B.FIELDS.items() if at[f]]


def field_credits():
    """One page of credits for each field: every photograph with its thing, its maker, its license and its source."""
    out = []
    for f, name, L in photo_fields():
        pg = Page(f"credits-{f}", f"Picture credits: {name}", f"Who made the {count(len(L), 'picture')} in the field {name}, under which license each one is free to use, and where it comes from.", "WebPage")
        pg.head(f"Picture credits: {name}", 1)
        pg.p("These pictures were made by other people, and each stays under the license of its maker.", "lead")
        pg.p(["The maker, the license and the source stand beside each one. A picture under CC BY-SA keeps that license here too: who shares it, or a changed copy of it, has to give the same license. All were made smaller for this site. The other fields stand on the page of all ", ("credits", "credits/"), "."])
        pg.ul([[(n["name"], f"@i/{n['id']}"), ": ", *credit(PHOTOS[n["id"]])] for n in L], "small", False)
        pg.group, pg.id, pg.card = "about", "", "site"; out.append(pg)
    return out


def SHELF(p):
    """The shelf of a page on the front page. A program that lives in an older field stands with the programs that need it most like it."""
    if p.field.startswith("soft-"): return B.MORE.get(p.field, p.field)
    near = collections.Counter(k["field"] for k, _ in KID[p.id] if k["field"].startswith("soft-"))
    near.update({N[l["f"]]["field"]: 1 for l in N[p.id]["needs"] if N[l["f"]]["field"].startswith("soft-")})
    return HOME_SHELF.get(p.id) or (near.most_common(1)[0][0] if near else "soft-systems")


MACHINES = {"machines", "chips", "in-out", "net-rooms"}      # they stand under a heading of their own
HOME_SHELF = {"web": "soft-network", "email": "soft-network", "packet-switching": "soft-network", "search-engine": "soft-network", "public-key": "soft-security", "bitcoin": "soft-security",
              "unix": "soft-systems", "spreadsheet": "soft-office", "relational-database": "soft-data", "compiler": "soft-languages", "error-code": "soft-algorithms", "mp3": "soft-media",
              "neural-net": "soft-ai", "backpropagation": "soft-ai", "deep-learning": "soft-ai", "transformer-model": "soft-ai"}


def data(pg):
    """schema.org, with nothing that the page does not show. The publisher is a person."""
    D = getattr(pg, "day", DAY); url = ADDRESS + (pg.slug + "/" if pg.slug else ""); site = {"@type": "WebSite", "@id": ADDRESS + "#website", "name": TITLE, "url": ADDRESS, "publisher": {"@id": WHO["@id"]}}
    crumbs = [(TITLE, ADDRESS)] + ([("Stories", ADDRESS + "stories/")] if pg.group in ("trip", "theme", "soft", "deep") else [("Found", ADDRESS + "found/")] if pg.group == "found" and pg.slug != "found" else []) + ([(pg.title, url)] if pg.slug else [])
    a = {"@type": pg.kind, "@id": url + "#page", "headline" if pg.kind == "Article" else "name": pg.title, "description": pg.desc, "url": url, "mainEntityOfPage": url, "inLanguage": "en",
         **(dict(datePublished=D["published"], dateModified=D["updated"]) if D else {}), "author": {"@id": WHO["@id"]}, "publisher": {"@id": WHO["@id"]}, "isPartOf": {"@id": ADDRESS + "#website"}}
    if pg.kind != "Article": a.pop("mainEntityOfPage")
    ims = []
    for v in pg.pics:
        im = {"@type": "ImageObject", "contentUrl": ADDRESS + where(v), "caption": v["alt"], "width": v["w"], "height": v["h"], "creditText": v["c"], "acquireLicensePage": v["u"] if v["u"].startswith("http") else ADDRESS + v["u"]}
        if SITE.LAW[v["lic"]]: im["license"] = SITE.LAW[v["lic"]]
        if im not in ims: ims.append(im)
    if ims: a["image"] = ims
    return {"@context": "https://schema.org", "@graph": [a, site, WHO] + ([{"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": k, "name": x, "item": u} for k, (x, u) in enumerate(crumbs, 1)]}] if len(crumbs) > 1 else [])}


ICON = re.search(r'<meta name="theme-color"[^>]*>\n<link rel="icon"[^>]*>', (ROOT / "tools/tree/page.html").read_text())[0]
BULB = "https://www.hopcade.com/g/what-a-light-bulb-needs"      # our small game about the light bulb; tools/tree/page.html has the same address
BAR = (ROOT / "tools/bar.js").read_text()      # what does not fit leaves the bar, on every page
LOOK = (ROOT / "tools/look.css").read_text()      # the colors, the lettering and the bar: one file for every page
FONTS = (ROOT / "tools/tree/fonts.css").read_text().replace("url(fonts/", "url(../fonts/")
KIND = dict(trip="trip", theme="story", soft="page", deep="page", found="story")


def head(title, desc, path, card, up, kind="website"):
    """What stands in the head of every page: the words and the picture of a link preview, the address, the icon."""
    og = [("og:type", kind), ("og:site_name", TITLE), ("og:title", title), ("og:description", desc), ("og:url", ADDRESS + path), ("og:image", f"{ADDRESS}cards/{card}.png"), ("og:image:width", "1200"), ("og:image:height", "675" if card.startswith("found-") else "630"), ("og:image:alt", f"{TITLE}. {SAID[card]}")]
    return f"""<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{ADDRESS}{path}">
{chr(10).join(f'<meta property="{k}" content="{E(v)}">' for k, v in og)}
<meta name="twitter:card" content="summary_large_image">
<link rel="apple-touch-icon" href="{up}icon.png">
<link rel="alternate" type="application/atom+xml" title="{E(TITLE)}" href="{up}feed.xml">"""


def found_link(up): return f'<a class=f href="{up}found/">Found</a>' if FOUND else ""


def bar(up, cls=""):
    """The bar of the map, with the same places in it."""
    return f'<nav class="top{cls}" aria-label="The site"><div class=wrap><a class=home href="{up or "./"}">{E(TITLE)}</a><a class=w href="{up or "./"}#time">Time</a><a class=w href="{up or "./"}#fields">Fields</a><a href="{up or "./"}#missed">Missed</a><a href="{up}stories/">Stories</a>{found_link(up)}<a href="{up}game/">Game</a><a class=w href="{BULB}" target="_blank" rel="noopener">Light bulb</a><a href="{up or "./"}#find">Find</a></div></nav><script>{BAR}</script>'


def foot(up):
    pg = Page("x", ""); made = pg.text(list(MADE), False)[0]
    ours_ = f'<a href="{up}found/">Found</a>' if FOUND else ""
    return f'<footer class=site><p class=ways><a href="{up or "./"}">The tree</a><a href="{up}stories/">Stories</a>{ours_}<a href="{up or "./"}#missed">What everyone missed</a><a href="{up}game/">Game</a><a href="{BULB}" target="_blank" rel="noopener">Light bulb</a><a href="{up}about/">About</a><a href="{up}credits/">Credits</a></p><p class=made>{made}</p></footer>'


def frame(pg):
    url = ADDRESS + (pg.slug + "/" if pg.slug else ""); up = pg.up; D = getattr(pg, "day", DAY)
    full = pg.title if TITLE in pg.title or len(pg.title) > 60 else f"{pg.title} | {TITLE}"
    dates = f"Published <time datetime=\"{D['published']}\">{day(D['published'])}</time>. Updated <time datetime=\"{D['updated']}\">{day(D['updated'])}</time>. " if D else ""
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(full)}</title>
{head(pg.title, pg.desc, pg.slug + "/", getattr(pg, "card", None) or KIND[pg.group], up, "article" if pg.kind == "Article" else "website")}
<link rel="alternate" type="text/markdown" href="{copy(url)}">
{ICON}
<link rel="stylesheet" href="{up}assets/pages.css">
<script type="application/ld+json">{json.dumps(data(pg), ensure_ascii=False).replace("</", "<" + chr(92) + "/")}</script>
</head>
<body class="is-{pg.group}">
{bar(up)}
<main>
{chr(10).join(pg.h)}
<p class=dates>{dates}<a href="{up}{pg.slug}.md">This page as plain text</a>.</p>
</main>
{foot(up)}
</body>
</html>
"""


def markdown(pg):
    D = getattr(pg, "day", DAY); url = ADDRESS + (pg.slug + "/" if pg.slug else ""); h, rest = pg.m[0], pg.m[1:]
    return "\n\n".join([h, f"URL: {url}\nThis copy: {copy(url)}\n" + (f"Published: {D['published']}\nUpdated: {D['updated']}\n" if D else "") + f"Cite as: {MAKER}, \"{pg.title}\", {TITLE}, {url}" + (f", updated {D['updated']}" if D else ""), *rest,
                        f"Made by {MAKER}, who runs [{SET['runs']}]({SET['runs_site']})."]) + "\n"


def tree(out, pages, first):
    """The tree itself, in front. The page is the one of site/history, with the head, the words for readers without the program, and the foot."""
    shutil.copytree(B.SITE, out, dirs_exist_ok=True); f = out / "index.html"; t = f.read_text()
    t = SITE.once(t, "<title>%NAME%</title>\n<!--HEAD-->", f'<title>{E(first.title)}</title>\n{head(first.title, first.desc, "", "site", "")}\n<link rel="alternate" type="text/markdown" href="{copy(ADDRESS)}">\n'
                  f'<script type="application/ld+json">{json.dumps(data(first), ensure_ascii=False).replace("</", "<" + chr(92) + "/")}</script>\n<style>.js .nojs,.deep #m>.plain{{display:none}}.plain{{min-height:100vh}}.nojs h2{{margin:28px 0 8px}}.nojs li{{margin:6px 0}}</style>\n'
                  '<script>document.documentElement.classList.add("js",...(location.hash.length>1?["deep"]:[]))</script>')
    t = SITE.once(t, "<!--PLAIN-->", f'<section class="open plain"><div class="wrap">{chr(10).join(first.h)}</div></section>')
    t = SITE.once(t, "<!--FOOT-->", foot(""))
    if FOUND:      # the way to the found stories, in the bar and beside the other two doors
        t = SITE.once(t, '<a href="stories/">Stories</a><a href="game/">', '<a href="stories/">Stories</a>' + found_link("") + '<a href="game/">')
        t = SITE.once(t, '<a href="game/"><b>Play:', f'<a href="found/"><b>Found in old newspapers</b><span>{NUMBER(len(FOUND))} invention{"s" * (len(FOUND) != 1)} that we came upon ourselves, each marked speculative, with the old page to read.</span></a>' + '<a href="game/"><b>Play:')
    t = SITE.once(t, ".catch(()=>{document.getElementById('m').innerHTML=", ".catch(()=>{document.documentElement.className='';document.getElementById('m').innerHTML=")
    if not t.rstrip().endswith("</script>\n</body>\n</html>"): raise SystemExit("the tree's page does not end as expected")
    to = dict(i={p.id: p.slug for g in ("deep", "soft") for p in pages if p.group == g and p.id}, t={p.id: p.slug for p in pages if p.group == "trip"}, thread={p.id: p.slug for p in pages if p.group == "theme"})
    t = t[:t.rindex("</body>")] + f'<script>const PAGES={json.dumps(to, separators=(",", ":"))},REPO={json.dumps(REPO)},EARLIER={json.dumps({i: [f["line"], f["title"], f["address"]] for i, f in FOUND_OF.items()}, ensure_ascii=False).replace("</", "<" + chr(92) + "/")}</script>\n<script src="extra.js"></script>\n</body>\n</html>\n'
    f.write_text(t); SITE.public_missed(out / "d/missed.js"); shutil.copy(HERE / "tree-extra.js", out / "extra.js")


def puzzle(out):
    """The daily puzzle, in game/. Its lettering is the map's, from fonts/."""
    d = out / "game"; shutil.copytree(ROOT / "site/first", d)
    for f in d.iterdir():
        if f.suffix in (".html", ".js", ".css"): f.write_text(f.read_text().replace("../history/", "../"))
    (d / "type.css").write_text(FONTS + LOOK)
    for f, path, desc in (("index.html", "game/", "Four short rounds about inventions, new every day. The first one takes one tap: which is older?"),
                          ("order.html", "game/order", "Five inventions, one line. Put the oldest at the top. A new puzzle every day.")):
        t = (d / f).read_text(); t = re.sub(r'<meta name="description"[^>]*>\n', "", t); t = re.sub(r'<meta name="referrer"[^>]*>\n', "", t)
        t = SITE.once(t, "<!--SHARE-->", head(GAME, desc, path, "game", "../")); t = SITE.once(t, "<!--ICON-->", ICON)
        t = SITE.once(t, "<!--NAV-->", bar("../")); (d / f).write_text(SITE.once(t, "<!--FOOT-->", foot("../")))


# ---- the check of what was written

class Look(HTMLParser):
    def __init__(s): super().__init__(); s.h1, s.a, s.ids, s.img, s.words, s.off = 0, [], set(), [], [], 0
    def handle_starttag(s, tag, at):
        at = dict(at); s.h1 += tag == "h1"; s.off += tag in ("script", "style", "title")
        if at.get("id"): s.ids.add(at["id"])
        if tag == "a": s.a.append(at.get("href", ""))
        if tag == "img": s.img.append(at); s.a.append(at["src"])
    def handle_endtag(s, tag): s.off -= tag in ("script", "style", "title")
    def handle_data(s, d):
        if not s.off: s.words.append(d)


def check(out, pages):
    bad, total, seen = [], 0, {}
    ids = set(N) | set(CASE); trips = {t["id"] for t in TR.read()}; threads = {t["id"] for t in B.threads()["threads"]}
    for pg in pages:
        f = out / pg.slug / "index.html"; L = Look(); L.feed(f.read_text()); w = words(" ".join(L.words)); total += w; pg.words = w
        if L.h1 != 1: bad.append(f"{pg.slug}: {L.h1} h1")
        for k in ("title", "desc"):
            v = getattr(pg, k)
            if (k, v) in seen: bad.append(f"{pg.slug}: the same {k} as {seen[k, v]}")
            seen[k, v] = pg.slug
        if not 50 <= len(pg.desc) <= 160: bad.append(f"{pg.slug}: a description of {len(pg.desc)} letters")
        for im in L.img:
            if not im.get("alt"): bad.append(f"{pg.slug}: a picture without words")
        if pg.group == "soft" and sum(a.startswith(f"{REPO}/issues/new?") for a in L.a) != bool(REPO): bad.append(f"{pg.slug}: not one way to say that something is wrong")
        for a in L.a:
            if a.startswith("mailto:"): bad.append(f"{pg.slug}: a mail address")
            if a.startswith(("http", "mailto:")): continue
            p, _, h = a.partition("#")
            to = (f.parent / p).resolve() if p else f
            to = to / "index.html" if to.is_dir() else to
            if not to.exists(): bad.append(f"{pg.slug}: {a} leads nowhere"); continue
            home = to == out / "index.html"
            if h and to == f and not home and h not in L.ids: bad.append(f"{pg.slug}: no place #{h}")
            if h and to != f and not home and f'id={h}>' not in to.read_text(): bad.append(f"{pg.slug}: {a} is no place on that page")
            if h and home:
                b = h.split("/")
                if not (h in ("find", "time", "fields", "missed", "waits") or b[0] == "i" and b[1] in ids or b[0] == "need" and b[1] in SHARED or b[0] == "t" and b[1] in trips or b[0] == "thread" and b[1] in threads): bad.append(f"{pg.slug}: the tree has no #{h}")
    return bad, total


def main():
    global ADDRESS
    a = argparse.ArgumentParser(); a.add_argument("--fresh", action="store_true"); a.add_argument("--all", action="store_true"); a.add_argument("--found", action="store_true"); a.add_argument("--out", default=str(ROOT / "out/site")); a.add_argument("--address", default=SET["address"]); a = a.parse_args()
    if not re.fullmatch(r"https?://[^/\s\"<>]+/(?:[^\s\"<>?#]*/)?", a.address): raise SystemExit("the address is a full one that ends with /")
    ADDRESS, out = a.address, Path(a.out).expanduser().resolve(); lists = out.with_name(out.name + "-lists"); base = urlsplit(ADDRESS).path
    if out.exists():
        if not (out / ".made-here").exists(): raise SystemExit(f"{out} is there and was not made by this program; name another folder")
        shutil.rmtree(out); shutil.rmtree(lists, ignore_errors=True)
    out.mkdir(parents=True); (out / ".made-here").write_text("made by tools/pages/build.py\n")
    pages = [road("trip", i, s) for i, s in LIST["trip"]] + [road("theme", i, s) for i, s in LIST["theme"]]
    thin = 0
    soft = [invention(*x) for x in LIST["soft"]]
    for p in soft:
        if p.bad: thin += 1; print(f"BAD {p.id}: {'; '.join(p.bad)}")
    pages += soft + [deep(*x) for x in the_deep()]; first = front(pages); all_ = pages + [stories(pages), about(), credits(), *field_credits()] + ([found_front(), *map(found_story, FOUND)] if FOUND else [])
    if (x := {p.slug for p in all_} & {"d", "img", "fonts", "assets", "cards", "game", "tree"}): raise SystemExit(f"these addresses are taken by the site itself: {x}")
    tree(out, pages, first); puzzle(out)
    for f in filter(seen_here, FOUND): shutil.copy(ROOT / "site/found" / Path(f["picture"]["f"]).name, out / "img")
    (out / "assets").mkdir(); (out / "assets/pages.css").write_text(FONTS + LOOK + (HERE / "pages.css").read_text())
    for p in all_: (out / p.slug).mkdir(); (out / p.slug / "index.html").write_text(frame(p)); (out / (p.slug + ".md")).write_text(markdown(p))
    (out / "index.md").write_text(markdown(first))
    # the pictures for link previews are drawn once for a name; a new name or a new count draws them again
    made = ROOT / "site/cards/made.json"; want = dict(look=hashlib.sha1((LOOK + ICON).encode()).hexdigest()[:8], name=TITLE, game=GAME, n=len(nodes), sentence=sentence(), back=SET["back_to"], ways=[SAY.said(w, SAYS) for w in ways()], says={i: SAYS[i] for w in ways() for i in w})
    if (not made.exists() or json.loads(made.read_text()) != want) and not (ours or shutil.which("uv")): print("the pictures for link previews are the old ones: to draw them again this needs uv (https://docs.astral.sh/uv/)")
    elif not made.exists() or json.loads(made.read_text()) != want:
        print("the pictures for link previews are drawn again (tools/site/cards.py)", flush=True)
        if subprocess.run(["uv", "run", "--no-project", "--with", "pillow==11.3.0,fonttools==4.59.0,brotli==1.1.0,pyyaml==6.0.3", "python", str(ROOT / "tools/site/cards.py"), json.dumps(want)], stdin=subprocess.DEVNULL).returncode: raise SystemExit("no pictures for link previews")
    # and the picture for sharing of each found story, when its words or its strip are new
    made = ROOT / "site/cards/found.json"; was = json.loads(made.read_text()) if made.exists() else {}
    want = {f["address"]: dict(share=f["share"], at=f["at"], picture=hashlib.sha1((ROOT / "site/found" / Path(f["picture"]["f"]).name).read_bytes()).hexdigest()[:8] if seen_here(f) else "", name=TITLE, look=hashlib.sha1(LOOK.encode()).hexdigest()[:8]) for f in FOUND}
    if new := {k: v | dict(file=f"site/found/{Path(f['picture']['f']).name}" if seen_here(f) else "") for (k, v), f in zip(want.items(), FOUND) if was.get(k) != v or not (ROOT / f"site/cards/{k}.png").exists()}:
        if not shutil.which("uv"):
            if any(not (ROOT / f"site/cards/{k}.png").exists() for k in new): raise SystemExit("a found story has no picture for sharing; to draw it this needs uv (https://docs.astral.sh/uv/)")
            print("the pictures for sharing of these stories are the old ones: " + ", ".join(new))
        elif subprocess.run(["uv", "run", "--no-project", "--with", "pillow==11.3.0,fonttools==4.59.0,brotli==1.1.0,pyyaml==6.0.3", "python", str(ROOT / "tools/site/found_cards.py"), json.dumps(new)], stdin=subprocess.DEVNULL).returncode: raise SystemExit("no pictures for sharing")
        else: made.write_text(json.dumps(want, ensure_ascii=False, indent=1) + "\n")
    shutil.copytree(ROOT / "site/cards", out / "cards", ignore=shutil.ignore_patterns("made.json", "found.json", "icon.png", *([] if FOUND else ["found-*"]))); shutil.copy(ROOT / "site/cards/icon.png", out / "icon.png")
    lost = (ROOT / "tools/site/404.html").read_text().replace("<!--ICON-->", ICON).replace("<!--NAV-->", bar(base)).replace("<!--FOOT-->", foot(base)).replace("%BASE%", base); (out / "404.html").write_text(lost)
    # the names go in at the end, in one place
    word = {"%NAME%": TITLE, "%GAME%": GAME, "%SENTENCE%": sentence(), "%BACK%": SET["back_to"], "%FOLLOW%": " ".join(">".join(w) for w in ways())}
    for f in [out / "index.html", out / "404.html", *(f for f in (out / "game").iterdir() if f.suffix in (".html", ".js"))]:
        t = f.read_text()
        for k, v in word.items(): t = t.replace(k, v)
        f.write_text(t)
    # the lists
    up = DAY and DAY["updated"]; url = lambda p: ADDRESS + (p.slug + "/" if p.slug else ""); day_of = f"<lastmod>{up}</lastmod>" if up else ""
    (out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"<url><loc>{u}</loc>{day_of}</url>\n" for u in [*map(url, [first, *all_]), ADDRESS + "game/", ADDRESS + "game/order"]) + "</urlset>\n")
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {ADDRESS}sitemap.xml\n")
    (out / "pages.json").write_text(json.dumps([dict(address=url(p), title=p.title, description=p.desc, **(dict(updated=up) if up else {})) for p in [first, *all_]], ensure_ascii=False, indent=1) + "\n")
    (out / "llms.txt").write_text(f"# {TITLE}\n\n> {sentence()} Made by {MAKER}. Each fact has a source and the words quoted from it.\n\nEach page has a Markdown copy: take off the trailing slash and add `.md`. The front page's copy is {copy(ADDRESS)}\n\n## Pages\n\n"
        + "".join(f"- [{p.title}]({url(p)}): {p.desc}\n" for p in [first, *all_] if not p.slug.startswith("credits-")) + f"- [{GAME}]({ADDRESS}game/): a small puzzle for every day; it needs JavaScript\n")
    if DAY: (out / "feed.xml").write_text(f'<?xml version="1.0" encoding="utf-8"?>\n<feed xmlns="http://www.w3.org/2005/Atom">\n<title>{E(TITLE)}</title>\n<subtitle>{E(sentence())}</subtitle>\n<id>{ADDRESS}</id>\n<link href="{ADDRESS}"/>\n<link rel="self" href="{ADDRESS}feed.xml"/>\n<updated>{up}T00:00:00Z</updated>\n<author><name>{E(MAKER)}</name><uri>{SET["maker_site"]}</uri></author>\n'
        + "".join(f'<entry><title>{E(p.title)}</title><id>{url(p)}</id><link href="{url(p)}"/><published>{DAY["published"]}T00:00:00Z</published><updated>{up}T00:00:00Z</updated><summary>{E(p.desc)}</summary></entry>\n' for p in pages if p.group in ("trip", "theme")) + "</feed>\n")
    (out / "_headers").write_text(SITE.HEADERS); (out / ".assetsignore").write_text(".made-here\n")
    (out / "_redirects").write_text("".join(f"{base}{a} {base}{b} 301\n" for a, b in (("tree", ""), ("tree/", ""), ("tree/index.html", ""), ("tree/*", ":splat"))))
    # ---- the checks
    bad, total = check(out, [first, *all_]); gone, count = ours.old_addresses(out, lists, ADDRESS) if ours else ([], 0); bad += gone; lists.mkdir(parents=True, exist_ok=True)
    (lists / "links.txt").write_text("".join(f"{p.title}\t{url(p)}\t{copy(url(p))}\n" for p in [first, *all_]))
    files = [f for f in out.rglob("*") if f.is_file()]
    bad += [f"private: {x}" for x in SITE.private(out, ADDRESS, ours and ours.PRIVATE)]
    for f in out.glob("*.md"):
        if SITE.PRIVATE.search(f.read_text().replace(ADDRESS, "")): bad.append(f"private: {f.name}")
    for f in files:
        if f.suffix not in (".html", ".js", ".css", ".txt", ".xml", ".md", ".json"): continue
        s = f.read_text()
        for where, t in [("", s), *(("in the packed data of ", SITE.unpack(x)) for x in SITE.PACKED.findall(s))]:
            if "OFL-" not in f.name and (k := len(B.mails(t, set()))): bad.append(f"{where}{f.relative_to(out)}: {k} mail address(es)")
        if "mailto:" in s: bad.append(f"{f.relative_to(out)}: a mail link")
        if (k := re.search(r"%(?:NAME|GAME|SENTENCE|BACK|FOLLOW|BASE)%|<!--(?:HEAD|PLAIN|NAV|FOOT|ICON|SHARE)-->", s)): bad.append(f"{f.relative_to(out)}: {k[0]} was not filled in")
        if ours and ADDRESS == SET["address"] and f.suffix == ".html" and ours.OLD_NAMES.search(s): bad.append(f"{f.relative_to(out)}: still names an old address")
    bad += [f"over 200 KB: {f.name}" for f in files if f.suffix == ".webp" and f.stat().st_size > 200_000]
    if len(files) > 20000 or any(f.stat().st_size > 25 * 2**20 for f in files): bad.append("over Cloudflare's free limits")
    bad += [f"{p.slug}: not small letters and hyphens" for p in all_ if not re.fullmatch(r"[a-z0-9-]+", p.slug)]
    if ours and ADDRESS == SET["address"]: ours.worker(SET)
    print("\n".join("BAD " + b for b in bad))
    print(f"{out}: {TITLE}, {ADDRESS}: {len(all_) + 1} pages and the puzzle, {total:,} words; {len(files)} files, {sum(f.stat().st_size for f in files) / 1e6:.1f} MB; {count} old addresses; {len(bad) + thin} wrong. " + ("FAILED" if bad or thin else "PASSED"))
    if not DAY: print("NOT FOR RELEASE: no page has a date. Set day | release in tree/pages.txt on that day and build again")
    return int(bool(bad or thin))


if __name__ == "__main__":
    sys.exit(main())
