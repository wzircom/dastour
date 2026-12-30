# Taking over a large project

For notes that do not fit into one chat, for linked projects, and for many old rules that say the same thing in many places. It takes the place of the steps 3 to 5 of "Taking over a project"; the other steps stay. All of it lies in the notebook after every step, in `archive/takeover/`. So a limit, a compaction or another program in between costs nothing: `dastour start reviewer` says where it stands, and nobody reads twice.

## The owner's part is almost nothing
One line at the start: "Your project has much written in it. I read all of it in portions, over about N chats. You need to do nothing; if a chat stops, open a new one and write the word." After that, one short line per stage. No questions while you read. Questions are collected and come at the end, at most three at a time, only where two of THEIR words clash and neither the date nor the case settles it. For each: what stands there now, what each choice would mean for them, your advice first. Until they answer, both old texts stay as they are.

## 1. Plan the reading
- Linked projects (one uses the other, or both are led by the same reviewer): `dastour adopt <other folder> --join <short name of the first>`. One notebook, one reviewer; each keeps its own builder and task.
- `dastour collect plan` copies the notes untouched and sorts them: living notes are read whole, rules and indexes first; of old versions and archives only the lines that stand nowhere else; logs are only searched. Add with `--also` what lies outside the project, and `<folder>@<branch>` for notes of a branch that is not open; it names those it sees. The sorting is a guess from names: look at it, and correct it. Whoever is not sure reads whole.
- What is not read whole is told to the owner at the end, with the count. "Only searched" is never called read.

## 2. Read and note, portion by portion
`dastour collect next` gives one portion, its lines cut into numbered pieces. Read every line of it. Write down what it holds into a file outside the project, then `dastour collect save --file <it>` (a pipe breaks Arabic in some Windows shells). Only what was saved counts as read; a portion that was cut off comes again.
- One record for each thing that must not get lost, with its conditions, exceptions, who said it and when. Many ideas are half a sentence in the middle of something else.
- `save` names the sentences without a record. Look at them once more; most are headings, some are the lost idea.
- Do not judge yet, and do not repair anything on the way. No helpers for this: they use the same limit.
- Topics: about 15 to 40 for the whole project. Two topics with the same meaning are joined with `dastour collect merge`, because only things in one topic meet each other later.
- Does a line end or change another one, or does one clash with what you read before? Say so in the record with the other place (`ended by F4:12`). The verdict comes later.
- Go on until the limit or the end of the chat. No goodbye is needed.

## 3. Compare, topic by topic
When all is read: `dastour collect compare` gives one topic or several small ones, all records from all files, the oldest first. Compare each with each: what cannot both be obeyed, what was ended later without a word at the old place, what is an idea without a list, which "done" or "now" is no longer true. Look at the disk when that settles it. Open the old words of whatever you suspect, `dastour collect words r12, r40`, and only then `dastour collect judge`.
Every rule is also held against the rules of Dastour: same, detail, opposite (see "The project has rules of its own").
Then one second reader who did not judge, a chat after you or one helper: `dastour collect second` puts each finding beside the old words, `dastour collect verdict` takes holds, drop or narrower. Never skip it: a wrong "this has ended" costs the owner a living rule. Is there really nobody (the limit), `dastour collect second --why "<reason>"` writes that down and the report says so. At the end `dastour collect report`.

## 4. Old rules get new homes
Only for files whose rules are really to be written anew, `dastour order files F3 F4`. Decisions, records and the owner's own words stay as they are: there an ended line is rewritten in its place to what holds now, or moves to the archive; git keeps the old words. If the few old rules fit into `RULES.md` by hand, do that and leave this part out, unless they come from an old repository that shall go: then every piece needs its row. The project's own guide (`AGENTS.md`) stays where it is and is corrected there; rows may name it as their new place.
1. One topic at a time, the smallest first: `dastour order next --topic <topic>` gives its pieces.
2. Write the new text into `archive/takeover/new/` of the notebook, where nothing loads it. Files by the moment they are needed, not by where the lines came from; in what loads every time only what must hold at every turn. Nothing is squeezed: it gets smaller only because a rule no longer stands in four places. Each rule keeps its reason and its limits; whose word it is, and its date, stay with it too, because they decide which word is newer. The old file and line stand in the rows, not in the rule. Each rule has a number that is never given twice.
3. `dastour order rows`: every piece gets its place in the new text, with the exact words that must stand there, one for each condition (a word lost in one sentence often still stands in the next and hides the loss); or one of five reasons to drop it: a story whose limit stands in a rule, the same as another piece, ended by another piece, an order for one day, a mere record (a log, a finished report) that stays whole in the archive, or a rule that Dastour has already, with its words.
4. `dastour order check --topic <topic>` fails while a piece has no place or its words do not stand there, and names what a row promised and the new text does not have, and for every row the numbers, quotes and words such as not, only, except, before that the new line lacks. Look at each: said in other words, or lost?
5. The program finds what is missing, only a reader finds what has shifted in meaning. One second reader for the topic: the old pieces beside the new lines, every row, both ways, and one question more: which two sentences of the new text cannot both be obeyed?
6. A new word of the owner on an open topic goes into the old line AND into the draft. Then `collect plan` and `order files` with the number of the new version: only the new line asks for a place.
When all topics are clean: `dastour order switch`, one commit. Until then the old text holds, so a stop in the middle breaks nothing. Before it, `order check` without a topic: all pieces of all files. Then the old files go into `history/` in one commit, and every place that names them is changed (a search that is not cut).

## 5. Does a new chat find it?
One fresh helper that knows nothing gets the output of `start` and about ten real situations out of the old notes: a report has arrived; the owner tells an idea in the middle of something else; a test is red by turns; two words of theirs clash; a key turns up in a file. For each: which file did it open, which rule would it follow? Compare with the old text. Wrong or not found: repair the line that should have led there, not the helper.

## What to say at the end
How many files and lines were read whole, which were only searched or not read; what was found, in three points that matter to them; what still waits. Never that nothing was lost.
END
