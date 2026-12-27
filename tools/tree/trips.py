"""The guided trips (tree/trips.yaml): read them, check them against the tree, and pack them for the page.
A trip has one goal, its last stop. Every other stop is there because a later stop NEEDED it, and every arrow is a link of the tree.
So nothing that was needed can look like something that resulted: the check refuses a stop that nothing later needs, and a need left unsaid."""
import re
import yaml
import sources as S

FILE = S.TREE / "trips.yaml"
OUT_FIELDS = {"medicine", "war", "safety-medicine", "chemistry", "lab"}
OUT_WORDS = re.compile(r"\b(medicin|disease|germ\b|germs\b|microb|virus|bacteri|vaccin|drug|surg|poison|toxi|explosi|gunpowder|bomb|cannon|guns?\b|rifle|weapon|missile|torpedo|warhead|nuclear)", re.I)
HALF_W, HALF_H = .45, .29        # half a stop's box, in columns and rows; the page draws with the same measures
COLUMNS = 4


def read():
    return yaml.safe_load(FILE.read_text())


def places(t):
    """id: (column, row). The goal lies under all the rest, as wide as the drawing"""
    p = {s["id"]: tuple(s["at"]) for s in t["stops"][:-1]}
    p[t["stops"][-1]["id"]] = (None, max(r for _, r in p.values()) + 1)
    return p


def arrow(a, b):
    """The points of an arrow as the page draws it: out of the foot of one box, into the head of the other. Into the goal it runs straight down"""
    (x0, r0), (x1, r1) = a, b
    if x1 is None: x1 = x0
    y0, y1 = r0 + HALF_H, r1 - HALF_H
    m = (y0 + y1) / 2
    return [((1 - u) ** 3 * x0 + 3 * (1 - u) ** 2 * u * x0 + 3 * (1 - u) * u * u * x1 + u ** 3 * x1,
             (1 - u) ** 3 * y0 + 3 * (1 - u) ** 2 * u * m + 3 * (1 - u) * u * u * m + u ** 3 * y1) for u in (i / 40 for i in range(41))]


def cross(p, q):
    side = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return any(side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0 for a, b in zip(p, p[1:]) for c, d in zip(q, q[1:]))


def drawing(t):
    """What would mislead the eye: an arrow that runs up, through a stop or across another arrow, or two stops on one place"""
    p, bad = places(t), []
    ids = list(p)
    for i, a in enumerate(ids[:-1]):
        if not (0 <= p[a][0] <= COLUMNS - 1 and p[a][1] >= 0): bad.append(f"{a}: is outside the drawing")
        for b in ids[i + 1:-1]:
            if p[a][1] == p[b][1] and abs(p[a][0] - p[b][0]) < 1: bad.append(f"{a} and {b} lie on one another")
    ways = [(n, s["id"]) for s in t["stops"] for n in s.get("needs", []) if n in p]
    lines = {}
    for a, b in ways:
        if p[a][1] >= p[b][1]: bad.append(f"the arrow from {a} to {b} does not run down"); continue
        lines[a, b] = arrow(p[a], p[b])
        for c in ids[:-1]:
            if c not in (a, b) and any(abs(x - p[c][0]) < HALF_W and abs(y - p[c][1]) < HALF_H for x, y in lines[a, b]): bad.append(f"the arrow from {a} to {b} runs through {c}, as if {c} stood between them")
    keys = list(lines)
    for i, k in enumerate(keys):
        for m in keys[i + 1:]:
            if not set(k) & set(m) and cross(lines[k], lines[m]): bad.append(f"the arrows {k[0]} to {k[1]} and {m[0]} to {m[1]} cross")
    return bad


def check(nodes, pics, trips=None):
    """(trips, what is wrong, what to know)"""
    trips, by, bad, say = read() if trips is None else trips, {n["id"]: n for n in nodes}, [], []
    if len({t["id"] for t in trips}) != len(trips): bad.append("two trips have one id")
    for t in trips:
        w, stops = t["id"], t.get("stops") or []
        keys = {"id", "name", "paper", "ask", "lines", "stops", "end"}
        if not re.fullmatch(r"[a-z0-9-]+", w): bad.append(f"{w}: the id goes into an address: small letters, figures and - only")
        if set(t) - {"face"} != keys or not all(t[k] not in (None, "", []) for k in keys) or t["paper"] not in range(10):
            bad.append(f"{w}: needs {', '.join(sorted(keys))} (paper 0 to 9), and nothing else"); continue
        if not 7 <= len(stops) <= 12: bad.append(f"{w}: {len(stops)} stops; a trip has 7 to 12")
        ids, goal, was = [s.get("id") for s in stops], stops[-1].get("id"), len(bad)
        for i in ids:
            if i not in by: bad.append(f"{w}: no record {i}")
            if i in ("start", "end"): bad.append(f"{w}: {i} is the address of a page, not a stop")
        if len(set(ids)) != len(ids): bad.append(f"{w}: a stop comes twice")
        for s in stops[:-1]:
            if set(s) - {"needs"} != {"id", "line", "at", "t"} or s["line"] not in range(1, len(t["lines"]) + 1): bad.append(f"{w}, {s.get('id')}: needs id, line (1 to {len(t['lines'])}), at and t, may have needs, and nothing else")
        if set(stops[-1]) != {"id", "needs", "t"}: bad.append(f"{w}, {goal}: the goal has id, needs and t, and nothing else")
        if len(bad) > was: continue
        if goal not in pics: bad.append(f"{w}: no picture of its goal, {goal}")
        if "face" in t and (t["face"] not in ids or t["face"] not in pics): bad.append(f"{w}: face is a stop of this trip that has a picture, not {t['face']}")
        if "waiting for?" not in t["ask"]: bad.append(f"{w}: the first screen does not ask what the goal was waiting for")
        for k, s in enumerate(stops):
            i, at, n, need = s["id"], f"{w}, stop {k + 1} ({s['id']})", by[s["id"]], s.get("needs", [])
            tree = [l["f"] for l in n["needs"]]
            for x in need:
                if x not in ids[:k]: bad.append(f"{at}: needs {x}, which is not an earlier stop")
                if x not in tree: bad.append(f"{at}: an arrow from {x} that the tree does not have")
            if len(set(need)) != len(need): bad.append(f"{at}: names a need twice")
            for x in tree:
                if x in ids and x not in need: bad.append(f"{at}: the tree says that it needed {x}, a stop of this trip, and the trip does not say so")
            if i != goal and not any(i in q.get("needs", []) for q in stops[k + 1:]): bad.append(f"{at}: no later stop needs it, so it is not a part of what {goal} was waiting for")
            if n["field"] in OUT_FIELDS or OUT_WORDS.search(f"{i} {n['name']} {s['t']}"): bad.append(f"{at}: this subject stays out of the trips")
            if not 40 <= len(s["t"]) <= 280: bad.append(f"{at}: {len(s['t'])} letters; 40 to 280 fit on a phone")
            if i not in pics: say.append(f"{at}: has no picture")
        order = [s["line"] for s in stops[:-1]]
        if order != sorted(order) or set(order) != set(range(1, len(t["lines"]) + 1)): bad.append(f"{w}: walk one line to its end, then the next: {order}")
        # each line must reach the goal by itself, or the trip is only one line
        ends = {stops[ids.index(x)]["line"] for x in stops[-1]["needs"] if x in ids[:-1]}
        if len(t["lines"]) < 2 or len(ends) < 2: bad.append(f"{w}: at least two lines must meet in the goal")
        bad += [f"{w}: {x}" for x in drawing(t)]
        say.append(f"{w}: {len(stops)} stops on {len(t['lines'])} lines, {sum(len(s.get('needs', [])) for s in stops)} arrows, {len(stops[-1]['needs'])} into {goal}")
    return trips, bad, say


def page(trips, at):
    """For the page: [id, name, paper, question, lines, [[place in the tree, words, line or 0, column or -1, row, [stops it needed]]], last words, and the number of the stop whose picture stands on the card, when it is not the goal]"""
    o = []
    for t in trips:
        ids, p = [s["id"] for s in t["stops"]], places(t)
        o.append([t["id"], t["name"], t["paper"], t["ask"], t["lines"],
                  [[at[s["id"]], s["t"], s.get("line", 0), -1 if p[s["id"]][0] is None else p[s["id"]][0], p[s["id"]][1], [ids.index(x) for x in s.get("needs", [])]] for s in t["stops"]], t["end"], *([ids.index(t["face"])] if "face" in t else [])])
    return o
