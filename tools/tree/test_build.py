#!/usr/bin/env python3
"""Tests of the checker: a false quote fails, an uncited line fails only when strict, a field can be
checked alone, and many processes can share the cache. No network. Run: python3 tools/tree/test_build.py"""
import json, os, subprocess, sys, tempfile, time, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE = ("The loom at Çatalhöyük was found in 1962. Weavers used flax [12] thread there. "
        "The oldest hand tools were made of stone. A later study puts the loom in 1971. " * 3
        + "This page goes on with other words so that it is long enough to count as a real page of text. " * 5)
SRC = 'dig: {name: "A museum", title: "The loom", url: "https://example.org/loom", kind: museum}\n'
STONE = "@stone-tools | Stone tools | -3300000 | Long ago | Kenya | fire | Sharp stones.\n=| dig | oldest hand tools were made of stone\nd| dig | oldest hand tools were made of stone\nt| made\n"
LOOM = """@weaving | Weaving | 1962 | 1962 | Turkey | make | Thread crossed with thread.
=| dig | Weavers used flax thread there.
d| dig | loom at Çatalhöyük was found in 1962
t| made
s| It was found in a dig. | dig | was found in 1962
?| One study gives another year. | dig | found in 1962 | dig | puts the loom in 1971
W| 10 | Nobody had thread. | dig | Weavers used flax
<| stone-tools | The tools came first. | dig | hand tools were made
"""


class Checker(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.tree, self.cache = self.dir / "tree", self.dir / "cache"
        (self.tree / "src").mkdir(parents=True)
        self.cache.mkdir()
        self.env = dict(os.environ, TREE_DIR=str(self.tree), TREE_CACHE=str(self.cache), PYTHONPATH=str(HERE), TREE_WEB_READ="false")
        name = self.py("import sources as S; print(S.path_for('https://example.org/loom'))").stdout.strip()
        Path(name).write_text(json.dumps(dict(title="dig", url="https://example.org/loom", text=PAGE, opened="2026-12-24")))
        for f in ("stone-build", "cloth"):
            (self.tree / "src" / f"{f}.yaml").write_text(SRC)
        (self.tree / "PLAN.txt").write_text("[stone-build]\nhas: stone-tools\n+ hut | Hut | -20000 | Israel\n[cloth]\nhas: weaving\n+ felt | Felt | 1970 | Asia\n")
        self.write(LOOM)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, loom, stone=STONE):
        (self.tree / "f-stone-build.txt").write_text(stone)
        (self.tree / "f-cloth.txt").write_text(loom)

    def py(self, code):
        return subprocess.run([sys.executable, "-c", code], env=self.env, capture_output=True, text=True)

    def check(self, *a):
        p = subprocess.run([sys.executable, str(HERE / "build.py"), "check", *a], env=self.env, capture_output=True, text=True)
        return p.returncode, p.stdout + p.stderr

    def fails(self, words, *a):
        code, out = self.check(*a)
        self.assertEqual(code, 1, out)
        self.assertIn(words, out)

    def test_an_example_stands_in_its_invention_and_has_no_links(self):
        case = "\n@old-loom | The loom of Çatalhöyük | 1962 | 1962 | Turkey | make | One loom.\nE| weaving | the loom of Çatalhöyük\n=| dig | Weavers used flax thread there.\nd| dig | loom at Çatalhöyük was found in 1962\nt| made\n"
        self.write(LOOM + case)
        code, out = self.check("--strict"); self.assertEqual(code, 0, out); self.assertIn("2 inventions", out)
        moved = self.py("import build as B; print(B.moved(B.read()))").stdout; self.assertIn("{'old-loom': 'weaving'}", moved)
        self.write(LOOM + case + "<| stone-tools | The tools came first. | dig | hand tools were made\n"); self.fails("carries no '<|' line", "--strict")
        self.write(LOOM + case.replace("E| weaving", "E| nothing")); self.fails("which is no record", "--strict")
        self.write(LOOM + case.replace("found in 1962", "found in 1066")); self.fails("not on the page")

    def test_a_persons_mail_address_in_a_quote_fails(self):
        for a in ("ann@example.org", "{ann, bob}@example.org"):
            self.write(LOOM.replace("| Weavers used flax\n", f"| Weavers used flax {a}\n"))
            code, out = self.check()
            self.assertEqual(code, 1, out)
            self.assertIn("a mail address in the quote", out)
            self.assertNotIn("example.org", out)

    def passes(self, *a):
        code, out = self.check(*a)
        self.assertEqual(code, 0, out)
        return out

    def test_the_explanation_is_two_to_four_cited_sentences(self):
        one, two = "x| Weaving is a way to make cloth. | dig | Weavers used flax thread there.\n", "x| The loom held the threads. | dig | loom at Çatalhöyük was found\n"
        put = lambda x: self.write(LOOM.replace("d| dig", x + "d| dig", 1))
        put("a| Thread that holds\n" + one + two); self.passes("--strict")
        put(one); self.fails("the explanation is 2 to 4 sentences")
        put(one + "x| The loom held the threads.\n"); self.fails("no source for this explanation", "--strict")
        put(one + two.replace("threads.", "threads. It was big.")); self.fails("an 'x|' line is one sentence", "--strict")
        put(one + two.replace("loom at", "boat at")); self.fails("not on the page")
        put("a| Weaving\n" + one + two); self.fails("'a|' says the name again")

    def test_good_tree_is_strict(self):
        self.passes("--strict")
        self.passes("--strict", "--field", "cloth")

    def test_false_quote_fails_on_every_kind_of_line(self):
        for mark in "=ds?W<":
            lines = LOOM.splitlines()
            i = next(i for i, l in enumerate(lines) if l.startswith(mark + "|"))
            lines[i] = lines[i].rsplit("|", 1)[0] + "| words that are not there"
            self.write("\n".join(lines))
            with self.subTest(mark=mark):
                self.fails(f"f-cloth.txt:{i + 1}: not on the page dig: words that are not there", "--field", "cloth")
                self.fails("not on the page")

    def test_near_misses_fail(self):
        for q in ("found in 1963", "was found in 196", "aving was found in 1962", "puts the loom in 1971 ... found in 1961"):
            self.write(LOOM.replace("loom at Çatalhöyük was found in 1962", q))
            with self.subTest(q=q):
                self.fails("not on the page", "--field", "cloth")

    def test_uncited_fails_only_when_strict(self):
        for a, b in (("=| dig | Weavers used flax thread there.\n", ""), (" | dig | was found in 1962", ""), (" | dig | Weavers used flax\n", "\n"),
                     (" | dig | hand tools were made", ""), (" | dig | found in 1962 | dig | puts the loom in 1971", "")):
            self.assertIn(a, LOOM)
            self.write(LOOM.replace(a, b))
            with self.subTest(line=a):
                self.passes()
                self.fails("no source for this", "--strict")
                self.fails("no source for this", "--strict", "--field", "cloth")

    def test_parts_and_prices(self):
        """A part may be younger or older than the whole; a price line needs years that go up; both need a quote."""
        self.write(LOOM, STONE + "P| weaving | It holds the thread. | dig | hand tools were made\n$| looms found | 1962=1962 1971=1971 | dig | loom in 1971\n")
        self.passes("--strict")
        for line, words in (("P| nothing | It holds. | dig | hand tools were made\n", "is a part of nothing, which is not there"),
                            ("P| weaving | It holds. | dig | words that are not on it\n", "not on the page"),
                            ("P| weaving | It holds.\n", "no source for this part"),
                            ("$| dollars | 1971=3 1962=12 | dig | loom in 1971\n", "the years of $ go up"),
                            ("$| dollars | 1971=3 | dig | loom in 1971\n", "at least 2 points"),
                            ("$| dollars | 1962=12 1971=3\n", "no source for this price")):
            self.write(LOOM, STONE + line)
            self.fails(words, "--strict")

    def test_what_sort_of_thing(self):
        """Every record says found, made or thought, once. One on a closed subject says nothing, and is listed by number."""
        self.passes()
        self.write(LOOM.replace("t| made\n", "")); self.fails("does not say what sort of thing it is")
        self.write(LOOM.replace("t| made\n", "t| idea\n")); self.fails("found, made or thought, not 'idea'")
        self.write(LOOM.replace("t| made\n", "t| made\nt| found\n")); self.fails("stands once")
        (self.tree / "unsorted-kinds.txt").write_text("# by number\n" + self.py("import build as B; print(B.number_of('weaving', ''))").stdout)
        self.write(LOOM); self.fails("carries no 't|' line; take it out")
        self.write(LOOM.replace("t| made\n", "")); self.passes()

    def test_two_sentences_need_two_quotes(self):
        self.write(LOOM.replace("It was found in a dig.", "It was found in a dig. It was red."))
        self.passes()
        self.fails("2 sentences but 1", "--strict")

    def test_quote_length(self):
        self.write(LOOM.replace("Weavers used flax\n", " ".join(PAGE.replace("[12] ", "").split()[:26]) + "\n"))
        self.fails("26 words", "--strict")

    def test_links_to_other_fields(self):
        self.write(LOOM + "<| hut | A roof first. | dig | hand tools were made\n")
        self.assertIn("waits for hut (stone-build)", self.passes("--strict", "--field", "cloth"))
        self.fails("needs hut, which is not there")
        self.write(LOOM + "<| hutt | A roof first. | dig | hand tools were made\n")
        self.fails("in no plan", "--field", "cloth")

    def test_two_kinds_of_link(self):
        """'<|' made it possible, '~|' made people want it. Only the first holds a record up; each refuses the words of the other; both keep to the order of time."""
        felt = LOOM.replace("@weaving | Weaving | 1962 | 1962", "@felt | Felt | 1970 | 1970").replace("loom at Çatalhöyük was found in 1962", "puts the loom in 1971")
        want = "~| felt | People had seen felt and wanted a thinner cloth. | dig | hand tools were made\n"
        both = LOOM.replace("| 1962 | 1962 |", "| 1970 | 1970 |").replace("loom at Çatalhöyük was found in 1962", "puts the loom in 1971")
        self.write(both + want + "\n" + felt + want.replace("felt |", "weaving |", 1))      # a circle of wishes in one year is allowed
        self.passes("--strict")
        self.write(both + want.replace("~|", "<|").replace("wanted", "had") + "\n" + felt + want.replace("~| felt", "<| weaving").replace("wanted", "had"))
        self.fails("circle")
        for a, b, words in (("<| stone-tools", "~| stone-tools", "does not hold a record up"),
                            ("The tools came first.", "People wanted a tool.", "names a wish"),
                            ("The tools came first.", "The tools came first. They cut the wood.", "one plain sentence")):
            self.write(LOOM.replace(a, b))
            with self.subTest(words=words):
                self.fails(words, "--field", "cloth")
        self.write(LOOM + "~| stone-tools | Stone was hard to hold. | dig | hand tools were made\n")
        self.fails("a link is of one kind", "--field", "cloth")
        self.write(both + "\n" + felt + want.replace("~| felt", "~| weaving").replace("wanted", "needed"))
        self.fails("write it as '<|'")
        self.write(LOOM + want + "\n" + felt)
        self.fails("which is later")

    def test_parts_and_ways(self):
        """A thing with 'p|' opens into its parts; a part that names a need opens into the ways to get it."""
        tail = " | dig | hand tools were made"
        felt = lambda p, links: f"\n@felt | Felt | 1970 | 1970 | Asia | make | Wool pressed flat.\n=| dig | Weavers used flax thread there.\nd| dig | puts the loom in 1971\nt| made\np| {p}\n" + "".join(f"<| {l}{tail}\n" for l in links)
        loom = LOOM.replace("<| stone-tools", "p| 1 from | Threads are laid over each other. | dig | hand tools were made\n<| stone-tools")
        stone = STONE + "p| 0 raw\n"
        (self.tree / "PLAN.txt").write_text("[stone-build]\nhas: stone-tools\n[cloth]\nhas: weaving, felt\n")
        (self.tree / "starts.txt").write_text("felt | it is known\n"); (self.tree / "src/needs.yaml").write_text(SRC)
        need = "@ a-thread | a thread | Something long and thin.\n=| dig | Weavers used flax\n+| weaving | It is pulled out of cloth." + tail + "\n+| late | It is new." + tail + "\n"
        late = "\n@late | Late thread | 1971 | 1971 | Asia | make | A new thread.\n=| dig | Weavers used flax thread there.\nd| dig | puts the loom in 1971\nt| made\np| 1 open | what the thread was made of\n<| stone-tools | It is cut." + tail + "\n"
        def put(p="2", links=("a-thread: weaving | The thread.", "stone-tools | The edge."), more=late, l=loom, s=stone, need=need):
            (self.tree / "needs.txt").write_text(need); self.write(l + felt(p, links) + more, s)
        put(); self.passes("--strict")
        out = self.dir / "explore.json"; subprocess.run([sys.executable, str(HERE / "build.py"), "explore", str(out)], env=self.env, check=True, capture_output=True); d = json.loads(out.read_text())
        self.assertEqual(d["things"]["felt"]["parts"], [dict(need="a-thread", thing="weaving", why="The thread."), dict(need=None, thing="stone-tools", why="The edge.")])
        self.assertEqual([(w["thing"], w["year"]) for w in d["needs"]["a-thread"]["ways"]], [("weaving", 1962), ("late", 1971)])
        self.assertTrue(d["things"]["felt"]["canStart"]); self.assertEqual(d["things"]["stone-tools"]["kind"], "raw"); self.assertEqual(d["things"]["late"]["missing"], "what the thread was made of")
        self.assertEqual(d["things"]["weaving"]["from"], dict(thing="stone-tools", name="Stone tools", how="Threads are laid over each other."))
        put(l=LOOM); self.fails("weaving can be opened from felt, and nobody has judged its parts", "--strict")
        put(p="3"); self.fails("'p|' says 3 parts, and 2 of its '<|' lines are parts")
        put(p="1", links=("a-thread: weaving | The thread.", "helped by: stone-tools | The edge.")); self.fails("felt has 1 parts; name at least 2")
        put(p="2 raw"); self.fails("is said to be 'raw' and has 2 parts")
        one = ("stone-tools | The edge.", "helped by: weaving | The thread.")
        put(p="1 raw", links=one); self.fails("straight from nature, and has a part")
        put(p="1 open", links=one); self.fails("the line says what is missing")
        put(p="1 from", links=one); self.fails("the line says how, with a source")
        put(p="0 from | It is pressed. | dig | hand tools were made", links=("helped by: weaving | The thread.",)); self.fails("or the line names it in words")
        put(p="1 idea", links=one); self.fails("a need is shared by three or more")      # no record uses the need a-thread here
        put(p="1 idea", links=one, need=""); self.passes()
        put(links=("a-thread: late | The thread.", "stone-tools | The edge.")); self.fails("cannot have used late (1971) first: it is younger")
        put(links=("a-thread: weaving | The thread.", "a-thread: stone-tools | The edge.")); self.fails("names the part 'a-thread' twice")
        put(p="6", links=[f"{i} | A part." for i in ("weaving", "stone-tools", "a", "b", "c", "d")]); self.fails("felt has 6 parts; 5 at most")
        self.write(loom + felt("2", ["a-thread: weaving | The thread."]).rstrip() + "\n<| stone-tools | The edge.\n" + late, stone); self.fails("the part stone-tools has no source")
        (self.tree / "starts.txt").write_text("nothing\n"); put(); self.fails("starts.txt: nothing is no record", "--strict")

    def test_shared_needs(self):
        """A link may name a shared need. The list says who gives it; an old line, with the id alone, stays valid."""
        tail = " | dig | hand tools were made"; old = "<| stone-tools | The tools came first." + tail
        more = lambda i, link: STONE.replace("@stone-tools | Stone tools", f"@{i} | {i}").replace("-3300000", "-20000") + link + " | It cut the wood." + tail + "\n"
        def put(link="an-edge: stone-tools", need="@ an-edge | a sharp edge | Something that cuts.\n=| dig | hand tools were made\n+| stone-tools | A stone cuts." + tail + "\n!| hut | made it cheap | A splinter cuts." + tail + "\n", others="an-edge: stone-tools"):
            self.write(LOOM.replace(old, f"<| {link} | It cut the wood." + tail), STONE + "\n" + more("hut", "<| stone-tools") + "\n" + more("bone", f"<| {others}") + "\n" + more("stick", f"<| {others}"))
            (self.tree / "needs.txt").write_text(need)
        (self.tree / "src/needs.yaml").write_text(SRC)
        ends = self.tree / "open-ends.txt"
        put(); self.fails("the list says that hut gives a sharp edge, but no record was made with it")
        ends.write_text("hut | nobody has looked yet\n"); put(); self.passes("--strict")
        put("an-edge: hut"); self.fails("hut has a link onward now: take it out of tree/open-ends.txt")
        ends.unlink(); put("an-edge: hut"); self.passes("--strict")
        put("grew out of: stone-tools"); self.fails("2 of the records name it")
        put("a-fire: stone-tools"); self.fails("there is no shared need 'a-fire' in tree/needs.txt; write one that is there (an-edge)")
        put("an-edge: bone"); self.fails("bone is not listed as giving a sharp edge; add '+| bone |")
        put(need="@ an-edge | a sharp edge | Something that cuts.\n=| dig | hand tools were made\n+| stone-tools | A stone cuts." + tail + "\n"); self.fails("only 1 thing gives it, so it is no shared need")
        put(need="@ an-edge | a sharp edge | Something that cuts.\n=| dig | hand tools were made\n!| stone-tools | made it cheap | A stone cuts." + tail + "\n+| hut | A splinter cuts." + tail + "\n"); self.fails("is the first that gave it")
        put(need="@ an-edge | a sharp edge | Something that cuts.\n+| stone-tools | A stone cuts." + tail + "\n+| hut | A splinter cuts." + tail + "\n"); self.fails("no source for this")

    def test_one_home(self):
        self.write(LOOM + LOOM.replace("@weaving", "@hut"))
        self.fails("planned for stone-build", "--field", "cloth")
        self.write(LOOM + STONE)
        self.fails("already lives in f-stone-build.txt", "--field", "cloth")
        self.fails("stone-tools is there twice")

    def test_order_lane_and_kind(self):
        self.write(LOOM.replace("| 1962 | 1962 |", "| -4000000 | Long ago |"))
        self.fails("which is later", "--field", "cloth")
        self.write(LOOM.replace("| make |", "| line |"))
        self.fails("unknown lane 'line'", "--field", "cloth")
        self.write(LOOM)
        (self.tree / "src/cloth.yaml").write_text(SRC.replace(", kind: museum", ""))
        self.passes("--field", "cloth")
        self.fails("needs kind", "--strict", "--field", "cloth")

    def test_parts(self):
        part = "P| hut | It holds the roof up. | dig | hand tools were made\n"
        self.write(LOOM + part.replace("hut", "stone-tools"))
        self.passes("--strict")
        self.write(LOOM, STONE + part.replace("hut", "weaving"))    # the whole may be younger than the part
        self.passes("--strict")
        self.write(LOOM + part)
        self.assertIn("is a part of hut (stone-build)", self.passes("--strict", "--field", "cloth"))
        self.fails("is a part of hut, which is not there")
        for a, b, words in (("hut", "hutt", "is a part of hutt"), ("hut", "weaving", "a part of itself"), ("hand tools were made", "no such words", "not on the page"),
                            (" | dig | hand tools were made", "", "no source for this part")):
            self.write(LOOM + part.replace(a, b))
            with self.subTest(words=words):
                self.fails(words, "--strict", "--field", "cloth")

    def test_figures(self):
        good = "$| looms found | 1962=12 1971=1200 | dig | found in 1962\n"
        page = next(self.cache.glob("*.json"))
        d = json.loads(page.read_text())
        page.write_text(json.dumps(dict(d, text=d["text"] + " There were 12 looms, later 1,200 looms, at $.07 each.")))
        self.write(LOOM + good)
        self.assertIn("only 2 figures", self.passes("--strict", "--field", "cloth"))
        self.write(LOOM + good.replace("1971=1200", "1971=0.07"))
        self.passes("--strict", "--field", "cloth")
        for a, b, words in (("=1200", "=120", "is on none of the cited pages"), ("=12 ", "=2 ", "is on none of the cited pages"), ("=1200", "=1,200", "is not year=value"),
                            (" 1971=1200", "", "at least 2 points"), ("1971=", "1950=", "the years of $ go up"), ("1971=", "2999=", "after today"),
                            ("found in 1962", "found in 1961", "not on the page"), (" | dig | found in 1962", "", "no source for this price")):
            self.write(LOOM + good.replace(a, b))
            with self.subTest(b=b):
                self.fails(words, "--strict", "--field", "cloth")

    def test_waited_years(self):
        """A W line needs a whole number of years above zero; a comma only between groups of three."""
        line = LOOM.splitlines().index("W| 10 | Nobody had thread. | dig | Weavers used flax") + 1      # the checker has to name the line of the W, wherever it stands in LOOM
        for value in ("ten", "about 40", "40 years", "0", "-20", "+20", "1,20", "12.5", "", "01", "1,2000", ",100", "1,200,00", "٤٠"):
            self.write(LOOM.replace("W| 10 |", f"W| {value} |"))
            for a in ((), ("--strict",), ("--strict", "--field", "cloth")):
                with self.subTest(value=value, args=a):
                    self.fails(f"f-cloth.txt:{line}: W needs a whole number of years above zero, as 40, 1200 or 1,200; this is {value!r}", *a)
        for value in ("10", "40", "1200", "1,200", "1,200,000"):
            self.write(LOOM.replace("W| 10 |", f"W| {value} |"))
            with self.subTest(value=value):
                self.passes("--strict")

    def test_a_wider_field(self):
        (self.tree / "PLAN-WIDER.txt").write_text("[cheap]\n+ cheap-loom | Loom | 1971 | Turkey\n")
        (self.tree / "f-cheap.txt").write_text("# nothing yet\n")
        (self.tree / "src/cheap.yaml").write_text("")
        self.passes("--strict", "--field", "cheap")
        self.passes("--strict")
        self.write(LOOM + "<| cheap-loom | It cost too much. | dig | hand tools were made\n")
        self.assertIn("waits for cheap-loom (cheap)", self.passes("--strict", "--field", "cloth"))
        self.write(LOOM)
        (self.tree / "src/cheap.yaml").write_text(SRC)
        (self.tree / "f-cheap.txt").write_text(LOOM.replace("@weaving", "@cheap-loom").replace("| 1962 | 1962 | Turkey | make", "| 1971 | 1971 | Turkey | trade"))
        self.passes("--field", "cheap")
        self.fails("has no $ line", "--strict", "--field", "cheap")

    def test_page_opened_once_by_18_processes(self):
        log, fake = self.dir / "log", self.dir / "fake-web-read"
        fake.write_text(f"#!/bin/sh\necho x >> '{log}'\nsleep 0.3\nyes 'the plain fetch failed and the browser read this' | head -50\n")
        fake.chmod(0o755)
        self.env["TREE_WEB_READ"] = str(fake)
        code = "import sources as S; S.DELAY = .01; assert S.has('http://127.0.0.1:9/x', 'the browser read this'); print('ok')"
        ps = [subprocess.Popen([sys.executable, "-c", code], env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) for _ in range(18)]
        for p in ps:
            out, err = p.communicate()
            self.assertEqual(out, "ok\n", err)
        self.assertEqual(log.read_text(), "x\n")
        self.assertEqual(list(self.cache.glob(".*.tmp")), [])

    def test_one_site_is_not_hurried(self):
        t = time.time()
        ps = [subprocess.Popen([sys.executable, "-c", "import sources as S; S.host_turn('a.org', .3)"], env=self.env) for _ in range(6)]
        for p in ps: p.wait()
        self.assertGreater(time.time() - t, 1.5)

    def test_never_built_stays_apart(self):
        good = """@missed-loom | A loom sooner | 100 | About 100 | Turkey | make | It could have crossed threads.
=| dig | Weavers used flax thread there.
R| weaving | 1962 | 1962 | Turkey | dig | was found in 1962
N| stone-tools | They would cut the wood. | there | dig | hand tools were made
M| The thought.
V| badly | Hands were better. | dig | Weavers used flax
I| Perhaps nothing.
C| low | A test.
"""
        m = self.tree / "missed"; m.mkdir()
        (self.tree / "src/missed.yaml").write_text(SRC)

        def say(text, loom=LOOM):
            self.write(loom); (m / "m-a.txt").write_text(text)
            r = subprocess.run([sys.executable, str(HERE / "build.py"), "missed"], env=self.env, capture_output=True, text=True)
            return r.returncode, r.stdout + r.stderr
        self.assertEqual(say(good)[0], 0, say(good)[1])
        for change, words in ((("N| stone-tools", "N| weaving"), "did not exist in 100"), (("N| stone-tools", "N| no-such"), "not in the true tree"),
                              (("hand tools were made", "hand tools were blue"), "not on the page"), ((" | dig | hand tools were made", ""), "source"),
                              (("| 100 | About 100 |", "| 1970 | 1970 |"), "nothing was missed"), (("M| The thought.\n", ""), "what was missing")):
            code, out = say(good.replace(*change))
            self.assertEqual(code, 1, words); self.assertIn(words, out)
        far = good.replace("| 100 | About 100 | Turkey", "| 1980 | 1980 | China").replace("R| weaving | 1962 | 1962", "R| - | 1990 | 1990").replace("N| stone-tools", "N| weaving")
        self.assertEqual(say(far)[0], 0, say(far)[1])
        self.assertIn("write 'there'", say(far.replace("| there |", "| attested |"))[1])
        for bad in (LOOM + "\n" + LOOM.replace("@weaving", "@missed-loom"), LOOM.replace("<| stone-tools", "<| missed-loom")):
            code, out = say(good, bad)
            self.assertEqual(code, 1); self.assertIn("never built", out)
            r = subprocess.run([sys.executable, str(HERE / "build.py"), "check"], env=self.env, capture_output=True, text=True)
            self.assertEqual(r.returncode, 1); self.assertIn("never built", r.stdout)

    def test_words_in_a_sentence(self):
        import says, collections
        corp = collections.Counter(["Unix", "unix", "Unix", "kiln", "Jacquard"])
        for name, want in {"Pottery kiln": "a pottery kiln", "Unix": "Unix", "Iron": "iron", "Coins": "coins", "Electric motor": "an electric motor", "Tyre full of air": "a tire full of air",
                           "Jacquard loom": "the Jacquard loom", "Printing from stone": "printing from stone", "MP3": "MP3", "Coal mine": "a coal mine"}.items():
            self.assertEqual(says.by_rule(name, corp), want)
        F = {"a": "a light bulb", "b": "blown glass", "c": "glass", "d": "making fire at will", "fire": "fire"}
        self.assertEqual(says.said(["a", "b", "c", "d", "fire"], F), ["a", "b", "fire"])
        self.assertEqual(says.said(["b", "c", "fire"], F), ["b", "fire"])

    def test_american_words(self):
        """What a reader sees has the American word. Quotes and titles of sources keep their own."""
        sys.path.insert(0, str(HERE))
        import re, build as B, missed, says
        nodes, bad = B.read(), []; never = missed.read(bad); old = re.compile(r"\b(petrol|lorry|lorries|radio valves?)\b", re.I)
        text = [(n["id"], t) for n in nodes for t in [n["name"], n["what"], n["when"], n["where"], *(x["t"] for x in n["story"] + n["doubt"]), *(l["w"] for l in n["needs"] + n["wants"] + n["inside"]), *(p["t"] for p in n["prices"]), *([n["wait"]["t"]] if n["wait"] else [])]] + list(says.forms(nodes).items())
        text += [(n["id"], t) for n in never for t in [n["name"], n["what"], n["when"], n["where"], *n["miss"], *n["change"], *n["guess"], *(p["w"] for p in n["parts"]), *(x["t"] for k in ("verdict", "attested", "likely", "doubt") for x in n[k])]]
        files = [B.TREE / "trips.yaml", B.TREE / "threads.yaml", B.TREE / "pages.txt", B.TREE / "pictures.json", B.ROOT / "tools/first/days.yaml", B.ROOT / "tools/first/sets.yaml", B.ROOT / "tools/pages/build.py"]
        text += [(f.name, re.sub(r"\b[a-z]+(?:-[a-z0-9]+)+\b", "", l)) for f in files for l in f.read_text().splitlines() if not (f.name == "pictures.json" and re.match(r'\s*"(title|u)": ', l))]      # the name and the address of a file on Commons stay as they are; an id (petrol-engine) is no word that a reader sees
        for word in ("gasoline", "truck", "elevator", "vacuum tube"): self.assertTrue(any(re.search(word, t, re.I) for _, t in text), word)      # it looks at the texts that have them
        self.assertEqual(bad, [])
        self.assertEqual([x for x in text if old.search(x[1])], [])
        import american as A
        self.assertEqual(A.wrong(), [])      # the whole word list, in every place where our own words stand
        self.assertGreater(len(list(A.files())), 90)
        self.assertEqual(A.american("Colour of a tyre, 5 metres of grey fibre; a five-storey theatre."), "Color of a tire, 5 meters of gray fiber; a five-story theater.")
        for same in ("the Labour Party", "Theatre Royal opened.", "the Imperial Aluminium Company", 'He said "grey tyres" to them.', "see www.colour.org", "a gas meter", "a computer program"): self.assertEqual(A.american(same), same)
        line = "@old-tyre | Old tyre | 1900 | 1900 | Tyre, Lebanon | move | A grey tyre.\ns| It has colour. | grey-tyre | the colour of a tyre\n<| tyre | A tyre came first. | w:Tyre | grey tyres"
        self.assertEqual(A.records(line, A.american), "@old-tyre | Old tire | 1900 | 1900 | Tyre, Lebanon | move | A gray tire.\ns| It has color. | grey-tyre | the colour of a tyre\n<| tyre | A tire came first. | w:Tyre | grey tyres")

    def test_trips(self):
        """A trip shows what was needed, never what only came earlier"""
        sys.path.insert(0, str(HERE))
        import copy, trips
        need = {"rope": [], "air": [], "bell": [], "wire": ["rope"], "dig": ["air", "bell"], "bridge": ["wire", "dig"], "later": ["bridge"]}
        nodes = [dict(id=i, name=i, field="stone-build", needs=[dict(f=x) for x in n]) for i, n in need.items()]
        words = "Words that say what the problem was and what this thing opened."
        at = {"rope": (1, [0, 0]), "wire": (1, [0, 1]), "air": (2, [1, 0]), "bell": (2, [2, 0]), "dig": (2, [1.5, 1])}
        good = dict(id="b", name="B", paper=1, ask="What was it waiting for?", lines=["One", "Two"], end="The end.",
                    stops=[dict(id=i, line=l, at=p, t=words, **({"needs": need[i]} if need[i] else {})) for i, (l, p) in at.items()] + [dict(id="bridge", needs=["wire", "dig"], t=words)])
        def say(change):
            t = copy.deepcopy(good); change({s["id"]: s for s in t["stops"]}, t); return " / ".join(x for x in trips.check(nodes, {"bridge": 1}, [t])[1] if "7 to 12" not in x)
        self.assertEqual(say(lambda s, t: None), "")
        self.assertIn("no later stop needs it", say(lambda s, t: s["bridge"].update(needs=["wire"])))
        self.assertIn("the trip does not say so", say(lambda s, t: s["dig"].update(needs=["air"])))
        self.assertIn("the tree does not have", say(lambda s, t: s["air"].update(needs=["rope"])))
        self.assertIn("not an earlier stop", say(lambda s, t: s["rope"].update(needs=["wire"])))
        self.assertIn("runs through air", say(lambda s, t: (s["dig"].update(at=[1, 3]), s["bell"].update(at=[1, 0]), s["air"].update(at=[1, 1]))))
        self.assertIn("does not run down", say(lambda s, t: s["dig"].update(at=[1.5, 0])))


if __name__ == "__main__":
    unittest.main()
