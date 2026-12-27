#!/usr/bin/env python3
"""The 30 sets of short rounds: which is older, how far apart, which was never built. Which records by hand (sets.yaml), words and proof from the tree.

  sets.py [--no-quotes]    check sets.yaml, then write site/first/sets.js and tools/first/READ-SETS.md; --no-quotes leaves the sources closed

A name and a fact come from days.yaml when the record is also a card there, else from the tree. So no fact here is new; NAMES and SHORT only
make a name, a place or a date fit on a stamp."""
import json, re, sys
from pathlib import Path
import yaml
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "tree")]
import build as B
import days as T
import missed as M
import sources as S

OUT = B.ROOT / "site/first/sets.js"
TOP = 300        # the most years the stamps can be pulled apart
NAMES = {"match": "Match that you strike", "light-bulb": "Edison's light bulb", "car": "Benz's motor car", "telephone": "Bell's telephone", "electric-train": "Electric train fed through the rails", "snowboard": "The Snurfer, two skis made into one board", "rubber-band": "Patent for the rubber band",
         "safety-pin": "Walter Hunt's safety pin", "photocopier": "First copy made with dry powder", "tide-mill": "Tide mill on a monks' island", "number-plate": "Number plate for cars", "soft-music-program": "Max Mathews's music program", "steamboat": "Fulton's steamboat",
         "difference-engine": "Babbage's calculating engine", "sun-power-plant": "Sun power plant by the Nile", "toaster": "General Electric's toaster", "laptop": "Computers small enough for a lap", "dishwasher": "Josephine Cochrane's dishwasher", "missed-picture-puzzle": "Painted picture sawn into a puzzle", "speed-of-light": "Knowing that light takes time", "modern-olympics": "The Olympic Games, again", "soft-touch-screen": "Touch screen", "voyager": "The two Voyager space probes",
         "opera-house": "Opera for anyone with a ticket", "soft-music-streaming": "Spotify", "steel-coaster": "Roller coaster on steel tubes", "photo-finish": "Photo finish camera", "gas-lighter": "Lighter that burns hydrogen",
         "cola": "Cola", "roman-reaper": "Harvester pushed by an animal", "su-song-clock": "Clock tower with moving figures", "folding-umbrella": "Umbrella that folds", "drum-machine": "Drum machine with a computer chip", "missed-early-telescope": "Telescope from two lenses", "missed-mexican-barrow": "Wheelbarrow",
         "missed-wire-clip": "Paper clip", "missed-running-bicycle": "Running machine on two wheels", "missed-nasca-balloon": "Balloon that lifts a person", "missed-carry-wheels": "Adding machine made of wheels", "missed-mirror-depth": "Picture that stands out in space"}
# where and when on a stamp, when the tree says more than fits: (place, date)
SHORT = {"arena-awning": ("Rome", "from the 80s AD"), "central-asia-wood-envelope": ("Niya, China", None), "roman-reaper": ("Gaul, now Belgium and France", None), "south-pointing-cart": ("China", None),  "stone-build-nemi-bearing": ("Near Rome", None), "rustless-pillar": ("India", None), "more-oceania-north-nan-madol": ("Micronesia", "great tomb about 1180 to 1200"), "more-oceania-north-cliff-house": ("Mesa Verde, Colorado", None), "east-asia-boat-middle-bridge": ("Chaozhou, China", "by 1206"), "east-asia-turning-stage": (None, "1759"),
         "knobbed-dodecahedron": ("Roman provinces north of Italy", None), "toy-wheels": ("Mexico", "about AD 550 to 800"), "central-asia-butter-flowers": ("Lhasa, Tibet", None),
         "americas-snow-goggles": ("Alaska and Canada", "about AD 800 to 1200"), "middle-east-ice-basin": ("Persia", "about 400 BC, it is said"), "starting-gate": ("Greece", "by the 300s BC"), "hypocaust": ("Italy", "by about 80 BC"),
         "africa-lalibela": ("Ethiopia", "finished in the 1200s"), "latin-america-pole-flyers": ("Mexico", "written down by 1576"), "central-asia-iron-bridge": ("Near Lhasa, Tibet", None), "americas-grass-bridge": ("Peru", None),
         "south-asia-wind-furnace": ("Sri Lanka", "about AD 600 to 1050"), "middle-east-round-boat": ("Iraq", None), "east-asia-season-clock": ("Japan", "1600s"), "south-asia-seamless-globe": ("Mughal India", None),
         "folding-stool": ("Egypt", "2000 to 1700 BC"), "dominoes": ("China", "by 1189"),  "east-asia-magic-mirror": (None, "about 100 BC"), "machine-book": (None, None),
         "missed-greek-submarine": ("Near Athens", None), "missed-sail-cart": ("The Dutch coast", None), "missed-nasca-balloon": ("Peru", None), "missed-loose-letters": ("Constantinople", None), "toilet-paper": (None, "the 500s"),  "central-asia-silver-tree": (None, None), "tuning-tablet": (None, None), "khipu": ("Peru", None), "east-asia-spinning-type-table": ("China", None), "su-song-clock": (None, None)}

# From the second reading (25 December 2026): a fact said more carefully than in the tree or on the day's card, and what it stands on when that is another quote.
FACTS = {"laptop": ("One of the first could fold shut. Another ran on a battery.", [("w:Laptop", "The first laptops using the flip form factor appeared in the early 1980s. ... GRiD Compass 1101, released in 1982"), ("w:Epson HX-20", "rechargeable nickel-cadmium batteries")]),
         "car": ("A small engine drives a carriage on three wheels.", None), "fax": ("A clockmaker patented a way to send a page down a telegraph wire.", None),
         "crash-dummy": ("It was made to test ejection seats in aircraft. One for cars came in 1968.", [("aps-dummy", "to test aircraft ejection seats, aviation helmets, and pilot safety harnesses"), ("aps-dummy", "In 1968 he produced the V.I.P., designed for automotive testing.")]),
         "super-glue": ("Its finders had once thrown it out, because it stuck to everything.", [("w:Cyanoacrylate", "stumbled upon a formulation that stuck to everything with which it came in contact"), ("w:Cyanoacrylate", "The team quickly rejected the substance")]),
         "steel-coaster": ("Tracks of steel tube make the ride smoother and quieter.", [("coney-screams", "the Matterhorn's tracks were made of steel, which made the ride smoother and quieter"), ("w:Roller coaster", "the first permanent roller coaster to use a tubular steel track")]),
         "more-oceania-north-cliff-house": ("A whole stone village stands inside a hollow in a cliff.", None), "more-oceania-north-nan-madol": ("Nearly a hundred small islands stand on a reef, built by hand with walls of stone logs.", None),
         "east-asia-breathing-library": ("Windows of different sizes lead the wind through the hall, so 80,000 wooden printing blocks stay dry.", None),
         "missed-cipher-disc": ("Two discs with the alphabet round the edge turn on one pin. Turn one a little, and the secret alphabet changes.", None),
         "missed-finger-dots": ("A blunt point presses dots into parchment from behind. A finger reads the letters.", None),
         "missed-wire-clip": ("A short piece of iron wire is bent so that it grips a few sheets together without a hole.", None), "sun-power-plant": ("Five long mirrored troughs follow the sun, boil water and pump the Nile onto cotton fields.", None),
         "south-pointing-cart": ("A wooden figure on a two-wheeled cart keeps its arm to the south however the cart turns. It is said to have had gears and no magnet.", None),
         "more-southeast-asia-water-puppets": ("Wooden figures seem to move on the water of a pool. Today people hidden behind a screen move them with poles under the water.", None),
         "khipu": ("People keep numbers in knots on hanging strings.", None), "ship-mill": ("Two boats are moored in the river with a water wheel between them, and they grind the city's grain.", None),
         "roman-reaper": ("An animal pushes a box on wheels, and teeth on its front edge tear off the ears of grain.", None)}
YEARS = {"match": (1827, [("stockton-walker", "By 1827 John Walker was selling these")])}      # on sale in 1827; the tree has the first trials
REAL = {"missed-carry-wheels": "drawn in Germany in 1623, working by 1645", "missed-hill-glider": "1891, the first glides made again and again"}
MISS = {"missed-pendulum-clock": "The thought that a hanging weight keeps almost the same time for every small swing."}
# the end of a round tells the first line of a record's story. Two records got a new first line for the guided trips; the round keeps the line that was read and played
LINE = {"su-song-clock": "It was twelve meters high", "east-asia-striking-water-clock": "Jang Yeong-sil, who built it"}
STORY = {"americas-tikal-filter": "The crystals probably came from about 30 kilometers away, from a place known for its clean water."}


def main(a):
    quotes, hand = "--no-quotes" not in a, {c["id"]: c for d in yaml.safe_load((HERE / "days.yaml").read_text()) for c in d["cards"]}
    tree, bad = T.records(), []; never = {n["id"]: n for n in M.read(bad)}
    sets, out, facts = yaml.safe_load((HERE / "sets.yaml").read_text()), [], {}
    order = [{c["id"] for c in d["cards"]} for d in yaml.safe_load((HERE / "days.yaml").read_text())]
    if len(sets) != 30: bad.append(f"{len(sets)} sets, not 30")

    def src(cs, field): return list({(y := T.shown(r, field))["url"]: dict(src=y["src"], url=y["url"]) for r, _ in cs}.values())
    at_year = lambda i: YEARS[i][0] if i in YEARS else tree[i]["y"]
    def note(i, what, text, cs, field): facts.setdefault(i, []).append((what, text, cs, field))

    def thing(i):
        """One stamp of the rounds about years."""
        n, h = tree[i], hand.get(i); y = at_year(i)
        if i not in YEARS and str(abs(y)) not in n["when"]: bad.append(f"{i}: the year {y} is not in the tree's words: {n['when']}")
        if n["field"] in T.BANNED_FIELDS: bad.append(f"{i}: a subject we leave out")
        fact, fc = (h["fact"], [x for w in str(h["from"]).split(",") for x in T.proof(n, w.strip())]) if h else (n["what"], T.proof(n, "what")); dc = YEARS[i][1] if i in YEARS else [(d[0], d[1]) for d in n["dates"]]
        if i in FACTS: fact, fc = FACTS[i][0], FACTS[i][1] or fc
        if i not in facts:
            note(i, "year", f"{NAMES.get(i, h['name'] if h else n['name'])}: {y}", dc, n["field"]); note(i, "fact", fact, fc, n["field"])
            for d in n["doubt"]: note(i, "the tree's doubt", d["t"], [], n["field"])
        return dict(id=i, name=NAMES.get(i, h["name"] if h else n["name"]), y=y, fact=fact, src=src(dc[:1] + fc, n["field"]))

    def real(i):
        n = tree[i]; p, w = SHORT.get(i, (None, None)); s = dict(next((x for x in n["story"] if x["t"].startswith(LINE.get(i, ""))), None) or sys.exit(f"{i}: no story line begins with {LINE[i]!r}")); s["t"] = STORY.get(i, s["t"]); what = FACTS[i][0] if i in FACTS else n["what"]
        if n["field"] in T.BANNED_FIELDS: bad.append(f"{i}: a subject we leave out")
        r = dict(id=i, name=NAMES.get(i, n["name"]), where=p or n["where"], when=w or n["when"], what=what, story=s["t"], src=src(T.proof(n, "what") + [(c[0], c[1]) for c in s["c"]], n["field"]))
        if i not in facts:
            note(i, "place and date", f"{r['where']}, {r['when']}", [(d[0], d[1]) for d in n["dates"]], n["field"]); note(i, "fact", what, T.proof(n, "what"), n["field"]); note(i, "story", s["t"], [(c[0], c[1]) for c in s["c"]], n["field"])
            for d in n["doubt"]: note(i, "the tree's doubt", d["t"], [], n["field"])
        return r

    def fake(i):
        n = never[i]; p, w = SHORT.get(i, (None, None)); r = n["real"]; f = tree.get(r["f"])
        x = dict(id=i, name=NAMES.get(i, n["name"]), where=p or n["where"], when=w or n["when"], what=FACTS[i][0] if i in FACTS else n["what"], miss=MISS.get(i) or " ".join(n["miss"]), real=dict(when=REAL.get(i, r["when"]), where=r["where"]), src=src([(c[0], c[1]) for c in r["c"]], "missed"), never=1)
        note(i, "how it would work", x["what"], [(c[0], c[1]) for c in n["whatc"]], "missed"); note(i, "the real one", f"{f['name'] if f else 'not in the tree'}: {x['real']['when']}, {r['where']}", [(c[0], c[1]) for c in r["c"]], "missed")
        for d in n["doubt"]: note(i, "the tree's doubt", d["t"], [], "missed")
        return x

    seen = set()
    for k, d in enumerate(sets):
        say = lambda m: bad.append(f"set {k + 1}: {m}")
        two = [*d["older"], d["apart"]]; ids = [i for p in two for i in p]
        if len(set(ids)) != 8: say("a thing comes twice")
        if k < 28 and set(ids) & order[k]: say(f"gives away the order of the day: {set(ids) & order[k]}")
        for x, y in two:
            if at_year(x) >= at_year(y): say(f"{x} is not older than {y}")
        gap = lambda p: at_year(p[1]) - at_year(p[0])
        if int(re.search(r"\d+", d["tell"])[0]) != gap(d["older"][0]): say(f"the line at the end does not say {gap(d['older'][0])}")
        if not 0 < gap(d["apart"]) <= TOP: say("too far apart to pull")
        *r, m = d["never"]
        if m not in never or any(i not in tree for i in r) or seen & set(d["never"]): say("never: two real ones and one from Never built, each once"); continue
        if never[m]["real"]["f"] in ids or (k < 28 and never[m]["real"]["f"] in order[k]): say(f"never: the real {m} stands in the same day")
        seen |= set(d["never"]); three = [real(r[0]), real(r[1]), fake(m)]
        out.append(dict(older=[[thing(i) for i in (p if T.hashlib.sha1(f"{k}{p}".encode()).digest()[0] % 2 else p[::-1])] for p in d["older"]], tell=d["tell"], apart=[thing(i) for i in d["apart"]],
                        never=sorted(three, key=lambda x: T.hashlib.sha1(f"{k}{x['id']}".encode()).hexdigest())))
    if quotes:
        for i, l in facts.items():
            for what, _, cs, field in l:
                for ref, q in cs:
                    ok, why = seen_on_page(ref, q, field)
                    if not ok: bad.append(f"{i}: {what}: quote not on its page: {ref}: {q[:70]} ({why})")
    if bad: raise SystemExit("\n".join(bad))
    OUT.write_text("// Written by tools/first/sets.py from tools/first/sets.yaml and the tree. Do not edit by hand.\n// Set 1 is Monday 21 December 2026. After 30 days the sets come round again.\n"
                   f"export const START = '2026-12-21', TOP = {TOP};\nexport const SETS = [\n" + ",\n".join(json.dumps(d, ensure_ascii=False) for d in out) + "\n];\n")
    L = ["# The facts of the 30 sets of short rounds, and what each stands on", "", "Written by tools/first/sets.py. A quote is from the page behind its link."]
    for i in sorted(facts):
        L += ["", f"## {i}"]
        for what, text, cs, field in facts[i]:
            L.append(f"- {what}: **{text}**"); L += [f"  - “{q}” {T.shown(r, field)['url']}" for r, q in cs]
    (HERE / "READ-SETS.md").write_text("\n".join(L) + "\n")
    print(f"the sets hold: {len(out)} sets, {len(facts)} things, {sum(len(x) for x in facts.values())} facts")


def seen_on_page(ref, q, field):
    """Is the quote on the kept copy of its page? Uses the same reading as the tree."""
    try: return S.has(ref, q, field), "not found"
    except Exception as e: return False, str(e)[:80]


if __name__ == "__main__":
    main(sys.argv[1:])
