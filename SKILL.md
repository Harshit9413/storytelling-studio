---
name: storytelling-studio
description: Plan, make, change or check a complete narrated video on this computer - explainers, cinematic and documentary stories, reels and shorts, project and product demos, and funny cartoon stories about a friend made from a photo and a few lines. Use when the user wants a video, reel, storyboard, narration script, motion graphics, background music, sound effects or voiceover, gives a reference video to learn from, or asks to change one part of an earlier video ("replace the music", "improve scene 4", "make the hook stronger", "Hindi version", "make it funnier"). Also records real web, terminal, desktop and mobile projects for demo videos.
---

# Storytelling studio

One request in, one finished video out: story, voice, motion graphics that show the meaning, music that follows the story, sound effects, captions, checks.

`S` is the `scripts` folder of this skill. `C` is the settings file `presentation/project-video/config/NAME.json`; it is the whole video as data.

## First: what is asked?

| The user wants | Do |
|---|---|
| only a script, storyboard, music prompt or idea | only that, with the specialist's page. Facts still need a source. No production |
| a new video | the stages below |
| a change to a video of this studio | the change table. **Never start again** |
| a change to a finished MP4 without a settings file | [editing.md](references/editing.md) |
| something like a reference video | `uv run $S/studio.py reference FILE_OR_URL OUTDIR`, open the pictures, then a new video |

Do not ask what you can choose. Ask at most one round, and only for: a missing fact that no source has, a real person's consent, paid tools, or a missing reference.
Defaults: 60-90 s, 16:9, captions on, English, mode auto. "Reel", "short", "Instagram", "status": 9:16, 30-45 s.

## Who leads

You are the [showrunner](agents/showrunner.md): read that page before a new video or a big change. It says how large the team is, how work is handed over, and when a critic must look. [lessons.md](references/lessons.md) holds what users corrected before; it beats the other pages.

| When | Extra specialist |
|---|---|
| it should be funny | [comedy-writer](agents/comedy-writer.md) with the storytelling-agent |
| 3D scenes, or many camera moves | [cinematographer](agents/cinematographer.md) |
| characters act | [animation-director](agents/animation-director.md) |
| for a feed, or "boring", "more engaging" | [retention-editor](agents/retention-editor.md) |
| the user wants to post it | [packaging-agent](agents/packaging-agent.md) |
| script, board and finished video | critics, always a **new** agent: [story](agents/story-critic.md), [pictures](agents/picture-critic.md), [facts, people, rights](agents/care-critic.md) |

`uv run $S/critic.py C` measures what critics need: empty stretches, captions that run too fast, cuts that jump, sounds on the last word. At most two rounds of criticism for each gate.

## Genre and mode

Genre sets the priorities ([genres.md](references/genres.md)): `educational`, `cinematic`, `documentary`, `short-form`, `showcase` (software and products), `reference`, `character` (a cartoon story about a person).
Mode sets who decides: `auto`, `guided` (the user says yes to brief, story, cast and storyboard), `director` (the user leads). Switch at any time: `studio.py set C mode=guided`.

## Stages

`uv run $S/studio.py new FOLDER NAME --genre G --mode M --format F` starts. `studio.py next C` always says what can start now; after a crash or in a new session, start with `studio.py status C`. Close a stage with `studio.py done C STAGE`: it checks the work and keeps a version.

| Stage | Specialist (read the page when you do the stage) | Result |
|---|---|---|
| brief | [creative-director](agents/creative-director.md) | what, for whom, one message, length |
| research | [research-agent](agents/research-agent.md) | claims with sources |
| story | [storytelling-agent](agents/storytelling-agent.md) | hook, arc, ending |
| cast | [character-agent](agents/character-agent.md), only with characters | one stored look per person; `video.py cast C` |
| cast, storyboard in 3D | [cartoon-3d-agent](agents/cartoon-3d-agent.md), when a 3D cartoon is wanted | a copy of `toon3d/` in the video folder |
| script | storytelling-agent | `lines` and `purpose` of every scene |
| voice | [voice-director](agents/voice-director.md) | `uv run $S/video.py voice C` |
| storyboard | [visual-director](agents/visual-director.md), [motion-graphics-agent](agents/motion-graphics-agent.md) | items and actions; `video.py board C`, open the picture |
| sound | [music-director](agents/music-director.md), [sound-design-agent](agents/sound-design-agent.md) | moods, sounds, palette |
| render, join | [video-editor](agents/video-editor.md) | `video.py record C` if there are recordings, then `render C`, `join C` |
| review | [quality-director](agents/quality-director.md), then the critics | `video.py qa C`, open **every** picture it names, fill in the review |
| deliver | video-editor | `video.py export C` (refused until the review has passed) |

Voice, storyboard and sound only need the script and cast: they can run side by side. For a long video give each to its own agent with the Agent tool: "Read SKILL_FOLDER/agents/X.md. Work on stage X of C. Change only the fields that page owns. Report what you decided." The settings file is one file: let such agents return their part as JSON and put it in yourself. For a short video do all the roles yourself; that is cheaper and just as good.

The settings language (scene types, items, actions, sounds, cast): [scenes.md](references/scenes.md). Examples that render: `examples/`.

## Change table

Change only the fields named here, run only the commands named here. Finished parts are kept by themselves. `SCENE` is the scene's `id` ("scene 4" is the fourth in the list). Work files are replaced freely; only exports are protected.

Vague wishes ("more engaging", "better"): watch it as a stranger, find the one or two weakest places, say which, and take those rows. "Render the final video": `studio.py status C`, then only what is open.

| Asked for | Who | Change | Run (`video.py`) |
|---|---|---|---|
| other, more cinematic, more funny music | music-director | `music`, `mood`, `intensity` | `join` `qa` |
| more, fewer, other sound effects (made by code; say so if "realistic" is asked) | sound-design-agent | `sounds`, `auto_sounds`, `ambience` | `join` `qa` |
| only the audio again | music + sound + voice | the three rows' fields | `voice` `render` `join` `qa` |
| slower, more natural, other voice | voice-director | `voice`, or `speed` / `pause` / `voice` of a line | `voice` `render` `join` `qa` |
| stronger hook or ending, simpler, funnier, more emotional | storytelling-agent, then visual-director | `lines` and `actions` of the scenes that need it, `mood` | `voice` `board SCENE` `render` `join` `qa` |
| better scene 4 | visual-director, motion-graphics-agent | only that scene | `board SCENE` `render` `join` `qa` |
| better or fewer animations | motion-graphics-agent | `items`, `edges`, `actions` | `board` `render` `join` `qa` |
| transitions | video-editor | `transition` | `render` `join` `qa` |
| whole look (documentary, or like a reference: measure it first) | visual-director | `style`, `grade`, items, transitions; for a documentary also `music.palette` and `voice` | `board` `render` `join` `qa` |
| more expressive character | character-agent | `feel`, `pose`, `say`, `focus` actions | `board` `render` `join` `qa` |
| second version with another story; other story, same character | storytelling-agent | `studio.py copy C NEWNAME`, keep `cast` as it is | all stages from story |
| Hindi or Hinglish version | voice-director | `studio.py copy C NEWNAME`; Hindi voices, `lines` / `say`, and every `"on"` word in actions and sounds | `board` `all` |
| 3D cartoon look | cartoon-3d-agent | `studio.py copy C NEWNAME`; every scene as a `toon3d` page | all stages from cast |
| other shape | visual-director | `studio.py copy C NEWNAME`; `format`, positions | `board` `all` |

Then `studio.py status C`: it names the stages and scenes that the change touched. Close them again; a new video always needs a new review.

## Rules

- Story before effects, meaning before animation, clarity before complexity. Facts are never bent for the story.
- Every scene has a purpose, every animation shows what the words mean, every effect has a reason. If not, take it out.
- Never say that a file, a check or a video exists before you have seen it. Never describe a reference you could not open.
- Never show what a product cannot do, never draw a fake screen of a real product (`panel` is for ideas only). Record it: [recording.md](references/recording.md).
- No password, key, private address or personal data in pictures, script or logs. Fake data only. Never film or change production.
- Real people: only as a drawn character, with consent, marked as fiction. No realistic picture or cloned voice of them, no humiliation. Photos stay on this computer. Details: character-agent.
- Only music, pictures and fonts you may use. No paid service, upload or publishing without a clear yes.
- Never overwrite a finished video (`--replace` only after a yes). Stop only programs you started.

## Report

Where the file is, its length, what you checked yourself, what could not be done. "Done" only after the review and the export passed. You cannot hear: say that the sound was measured, and ask the user to listen once.

Tools, other programs and their limits: [dependencies.md](references/dependencies.md). After a change to the scripts: `uv run $S/selfcheck.py`.
