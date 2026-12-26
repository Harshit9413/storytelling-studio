"""Every sound layer as its own file, as long as the video, so it can be mixed again: layers/*.wav"""
import json, re, subprocess, wave
import numpy as np
from studio3d_core import CFG, load
import sfx, cues
from build import plan
from common import folder, timings
from pathlib import Path
cfg = load(CFG); T = timings(cfg); I = json.loads((Path("scenes") / cfg["name"] / "index.json").read_text()); L = Path("layers"); L.mkdir(exist_ok=True)
total = I[-1]["start"] + I[-1]["len"]; sr = 24000; two = {"dialogue": np.zeros(int(total * sr) + sr), "narration": np.zeros(int(total * sr) + sr)}; spans = []; hits = {"effects": [], "transitions": []}; beds = []
for n, (x, s) in enumerate(zip(I, cfg["scenes"])):
    for t, r, h in zip(x["lines"], T[s["id"]], s["delivery"]):
        with wave.open(str(Path("audio") / r["file"])) as w: a = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768
        k = "dialogue" if h.get("by") else "narration"; two[k][int(t * sr):int(t * sr) + len(a)] += a; spans.append((t, t + r["dur"], h.get("by", "narrator"), r["text"]))
    _, starts, _, _ = plan(cfg, s, T[s["id"]])
    for t, *c in cues.sounds(cfg, s, T[s["id"]], starts, n == 0): hits["transitions" if c[0] in ("whoosh", "swish") else "effects"].append((x["start"] + t, *c))
    if s.get("ambience"): beds.append((x["start"], x["len"], s["ambience"]["sound"], s["ambience"].get("gain", -38)))
for k, a in two.items():
    with wave.open(str(L / f"{k}.wav"), "wb") as w: w.setparams((1, 2, sr, 0, "NONE", "")); w.writeframes((np.clip(a[:int(total * sr)], -1, 1) * 32767).astype("<i2").tobytes())
sfx.stem(L / "effects.wav", total, hits["effects"], []); sfx.stem(L / "transitions.wav", total, hits["transitions"], []); sfx.stem(L / "ambience.wav", total, [], beds)
m = next((Path("audio") / f"stems-{cfg['name']}").glob("music-*.wav")); I_ = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", subprocess.run(["ffmpeg", "-hide_banner", "-i", str(m), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr)[-1])
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(m), "-af", f"volume={cfg.get('music', {}).get('loudness', -29) - I_:.2f}dB", str(L / "music.wav")], check=True)  # as loud as in the video
over = [(a[3], b[3]) for a, b in zip(spans, spans[1:]) if b[0] < a[1]]; late = [s for s in spans if s[1] > total]
print(f"layers: {total:.2f}s; lines that overlap: {over or 'none'}; lines cut off at the end: {late or 'none'}")
