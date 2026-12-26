"""Which lines were understood, how long, how high the voice is. Uses the better Whisper model, and stores its word times for the studio."""
import json, sys, wave
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path.home() / ".claude/skills/storytelling-studio/scripts"))
import align
from studio3d_core import CFG
from common import load, said
from faster_whisper import WhisperModel
cfg, T = load(R / CFG), json.loads((R / f"audio/timings-{Path(CFG).stem}.json").read_text())
m = WhisperModel("deepdml/faster-whisper-large-v3-turbo-ct2", device="cpu", compute_type="int8", local_files_only=True, cpu_threads=5)
def pitch(x, sr):
    out = []
    for i in range(0, len(x) - 1200, 600):
        f = x[i:i + 1200] - x[i:i + 1200].mean()
        if np.sqrt((f ** 2).mean()) < .03: continue
        a = np.correlate(f, f, "full")[1199:]; lo, hi = sr // 350, sr // 70; k = lo + a[lo:hi].argmax()
        if a[k] > .5 * a[0]: out.append(sr / k)
    return np.median(out) if out else 0
for s in [x for x in cfg["scenes"] if len(sys.argv) < 2 or x["id"] in sys.argv[1:]]:
    for i, r in enumerate(T[s["id"]]):
        f = R / "audio" / r["file"]
        with wave.open(str(f)) as w: x, sr = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768, w.getframerate()
        parts, _ = m.transcribe(str(f), language="hi", word_timestamps=True, condition_on_previous_text=False)
        h = [(w.word.strip(), float(w.start), float(w.end)) for p in parts for w in p.words]
        words, ok = align.fit(said(cfg, s, i), r["dur"], h)
        f.with_suffix(".words.json").write_text(json.dumps({"words": words, "heard": ok, "sounds_like": " ".join(q[0] for q in h)}, ensure_ascii=False))
        print(f'{s["id"]:<10}{i} {s["delivery"][i].get("by", "narrator"):<9}{r["dur"]:5.2f}s {pitch(x, sr):4.0f}Hz peak {abs(x).max():.2f} {ok:.2f} | {r["text"]} | {" ".join(q[0] for q in h)}')
