#!/usr/bin/env python3
"""American spelling in all our own words: one word list for the records, the check, the front page's words (says.py) and Find.

  american.py          what would change, one line each, and what is left on purpose; writes nothing
  american.py write    change it

Left alone: quotes, titles and names of sources, web addresses, ids, words between double quote marks, and names. A word with a large letter
is a name when it does not start a sentence, or when the next word is large too: the Labour Party, Theatre Royal.
A new British word: one pair in WORDS. A name that the rule does not see: NAMES. Another name for Find: ALSO."""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TREE = ROOT / "tree"
WORDS = dict(x.split("=") for x in """aeroplane=airplane aeroplanes=airplanes ageing=aging aluminium=aluminum anaesthesia=anesthesia anaesthetic=anesthetic anaesthetics=anesthetics
analogue=analog analyse=analyze analysed=analyzed analysing=analyzing armour=armor armoured=armored artefact=artifact artefacts=artifacts behaviour=behavior benefitted=benefited caesarean=cesarean
caesium=cesium calibre=caliber cancelled=canceled cancelling=canceling carburettor=carburetor carburettors=carburetors catalogue=catalog catalogued=cataloged catalogues=catalogs
centimetre=centimeter centimetres=centimeters centre=center centred=centered centres=centers channelled=channeled cheque=check chequebook=checkbook chequebooks=checkbooks cheques=checks
chilli=chili chillies=chilies civilisation=civilization colour=color coloured=colored colourful=colorful colouring=coloring colourless=colorless colours=colors cosy=cozy
councillor=councilor crystallise=crystallize crystallised=crystallized defence=defense defences=defenses dialled=dialed dialling=dialing diarrhoea=diarrhea distil=distill distils=distills
draught=draft draughts=checkers draughtsman=draftsman draughtsmen=draftsmen draughty=drafty enamelled=enameled encyclopaedia=encyclopedia encyclopaedias=encyclopedias endeavour=endeavor enrol=enroll enrols=enrolls
favour=favor favourable=favorable favoured=favored favourite=favorite favourites=favorites favours=favors fertilise=fertilize fertilised=fertilized fertiliser=fertilizer fertilisers=fertilizers
fibre=fiber fibreglass=fiberglass fibres=fibers flavour=flavor flavoured=flavored flavouring=flavoring flavours=flavors foetus=fetus fuelled=fueled fulfil=fulfill fulfils=fulfills
funnelled=funneled galvanised=galvanized gelatine=gelatin glycerine=glycerin gramme=gram grammes=grams grey=gray greyer=grayer greyish=grayish greys=grays haemoglobin=hemoglobin harbour=harbor
harbours=harbors honour=honor honourable=honorable honoured=honored honouring=honoring honours=honors humour=humor instalment=installment instalments=installments jeweller=jeweler
jewellers=jewelers jewellery=jewelry judgement=judgment judgements=judgments kerb=curb kerbs=curbs kilogramme=kilogram kilogrammes=kilograms kilometre=kilometer kilometres=kilometers
labelled=labeled labelling=labeling labour=labor laboured=labored labourer=laborer labourers=laborers learnt=learned leukaemia=leukemia levelled=leveled levelling=leveling licence=license licences=licenses
litre=liter litres=liters lustre=luster magnetise=magnetize magnetised=magnetized manoeuvre=maneuver manoeuvres=maneuvers marvelled=marveled marvellous=marvelous maths=math meagre=meager
mechanise=mechanize mechanised=mechanized metre=meter metres=meters micrometre=micrometer micrometres=micrometers millilitre=milliliter millilitres=milliliters millimetre=millimeter
millimetres=millimeters minimise=minimize modelled=modeled modelling=modeling motorised=motorized mould=mold moulded=molded moulder=molder moulding=molding mouldings=moldings moulds=molds
mouldy=moldy moustache=mustache nanometre=nanometer nanometres=nanometers neighbour=neighbor neighbourhood=neighborhood neighbourhoods=neighborhoods neighbouring=neighboring neighbours=neighbors
nought=zero noughts=zeros odour=odor odours=odors optimise=optimize organisation=organization organisations=organizations organise=organize organised=organized organiser=organizer organisers=organizers
organising=organizing orthopaedic=orthopedic panelled=paneled paralyse=paralyze paralysed=paralyzed parlour=parlor parlours=parlors pasteurise=pasteurize pasteurised=pasteurized pedalled=pedaled pedalling=pedaling
plough=plow ploughed=plowed ploughing=plowing ploughs=plows ploughshare=plowshare polarise=polarize polarised=polarized polythene=polyethylene popularise=popularize popularised=popularized
practise=practice practised=practiced practises=practices practising=practicing pressurise=pressurize pressurised=pressurized programme=program programmes=programs pyjamas=pajamas quarrelled=quarreled
quarrelling=quarreling realise=realize realised=realized realises=realizes recognisable=recognizable recognise=recognize recognised=recognized recognises=recognizes recognising=recognizing rigour=rigor
rumour=rumor rumours=rumors sabre=saber sabres=sabers saltpetre=saltpeter savoury=savory sceptic=skeptic sceptical=skeptical sceptics=skeptics shovelled=shoveled shovelling=shoveling
signalled=signaled signalling=signaling skilful=skillful skilfully=skillfully smoulder=smolder smouldering=smoldering specialise=specialize specialised=specialized spectre=specter spelt=spelled spiralled=spiraled
stabilise=stabilize standardise=standardize standardised=standardized stencilled=stenciled sterilise=sterilize sterilised=sterilized storey=story storeyed=storied storeys=stories sulphate=sulfate sulphates=sulfates
sulphide=sulfide sulphides=sulfides sulphite=sulfite sulphur=sulfur sulphuric=sulfuric sulphurous=sulfurous summarise=summarize swivelled=swiveled swivelling=swiveling symbolise=symbolize synchronise=synchronize
synchronised=synchronized synthesise=synthesize synthesised=synthesized synthesiser=synthesizer synthesisers=synthesizers theatre=theater theatres=theaters totalled=totaled towelling=toweling travelled=traveled
traveller=traveler travellers=travelers travelling=traveling tumour=tumor tumours=tumors tunnelled=tunneled tunnelling=tunneling tyre=tire tyres=tires unravelled=unraveled utilise=utilize valour=valor
vaporise=vaporize vaporised=vaporized vapour=vapor vapours=vapors vigour=vigor visualise=visualize vulcanise=vulcanize vulcanised=vulcanized watercolour=watercolor watercolours=watercolors
whilst=while wilful=willful woollen=woolen woollens=woolens woolly=wooly yoghurt=yogurt yoghurts=yogurts""".split())
del WORDS["woolly"]      # American too
PHRASES = {"noughts and crosses": "tic-tac-toe", "per cent": "percent", "nappy": "diaper", "nappies": "diapers", "dustcart": "garbage truck", "dustcarts": "garbage trucks"}      # more than one word, or another word
ALSO = {"heavy-plough": "heavy plow"}      # another name that people know, when our own words in that record do not have it: for Find only
NAMES = ["called the Aeroplane", "Sabre, an airline", "Sabre is a computer"]        # names that the rule of the large letter does not settle
FORMS = PHRASES | WORDS
FIND = re.compile(r"(?<![\w.@/])(?:" + "|".join(sorted(map(re.escape, FORMS), key=len, reverse=True)) + r")(?![\w@]|\.[a-z])", re.I)
SAID = re.compile(r'"[^"]*"|“[^”]*”')
CODE = ["tools/pages/build.py", "tools/first/sets.py", "tools/pages/tree-extra.js", "tools/tree/page.html", "tools/tree/trips.py", "tools/tree/build.py", "tools/tree/missed.py", "tools/site/build.py", "tools/site/404.html", "site.yaml", "site/first/index.html",
        "site/first/play.js", "site/first/set.js", "site/first/when.js", "site/first/picture.js"]      # words of the pages that stand in programs


def like(new, old):
    return new.upper() if old.isupper() and len(old) > 1 else new[0].upper() + new[1:] if old[0].isupper() else new


def american(text, left=None, names=True, done=None):
    """The text in American spelling. `left` collects what stays, with why, and `done` what changes. names=False: every word, as in a program."""
    said = [m.span() for m in SAID.finditer(text)] if names else []

    def one(m):
        w, a, b = m[0], *m.span()
        if names:
            why = None
            if any(x <= a < y for x, y in said): why = "a quote"
            elif any(n in text[max(0, a - 30):b + 30] and w in n for n in NAMES): why = "a name"
            elif w[0].isupper():
                start = not re.search(r"\w", text[:a]) or re.search(r"[.?!:][\"”’')]*\s+[\"“‘'(]*$", text[:a])
                if not start or re.match(r",?(?:\s+(?:of|and|for|de)?\s*)[A-Z][a-z]", text[b:]): why = "a name"
            if why:
                if left is not None: left.append((why, text[max(0, a - 40):b + 40]))
                return w
        new = like(FORMS[w.lower()], w)
        if done is not None: done.append((w, new, text))
        return new
    return FIND.sub(one, text)


# ---- where our own words stand, file by file. Each function gives the file's text with `f` done to our words and to nothing else

PARTS = {"@": (1, 3, 4, 6), "s": (0,), "?": (0,), "W": (1,), "<": (1,), "~": (1,), "P": (1,), "$": (0,), "C": (1, 2, 3, 6, 7)}
NEVER = {"@": (1, 3, 4, 6), "R": (2, 3), "N": (1,), "V": (1,), "M": (0,), "I": (0,), "A": (0,), "L": (0,), "?": (0,), "G": (0,), "C": (1,)}


def records(text, f, marks=PARTS):
    out = []
    for l in text.split("\n"):
        if l and l[0] in marks and (l[0] == "@" or l[1:2] == "|"):
            k = 1 if l[0] == "@" else 2; p = l[k:].split("|")
            l = l[:k] + "|".join(f(x) if i in marks[l[0]] else x for i, x in enumerate(p))
        out.append(l)
    return "\n".join(out)


def table(text, f):
    """says.txt and pages.txt: id | words, and id | address | name | title. The lines trip, theme, day, leave and leaf hold no words of ours."""
    out = []
    for l in text.split("\n"):
        p = l.split("|"); k = p[0].strip()
        if l[:1] != "#" and len(p) > 1 and k not in ("trip", "theme", "day", "leave", "leaf"):
            n = 2 if k == "say" or len(p) == 4 else 1
            l = "|".join(p[:n] + [f(x) for x in p[n:]])
        out.append(l)
    return "\n".join(out)


IDS = re.compile(r"\b(?:id|needs|pic|face|start|waits|older|apart|never|from|at): *(?:\[[^\n]*\]|[^,}\s]+)|^ *read:.*|^ *#.*| #.*", re.M)
def sheet(text, f):
    """A YAML file: all but ids, notes, and the words that a reader of the sources wrote down (read)."""
    out, at = [], 0
    g = lambda t: re.sub(r'"([^"]*)"|[^"]+', lambda m: m[0] if m[0] == '""' else f'"{f(m[1])}"' if m[1] else f(m[0]), t)      # the marks round a value are YAML's, not a quote
    for m in IDS.finditer(text): out += [g(text[at:m.start()]), m[0]]; at = m.end()
    return "".join(out + [g(text[at:])])


def kept(text, f):
    """The frozen records of the puzzle: the same parts as in the records."""
    d = json.loads(text)
    for n in d.values():
        for k in ("name", "when", "where", "what"): n[k] = f(n[k])
        for x in n["story"] + n["doubt"] + n["prices"] + ([n["wait"]] if n["wait"] else []): x["t"] = f(x["t"])
        for x in n["needs"] + n["inside"] + n.get("wants", []): x["w"] = f(x["w"])
    return d


def field(name):
    """JSON: only the value of this key."""
    r = re.compile(rf'("{name}": )("(?:[^"\\]|\\.)*")')
    return lambda text, f: r.sub(lambda m: m[1] + json.dumps(f(json.loads(m[2])), ensure_ascii=False), text)


def frozen(text, f):
    old, new = json.loads(text), kept(text, f)
    shape = dict(ensure_ascii=False, indent=0)
    tail = text[len(text.rstrip()):]
    if json.dumps(old, **shape) + tail != text: raise SystemExit("kept.json is not written as american.py writes it")
    return json.dumps(new, **shape) + tail


def files():
    for f in sorted(TREE.glob("f-*.txt")): yield f, records
    for f in sorted((TREE / "missed").glob("m-*.txt")): yield f, lambda t, g: records(t, g, NEVER)
    for n in ("says.txt", "pages.txt"): yield TREE / n, table
    for n in ("tree/trips.yaml", "tree/threads.yaml", "tools/first/days.yaml", "tools/first/sets.yaml"): yield ROOT / n, sheet
    yield TREE / "pictures.json", field("alt")
    yield ROOT / "tools/first/art.json", field("what")
    yield ROOT / "tools/first/kept.json", frozen
    for n in CODE: yield ROOT / n, lambda t, g: g(t, code=True)


def go(write=False):
    """([(file, the word, the new word, the text it stands in)], what is left: [(file, why, words round it)])."""
    done, left = [], []
    for f, how in files():
        old, mine, new = f.read_text(), [], []
        text = how(old, lambda t, code=False: american(t, mine, not code, new))
        done += [(str(f.relative_to(ROOT)), *x) for x in new]; left += [(f.name, *x) for x in mine]
        if write and text != old: f.write_text(text)
    return done, left


def wrong():
    """For the check: one line for each of our words that is not American."""
    return [f"{f}: not American: {a}, write {b}: {t.strip()[:90] if len(t) < 2000 else '...'}; run: python3 tools/tree/american.py write" for f, a, b, t in go()[0]]


if __name__ == "__main__":
    write = "write" in sys.argv[1:]; done, left = go(write)
    for f, a, b, t in done: print(f"{f}: {a} > {b}: {t.strip() if len(t) < 2000 else ''}")
    for x in left: print("left on purpose:", *x, sep=" | ")
    print(f"{len(done)} places " + ("changed" if write else "to change") + f", {len(left)} left on purpose")
