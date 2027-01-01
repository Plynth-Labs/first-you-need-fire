"""What the page of an invention says about its parts: "Made from", "Made with", and the problem that it answers, with the other answers in order of time.
Everything comes from the 'p|' and '<|' lines of the record and from tree/needs.txt (PARTS AND WAYS in README.txt); the names of parts stand in tree/part-names.txt.
Only a record that somebody has judged has such a part. The tree's page (build.py) and the reading pages (tools/pages/build.py) both read this."""
import functools, re
import build as B
import explore

FILE = "part-names.txt"
MANY = 5          # a need with more ways than this names the one used first, and sends the reader to the page of the need for the rest
KIND = {"": 0, "with": 1, "runs": 2}; SAY = ("Made from", "Made with", "Works with")      # a piece of it; a tool or a way of working; what it runs on


@functools.cache
def names():
    """{id: (name, 'with', 'runs' or '')}"""
    f, out = B.TREE / FILE, {}
    for no, l in enumerate(f.read_text().splitlines() if f.exists() else [], 1):
        if not l.strip() or l[0] == "#": continue
        p = [x.strip() for x in l.split("|")]
        if len(p) not in (2, 3) or p[2:] not in ([], ["with"], ["runs"]) or p[0] in out: raise SystemExit(f"{FILE}:{no}: 'id | name', 'id | name | with' or 'id | name | runs', each id once")
        out[p[0]] = (p[1], p[2] if p[2:] else "")
    return out


def small(t): return t if re.match(r"[A-Z0-9][\w.'-]*[A-Z0-9]|[A-Z]\b", t) else t[0].lower() + t[1:]      # MOSFET, 8-track and P-n stay


def plain(n, F):
    """The name of a record inside a list: no brackets, nothing behind a comma; a name of its own keeps its large letter (F: says.forms)."""
    got = names().get(n["id"], ("", ""))[0]
    if got: return got
    t = re.sub(r"\s*\([^)]*\)$", "", n["name"]); t = re.split(r", (?:a|an|the)\b", t)[0]
    return t if n["name"][:4] in F[n["id"]] else small(t)


def need_said(d): return names().get(d["id"], ("", ""))[0] or d["name"]      # "a filament", inside a sentence


def unknown(t):
    """The line of an open record, as a reader needs it."""
    t = re.sub(r": [^:]*\brecord\b.*$", "", t.strip()).rstrip(".")
    if re.search(r"not proven|not told|not known|nobody knows|only the best guess", t): return re.sub(r"not proven( yet)?", "not known for sure", t[0].upper() + t[1:]) + "."
    if re.match(r"(?:On )?(?:what|how|which|where|who)\b", t, re.I): return "We do not know yet " + t[0].lower() + t[1:] + "."
    return "Not in this tree yet: " + t[0].lower() + t[1:] + "."


def of(n, ids, needs, F):
    """None, or dict(parts=[part], how, missing). A part: dict(name, kind, need, thing, ways=[(name, id)], more, note). ways: the one used first stands first, the others follow in order of time; empty when there is no choice."""
    if n.get("parts") is None or explore.closed(n): return None
    _, sort, stuff = explore.kind(n); P = []; N = names()
    if sort in ("raw", "idea"): return None
    if stuff: P.append(dict(name=stuff, kind=0, need="", thing="", ways=[], more=0, note=""))
    for l in explore.parts(n):
        t = ids[l["f"]]
        if not l["need"]:
            P.append(dict(name=plain(t, F), kind=KIND[N.get(t["id"], ("", ""))[1]], need="", thing=t["id"], ways=[], more=0, note="")); continue
        d = needs[l["need"]]; G = explore.ways(d, ids); way = lambda g: (low_way(g, ids, F), g["f"])
        first = next(g for g in G if g["f"] == l["f"]); rest = [g for g in G if g["f"] != l["f"]]; o = explore.only(n, l["need"]).get("onlyIf")
        note = o["why"] if o else ""      # why the part is there only with some of the ways: the sentence of the 'o|' line
        P.append(dict(name=N.get(f"{n['id']}/{d['id']}", (d["name"],))[0], kind=KIND[N.get(d["id"], ("", ""))[1]], need=d["id"], thing="", ways=[way(first)] + ([way(g) for g in rest] if len(G) <= MANY else []), more=len(rest) if len(G) > MANY else 0, note=note))
    return dict(parts=P, how=n["partsnote"]["w"] if sort == "from" else "", missing=unknown(n["partsnote"]["w"]) if sort == "open" else "")


def low_way(g, ids, F): return g["name"] or plain(ids[g["f"]], F)      # the short name in tree/needs.txt is written as it is said


def problems(n, ids, needs, F, above):
    """[(need, older answers, younger answers)], each answer (name, id), the oldest first."""
    out = []
    for p in above.get(n["id"], []):
        G = explore.ways(needs[p], ids); k = next(i for i, g in enumerate(G) if g["f"] == n["id"]); name = lambda g: (low_way(g, ids, F), g["f"])
        out.append((needs[p], [name(g) for g in G[:k]], [name(g) for g in G[k + 1:]]))
    return out


def packed(n, ids, needs, F, above, at):
    """The same for the page of the tree, small; None when nothing is to say."""
    m, out = of(n, ids, needs, F), {}; W = lambda L: [[name, at[i]] for name, i in L]
    if m and m["parts"]: out["p"] = [[p["name"], p["kind"], p["need"] or 0, at[p["thing"]] if p["thing"] else -1, W(p["ways"]), p["more"], p["note"]] for p in m["parts"]]
    if m and m["how"]: out["h"] = m["how"]
    if m and m["missing"]: out["o"] = m["missing"]
    q = [[d["id"], d["what"], W(old), W(new)] for d, old, new in problems(n, ids, needs, F, above)]
    if q: out["q"] = q
    return out


def check(ids, needs):
    return [f"{FILE}: {i} is no record, no shared need and no part of a record" for i in names() if i not in ids and i not in needs and not ("/" in i and i.split("/")[0] in ids and i.split("/")[1] in needs)]
