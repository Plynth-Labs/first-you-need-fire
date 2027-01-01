"""The layer of things that could have been built and were not. Its files, its check and its share of the page.
Nothing here ever goes into the true tree: build.py reads tree/f-*.txt, and this reads tree/missed/m-*.txt."""
import datetime, re
import build as B
import sources as S

FIELD = "missed"
VERDICTS = ("well", "a little", "badly")        # better than what people had; better only for some things; not better
LABELS = ("attested", "there", "likely")
TRUST = ("high", "medium", "low")
# Parts of the world, by words in the place of a record. The first that fits counts.
WORLD = [("china", r"china|chinese|han |yangtze|yellow river|henan|zhejiang|shaanxi|sichuan|nanjing|kaifeng|xi'an|korea|japan|kyoto|edo|tokyo|mongol"),
         ("india", r"india|indus|harappa|mohenjo|gujarat|pakistan|sri lanka|bengal|kerala|java|sumatra|bali|vietnam|thailand|cambodia|philippin|southeast asia|burma|myanmar"),
         ("america", r"peru|nasca|nazca|andes|mexico|maya|inca|olmec|aztec|bolivia|ecuador|chile|amazon|guatemala|america|\bus\b|usa|united states|canada|california|new york|massachusetts|caribbean|brazil"),
         ("oceania", r"australia|polynesia|hawaii|new zealand|new guinea|tonga|samoa|solomon|pacific"),
         ("africa", r"nigeria|mali\b|ethiopia|kenya|tanzania|ghana|zimbabwe|south africa|congo|sudan|nubia|sahel|west africa|east africa|lake victoria|benin"),
         ("west", r".")]        # the lands round the Mediterranean, Europe and the Middle East: one world of trade from about 1000 BC
NEW = "m-new.txt"        # the ideas that the page shows as new
OLD = -20000        # what is older than this went everywhere with people


def world(place):
    return next(w for w, r in WORLD if re.search(r, place.lower() + " "))


def read(bad):
    out = []
    for f in sorted((B.TREE / "missed").glob("m-*.txt")):
        cur = None
        for no, raw in enumerate(f.read_text().splitlines(), 1):
            if not raw.strip() or raw.startswith("#"): continue
            at = f"missed/{f.name}:{no}"
            p = [x.strip() for x in raw[1 if raw[0] == "@" else 2:].split("|")]
            if raw[0] == "@":
                if len(p) != 7 or not re.fullmatch(r"-?\d+", p[2]):
                    bad.append(f"{at}: a record needs 7 parts (id, name, year, when, place, lane, what) and a whole year"); cur = None; continue
                cur = dict(id=p[0], name=p[1], y=int(p[2]), when=p[3], where=p[4], line=p[5], what=p[6], at=at, field=FIELD, whatc=[], real=None, parts=[], gap=None,
                           miss=[], verdict=[], change=[], attested=[], likely=[], guess=[], doubt=[], hint=[], found=None, new=f.name == NEW, trust=None, play=None)
                out.append(cur); continue
            if cur is None:
                bad.append(f"{at}: a line before the first good record"); continue
            k = raw[0]
            if len(raw) < 3 or raw[1] != "|": bad.append(f"{at}: a line starts with a mark and '|'")
            elif k == "=": cur["whatc"] += B.cites(p, at, bad)
            elif k == "R":
                if len(p) < 6 or not re.fullmatch(r"-?\d+", p[1]): bad.append(f"{at}: R needs id or -, year, when, place, source, quote")
                elif cur["real"]: bad.append(f"{at}: only one R line")
                else: cur["real"] = dict(f="" if p[0] == "-" else p[0], y=int(p[1]), when=p[2], where=p[3], c=B.cites(p[4:], at, bad), at=at)
            elif k == "N":
                if len(p) < 5 or p[2] not in LABELS: bad.append(f"{at}: N needs id or -, what it does here, one of {', '.join(LABELS)}, source, quote")
                else: cur["parts"].append(dict(f="" if p[0] == "-" else p[0], w=p[1], l=p[2], c=B.cites(p[3:], at, bad), at=at))
            elif k == "V":
                if len(p) < 2 or p[0] not in VERDICTS: bad.append(f"{at}: V starts with one of {', '.join(VERDICTS)}")
                else: cur["verdict"].append(dict(v=p[0], t=p[1], c=B.cites(p[2:], at, bad), at=at))
            elif k == "M": cur["miss"].append(p[0])
            elif k == "I": cur["change"].append(p[0])
            elif k == "F":
                if len(p) < 5 or not re.fullmatch(r"-?\d+", p[1]): bad.append(f"{at}: F needs an id of the true tree, year, what we had wrong and what is right, source, quote")
                elif cur["found"]: bad.append(f"{at}: only one F line")
                else: cur["found"] = dict(f=p[0], y=int(p[1]), t=p[2], c=B.cites(p[3:], at, bad), at=at)
            elif k in "ALH?": cur[{"A": "attested", "L": "likely", "H": "hint", "?": "doubt"}[k]].append(dict(t=p[0], c=B.cites(p[1:], at, bad), at=at))
            elif k == "G": cur["guess"].append(p[0])
            elif k == "C":
                if len(p) != 2 or p[0] not in TRUST: bad.append(f"{at}: C needs high, medium or low, and why")
                else: cur["trust"] = p
            elif k == "T": cur["play"] = p[0]
            else: bad.append(f"{at}: unknown mark {k!r}")
    return out


def once(bad):
    """The things that somebody did build: tree/missed/once.txt. The first opens the page, the others stand in a list after it."""
    f = B.TREE / "missed/once.txt"; out = []
    if not f.exists(): return out
    for no, raw in enumerate(f.read_text().splitlines(), 1):
        at = f"missed/{f.name}:{no}"; p = [x.strip() for x in raw[1 if raw[:1] == "@" else 2:].split("|")]
        if raw.startswith("#"): continue
        if not raw.strip():
            if out and out[-1]["story"][-1]: out[-1]["story"].append([])
        elif raw[0] == "@" and len(p) in (2, 3): out.append(dict(id="" if p[0] == "-" else p[0], name=p[1], when=p[2] if len(p) == 3 else "", at=at, story=[[]], pic=None, doubt=[]))
        elif raw.startswith("S|") and out and len(p) > 2: out[-1]["story"][-1].append(dict(t=p[0], c=B.cites(p[1:], at, bad), at=at))
        elif raw.startswith("P|") and out and len(p) == 7 and p[1].isdigit() and p[2].isdigit(): out[-1]["pic"] = dict(f=p[0], w=int(p[1]), h=int(p[2]), alt=p[3], u=p[4], c=p[5], lic=p[6])
        elif raw.startswith("?|") and out: out[-1]["doubt"].append(dict(t=p[0], c=B.cites(p[1:], at, bad), at=at))
        else: bad.append(f"{at}: '@id or - | heading | place and time', then lines 'S| sentence | source | quote', 'P| file | width | height | what it shows | address | maker | license' and '?| what is not sure'; an empty line starts a new paragraph")
    return out


def claims(n):
    yield "what it is", n["what"], n["whatc"], n["at"]
    if n["real"]: yield "real one", n["real"]["when"], n["real"]["c"], n["real"]["at"]
    for p in n["parts"]: yield "part", p["w"], p["c"], p["at"]
    for v in n["verdict"]: yield "verdict", v["t"], v["c"], v["at"]
    if n["found"]: yield "correction", n["found"]["t"], n["found"]["c"], n["found"]["at"]
    for k in ("attested", "likely", "hint", "doubt"):
        for x in n[k]: yield k, x["t"], x["c"], x["at"]


def check(true_nodes, quotes=True):
    """What is wrong in the layer, and what is wrong between it and the true tree."""
    bad, warn, today = [], [], datetime.date.today().year
    nodes, tree, lanes, seen = read(bad), {n["id"]: n for n in true_nodes}, {k for k, _ in B.LINES}, {}
    for n in nodes:
        at, me = n["at"], n["id"]
        if not re.fullmatch(r"missed-[a-z0-9]+(-[a-z0-9]+)*", me): bad.append(f"{at}: {me!r}: the id starts with missed-")
        if me in seen: bad.append(f"{at}: {me} is there twice")
        seen[me] = n
        if n["line"] not in lanes or n["line"] == "soft" and n["y"] < 1940: bad.append(f"{at}: lane {n['line']!r}?")
        for k, words in (("real", "R (the real one)"), ("parts", "N (its parts)"), ("miss", "M (what was missing)"), ("verdict", "V (how well)"), ("change", "I (what it might have changed)"), ("trust", "C (how sure we are)"), ("whatc", "= (how it works)")):
            if not n[k]: bad.append(f"{at}: {me} has no {words}")
        for k in ("miss", "change"):
            if len(n[k]) > 1: bad.append(f"{at}: {me} has {len(n[k])} lines where one is asked for ({k})")
        if n["real"]:
            r = n["real"]
            if r["f"]:
                if r["f"] not in tree: bad.append(f"{r['at']}: the real one {r['f']} is not in the true tree")
                elif tree[r["f"]]["y"] != r["y"]: bad.append(f"{r['at']}: {r['f']} is of {tree[r['f']]['y']} in the true tree, not {r['y']}")
            if r["y"] <= n["y"]: bad.append(f"{r['at']}: the real one ({r['y']}) is not later than {me} ({n['y']}), so nothing was missed")
            if n["found"] and n["found"]["f"] != r["f"] and n["found"]["y"] >= r["y"]: bad.append(f"{n['found']['at']}: the earlier one is not earlier than the real one")
            if r["y"] > today: bad.append(f"{r['at']}: the real one is dated after today")
            n["gap"] = B.between(n["y"], r["y"])
        if n["found"] and n["found"]["f"] not in tree: bad.append(f"{n['found']['at']}: {n['found']['f']} is not in the true tree")
        if n["hint"] and (n["found"] or len(n["hint"]) > 1): bad.append(f"{at}: {me}: one hint, and none beside a thing that was found")
        got = set()
        for p in n["parts"]:
            if not p["f"]: continue
            if p["f"] in got: bad.append(f"{p['at']}: {p['f']} twice")
            got.add(p["f"])
            if p["f"].startswith("missed-"): bad.append(f"{p['at']}: a part must be real; {p['f']} was never built"); continue
            t = tree.get(p["f"])
            if not t: bad.append(f"{p['at']}: the part {p['f']} is not in the true tree"); continue
            if t["y"] > n["y"]: bad.append(f"{p['at']}: the part {p['f']} ({t['y']}) did not exist in {n['y']}")
            if t["y"] > OLD and world(t["where"]) != world(n["where"]) and p["l"] != "there":
                bad.append(f"{p['at']}: {p['f']} is from {t['where']}; show with a quote that it had come to {n['where']} by then, and write 'there'")
        if n["parts"] and not got: bad.append(f"{at}: {me} hangs on nothing in the true tree")
        if n["play"] and not n["play"].startswith("https://"): bad.append(f"{at}: the T address is no https address")
        for what, words, cs, w in claims(n):
            if not cs and what != "doubt": bad.append(f"{w}: {me}: no source for this {what}: {words[:70]}")
            for r, q, w2 in cs:
                if not r.startswith("w:") and r not in S.sources(FIELD): bad.append(f"{w2}: no source called {r!r} in src/missed.yaml"); continue
                if not q: bad.append(f"{w2}: no quote"); continue
                if len(q.replace(" ... ", " ").split()) > B.MAX_WORDS: bad.append(f"{w2}: the quote is longer than {B.MAX_WORDS} words")
                if quotes:
                    try:
                        if S.span(r, q, FIELD) is None: bad.append(f"{w2}: not on the page {r}: {q[:90]}")
                    except Exception as e: bad.append(f"{w2}: {r}: {str(e)[:160]}")
        for words in [n["name"], n["what"], *n["miss"], *n["change"], *n["guess"], *(x[1] for x in claims(n))]:
            m = B.NO_WORDS.search(words)
            if m: bad.append(f"{at}: {me}: house style, take out {m[0]!r}")
    built = once(bad)
    for k, o in enumerate(built):
        if o["id"] and o["id"] not in tree or not k and not o["id"]: bad.append(f"{o['at']}: {o['id'] or 'the first story'} is not in the true tree")
        if o["id"] and o["id"] in [x["id"] for x in built[:k]] or o["name"] in [x["name"] for x in built[:k]]: bad.append(f"{o['at']}: {o['name']} is told twice")
        if not o["story"][0]: bad.append(f"{o['at']}: {o['name']} has no story")
        if k and (not o["when"] or len(o["doubt"]) != 1): bad.append(f"{o['at']}: {o['name']}: a short piece needs its place and time, and one line '?|' for what is not sure")
        if o["pic"] and not (B.SITE / "img" / o["pic"]["f"]).exists(): bad.append(f"{o['at']}: no picture {o['pic']['f']} in site/history/img")
        if o["pic"] and o["id"]: bad.append(f"{o['at']}: {o['name']} has a record, so its picture belongs in pictures.json")
        if (z := B.NO_WORDS.search(o["name"])): bad.append(f"{o['at']}: house style, take out {z[0]!r}")
    told = [(x["t"], x["c"], x["at"]) for o in built for L in [*o["story"], o["doubt"]] for x in L]
    for t, cs, w in told:
        if (m := B.NO_WORDS.search(t)): bad.append(f"{w}: house style, take out {m[0]!r}")
        for r, q, w2 in cs:
            if not r.startswith("w:") and r not in S.sources(FIELD): bad.append(f"{w2}: no source called {r!r} in src/missed.yaml"); continue
            if quotes:
                eye = not r.startswith("w:") and S.sources(FIELD)[r].get("eye")      # a scan or a book that no program can read: a person compared the words
                try:
                    if S.span(r, q, FIELD) is None: (warn if eye else bad).append(f"{w2}: {'read by eye, in' if eye else 'not on the page'} {r}: {q[:90]}")
                except Exception as e: (warn if eye else bad).append(f"{w2}: {r}: {'read by eye: ' if eye else ''}{str(e)[:160]}")
    used = {r for n in nodes for _, _, cs, _ in claims(n) for r, _, _ in cs} | {r for _, cs, _ in told for r, _, _ in cs}
    if (B.TREE / "src/missed.yaml").exists():
        for i, s in S.sources(FIELD).items():
            if i not in used: warn.append(f"src/missed.yaml: {i} is not used")
            if s.get("kind") not in B.KINDS: bad.append(f"src/missed.yaml: {i} needs kind: one of {', '.join(B.KINDS)}")
    return nodes, bad + guard(true_nodes, set(seen)), warn


def guard(true_nodes, missed=frozenset()):
    """The true tree never holds or needs a thing that was never built."""
    bad, no = [], lambda i: i.startswith("missed-") or i in missed
    for n in true_nodes:
        if no(n["id"]): bad.append(f"{n['at']}: {n['id']} was never built; it cannot stand in the true tree")
        for k in ("needs", "wants", "inside"):
            for l in n[k]:
                if no(l["f"]): bad.append(f"{l['at']}: {n['id']} hangs on {l['f']}, which was never built")
        if any(no(c[0].split("/")[-1]) for c in n["charts"]): bad.append(f"{n['at']}: a chart of a thing that was never built")
    return bad


def page(nodes, at):
    """What the page needs first (short), and the part that it fetches when one is opened. `at`: id in the true tree -> its place."""
    li, table, recs, first = {k: i for i, (k, _) in enumerate(B.LINES)}, {}, {}, []

    def refs(cs):
        o = []
        for r, q, _ in cs: o += [table.setdefault(tuple(B.cite(r, FIELD)), len(table)), q]
        return o
    lines = lambda xs: [[x["t"], refs(x["c"])] for x in xs]
    for n in sorted(nodes, key=lambda n: (-n["gap"], n["id"])):
        r, short = n["real"], re.sub(r"^About ", "", n["when"])
        first.append([n["id"], n["name"], n["y"], short, li[n["line"]], n["gap"], at.get(r["f"], -1), r["y"], n["where"], n["what"], [at[p["f"]] for p in n["parts"] if p["f"]], n["verdict"][0]["v"], int(bool(n["play"])), "f" if n["found"] else "h" if n["hint"] else "n" if n["new"] else ""])
        recs[n["id"]] = dict(w=n["when"], c=refs(n["whatc"]), r=[r["when"], r["where"], refs(r["c"])], n=[[at.get(p["f"], -1), p["w"], p["l"], refs(p["c"])] for p in n["parts"]],
                             m=n["miss"][0], v=[[v["t"], refs(v["c"])] for v in n["verdict"]], i=n["change"][0], a=lines(n["attested"]), l=lines(n["likely"]), g=n["guess"], q=lines(n["doubt"]), h=n["trust"], **({"b": lines(n["hint"])[0]} if n["hint"] else {}), **({"f": [at[n["found"]["f"]], n["found"]["y"], n["found"]["t"], refs(n["found"]["c"])]} if n["found"] else {}), **({"t": n["play"]} if n["play"] else {}))
    told = [dict(i=at[o["id"]] if o["id"] else -1, h=o["name"], w=o["when"], v=o["pic"], q=lines(o["doubt"]), p=[[" ".join(x["t"] for x in L), refs([c for x in L for c in x["c"]])] for L in o["story"] if L]) for o in once([])]
    return first, dict(s=[list(x) for x in table], r=recs, o=told)
