# 3D cartoon scenes

**In:** script, `cast`. **Out:** 3D scenes with talking characters. **Owns:** the `toon3d/` copy in the video folder. **Use when:** the user wants a 3D, Pixar-like or "real cartoon" comedy with 1-4 people. For drawn 2D friends stay with [character-agent](character-agent.md); its rules on consent, photos and the fiction label hold here too.

## Start

1. `studio.py new` as always, then copy `toon3d/motion`, `toon3d/scripts` and `toon3d/voice-refs` into the video folder. Work there, never in the skill.
2. Look at `toon3d/config/toon3d-demo.json`: two scenes that render; the second (`manager`) shows most of the props below. `export CFG=config/NAME.json`.
3. In `cast` use these ids; the body belongs to the id, the look to the record: `tall`, `short`, `boss` (belly, bald looks good), `guest` (hood, name badge with `name` and `badge`). Other bodies: a row in `BODY` in `motion/people.js`.
4. Every scene: `"page": "motion/office.html"`, `"captions": false` (the page draws them, word by word), first item `{"id": "set", "place": "office"}` or `"outside"`.

## Scene language (metres; feet at y 0; the camera looks from +z)

- Person: `{"id": "l", "cast": "tall", "at": [-0.62, -0.06], "pose": "type", "face": "serious"}`.
- `feel`: neutral serious happy laugh smug surprised confused sly worried bored angry shock proud.
- `pose`: idle type sit lounge announce hips present shrug crossed think cheer wave sip chat thumb facepalm slam folded salute tiptoe raise (toast) chaiwave. Sitting at a desk: villain point desk reach cupsit.
- `hold` with `"as": "gaze"`, `"to": [x, y, z]` or `"cam"`: where the person looks.
- `focus` = camera: `cam`, `look`, `fov`, `drift`; `"seconds": 0` is a cut. Also `move`, `pulse` (jump), `shake`, `show`, `hide`, `change`.
- Overlays: `kind` `big`, `tag`, `card`, `title`, `emoji`, `doc` (wildlife-film camera frame with REC), `reg` (list on paper, `"rows": [["Kaam", "❌"]]`).
- `"quiet": 1` on a narrator line that is already written big on the picture: no second caption.

## Props and gags

All with `{"do": "change", "target": NAME, "to": VALUE, "seconds": S}`; `seconds` .01 is at once. Person ids must be `l`, `a`, `b` (boss) for these.

| Name | What |
|---|---|
| `alarm`, `bars` | red alarm light; black cinema bars (0-1) |
| `bush` | leaves around the camera: .28 is peeking, 1 is gone |
| `front` 0, `bdesk` 1 | the two front desks away, the manager's desk and big chair in |
| `hide` | small plant that `l` and `a` hide behind (needs both) |
| `tumble` | paper tumbleweed rolls past, for an awkward silence |
| `pigeon`, `piglook` | pigeon: outside on `l`'s head, in the office on `b`'s shoulder; outside it looks at the neighbour (1), then at the camera (2) |
| `spinL` `spinA`, `offL` `offA` | empty chair spins; laptop screen is black |
| `poof` with `"at": [x, y, z]`, then `ID-on` 0 | the person vanishes in a cloud |
| `npcfreeze` | colleagues behind stop moving |
| `ID-ears`, `ID-tw`, `ID-steam`, `ID-cupf`, `b-fume` | ears grow, eye twitches, cup steams, cup forward and bigger so that it is seen, steam from the boss's ears |

## Timing and music of the joke

- Scene `"lead": 1.2`: seconds of pictures before the first line. Reach them with a negative `delay` on line 0 (`-3` = from the first picture).
- `"music": {"palette": "mix:documentary,comedy,suspense"}`: one palette per scene, in order.
- Scene `"music_cuts": [[line, word or part, seconds, delay]]`: silence for the punchline. After changing only the cuts, delete `audio/stems-*/music-*.wav` in the video folder before `join`, or the old music stays.
- Stages of a video with `lead`, `mix:` or cuts: `PY=scripts/desk.py scripts/v.sh status|done $CFG STAGE`, not `studio.py`.

## Order of work

`scripts/v.sh voice $CFG` (or `CFG=$CFG scripts/voices.sh`, see voice-director) · `PY=scripts/hear.py scripts/v.sh` (was every line understood; stores word times) · `scripts/v.sh voice $CFG` again · `PY=scripts/speech.py scripts/v.sh` (lip-sync) · `PY=scripts/preview.py scripts/v.sh SCENE 2` and open `storyboard/look-SCENE.png` · `scripts/v.sh render $CFG`, `join`, `qa` · `PY=scripts/layers.py scripts/v.sh` (each sound layer as a file) · `PY=scripts/hearmix.py scripts/v.sh` (is every line still understood over the music). Then review and export as always.

A slurred OmniVoice line: `SPEED=.92 CFG=$CFG scripts/voices.sh SEED SCENE-LINE` (normal 1.08; .9-.95 is clearer). Several takes: put them in `voices/cand/`, `PY=scripts/pick.py scripts/v.sh` writes what is heard in each.

After any new voice: `speech.py` again, or the mouths are wrong. `render` always with `scripts/v.sh`, not with the skill's own `video.py`: without the graphics chip it is six times slower.

## What went wrong before

- Too many browser windows filled the memory: `WORKERS` stays at 2.
- Hands went through a neighbour's jacket: look at every pose of people who stand closer than 0.7 m.
- Big titles touched the edge or covered a face: open the picture at full size.
- A short number was misheard over the music ("tees" as "das"): say "thirty", keep effects off the first syllable, check with `hearmix.py`.
- Rushed lines were the first complaint: slow the line down before adding effects, and keep effects off the line itself.
- A hand in a salute covered the eye, small cups were not seen: look at every new pose close up.
- Smoking or drinking as a joke: health sign on the wall, no pleasure in it.

**Good when:** the same faces and heights in every scene, lips closed on m, b, p, and the joke works with the sound off.
