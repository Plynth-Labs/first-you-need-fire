#!/usr/bin/env python3
"""The four weeks of "Which came first?": themes and words by hand (days.yaml), dates and proof from the tree.

  days.py check   days.yaml against the rules, the tree, and every quote against its opened source
  days.py build   check, then write site/first/days.js and tools/first/READ.md; --no-quotes leaves the sources closed

The rules. A record may be a card when: its date in the tree names one year, and no "about", "by" or "perhaps"; nothing in the record
is marked as disputed; it has a cited need; and it is not about medicine, disease, living things, poison, weapons or war.
What a card "had to wait for" (opens) must be a link of today's tree that says what made it possible ('<|'), never one that says why people wanted it ('~|').
The five cards of a day are at least GAP years apart: 40 on Monday, 10 on Sunday. No card comes twice in the 28 days.
A program cannot see that historians would argue about an order. A person reads each day for that.
"""
import hashlib, json, re, sys
from pathlib import Path
import yaml
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tree"))
import build as B
import sources as S

OUT = B.ROOT / "site/first/days.js"
NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
GAP = [40, 35, 30, 25, 20, 15, 10]
LOOSE = re.compile(r"\b(about|around|by|before|after|perhaps|probably|between|older|early|late|mid|century|centuries|BCE?-|to)\b|\d0s\b", re.I)
BANNED_FIELDS = {"medicine", "war", "body", "food-land"}
BANNED = re.compile(r"medic|disease|hospital|surg|poison|venom|virus|bacteri|weapon|\bwar\b|\bguns?\b|bomb|army|soldier|cannon|missile|slave|\bkill|animal|\bblood|\bdrug", re.I)


def records():
    """The tree for the puzzle: its own records as they were read and played (kept.json, as they were on 24 December 2026), and the tree of today for all others.
    So new records, and new words in old ones, never change a day that people have played or will play. To let the puzzle follow the tree in a record, take it out of kept.json."""
    return {n["id"]: n for n in B.read()} | json.loads((HERE / "kept.json").read_text())


def why_not(n):
    """Why this record may not be a card, or None."""
    years = {int(x) for x in re.findall(r"\d{3,4}", n["when"])}
    if LOOSE.search(n["when"]) or years != {abs(n["y"])}: return f"its date is not one clear year ({n['when']})"
    if n["doubt"]: return "the tree marks something in it as disputed"
    if not any(l["c"] for l in n["needs"]): return "no cited need"
    if n["field"] in BANNED_FIELDS or BANNED.search(" ".join([n["name"], n["what"], *(l["w"] for l in n["needs"])])): return "a subject we leave out"


def proof(n, where):
    """The quotes behind a fact: [(source, quote)]."""
    if where == "what": c = n["whatc"]
    elif where[0] == "s": c = n["story"][int(where[1:]) - 1]["c"]
    elif where[0] == "d": c = [n["dates"][int(where[1:]) - 1]]
    else: c = next(l for l in n["needs"] if l["f"] == where[2:])["c"]
    return [(x[0], x[1]) for x in c]


def shown(ref, field):
    """A source as the page names it."""
    if ref.startswith("w:"): return dict(src="Wikipedia", title=ref[2:], url="https://en.wikipedia.org/wiki/" + ref[2:].replace(" ", "_"))
    s = S.sources(field)[ref]
    return dict(src=s["name"], title=s["title"], url=s["url"])


def plain(when):
    """'Filed in Germany in 1950' is 1950 here. What is not one clear year stays as it is."""
    y = re.findall(r"\d{4}", when)
    return y[0] if len(y) == 1 and not LOOSE.search(when) and "BC" not in when else when


def shuffle(ids, day):
    """The order in which the cards are dealt: always the same, never close to the answer."""
    for k in range(999):
        o = sorted(ids, key=lambda i: hashlib.sha1(f"{day}{k}{i}".encode()).hexdigest())
        if not any(a == b for a, b in zip(o, ids)): return o


def main(a):
    if not a or a[0] not in ("check", "build"): raise SystemExit(__doc__)
    tree, quotes = records(), "--no-quotes" not in a
    today = {n["id"]: {l["f"] for l in n["needs"]} for n in B.read()}        # kept.json froze the words, but not the two kinds of link
    days, bad, out, seen, read = yaml.safe_load((HERE / "days.yaml").read_text()), [], [], set(), []
    if len(days) != 28: bad.append(f"{len(days)} days, not 28")
    for k, d in enumerate(days):
        at, say = f"week {k // 7 + 1}, {NAMES[k % 7]}", lambda m: bad.append(f"{at}: {m}")
        lost = [c["id"] for c in d["cards"] if c["id"] not in tree]
        if lost: say(f"not in the tree: {lost}"); continue
        cards = sorted(d["cards"], key=lambda c: tree[c["id"]]["y"])
        ids = [c["id"] for c in cards]; ys = [tree[i]["y"] for i in ids]
        if d["week"] != k // 7 + 1: say("the week number is wrong")
        if len(ids) != 5 or seen & set(ids): say("five cards, none twice in the 28 days")
        seen |= set(ids); near = min(y - x for x, y in zip(ys, ys[1:]))
        if near < GAP[k % 7]: say(f"two cards are {near} years apart")
        shown_cards = []
        for c in cards:
            n = tree[c["id"]]
            if why_not(n): say(f"{c['id']}: {why_not(n)}")
            if re.search(r"\d{3}", c["name"]): say(f"{c['id']}: the name gives a year away")
            if len(c["fact"]) > 95: say(f"{c['id']}: its fact is {len(c['fact'])} letters, 95 at most")
            fact = [q for w in c["from"].split(",") for q in proof(n, w)]
            for ref, quote in [(r, q) for r, q, _ in n["dates"]] + fact:
                if quotes and not S.has(ref, quote, n["field"]): say(f"{c['id']}: quote not on the page {ref}: {quote[:60]}")
            src = []
            for ref, _ in [n["dates"][0][:2]] + fact:
                s = shown(ref, n["field"])
                if s["url"] not in [x["url"] for x in src]: src.append(s)
            shown_cards.append(dict(id=c["id"], name=c["name"], y=n["y"], fact=c["fact"], src=src[:2]))
            read.append((k, d["title"], c, n, [(r, q) for r, q, _ in n["dates"]], fact))
        o = d["opens"]; n = tree[o["id"]]
        if o["id"] not in ids or not 1 <= len(o["needs"]) <= 2: say("one of the five opens, with one or two needs")
        needs = []
        for x in o["needs"]:
            l = next((l for l in n["needs"] if l["f"] == x["id"]), None)
            if not l: say(f"{x['id']} is no need of {o['id']} in the tree"); continue
            if x["id"] not in today.get(o["id"], ()): say(f"{x['id']} did not make {o['id']} possible: the tree of today says only why people wanted it, or has no link"); continue
            ref, quote, _ = l["c"][x.get("cite", 0)]
            if quotes and not S.has(ref, quote, n["field"]): say(f"{x['id']}: the quote is not on the page")
            needs.append(dict(id=x["id"], name=x["name"], when=plain(tree[x["id"]]["when"]), why=x["why"], quote=quote, **shown(ref, n["field"])))
        if (len(needs) == 1) != ("one thing" in o["lead"]): say("the lead does not say how many things it waited for")
        out.append(dict(title=d["title"], start=shuffle(ids, f"{k}"), opens=o["id"], lead=o["lead"], needs=needs, cards=shown_cards))
    if bad: raise SystemExit("\n".join(bad))
    print(f"the days hold: {len(out)} days, {len(seen)} inventions")
    if a[0] == "build":
        rows = ",\n".join(json.dumps(d, ensure_ascii=False) for d in out)
        OUT.write_text("// Written by tools/first/days.py from tools/first/days.yaml and the tree. Do not edit by hand.\n"
                       "// START is a Monday: the first day of the first week. After 28 days the days come round again.\n"
                       "export const START = '2026-12-21';\nexport const DAYS = [\n" + rows + "\n];\n")
        cell = lambda t: str(t).replace("|", "/")
        L = ["# Where each date and each fact stands", "", "Written by tools/first/days.py. Every quote below was looked for on the kept copy of its page when this was written. How the pages were opened again and read is in docs/SITE.md.", ""]
        for i, (k, title, c, n, dates, fact) in enumerate(read):
            if i % 5 == 0: L += ["", f"## Week {k // 7 + 1}, {NAMES[k % 7]}: {title}", ""]
            L.append(f"- **{n['y']}, {c['name']}.** {c['fact']}")
            for what, qs in (("year", dates), ("fact", fact)):
                for ref, q in qs: L.append(f"  - {what}: “{cell(q)}” {shown(ref, n['field'])['url']}")
        (HERE / "READ.md").write_text("\n".join(L) + "\n")
        print(OUT.relative_to(B.ROOT), "and tools/first/READ.md")


if __name__ == "__main__":
    main(sys.argv[1:])
