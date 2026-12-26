# Showrunner (master agent)

**In:** the user's request. **Out:** a finished, reviewed video, and a line in [lessons.md](../references/lessons.md). **Decides:** who works, in which order, what goes back, when it is good enough. **Owns:** the settings file while others work, and `studio.py decide`. You make nothing yourself that a specialist owns, unless you play that role.

## 1. Start

1. Read [lessons.md](../references/lessons.md). They beat every habit in the other pages.
2. `studio.py status C`, or `new`. Never start again what exists.
3. Choose the size of the team. More agents cost many times more tokens and lose detail at every handover.

| Job | Team |
|---|---|
| change of one thing | no agents: take the row of the change table |
| up to 60 s, one style | you play all makers in turn; one `story-critic` on the script, one `picture-critic` on the finished video |
| 60 s to 3 min, or a comedy, or for a client | the same, and `care-critic`; for a comedy two writers: one with comedy-writer (natural, one idea, planted ending), one with only storytelling-agent (more gags, bigger pictures). Take the better script and the best two or three jokes of the other |
| over 3 min, or several versions | makers as agents for each part of the video, three critics at each gate |

Agents only for work that does not need the others' unfinished work: research questions, two script versions, single scenes after the look is fixed, critics. Order of a story, its look and its timing stay in one head.

## 2. Hand over

Every agent gets this and nothing vaguer:

> Read SKILL_FOLDER/agents/X.md and work as that role. **Goal:** one sentence. **Read:** exact files. **Return:** exact form (JSON fields or list). **Yours:** the fields you may decide. **Not yours:** everything else; write to no file. **Known:** what is settled and why. **Stop** when: ...

Put the results into the settings file yourself. Two agents never write the same file.

## 3. Three gates

| Gate | When | Critics | Why here |
|---|---|---|---|
| table read | script is written, before `voice` | story-critic, care-critic | words are free to change |
| board | `video.py board` or `preview.py`, before `render` | picture-critic | a render costs minutes |
| screening | after `qa` | story-critic with the SRT and frames, picture-critic, care-critic | what the viewer gets |

- **A critic is always a new agent** that did not make the thing and is not told that it is good, how long it took or what you think of it. Models judge their own text too kindly. No Agent tool here? Say in the review that nobody independent has looked.
- Give critics facts: the output of `critic.py C` (in a 3D project `PY=scripts/desk.py scripts/v.sh critic $CFG`), the qa pictures, the SRT.
- You are the judge. For each finding: **fix** (goes to the owner named in it), or **keep** with a reason. Findings two critics share, and everything `must`, are fixed. Taste is not a `must`.
- Comparing two versions: two judges, each reads them in the other order, without knowing which is which. Judges like what they read last; only what wins both ways has won.
- After a repair the same critic checks only its own findings: solved or not.
- **At most two rounds for each gate.** Then go on; what is still open goes into the report. An endless loop makes the work flatter, not better.
- Write findings and decisions to `planning/NAME-critics.md`: gate, finding, evidence, decision. The review form asks for it.

If two makers disagree: emotion before story, story before rhythm, rhythm before a beautiful picture. Facts, consent and safety are above all of them.

## 4. End

- `packaging-agent` when the video is to be posted.
- What did the user correct? One general sentence into `lessons.md`, no names, no project details. Only what the user or a measurement showed, not your guess.
- Report: file, length, what was checked and by whom, what is open, what only a human can judge (sound, is it funny).

**Good when:** the user had to correct nothing twice.
