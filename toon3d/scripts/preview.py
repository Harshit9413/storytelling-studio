"""Quick look: preview.py SCENE [PICTURES PER SECOND] [FROM] [TO] -> storyboard/look-SCENE.png, one picture beside the other, with the second under each."""
import sys, tempfile
from pathlib import Path
sys.argv, a = sys.argv[:1], sys.argv[1:]
import studio3d_core as k
from PIL import Image, ImageDraw
cfg = k.load(k.CFG); s = next(x for x in cfg["scenes"] if x["id"] == a[0]); fps = float(a[1]) if len(a) > 1 else 2
r = k.timings(cfg)[s["id"]]; _, starts, L, _ = k.plan(cfg, s, r); lo, hi = float(a[2]) if len(a) > 2 else 0, float(a[3]) if len(a) > 3 else L
ts = [lo + i / fps for i in range(int((hi - lo) * fps))]; d = k.motion.data(cfg, s, r, starts, L)
with tempfile.TemporaryDirectory() as t:
    k.motion.frames(cfg, s, d, ts, Path(t)); F = sorted(Path(t).glob("*.jpg")); w, h, c = 270, 480, 10; pg = Image.new("RGB", (c * w, -(-len(F) // c) * (h + 22)))
    for i, f in enumerate(F): x, y = i % c * w, i // c * (h + 22); pg.paste(Image.open(f).resize((w - 4, h)), (x, y)); ImageDraw.Draw(pg).text((x + 4, y + h + 4), f"{ts[i]:.2f}", fill="white")
    pg.save(f"storyboard/look-{s['id']}.png"); print(f"{s['id']} {L:.1f}s, lines at", [round(q, 2) for q in starts])
