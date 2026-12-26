"""Lip-sync track: sounds of the Devanagari words, laid between the measured word times, shut whenever the voice is silent. -> motion/speech.js, 60 values a second"""
import json, sys, wave
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path.home() / ".claude/skills/storytelling-studio/scripts"))
from studio3d_core import CFG
from common import load
V = {"अ": (.5, .1, 1), "आ": (.95, .15, 1.4), "इ": (.3, .85, .9), "ई": (.32, 1, 1.3), "उ": (.3, -.85, .9), "ऊ": (.28, -1, 1.3), "ए": (.48, .75, 1.2), "ऐ": (.62, .6, 1.3), "ओ": (.55, -.75, 1.2), "औ": (.68, -.55, 1.3), "ऑ": (.72, -.4, 1.2), "ऋ": (.3, .2, 1)}  # open, wide, length
MATRA = dict(zip("ािीुूेैोौॉृ", "आइईउऊएऐओऔऑऋ"))
C = {**{c: (0, 0, .75) for c in "पफबभम"}, **{c: (.14, .1, .7) for c in "वफ़"}, **{c: (.22, .3, .55) for c in "तथदधनलरसज़ज"}, **{c: (.25, -.45, .7) for c in "शषचछझ"}, **{c: (.32, .1, .55) for c in "कखगघहटठडढणयङञ"}}
def phones(w):
    out, i = [], 0
    while i < len(w):
        c = w[i]; nx = w[i + 1] if i + 1 < len(w) else ""
        if c in V: out.append((*V[c], 0))
        elif c in C:
            nukta = nx == "\u093c"; i += nukta; nx = w[i + 1] if i + 1 < len(w) else ""
            bite = 1 if c == "व" or (c == "फ" and (nukta or True)) else 0  # ph in these words is the f of "office", "famous"
            o = (.14, .1, .7) if c == "फ" else C[c]; out.append((*o, bite))
            if nx in MATRA: out.append((*V[MATRA[nx]], 0)); i += 1
            elif nx == "्": i += 1
            elif i + 1 < len(w) and w[i + 1:].strip("!?.,।…"): out.append((*V["अ"], 0))
        elif c in "ंँ" and out: out.append((.2, .1, .4, 0))
        i += 1
    return out or [(.3, 0, 1, 0)]
cfg = load(R / CFG); T = json.loads((R / f"audio/timings-{Path(CFG).stem}.json").read_text()); S = {}
for s in cfg["scenes"]:
    for r, h in zip(T[s["id"]], s["delivery"]):
        with wave.open(str(R / "audio" / r["file"])) as w: x, sr = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768., w.getframerate()
        n = int(r["dur"] * 60) + 2; e = np.array([np.sqrt((x[max(0, int((i / 60 - .012) * sr)):int((i / 60 + .012) * sr) + 1] ** 2).mean()) if i / 60 < r["dur"] else 0. for i in range(n)]); e /= np.percentile(e, 92) + 1e-6
        voiced = e > .07; op, wi, bi = np.zeros(n), np.zeros(n), np.zeros(n); say = h["say"].split(); st = r["words"]; starts = []
        for j, wd in enumerate(say):
            a, b = int(st[j] * 60), int((st[j + 1] if j + 1 < len(st) else r["dur"]) * 60); k = [i for i in range(max(0, a - 3), min(n, b)) if voiced[i]]
            if not k: starts.append(st[j]); continue
            a = max(a - 3, k[0]) if a - 3 > 0 else k[0]; b = k[-1] + 1; starts.append(round(a / 60, 3)); ph = phones(wd); L = np.array([p[2] for p in ph]); edge = a + (b - a) * np.r_[0, L.cumsum() / L.sum()]
            for p, q0, q1 in zip(ph, edge, edge[1:]): i0, i1 = int(round(q0)), max(int(round(q0)) + 1, int(round(q1))); op[i0:i1], wi[i0:i1], bi[i0:i1] = p[0], p[1], p[3]
        shut = op == 0; loud = np.clip(.45 + .65 * e, 0, 1.08); op = op * loud * voiced
        K = np.array([1, 2, 3, 2, 1]) / 9; f = lambda v: np.convolve(np.pad(v, 2, "edge"), K, "valid"); on = np.convolve(np.pad(voiced.astype(float), 4), np.ones(9) / 9, "valid"); op2 = f(op); op2[shut & voiced] *= .25  # lips really meet on p, b, m
        wide = f(f(wi)); g = lambda v: [round(float(q), 3) for q in v]
        # check: is the mouth open while there is sound, and shut while there is none?
        ok = ((op2 > .08) == (e > .25))[e > .25].mean(); quiet = (op2[e < .05] < .1).mean() if (e < .05).any() else 1
        print(f'{s["id"]:<10}{h.get("by", "narrator"):<9} open while loud {ok:4.0%}, shut in silence {quiet:4.0%}  {r["text"][:46]}')
        S[r["text"]] = {"by": h.get("by"), "words": starts, "open": g(op2), "wide": g(wide), "bite": g(f(bi)), "on": g(on), **({"quiet": 1} if h.get("quiet") else {})}
(R / "motion/speech.js").write_text("window.SPEECH = " + json.dumps(S, ensure_ascii=False) + ";")
