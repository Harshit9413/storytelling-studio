"""The studio, but its hidden browser draws on the graphics chip (six times faster), with few windows (many fill the memory)."""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path.home() / ".claude/skills/storytelling-studio/scripts"))
import json
import build, score
_plan = build.plan
def plan(cfg, s, rows):
    """"lead" of a scene: seconds of pictures before its first line."""
    f, starts, L, holds = _plan(cfg, s, rows); d = s.get("lead", 0); return f, [t + d for t in starts], round((L + d) * cfg["fps"]) / cfg["fps"], holds
build.plan = plan
from common import Problem, load, timings
CFG = os.environ.get("CFG") or next((str(p) for p in sorted(Path("config").glob("*.json"))), "")
_c = json.loads(Path(CFG).read_text()) if CFG else {}; _p = _c.get("music", {}).get("palette") or ""
if _p.startswith("mix:"):  # "mix:documentary,comedy,...": every scene its own band; "music_cuts": [[line, word or part, seconds, delay]] is silence for the joke
    score.PALETTES[_p] = score.PALETTES["comedy"]; _ph, _co, mix = score.phrase, score.compose, _p[4:].split(",")
    score.phrase = lambda palette, mood, power, sec, seed, last: _ph(mix[(seed - 11) % len(mix)], mood, power, sec, seed, last)
    def compose(path, palette, sections):
        import wave, numpy as np
        _co(path, palette, sections); cfg = load(CFG); T = timings(cfg); I = json.loads((Path("scenes") / cfg["name"] / "index.json").read_text())
        with wave.open(str(path)) as w: x, r, n = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, 2).astype(float), w.getframerate(), w.getparams()
        t = np.arange(len(x)) / r
        for q, s in zip(I, cfg["scenes"]):
            for l, on, sec, *d in s.get("music_cuts", []):
                a = q["start"] + build.cues.when(s, {"line": l, "delay": d[0] if d else 0, **({"on": on} if isinstance(on, str) else {"part": on})}, T[s["id"]], plan(cfg, s, T[s["id"]])[1]); b = min(a + sec, q["start"] + q["len"])
                x *= (1 - np.clip(np.minimum((t - a) / .06, (b - t) / .12), 0, 1))[:, None]
        with wave.open(str(path), "wb") as w: w.setparams(n); w.writeframes(x.astype("<i2").tobytes())
    score.compose = compose
import motion, video
motion.browser = lambda p: p.chromium.launch(channel="chrome", args=["--use-angle=gl", "--enable-gpu", "--ignore-gpu-blocklist"])
motion.WORKERS = 2
