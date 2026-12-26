"""Facts for the critics: critic.py CONFIG. Measured from the settings file and the voice times, before any render.
A note is a question, not a mistake: the critic looks and decides. In a 3D project: PY=scripts/desk.py scripts/v.sh critic CONFIG"""
import math, statistics, sys
import build, cues
from common import Problem, chunks, load, timings

FAST, WORD = 20, .05  # characters a second a caption can be read; a cut is a camera move shorter than this


def shots(acts):
    """Camera cuts of a 3D scene as (second, cam, look, fov)."""
    return [(a["t"], a["cam"], a["look"], a.get("fov", 34)) for a in acts if a["do"] == "focus" and a.get("cam") and a.get("look") and a["d"] <= WORD]


def jump(a, b):
    """Same subject, nearly the same angle and size: (degrees, size ratio), else None. The usual rule is 30 degrees."""
    if math.dist(a[2], b[2]) > .35:
        return None
    u, v = ([p - q for p, q in zip(s[1], s[2])] for s in (a, b))
    lu, lv = math.hypot(*u), math.hypot(*v)
    if not lu or not lv:
        return None
    deg = math.degrees(math.acos(max(-1, min(1, sum(x * y for x, y in zip(u, v)) / lu / lv))))
    size = [l * math.tan(math.radians(s[3]) / 2) for l, s in ((lu, a), (lv, b))]
    ratio = max(size) / min(size)
    return (deg, ratio) if deg < 30 and ratio < 1.35 else None


def scene(cfg, s, rows, starts, length, wait, at0=0.0):
    """(facts, notes) of one scene; at0 is its start, so that notes name the second of the video."""
    acts, notes = cues.actions(s, rows, starts), []
    news = sorted({0.0, *starts, *(a["t"] for a in acts if a["t"] < length)})
    gap, at = max((b - a, a) for a, b in zip(news, [*news[1:], length]))
    if gap > wait:
        notes.append(f"{gap:.1f} s without anything new from {at0 + at:.1f}")
    for i, (t, r) in enumerate(zip(starts, rows)):
        if cfg["captions"]:
            for a, b, text in chunks(r["text"], t, r["dur"], cfg["cap"][2]):
                if round(len(text) / max(.01, b - a)) > FAST:
                    notes.append(f'line {i}: caption runs at {len(text) / (b - a):.0f} characters a second (over {FAST}): "{text}"')
        words = r.get("words")
        if words:
            for c in s.get("sounds", []):
                x = cues.when(s, c, rows, starts)
                if t + words[-1] - .05 <= x < t + r["dur"] - .05:
                    notes.append(f'line {i}: sound "{c["sound"]}" falls on the last word')
    cut = shots(acts)
    for a, b in zip(cut, cut[1:]):
        if b[0] - a[0] < .05:
            continue  # the second replaces the first
        if j := jump(a, b):
            notes.append(f"cut at {at0 + b[0]:.1f}: same subject, only {j[0]:.0f} degrees and {j[1]:.2f}x size apart; looks like a jump")
        if a[1][2] * b[1][2] < 0:
            notes.append(f"cut at {at0 + b[0]:.1f}: camera goes to the other side")
    n = sum(len(r["text"].split()) for r in rows)
    talk = sum(r["dur"] for r in rows)
    return {"seconds": length, "talk": talk, "words": n, "first word": starts[0] if starts else length, "shots": [c[0] for c in cut]}, notes


def report(cfg):
    T, at, all_, out = timings(cfg), 0.0, [], []
    wait = 3 if cfg["H"] > cfg["W"] else 5
    for s in cfg["scenes"]:
        _, starts, L, _ = build.plan(cfg, s, T[s["id"]])
        f, notes = scene(cfg, s, T[s["id"]], starts, L, wait, at)
        out.append(f'{s["id"]}: {at:.1f}-{at + L:.1f} s, talk {f["talk"] / L:.0%}' + (f', {len(f["shots"])} camera cuts' if f["shots"] else ""))
        out += [f"  - {n}" for n in notes]
        all_.append((at, f)), (at := at + L)
    words, talk = sum(f["words"] for _, f in all_), sum(f["talk"] for _, f in all_)
    cuts = sorted({round(a, 2) for a, _ in all_} | {round(a + t, 2) for a, f in all_ for t in f["shots"] if t > .3})
    spans = [b - a for a, b in zip(cuts, [*cuts[1:], at])]
    head = [f'{cfg["name"]}: {at:.1f} s, {words} words ({words / talk * 60:.0f} a minute while speaking), first word at {all_[0][1]["first word"]:.1f} s',
            f"shots: {len(spans)}, middle {statistics.median(spans):.1f} s, longest {max(spans):.1f} s"]
    return head + out


def main(argv):
    if len(argv) != 1:
        sys.exit(__doc__)
    print("\n".join(report(load(argv[0]))))


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Problem as e:
        sys.exit(f"ERROR: {e}")
