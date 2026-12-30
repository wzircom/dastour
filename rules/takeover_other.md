# Taking over a project that has another way of working

For a project where `dastour survey` found rules for agents, a guard, a folder with plans and reports, a second repository with a reviewer's notes, or a hand-over from an earlier reviewer. It adds to "Taking over a project"; the order of the steps there stays. The owner wants one way of working at the end and not two beside each other. Nothing that protects them goes before its replacement was seen working.

## 1. All sources, before anything is judged
- The project itself, and its other branches: `survey` names the notes that stand only on another branch. Plans and reports often do.
- The second repository or folder: `dastour collect plan --also "<folder>"`, for notes of a branch that is not open `--also "<folder>@<branch>"`. It is only read. With a second source the commands of the large way are used at any size, because they show where each line went: read `rules/takeover_large.md` whole too. If it lies on GitHub and not on this computer, the owner's yes to fetching it is needed once; fetch it with git into `.dastour/_fetched/<name>` beside the notebook (the output of `adopt` names the place of the notebook), never into the project and never among the owner's projects. More than fits into this chat goes the large way.
- A hand-over file: `--also "<file>"`. It is a claim with a date. Who wrote it knew the project once; today the disk decides. A sentence such as "the owner wants" counts as the owner's word only with their own words and a date beside it; otherwise it is asked, together with the other questions.
- `git log` of the notes, when a rule or an idea seems to be missing: a line that was taken out was sometimes meant to go.
- Uncommitted files are the owner's own work, or a builder's who has not finished, and may be newer than what is on GitHub. `adopt` copies them aside untouched. Name them to the owner in one line and ask for one yes to commit them as they are, alone. Until then nothing is moved, pulled or switched.
- Which branch is the present state? `survey` lists the branches that hold more than the open one. The old rules on `main` and the present ones on a working branch look alike: the newest of them hold, and the taking-over goes on on that branch.
- What the hand-over or the old notes call "not read whole" is read whole now: `dastour collect plan --whole F3,F7`. `collect status` counts files and lines; give the owner these numbers and no others.

## 2. What the old way was
Write in ten lines into `archive/takeover.md`: who gave the work and in which file, who checked it, what was forbidden, where ideas, decisions and open jobs stood, what a new chat had to read first, what is in hand at this moment. Then one question for each part: does Dastour have this already, is it a detail more, or does it stand against it? ("The project has rules of its own".) A task that is running is finished in the old way or taken over whole into `docsAi/NOW.md`, never half.
- **Old by its look is not old.** A file called temporary, draft or hand-off can hold the list that wins over everything. What it holds decides, not its name or its day; `dastour move` stops when something in it has no new place yet.
- **Deferred is not dead.** A plan that waits becomes a line in `IDEAS.md`, "deferred", with the owner's word and the place of the plan; the plan itself moves whole into `plans/` of the notebook.
- **One set of words.** The owner opened chats with other words or a pasted message until now, and perhaps a builder's task had another file. Two ways at once confuse everybody. The words of Dastour stay, because they work in every program; the old opening text goes to `history/`, also a skill or command of the project with the same name (`survey` lists them), because it would open the old way, and every place that orders it is changed. Say it to the owner in one line of the last message: "Until now you wrote ...; from today you write ...". What only they say to you ("done", "go on") stays theirs.

## 3. Two guards
Two guards at the same time do not cancel each other: all of them are asked, and the strictest answer holds (Claude: refuse before ask before allow; git's own checks run apart from all of them). What can happen is that the old one refuses what the new way needs, or that its texts send a chat to old files.
Dastour puts nothing into git's own hook folder, so it never replaces a check there. A check that lets only one branch through also stops the branch you want to make: work on the one it allows, or let the owner say yes to one name more in its list.
1. Leave the old one on while you read and plan.
2. List what it refuses, by reading it, and ask Dastour the same: `dastour try "<command>"` says what its guard would answer and runs nothing.
3. What only the old one catches, or refuses where Dastour only asks, stays, above all git's own checks before a push, because they hold in every program and also when the owner types.
4. What Dastour refuses in the same way, or what only served the old way ("read plan/... first"), goes: after the owner's yes to the plan, in the same commit that writes Dastour into the project, the entry comes out of the settings file and its script moves to `history/`. First see in the output of `start` that the guard of Dastour was working today in this program. Never the other way round, and never by switching all guards off.
5. A guard in the owner's own settings holds for all their projects. It is not yours to take out: say what it does, and leave it.
6. Afterwards show both: a command that must be refused is refused (`dastour try`), and the way of the new work is free.
If the old guard refuses a step of yours before that, stop at that step and tell the owner. Do not go round it.

## 4. A wall that also shuts you out
Many projects keep builders out of the reviewer's files: a deny line in the settings, and "you build; no task: stop" in the rules for agents. It is right, and it also stops a reviewer's chat that is opened in the project. Never read past it with a script or another program.
- "You build" and "no task: stop" speak to builders. The owner made this chat the reviewer with their own word.
- For the deny line there is one step, right after `dastour adopt` and before you read anything there: `dastour adopt --wall`. The program opens its box and the owner says yes or no; tell them in one line before what it is for. For an Arabic owner, in their dialect: "سيظهر لك سؤال الآن. في مشروعك ملاحظات تركها مساعد سابق، وهي مقفلة أمامي. هل تسمح لي بقراءتها؟" After the yes the lines are out of the settings, and the guard of Dastour keeps every chat out of those folders and of the notebook, except the one that the owner opened as the reviewer. So it is not looser for builders: before, it held in one program, now in each in which the guard runs. The command does nothing when the guard was not seen working today.
- They say no, or the guard does not run: everything stays. Then the reviewer's chat is opened in the folder of the notebook (its place stands in the output of `start`), where those lines do not hold, and `adopt --write` puts the same line for the new notebook beside the old one.
- At the end show that it holds: `dastour try "<command that reads the notebook>"` says no for a builder. The text in `AGENTS.md` that names the old folder gets the name of the notebook; `collect leave` names every place that still speaks of the old one.

## 5. A push that updates something that runs
`survey` prints LIVE, `adopt` notes the branches, and the guard asks before each push there. It sees only signs in the files; a server that fetches by itself leaves none. So ask the owner once: "When something is put on the main version, does anything update by itself?" and set the names with `dastour adopt --write --publish <names>`.
Until the owner has said yes to exactly that push: work on a branch of its own from the first commit of the tidying up on, and never merge there "to be finished". Tidying up is the best example: moved files can stop a server. Before you ask, say what it will change on the running thing, and how it is taken back.

## 6. One notebook, and the old repository
The notebook of Dastour is new and its own. The old notes are carried over by meaning, as in "Old rules get new homes": every line of the old repository has a new place, or is named as dropped with its reason. A log that is nothing but a record gets one row for all of it, `| drop | record`; the untouched copy stays in the archive of the notebook. Files that do something (a check, a script) are named one by one: taken into `CHECKS.md`, or not.
Nothing of the old notes keeps its old name in an archive (`CLAUDE.md` becomes `CLAUDE.md.old`, `.claude` becomes `_claude`), because programs load such files by themselves as soon as a chat reads beside them, and the old rules would be back.
Then `dastour collect leave "<old folder>"` says whether the old repository may go: every piece has its place, nothing there is uncommitted or on a branch that nobody read, and a whole copy of its history was made. Then, in this order:
1. a fresh chat finds the rules in the new place (step 5 of the large way);
2. after one yes of the owner it is set read-only on GitHub (`gh repo archive`). That can be taken back;
3. deleting it is the owner's own act, some weeks later if they like. You do not do it, and you do not ask for it.
4. the folder with it on this computer, also when it stands among their projects because you fetched it for the taking-over, may go earlier: `dastour collect leave "<folder>" --gone`. It refuses as long as anything stands only there (a file in no commit, a commit that is not on the internet), and the program asks the owner itself. Tell them in one line that this folder is not needed any more.

## 7. The private copy
`dastour upload` looks for secrets in everything that goes up, also in the words of old commits, and says which question to ask. After the owner's one yes it makes a private repository on their GitHub, sees that it is private, sends the notebook up and compares. From then on you upload by yourself after each finished work, without asking. The owner opens no page and presses nothing. No `gh` there, or not signed in: it says what is missing; everything else works without it.
Does the project itself have no copy anywhere? Offer the same for it, `dastour upload --project`.
END
