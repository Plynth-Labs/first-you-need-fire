#!/usr/bin/env python3
"""How a sentence says each thing: "a kiln", "blown glass", "the Suez Canal", "Python". Out of the record's name by rule, or by hand in tree/says.txt.

  says.py            how many go by rule and how many by hand
  says.py ID ...     how a sentence says these

The rule: American spelling (the word list in american.py); a small first letter, unless the records themselves write the word large in the middle of a sentence; then a, an, the or
nothing. What the rule gets wrong stands in tree/says.txt, one line for each record: id | words. A correction is one line there."""
import collections, re, sys
import build as B
import american as A

FILE = B.TREE / "says.txt"
MASS = set("""acid advertising ale algebra alumina aluminium aluminum asphalt bark baseball basketball beef beer bingo brandy brass bread brick bronze butter celluloid cement ceramic charcoal
cheese chess china chocolate chrome cider cinema clay cloth coal cobol coffee cola color colour concrete copper copyleft copyright cotton country cricket crystal damask data
detergent dough duralumin e-mail electricity email encryption energy ether faience felt fiber fibre film fire flint flour foam food football fortran furniture gasoline glass glue
gold golf grammar gutta-percha hangul hardware heat honey ice indigo ink insurance iron karaoke kevlar lacquer lacrosse land lead leather lighting lime limelight linen linoleum
logic longitude mail margarine mead meat memory metal milk millet money mud music news nylon oil ore oxygen paint paper pasta perspective pewter plaster plastic platinum
plywood polo polycarbonate polyethylene polystyrene polythene polyurethane pong porcelain porridge pottery powder power print radar radio ram rayon resin rice rock rope rubber
rugby rum salt sand scenery science search sheet shorthand silicon silicone silk silver sleep smoke soap soda software solder sound space speech sponge steam steel stone storage
stucco stuff sugar surface sushi tar tarmac tea teflon tennis terracotta text thread tile timber time timekeeping tinplate tofu traffic type varnish vinegar vinyl viscose wampum
water watercolor watercolour weather wheat whisky wine wire wood wool work writing yarn yeast zero zinc""".split())      # no a and no an
PLURAL, SING = set("cattle children dice feet geese men mice people police scissors sheep teeth women".split()), set("bearing building ceiling crossing drawing duckling herring king meeting painting ring spring string thing warning wing".split())      # plurals without s; words in -ing that are things
# the word that counts for a or an stands before the first of these
CUT = re.compile(r",? (?:of|for|from|in|on|with|without|that|to|as|by|at|made|and|under|inside|between|over|through|you|which|who|into|against|before|after|than|like|cut|worn|sold|seen|sent|built|kept|driven|out|around|across|along|up|down|or|is|when|where|while|nobody|everyone|everybody|anyone|printed|worked|shipped|mixed|straight|lit|held|drawn|written|stored|given|joined|beaten|poured|turned|painted|grown|dug|laid|mended|told|fed|wrapped|filled|woven|moved|run|tied|stuck|locked|cooked|dried|boiled|paid|sorted|stacked|pressed|warmed|cooled|raised|hung|he|she|they|we|I|not|can|has|have|had|was|were|are|people|it|its|this|instead|behind|near|above|below|per|via|about|so|but|because|if)\b.*|[,(:].*")


def small(name, corp):
    a = re.split(r"[ ,]", name)[0]
    if re.search(r"[A-Z].*[A-Z]|\d", a): return name
    s = a[0].lower() + a[1:]
    return name if corp[a] > corp[s] else s + name[len(a):]


def by_rule(name, corp):
    """The words for a name when nobody chose others."""
    t = A.american(small(name, corp), names=False); a = re.split(r"[ ,]", t)[0]
    if re.match(r"(?i)(the|a|an|how|what|when|why|who|where|one|two|three|four|five|six|seven|eight|ten|every|no|my|your|its|many|more|some|asking|knowing)\b", t): return t
    h = CUT.sub("", t).split(); h = h[-1] if h else a; l = h.lower()
    bare = l in MASS or bool(re.search(r"[^su]s$", l)) or l.endswith("ing") and l not in SING      # paper, coins, printing
    if t[0].isupper() or re.search(r"[A-Z].*[A-Z]|\d", a):      # a name: alone it needs nothing; before a common word it needs "the"
        return t if h == a or h[0].isupper() or re.search(r"\d", h) or bare else ("a " if re.search(r"\w+(?:an|ese|ish|ch)$", a) else "the ") + t
    if a.endswith("ing") and a not in SING or bare or l in PLURAL or h == a and l.endswith("ed"): return t
    vowel = re.match(r"[aeio]|u(?!ni|se|k|ti)|hour|honest|heir|x-|x$", a.lower()) and not re.match(r"one|eu|ewe", a.lower())
    return ("an " if vowel else "a ") + t


def corpus(nodes):
    """Every word that the records write in the middle of a sentence, as they write it."""
    t = [" ".join([n["what"], *(x["t"] for x in n["story"] + n["doubt"]), *(l["w"] for l in n["needs"])]) for n in nodes]
    return collections.Counter(w for x in t for w in re.findall(r"(?<=[a-z,;] )[\w'’.-]+", x))


def hand():
    out = {}
    if not FILE.exists(): return out
    for no, l in enumerate(FILE.read_text().splitlines(), 1):
        if not l.strip() or l[0] == "#": continue
        i, _, t = (x.strip() for x in l.partition("|"))
        if not i or not t or i in out or re.search(r"[<>|]|\.$|\s\s", t): raise SystemExit(f"says.txt:{no}: a line is id | words, once for each record, with no stop at the end")
        out[i] = t
    return out


def forms(nodes):
    """{id: words}. Stops when tree/says.txt names a record that is not there."""
    H, corp = hand(), corpus(nodes)
    if (x := sorted(set(H) - {n["id"] for n in nodes})): raise SystemExit(f"says.txt: no record {', '.join(x)}")
    return {n["id"]: H.get(n["id"]) or by_rule(n["name"], corp) for n in nodes}


def packed(nodes):
    """The same, small: 0 the name itself, 1 with a small first letter, 2, 3 and 4 the same after a, an and the; else the words."""
    F, out = forms(nodes), []
    for n in nodes:
        low = n["name"][0].lower() + n["name"][1:]; ways = [n["name"], low, "a " + low, "an " + low, "the " + low]
        out.append(ways.index(F[n["id"]]) if F[n["id"]] in ways else F[n["id"]])
    return out


STEM = lambda w: re.sub(r"(?:ing|ed|er|es|s|e)$", "", w)
STOP = set("that with from into made what when each more than only same like your them their does have without over under which first".split())
stems = lambda t: {STEM(w) for w in re.findall(r"[^\W\d_]{4,}", t.lower()) if w not in STOP}


def said(way, F):
    """The steps of a way that the sentence names: "blown glass, which needed glass, which needed a kiln" loses the bare second glass. What needed blown glass needed glass too, so it stays true.
    The page does the same (said_ in page.html)."""
    out = []
    for k, i in enumerate(way):
        if out and k < len(way) - 1 and stems(F[i]) and stems(F[i]) <= stems(F[out[-1]]): continue
        out.append(i)
    if len(out) > 2 and F[out[-1]] in F[out[-2]].split(" "): del out[-2]      # "making fire at will, which needed fire"
    return out


if __name__ == "__main__":
    nodes = B.read(); F = forms(nodes)
    if sys.argv[1:]: print("\n".join(f"{i}: {F.get(i, 'no such record')}" for i in sys.argv[1:]))
    else: print(f"{len(F)} things: {len(F) - len(hand())} by rule, {len(hand())} by hand in tree/says.txt")
