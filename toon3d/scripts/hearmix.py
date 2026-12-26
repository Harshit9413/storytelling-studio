"""What a listener gets from the finished mix: hearmix.py [START END ...] (seconds). Also voice level against everything else in that part."""
import sys, wave, numpy as np
from pathlib import Path
from studio3d_core import CFG
from faster_whisper import WhisperModel, decode_audio
m = WhisperModel("large-v3-turbo", device="cpu", compute_type="int8", cpu_threads=8)
a = decode_audio(f"scenes/{Path(CFG).stem}/final.mp4"); v = [float(x) for x in sys.argv[1:]] or [0, len(a) / 16000]
def lay(k):
    w = wave.open(f"layers/{k}.wav"); s = w.getframerate(); return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float).reshape(-1, w.getnchannels()).mean(1) / 32768, s
L = {k: lay(k) for k in ("dialogue", "narration", "music", "effects", "transitions", "ambience")}
def lev(ks, b, e):
    n = min(len(L[k][0]) for k in ks); s = L[ks[0]][1]; x = sum(L[k][0][:n] for k in ks)[int(b * s):int(e * s)]; h = s // 20; r = np.sqrt((x[:len(x) // h * h].reshape(-1, h) ** 2).mean(1)); return 20 * np.log10(np.percentile(r, 85) + 1e-6)
for b, e in zip(v[::2], v[1::2]):
    t = " ".join(s.text for s in m.transcribe(a[int(b * 16000):int(e * 16000)], language="hi", beam_size=1)[0])
    print(f"{b}-{e}: voice {lev(('dialogue', 'narration'), b, e):.1f} dB, rest {lev(('music', 'effects', 'transitions', 'ambience'), b, e):.1f} dB | {t}")
