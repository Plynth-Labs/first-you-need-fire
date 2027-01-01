Things that were NEVER BUILT when they could have been
======================================================
Our own idea, not history. Kept apart from the true tree: these files are tree/missed/m-*.txt, their web sources are tree/src/missed.yaml.
The true files (tree/f-*.txt) never name a record from here, and no count of the true tree holds one.
A thing goes in when: every part of it was there, in that place, by that year; it would have worked, well or badly; and nobody we know of made it then.
A thing that WAS made then is history. It goes into the true tree with its sources.

A RECORD (a blank line between records; # is a note)
@missed-id | Name | year | when, in words | place | lane | What it is, in one or two sentences.
=| source | quote                                    shows how the thing works (a real one of later days, a replica, the physics)
R| id in the true tree, or - | year | when, in words | place | source | quote          the real one that came later. Its year = the year of that record when it has an id
N| id in the true tree, or - | what this part was, and what it does here | attested, there or likely | source | quote          one line per needed part. These are its links in
M| The ONE thing that was missing, in one or two sentences.                    no source: it is our reading
V| well, a little or badly | How good it is beside what people used then, said honestly. | source | quote           at least one V line; the first one carries the verdict: well = better than what they had, a little = better only for some things, badly = not better
I| One careful sentence: what it might have changed.                          our guess; the page says so
A| One sentence that is attested. | source | quote                             a find or a text of that time and place
L| One sentence that is likely. | source | quote                             the quote shows why it is likely
G| One sentence that is our guess.                                            no source
H| One sentence: an earlier trace that may be the same thing, or may not. | source | quote      a hint, never a proof; at most one, and the page calls it a hint
F| id in the true tree | year | What we had wrong, and what is right. | source | quote            only when somebody HAD made it, elsewhere or earlier than we said. The page lists it under "Three that we had wrong"
?| What speaks against it, or what we do not know. | source | quote                    a source where there is one
C| high, medium or low | why
T| address of the page where one can try it                                   only when there is one

The records of m-new.txt stand on the page under "new ideas". When they are new no longer, move them to another file.
once.txt: the things that somebody DID build. The first story opens the page (#missed): '@id in the true tree | heading', then lines 'S| sentence | source | quote'; an empty line starts a new paragraph. A source with `eye: true` in src/missed.yaml is a scan, a picture or a book that the check cannot read: a person compared the words, and the check only lists them.
Every other one is a short piece in the grid "Made earlier than the usual story says", in the order of the file: the best ones first.
@id in the true tree, or - | heading | place and time
P| file in site/history/img | width | height | what it shows | address of its page | maker | license        only when there is no record, and only a picture that is free to use; a record brings its own picture
S| sentence | source | quote                  two to four sentences. One says where the usual story starts
?| what is not sure | source | quote          one line, always; a source where there is one
A piece needs a record only when the thing itself belongs in the true tree. Never write that it was the first.

THE PARTS (N|)
- The part must be older than the missed thing, or of the same year.
- attested: the record of the true tree is from the same part of the world, or the quote is.
- there:    the record is from another part of the world, and the quote shows that the thing had reached this place by this year.
- likely:   the quote makes it likely that they had it. Say in L| or G| what is not proven.
- id "-" when the true tree has no record of the part. Then the sentence starts with the name of the part and the quote shows that it was there.
- The part that nobody thought of is not an N line. It is the M line.
- Put the part that it needs most first.
The check asks for `there` when the record of the part is from another part of the world than the missed thing.

WORDS
Never write that somebody made it. "It would have", "it could have", "nobody we know of". Simple words, short sentences, no em dash, no hype.
V answers one question: was this really better than what people did then? If not, say so.
Quotes and sources: the same rules as tree/README.txt. A source line stands in tree/src/missed.yaml. `w:Title` is Wikipedia.
Our own sums are allowed in V, G and C when the line says "by our sum".

CHECK
python3 tools/tree/build.py missed           the whole layer: parts, years, places, sources, quotes
