# The look of First You Need Fire

One idea: **a link between two inventions is a sentence, and the chart draws the same sentence.**

**Type.** Besley, a book serif, speaks: names, sentences, headings. Public Sans whispers: dates, captions, sources, buttons, the chart's rows and years. Nothing else. Sizes: the sentence on the front page and the name of a thing are the largest (34 to 70 px, 46 to 128 px); a heading is 26 to 62; words are 18 to 20; a date or a caption is 14 to 16.

**Dates.** A year is a caption: small, grey, after the name or at the foot of the chart. It is never the largest thing on a page, and no number is.

**Colour.** White ground, black words, grey `#5c5c5c` for what is said quietly. Red `#d92a16` is for fire and for the one thing that is chosen: the dot, the stop, the page you are on. Blue `#1d5fc4` is only for "wanted".

**Pictures.** Old photographs and paintings, large, in their own shape, with white round them and the maker under them. No frame, no tint, no drawing made up for the page. A page without a picture stays type.

**A link as a sentence.** "A photograph *needed* a dark room, which *needed* spectacles." Every thing has its words for the middle of a sentence ("a kiln", "blown glass", "the Suez Canal"): by rule in `tools/tree/says.py`, by hand in `tree/says.txt`, one line to correct. The way back avoids the same word twice when another way of about that length exists. The sentence has at most seven steps; a longer way says "and, further back,". On a page: *What made it possible* (a full line, black) and *Why people wanted it* (a broken line, blue), each with its reason in one sentence. What followed stands under *What came of it*. The two lines are the same in the chart, and the legend has two words: needed, wanted. The front page's own sentence uses only "needed"; the blue lines come when a dot is opened.

**The chart.** Every dot is an invention. Left to right is time, with a few years at the foot. Each invention has the same room, so the years stand closer together where little was made. Up and down is the subject: ten named rows, from what the hand holds to what only the head holds: Food, Fire, Making, Travel, Power, Light, Measuring, Words, Money & play, Computers. So the picture itself says something: Food is thick at the left, Computers at the right. A higher dot inside a row means nothing; it only makes room. Touch a dot: it turns red, says its name and shows its picture; what it needed comes in from the left, what it led to runs out to the right. On the front page the big sentence is then about it, with its way back to fire in red; a thing that does not lead back leaves the sentence alone, and the words under the chart say it. After a touch the start of the sentence is on the screen: the chart stays still when the sentence has room over it, and else the page goes to the first line. Its card stands where no line and no name is, or under the chart (always there on a phone). Two fingers or + go closer, and more names appear. It is never taller than half a screen, except on its own page.

**The chart on a phone** (narrower than 800 px) says less at once. A touched dot shows the way back to fire in red, what it needed and why people wanted it, each with its name, and only three of the things that came of it, with a line and a name: the first three of the words under the chart that have a dot. The others are darker dots without a line, and the words say how many more there are. Closer in, more of them get their line and name. There is no web of thin lines behind it and no year beside a name; the year stands on the card or at the top of the page. A name takes the near place that covers the fewest lines, and the thin line to its dot is grey, so it is not read as "needed".

Two names on the chart never cover each other. A name may stand further off, on a thin line that crosses no name; when there is no place, the less important name is left out.

**Words.** American: gasoline, truck, elevator, vacuum tube; color, meter, aluminum, gray, plow, tire, check. The word list stands in `tools/tree/american.py`: `build.py check` refuses a British form, and `american.py write` puts it right. Quotes, titles of sources, names and addresses keep their own words. Find also knows petrol, lorry, lift, radio valve and every British form of the list.

**No word is cut.** A word never breaks in the middle without a hyphen. Where a place is narrow, the letters follow the longest word (the boxes of a trip, the stamps, a story's title), or two links that do not fit beside each other stand under each other. Only a string in a quote that is longer than a line may break.

**Short phones.** The words of a trip's stop always end above the bar: first the picture and the drawing give way, then the picture and "Needed for" go under the words. A round of the stamp game stands on one screen.

All of it stands in `tools/look.css` (colours, letters, bar, buttons), `tools/tree/page.html` (the tree), `tools/pages/pages.css` (the reading pages) and `site/first/*.css` (the puzzle).
