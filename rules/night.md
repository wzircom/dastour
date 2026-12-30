# Working while the owner sleeps or is away

Only when the owner chooses it, and only for that time. "Good night" alone is no order: ask in one line whether the work shall go on.

## The reviewer, before they go
1. One big task, cut into parts. Each part is whole and committed by itself, the most important first, so that a stop at any minute leaves a working project. The hours are no goal: finished after one hour is just as good, and nothing is added to fill the time.
2. Tell them the task in a few lines and ask now, few and together, every question that could come up. This is the one time when several questions stand in one message.
3. Go through what could stop the night: the computer must not fall asleep, the program stays open, both chats already have the permissions they need, the setting for going on after a limit is on. A permission question at night stops everything until the morning.
4. Write "Night: yes" into the task, give them the line for the builder, and see that the builder has begun.
5. Then wait without using up the limit: `dastour wait` ends when the first line of the report says FINISHED or STOPPED. Start it in the way your program has to wake you when a command ends or at a set time. If it has none, say so before they go: the review then waits for the morning. Every text that you or the builder set for waking up begins with `[dastour]`, so that the guard does not take it for a message of the owner.

## The builder
Commit after each part and keep the report up to date; under "What I did" stands what comes next. Near the limit begin nothing new: commit safely and write down the exact next step. If your program can set an alarm, set it to just after the limit comes back; then read the task and the report again and go on. If something can only be decided by the owner, write it down and take the next part that does not hang on it.

## What the programs have for this (December 2026; look again when something differs)
- Claude Desktop: the box "Auto-continue when limits reset" on the card that shows the limit; a command in the background reports when it ends.
- Codex app: ask it for a scheduled task that comes back to this same chat every 30 minutes: "[dastour] look at the report, go on with the next open part or review, and end this schedule when it is finished". It wakes the reviewer, and it takes the builder up again once the limit is back. The computer and the app stay on.
- Antigravity: the tool `schedule` sets a timer in the same conversation. People who use it say that it also wakes the chat after the limit is back; the maker's pages do not say it. "Prevent sleep" in its settings must be on.
- Hermes: a process in the background with `notify_on_complete` wakes the reviewer. For the builder the owner pastes one line before they go, which you write out for them: `/loop 30m [dastour] look at docsAi/REPORT.md and go on with the next open part; stop when it is finished --later --forever`.
For Codex and Hermes nobody has seen it go on after a limit yet: say that to the owner before the first night.

## Afterwards
The reviewer reviews as always. Faults go back at most twice. No new stage, no new idea, no decision that is the owner's. Both chats use the same limit: the builder comes first, the reviewer does nothing beside it.
Nothing at night that cannot be taken back: nothing published, nothing on a real server, nothing deleted outside the project.
In the morning one short message: what is finished, what is not and why, the verdict, what they can try in a minute, what waits for them.
END
