"""The shared needs (tree/needs.txt): what many inventions need and several things give, such as a steady electric current.
A '<|' line names the need before the thing that gave it there: '<| steady-current: battery | ...'. What gave it first, and what made it cheap, stands once, here."""
import collections
import build as B
import explore

FILE = "needs.txt"
OPEN = "open-ends.txt"


def read(bad):
    """{id: need}. A need: @ id | name | what it is; =| source | quote; +| record | how it gives it | source | quote; !| record | what it changed | how | source | quote"""
    f, out, cur = B.TREE / FILE, {}, None
    if not f.exists(): return out
    for no, raw in enumerate(f.read_text().splitlines(), 1):
        if not raw.strip() or raw[0] == "#": continue
        where, k = f"{FILE}:{no}", raw[0]; p = [x.strip() for x in raw[1 if k == "@" else 2:].split("|")]
        if k == "@":
            if len(p) != 3: bad.append(f"{where}: a need has 3 parts (id, name, what it is), this has {len(p)}"); cur = None; continue
            if p[0] in out: bad.append(f"{where}: {p[0]} is there twice")
            cur = out[p[0]] = dict(id=p[0], name=p[1], what=p[2], c=[], gives=[], at=where)
        elif cur is None: continue
        elif k == "^" and raw[1:2] == "|":      # a problem that people had: things answer it, and it is no part of anything
            if p != ["problem"]: bad.append(f"{where}: this line is '^| problem' and nothing more")
            cur["problem"] = True
        elif k == "=" and raw[1:2] == "|": cur["c"] += B.cites(p, where, bad)
        elif k in "+!" and raw[1:2] == "|" and len(p) >= (3 if k == "!" else 2):
            n = 2 if k == "!" else 1; p[0], _, short = (x.strip() for x in p[0].partition("="))      # 'better-vacuum = vacuum': what this way is called here
            cur["gives"].append(dict(f=p[0], name=short, better=p[1] if k == "!" else "", w=p[n], c=B.cites(p[n + 1:], where, bad), at=where))
        else: bad.append(f"{where}: a line of a need is '=| source | quote', '+| record | how it gives it | source | quote' or '!| record | what it changed | how | source | quote'")
    return out


def claims(need):
    yield "what it is", need["what"], need["c"], need["at"]
    for g in need["gives"]: yield "how it is given", g["w"], g["c"], g["at"]


def check_links(n, needs):
    """The needs that a record names: each is in the list, and the thing named gives it."""
    bad = []
    for l in n["needs"]:
        if not l["need"]: continue
        d = needs.get(l["need"])
        if not d: bad.append(f"{l['at']}: {n['id']}: there is no shared need {l['need']!r} in tree/{FILE}; write one that is there ({', '.join(needs) or 'none yet'}), 'grew out of: {l['f']}', or '{l['f']}' alone")
        elif l["f"] not in {g["f"] for g in d["gives"]}: bad.append(f"{l['at']}: {n['id']}: {l['f']} is not listed as giving {d['name']}; add '+| {l['f']} | how it gives it | source | quote' under @{d['id']} in tree/{FILE}, or write '{l['f']}' alone")
    return bad


def onward(nodes):
    """How many records name each record, as what made them possible or as why they were wanted."""
    return collections.Counter(l["f"] for n in nodes for k in ("needs", "wants") for l in n[k])


def check(needs, year, users=None, came=None, opened=()):
    """The list itself. year: id -> year of every record. users: how many records name each need, when the whole tree is read. opened: the needs that are parts of a record with 'p|'; they may be named by one record, and all their ways are shown there."""
    bad = []; f = B.TREE / OPEN; waits = {l.split("|")[0].strip() for l in f.read_text().splitlines() if l.strip() and l[0] != "#"} if f.exists() else set()
    for d in needs.values():
        me, G = d["id"], [g for g in d["gives"] if g["f"] in year]
        if me in year: bad.append(f"{d['at']}: {me} is the id of a record; a need gets a name of its own")
        bad += [f"{g['at']}: {me}: no record {g['f']!r}" for g in d["gives"] if g["f"] not in year]
        if len({g["f"] for g in d["gives"]}) != len(d["gives"]): bad.append(f"{d['at']}: {me}: one thing is listed twice as giving it")
        if len(d["gives"]) < (1 if me in opened else 2): bad.append(f"{d['at']}: {me}: only {len(d['gives'])} thing gives it, so it is no shared need; add another with '+|', or take the need out and let the links name the thing alone")
        if len([g for g in d["gives"] if g["better"]]) > 1: bad.append(f"{d['at']}: {me}: '!|' stands once, for the one that changed most")
        first = min(G, key=lambda g: year[g["f"]], default=None)
        if came is not None:
            for g in G:
                if came[g["f"]] and g["f"] in waits: bad.append(f"{g['at']}: {g['f']} has a link onward now: take it out of tree/{OPEN}")
                if not came[g["f"]] and g["f"] not in waits and me not in opened and not d.get("problem"): bad.append(f"{g['at']}: {me}: the list says that {g['f']} gives {d['name']}, but no record was made with it or because of it. That is a missing link, not a dead end: add the link to the record that used it")
        if first and first["better"]: bad.append(f"{first['at']}: {me}: {first['f']} is the first that gave it, so it changed nothing yet; write it with '+|'")
        if users is not None and users[me] < 3 and me not in opened and not d.get("problem"): bad.append(f"{d['at']}: {me}: {users[me]} of the records name it; a need is shared by three or more, else let the links name the thing alone")
        for what, w, c, at in claims(d):
            if not c: bad.append(f"{at}: {me}: no source for this: {w[:70]}")
            if B.sentences(w) > 1: bad.append(f"{at}: {me}: one plain sentence: {w[:70]}")
    return bad


def users(nodes):
    return collections.Counter(i for n in nodes for i in {l["need"] for l in n["needs"] if l["need"]})


def signs(n, order):
    """For the page: [one letter for each link: g grew out of, h helped by, m made for, r in place of, - needs that thing itself, 0 to 9 a shared need; the places of these needs in the list]"""
    mine = list(dict.fromkeys(l["need"] for l in n["needs"] if l["need"]))
    return ["".join(explore.ASIDE[l["aside"]] if l["aside"] else str(mine.index(l["need"])) if l["need"] else "-" for l in n["needs"]), *[[order.index(i) for i in mine]]]


def page(needs, nodes, at, cite):
    """(what the page knows at once: the needs, the problems; and what the page of either fetches)"""
    import made
    core, prob, table, recs = [], [], {}, {}      # the problems go in a list of their own: no thing is made with one
    refs = lambda cs, field: [x for r, q, _ in cs for x in (table.setdefault(tuple(cite(r, field)), len(table)), q)]
    for d in needs.values():
        G = sorted(d["gives"], key=lambda g: at[g["f"]]); better = next((g for g in G if g["better"]), None)
        line = [d["id"], d["name"], d["what"], [at[g["f"]] for g in G], [at[better["f"]], better["better"]] if better else 0]
        if d.get("problem"): prob.append(line)
        else: core.append(line + ([made.need_said(d)] if made.need_said(d) != d["name"] else []))
        U = [[at[n["id"]], " ".join(l["w"] for l in n["needs"] if l["need"] == d["id"])] for n in nodes if any(l["need"] == d["id"] for l in n["needs"])]
        recs[d["id"]] = dict(c=refs(d["c"], "needs"), g=[[at[g["f"]], g["w"], refs(g["c"], "needs")] for g in G], u=U)
    return core, prob, dict(s=[list(x) for x in table], r=recs)
