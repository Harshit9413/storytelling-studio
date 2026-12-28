# Storytelling studio

A Claude Code skill that turns one instruction into a finished narrated video, on your own computer.

Say for example:

- "Create a cinematic video explaining how AI agents work."
- "Create a 45-second Instagram reel about our app in ~/projects/shop."
- "This is my friend Rahul (photo). He always comes late, acts like a CEO and never pays. Make a funny Hinglish story."
- "Keep the visuals but replace the music." / "Improve scene 4." / "Make a Hindi version."

Install: `ln -s "$PWD" ~/.claude/skills/storytelling-studio`, then start a new Claude Code session, or type `/storytelling-studio`.

By hand: `uv run scripts/studio.py --help`, `uv run scripts/video.py --help`. Start with the files in `examples/`.

It grew out of the `project-video` skill; settings files of that skill still work.

`project-video/` is that original skill on its own: real screen recordings, local voice, captions and music for a software project demo.
Install it with `ln -s "$PWD/project-video" ~/.claude/skills/project-video`, or copy the folder into a project's `.claude/skills/`.

- `SKILL.md` way of working and change table · `agents/` 21 roles: a showrunner who leads, 17 makers, 3 independent critics · `references/` scene language, genres, recording, tools
- `scripts/studio.py` stages, versions, review · `scripts/video.py` media · `cues.py` what happens when · `motion.js`, `character.js` drawing · `score.py`, `sfx.py` music and effects · `align.py` word times · `qa.py` checks · `critic.py` numbers for the critics
- `references/lessons.md` what users corrected; `references/sources.md` where the method comes from
- `toon3d/` 3D cartoon people with lip-sync: own page, scripts, demo settings; way of working in `agents/cartoon-3d-agent.md`
- `scripts/selfcheck.py` tests, a few minutes; run the parts side by side to save time

New item kind: `KINDS` in `cues.py` and a branch in `motion.js`. New sound: `sfx.py` and `SOUNDS`. New specialist: a page in `agents/` and a row in `STAGES` in `studio.py`.
