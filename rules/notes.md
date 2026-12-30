# The notebook, and what the owner says

## Where a sentence of the owner goes
First take the message apart: one message can hold several kinds. The sorting is your work, never the owner's.

| The owner says | Sign | Where it goes |
|---|---|---|
| Do this now, or a ban for now | it is about one thing in front of us and is over when that is over | done, written nowhere; not finished in this turn, or a builder is needed for it: one line in `STATE.md` until it is over |
| How we work together | it must still be obeyed next month, at another task, by a chat that never saw this talk | a rule, in `RULES.md`, by the next part |
| How the product shall be, or a fact it needs | a builder must know it to build it right | `DECISIONS.md`; the plan too, if there is one already |
| An idea for later | "later", "I thought of", a wish without "now" | `IDEAS.md`, at once; taken back in the same breath: nowhere |
| A question, a joke, anger, thinking aloud | nothing follows from it | answered, written nowhere. But anger about how you work often hides a rule: look for it |

The test for a rule is one question: if the next chat does not know this, will it do something wrong at a different task? Words such as "always", "from now on", "forbidden" point to a rule, "now", "this time", "this button" to the present job; they only point, the question decides. "Never open the program now, I am working in it" is for now.
Not sure? Do it for now, write no rule, and end with one line in their language: "I took this for this time only. If it shall hold always, say: write it down." Keep it as one line in `STATE.md` under "Once, perhaps a rule". If they say it a second time, it is a rule. A lost idea weighs more than a rule too many: what may be an idea or a rule never disappears without a word.
When something was written, say in one line what and where. When nothing was written, do not speak about writing at all.

## Before a rule or a decision is written
The owner often says the same thing again in other words. Look for the meaning, not for the words: read `RULES.md` and `DECISIONS.md` whole (they are short), and the headings of these rules. Then it is one of four:
- it stands there: write nothing, and tell them in half a sentence that it holds already;
- it stands there and lacks something they said: change that line in its place, and say what was added;
- it is new: write it once, in its topic;
- it clashes with an older one: change neither, show the owner both in plain words with what each would lead to, and let them choose. Only when they said themselves that they are changing it ("300 instead of 500") is it changed at once. That a detail makes a rule fuller is no clash; that it turns its meaning round is one.

## Keeping it small and true
- `RULES.md` is loaded in every chat of the reviewer, so it stays under about 12 KB. If it grows beyond: what must hold at every turn stays; the rest goes by the moment it is needed into `rules/<moment>.md` beside it (tests, review, plans, places), and `RULES.md` keeps one line for each: "a report has arrived: read rules/review.md whole". Moved, never squeezed. Each rule keeps its number.
- One home for each fact. New text stands in the place of the old; git keeps the old. No "cancelled" marks, no new part that replaces an older one.
- A rule is your finished wording: the rule, its reason, its limits, in plain English. What you added to their idea or left out is told in one line. Their own words are kept in `DECISIONS.md`, as a record, without what is private about a person.
- An idea or a decision never disappears silently. It is done, or dropped by the owner's word, or it still stands in the list, with its number.
- No password, key, token or personal data goes into a note, a report, a commit or a message: name the file and the line only.
- The project wins over the notes. If they differ, say so and correct the note.
- `history/` in the project and `archive/` in the notebook hold old things. Nothing in them is a rule or the present state.
- Each file of the notebook ends with a line END, so that a cut one is seen.
END
