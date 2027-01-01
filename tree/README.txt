How the tree is written
=======================
One file per field: tree/f-<field>.txt. Its web sources: tree/src/<field>.yaml. 
Files hold records, a blank line between them. Any order: the page sorts by year. A line that starts with # is a note.

A RECORD
@id | Name | year (negative = BC) | when, as shown | where | lane | what it is, in one sentence
=| source | quote                                   proves the "what it is" sentence
a| the older, playful name                           only when the name in the first line was mended: a second line under it. No source: both names are ours
e| the Antikythera mechanism                        the example that the record tells of, as a sentence says it, when the name in the first line is the kind of thing: "Geared astronomical calculator"
                                                 is the invention, and the page says "For example: the Antikythera mechanism." No source: the lines under it are about it, with theirs
E| gears | the Antikythera mechanism                this whole record is only an example of the invention gears, which has its own record. It is no dot and has no links; its words, picture and
                                                 sources stand on the page of that invention, and its old address opens that page. See A DOT IS AN INVENTION
x| One sentence of the explanation. | source | quote   2 to 4 lines, one sentence each: what it is and what it looks like, what it does and how, what people did before it
d| source | quote                                   proves the date and the place; repeat the line for more
s| One sentence of the story. | source | quote      one line per sentence, 1 to 5 lines; they are shown as one paragraph
?| What is disputed or unknown. | source | quote | source | quote       cite both sides on one line
t| found                                            what sort of thing it is: found, made or thought. One word, no source; every record has it (see FOUND, MADE OR THOUGHT UP)
W| years waited | why it came so late | source | quote                  only for a true long wait
<| earlier id | what it did to make this possible | source | quote      what made it possible: one line per link
~| earlier id | why it made people want this | source | quote           why people wanted it: one line per link
P| whole-id | what it does in there, in one sentence | source | quote          "What is inside this?": stands on the record of the PART, one line per whole
p| 3                                             somebody has judged its parts: so many of the '<|' lines are parts, see PARTS AND WAYS
$| unit, in words | year=value year=value year=value ... | source | quote | source | quote          figures over the years, for a small chart
C| chain/node/metric | title | prefix | suffix | log or lin | bar value | bar label | note     a chart from data/*.yaml, with its own sources

More proof on any line: add another "| source | quote" pair. A line never contains '|' except between its parts.
Lanes (the coloured band on the page; not the same as the field): fire make food move power war time glass word comp elec chem trade play soft
(trade = money, law and shops; play = games, toys and sport; soft = every record of the thirteen soft- fields, and only those; the page also puts the programs named in PROGRAMS in build.py there)

THE EXPLANATION (x|)
For a reader of twelve who has never heard of the thing.

A DOT IS AN INVENTION (e| and E|)
The name in the first line is the plain name of an invention, not of one building, ship, product or event that shows it: "Sliding skybridge", and the skybridge of the
Petronas Towers is its example. The name of one thing stands there only when that thing is the invention: the first of its kind, known by its own name, with things built
on it (ENIAC, Unix), or when everybody uses that name for the kind (Stirling engine). Before a new record is written, look whether the invention is there already.
The rule and every old name that was judged, 30 December 2026: tree/KIND-OR-OBJECT.tsv, tree/kinds-1230/RULES.md

PARTS (P|)
The part may be older or younger than the whole, so a P line is no need: it has no order of time, and it does not join a record to the tree. When the whole
could not have come without the part, the whole's record needs a '<|' line too.
  P| car | It lets the two driven wheels turn at different speeds in a bend. | some-source | words from the page
The whole-id must be a record. The quote must show that this part sits in that whole.

FIGURES ($|)
  $| dollars of 2020 for one watt | 1976=106 1990=9.50 2010=2.05 2019=0.38 | some-source | words from the page        (made-up figures, to show the form)
- year=value with no space, no comma, no sign and no unit inside: 1200, not 1,200. A year BC is negative. Years go up, each year once, none after today.
- One unit for the whole line. Two units are two lines. The unit says what is bought and in what money, and whether it is adjusted for inflation:
  "dollars of 2020 for one watt", or "pence for one pound of yarn, prices of the day, not adjusted".
- At least 4 points when the source gives them, else 2 or 3. Every value is read from a cited page, as the page writes it. Never work one out, round it, convert it,
  read it off a picture of a curve, or put in a year between two others. If the page says "1.2 million", the unit says "millions of" and the value is 1.2.
- When the figures come from more than one source, the unit says "from two sources". Say it also in a '?|' line when the two measured different things.
- Each source has its quote, and at least one quote holds one of the figures.
The check proves that each value is on one of the cited pages, and tells you when a year is not. It cannot see whether that value belongs to that year: you must.

FOUND, MADE OR THOUGHT UP (t|)
Judge the name and the "what it is" sentence. The first yes counts:
  found     it was so before anybody noticed, and would be so without people: a law of nature, what a stuff does, an element, a thing in the sky
  made      a thing, or a process that changes stuff: one can touch it, wear it, eat it, run it on a machine
  thought   a rule or a way of doing things: signs, numbers, laws, money, units, games, mathematics, customs, services
A need is none of the three: it is the reason for a thing, a '~|' link.
The check refuses a record without it. Closed subjects (medicine, disease, living things, poisons, explosives, weapons) are not sorted: they have no 't|' line,
and tree/unsorted-kinds.txt lists them by number only.

WHAT COUNTS IN money-law
A social thing (a law, a kind of contract, a money, an office, a standard) is a record only when a later tool, trade or invention depended on it, or when it had
to wait for a tool itself. One of its links, or a cited story sentence, must show that. A law that only forbade or allowed something is not enough.

WHAT COUNTS IN cheap
A record is a turning point in cost, not the invention. Its year is the year in which the fall is plain in the figures. It has one or more $ lines (the check asks for it),
a story that says what caused the drop, a '<|' to the invention that caused it, and it is worth having only if something came of it: the record of that later thing gets
'<| cheap-... | why it had to wait for the price | source | quote'.

WHAT COUNTS IN lost-failed
Say why it stopped, in an 's|' line with its own source. When nobody knows, say so in a '?|' line.

SOURCES
`w:Article title` is English Wikipedia. Everything else is a name from the src file of the SAME field:
  name: {name: "who speaks", title: "what the page is", url: "https://...", kind: paper}
Source names belong to one field. Two fields may use the same page, each with its own line.
kind is one of
  paper         research paper, review, thesis or scholarly book
  museum        museum, archive, library or heritage body
  primary       first-hand text, patent, standard, the inventor's or maker's own record of the time
  reference     university page, learned society, government agency, company history, specialist site, serious press
  encyclopedia  Wikipedia, Britannica, World History Encyclopedia and the like

QUOTES
Copied from the opened page, letter for letter, 3 to 25 words. Kinds of dash and quote mark, footnote numbers like [12]
and line breaks do not matter; capitals and spelling do. Whole words only. " ... " joins two parts of one page, in page order;
use it only when both parts speak of the same thing. The check proves the words are there. Only the writer can make sure they prove the claim.

LINKS
Put the thing it needed most first: the page walks back to the first stone tools by the first link of every record.
(From a program it takes the first link that is later than 1935, when there is one.)
Two marks at the start of the line, and no third (the test, with examples, stands in tree/LINKS.md):
  <|  the thing could not be made or work without the earlier one, or is a new form of it. Every record needs at least one, except the first stone tools. No circles.
  ~|  the earlier thing made people want this one: a need, a fault to cure, a job, a buyer. It does not hold a record up. A circle is allowed.
A '<|' may say more in front of the id:
  <| blown-glass | ...                  it needs this very thing. The old lines all stand like this, and most of them are not looked at yet
  <| steady-current: battery | ...      it has a shared need, and in this case the battery gave it (see SHARED NEEDS)
  <| grew out of: charcoal | ...        it is a newer form of this, or took its working idea from it
The reason is one plain sentence. After `<|` it may not name a wish; after `~|` it may not say needed or possible. The check refuses both.
tree/unsorted.txt lists, by number only, the links on subjects that nobody sorted (medicine, disease, living things, poisons, weapons). A new link never goes in there.
Both take the id of any record, in any field, that is not later than this one.

SHARED NEEDS (tree/needs.txt, sources in src/needs.yaml)
What many inventions need and several things give. Write the need once, and let the links name it.
  @ steady-current | a steady electric current | What it is, in one sentence.
  =| source | quote                                        proof of what it is
  +| battery | How it gives it. | source | quote           one line for each thing that gives it, any order
  !| dynamo | made it cheap | How. | source | quote        the one that changed most, at most one, with a few words for what it changed
Who gave it first follows from the years. The check refuses a need that only one thing gives or that fewer than three records name (unless it is a part of a record with 'p|'), and a link to a thing that is not listed there.

PARTS AND WAYS (p|, needs.txt, starts.txt)
A thing opens into a few PARTS, and a part that several things can give opens into the WAYS to get it: light bulb, filament, tungsten. The site, the chart and the
toy read one file, explore.json, and tools/tree/explore.py writes it from the '<|' lines of the records and from needs.txt. Nothing is typed twice.
A part is something without which the thing cannot be made or cannot work, in words that a child of twelve understands. Say what the first one used.
  p| 4                     four of the '<|' lines below are parts: the id alone (this very thing), or 'need: id' (a general part, and the thing that gave it first here)
With fewer than two parts the line says what the thing is:
  p| 0 raw                 straight from nature: iron ore, bitumen, a thing that was found and not made. It has no part
  p| 1 from | how it is made of it | source | quote            made from ONE thing by some work: wire from a sheet of metal. The one part is that thing, and the line tells the work
  p| 1 from = wood | how it is made of it | source | quote     the same, when the stuff has no record of its own: its plain name. The one part, if any, is what the work needs (fire)
  p| 1 open | what is missing                                  a made thing whose second part nobody has proven yet. Say what is missing, in one line. It is not raw
  p| 0 idea   p| 1 idea    a thought, a rule, a sign, a way to count, a fact found out: nothing is built, so it lacks no part
Two to five parts, never more. Every other '<|' line of such a record says why it is no part, and none is lost:
  <| helped by: ...        the first maker used it or got the idea there, but another thing would have done
  <| grew out of: ...      it is a newer form of this
  <| made for: ...         this is the use or the trouble that it was made for
  <| in place of: ...      it took the place of this
General need, special way: the part is "filament", and the carbon thread is a way. Write the need in needs.txt; one record with 'p|' that names it is enough, and one way
is allowed. All ways stand there, the younger ones too. The record names the way that it used first, and that way may not be younger than the record.
tree/starts.txt lists the things that people know. Everything that hangs under them by parts and ways must have a 'p|' line. A record without it is as before: nobody has judged it.
Closed subjects (medicine, the body, weapons, poisons) carry no 'p|' line, and the way down ends there.
Names: a need is called what people call it (filament, vacuum, lens; 30 letters at most, no "a" or "the"); the plain explanation is its line. A way can have a short name for this need only:
  +| glass-light-carbon-filament = carbon | how | source | quote
A part that only some ways ask for says so in the record, below the '<|' lines. "Part" is the need, or the id when the part names a thing alone:
  o| no-air | glow-thread = way, way | why | source | quote      this part is there only while the filament is one of these ways (the way used first is always among them)
  o| blown-glass | no-air | why | source | quote                 this part is there only while that other part is there
  Three questions find them: take each part away; would some way of another part work without it? Is it there only to serve another part? Did somebody really build it that way (that is the source)?
The page of an invention says this under "Made from", "Made with", "Works with" and "The problem it solves": tools/tree/made.py works it out for the tree and for the
reading pages. The short names there come from tree/part-names.txt. A thing that nobody has judged shows nothing.

PROBLEMS (needs.txt, '^| problem')
Up from a thing stands the problem that it answers, and beside it the other answers, oldest first: the light bulb is one answer to "light after dark", with the fire, the candle and the gas light.
  @ light-after-dark | light after dark | When the sun is down, people cannot see to work, read or walk.
  =| source | quote        +| candle | how it answers the problem | source | quote
  ^| problem               this need is a trouble that people had, in their words; it is no category ("lighting"), and it is no part of any thing
The records say nothing about it: explore.py writes "for" of a thing from this list, two at most. Each answer stands for a new idea; a newer make of the same idea is left out.
The check stops: a problem with one answer or without a source, a thing with more than two, a label that is too long, a way that needs the very need that it gives, and a problem that hangs below its own answers.
  python3 tools/tree/build.py explore FILE       writes explore.json (--draft: also while something is wrong)
  explore.json holds every judged thing, not only what hangs under starts.txt; canStart marks those that can be opened by themselves (two parts or more, and all under them judged)
  python3 tools/tree/build.py explore aside      lists every link that is no part, with its mark

CHECKS
python3 tools/tree/build.py check <record> <record>          the rules for the whole tree, and the quotes of these records against their sources: for a small change
python3 tools/tree/build.py check --strict --no-quotes       the rules for the whole tree; opens no source
python3 tools/tree/build.py check --field <id> --strict      one file with all its quotes: opens hundreds of pages, slowly, so that no site is troubled
python3 tools/tree/build.py check --strict                   the whole tree with all its quotes: over 9,000 pages, most of a day the first time
python3 tools/tree/build.py titles                           after a new w: source: keeps its title and address in tree/titles.json; the page is built from that file
python3 tools/tree/build.py cite [--field <id>]              what has no source yet, and the share of each kind of source
python3 tools/tree/test_build.py                             the tests of the checker itself
Without --strict, lines with no source still pass.
