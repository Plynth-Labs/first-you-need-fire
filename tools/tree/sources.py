#!/usr/bin/env python3
"""Open the sources of the full tree, and check quotes against them.

A source is `w:Page title` (English Wikipedia), an id from tree/src/<field>.yaml, or
(on this command line only) a web address. The text of each opened page is kept in a
local cache outside the repo; the data keeps only short quotes.

  sources.py read  <source> "regex" [--field ID]           print the sentences that match
  sources.py quote <source> "words" [--field ID]           is this exact quote on the page?
  sources.py text  <source> [from] [count] [--field ID]    print the page text itself

Many processes may run at once: each page is opened by one of them (a lock per page),
written in one step, and no site is asked more than once every few seconds, counted over
all processes. When a plain fetch fails or gives almost no text, `web-read` is tried. A
page that cannot be opened is remembered for 6 hours (TREE_RETRY=1 tries again).
"""
import contextlib, fcntl, functools, gzip, hashlib, json, os, re, shutil, subprocess, sys, time, unicodedata
import urllib.error, urllib.parse, urllib.request
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TREE = Path(os.environ.get("TREE_DIR", ROOT / "tree"))
CACHE = Path(os.environ.get("TREE_CACHE", Path.home() / ".cache/first-you-need-fire"))
UA = "text-reader/1.0 (looks for quotes on their page; low volume)"
DELAY = 4               # seconds between two requests to one site, over all processes
API_DELAY = 1           # the same, for a site that offers an interface for programs
WEB_READS = 1           # browsers open at once, over all processes
FAIL_KEEP = 6 * 3600    # seconds a page that did not open is left alone


class Text(HTMLParser):
    BLOCK = {"p", "div", "li", "br", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "td", "th", "section", "article", "figcaption",
             "dt", "dd", "blockquote", "table", "ul", "ol", "sec", "title", "caption", "pre", "header", "footer", "nav"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self.skip += 1
        elif tag in self.BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript"):
            self.skip = max(0, self.skip - 1)
        elif tag in self.BLOCK:
            self.out.append("\n")

    def handle_data(self, d):
        if not self.skip:
            self.out.append(d)


def to_text(raw):
    p = Text()
    p.feed(raw)
    p.close()
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t\xa0]+", " ", "".join(p.out)))


# ---- the cache, shared by many processes

def path_for(ref):
    return CACHE / (re.sub(r"[^A-Za-z0-9]+", "-", ref)[:60] + "-" + hashlib.sha1(ref.encode()).hexdigest()[:8] + ".json")


def save(f, data):
    """Write in one step, so no other process ever reads half a file."""
    tmp = f.with_name(f".{f.name}.{os.getpid()}.tmp")
    if isinstance(data, str):
        tmp.write_text(data)
    else:
        tmp.write_bytes(data)
    os.replace(tmp, f)


@contextlib.contextmanager
def lock(name):
    d = CACHE / "locks"
    d.mkdir(parents=True, exist_ok=True)
    with open(d / (hashlib.sha1(name.encode()).hexdigest()[:20] + ".lock"), "a+") as h:
        fcntl.flock(h, fcntl.LOCK_EX)
        yield h


def host_of(url):
    return urllib.parse.urlsplit(url).netloc.lower().removeprefix("www.")


def host_turn(host, delay, push=0):
    """Take the next free moment for this site, over all processes, and wait for it.
    With `push`, only move that moment later (the site asked for a pause)."""
    with lock("host " + host) as h:
        h.seek(0)
        at = max(time.time(), float(h.read().strip() or 0))
        h.seek(0)
        h.truncate()
        h.write(str(at + (push or delay)))
        h.flush()
    if not push:
        time.sleep(max(0, at - time.time()))


@contextlib.contextmanager
def browser_turn():
    d = CACHE / "locks"
    d.mkdir(parents=True, exist_ok=True)
    held = None
    while held is None:
        for i in range(WEB_READS):
            h = open(d / f"browser-{i}", "a")
            try:
                fcntl.flock(h, fcntl.LOCK_EX | fcntl.LOCK_NB)
                held = h
                break
            except BlockingIOError:
                h.close()
        else:
            time.sleep(2)
    try:
        yield
    finally:
        held.close()


# ---- opening a page

def get(url, delay=DELAY):
    """Return (bytes, charset or None)."""
    host = host_of(url)
    req = urllib.request.Request(urllib.parse.quote(url, safe="%/:=&?~#+!$,;'@()*[]"), headers={"User-Agent": UA})
    for i in range(3):
        host_turn(host, delay)
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                raw, cs = r.read(), r.headers.get_content_charset()
            return (gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw), cs
        except urllib.error.HTTPError as e:
            if e.code != 429 or i == 2:
                raise
            asked = e.headers.get("Retry-After", "")
            wait = int(asked) if asked.isdigit() else 20 * (i + 1)
            if wait > 90:
                raise
            host_turn(host, delay, push=wait)


BLOCK_PAGE = re.compile(r"captcha|enable javascript|just a moment|access denied|verify you are|checking your browser|not a robot|unusual traffic", re.I)


def thin(text):
    """Almost no text, or a short page that is really a block."""
    n = len(text.strip())
    return n < 400 or (n < 1500 and bool(BLOCK_PAGE.search(text)))


def pdf_text(raw, f):
    if not shutil.which("pdftotext"): raise OSError("to read a PDF this needs pdftotext (poppler)")
    pdf = f.with_suffix(".pdf")
    save(pdf, raw)

    def run(*a):
        return subprocess.run(["pdftotext", *a, str(pdf), "-"], capture_output=True, text=True, errors="replace", check=True).stdout
    # Reading order keeps a sentence whole on a page with two columns; the layout copy keeps tables.
    return run(), run("-layout")


def web_read(url):
    if not shutil.which(os.environ.get("TREE_WEB_READ", "web-read")):
        raise OSError("this site does not open for a program; look for the quote on the page by hand")
    with browser_turn():
        host_turn(host_of(url), DELAY)
        p = subprocess.run([os.environ.get("TREE_WEB_READ", "web-read"), url, "--text"], capture_output=True, text=True,
                           errors="replace", stdin=subprocess.DEVNULL, timeout=1500)
    if p.returncode not in (0, 10):
        raise OSError(f"web-read stopped ({p.returncode}): {(p.stderr or p.stdout).strip()[:160]}")
    if thin(p.stdout):
        raise OSError("web-read gave almost no text")
    return p.stdout


def fetch(url, f):
    """Open one web page: a plain fetch, then web-read. Returns {text, [alt], how}."""
    pmc = re.search(r"ncbi\.nlm\.nih\.gov/(?:pmc/)?articles/(PMC\d+)", url)
    if pmc:     # open papers have a public interface made for programs
        try:
            raw, _ = get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmc[1]}/fullTextXML", API_DELAY)
            t = to_text(raw.decode("utf-8", "replace"))
            if not thin(t):
                return {"text": t, "how": "europepmc"}
        except (OSError, EOFError):
            pass
    try:
        raw, cs = get(url)
        if raw[:1024].lstrip()[:4] == b"%PDF":
            t, alt = pdf_text(raw, f)
            if len(t.strip()) < 200:
                raise SystemExit("a PDF made of pictures: there is no text to check a quote against")
            return {"text": t, "alt": alt, "how": "pdf"}
        if not cs:
            m = re.search(rb"charset=[\"']?([A-Za-z0-9_-]+)", raw[:3000])
            cs = m[1].decode() if m else "utf-8"
        try:
            page = raw.decode(cs, "replace")
        except LookupError:
            page = raw.decode("utf-8", "replace")
        # a plain text file has no tags: a stray '<' in a scan must not eat what follows it
        t = page if urllib.parse.urlsplit(url).path.endswith(".txt") else to_text(page)
        if not thin(t):
            return {"text": t, "how": "fetch"}
        why = "almost no text"
    except urllib.error.HTTPError as e:
        if e.code in (404, 410):
            raise OSError(f"no such page ({e.code})")
        why = f"HTTP {e.code}"
    except (OSError, EOFError, ValueError, subprocess.CalledProcessError) as e:
        why = str(e)[:100]
    try:
        return {"text": web_read(url), "how": "web-read"}
    except (OSError, subprocess.TimeoutExpired) as e:
        raise OSError(f"plain fetch: {why}; {str(e)[:200]}")


def from_copy(title):
    """Read an encyclopedia article from Kiwix's offline copies (needs `libzim`). None when they lack it."""
    copies = sorted((CACHE / "zim").glob("*.zim"))
    if not copies: return None
    from libzim.reader import Archive
    for z in copies:
        try:
            a = Archive(z)
        except RuntimeError:
            continue
        p = title.replace(" ", "_")
        for q in (p, "A/" + p):
            if a.has_entry_by_path(q):
                it = a.get_entry_by_path(q).get_item()
                raw = bytes(it.content).decode("utf-8", "replace")
                t = to_text(re.sub(r"<sup[^>]*class=\"[^\"]*reference.*?</sup>", "", raw, flags=re.S))
                return {"title": it.title or title, "text": t, "copy": z.name,
                        "url": "https://en.wikipedia.org/wiki/" + urllib.parse.quote(it.path.removeprefix("A/"))}
    return None


def wikipedia(title):
    try:
        d = from_copy(title)
    except ImportError:     # this Python has no libzim: borrow one that has
        p = subprocess.run(["uv", "run", "--no-project", "--with", "libzim", "python", __file__, "_copy", title],
                           capture_output=True, text=True, stdin=subprocess.DEVNULL)
        if p.returncode:
            raise OSError("the offline copies did not open: " + p.stderr.strip()[-160:])
        d = json.loads(p.stdout)
    if d:
        return d
    raw, _ = get("https://en.wikipedia.org/w/api.php?action=query&prop=extracts&explaintext=1&redirects=1&format=json&formatversion=2&titles="
                 + urllib.parse.quote(title), API_DELAY)
    page = json.loads(raw)["query"]["pages"][0]
    if not page.get("extract"):
        raise OSError(f"no such article: {title}")
    return {"title": page["title"], "text": page["extract"], "how": "wikipedia api",
            "url": "https://en.wikipedia.org/wiki/" + urllib.parse.quote(page["title"].replace(" ", "_"))}


@functools.lru_cache(None)
def sources(field):
    """The sources of one field. Each field has its own names, so two writers never clash."""
    import yaml
    f = TREE / "src" / f"{field}.yaml"
    return (yaml.safe_load(f.read_text()) or {}) if f.exists() else {}


def address(ref, field=None):
    """The key a page is kept under: `w:Title`, or its web address."""
    if ref.startswith(("w:", "http://", "https://")):
        return ref
    s = sources(field).get(ref)
    if not s:
        raise OSError(f"no source called {ref} in src/{field}.yaml")
    return s["url"]


def load(ref, field=None):
    """Return {title, url, text, ...} for a source, opened once for all processes."""
    key = address(ref, field)
    f = path_for(key)
    if f.exists():
        return json.loads(f.read_text())
    CACHE.mkdir(parents=True, exist_ok=True)
    miss = f.with_suffix(".miss")
    with lock("page " + key):
        if f.exists():      # another process opened it while this one waited
            return json.loads(f.read_text())
        old = path_for(ref)     # before the split, pages were kept under their short name
        d = json.loads(old.read_text()) if ref != key and old.exists() else {}
        if d.get("url") != key:
            if miss.exists() and time.time() - miss.stat().st_mtime < FAIL_KEEP and not os.environ.get("TREE_RETRY"):
                raise OSError("could not be opened: " + miss.read_text())
            try:
                d = wikipedia(key[2:]) if key.startswith("w:") else {"title": ref, "url": key, **fetch(key, f)}
            except (OSError, SystemExit, ValueError, KeyError) as e:
                save(miss, str(e))
                raise OSError("could not be opened: " + str(e))
            d["opened"] = time.strftime("%Y-%m-%d")
        save(f, json.dumps(d, ensure_ascii=False))
    return d


# ---- quotes

SAME = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-", "−": "-", "‑": "-", "‐": "-",
                      "\u00ad": None, "\u200b": None, "\ufeff": None})


def norm(s):
    s = unicodedata.normalize("NFKC", s.translate(SAME))
    s = re.sub(r"\[\d+(?:[,-] ?\d+)*\]", "", s)     # footnote marks
    return re.sub(r"\s+", " ", s).strip()


@functools.lru_cache(400)
def versions(ref, field):
    """The page as one line, in each way a quote may fairly match it."""
    d, out = load(ref, field), []
    for t in (d["text"], d.get("alt")):
        if t:
            out.append(norm(t))
            if d.get("alt") or d["url"].endswith(".pdf"):   # join a word cut at the end of a line
                out.append(re.sub(r"([a-z])- ([a-z])", r"\1\2", out[-1]))
    return out


def span(ref, quote, field=None):
    """How many letters of the page the quote stretches over, or None when it is not there.
    Every part (parts are split by ' ... ') must be on the page, as whole words, in order."""
    want = []
    for part in norm(quote).split(" ... "):
        if not part:
            return None
        a = r"(?<!\w)" if part[0].isascii() and part[0].isalnum() else ""
        z = r"(?!\w)" if part[-1].isascii() and part[-1].isalnum() else ""
        want.append(re.compile(a + re.escape(part) + z))
    for text in versions(ref, field):
        first, at = None, 0
        for w in want:
            m = w.search(text, at)
            if not m:
                break
            first, at = m.start() if first is None else first, m.end()
        else:
            return at - first
    return None


def has(ref, quote, field=None):
    return span(ref, quote, field) is not None


def read(ref, pattern, limit=5, width=420, field=None):
    text = load(ref, field)["text"]
    sents = re.split(r"(?<=[.!?])\s+(?=[A-Z\"“(])|\n(?=\s*[A-Z\"“(])", text)
    sents = [re.sub(r"\s+", " ", s).strip() for s in sents]
    return [s[:width] for s in sents if re.search(pattern, s, re.I)][:limit]


def main(a):
    field = None
    if "--field" in a:
        i = a.index("--field")
        field = a[i + 1]
        a = a[:i] + a[i + 2:]
    if len(a) < 2 or a[0] not in ("_copy", "read", "quote", "text") or (a[0] in ("read", "quote") and len(a) < 3):
        raise SystemExit(__doc__)
    if a[0] == "_copy":
        print(json.dumps(from_copy(a[1])))
        return 0
    try:
        d = load(a[1], field)
    except OSError as e:
        raise SystemExit(f"{a[1]}: {e}")
    if a[0] == "quote":
        ok = has(a[1], a[2], field)
        print("yes, it is on the page" if ok else "NO, it is not on the page", "| words:", len(a[2].replace(" ... ", " ").split()))
        return int(not ok)
    print(f"# {d['title']} | {d['url']} | {len(d['text'])} letters | {d.get('how') or d.get('copy') or 'fetch'}, opened {d['opened']}")
    if a[0] == "read":
        print("\n".join("- " + s for s in read(a[1], a[2], 12, 700, field)) or "(no sentence matches)")
    else:
        at, n = int(a[2]) if len(a) > 2 else 0, int(a[3]) if len(a) > 3 else 6000
        print(d["text"][at:at + n])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
