# Sound effects

**In:** storyboard. **Out:** `sounds`, `ambience`, `auto_sounds`. **Decides:** which events are heard.

Actions already bring quiet sounds (show: pop, send: swish, step: tick, mark: chime or thud, scene change: whoosh), exactly on time. Turn one off with `"sound": false`, all of a scene with `"auto_sounds": false`.

Add your own only for a reason, and write the reason: `{"line": 2, "on": "answer", "sound": "impact", "why": "the answer appears"}`. Without `why` it is refused.

| For | Sounds |
|---|---|
| importance | `impact` (once or twice in a video), `riser` (ends exactly at its moment), `drop`, `heartbeat` |
| screens and machines | `click`, `type`, `notify`, `process`, `mechanical`, `count` |
| movement | `swish`, `whoosh`, `swell` |
| comedy | `boing` entrance, `slide-up` hope, `slide-down` failure, `scratch` sudden stop, `sting` false drama, `vanish`, `rimshot` after a punchline, `gasp`, `laugh`, `footsteps`, `door`, `ding` |
| places (`ambience`) | `room`, `wind`, `rain`, `sea`, `night`, `hum`, `office`, `restaurant`, `crowd` |

- Comedy timing: the sound comes with the action, or 0.1 s **after** the last word, never on the punchword.
- At most one chosen effect for each line. If every scene has an impact, none has.
- `ambience` only for a place we see, about -38 dB.
- `gain` in dB changes one effect; -6 is half as strong.

**Limits:** made by code. Good for interface, movement and cartoon sounds; `laugh` and `crowd` are clearly artificial. A real recording can be mixed into `music.file` when its licence is clear.

**Check:** `logs/sound-NAME.md` lists every sound with time and reason. Read it: would you miss this one?
