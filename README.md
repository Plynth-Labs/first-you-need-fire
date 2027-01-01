# First You Need Fire

More than 3,800 inventions, each joined to what it had to wait for. A car needed the gas engine, which needed gas light, which needed distilling, which needed fire.

[![One sentence that follows a photograph back to fire](site/cards/site.png)](https://firstyouneedfire.com/)

**Look:** [firstyouneedfire.com](https://firstyouneedfire.com/)

**Something wrong?** [Fill in a short form.](../../issues/new/choose) A better source helps most. Without a GitHub account: [the About page](https://firstyouneedfire.com/about/#wrong).

**Change a record:** the records are plain text, `tree/f-*.txt`. After a change, two commands:

```sh
python3 tools/tree/build.py check basketball     # the rules, and the quotes of this record against their sources
python3 tools/pages/build.py --fresh             # build the site into out/site
```

`basketball` is the first word of the record, after the `@`. What you need first is [one line further down](#before-the-first-time).

How to do it well, alone or with your AI: [CONTRIBUTING.md](CONTRIBUTING.md), one page.

---

## What this is

A chosen sample, not all of history. Each record says what a thing is, when and where it came, its story, what made it possible and why people wanted it. The dates come from sources, and each source stands in the record with the words that were taken from it. Where historians disagree, the record says so.

AI agents wrote the records, and other agents read many of them again against the sources. A program checks that a quote is on its page. It cannot see whether the quote proves the sentence. There are mistakes in here; that is what the form is for.

Which things got in is our choice. Much is missing, and some parts of the world and some fields are thinner than others. That nine in ten go back to fire is true of this tree, by the links that we found, and says nothing exact about the world.

## Before the first time

A Mac or Linux, with Python 3.9 or later. Get the folder and go into it, then make a place for the one package that it needs:

```sh
git clone https://github.com/Plynth-Labs/first-you-need-fire && cd first-you-need-fire
python3 -m venv .venv && . .venv/bin/activate && pip install pyyaml
```

The first check of a record opens its sources on the web, so it can take a minute; they are kept in `~/.cache/first-you-need-fire` for the next time. `pdftotext` (from poppler) is needed only for a source that is a PDF, and [uv](https://docs.astral.sh/uv/) only to draw the pictures for link previews again.

To look at your copy after the build:

```sh
python3 -m http.server --directory out/site 8000     # then open http://localhost:8000
```

## What is where

| Folder | What |
|---|---|
| `tree/f-*.txt` | the records, one file for each field; how to write one: [tree/README.txt](tree/README.txt) |
| `tree/src/` | the web sources of each field |
| `tree/needs.txt`, `part-names.txt` | more than 350 problems with the ways people solved them, and the names of the parts that things are made from |
| `tree/found/`, `tree/missed/once.txt` | stories out of old newspapers, and things that were built earlier than the usual story says |
| `tree/missed/m-*.txt` | "Never built": things that nobody made, though every part was there. Our own idea, kept apart from history |
| `tree/trips.yaml`, `threads.yaml` | the guided trips and the stories |
| `data/` | the figures behind seven charts |
| `tools/tree/` | the checker, and the page of the tree |
| `tools/pages/`, `tools/site/`, `tools/look.css` | the reading pages, and the look |
| `tools/first/`, `site/first/` | the daily puzzle and its drawings |
| `site/history/img/` | the pictures |
| `site/history/models/` | 3D models of 76 inventions (GLB), each with a still picture; what each shows: `tree/library/models.txt` |
| `site.yaml` | the name, the address and the maker. If you put up your own copy, change them |

## May I use it?

Yes. The code is under the MIT license ([LICENSE](LICENSE)). The records and the 3D models are under CC BY 4.0 ([LICENSE-DATA](LICENSE-DATA)): use them for anything, and say "First You Need Fire, by Jono Matusky", with a link. Quotes, pictures and lettering belong to others and keep their own terms: [NOTICE.md](NOTICE.md) and [PICTURES.md](PICTURES.md).
