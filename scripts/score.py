"""Original music that follows the story, composed by code. Every scene starts its own musical phrase exactly at the cut, in the same key,
so the music changes when the story changes. It is synthesised: good as a bed under a voice, not a recorded orchestra. For that, use
"music": {"file": ...} with a licence, and the prompt from `video.py sound`."""
import wave
from functools import lru_cache
import numpy as np

RATE = 32000  # enough for a background bed, and a third less work
PALETTES = {  # key, beats per minute, instruments
    "cinematic": ("min", 72, dict(strings=1, bass=.6, piano=.4, drone=.35, kick=.5)), "ambient": ("maj", 60, dict(pad=1, bell=.4, drone=.4)),
    "piano": ("maj", 70, dict(piano=1, pad=.3)), "documentary": ("min", 84, dict(pad=.7, piano=.5, bass=.4, pulse=.2)),
    "suspense": ("min", 76, dict(drone=1, strings=.5, pulse=.4, kick=.4)), "inspirational": ("maj", 96, dict(piano=.8, strings=.7, bass=.5, kick=.4, hat=.15)),
    "technology": ("min", 108, dict(pulse=.7, pad=.7, bass=.6, pluck=.4, hat=.3, kick=.3)), "corporate": ("maj", 104, dict(pluck=.8, pad=.5, bass=.5, kick=.4, hat=.25)),
    "minimal": ("maj", 80, dict(pad=.5, pluck=.4)), "energetic": ("maj", 124, dict(kick=.9, bass=.8, pluck=.8, hat=.5, pad=.4)),
    "educational": ("maj", 92, dict(pluck=.6, pad=.6, bell=.25, bass=.3)), "experimental": ("min", 88, dict(drone=.7, pulse=.6, bell=.5, hat=.2)),
    "comedy": ("maj", 116, dict(pizz=1, tuba=.8, bell=.25, hat=.2)), "drama-comedy": ("min", 100, dict(strings=.8, tuba=.6, pizz=.7, kick=.6)),
}
MAJ = {"I": (0, 4, 7), "ii": (2, 5, 9), "iii": (4, 7, 11), "IV": (5, 9, 12), "V": (7, 11, 14), "vi": (9, 12, 16), "bII": (1, 5, 8)}
MIN = {"i": (0, 3, 7), "iv": (5, 8, 12), "V": (7, 11, 14), "VI": (8, 12, 15), "VII": (10, 14, 17), "III": (3, 7, 10), "bII": (1, 5, 8), "I": (0, 4, 7)}
MOOD = {  # chords in major, chords in minor, usual intensity
    "calm": ("I IV", "i VI", .3), "curious": ("vi IV I V", "i VII VI VII", .42), "explain": ("I vi IV V", "i VI III VII", .38), "tension": ("vi ii vi iii", "i bII i V", .62),
    "reveal": ("IV V I I", "VI VII I I", .85), "uplift": ("I V vi IV", "VI VII i III", .75), "resolve": ("IV V I I", "iv VII III III", .5), "silence": ("I", "i", 0)}
ROOT = 50  # D
PAN = dict(piano=.42, pluck=.62, bell=.7, pulse=.36, hat=.6, pizz=.4, tuba=.55)


@lru_cache(None)
def tone(kind, midi, beats, bpm):
    s = beats * 60 / bpm
    f = 440 * 2 ** ((midi - 69) / 12)
    if kind in ("pad", "strings", "drone"):
        n, up = s + 1.2, 1.1 if kind != "strings" else .5
        t = np.arange(int(n * RATE)) / RATE
        harm = {"pad": (1, .3, .12), "strings": (1, .6, .42, .28, .18, .1), "drone": (1, .7, .2, .12)}[kind]
        vib = .0022 * np.sin(2 * np.pi * 5.1 * t) * np.minimum(1, t / 1.2) if kind == "strings" else 0
        x = sum(sum(a * np.sin(2 * np.pi * f * (h + 1) * (t * (1 + d) + vib / 5.1) + h + d * 900) for h, a in enumerate(harm)) for d in (-.0018, 0, .0021))
        return x * np.sin(np.clip(np.minimum(t / up, (n - t) / 1.2), 0, 1) * np.pi / 2) ** 2 * .3
    t = np.arange(int(min(3.5, max(.35, s * 1.6)) * RATE)) / RATE
    soft = np.minimum(1, t / .004)
    if kind == "piano": return sum(np.sin(2 * np.pi * f * h * (1 + .0004 * h * h) * t) * np.exp(-t * (1.1 + .9 * h)) / h ** 1.3 for h in range(1, 7)) * soft
    if kind == "pluck": return sum(np.sin(2 * np.pi * f * h * t) * np.exp(-t * (4 + 3 * h)) / h for h in range(1, 6)) * soft
    if kind == "pizz": return sum(np.sin(2 * np.pi * f * h * t) * np.exp(-t * (11 + 5 * h)) / h for h in range(1, 6)) * soft * 1.3
    if kind == "tuba": return np.tanh(1.6 * sum(np.sin(2 * np.pi * f * h * t) / h ** 1.2 for h in (1, 2, 3, 4))) * np.minimum(1, t / .025) * np.exp(-t * 6)
    if kind == "bell": return (np.sin(2 * np.pi * f * t + 1.4 * np.exp(-t * 4) * np.sin(2 * np.pi * f * 3.01 * t))) * np.exp(-t * 2.2) * soft
    if kind == "bass": return (np.sin(2 * np.pi * f * t) + .3 * np.sin(4 * np.pi * f * t)) * np.minimum(1, t / .02) * np.exp(-t * 1.6)
    if kind == "pulse": return sum(np.sin(2 * np.pi * f * h * t) / h for h in (1, 2, 3)) * np.exp(-t * 14) * np.minimum(1, t / .008)
    if kind == "kick": return np.sin(2 * np.pi * np.cumsum(42 + 80 * np.exp(-t * 35)) / RATE) * np.exp(-t * 9) * 1.5
    if kind == "hat":
        x = np.random.default_rng(1).standard_normal(len(t))
        return np.diff(x, prepend=0) * np.exp(-t * 55) * .4


def phrase(palette, mood, power, seconds, seed, last):
    """One scene of music, stereo, with a short tail that overlaps the next one."""
    key, bpm, band = PALETTES[palette]
    maj, minor, _ = MOOD[mood]
    names, table = (maj if key == "maj" else minor).split(), MAJ if key == "maj" else MIN
    beat, r = 60 / bpm, np.random.default_rng(seed)
    out = np.zeros((int((seconds + 1.5) * RATE), 2))

    def put(kind, midi, at, beats, g):
        x, i = tone(kind, midi, beats, bpm), int(at * RATE)
        if i >= len(out) or at >= seconds:
            return
        x, p = x[:len(out) - i] * g * band.get(kind, 0), PAN.get(kind, .5)
        out[i:i + len(x), 0] += x * (1 - p)
        out[i:i + len(x), 1] += x * p
    bars = int(np.ceil(seconds / (4 * beat)))
    shape = [int(v) for v in r.permutation(3)]
    for b in range(bars):
        at = b * 4 * beat
        chord = table[names[b % len(names)]] if not (last and b >= bars - 2) else table["I" if key == "maj" else "i"]  # home at the very end
        swell = power * (.75 + .25 * min(1, b / 3)) if mood in ("tension", "uplift") else power  # these two grow
        for j, c in enumerate(chord):
            for k in ("pad", "strings"):
                if k in band:
                    put(k, ROOT + c + (12 if k == "strings" and power > .6 and j == 2 else 0), at, 4, (.55 + .45 * swell) * (1 if j else .8))
        if "drone" in band and b % 2 == 0:
            put("drone", ROOT - 12, at, 8, .8)
        if swell >= .3:
            put("bass", ROOT - 12 + chord[0] % 12, at, 2, swell)
            if swell > .5:
                put("bass", ROOT - 12 + chord[0] % 12, at + 2.5 * beat, 1, swell * .8)
        for k, start in (("piano", .15), ("pluck", .15)):
            if k in band and swell >= start:
                steps = [0, 1.5, 3] if swell < .45 else [0, 1, 1.5, 2.5, 3] if swell < .7 else [i / 2 for i in range(8)]
                for n, q in enumerate(steps):
                    if n and r.random() < .16:  # breathe: never the same bar twice
                        continue
                    put(k, ROOT + 12 + chord[(shape[n % 3] + b) % 3], at + q * beat, 1.5, (.5 + .5 * swell) * r.uniform(.75, 1))
        if "pizz" in band:
            for q in (1, 2, 3) if swell < .5 else (.5, 1, 1.5, 2.5, 3, 3.5):
                put("pizz", ROOT + 12 + chord[int(r.integers(3))], at + q * beat, .5, r.uniform(.7, 1))
        if "tuba" in band:
            put("tuba", ROOT - 12 + chord[0] % 12, at, 1, .9)
            put("tuba", ROOT - 17 + chord[0] % 12, at + 2 * beat, 1, .8)
        if "bell" in band and (b % 2 or power > .6):
            put("bell", ROOT + 24 + chord[int(r.integers(3))], at + r.choice([1, 2, 2.5]) * beat, 2, .5)
        if "pulse" in band and swell >= .3:
            for i in range(8):
                put("pulse", ROOT + chord[0] % 12, at + i * beat / 2, .5, (.55 + .45 * (i % 2 == 0)) * swell)
        if "kick" in band and swell >= .5:
            for q in (0, 2) if swell < .8 else (0, 1, 2, 3):
                put("kick", 36, at + q * beat, 1, swell)
        if "hat" in band and swell >= .45:
            for i in range(8):
                put("hat", 80, at + i * beat / 2, .3, swell * (.5 + .5 * (i % 2)))
    if mood == "reveal":  # the moment itself: a full low chord with the cut
        for m in (ROOT - 24, ROOT - 12, ROOT - 5, ROOT):
            x = tone("strings", m, 4, bpm) * np.exp(-np.arange(len(tone("strings", m, 4, bpm))) / RATE * .8)
            x = np.concatenate([x[int(.35 * RATE):]])[:len(out)]
            out[:len(x)] += x[:, None] * .5
    t = np.arange(len(out)) / RATE
    env = np.clip(np.minimum(t / (.05 if mood == "reveal" else .35), (seconds + 1.5 - t) / 1.6), 0, 1)
    return out * env[:, None] * (.35 + .65 * power)


def compose(path, palette, sections):
    """sections: [(seconds, mood, intensity or None)]"""
    total = sum(s[0] for s in sections)
    out, at = np.zeros((int((total + 3) * RATE), 2)), 0.0
    for i, (sec, mood, power) in enumerate(sections):
        if mood != "silence":
            x, a = phrase(palette, mood, MOOD[mood][2] if power is None else power, sec, i + 11, i == len(sections) - 1), int(at * RATE)
            x = x[:len(out) - a]
            out[a:a + len(x)] += x
        at += sec
    n = int(1.8 * RATE)  # one room around all instruments
    r = np.random.default_rng(8)
    ir = r.standard_normal((n, 2)) * np.exp(-np.arange(n) / RATE * 3.6)[:, None]
    ir = np.cumsum(ir, 0) * .02 + ir * .3  # darker
    size = 1 << int(np.ceil(np.log2(len(out) + n)))
    for c in (0, 1):
        f = np.fft.rfft(out[:, c], size)
        wet = np.fft.irfft(f * np.fft.rfft(ir[:, c] / np.sqrt((ir[:, c] ** 2).sum()), size), size)[:len(out)]
        out[:, c] = out[:, c] + .32 * wet
    out = np.tanh(out / (np.percentile(np.abs(out), 99.8) + 1e-9) * .75)[:int(total * RATE)] * .8
    with wave.open(str(path), "wb") as w:
        w.setparams((2, 2, RATE, 0, "NONE", ""))
        w.writeframes((out * 32767).astype("<i2").tobytes())


def prompt(palette, sections, names):
    """Words for a music generator or a human composer, when the built-in music is not enough."""
    key, bpm, band = PALETTES[palette]
    at, rows = 0, []
    for (sec, mood, power), n in zip(sections, names):
        rows.append(f"{at // 60:.0f}:{at % 60:04.1f} {n}: {mood}, intensity {int(100 * (MOOD[mood][2] if power is None else power))}%")
        at += sec
    return (f"Instrumental {palette} underscore for a narrated video, {at:.0f} seconds, D {'major' if key == 'maj' else 'minor'}, {bpm} BPM. Instruments: {', '.join(sorted(band, key=band.get, reverse=True))}. "
            "No vocals, no lead melody in the range of the voice (200-3000 Hz kept thin). Original; do not imitate an existing song. Follow these moments:\n  " + "\n  ".join(rows))
