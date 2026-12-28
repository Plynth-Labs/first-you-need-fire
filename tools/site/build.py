#!/usr/bin/env python3
"""What the site's build and its checks share: the licenses, the safety headers, and the search for private things.
Started by itself it hands over to tools/pages/build.py, which builds the whole site."""
import base64, gzip, json, re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
LAW = {"CC0": "https://creativecommons.org/publicdomain/zero/1.0/", "CC BY 4.0": "https://creativecommons.org/licenses/by/4.0/", "CC BY 2.0": "https://creativecommons.org/licenses/by/2.0/", "CC BY 3.0": "https://creativecommons.org/licenses/by/3.0/", "CC BY 2.5": "https://creativecommons.org/licenses/by/2.5/", "CC BY-SA 2.5": "https://creativecommons.org/licenses/by-sa/2.5/", "own": None,
       "CC BY 1.0": "https://creativecommons.org/licenses/by/1.0/", "CC BY-SA 1.0": "https://creativecommons.org/licenses/by-sa/1.0/", "CC BY-SA 2.0 de": "https://creativecommons.org/licenses/by-sa/2.0/de/", "CC BY-SA 3.0 de": "https://creativecommons.org/licenses/by-sa/3.0/de/",
       "CC BY 3.0 de": "https://creativecommons.org/licenses/by/3.0/de/", "CC BY-SA 2.0 uk": "https://creativecommons.org/licenses/by-sa/2.0/uk/", "CC BY-SA 2.0 kr": "https://creativecommons.org/licenses/by-sa/2.0/kr/", "CC BY-SA 2.0 fr": "https://creativecommons.org/licenses/by-sa/2.0/fr/",
       "CC BY-SA 3.0 fr": "https://creativecommons.org/licenses/by-sa/3.0/fr/", "CC BY-SA 3.0 us": "https://creativecommons.org/licenses/by-sa/3.0/us/",
       "CC BY-SA 3.0": "https://creativecommons.org/licenses/by-sa/3.0/", "CC BY-SA 4.0": "https://creativecommons.org/licenses/by-sa/4.0/", "Public domain": None, "Attribution": None,
       "CC BY-SA 2.0": "https://creativecommons.org/licenses/by-sa/2.0/", "CC BY-SA 2.0 fr": "https://creativecommons.org/licenses/by-sa/2.0/fr/", "BSD": "https://opensource.org/license/bsd-3-clause", "Copyrighted free use": None}
SAY = {"Attribution": "free to use with this credit", "Copyrighted free use": "free to use, says the owner", "BSD": "BSD license", "own": "free to use"}      # the others are shown by their own names. tree-extra.js has the same two lists
# The safety rules of every page:
# no frame around the site, no form, no other base, no guessing of a file's kind. No script from elsewhere can run, so no counter can either.
HEADERS = """/*
  Content-Security-Policy: default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'
  Strict-Transport-Security: max-age=63072000
  Referrer-Policy: strict-origin-when-cross-origin
  X-Content-Type-Options: nosniff
/*.md
  Content-Type: text/markdown; charset=utf-8
"""


def once(s, a, b):
    if s.count(a) != 1: raise SystemExit(f"{s.count(a)} times on the page, not once: {a[:80]}")
    return s.replace(a, b)


PRIVATE = re.compile(r"\.ts\.net|localhost|127\.0\.0\.1|workers\.dev|/Users/")
PACKED = re.compile(r'"([A-Za-z0-9+/=]{200,})"')
unpack = lambda t: gzip.decompress(base64.b64decode(t)).decode()


def public_missed(f):
    """Never built, for the site: without the "Try it" links."""
    s = f.read_text(); m = PACKED.search(s); d = json.loads(unpack(m[1]))
    for r in d["r"].values(): r.pop("t", None)
    f.write_text(s.replace(m[1], base64.b64encode(gzip.compress(json.dumps(d, ensure_ascii=False, separators=(",", ":")).encode(), 9, mtime=0)).decode()))


def private(out, own, more=None):
    """Every private address or name in the pages and in their packed data. `own` is the address of this build, which a test may have on this machine."""
    for f in sorted(out.rglob("*")):
        if f.suffix not in (".html", ".js", ".css", ".txt", ".xml"): continue
        s = f.read_text()
        for t in [s, *map(unpack, PACKED.findall(s))]:
            t = t.replace(own, "") if own else t
            for m in (PRIVATE.search(t), more and more.search(t)):
                if m: yield f"{f.relative_to(out)}: {m[0]}"


if __name__ == "__main__":      # one program builds the whole site: the tree, the pages and the puzzle
    raise SystemExit(subprocess.run([sys.executable, str(ROOT / "tools/pages/build.py"), *sys.argv[1:]], stdin=subprocess.DEVNULL).returncode)
