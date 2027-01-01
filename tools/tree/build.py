#!/usr/bin/env python3
"""Read the tree (tree/f-<field>.txt, tree/src/<field>.yaml), check it, and build the page.

  build.py check [RECORD ...]              the rules for the whole tree, and the quotes of these records only, against their opened sources: for a small change
  build.py check [--field ID] [--strict]   ids, order of time, joins, and every quote against its opened source
                                           --field: one file alone; links to records of other fields that are
                                           not written yet are listed and do not fail
                                           --no-quotes: opens no source at all. --strict: also fail on anything without a source and a quote
  build.py cite  [--field ID]              share of claims with a source, sources by kind, and what has none
  build.py titles [--again]                open every Wikipedia page that is new in the records, and keep its title and address in tree/titles.json.
                                           Must have the web. Run it when a w: source is new. --again: open the old ones too
  build.py page [--draft]                  write site/history: index.html (names, years and links) and d/ (one file per field, and the words to search)
                                           --draft: leave out links to records, and sources, that are not there, and list them
  build.py explore FILE all              the same with every judged thing in it, so that the search of the toy opens each of them
  build.py explore FILE                    write FILE (explore.json) from the records that open into parts and ways; "aside" in place of FILE lists the links that are no parts
  build.py trips                           check the guided trips (tree/trips.yaml): stops, links and subjects
  build.py count                           inventions, links, sources
"""
import base64, collections, datetime, functools, gzip, hashlib, json, os, re, sys
from pathlib import Path
import yaml
import sources as S

ROOT, TREE = S.ROOT, S.TREE
FIELDS = {"fire-metal": "Fire and metal", "stone-build": "Stone, building and making", "food-land": "Food and land", "cloth": "Cloth and thread",
          "land-travel": "Travel on land", "ships-sea": "Ships and the sea", "air-space": "Air and space", "power": "Power and engines", "war": "War",
          "time-measure": "Time and measure", "glass-light": "Glass and light", "word-signal": "Words and signals", "count-compute": "Counting and computing",
          "electric": "Electricity and electronics", "chemistry": "Chemistry and materials", "medicine": "Medicine",
          "home": "In and around the house", "food-drink": "Food and drink", "safety": "Safety and rescue", "play": "Games and sport",
          "music-art": "Music and art", "money-law": "Money, law and trade", "materials": "Materials", "lab": "Tools of research",
          "inside-vehicles": "Inside cars, ships and planes", "inside-devices": "Inside electronics", "cheap": "When it got cheap", "lost-failed": "Lost, failed or found twice",
          "ideas": "How the world works", "east-asia": "China, Korea and Japan", "south-asia": "India and Southeast Asia",
          "middle-east": "The Middle East, Central Asia and the Himalaya", "africa": "Africa", "americas": "The Americas", "oceania": "Australia and the Pacific",
          "soft-languages": "Programming languages", "soft-systems": "Operating systems", "soft-craft": "How software is made",
          "soft-algorithms": "Algorithms", "soft-data": "Databases and big stores", "soft-network": "Networks and the web",
          "soft-security": "Secrets and safety", "soft-office": "Screens and office work", "soft-social": "People, phones and shops",
          "soft-games": "Games and 3D", "soft-media": "Pictures, sound and film", "soft-ai": "Artificial intelligence",
          "soft-science": "Science by computer",
          "soft-company": "Software that companies run on", "soft-press": "News, press and marketing", "soft-now": "Software since 2010",
          "machines": "Whole computers and what hangs on them", "chips": "Chips and how they are made"}      # shelves of their own, so that no older part gets heavier on a phone
# Second files for a region. Each has its own file and sources, and on the page it stands on the shelf named here, with no heading of its own.
MORE = {"more-south-asia": "south-asia", "more-southeast-asia": "south-asia", "more-africa": "africa", "more-middle-east": "middle-east",
        "more-latin-america": "americas", "more-oceania-north": "oceania",
        "far-east": "east-asia", "central-asia": "middle-east", "africa-three": "africa", "latin-america": "americas",
        "pacific-isles": "oceania", "austral": "oceania", "far-north": "americas", "persia-arab": "middle-east", "sahara": "africa",
        "south-india": "south-asia", "sea-islands": "south-asia", "andes-amazon": "americas", "caribbean": "americas",
        "in-out": "machines", "net-rooms": "machines",
        "soft-rented": "soft-company", "soft-new-ai": "soft-ai"}
# This file holds two regions: these records are from North America and stand on that shelf.
NORTH = {"more-oceania-north-" + i for i in """cliff-house inuit-print cherokee-phone siku-app wampum birchbark-press black-pots umiak etched-shell pemmican
plank-house maple-sugar bent-box snow-house cherokee-paper lacrosse-rules gut-coat""".split()}


# The Arctic file goes round the whole pole. Its records from Greenland, Canada and Alaska stand under "The Americas"; those from Norway, Sweden,
# Finland and Russia have no shelf of their own region, so each stands under its subject.
OLD_NORTH = {"far-north-two-skis": "land-travel", "far-north-drum": "music-art", "far-north-sled-house": "land-travel", "far-north-ice-tunnels": "food-land",
             "far-north-houses-on-piles": "stone-build", "far-north-ice-hotel": "stone-build"}


def shelf_of(n):
    """The field under which the page shows this record."""
    return "americas" if n["id"] in NORTH else OLD_NORTH.get(n["id"], MORE.get(n["field"], n["field"]))


# How the page shelves the fields. A field that is not named here stands under the last heading.
GROUPS = [("Making things", "fire-metal stone-build cloth chemistry materials power electric war"),
          ("Living", "home food-land food-drink medicine safety play music-art money-law"),
          ("Getting about", "land-travel ships-sea air-space"),
          ("Knowing and telling", "ideas time-measure glass-light word-signal count-compute machines chips lab"),
          ("Around the world", "africa middle-east south-asia east-asia oceania americas"),
          ("Programs", " ".join(f for f in FIELDS if f.startswith("soft-"))),
          ("Other ways in", "inside-vehicles inside-devices cheap lost-failed")]
WIDER = "home food-drink safety play music-art money-law materials lab inside-vehicles inside-devices cheap lost-failed".split()
KINDS = ("paper", "museum", "primary", "reference", "encyclopedia")
LINES = [("fire", "Fire and metal"), ("make", "Making and building"), ("food", "Food and land"), ("move", "Getting about"), ("power", "Power and engines"), ("war", "War"),
         ("time", "Measure and time"), ("glass", "Glass and light"), ("word", "Words and pictures"), ("comp", "Counting and computing"), ("elec", "Electricity"), ("chem", "Chemistry and medicine"),
         ("trade", "Money and law"), ("play", "Games and sport"), ("soft", "Software")]   # soft stays last: the page counts on it
AGES = [(-10**9, "First fires", "First fires", "Before 4000 BC", "Heat, sharp edges and seeds. Almost everything later is one of these three, improved."),
        (-4000, "Bronze and clay", "Bronze and clay", "4000 to 500 BC", "Once metal could be cast, wood could be cut true. Then came wheels, ships and wide fields."),
        (-500, "Mills and empires", "Mills and empires", "500 BC to AD 1000", "China casts iron and makes paper. Rome pours concrete. Some of it is then lost for a thousand years."),
        (1000, "Powder and clockwork", "Powder and clockwork", "1000 to 1450", "Gunpowder, the compass and the clock travel along the same roads."),
        (1450, "Print and lenses", "Print and lenses", "1450 to 1700", "Books get cheap, so eyes need help, so there are lenses to play with."),
        (1700, "Coal and steam", "Coal and steam", "1700 to 1850", "A pump for wet coal mines becomes the engine of everything."),
        (1850, "Steel and current", "Steel and current", "1850 to 1945", "Cheap steel and the dynamo arrive close together. The lights come on."),
        (1945, "Silicon", "Silicon", "1945 to 1970", "Very pure sand, very good clocks, and machines that take orders in writing."),
        (1970, "Small computers", "Small computers", "1970 to 1990", "A computer gets small and cheap enough to own. Then it needs something to do."),
        (1990, "Joined up", "Everything joined up", "1990 to today", "The machines find each other, and so do the people.")]
# What up and down means on the chart: ten subjects, from what a hand can hold (food, fire) down to what only a mind can hold (words, computers). Every lane stands in one row.
# Two subjects have no row, and their dots are not drawn: war, and medicine. Their records stay in the tree, in the search and in the counts.
ROWS = [("Food", "food"), ("Fire", "fire"), ("Making", "make chem"), ("Travel", "move"), ("Power", "power elec"), ("Light", "glass"), ("Measuring", "time"), ("Words", "word"), ("Money & play", "trade play"), ("Computers", "comp soft")]
NOT_DRAWN = {"war", "medicine", "body"}
# Programs that live in the older fields. On the page they stand in the lane of the programs, so that a program leads down into its machine.
# What sort of thing a record is (the line 't|'): the word on the page, and what it means.
SORTS = {"found": ("Found", "Nature does this already. Somebody noticed it."),
         "made": ("Made", "A thing that somebody made, or a way to make one."),
         "thought": ("Thought up", "A rule or a way of doing things. It lives in heads and in agreements.")}
PROGRAMS = set("""first-program compiler time-sharing unix relational-database email public-key spreadsheet neural-net backpropagation free-software web mp3 fast-fourier
search-engine shared-encyclopedia cloud bitcoin phone-money deep-learning transformer-model""".split())
REGIONS = "ideas east-asia south-asia middle-east africa americas oceania".split()
YAML_DIR = ROOT / "data"
MAX_WORDS = 25
START = "stone-tools"
MAILS = re.compile(r"(?:\{[^{}@]*\}|[\w.%+'-]+)\s?(?:@|%40|&#64;)\s?[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}")      # also {ann, bob}@example.org, as papers print it
MESSAGE = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}(?:@|%40)[\w.-]+")        # the number of a message, in the address of a mail archive: no person's
NO_WORDS = re.compile(r"—|\brevolutioni[sz]|\bgame.chang|\bgroundbreaking\b", re.I)
ABBR = re.compile(r"\b(?:St|Dr|Mr|Mrs|Ms|Prof|No|vs|c|ca|e\.g|i\.e|U\.S|[A-Z])\.")


def mails(text, own=()):
    """The mail addresses in a text that are not our own. Whoever calls it says where they stand, and does not print them."""
    return [m for m in MAILS.findall(text) if m not in own and not MESSAGE.fullmatch(m)]


# ---- reading

def cites(parts, where, bad):
    """The tail of a line: source | "quote" | source | "quote" ..."""
    parts = list(parts)
    while parts and not parts[-1]:
        parts.pop()
    if len(parts) % 2:
        bad.append(f"{where}: a source and its quote come in pairs; this line has {len(parts)} parts after its text (no '|' inside a quote)")
        parts.pop()
    out = []
    for r, q in zip(parts[::2], parts[1::2]):
        if len(q) > 1 and q[0] in "\"“" and q[-1] in "\"”":
            q = q[1:-1]
        out.append((r, q, where))
    return out


def points(text, where, bad):
    """The figures of a $ line: [(year, the value as it is written)]."""
    out = []
    for x in text.split():
        m = re.fullmatch(r"(-?\d{1,4})=(\d+(?:\.\d+)?)", x)
        if m: out.append((int(m[1]), m[2]))
        else: bad.append(f"{where}: {x!r} is not year=value (digits and a point only: no comma, no sign, no unit, no space)")
    return out


def kind_of(text):
    """The first part of a '<|' line: (earlier id, why it is no part: 'grew out of', 'helped by', 'made for', 'in place of' or '', the shared need that the earlier thing fills there)."""
    import explore
    k, _, i = (x.strip() for x in text.rpartition(":"))
    return (i, k, "") if k in explore.ASIDE else (i, "", k)


def number_of(i, f):
    """The number of the link from record i to the earlier record f."""
    return hashlib.sha1(f"{i}<{f}".encode()).hexdigest()[:8]


@functools.lru_cache(None)
def closed_sorts():
    """Records on closed subjects, by number only (tree/unsorted-kinds.txt). Nobody sorted them, and they carry no 't|' line."""
    f = TREE / "unsorted-kinds.txt"
    return frozenset(l for l in f.read_text().split("\n") if l and l[0] != "#") if f.exists() else frozenset()


def check_sort(n):
    """What is wrong with the 't|' line of a record, or nothing."""
    s, shut = n.get("sort", []), number_of(n["id"], "") in closed_sorts()
    if shut: return [f"{n['at']}: {n['id']} is on a closed subject and carries no 't|' line; take it out"] if s else []
    if not s: return [f"{n['at']}: {n['id']} does not say what sort of thing it is; write 't| found', 't| made' or 't| thought'"]
    if len(s) > 1 or s[0] not in SORTS: return [f"{n['at']}: {n['id']}: 't|' stands once and says found, made or thought, not {' and '.join(map(repr, s))}"]
    return []


@functools.lru_cache(None)
def unsorted():
    """Links that nobody has sorted into the two kinds, by number only (tree/unsorted.txt). They stand as '<|', as they were."""
    f = TREE / "unsorted.txt"
    return frozenset(l for l in f.read_text().split("\n") if l and l[0] != "#") if f.exists() else frozenset()


def read_file(f, bad):
    field, nodes, cur = f.stem.removeprefix("f-"), [], None
    for no, raw in enumerate(f.read_text().splitlines(), 1):
        if not raw.strip() or raw.startswith("#"):
            continue
        where = f"{f.name}:{no}"
        p = [x.strip() for x in raw[1 if raw[0] == "@" else 2:].split("|")]
        if raw[0] == "@":
            try:
                i, name, y, when, place, line, what = p
                cur = dict(id=i, name=name, y=int(y), when=when, where=place, line=line, what=what, field=field, at=where,
                           whatc=[], also="", tell=[], story=[], doubt=[], wait=None, needs=[], wants=[], dates=[], charts=[], joins=[], inside=[], prices=[])
            except ValueError:
                bad.append(f"{where}: a record needs 7 parts (id, name, year, when, where, lane, what), this has {len(p)}, and the year must be a whole number")
                cur = None
                continue
            nodes.append(cur)
            continue
        if cur is None:
            continue
        k = raw[0]
        if len(raw) < 3 or raw[1] != "|":
            bad.append(f"{where}: a line starts with a mark and '|'")
        elif k == "=": cur["whatc"] += cites(p, where, bad)
        elif k == "d": cur["dates"] += cites(p, where, bad)
        elif k == "a": cur["also"] = p[0]
        elif k == "e": cur["eg"] = p[0]
        elif k == "E":
            if len(p) != 2: bad.append(f"{where}: E needs the id of the invention that this is an example of, and how a sentence says the example")
            else: cur["of"], cur["eg"] = p
        elif k == "x": cur["tell"].append(dict(t=p[0], c=cites(p[1:], where, bad), at=where))
        elif k == "s": cur["story"].append(dict(t=p[0], c=cites(p[1:], where, bad), at=where))
        elif k == "?": cur["doubt"].append(dict(t=p[0], c=cites(p[1:], where, bad), at=where))
        elif k == "W":
            if len(p) < 2: bad.append(f"{where}: W needs years and a reason")
            elif not re.fullmatch(r"[1-9][0-9]{0,2}(?:,[0-9]{3})*|[1-9][0-9]*", p[0]):
                bad.append(f"{where}: W needs a whole number of years above zero, as 40, 1200 or 1,200; this is {p[0]!r}")
            else: cur["wait"] = dict(n=p[0], t=p[1], c=cites(p[2:], where, bad), at=where)
        elif k == "<":
            if len(p) < 2: bad.append(f"{where}: a link needs an id and a reason")
            else:
                i, aside, need = kind_of(p[0])
                cur["needs"].append(dict(f=i, w=p[1], c=cites(p[2:], where, bad), at=where, old=number_of(cur["id"], i) in unsorted(), aside=aside, grew=aside == "grew out of", need=need))
        elif k == "~":
            if len(p) < 2: bad.append(f"{where}: a link needs an id and a reason")
            else: cur["wants"].append(dict(f=p[0], w=p[1], c=cites(p[2:], where, bad), at=where))
        elif k == "P":
            if len(p) < 2: bad.append(f"{where}: P needs the id of the whole and what this part does in there")
            else: cur["inside"].append(dict(f=p[0], w=p[1], c=cites(p[2:], where, bad), at=where))
        elif k == "$":
            if len(p) < 2: bad.append(f"{where}: $ needs the unit in words, and then year=value year=value ...")
            else:
                v = points(p[1], where, bad)    # s: the points for the page; raw: each value as it is written
                cur["prices"].append(dict(t=p[0], s=[[y, float(x)] for y, x in v], raw=[x for _, x in v], c=cites(p[2:], where, bad), at=where))
        elif k == "C": cur["charts"].append(p)
        elif k == "t": cur.setdefault("sort", []).append(p[0])
        elif k == "K": cur["joins"].append(p[0])
        elif k == "o":      # a part that only some ways of the thing ask for: o| part | other part (= its ways) | why | source | quote
            if len(p) < 3: bad.append(f"{where}: o needs the part, the other part that asks for it (and '= way, way' when only these ways of it do), and a reason")
            else:
                of, _, by = (x.strip() for x in p[1].partition("="))
                cur.setdefault("only", []).append(dict(part=p[0], of=of, ways=[x.strip() for x in by.split(",") if x.strip()], w=p[2], c=cites(p[3:], where, bad), at=where))
        elif k == "u":      # what a part is for in this thing, when that is not the first problem that it answers: u| part | problem
            if len(p) != 2: bad.append(f"{where}: u needs the part, and the problem that it answers in here")
            else: cur.setdefault("use", []).append(dict(part=p[0], problem=p[1], at=where))
        elif k == "p":
            if cur.get("parts") is not None: bad.append(f"{where}: 'p|' stands once")
            cur["parts"] = " ".join(p[0].split())
            cur["partsnote"] = dict(w=p[1] if len(p) > 1 else "", c=cites(p[2:], where, bad))
        else: bad.append(f"{where}: unknown mark {k!r}")
    return nodes


def read(field=None, bad=None):
    fatal = bad is None
    bad = [] if fatal else bad
    files = [TREE / f"f-{field}.txt"] if field else sorted(TREE.glob("f-*.txt"))
    nodes = [n for f in files for n in read_file(f, bad)]
    if fatal and bad:
        raise SystemExit("\n".join(bad))
    nodes = sorted(nodes, key=lambda n: (n["y"], n["id"])); at = {n["id"]: n for n in nodes if not n.get("of")}
    for n in nodes:      # a record with an 'E|' line is no invention of its own: it stands as an example in the record that it names
        if not n.get("of"): continue
        if n["of"] in at: at[n["of"]].setdefault("cases", []).append(n)
        elif not field: bad.append(f"{n['at']}: {n['id']} is an example of {n['of']}, which is no record, or an example itself")
        for what, k in (("'<|'", "needs"), ("'~|'", "wants"), ("'P|'", "inside"), ("'$|'", "prices"), ("'C|'", "charts"), ("'K|'", "joins"), ("'W|'", "wait")):
            if n[k]: bad.append(f"{n['at']}: {n['id']} is an example, and carries no {what} line; it stands on the invention, when its source holds it")
    if fatal and bad:
        raise SystemExit("\n".join(bad))
    return [n for n in nodes if not n.get("of")]      # not at.values(): that would hide a record that is there twice


def cases(nodes):
    """The records that are examples of these."""
    return [c for n in nodes for c in n.get("cases", [])]


def moved(nodes):
    """{the id of an example: the id of its invention}, so that every old address opens."""
    return {c["id"]: n["id"] for n in nodes for c in n.get("cases", [])}


def index(skip):
    """Id -> (year, field) for the files of the other fields, read loosely: their writers may be half way."""
    out = {}
    for f in TREE.glob("f-*.txt"):
        if f.stem != f"f-{skip}":
            for i, y in re.findall(r"^@\s*([a-z0-9-]+)\s*\|[^|\n]*\|\s*(-?\d+)\s*\|", f.read_text(), re.M):
                out[i] = (int(y), f.stem.removeprefix("f-"))
    return out


def plan():
    """PLAN.txt, PLAN-WIDER.txt and any other PLAN*.txt: {field: {"has": [ids], "new": {id: (name, year, place)}}}"""
    out = {}
    for f in sorted(TREE.glob("PLAN*.txt")):
        read_plan(f, out)
    return out


def read_plan(f, out):
    cur = None
    for no, raw in enumerate(f.read_text().splitlines(), 1):
        if raw.startswith("["):
            cur = out.setdefault(raw.strip("[] \n"), dict(has=[], new={}))
        elif cur is not None and raw.startswith("has:"):
            cur["has"] += [x.strip() for x in raw[4:].split(",") if x.strip()]
        elif cur is not None and raw.startswith("+"):
            p = [x.strip() for x in raw[1:].split("|")]
            if len(p) != 4 or not re.fullmatch(r"-?\d+", p[2]):
                raise SystemExit(f"{f.name}:{no}: needs + id | name | year | place")
            if p[0] in cur["new"]:
                raise SystemExit(f"{f.name}:{no}: {p[0]} is there twice")
            cur["new"][p[0]] = (p[1], int(p[2]), p[3])


def chains():
    out = {}
    for f in YAML_DIR.glob("*.yaml"):
        d = yaml.safe_load(f.read_text())
        out[d["chain"]["id"]] = dict(nodes={n["id"]: n for n in d["nodes"]}, src={s["id"]: s for s in d["sources"]}, d=d)
    return out


def threads():
    return yaml.safe_load((TREE / "threads.yaml").read_text())


# ---- checking

def claims(n):
    """Every claim of a record: (kind of line, words, its sources, where)."""
    yield "what it is", n["what"], n["whatc"], n["at"]
    for s in n["tell"]:
        yield "explanation", s["t"], s["c"], s["at"]
    if not n["dates"]:
        yield "date", n["when"], [], n["at"]
    for c in n["dates"]:
        yield "date", n["when"], [c], c[2]
    for s in n["story"]:
        yield "story", s["t"], s["c"], s["at"]
    if n["wait"]:
        yield "wait", n["wait"]["t"], n["wait"]["c"], n["wait"]["at"]
    for s in n["doubt"]:
        yield "disputed", s["t"], s["c"], s["at"]
    for l in n["needs"] + n["wants"]:
        yield "link", f"{l['f']}: {l['w']}", l["c"], l["at"]
    for l in n.get("only", []):
        yield "condition", f"{l['part']}: {l['w']}", l["c"], l["at"]
    for l in n["inside"]:
        yield "part", f"{l['f']}: {l['w']}", l["c"], l["at"]
    for g in n["prices"]:
        yield "price", g["t"], g["c"], g["at"]


# What a reason of the one kind must not say, because it belongs to the other
WISH = re.compile(r"\b(?:wanted|wished|wishes|longed for|hoped|in demand|the demand|a market|the market for|buyers|a reason to|the reason (?:to|for)|gave (?:a|the) reason)\b", re.I)
MUST = re.compile(r"\b(?:needed|made (?:it |this |them )?possible|could not (?:have been|be) (?:made|built)|had to wait)\b", re.I)


def kind(ref, field):
    return "encyclopedia" if ref.startswith("w:") else S.sources(field).get(ref, {}).get("kind")


def sentences(t):
    return len(re.findall(r"[.!?][\"”')]*(?=\s|$)", ABBR.sub("x", t))) or 1


def check_sources(field, bad, warn, strict):
    f = TREE / "src" / f"{field}.yaml"
    if not f.exists():
        return
    try:
        srcs = S.sources(field)
    except yaml.YAMLError as e:
        raise SystemExit(f"{f.name}: this YAML does not read: {e}")
    names = re.findall(r"^([^\s#:][^:]*):", f.read_text(), re.M)
    for i, c in collections.Counter(names).items():
        if c > 1: bad.append(f"src/{f.name}: {i} is there twice")
    for i, s in srcs.items():
        lack = [k for k in ("name", "title", "url") if not (isinstance(s, dict) and s.get(k))]
        if lack:
            bad.append(f"src/{f.name}: {i} has no {', '.join(lack)}")
            continue
        k = s.get("kind")
        if k not in KINDS:
            (bad if strict or k else warn).append(f"src/{f.name}: {i} needs kind: one of {', '.join(KINDS)}")
        if re.search(r"wikipedia\.org|britannica\.com|worldhistory\.org|newworldencyclopedia|encyclopedia\.com", s["url"]) and k != "encyclopedia":
            bad.append(f"src/{f.name}: {i} is an encyclopedia, so its kind is encyclopedia")


MONEY = re.compile(r"dollar|pound|shilling|pence|penny|cent\b|cents\b|euro|franc|mark\b|marks\b|yen|rupee|yuan|guilder|florin|livre|lira|price|cost", re.I)
INFLATION = re.compile(r"inflation|adjusted|(?:dollars|pounds|pence|cents|euros|francs|prices|money|shillings|yen|marks) of \d{4}|of the day|of the time|hours of work|wage", re.I)


def between(a, b):
    """Years from a to b. There is no year 0."""
    return b - a - (1 if a < 0 < b else 0)


def number_on(value, ref, field):
    """Is this figure on the opened page? 1,200 and 1200 are the same, and so are 0.07 and .07."""
    if "." in value: value = value.rstrip("0").rstrip(".")
    v = re.escape(value) + (r"0*" if "." in value else r"(?:\.0+)?")
    if v.startswith("0\\."): v = "0?" + v[1:]
    return any(re.search(r"(?<![\d.])" + v + r"(?!\d|\.\d)", re.sub(r"(?<=\d),(?=\d{3})", "", t)) for t in S.versions(ref, field))


def check_figures(n, quotes, bad, warn, today):
    for g in n["prices"]:
        at, years = g["at"], [y for y, _ in g["s"]]
        if not g["t"]: bad.append(f"{at}: a $ line needs its unit in words")
        if len(years) < 2: bad.append(f"{at}: {len(years)} figures; $ needs at least 2 points")
        elif len(years) < 4: warn.append(f"{at}: only {len(years)} figures; give 4 or more when the source has them")
        if years != sorted(set(years)): bad.append(f"{at}: the years of $ go up, each year once")
        if years and max(years) > today: bad.append(f"{at}: a figure is dated after today")
        if MONEY.search(g["t"]) and not INFLATION.search(g["t"]):
            warn.append(f"{at}: does the unit say whether it is adjusted for inflation? Write 'dollars of 2020' or 'dollars of the day, not adjusted'")
        if len({r for r, _, _ in g["c"]}) > 1 and "source" not in g["t"].lower(): warn.append(f"{at}: more than one source; when the figures come from both, the unit says 'from two sources'")
        nums = set(g["raw"])
        if g["c"] and not any(nums & set(re.findall(r"\d*\.?\d+", re.sub(r"(?<=\d),(?=\d{3})", "", q))) for _, q, _ in g["c"]):
            warn.append(f"{at}: no quote on this line holds one of its figures; quote the words or the table row where one stands")
        refs = [r for r, _, _ in g["c"] if r.startswith("w:") or r in S.sources(n["field"])]
        if not quotes or not refs: continue
        try:
            for y, v in zip(years, g["raw"]):
                if not any(number_on(v, r, n["field"]) for r in refs): bad.append(f"{at}: the figure {v} ({y}) is on none of the cited pages; write it as the page does")
                if not any(number_on(str(abs(y)), r, n["field"]) for r in refs): warn.append(f"{at}: the year {y} is on none of the cited pages; where does it come from?")
        except Exception:
            pass    # a page that does not open is reported with its quote


def check(nodes, quotes=True, field=None, strict=False, bad=None):
    """Return (what is wrong, what to look at, links that wait for another field)."""
    bad, warn, later, ids = [] if bad is None else bad, [], [], {}
    for n in nodes:
        if n["id"] in ids: bad.append(f"{n['at']}: {n['id']} is there twice")
        ids[n["id"]] = n
    lanes, ch, todo, today = {k for k, _ in LINES}, chains(), [], datetime.date.today().year
    others = index(field) if field else {}
    import shared
    common = shared.read(bad)
    if common: check_sources("needs", bad, warn, strict)
    planned = {i: (v[1], f) for f, p in plan().items() for i, v in p["new"].items()} if field else {}
    for f in ([field] if field else sorted({n["field"] for n in nodes})):
        if f not in FIELDS and f not in MORE: bad.append(f"f-{f}.txt: no such field")
        check_sources(f, bad, warn, strict)
    some, quotes = (quotes, False) if isinstance(quotes, set) else (set(), quotes)      # a set: only the quotes of these records are looked for
    for n in cases(nodes):      # an example: its words and quotes are looked at like all others, and it has no links
        at, me = n["at"], n["id"]
        if me in ids: bad.append(f"{at}: {me} is there twice")
        if not n["dates"]: bad.append(f"{at}: {me} has no source for its date")
        if not n["eg"] or re.search(r"[<>|]|\.$|\s\s", n["eg"]): bad.append(f"{at}: {me}: 'E|' ends with how a sentence says the example, in a few words with no stop")
        bad += check_sort(n)
        for what, words, cs, w in claims(n):
            todo += [(n["field"], r, q, w2, me in some) for r, q, w2 in cs]
            if strict and not cs: bad.append(f"{w}: {me}: no source for this {what}: {words[:70]}")
    for n in nodes:
        at, me = n["at"], n["id"]
        if n.get("eg", "x") == "" or re.search(r"[<>|]|\.$|\s\s", n.get("eg", "")): bad.append(f"{at}: {me}: 'e|' says the example as a sentence does, in a few words with no stop")
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", me): bad.append(f"{at}: {me!r}: an id is small letters, digits and single dashes")
        if n["line"] not in lanes: bad.append(f"{at}: unknown lane {n['line']!r}; use one of {', '.join(k for k, _ in LINES)}")
        if n["y"] > today: bad.append(f"{at}: {me} is dated after today; this is history")
        if me in others: bad.append(f"{at}: {me} already lives in f-{others[me][1]}.txt")
        if field and me in planned and planned[me][1] != field: bad.append(f"{at}: {me} is planned for {planned[me][1]}; it has one home")
        if field and planned and me not in planned and me not in others and me not in plan_has(field) and not me.startswith((field + "-", MORE.get(field, field) + "-")):
            bad.append(f"{at}: {me} is not in the plan; an extra invention gets an id that starts with {field}-")
        if not n["dates"]: bad.append(f"{at}: {me} has no source for its date")
        if n["tell"] and not 2 <= len(n["tell"]) <= 4: bad.append(f"{at}: {me} has {len(n['tell'])} 'x|' lines; the explanation is 2 to 4 sentences")
        if n["also"] == n["name"]: bad.append(f"{at}: {me}: 'a|' says the name again; it is for the older, playful name")
        for l in n["inside"]:
            if l["f"] == me: bad.append(f"{l['at']}: {me} is a part of itself")
            elif l["f"] not in ids and l["f"] not in others:
                if l["f"] in planned and planned[l["f"]][1] != field: later.append(f"{l['at']}: {me} is a part of {l['f']} ({planned[l['f']][1]})")
                else: bad.append(f"{l['at']}: {me} is a part of {l['f']}, which is not there" + (" and in no plan of another field" if field else ""))
        if len({l["f"] for l in n["inside"]}) != len(n["inside"]): bad.append(f"{at}: {me} is a part of the same thing twice")
        check_figures(n, quotes or me in some, bad, warn, today)
        bad += check_sort(n)
        if strict and n["field"] == "cheap" and not n["prices"]: bad.append(f"{at}: {me} has no $ line; every record of this field shows its figures")
        for l in n["needs"] + n["wants"]:
            y = ids[l["f"]]["y"] if l["f"] in ids else others[l["f"]][0] if l["f"] in others else None
            if y is None:
                if l["f"] in planned and planned[l["f"]][1] != field: later.append(f"{l['at']}: {me} waits for {l['f']} ({planned[l['f']][1]})")
                elif l["f"] in planned: bad.append(f"{l['at']}: {me} needs {l['f']}, which is in your own plan and not written")
                else: bad.append(f"{l['at']}: {me} needs {l['f']}, which is not there" + (" and in no plan" if field else ""))
            elif y > n["y"]: bad.append(f"{l['at']}: {me} ({n['y']}) needs {l['f']} ({y}), which is later")
        for l in n["inside"]:
            if l["f"] == me: bad.append(f"{l['at']}: {me} is not a part of itself")
            elif l["f"] not in ids and l["f"] not in others:
                if l["f"] in planned: later.append(f"{l['at']}: {me} is a part of {l['f']}, which is not written yet")
                else: bad.append(f"{l['at']}: {me} is a part of {l['f']}, which is not there")
        if len({l["f"] for l in n["inside"]}) != len(n["inside"]): bad.append(f"{at}: {me} is a part of the same thing twice")
        if len({l["f"] for l in n["needs"] + n["wants"]}) != len(n["needs"] + n["wants"]): bad.append(f"{at}: {me} has two links to the same thing; a link is of one kind")
        if me != START and not n["needs"]: bad.append(f"{at}: {me} needs nothing, so it is an island; a '~|' link does not hold a record up")
        for l in n["needs"] + n["wants"]:
            if l.get("old"): continue
            if not l["w"]: bad.append(f"{l['at']}: {me}: this link to {l['f']} has no reason")
            elif sentences(l["w"]) > 1: bad.append(f"{l['at']}: {me}: the reason of a link is one plain sentence: {l['w'][:70]}")
        for l in n["needs"]:
            m = not l["old"] and WISH.search(l["w"])
            if m: bad.append(f"{l['at']}: {me}: '<|' says what made it possible, and this reason names a wish ({m[0]!r}); write it as '~|', or say what {l['f']} did for it")
        for l in n["wants"]:
            m = MUST.search(l["w"])
            if m: bad.append(f"{l['at']}: {me}: '~|' says why people wanted it, and this reason says {m[0]!r}; write it as '<|', or say who wanted it and why")
        for j in n["joins"]:
            c, _, i = j.partition("/")
            if c not in ch or i not in ch[c]["nodes"]: bad.append(f"{at}: no {j} in the deep chains")
        bad += shared.check_links(n, common)
        yr = re.search(r"\b(1\d{3}|20\d\d)\b", n["when"])
        if yr and n["y"] > 1000 and not any(str(n["y"]) in q for _, q, _ in n["dates"]): warn.append(f"{at}: {me} says {n['y']}, but no date quote has that year")
        used = [c for _, _, cs, _ in claims(n) for c in cs]
        if strict and used and all(kind(r, n["field"]) == "encyclopedia" for r, _, _ in used): warn.append(f"{at}: {me} rests on encyclopedias alone")
        for what, words, cs, w in claims(n):
            todo += [(n["field"], r, q, w2, me in some) for r, q, w2 in cs]
            if not strict: continue
            if not cs: bad.append(f"{w}: {me}: no source for this {what}: {words[:70]}")
            elif what == "story" and sentences(words) > len(cs):
                bad.append(f"{w}: {me}: {sentences(words)} sentences but {len(cs)} source and quote: one cited line per sentence")
            elif what == "explanation" and sentences(words) > 1: bad.append(f"{w}: {me}: an 'x|' line is one sentence: {words[:70]}")
            m = NO_WORDS.search(words)
            if m: bad.append(f"{w}: {me}: house style, take out {m[0]!r}")
    if common and (year := {**{i: v[0] for i, v in others.items()}, **{i: n["y"] for i, n in ids.items()}}): bad += shared.check(common, year, *((None, None) if field else (shared.users(nodes), shared.onward(nodes), {l["need"] for n in nodes if n.get("parts") for l in n["needs"]})))
    import explore
    bad += [b for n in nodes for b in explore.check_one(n)] if field else explore.check(nodes, common)
    import made
    if not field: bad += made.check(ids, common)
    todo += [("needs", r, q, w, bool(some)) for d in common.values() for _, _, cs, _ in shared.claims(d) for r, q, w in cs]
    unused = {}
    for fld, r, q, w, one in todo:
        unused.setdefault(fld, set()).add(r)
        if not r.startswith("w:") and r not in S.sources(fld):
            bad.append(f"{w}: no source called {r!r} in src/{fld}.yaml (ids are per field)")
            continue
        if not q:
            bad.append(f"{w}: no quote")
            continue
        if mails(q):
            bad.append(f"{w}: a mail address in the quote; leave it out and put ' ... ' in its place")
            continue        # so that no other line prints it
        if strict:
            count = len(q.replace(" ... ", " ").split())
            if count > MAX_WORDS: bad.append(f"{w}: the quote has {count} words; {MAX_WORDS} at most")
            if count < 3 and q.isascii(): bad.append(f"{w}: the quote {q!r} is too short to prove anything")
        if quotes or one:
            try:
                far = S.span(r, q, fld)
                if far is None: bad.append(f"{w}: not on the page {r}: {q[:90]}")
                elif far > 3000 + len(q): warn.append(f"{w}: the parts of this quote are {far} letters apart; do they belong together?")
            except Exception as e:
                bad.append(f"{w}: {r}: {str(e)[:200]}")
    for f in ([field] if field else sorted({n["field"] for n in nodes + cases(nodes)})) + (["needs"] if common else []):
        for i in sorted(set(S.sources(f)) - unused.get(f, set())): warn.append(f"src/{f}.yaml: {i} is not used")
    import missed
    bad += missed.guard(nodes)      # a thing that was never built stays out of the true tree
    if not field:
        whole(nodes, ids, bad)
        have = {number_of(n["id"], l["f"]) for n in nodes for l in n["needs"]}
        lost = closed_sorts() - {number_of(n["id"], "") for n in nodes + cases(nodes)}
        if TREE == S.ROOT / "tree": bad += [f"unsorted-kinds.txt: {x} is no record of the tree; take the number out" for x in sorted(lost)]
        if TREE == S.ROOT / "tree": bad += [f"unsorted.txt: {x} is no '<|' link of the tree; take the number out" for x in sorted(unsorted() - have)]
    return bad, warn, later


def plan_has(field):
    return plan().get(field, dict(has=[]))["has"]


def whole(nodes, ids, bad):
    """What only the full tree can show: everything grows from the first stone tools, and nothing needs itself.
    Only what made a thing possible counts here. Two things of one year may each have made the other wanted; that is no circle."""
    kids, left = {}, {}
    for n in nodes:
        needs = {l["f"] for l in n["needs"] if l["f"] in ids}
        left[n["id"]] = len(needs)
        for f in needs: kids.setdefault(f, []).append(n["id"])
    reach, todo = {START}, [START]
    while todo:
        for k in kids.get(todo.pop(), []):
            if k not in reach: reach.add(k); todo.append(k)
    bad += [f"{i}: cannot be reached from the first stone tools" for i in ids if i not in reach]
    todo = [i for i, c in left.items() if not c]
    while todo:
        for k in kids.get(todo.pop(), []):
            left[k] -= 1
            if not left[k]: todo.append(k)
    loop = sorted(i for i, c in left.items() if c)
    if loop: bad.append(f"these need each other in a circle, or hang from one: {', '.join(loop[:12])}")


# ---- reports

def cite_report(nodes):
    by, none, src, only = {}, [], {}, []
    for n in nodes:
        ks = set()
        for what, words, cs, w in claims(n):
            c = by.setdefault(what, [0, 0])
            c[1] += 1
            c[0] += bool(cs)
            if not cs: none.append(f"{w}: {n['id']}: {what}: {words[:90]}")
            for r, _, _ in cs:
                k = kind(r, n["field"]) or "no kind"
                ks.add(k)
                src[r if r.startswith("w:") else S.sources(n["field"]).get(r, {}).get("url", r)] = k
        if ks == {"encyclopedia"}: only.append(n["id"])
    pc = lambda a, b: f"{100 * a / b:.0f}%" if b else "none"
    a, b = sum(c[0] for c in by.values()), sum(c[1] for c in by.values())
    kinds = collections.Counter(src.values())
    better = sum(v for k, v in kinds.items() if k in KINDS[:4])
    out = ["NO SOURCE " + x for x in none]
    out.append(f"claims with a source and quote: {a} of {b}, {pc(a, b)}")
    out += [f"  {k}: {c[0]} of {c[1]}, {pc(*c)}" for k, c in by.items()]
    out.append(f"sources: {len(src)}; better than an encyclopedia: {better}, {pc(better, len(src))} (aim: at least 67%)")
    out += [f"  {k}: {kinds[k]}, {pc(kinds[k], len(src))}" for k in (*KINDS, "no kind") if kinds[k]]
    if only: out.append(f"inventions that rest on encyclopedias alone: {len(only)}: {', '.join(only)}")
    return "\n".join(out)


def count(nodes):
    links = [l for n in nodes for l in n["needs"] + n["wants"]]
    refs = {S.address(r, n["field"]) for n in nodes + cases(nodes) for _, _, cs, _ in claims(n) for r, _, _ in cs}
    return dict(inventions=len(nodes), examples_folded=len(cases(nodes)), examples_named=sum(bool(n.get("eg")) for n in nodes), links=len(links), made_it_possible=sum(not l["old"] for n in nodes for l in n["needs"]), grew_out_of=sum(l["grew"] for n in nodes for l in n["needs"]), by_shared_need=sum(bool(l["need"]) for n in nodes for l in n["needs"]), why_wanted=sum(len(n["wants"]) for n in nodes), not_sorted=sum(l["old"] for n in nodes for l in n["needs"]), links_with_source=sum(1 for l in links if l["c"]), links_our_reading=sum(1 for l in links if not l["c"]),
                sources=len(refs), encyclopedia=sum(r.startswith("w:") for r in refs), disputed=sum(bool(n["doubt"]) for n in nodes), waits=sum(bool(n["wait"]) for n in nodes),
                joined_to_deep_chains=sum(len(n["joins"]) for n in nodes), deep_chains=len({j.split("/")[0] for n in nodes for j in n["joins"]}))


def check_plan():
    p, bad, home = plan(), [], {}
    live = {n["id"]: n["field"] for n in read()}
    for f in p:
        if f not in FIELDS: bad.append(f"the plan: no such field {f}")
    for f in FIELDS:
        got = p.get(f, dict(has=[], new={}))
        for i in [*got["has"], *got["new"]]:
            if i in home: bad.append(f"{i}: planned for {home[i]} and for {f}")
            home[i] = f
        for i in got["has"]:
            if live.get(i) != f: bad.append(f"{i}: the plan says {f}, but it lives in {live.get(i)}")
        for i in got["new"]:
            if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", i): bad.append(f"{i!r}: not a good id")
            if live.get(i, f) != f: bad.append(f"{i}: planned as new for {f}, but it lives in {live[i]}")
        lo, hi = (25, 35) if f.startswith("soft-") else (60, 110) if f in WIDER else (0, 200) if f in REGIONS else (35, 60)
        if not lo <= len(got["new"]) <= hi: bad.append(f"{f}: {len(got['new'])} new inventions, not {lo} to {hi}")
        print(f"{f}: {len(got['has'])} there, {len(got['new'])} to add")
    for i, f in live.items():
        if i not in home and not i.startswith(f + "-"): bad.append(f"{i} ({f}) is not in the plan")
    print(f"in all: {len(home)}")
    return bad


# ---- the page

SITE = ROOT / "site/history"
COMMON = set("""the and for that with was were his her its not had has have this from they but are one two who when what which into could would been than then
them only more all any can did out over their there while where after before about because also every other some such most very each made make people it's she him you
your our how why off own few long still first later same much many just like still until since through between without again never used use""".split())


TITLES = TREE / "titles.json"      # w:source -> [the title of its page, its address], so that the page is built without the web
AGAIN = "run: python3 tools/tree/build.py titles"


@functools.lru_cache(None)
def titles():
    return json.loads(TITLES.read_text()) if TITLES.exists() else {}


def wiki(nodes, never=()):
    """Every Wikipedia source of the records, of the shared needs, of the things that were never built, and of the stories of once.txt."""
    import missed, shared
    return sorted({r for ns, f in ((nodes + cases(nodes), claims), (shared.read([]).values(), shared.claims), (never, missed.claims)) for n in ns for _, _, cs, _ in f(n) for r, _, _ in cs if r.startswith("w:")}
                  | {r for o in missed.once([]) for L in [*o["story"], o["doubt"]] for x in L for r, _, _ in x["c"] if r.startswith("w:")})      # the stories of once.txt too


def web():
    """Whether Wikipedia answers. One short question, so that a machine with no web does not wait for every page in turn."""
    import urllib.request
    try:
        with urllib.request.urlopen(urllib.request.Request("https://en.wikipedia.org/robots.txt", headers={"User-Agent": S.UA}), timeout=10): return True
    except OSError: return False


def write_titles(refs, again=False):
    if not again and not no_title(refs) and set(refs) == set(titles()): print(f"titles: nothing is new; tree/{TITLES.name} has all {len(refs)} pages"); return
    if not web():
        if set(refs) != set(titles()): raise SystemExit(f"titles: stopped, Wikipedia does not answer here, and tree/{TITLES.name} does not fit the records: "
                                                       f"{len(set(refs) - set(titles()))} titles are missing, {len(set(titles()) - set(refs))} are of no use. Run it where there is a web")
        print(f"titles: skipped, Wikipedia does not answer here; tree/{TITLES.name} stays as it is and has a title for all {len(refs)} pages")
        return
    new, bad = {}, []
    for r in refs:
        if not again and r in titles(): new[r] = titles()[r]; continue
        try:
            d = S.load(r)
            new[r] = [d["title"], d["url"]]
        except OSError as e: bad.append(f"{r}: {e}")
    if bad: raise SystemExit("\n".join(bad + [f"{TITLES.name} is as it was: {len(bad)} pages did not open"]))
    TITLES.write_text("{\n" + ",\n".join(f"{json.dumps(r, ensure_ascii=False)}: {json.dumps(new[r], ensure_ascii=False)}" for r in sorted(new)) + "\n}\n")
    print(f"wrote tree/{TITLES.name}: {len(new)} Wikipedia pages")


def no_title(refs):
    return [f"{TITLES.name}: no title for {r}; {AGAIN}" for r in refs if r not in titles()]


def check_titles(refs, whole, look=None):
    """Where titles.json and the records do not fit together, and where a page that opens has another title or address."""
    bad = no_title(refs)
    if whole: bad += [f"{TITLES.name}: no record names {r} any more; {AGAIN}" for r in sorted(set(titles()) - set(refs))]
    for r in refs if look is None else look:
        try: d = S.load(r)
        except OSError: continue        # a page that does not open is reported with its quote
        if r in titles() and titles()[r] != [d["title"], d["url"]]: bad.append(f"{TITLES.name}: {r} is now {d['title']}, {d['url']}; {AGAIN}")
    return bad


def cite(ref, field):
    if ref.startswith("w:"):
        if ref not in titles(): raise SystemExit(no_title([ref])[0])
        title, url = titles()[ref]
        return [f"Wikipedia, {title}", url]
    s = S.sources(field)[ref]
    return [f"{s['name']}: {s['title']}", s["url"]]


def chart(c, ch):
    cid, node, metric = c[0].split("/")
    m = next(m for m in ch[cid]["nodes"][node]["metrics"] if m["id"] == metric)
    s0 = ch[cid]["src"][m["series"][0]["sources"][0]]
    e = dict(title=c[1], pre=c[2], post=c[3] and " " + c[3], log=c[4] == "log", s=[[p["year"], p["value"]] for p in sorted(m["series"], key=lambda p: p["year"])],
             src=[s0["citation"] if len(s0["citation"]) < 110 else s0["citation"][:110].rsplit(" ", 1)[0].rstrip(".,;:(") + " ...", s0["url"]], note=c[7] if len(c) > 7 else "")
    if len(c) > 5 and c[5]: e["bar"] = dict(v=float(c[5]), t=c[6])
    return e


def number(t):
    return f"{int(t.replace(',', '')):,}"


def search_words(n):
    """Words that a person may type for this record and that its name, place and headline do not hold."""
    import american
    egs = [n.get("eg", "")] + [" ".join([c["name"], c["also"], c["where"], c["what"], *(s["t"] for s in c["tell"] + c["story"])]) for c in n.get("cases", [])]
    t = " ".join([american.ALSO.get(n["id"], ""), n["also"], *egs, *(s["t"] for s in n["tell"]), *(s["t"] for s in n["story"]), *(s["t"] for s in n["doubt"]), *(l["w"] for l in n["needs"] + n["wants"])])
    seen = set(re.findall(r"[\w'.+-]+", f"{n['name']} {n['where']} {n['what']}".lower()))
    out = dict.fromkeys(w.strip(".'-") for w in re.findall(r"[\w'.+-]+", t))
    words = " ".join(w for w in out if len(w) > 2 and w.lower() not in COMMON and w.lower() not in seen)
    own = " ".join(x for x in [n["also"], n.get("eg", ""), *(c["name"] for c in n.get("cases", []))] if x)
    return f"{own} {words}" if own else words       # the older name stands first and whole, so that Find knows it as it was


def own_names(n):
    """The examples by name, so that Find puts the page first for a person who types one of them: Wikipedia, the Walkman."""
    return list(dict.fromkeys(x for x in [n.get("eg", ""), *(c["eg"] for c in n.get("cases", []))] if x))


def famous_words(n):
    """Names that stand only in the quotes and the source titles: Excel, GPS, Wi-Fi, zipper."""
    have = set(re.findall(r"[\w'.+-]+", " ".join([n["name"], n["where"], n["what"], search_words(n)]).lower()))
    out = {}
    for _, _, cs, _ in claims(n):
        for r, q, _ in cs:
            title = r[2:] if r.startswith("w:") else S.sources(n["field"])[r]["title"]
            if len(title) < 90: out.update(dict.fromkeys(re.findall(r"[\w'.+-]+", title)))
            out.update(dict.fromkeys(w for w in re.findall(r"[\w'.+-]+", q) if re.search(r"[A-Z]", w) or re.search(r"[a-z]\d|\d[a-z]", w)))
    keep = [w.strip(".'-") for w in out]
    return " ".join(dict.fromkeys(w for w in keep if len(w) > 1 and w.lower() not in COMMON and w.lower() not in have))


def out(nodes):
    """The page in parts: (what opens first, {file name: what is fetched when it is needed})."""
    pics, draws = pictures()
    turns = models()
    ch, li, fi = chains(), {k: i for i, (k, _) in enumerate(LINES)}, {k: i for i, k in enumerate(FIELDS)}
    at, core, parts, t = {n["id"]: i for i, n in enumerate(nodes)}, [], {}, threads()
    import explore, made, says, shared
    ids, needs_, F = {n["id"]: n for n in nodes}, shared.read([]), says.forms(nodes); above = explore.problems(needs_)
    for f in {shelf_of(n) for n in nodes}:
        table, recs = {}, {}

        def refs(cs, field=None):
            o = []
            for r, q, _ in cs:
                o += [table.setdefault(tuple(cite(r, field or n["field"])), len(table)), q]
            return o
        for n in [n for n in nodes if shelf_of(n) == f]:
            r = dict(w=n["when"], p=n["where"], t=n["what"], c=refs(n["whatc"]), d=refs([c for c in n["dates"]]))
            if n["also"]: r["l"] = n["also"]
            if n.get("eg"): r["e"] = n["eg"]
            if n.get("cases"): r["f"] = [[c["eg"], c["when"], c["where"], " ".join(s["t"] for s in c["tell"]) or c["what"], refs([x for s in c["tell"] for x in s["c"]] or c["whatc"], c["field"]),
                                          " ".join(s["t"] for s in c["story"] + c["doubt"]), refs([x for s in c["story"] + c["doubt"] for x in s["c"]] + c["dates"], c["field"]), pics.get(c["id"]) or draws.get(c["id"]) or 0, c["id"]] for c in n["cases"]]
            if n["tell"]: r["x"] = [[s["t"], refs(s["c"])] for s in n["tell"]]
            if n["story"]: r["s"] = [[s["t"], refs(s["c"])] for s in n["story"]]
            if n["doubt"]: r["q"] = [[s["t"], refs(s["c"])] for s in n["doubt"]]
            if n["wait"]: r["y"] = [number(n["wait"]["n"]), n["wait"]["t"], refs(n["wait"]["c"])]
            r["n"] = [[l["w"], refs(l["c"])] for l in n["needs"]]
            kids = [(k, l) for k in nodes for l in k["needs"] if l["f"] == n["id"]]
            if kids: r["k"] = [[at[k["id"]], l["w"], *refs(l["c"][:1], k["field"])[:1]] for k, l in kids]
            if n["wants"]: r["a"] = [[at[l["f"]], l["w"], refs(l["c"])] for l in n["wants"]]
            kids = [(k, l) for k in nodes for l in k["wants"] if l["f"] == n["id"]]
            if kids: r["b"] = [[at[k["id"]], l["w"], *refs(l["c"][:1], k["field"])[:1]] for k, l in kids]
            if any(l["old"] for l in n["needs"]): r["u"] = 1
            has = [(k, l) for k in nodes for l in k["inside"] if l["f"] == n["id"]]
            if has: r["i"] = [[at[k["id"]], l["w"], refs(l["c"], k["field"])] for k, l in has]
            if n["inside"]: r["o"] = [[at[l["f"]], l["w"]] for l in n["inside"]]
            if n["prices"]: r["m"] = [[p["t"], p["s"], refs(p["c"])] for p in n["prices"]]
            if n["charts"]: r["h"] = [chart(c, ch) for c in n["charts"]]
            if n["id"] in pics: r["g"] = pics[n["id"]]
            if n["id"] in draws: r["v"] = draws[n["id"]]
            if n["id"] in turns: r["z"] = turns[n["id"]]
            if j := made.packed(n, ids, needs_, F, above, at): r["j"] = j      # what it is made from, and the problem that it answers
            recs[n["id"]] = r
        parts[f] = dict(s=[list(x) for x in table], r=recs)
    for n in nodes:
        short = re.sub(r"^About ", "", re.sub(r"^Between (?:about )?(.+?) and ", r"\1 to ", n["when"]))
        approx = n["when"].startswith(("About", "Between")) or "century" in n["when"]
        core.append([n["id"], n["name"], n["y"], short, li["soft" if n["id"] in PROGRAMS else n["line"]], fi[shelf_of(n)], int(approx), [at[l["f"]] for l in n["needs"]], *([[at[l["f"]] for l in n["wants"]]] if n.get("wants") else [])])
    parts["words"] = [[n["where"], n["what"], search_words(n), *([number(n["wait"]["n"]), n["wait"]["t"]] if n["wait"] else [0, ""] if own_names(n) else []), *([own_names(n)] if own_names(n) else [])] for n in nodes]
    parts["names"] = [famous_words(n) for n in nodes]
    for th in t["threads"]:
        for s in th["steps"]:
            if s["id"] not in at: raise SystemExit(f"thread {th['id']}: no {s['id']}")
    first = {n["id"]: n for n in nodes}
    lost = [i for i in t["waits"] if not first.get(i, {}).get("wait")]
    if set(OLD_NORTH) - set(at): raise SystemExit(f"OLD_NORTH in build.py: no {', '.join(sorted(set(OLD_NORTH) - set(at)))}")
    if NORTH - set(at): raise SystemExit(f"NORTH in build.py: no {', '.join(sorted(NORTH - set(at)))}")
    if PROGRAMS - set(at): raise SystemExit(f"PROGRAMS in build.py: no {', '.join(sorted(PROGRAMS - set(at)))}")
    import american
    if set(american.ALSO) - set(at): raise SystemExit(f"ALSO in american.py: no {', '.join(sorted(set(american.ALSO) - set(at)))}")
    if lost: raise SystemExit(f"threads.yaml, waits: no long wait on {', '.join(lost)}")
    links = sum(len(n["needs"]) + len(n["wants"]) for n in nodes)
    refs_all = {S.address(r, n["field"]) for n in nodes + cases(nodes) for _, _, cs, _ in claims(n) for r, _, _ in cs}
    return dict(n=core, lines=[v for _, v in LINES], rows=[[v, [li[k] for k in ks.split()]] for v, ks in ROWS], off=[at[n["id"]] for n in nodes if n["line"] == "war" or n["field"] in NOT_DRAWN], fields=[[k, v] for k, v in FIELDS.items()], groups=shelf(), ages=[[b, c, d, e] for _, b, c, d, e in AGES],
                from_=[a[0] for a in AGES], threads=t["threads"], start=t["start"], waits=[[at[i], number(first[i]["wait"]["n"]), first[i]["wait"]["t"]] for i in t["waits"]],
                inside=[[at[i], c] for i, c in collections.Counter(l["f"] for n in nodes for l in n["inside"]).most_common() if c > 3],
                allwaits=sum(bool(n["wait"]) for n in nodes), links=links, sources=len(refs_all), **first_pictures(nodes, t, pics, draws, at)), parts


def pictures():
    """The photographs and old pictures, and the drawings, of the records: each {id: what the page has to know of it}."""
    bare = lambda f: {k: {a: b for a, b in v.items() if a not in ("title", "pilot")} for k, v in json.loads((TREE / f).read_text()).items()}
    return bare("pictures.json"), bare("drawings.json")


def models():
    """The model that the page of a record shows: {id: [name of the file, what it shows]}. The first line of a record in tree/library/models.txt."""
    o = {}
    for l in (TREE / "library/models.txt").read_text().splitlines():
        if l and l[0] != "#": i, f, _, shows = [x.strip() for x in l.split("|")][:4]; o.setdefault(i, [f, shows])
    return o


def first_pictures(nodes, t, pics, draws, at):
    """What the page has to know before any field is there: the pictures of the trips, of the ways on the front page, of the stories' cards, and four of each age. Every other picture comes with its field.
    The four of an age are chosen among the first pictures and the pilot (`later` has the rounds after them), so that a new round of pictures moves nothing in the lists."""
    import trips, yaml
    T = trips.read(); go = {i for w in yaml.safe_load((ROOT / "site.yaml").read_text())["follow"] for i in w} | {s["id"] for x in T for s in x["stops"]} | {x["face"] for x in T if "face" in x}
    later = {k for k, v in json.loads((TREE / "pictures.json").read_text()).items() if v.get("pilot", 0) > 1}
    age = lambda n: max(k for k, a in enumerate(AGES) if n["y"] >= a[0]); kids = collections.Counter(l["f"] for n in nodes for l in n["needs"])
    gal = [sorted(sorted((at[n["id"]] for n in nodes if age(n) == k and n["id"] in pics and n["id"] not in later and n["line"] != "war" and n["field"] not in NOT_DRAWN), key=lambda i: -kids[nodes[i]["id"]])[:4]) for k in range(len(AGES))]
    see = go | {th["pic"] for th in t["threads"]} | {nodes[i]["id"] for g in gal for i in g}
    return dict(pics={k: v for k, v in pics.items() if k in see and k in at}, draws={k: v for k, v in draws.items() if k in go and k in at and k not in pics}, gal=gal)      # with a picture, the drawing is shown only on the thing's own page, and that waits for its field


def shelf():
    """The fields under their headings: [heading, [place in FIELDS]]."""
    fi, named = list(FIELDS), {f for _, fs in GROUPS for f in fs.split()}
    o = [[g, [fi.index(f) for f in fs.split() if f in FIELDS]] for g, fs in GROUPS]
    o[-1][1] += [i for i, f in enumerate(fi) if f not in named]
    return [x for x in o if x[1]]


def squeeze(text):
    """Text as gzip in letters. The browser opens it by itself, and a phone fetches less than half."""
    return base64.b64encode(gzip.compress(text.encode(), 9, mtime=0)).decode()


def write_page(nodes, never=(), tours=()):
    core, parts = out(nodes)
    import american, says
    core["says"] = says.packed(nodes)
    if moved(nodes): core["moved"] = moved(nodes)
    import shared
    common, at = shared.read([]), {n["id"]: i for i, n in enumerate(nodes)}; order = [i for i, d in common.items() if not d.get("problem")]      # the places in core["need"], where no problem stands
    core["how"] = {at[n["id"]]: shared.signs(n, order) for n in nodes if any(l["aside"] or l["need"] for l in n["needs"])}
    core["need"], core["prob"], parts["needs"] = shared.page(common, nodes, at, cite)
    core["sorts"], core["sort"] = [[k, *v] for k, v in SORTS.items()], "".join(n["sort"][0][0] if n.get("sort") else "-" for n in nodes)      # one letter for each record: f, m, t, or - for a closed subject
    if tours:
        import trips
        core["trips"] = trips.page(tours, {n["id"]: i for i, n in enumerate(nodes)})
    if never:
        import missed
        core["missed"], parts["missed"] = missed.page(never, {n["id"]: i for i, n in enumerate(nodes)})
    d = SITE / "d"
    d.mkdir(exist_ok=True)
    for f in d.glob("*.js"): f.unlink()
    files = {k: f"T({json.dumps(k)},\"{squeeze(json.dumps(v, ensure_ascii=False, separators=(',', ':')))}\")" for k, v in parts.items()}
    core["v"] = hashlib.sha1("".join(k + json.dumps(parts[k], ensure_ascii=False) for k in sorted(parts)).encode()).hexdigest()[:8]      # of the words, not the packed bytes: two machines pack the same words differently
    for k, v in files.items(): (d / f"{k}.js").write_text(v)
    fonts = (Path(__file__).parent / "fonts.css").read_text()
    html = (Path(__file__).parent / "page.html").read_text().replace("/*FONTS*/", fonts).replace("/*LOOK*/", (ROOT / "tools/look.css").read_text()).replace("/*BAR*/", (ROOT / "tools/bar.js").read_text()).replace("/*SPELL*/{}", json.dumps(dict(sorted(american.FORMS.items(), key=lambda x: -len(x[0]))), separators=(",", ":"))).replace("/*DATA*/", squeeze(json.dumps(core, ensure_ascii=False, separators=(",", ":"))))
    html = re.sub(r"^[ \t]*/\*(?:(?!\*/).)*\*/[ \t]*\n", "", html, flags=re.S | re.M)      # the comments that stand on lines of their own are for us; a visitor need not fetch them
    (SITE / "index.html").write_text(html)
    size = sorted(len(v.encode()) for v in files.values())
    print(f"wrote site/history: index.html {len(html.encode()) // 1024} KB, {len(files)} parts of {size[0] // 1024} to {size[-1] // 1024} KB, {sum(size) // 1024} KB in all")


def main(a):
    field, strict, draft, closed, again = None, "--strict" in a, "--draft" in a, "--no-quotes" in a, "--again" in a
    a = [x for x in a if x not in ("--strict", "--draft", "--no-quotes", "--again")]
    if "--field" in a:
        i = a.index("--field")
        field = a[i + 1] if i + 1 < len(a) else ""
        a = a[:i] + a[i + 2:]
        if field not in FIELDS and field not in MORE or not (TREE / f"f-{field}.txt").exists():
            raise SystemExit(f"no field {field!r}; the fields are: {', '.join([*FIELDS, *MORE])}")
    cmd = a[0] if len(a) == 1 or a[:1] == ["check"] or a[:1] == ["explore"] and len(a) in (2, 3) else ""
    some = set(a[1:])
    if cmd == "count":
        print(json.dumps(count(read()), indent=1))
    elif cmd == "check":
        bad = []
        nodes = read(field, bad)
        if some:
            strict = True
            if (x := some - {n["id"] for n in nodes}): raise SystemExit(f"no record {', '.join(sorted(x))}; an id is the first word after @ in tree/f-*.txt")
        bad, warn, later = check(nodes, quotes=some or not closed, field=field, strict=strict, bad=bad)
        if some:
            at = {w for n in nodes if n["id"] in some for _, _, _, w in claims(n)}; warn = [w for w in warn if w.split(": ")[0] in at]
        import missed
        bad += check_titles(wiki(nodes, () if field else missed.read([])), whole=not field, look=wiki([n for n in nodes if n["id"] in some]) if some else [] if closed else None)
        if not field:
            import american, says
            bad += american.wrong()
            says.forms(nodes)      # stops at a line of tree/says.txt that is not right
            if TREE == S.ROOT / "tree":
                ids = {n["id"] for n in nodes}; bad += [f"library/models.txt: {i}: no record, or no file {f}" for i, (f, _) in models().items() if i not in ids or not all((SITE / "models" / (f + e)).exists() for e in (".glb", ".webp"))]
        print("\n".join(["BAD " + b for b in bad] + ["look " + w for w in warn] + ["later " + x for x in later]))
        print(f"{len(nodes)} inventions; {len(bad)} wrong, {len(warn)} to look at, {len(later)} links wait for another field. "
              + ("The quotes of " + ", ".join(sorted(some)) + " were looked for. " if some else "No quote was looked for. " if closed else "")
              + ("FAILED" if bad else "PASSED") + (" (strict)" if strict else ""))
        return int(bool(bad))
    elif cmd == "explore":
        import explore, shared
        nodes = read(); common = shared.read(bad := []); bad += explore.check(nodes, common)
        if bad and not draft: raise SystemExit("\n".join("BAD " + b for b in bad))
        if bad: print(f"draft: {len(bad)} wrong")
        explore.main(nodes, common, a[1] if len(a) > 1 else "explore.json", a[2:] == ["all"])
    elif cmd == "cite":
        print(cite_report(read(field)))
    elif cmd == "plan":
        bad = check_plan()
        print("\n".join("BAD " + b for b in bad) or "every invention has one home")
        return int(bool(bad))
    elif cmd == "missed":
        import missed
        never, bad, warn = missed.check(read())
        print("\n".join(["BAD " + b for b in bad] + ["look " + w for w in warn]))
        print(f"{len(never)} things that were never built; {len(bad)} wrong. " + ("FAILED" if bad else "PASSED"))
        return int(bool(bad))
    elif cmd == "trips":
        import trips
        tours, bad, say = trips.check(read(), json.loads((TREE / "pictures.json").read_text()))
        print("\n".join(["BAD " + b for b in bad] + ["look " + w for w in say]))
        print(f"{len(tours)} trips; {len(bad)} wrong. " + ("FAILED" if bad else "PASSED"))
        return int(bool(bad))
    elif cmd == "titles":
        import missed
        write_titles(wiki(read(), missed.read([])), again)
    elif cmd == "page":
        nodes = read()
        if draft:
            ids = {n["id"] for n in nodes}
            for n in nodes:
                for l in n["needs"]:
                    if l["f"] not in ids: print(f"left out: {l['at']}: {n['id']} needs {l['f']}")
                n["needs"], n["wants"] = ([l for l in n[k] if l["f"] in ids] for k in ("needs", "wants"))
                n["inside"] = [l for l in n["inside"] if l["f"] in ids]
                for x in (n["whatc"], n["dates"], *([n["wait"]["c"]] if n["wait"] else []), *(y["c"] for k in ("story", "doubt", "needs", "wants", "inside", "prices") for y in n[k])):
                    for c in [c for c in x if not c[0].startswith("w:") and c[0] not in S.sources(n["field"])]:
                        print(f"left out: {c[2]}: no source called {c[0]}")
                        x.remove(c)
        bad, _, _ = check(nodes, quotes=False)
        import missed
        never, bad2, _ = missed.check(nodes, quotes=False)
        import trips
        tours, bad3, _ = trips.check(nodes, json.loads((TREE / "pictures.json").read_text()))
        if (bad or bad2 or bad3) and not draft: raise SystemExit("\n".join(bad + bad2 + bad3))
        lack = no_title(wiki(nodes, never))
        if lack: raise SystemExit("\n".join(lack))
        write_page(nodes, never, tours)
    else:
        raise SystemExit(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
