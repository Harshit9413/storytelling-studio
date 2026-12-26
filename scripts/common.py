"""Shared helpers: load and check the video settings file, timeline maths, ffmpeg calls."""
import hashlib, json, re, subprocess
from pathlib import Path

SIZES = {"16:9": (1920, 1080), "9:16": (1080, 1920), "1:1": (1080, 1080), "4:5": (1080, 1350)}  # or "1280x720"
# Where a recording sits in the frame: x, y, width, height. Captions go below it.
BOXES = {"16:9": (160, 64, 1600, 900), "9:16": (40, 330, 1000, 1130), "1:1": (40, 100, 1000, 780), "4:5": (40, 150, 1000, 980)}
CAPTION = {"16:9": (38, 18, 74), "9:16": (54, 250, 34), "1:1": (42, 40, 44), "4:5": (44, 60, 42)}  # letter size, space below, letters per row
TYPES = {"card", "web", "terminal", "clip", "motion"}
SOUND_ONLY = ("mood", "intensity", "sounds", "auto_sounds", "ambience", "purpose", "claims")  # changing these never makes a picture again
STYLE = {"bg": "#0c3a35", "dark": "#062421", "accent": "#D9A441", "text": "#ffffff", "muted": "#d5ece7", "font": "Noto Sans"}
GRADES = {  # the same look on every scene
    "none": "", "warm": "colorbalance=rm=.05:bm=-.05:rh=.03:bh=-.04", "cool": "colorbalance=rm=-.04:bm=.05:bh=.03",
    "film": "curves=preset=increase_contrast,eq=saturation=.88,vignette=PI/5,noise=alls=5:allf=t", "documentary": "eq=contrast=1.05:saturation=.8,vignette=PI/6",
    "noir": "hue=s=0,curves=preset=increase_contrast,vignette=PI/4"}
TRANSITIONS = ("fade", "cut", "dissolve", "fadewhite", "fadeblack", "slideleft", "slideright", "slideup", "slidedown", "wipeleft", "wiperight", "smoothleft", "smoothup", "circleopen", "zoomin")
GAP, LEAD, TAIL = 0.35, 0.4, 0.5  # seconds: after each line, before the first, after the last

# Things that must never be on screen. Fake addresses (example.com, .test) are fine.
SECRET = re.compile(
    r"sk-[A-Za-z0-9_-]{16,}|AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{30,}|xox[abprs]-[A-Za-z0-9-]{10,}|AIza[\w-]{30,}"
    r"|eyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]+|-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|(?<=://)[^\s:/@]+:[^\s@/]+(?=@)"
    r"|(?i:(?:password|passwd|secret|token|api[_-]?key)[\"']?\s*[=:]\s*[\"']?)[^\s\"',]{6,}"
    r"|[\w.+-]+@(?!(?:[\w-]+\.)*(?:example\.(?:com|org|net)|example|test|invalid|localhost)\b)[\w-]+(?:\.[\w-]+)+")


class Problem(Exception):
    """A mistake the user can fix; printed without a traceback."""


def layout(fmt):
    """Width, height, recording box and caption style. A custom "WIDTHxHEIGHT" borrows from the nearest known shape."""
    if fmt in SIZES:
        return (*SIZES[fmt], BOXES[fmt], CAPTION[fmt])
    m = re.fullmatch(r"(\d{3,4})x(\d{3,4})", str(fmt))
    W, H = map(int, m.groups()) if m else (0, 0)
    if not m or W % 2 or H % 2 or min(W, H) < 360 or max(W, H) > 3840:
        raise Problem(f'"format" must be one of {", ".join(SIZES)}, or like "1280x720" (even numbers, 360 to 3840)')
    near = min(SIZES, key=lambda k: abs(SIZES[k][0] / SIZES[k][1] - W / H))
    fx, fy = W / SIZES[near][0], H / SIZES[near][1]
    size, below, letters = CAPTION[near]
    return W, H, tuple(int(v * f) for v, f in zip(BOXES[near], (fx, fy, fx, fy))), (int(size * min(fx, fy)), int(below * fy), int(letters * fx / min(fx, fy)))


def contrast(a, b):
    def lum(h):
        c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        return sum(w * (x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4) for w, x in zip((.2126, .7152, .0722), c))
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + .05) / (y + .05)


def line_file(cfg, s, i):
    """Name of the WAV of a spoken line. It changes with the words, the voice and the delivery, so an old voice is never used."""
    v, how = cfg["voice"], s["delivery"][i]
    if how.get("file"):
        f = cfg["root"] / how["file"]
        return digest(how["file"], how.get("from"), how.get("to"), f.stat().st_mtime_ns if f.exists() else 0) + ".wav"
    return digest(said(cfg, s, i), v["engine"], how.get("voice", v["name"]), how.get("speed", v["speed"]), language(cfg, how)) + ".wav"


def language(cfg, how):
    """The line's own language; else the one its Kokoro voice was made for (hm_omega: Hindi); else the usual one."""
    name = how.get("voice", "")
    return how.get("lang") or ({"a": "en-us", "b": "en-gb", "h": "hi"}.get(name[:1]) if cfg["voice"]["engine"] == "kokoro" and name[2:3] == "_" else None) or cfg["voice"]["lang"]


def said(cfg, s, i):
    """What the voice gets: the line's own "say" (for example Devanagari for a Hinglish caption), or the text with the pronunciation list."""
    text = s["delivery"][i].get("say") or s["lines"][i]
    for a, b in cfg["voice"]["say"].items():
        text = text.replace(a, b)
    return text


def load(path):
    path = Path(path).resolve()
    try:
        cfg = json.loads(path.read_text("utf8"))
    except FileNotFoundError:
        raise Problem(f"settings file not found: {path}")
    except json.JSONDecodeError as e:
        raise Problem(f"{path.name} is not valid JSON: {e}")
    bad = []
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", cfg.get("name", "")):
        bad.append('"name" must use a-z, 0-9 and -')
    cfg.setdefault("format", "16:9")
    try:
        cfg["W"], cfg["H"], cfg["box"], cfg["cap"] = layout(cfg["format"])
    except Problem as e:
        bad.append(str(e))
    cfg["style"] = {**STYLE, **cfg.get("style", {})}
    cfg["voice"] = {"engine": "kokoro", "name": "af_heart", "speed": 1.0, "lang": "en-us", "say": {}, **cfg.get("voice", {})}
    cfg["music"] = {"file": None, "palette": None, "loudness": -30, "on": True, **cfg.get("music", {})}
    cfg["captions"] = cfg.get("captions", True)
    cfg["fps"] = int(cfg.get("fps", 30))
    cfg.setdefault("cast", {})
    if any(p.get("real_person") for p in cfg["cast"].values()):
        cfg["fiction_label"] = cfg.get("fiction_label") or "Fictional comedy"  # invented events of a real person are always marked
    ids = [s.get("id", "") for s in cfg.get("scenes", [])]
    if not ids:
        bad.append('"scenes" is empty')
    if len(set(ids)) != len(ids):
        bad.append("two scenes have the same id")
    if "REPLACE" in json.dumps(cfg):
        bad.append("the template still has REPLACE texts: fill them in with facts from the project")
    for s in cfg.get("scenes", []):
        w = f'scene "{s.get("id")}"'
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", s.get("id", "")):
            bad.append(f"{w}: id must use a-z, 0-9 and -")
        if s.get("type") not in TYPES:
            bad.append(f'{w}: type must be one of {", ".join(sorted(TYPES))}')
        raw = [x if isinstance(x, dict) else {"text": x} for x in s.get("lines", [])]  # a line is text, or {"text", "speed", "pause", "voice", "file"}
        s["lines"], s["delivery"] = [x.get("text") for x in raw], [{k: v for k, v in x.items() if k != "text"} for x in raw]
        n = len(raw)
        for i, how in enumerate(s["delivery"]):
            if extra := set(how) - {"speed", "pause", "voice", "file", "from", "to", "by", "say", "lang"}:
                bad.append(f"{w} line {i}: unknown {', '.join(sorted(extra))}")
            if how.get("by"):
                if how["by"] not in cfg["cast"]:
                    bad.append(f'{w} line {i}: "{how["by"]}" is not in the cast')
                how.update({k: v for k, v in cfg["cast"].get(how["by"], {}).items() if k in ("voice", "speed", "lang") and k not in how})
            if not .5 <= how.get("speed", 1) <= 2 or not 0 <= how.get("pause", 0) <= 10:
                bad.append(f"{w} line {i}: speed is 0.5 to 2, pause is 0 to 10 seconds")
            if how.get("file") and not (path.parent.parent / how["file"]).exists():
                bad.append(f"{w} line {i}: no voice file {how['file']}")
        if s.get("transition", "fade") not in TRANSITIONS:
            bad.append(f'{w}: transition must be one of {", ".join(TRANSITIONS)}')
        if not n or not all(isinstance(x, str) and x.strip() for x in s["lines"]):
            bad.append(f"{w}: needs at least one spoken line, and no empty lines")
        if s.get("type") == "card" and not s.get("title"):
            bad.append(f"{w}: a card needs a title")
        if s.get("type") == "terminal" and not s.get("commands"):
            bad.append(f'{w}: needs "commands"')
        for k in ("commands", "zoom", "highlight", "points"):
            for x in s.get(k, []):
                if isinstance(x, dict) and not 0 <= x.get("line", 0) < max(n, 1):
                    bad.append(f'{w}: {k} uses line {x["line"]}, but lines are 0 to {n - 1}')
                if k in ("zoom", "highlight") and not good_box(x.get("box")):
                    bad.append(f"{w}: {k} box must be [x, y, width, height], each a part of 1, inside the picture")
        if "crop" in s and not good_box(s["crop"]):
            bad.append(f"{w}: crop must be [x, y, width, height], each a part of 1, inside the picture")
    if cfg.get("grade", "none") not in GRADES:
        bad.append(f'"grade" must be one of {", ".join(GRADES)}')
    if not bad:
        import cues
        bad += cues.problems(cfg)
    if any(s.get("type") == "motion" for s in cfg.get("scenes", [])):
        for k in ("bg", "dark"):
            if contrast(cfg["style"]["text"], cfg["style"][k]) < 4.5:
                bad.append(f"style.text cannot be read on style.{k}: more contrast is needed")
    if bad:
        raise Problem(f"{path.name}:\n  - " + "\n  - ".join(bad))
    cfg["root"] = path.parent.parent
    return cfg


def good_box(b):
    return (isinstance(b, list) and len(b) == 4 and all(isinstance(v, (int, float)) for v in b)
            and min(b[:2]) >= 0 and min(b[2:]) > 0 and b[0] + b[2] <= 1.001 and b[1] + b[3] <= 1.001)


def digest(*parts):
    return hashlib.sha256(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()[:12]


def folder(cfg, name):
    p = cfg["root"] / name
    p.mkdir(parents=True, exist_ok=True)
    return p


def ffmpeg(*args):
    r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *map(str, args)], capture_output=True, text=True)
    if r.returncode:
        raise Problem("ffmpeg failed: " + r.stderr.strip()[-900:])


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)], capture_output=True, text=True)
    if r.returncode:
        raise Problem(f"cannot read {Path(path).name}: {r.stderr.strip()[:300]}")
    return json.loads(r.stdout)


def timings(cfg):
    f = cfg["root"] / "audio" / f"timings-{cfg['name']}.json"
    t = json.loads(f.read_text()) if f.exists() else {}
    for s in cfg["scenes"]:
        if [(x["text"], x["file"]) for x in t.get(s["id"], [])] != [(x, line_file(cfg, s, i)) for i, x in enumerate(s["lines"])]:
            raise Problem(f'the voice for scene "{s["id"]}" is missing or old: run the voice stage first')
    return t


def recording(cfg, s):
    """The video file of a scene, its line start times (or None) and its length."""
    f = cfg["root"] / (s.get("file") or f'recordings/{s["id"]}.mp4')
    if not f.exists():
        raise Problem(f'scene "{s["id"]}" has no recording yet ({f.name})')
    side = f.with_suffix(".json")
    marks = s.get("marks") or (json.loads(side.read_text()).get("marks") if side.exists() else None)
    if marks and len(marks) != len(s["lines"]):
        raise Problem(f'scene "{s["id"]}": {len(marks)} marks for {len(s["lines"])} lines. Record it again or fix "marks"')
    return f, marks, float(probe(f)["format"]["duration"])


def pauses(s):
    """Silence after each line: the wanted pause, or the usual gap."""
    return [how.get("pause", GAP if i + 1 < len(s["lines"]) else TAIL) for i, how in enumerate(s["delivery"])]


def timeline(durs, marks=None, length=0.0, cuts=(), gaps=None):
    """When each line starts, how long the scene is, and where the picture must wait for the voice.

    marks: where each line starts in the recording. If a line is spoken longer than its part of the
    recording, the last picture of that part is held, so voice and picture stay together.
    """
    gaps = gaps or [GAP] * (len(durs) - 1) + [TAIL]
    lost = lambda t: sum(max(0, min(t, b) - a) for a, b in cuts)
    if not marks:
        starts, t = [], LEAD
        for d, g in zip(durs, gaps):
            starts.append(t)
            t += d + g
        return starts, max(length - lost(length), t), []
    starts, holds, extra = [], [], 0.0
    ends = [*marks[1:], length]
    for i, (m, e, d) in enumerate(zip(marks, ends, durs)):
        t = m - lost(m) + extra
        starts.append(t)
        short = d + gaps[i] - ((e - lost(e)) - (m - lost(m)))
        if short > 0.02:
            holds.append((e, short))
            extra += short
    return starts, length - lost(length) + extra, holds


def chunks(text, start, dur, width):
    """Split one spoken line into captions of at most two rows; time follows the number of letters."""
    room, parts, cur = width * 2 - 6, [], ""
    for word in text.split():
        if cur and (len(cur) + 1 + len(word) > room or (len(cur) > width and cur[-1] in ".?!")):
            parts.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    parts.append(cur)
    if len(parts) > 1 and len(parts[-1]) < 12:  # no lonely last word
        words = " ".join(parts[-2:]).split()
        half = len(" ".join(words)) / 2
        k = next(i for i in range(1, len(words) + 1) if len(" ".join(words[:i])) >= half)
        parts[-2:] = [p for p in (" ".join(words[:k]), " ".join(words[k:])) if p]
    total, out, t = sum(map(len, parts)), [], start
    for p in parts:
        e = t + dur * len(p) / total
        out.append((t, e, p))
        t = e
    return out
