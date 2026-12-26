"""Sound effects made by code (nobody else owns them), and one stem for the whole video placed by cues.sounds()."""
import wave
from functools import lru_cache
import numpy as np

RATE = 48000
# loudest point of each sound in dB; the voice peaks near -3
LEVEL = {"pop": -21, "tick": -26, "click": -23, "swish": -24, "whoosh": -17, "chime": -20, "thud": -15, "impact": -10, "riser": -18, "drop": -13, "process": -29, "count": -27,
         "swell": -23, "notify": -19, "type": -25, "mechanical": -21, "heartbeat": -14, "boing": -16, "slide-up": -20, "slide-down": -18, "scratch": -15, "rimshot": -13, "sting": -13,
         "footsteps": -20, "door": -15, "laugh": -19, "gasp": -20, "vanish": -17, "ding": -18}


def _t(s):
    return np.arange(int(s * RATE)) / RATE


def _noise(s, lo, hi, seed=1):
    n = int(s * RATE)
    f = np.fft.rfft(np.random.default_rng(seed).standard_normal(n))
    q = np.fft.rfftfreq(n, 1 / RATE)
    f *= 1 / (1 + (lo / np.maximum(q, 1)) ** 4) / (1 + (q / hi) ** 4)
    x = np.fft.irfft(f, n)
    return x / np.abs(x).max()


def _glide(f):
    return np.sin(2 * np.pi * np.cumsum(f) / RATE)


def _hits(times, one, total):
    out = np.zeros(int(total * RATE) + len(one))
    for t, g in times:
        i = int(t * RATE)
        out[i:i + len(one)] += one * g
    return out


def _sweep(s, lo, hi, up=None):
    """Noise whose colour moves, for air sounds."""
    t = _t(s)
    k = t / s if up else np.sin(np.pi * t / s)
    a, b = _noise(s, lo, lo * 3, 2), _noise(s, hi / 3, hi, 3)
    return a * (1 - k) * .8 + b * k


@lru_cache(None)
def make(name):
    t = _t
    if name == "pop": x = _glide(420 + 500 * np.exp(-t(.09) * 60)) * np.exp(-t(.09) * 45)
    elif name == "tick": x = np.sin(2 * np.pi * 2100 * t(.04)) * np.exp(-t(.04) * 140) + .4 * _noise(.04, 2000, 9000) * np.exp(-t(.04) * 200)
    elif name == "click": x = _noise(.05, 900, 6000) * np.exp(-t(.05) * 160) + .5 * np.sin(2 * np.pi * 320 * t(.05)) * np.exp(-t(.05) * 90)
    elif name == "swish": x = _sweep(.5, 500, 5000) * np.sin(np.pi * t(.5) / .5) ** 2
    elif name == "whoosh": x = _sweep(.8, 180, 4000) * np.sin(np.pi * (t(.8) / .8) ** .7) ** 2
    elif name in ("chime", "ding"): x = sum(np.sin(2 * np.pi * f * t(1.4)) * np.exp(-t(1.4) * d) * g for f, d, g in (((880, 4, 1), (1318.5, 5, .7), (1760, 7, .3)) if name == "chime" else ((2093, 5, 1), (5600, 9, .3))))
    elif name == "notify": x = _hits([(0, 1), (.13, 1)], np.sin(2 * np.pi * 1046 * t(.4)) * np.exp(-t(.4) * 11), .2)
    elif name == "thud": x = _glide(60 + 90 * np.exp(-t(.4) * 30)) * np.exp(-t(.4) * 11) + .15 * _noise(.4, 60, 700) * np.exp(-t(.4) * 25)
    elif name == "impact": x = _glide(38 + 70 * np.exp(-t(2.2) * 18)) * np.exp(-t(2.2) * 2.4) + .3 * _noise(2.2, 40, 900) * np.exp(-t(2.2) * 5) + .12 * _noise(2.2, 1000, 6000, 4) * np.exp(-t(2.2) * 12)
    elif name == "riser": x = (_sweep(2, 300, 7000, 1) + .3 * _glide(110 * 2 ** (t(2) * .9))) * (t(2) / 2) ** 2.2
    elif name == "drop": x = _glide(200 * np.exp(-t(1.2) * 2.2) + 32) * np.exp(-t(1.2) * 2.5)
    elif name == "process": x = _hits([(i * .13, .5 + .5 * ((i * 7) % 5) / 5) for i in range(14)], np.sin(2 * np.pi * 1250 * t(.05)) * np.exp(-t(.05) * 90), 1.9)
    elif name == "count": x = _hits([(1.4 * (i / 26) ** 1.5, .8) for i in range(26)], np.sin(2 * np.pi * 1700 * t(.03)) * np.exp(-t(.03) * 170), 1.5)
    elif name == "swell": x = sum(np.sin(2 * np.pi * f * t(1.5)) for f in (261.6, 392, 523.3)) * np.sin(np.pi * (t(1.5) / 1.5) ** 1.6) ** 2
    elif name == "type": x = _hits([(i * .085 + .02 * ((i * 5) % 3), .6 + .1 * (i % 4)) for i in range(11)], _noise(.03, 1200, 7000) * np.exp(-t(.03) * 190), 1)
    elif name == "mechanical": x = _hits([(0, 1), (.12, .6), (.3, .9)], _noise(.12, 300, 3500) * np.exp(-t(.12) * 45) + .5 * np.sin(2 * np.pi * 190 * t(.12)) * np.exp(-t(.12) * 40), .5)
    elif name == "heartbeat": x = _hits([(0, 1), (.28, .7), (1, 1), (1.28, .7)], _glide(44 + 30 * np.exp(-t(.3) * 30)) * np.exp(-t(.3) * 14), 1.5)
    # comedy
    elif name == "boing": x = _glide(190 + 120 * np.exp(-t(.9) * 2) * np.sin(2 * np.pi * 13 * t(.9) * (1 + t(.9) * .4))) * np.exp(-t(.9) * 4)
    elif name in ("slide-up", "slide-down"):
        q = t(.7) / .7 if name == "slide-up" else 1 - t(.7) / .7
        x = _glide(500 * 2 ** (q * 1.6) + 12 * np.sin(2 * np.pi * 7 * t(.7))) * np.sin(np.pi * t(.7) / .7) ** .5
    elif name == "scratch": x = _noise(.55, 500, 6000) * np.abs(np.sin(2 * np.pi * (3.5 * t(.55)) ** 1.3)) * np.exp(-t(.55) * 3)
    elif name == "rimshot":
        snare = _noise(.2, 700, 8000) * np.exp(-t(.2) * 28) + .6 * np.sin(2 * np.pi * 200 * t(.2)) * np.exp(-t(.2) * 35)
        x = _hits([(0, .8), (.17, .8)], snare, .3)
        c = _hits([(.42, 1)], .55 * _noise(1.1, 3500, 13000, 5) * np.exp(-t(1.1) * 4), .5)
        x = np.pad(x, (0, max(0, len(c) - len(x)))) + c
        x[int(.42 * RATE):int(.42 * RATE) + len(t(.3))] += _glide(55 + 60 * np.exp(-t(.3) * 30)) * np.exp(-t(.3) * 12)
    elif name == "sting":  # three falling dramatic chords
        x = np.zeros(int(2.2 * RATE))
        for i, r in enumerate((220, 207.7, 174.6)):
            d = t(.45 if i < 2 else 1.2)
            y = sum(sum(np.sin(2 * np.pi * r * m * h * d) / h for h in (1, 2, 3, 4)) for m in (1, 1.2, 1.414)) * np.minimum(1, d / .015) * np.exp(-d * (3 if i < 2 else 2))
            x[int(i * .42 * RATE):][:len(y)] += y
    elif name == "footsteps": x = _hits([(i * .36, .8 + .2 * (i % 2)) for i in range(5)], _noise(.12, 90, 1400) * np.exp(-t(.12) * 45), 1.7)
    elif name == "door": x = _hits([(0, .35), (.1, 1)], _noise(.4, 50, 900) * np.exp(-t(.4) * 16) + _glide(70 + 40 * np.exp(-t(.4) * 30)) * np.exp(-t(.4) * 13), .3)
    elif name == "laugh":  # cartoon "ha ha", not a real crowd
        x = np.zeros(int(1.7 * RATE))
        for v in range(7):
            f0, r = 150 + 38 * v, np.random.default_rng(v)
            for i in range(6):
                d, s = t(.13), int((.04 * r.random() + i * .2 + .03 * v) * RATE)
                p = f0 * (1.15 - .04 * i)
                y = sum(np.sin(2 * np.pi * p * h * d) * np.exp(-((p * h - 800) / 500) ** 2) for h in range(1, 12)) * np.sin(np.pi * d / .13) + .05 * _noise(.13, 800, 5000, v)
                x[s:s + len(y)] += y[:len(x) - s]
    elif name == "gasp": x = _noise(.5, 700, 5500) * (t(.5) / .5) ** 1.3 * np.minimum(1, (.5 - t(.5)) / .05)
    elif name == "vanish": x = _glide(300 * 2 ** (t(.5) * 5)) * np.exp(-t(.5) * 5) + .6 * _noise(.5, 800, 8000) * np.exp(-t(.5) * 9)
    else: raise KeyError(name)
    n = min(len(x), 240)
    x = x.copy()
    x[-n:] *= np.linspace(1, 0, n)
    return x / np.abs(x).max() * 10 ** (LEVEL[name] / 20)


def bed(name, s):
    """Quiet surroundings under a whole scene."""
    t, slow = _t(s), lambda f, p=0: .5 + .5 * np.sin(2 * np.pi * f * _t(s) + p)
    if name == "room": x = _noise(s, 40, 300)
    elif name == "hum": x = np.sin(2 * np.pi * 60 * t) + .5 * np.sin(2 * np.pi * 120 * t) + .5 * _noise(s, 80, 500)
    elif name == "wind": x = _noise(s, 150, 700) * (.3 + .7 * slow(.13) * slow(.07, 1))
    elif name == "rain": x = _noise(s, 900, 9000) + .5 * _noise(s, 200, 900, 7)
    elif name == "sea": x = _noise(s, 100, 1800) * (.15 + .85 * slow(.11) ** 2)
    elif name == "night": x = .25 * _noise(s, 60, 400) + .22 * np.sin(2 * np.pi * 4200 * t) * (np.sin(2 * np.pi * 17 * t) > .3) * (slow(.6) > .5)
    elif name in ("restaurant", "crowd", "office"):  # murmur: many voice-coloured noises that come and go; plus cups or keys
        x = sum(_noise(s, 180 + 90 * v, 700 + 260 * v, v) * np.clip(slow(1.7 + .37 * v, v) * slow(.31 + .07 * v, v * 2) * 1.6, 0, 1) for v in range(6))
        r = np.random.default_rng(3)
        if name != "crowd":
            d = _t(.25)
            one = np.sin(2 * np.pi * 3100 * d) * np.exp(-d * 26) if name == "restaurant" else make("type")[:int(.25 * RATE)] * 8
            for k in range(int(s * (.5 if name == "restaurant" else .8))):
                i = int(r.random() * max(1, len(x) - len(one)))
                x[i:i + len(one)] += one[:len(x) - i] * r.uniform(.15, .5)
    else: raise KeyError(name)
    f = min(int(.6 * RATE), len(x) // 2)
    x[:f] *= np.linspace(0, 1, f)
    x[-f:] *= np.linspace(1, 0, f)
    return x / np.abs(x).max()


def stem(path, seconds, cues, beds):
    """cues: [(second, sound, gain, why)]; beds: [(start, length, sound, dB)]. Returns False when there is nothing to hear."""
    if not cues and not beds:
        return False
    out = np.zeros((int(seconds * RATE) + RATE * 3, 2), np.float32)
    for i, (t, name, gain, _) in enumerate(cues):
        lead = 1.95 if name == "riser" else 0  # a riser ends at its moment
        x, a, pan = make(name) * 10 ** (gain / 20), int((t - lead) * RATE), .5 + .16 * ((i * 37 % 7) / 3 - 1)
        if a < 0:
            x, a = x[-a:], 0
        x = x[:len(out) - a]
        out[a:a + len(x), 0] += x * np.sqrt(2 * (1 - pan))
        out[a:a + len(x), 1] += x * np.sqrt(2 * pan)
    for a, s, name, db in beds:
        x = bed(name, s) * 10 ** (db / 20)
        i = int(a * RATE)
        out[i:i + len(x), 0] += x
        out[i + 0:i + len(x), 1] += np.roll(x, 900)
    out = np.clip(out[:int(seconds * RATE)], -.95, .95)
    with wave.open(str(path), "wb") as w:
        w.setparams((2, 2, RATE, 0, "NONE", ""))
        w.writeframes((out * 32767).astype("<i2").tobytes())
    return True
