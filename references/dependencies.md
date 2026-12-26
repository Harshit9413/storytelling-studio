# What it needs, what else exists

`python3 scripts/detect.py PROJECT` shows what is here. Ask before you install anything.

| For | Tool | If it is missing |
|---|---|---|
| everything | `ffmpeg`, `ffprobe` 6 or newer with libass; [`uv`](https://docs.astral.sh/uv/) (brings Python and its packages) | system package manager |
| motion scenes | Google Chrome, or `uvx playwright install chromium` | stage stops and says so |
| voice | Kokoro files `kokoro-v1.0.onnx`, `voices-v1.0.bin` (340 MB) in `~/.cache/kokoro-onnx` or `KOKORO_DIR` | the voice stage prints the addresses; or Piper |
| exact word times, check of the voice, words of a reference | faster-whisper models `base.en` (English) and `base` (other languages), 145 MB each: `uv run --with faster-whisper python -c "from faster_whisper import WhisperModel as W; W('base.en'); W('base')"` | word times are estimated by letters; a note says so |
| `hyperframes` scenes | Node 22.19 or newer; `npx` fetches the tested version | use the built-in language or a `page` |
| `web` scenes | Node 20, Playwright in the project | `npm i -D playwright && npx playwright install chromium` |
| links as reference | `yt-dlp`, a current version | ask for the file |
| desktop, mobile recordings | `Xvfb`; `adb` or Xcode | |

Everything runs on this computer: no key, no cost, nothing is uploaded. `"engine": "none"` makes silent lines for a quick look at the timing; the quality check refuses such a video.

Set `style.font` to an installed font. Captions in other scripts need a font that has them (Noto Sans Devanagari for Hindi).

## Tools that were looked at (December 2026)

| Tool | Licence | Decision |
|---|---|---|
| [FFmpeg](https://github.com/FFmpeg/FFmpeg) | LGPL/GPL | **used** for every cut, mix and check |
| [faster-whisper](https://github.com/SYSTRAN/faster-whisper) | MIT | **used**: word times, voice check, reference words |
| [yt-dlp](https://github.com/yt-dlp/yt-dlp) | Unlicense | **used** for reference links the user may use |
| [HyperFrames](https://github.com/heygen-com/hyperframes) | Apache 2.0 | **used**, optional, for special scenes. Telemetry is switched off. Its cloud and HeyGen account are not used |
| [Animate](https://github.com/cth9191/animate) | MIT | not built in. Painted looks (paper, ink, riso, pixel): install it as its own skill; its MP4 comes in as a `clip` |
| [Blender](https://www.blender.org), Blender MCP | GPL / MIT | not built in: large install. Real 3D: render there, bring the MP4 in as a `clip` |
| [Remotion](https://github.com/remotion-dev/remotion), remocn, desktop-kit | special / MIT | not used: companies above a small size need a paid Remotion licence |
| [WhisperX](https://github.com/m-bain/whisperX) | BSD-2 | not needed: faster-whisper gives the word times; for several real speakers in one recording |
| [rea-video](https://github.com/JuneYaooo/rea-video) | Apache 2.0 | not needed for pace, cuts and colours; better if a video must be taken apart shot by shot |
| [ArtCraft](https://github.com/storytold/artcraft), Scarlet, Instagram Edits, OBS, [Tesseract](https://github.com/mirage-hq/Tesseract) | various | programs with their own window or project format; their MP4 comes in as a `clip` |
| [three.js](https://github.com/mrdoob/three.js) r159 | MIT | **used** in `toon3d/`, stored there; font Baloo 2 (OFL) |
| [OmniVoice](https://github.com/k2-fsa/OmniVoice) through [VoiceStudio](https://github.com/debpalash/VoiceStudio) | code Apache 2.0, **weights CC-BY-NC** | optional, natural Hindi; non-commercial videos only |
| Agent Reach, REA, T3 Code, OpenCode, Composio, Cua, craft-anything | various | not video tools |

## Not possible here

Realistic AI film, live-action shots, film-quality 3D (`toon3d/` makes simple 3D cartoon people), a recorded orchestra, sung music, voices with acted emotion. A paid or online generator can make some of them: only after a yes, never with a photo of a real person, and the file then comes in as `clip`, `image`, `music.file` or line `file`.
