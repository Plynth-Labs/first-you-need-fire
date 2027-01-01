"""Parts and ways: a thing opens into a few parts, and a part that several things can give opens into the ways to get it. See PARTS AND WAYS in README.txt.
Nothing is typed twice: the parts are the '<|' lines of a record that carries 'p|', and the ways are the lines of tree/needs.txt."""
import json, re
import build as B

STARTS = "starts.txt"
MOST = 5
LABEL = 30        # letters of a label: the usual name (filament, vacuum); the explanation stands in the line
KINDS = ("raw", "from", "open", "idea")      # what a thing is that has fewer than two parts
FOR = 2           # a thing answers two problems at most
# the marks of a '<|' line that is no part; the letter is for the page
ASIDE = {"grew out of": "g", "helped by": "h", "made for": "m", "in place of": "r"}


def starts():
    f = B.TREE / STARTS
    return [l.split("|")[0].strip() for l in f.read_text().splitlines() if l.strip() and l[0] != "#"] if f.exists() else []


def closed(n):
    """Medicine, the body, weapons and poisons stay as they are: nobody opens them into parts, and they end the way down."""
    return n["field"] in B.NOT_DRAWN or n["line"] == "war" or B.number_of(n["id"], "") in B.closed_sorts()


def kind(n):
    """(number of parts, 'raw' | 'from' | 'open' | 'idea' | '', the stuff in words); the number is None when the line cannot be read."""
    m = re.fullmatch(r"(\d+)(?: (raw|from|open|idea))?(?: = (.+))?", n["parts"])
    return (int(m[1]), m[2] or "", m[3] or "") if m and (not m[3] or m[2] == "from") else (None, "", "")


def parts(n):
    return [l for l in n["needs"] if not l["aside"]]


def ways(d, ids):
    return sorted((g for g in d["gives"] if g["f"] in ids), key=lambda g: (ids[g["f"]]["y"], g["f"]))


def problems(needs):
    """{id of a thing: the problems that it answers}, in the order of tree/needs.txt"""
    out = {}
    for d in needs.values():
        if d.get("problem"):
            for g in d["gives"]: out.setdefault(g["f"], []).append(d["id"])
    return out


def check_only(n, needs):
    """The conditions of a record: 'o| part | other part = ways | why'."""
    bad, P = [], {l["need"] or l["f"]: l for l in parts(n)}; on = {}
    for o in n.get("only", []):
        me = f"{o['at']}: {n['id']}: the condition on {o['part']}"
        if o["part"] in on: bad.append(f"{me} stands twice")
        on[o["part"]] = o["of"]
        for x in (o["part"], o["of"]):
            if x not in P: bad.append(f"{me} names {x!r}, which is no part of it ({', '.join(P)})")
        l = P.get(o["of"]); have = {g["f"] for g in needs[l["need"]]["gives"]} if l and l["need"] in needs else set()
        for w in o["ways"]:
            if w not in have: bad.append(f"{me} names {w!r}, which is no way of {o['of']}")
        if o["ways"] and l and l["f"] not in o["ways"]: bad.append(f"{me}: with {l['f']}, the way used first, the part would not be there; then it is no part")
        if o["ways"] and have <= set(o["ways"]): bad.append(f"{me} names every way of {o['of']}, so it says nothing; take the ways out or the whole line")
        if not o["c"]: bad.append(f"{me} has no source")
    for a in on:
        x, seen = a, set()
        while x in on and x not in seen: seen.add(x); x = on[x]
        if x in seen: bad.append(f"{n['at']}: {n['id']}: the conditions on {', '.join(sorted(seen))} hang on each other in a circle"); break
    for u in n.get("use", []):
        if not any(l["f"] == u["part"] and not l["need"] for l in parts(n)): bad.append(f"{u['at']}: {n['id']}: {u['part']!r} is no part of it without a choice, so 'u|' says nothing")
        elif u["problem"] not in problems(needs).get(u["part"], []): bad.append(f"{u['at']}: {n['id']}: {u['part']} does not stand among the answers to {u['problem']!r} in tree/needs.txt")
    return bad


def check_needs(ids, needs, seen):
    """The needs above and below: a usual name, no thing with too many problems, and no way back up into the same need."""
    bad = []; used = {l["need"] for i in seen if not closed(ids[i]) for l in parts(ids[i]) if l["need"]}
    for d in needs.values():
        me = d["id"]
        if (d.get("problem") or me in used) and len(d["name"]) > LABEL: bad.append(f"{d['at']}: {me}: the label {d['name']!r} has {len(d['name'])} letters; {LABEL} at most: the usual name, and the explanation goes into the line")
        for g in d["gives"]:
            if len(g.get("name", "")) > LABEL: bad.append(f"{g['at']}: {me}: the short name {g['name']!r} has more than {LABEL} letters")
        if d.get("problem") and not d["c"]: bad.append(f"{d['at']}: {me}: a problem that people had needs a source")
        if d.get("problem") and len(d["gives"]) < 2: bad.append(f"{d['at']}: {me}: a problem with one answer shows nothing; add the older answers")
        for g in d["gives"]:      # the toy goes from a need into a way and on down; the way itself may not ask for the same need
            n = ids.get(g["f"])
            if n and n["id"] in seen and not closed(n) and me in {l["need"] for l in parts(n)}: bad.append(f"{g['at']}: {me}: {g['f']} gives it and needs it too, so one walks in a circle; name the older thing alone in the record, or another need")
        if not d.get("problem"): continue
        came = reach(ids, needs, [g["f"] for g in d["gives"] if g["f"] in ids], up=False)      # every way of every part, all the way down
        for i in came:
            if not closed(ids[i]) and me in {l["need"] for l in parts(ids[i])}: bad.append(f"{d['at']}: {me} is a problem above {next(g['f'] for g in d['gives'])} and the others, and {i} below them has it as a part: a circle")
    for i, P in problems(needs).items():
        if len(P) > FOR: bad.append(f"{ids[i]['at'] if i in ids else 'needs.txt'}: {i} answers {len(P)} problems ({', '.join(P)}); {FOR} at most: keep those that it was made for")
    return bad


def check_one(n):
    """What is wrong with the parts of one record."""
    if n.get("parts") is None: return []
    at, me, P = n["at"], n["id"], parts(n); bad = []; num, sort, stuff = kind(n); note = n["partsnote"]
    if closed(n): return [f"{at}: {me} is on a closed subject; take its 'p|' line out"]
    if num is None: return [f"{at}: {me}: 'p|' says how many parts, as 'p| 3'; with fewer than two also what it is: 'raw', 'from', 'open' or 'idea' (PARTS AND WAYS in README.txt); this is {n['parts']!r}"]
    if num != len(P): bad.append(f"{at}: {me}: 'p|' says {num} parts, and {len(P)} of its '<|' lines are parts ({', '.join(l['need'] or l['f'] for l in P) or 'none'}); mark the others 'helped by:', 'grew out of:', 'made for:' or 'in place of:'")
    if len(P) > MOST: bad.append(f"{at}: {me} has {len(P)} parts; {MOST} at most: name the few without which it is not that thing")
    if sort and len(P) > 1: bad.append(f"{at}: {me} is said to be {sort!r} and has {len(P)} parts; take the word away")
    if not sort and len(P) < 2: bad.append(f"{at}: {me} has {len(P)} parts; name at least 2, or say what it is: 'raw' (straight from nature), 'from' (made from one thing), 'open' (a part is not proven yet), 'idea' (a thought, a rule or a fact found out)")
    if sort == "raw" and P: bad.append(f"{at}: {me} is raw, straight from nature, and has a part; mark that link 'helped by:', or it is made 'from' that thing")
    if sort == "from" and not (note["w"] and note["c"]): bad.append(f"{at}: {me} is made from one thing; the line says how, with a source: 'p| 1 from | how | source | quote'")
    if sort == "from" and not P and not stuff: bad.append(f"{at}: {me} is made from one thing: either its one '<|' line is that thing ('p| 1 from | ...'), or the line names it in words ('p| 1 from = wood | ...')")
    if sort == "open" and not note["w"]: bad.append(f"{at}: {me} is open; the line says what is missing: 'p| 1 open | what is not proven yet'")
    if sort in ("", "raw", "idea") and note["w"]: bad.append(f"{at}: {me}: 'p| {n['parts']}' stands alone, with no words after it")
    names = [l["need"] for l in P if l["need"]]
    bad += [f"{at}: {me} names the part {x!r} twice; one line, with the thing that gave it first" for x in sorted({x for x in names if names.count(x) > 1})]
    for l in P:
        if not l["c"]: bad.append(f"{l['at']}: {me}: the part {l['need'] or l['f']} has no source")
        if not l["w"]: bad.append(f"{l['at']}: {me}: the part {l['need'] or l['f']} has no reason")
    return bad


def reach(ids, needs, begin, up=True):
    """Everything that one can come to from these things: down by parts and ways, and up to the problems that they answer and the other answers; {id: who led there}."""
    came, todo = {i: "" for i in begin}, list(begin); above = problems(needs) if up else {}
    while todo:
        i = todo.pop(0); n = ids[i]
        for p in above.get(i, []):
            for g in needs[p]["gives"]:
                if g["f"] in ids and g["f"] not in came: came[g["f"]] = i; todo.append(g["f"])
        if closed(n): continue
        for l in parts(n):
            for f in [l["f"], *([g["f"] for g in needs[l["need"]]["gives"]] if l["need"] in needs else [])]:
                if f in ids and f not in came: came[f] = i; todo.append(f)
    return came


def check(nodes, needs):
    """The whole tree: what the toy can open has its parts judged, and nothing came too late."""
    ids = {n["id"]: n for n in nodes}; bad = [b for n in nodes for b in check_one(n)]; begin = starts()
    bad += [f"{STARTS}: {i} is no record" for i in begin if i not in ids]; begin = [i for i in begin if i in ids]
    seen = reach(ids, needs, begin); bad += check_needs(ids, needs, seen); bad += [b for n in nodes for b in check_only(n, needs)]
    for i, by in seen.items():
        if ids[i].get("parts") is None and not closed(ids[i]): bad.append(f"{ids[i]['at']}: {i} can be opened" + (f" from {by}" if by else "") + ", and nobody has judged its parts; give it a 'p|' line")
    for n in nodes:
        if n.get("parts") is None: continue
        for l in parts(n):
            e = ids.get(l["f"])
            if e and e["y"] > n["y"]: bad.append(f"{l['at']}: {n['id']} ({n['y']}) cannot have used {l['f']} ({e['y']}) first: it is younger; name the way that was there, and let the younger one stand in tree/needs.txt")
    return bad


def only(n, part):
    o = next((o for o in n.get("only", []) if o["part"] == part), None)
    return {} if not o else dict(onlyIf=dict(part=o["of"], **(dict(ways=o["ways"]) if o["ways"] else {}), why=o["w"]))


def use(n, part):
    return next((dict(use=u["problem"]) for u in n.get("use", []) if u["part"] == part), {})


def complete(ids, needs):
    """The things that can be opened by themselves: two parts or more, and everything under them, by parts and ways, is judged."""
    J = [i for i in ids if ids[i].get("parts") is not None or closed(ids[i])]; down = {}
    for i in J: down[i] = [] if closed(ids[i]) else [f for l in parts(ids[i]) for f in [l["f"], *(g["f"] for g in needs.get(l["need"], {}).get("gives", []))] if f in ids]
    ok = set(J)
    while drop := {i for i in ok if any(f not in ok for f in down[i])}: ok -= drop
    return {i for i in ok if not closed(ids[i]) and len(parts(ids[i])) > 1}


def write(nodes, needs, all_=True):
    """explore.json: {starts, things, needs}. Every judged thing is in it, and what hangs under it (all_: the word "all" of the command says the same).
    A thing: title, year, yearText, line, parts [{need, thing, why, onlyIf?, use?}], for [the problems that it answers]. use: the problem that the part answers in here, when it is not its first one. onlyIf: {part, ways?, why}: the part is there
    only while that other part of the same thing is there, and (with ways) is given by one of these.
    canStart: true when everything under it is judged, so that it can be opened by itself; starts are the few that people know best.
    With fewer than two parts, kind: "raw" (straight from nature), "from" (made from one thing: from {thing or null, name, how}; with thing null, the one part is what the work needs, such as fire), "open" (missing: what is not proven yet), "idea" (a thought, a rule or a fact found out).
    notJudged: nobody has looked for its parts yet. closed: the way down ends here.
    A need: label, line, ways [{thing, name?, why, year}], problem: true when people had it and nothing is made of it."""
    above = problems(needs); ids = {n["id"]: n for n in nodes}; T, D = {}, {}; can = complete(ids, needs)
    seen = set(reach(ids, needs, starts()))
    for i in [i for i in ids if ids[i].get("parts") is not None and not closed(ids[i])]:
        seen |= {i} | {f for l in parts(ids[i]) for f in [l["f"], *(g["f"] for g in needs.get(l["need"], {}).get("gives", []))] if f in ids}
        seen |= {g["f"] for p in above.get(i, []) for g in needs[p]["gives"] if g["f"] in ids}
    for i in sorted(seen, key=lambda i: (ids[i]["y"], i)):
        n = ids[i]; shut = closed(n)
        T[i] = dict(title=n["name"], year=n["y"], yearText=n["when"], line=n["what"],
                    parts=[] if shut else [dict(need=l["need"] or None, thing=l["f"], why=l["w"], **only(n, l["need"] or l["f"]), **({} if l["need"] else use(n, l["f"]))) for l in parts(n)] if n.get("parts") is not None else [])
        if above.get(i): T[i]["for"] = above[i]
        if i in can: T[i]["canStart"] = True
        if shut: T[i]["closed"] = True
        elif n.get("parts") is None: T[i]["notJudged"] = True
        else:
            _, sort, stuff = kind(n)
            if sort: T[i]["kind"] = sort
            if sort == "from": T[i]["from"] = dict(thing=None if stuff else parts(n)[0]["f"], name=stuff or ids[parts(n)[0]["f"]]["name"], how=n["partsnote"]["w"])
            if sort == "open": T[i]["missing"] = n["partsnote"]["w"]
    for i in dict.fromkeys([p["need"] for t in T.values() for p in t["parts"] if p["need"]] + [p for t in T.values() for p in t.get("for", [])]):
        D[i] = dict(label=needs[i]["name"], line=needs[i]["what"], ways=[dict(thing=g["f"], **(dict(name=g["name"]) if g.get("name") else {}), why=g["w"], year=ids[g["f"]]["y"]) for g in ways(needs[i], ids)])
        if needs[i].get("problem"): D[i]["problem"] = True
    return dict(starts=starts(), things=T, needs=D)


def main(nodes, needs, where, all_=False):
    out = write(nodes, needs, all_); T, D = out["things"], out["needs"]
    if where == "aside":      # the links that are no parts: none is lost
        for n in nodes:
            if n.get("parts") is None: continue
            for l in n["needs"]:
                if l["aside"]: print("\t".join((n["id"], l["aside"], l["f"], l["w"])))
        return
    open(where, "w").write(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print(f"{len(out['starts'])} starts; {len(T)} things, {sum(len(t['parts']) for t in T.values())} parts, {len(D)} needs with {sum(len(d['ways']) for d in D.values())} ways, {sum(1 for d in D.values() if d.get('problem'))} of them problems that {sum(1 for t in T.values() if t.get('for'))} things answer; {sum(1 for t in T.values() if t.get('canStart'))} can be opened by themselves; {', '.join(str(sum(1 for t in T.values() if t.get('kind') == k)) + ' ' + k for k in KINDS)}, {sum(1 for t in T.values() if t.get('notJudged'))} not judged, {sum(1 for t in T.values() if t.get('closed'))} closed")
