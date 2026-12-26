# The settings file

The whole video as data. `load` refuses mistakes and says where they are.

```json
{ "name": "my-video", "format": "16:9", "captions": true, "grade": "none",
  "style": { "bg": "#14213d", "dark": "#0b1222", "accent": "#fca311", "text": "#ffffff", "muted": "#b8c4dc", "font": "Noto Sans" },
  "voice": { "engine": "kokoro", "name": "af_heart", "speed": 1.0, "say": { "nginx": "engine x" } },
  "music": { "palette": "educational", "loudness": -30 },
  "cast": {}, "scenes": [] }
```

`music`: `palette` (made by code), or `"file": "audio/song.mp3"`, or `"on": false`. `voice.engine`: `kokoro`, `piper`, `none` (silent draft).

## Scene

`id`, `type`, `purpose`, `lines` are always needed. Also: `mood`, `intensity` 0-1, `transition` (how it comes in; the first scene starts at once unless it says `fade`), `sounds`, `ambience`, `claims`, `captions: false`.

A line is a text, or `{"text", "speed", "pause", "say", "voice", "by", "file", "from", "to", "lang"}`.

| Type | Use |
|---|---|
| `motion` | motion graphics, characters, photos |
| `card` | title, `subtitle`, up to 6 `points` |
| `web`, `terminal`, `clip` | real recordings: [recording.md](recording.md) |

## Time

Every action and every sound says when: `"line": 2` and one of `"on": "word"` (when that word is spoken), `"part": 0.5` (half of the line), nothing (start of the line). `"delay": 0.3` moves it (also minus). `"seconds"` changes how long it takes.

## Motion scene

`"title"` optional. Positions `at: [x, y]` are the middle of a thing, 0 to 1, inside the free area above the captions. `size` 1 is normal.
An item without a `show` action is there from the first picture. Later in the list is in front. `at` below 0 or above 1 waits outside: `move` lets it come in. `"over": true` allows it to cover others.

| `kind` | Needs | Options |
|---|---|---|
| `node` (default) | `label` | `icon`, `shape` box, pill, circle, iso (a 3D-looking block); `sub`, `color` |
| `text` | `text` | `accent: ["word"]`, `width`, `align` |
| `number` | `to` | `from`, `prefix`, `suffix`, `decimals`, `label` |
| `bars`, `line` | `data: [["2024", 12], ...]` | `width`, `height`, `suffix`, `highlight: 2` |
| `timeline` | `rows: [["1950", "Turing test"], ...]` | |
| `list`, `panel` | `rows: ["...", "..."]` | `panel` types code or commands; `label` |
| `image` | `file` | `full: true`, `move` in, out, left, right; `shade` 0-1; `width` |
| `particles` | | `count`, `width`, `height` |
| `character` | `cast` | `face`, `pose`, `flip`, `prop` crown, coffee, chai, phone, briefcase; `lie: true` (lies down, for a bed); `name` (tag), `outfit`, `art` |
| `backdrop` | `place` | office, restaurant, street, room, bedroom, stage, rays; `color`. First in the list |
| `burst` | `text` | comic star |

Icons: task spark tool search db doc person gear cloud check clock mail code globe chart lock chat phone play bolt heart star cube eye warn.

`edges`: `{"from", "to", "label", "bend": 0.2, "dashed": true}`. There and back: two edges, they bend apart.

| `do` | With | Shows |
|---|---|---|
| `show`, `hide`, `pulse`, `dim`, `undim` | `target` (one, or a list) | |
| `connect` | `from`, `to` | the edge draws itself (it must be in `edges`) |
| `send` | `from`, `to`, `label` | something travels |
| `think` | `target` | it works |
| `change` | `target`, `label` | new text |
| `mark` | `target`, `ok` | right or wrong |
| `step` | `target` | next row of list, timeline, panel (use it as often as there are rows) |
| `count`, `grow` | `target` | number, bars, line |
| `move` | `target`, `at` | a character walks |
| `gather`, `scatter` | `target` | particles |
| `focus`, `wide` | `target`, `zoom` / none | camera; `"keep": true` does not dim the rest |
| `shake` | | a hit |
| `feel` | `target`, `as` | neutral happy laugh angry furious surprised confused smug sad worried sleep |
| `pose` | `target`, `as`, `flip` | idle point crossed shrug hips wave phone think cheer facepalm present stop |
| `hold` | `target`, `as` | a prop, or none |
| `say` | `target`, `label` | speech bubble while the line is spoken |

## Cast

```json
"cast": { "rahul": { "name": "Rahul", "photo": "references/rahul.jpg", "real_person": true, "consent": true,
  "traits": ["always late", "acts like a CEO"], "art": "cartoon", "voice": "hm_omega", "speed": 1.1,
  "look": { "skin": "#c68b5f", "face": "oval", "build": "medium", "brows": "thick", "beard": "stubble", "glasses": "square",
    "hair": { "style": "side-part", "color": "#1c1714" }, "outfit": { "kind": "suit", "color": "#1f3b73", "accent": "#d4142a" } } } }
```

`face` round oval square · `build` slim medium broad · `hair.style` short side-part curly spiky long bun ponytail bald turban cap scarf · `beard` none stubble moustache goatee beard · `glasses` none round square sun · `brows` thin thick · `outfit.kind` tshirt shirt suit hoodie kurta dress · `art` cartoon comic anime soft (shaded, softer; still 2D).

A line `{"by": "rahul", "text": "..."}` uses his voice and moves his mouth.

## Own pages: canvas, SVG, WebGL, three.js

`{"id": "x", "type": "motion", "page": "motion/x.html", "lines": [...]}`. The page has `window.setup = async data => {}` (gets `W`, `H`, `style`, `stage`, `length`, `lines` with `start` and `dur`; may return a list of mistakes) and `window.seek = t => {}`, which draws second `t` and nothing else: no `Math.random()`, no clock. Libraries must lie beside the page. Sounds: `sounds`.

## HyperFrames

`{"id": "x", "type": "motion", "hyperframes": "motion/x", "lines": [...]}`. The folder is a HyperFrames project (`index.html`, `data-width`, `data-height` and `data-duration` as the scene; `npx -y hyperframes@0.10.70 init FOLDER --non-interactive --skip-skills --example blank` makes one). The studio writes `timing.js` into it: `<script src="timing.js"></script>` gives `TIMING.lines[i].start` and `TIMING.length`. If it is shorter than the scene, the last picture stays. Its own sound is not used. `npx hyperframes docs` explains the rest, and it has ready blocks for charts, maps and 3D.
