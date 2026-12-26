"""What happens when: turns the "actions" of a scene into seconds. Motion graphics and sound effects both use this one list,
so a sound can never drift away from the thing it belongs to."""
import re

# verb: (seconds it takes, sound that comes with it, needs, what it means)
VERBS = {
    "show": (.6, "pop", "target", "the thing starts to exist"), "hide": (.5, None, "target", "it is gone"),
    "connect": (.8, "tick", "from to", "a relation appears"), "send": (1.2, "swish", "from to", "something travels from one thing to another"),
    "think": (2.0, "process", "target", "it is working"), "pulse": (.9, None, "target", "look here"),
    "focus": (1.0, None, "target", "the camera goes there, the rest steps back"), "wide": (1.0, None, "", "the camera shows everything again"),
    "change": (.6, "tick", "target label", "its text changes"), "mark": (.5, "chime", "target ok", "right or wrong"),
    "step": (.6, "tick", "target", "the next row of a list, timeline or panel"), "count": (1.6, "count", "target", "a number runs up"),
    "grow": (1.4, "swell", "target", "bars or a curve grow"), "move": (1.0, "swish", "target at", "it changes place"),
    "dim": (.6, None, "target", "it matters less now"), "undim": (.6, None, "target", "it matters again"),
    "feel": (.35, None, "target as", "the face changes"), "pose": (.4, None, "target as", "the body says it"), "hold": (.1, None, "target as", "takes something, or puts it away"), "say": (0, None, "target", "a character speaks"), "shake": (.5, None, "", "the picture jumps: a hit, a shout"),
    "gather": (2.0, "swell", "target", "loose particles become order"), "scatter": (1.6, "swish", "target", "order falls apart"),
}
KINDS = {  # kind: verbs that only make sense there
    "node": (), "text": (), "number": ("count",), "bars": ("grow",), "line": ("grow",), "timeline": ("step",), "list": ("step",),
    "panel": ("step",), "image": (), "particles": ("gather", "scatter"), "character": ("feel", "pose", "hold", "say"), "backdrop": (), "burst": ()}
FACES = ("neutral", "happy", "laugh", "angry", "furious", "surprised", "confused", "smug", "sad", "worried", "sleep")
POSES = ("idle", "point", "crossed", "shrug", "hips", "wave", "phone", "think", "cheer", "facepalm", "present", "stop")
PLACES = ("office", "restaurant", "street", "room", "bedroom", "stage", "rays")
PROPS = ("crown", "coffee", "chai", "phone", "briefcase", "none")
LOOK = {"build": ("slim", "medium", "broad"), "face": ("round", "oval", "square"), "beard": ("none", "stubble", "moustache", "goatee", "beard"), "glasses": ("none", "round", "square", "sun"), "brows": ("thin", "thick"),
        "hair.style": ("short", "side-part", "curly", "spiky", "long", "bun", "ponytail", "bald", "turban", "cap", "scarf"), "outfit.kind": ("tshirt", "shirt", "suit", "hoodie", "kurta", "dress")}
COLORS = ("skin", "eyes", "beardColor", "hair.color", "outfit.color", "outfit.accent", "outfit.legs")
ART = ("cartoon", "comic", "anime", "soft")
SHAPES = ("box", "pill", "circle", "iso")
ICONS = ("task", "spark", "tool", "search", "db", "doc", "person", "gear", "cloud", "check", "clock", "mail", "code", "globe", "chart", "lock",
         "chat", "phone", "play", "bolt", "heart", "star", "cube", "eye", "warn")
SOUNDS = ("pop", "tick", "click", "swish", "whoosh", "chime", "thud", "impact", "riser", "drop", "process", "count", "swell", "notify", "type", "mechanical", "heartbeat",
          "boing", "slide-up", "slide-down", "scratch", "rimshot", "sting", "footsteps", "door", "laugh", "gasp", "vanish", "ding")
BEDS = ("room", "wind", "rain", "hum", "night", "sea", "restaurant", "crowd", "office")
MOODS = ("calm", "curious", "explain", "tension", "reveal", "uplift", "resolve", "silence")


def when(s, a, rows, starts):
    """Second at which an action starts: its line, plus "part" (0 to 1 of the line) or "on" (a word in the line)."""
    i = a.get("line", 0)
    t = rows[i]["dur"] * a.get("part", 0)
    if a.get("on"):
        k = max(0, s["lines"][i].lower().find(a["on"].lower()))
        words = rows[i].get("words")  # heard by faster-whisper (align.py); without it: by the number of letters, good to about 0.3 s
        t = words[min(len(s["lines"][i][:k].split()), len(words) - 1)] if words else rows[i]["dur"] * k / len(s["lines"][i])
    return max(0, starts[i] + t + a.get("delay", 0))


def actions(s, rows, starts):
    out = [{**a, "t": round(when(s, a, rows, starts), 3), "d": a.get("seconds", VERBS[a["do"]][0])} for a in s.get("actions", [])]
    for a in out:
        if a["do"] == "say" and not a["d"]:  # a bubble stays as long as its line
            a["d"] = round(rows[a.get("line", 0)]["dur"] + .3, 3)
    return sorted(out, key=lambda a: a["t"])


def sounds(cfg, s, rows, starts, first):
    """[(second, sound, gain, why)] of one scene. Automatic ones come from the actions; quiet, and never two at the same moment."""
    own = [(when(s, c, rows, starts), c["sound"], c.get("gain", 0), c["why"]) for c in s.get("sounds", [])]
    auto = []
    if s.get("auto_sounds", cfg.get("auto_sounds", True)):
        tr = s.get("transition", "fade")
        if not first and tr not in ("fade", "cut", "dissolve", "fadeblack"):
            auto.append((0, "whoosh", -4, f"scene change ({tr})"))
        for a in actions(s, rows, starts) if s["type"] == "motion" else []:
            name = "thud" if a["do"] == "mark" and not a["ok"] else VERBS[a["do"]][1]
            if name and a.get("sound", True):
                auto.append((a["t"], name, 0, f'{a["do"]} {a.get("target") or a.get("from", "") + " to " + a.get("to", "")}'))
    out = list(own)
    for c in auto:
        if all(abs(c[0] - o[0]) >= .3 for o in out):
            out.append(c)
    return sorted(out)


def cast_problems(cast):
    """A character is stored once. For a real person the user must have said that it is all right, and the video says that it is fiction."""
    bad = []
    for i, p in cast.items():
        w, look = f'cast "{i}"', p.get("look", {})
        if not p.get("name") or not look:
            bad.append(f'{w} needs "name" and "look"')
        if "real_person" not in p:
            bad.append(f'{w}: say "real_person": true or false')
        if p.get("real_person") and p.get("consent") is not True:
            bad.append(f'{w} is a real person: ask the user if that person agrees, then set "consent": true')
        get = lambda k: look.get(k) if "." not in k else (look.get(k.split(".")[0]) or {}).get(k.split(".")[1])
        for k, ok in LOOK.items():
            if get(k) and get(k) not in ok:
                bad.append(f'{w}: look.{k} must be one of {", ".join(ok)}')
        for k in COLORS:
            if get(k) and not re.fullmatch(r"#[0-9a-fA-F]{6}", get(k)):
                bad.append(f"{w}: look.{k} must be a colour like #c68b5f")
        if p.get("art", "cartoon") not in ART:
            bad.append(f'{w}: art must be one of {", ".join(ART)}')
    return bad


def problems(cfg):
    bad = cast_problems(cfg["cast"])
    if cfg["music"].get("palette"):
        from score import PALETTES
        if cfg["music"]["palette"] not in PALETTES:
            bad.append(f'music.palette must be one of {", ".join(PALETTES)}')
    for s in cfg["scenes"]:
        w, n = f'scene "{s["id"]}"', len(s["lines"])

        def timed(x, what):
            i = x.get("line", 0)
            if not 0 <= i < n:
                return bad.append(f"{w}: {what} uses line {i}, but lines are 0 to {n - 1}")
            if x.get("on") and x["on"].lower() not in s["lines"][i].lower():
                bad.append(f'{w}: {what}: line {i} does not say "{x["on"]}"')
        if s.get("mood", "calm") not in MOODS:
            bad.append(f'{w}: mood must be one of {", ".join(MOODS)}')
        if not 0 <= s.get("intensity", .5) <= 1:
            bad.append(f"{w}: intensity is 0 to 1")
        for c in s.get("sounds", []):
            timed(c, "a sound")
            if c.get("sound") not in SOUNDS:
                bad.append(f'{w}: sound must be one of {", ".join(SOUNDS)}')
            if not c.get("why"):
                bad.append(f'{w}: sound "{c.get("sound")}" needs a "why": what on the screen makes it?')
        if s.get("ambience") and (s["ambience"].get("sound") not in BEDS or not s["ambience"].get("why")):
            bad.append(f'{w}: ambience needs "sound" ({", ".join(BEDS)}) and "why"')
        if s["type"] != "motion" or s.get("page") or s.get("hyperframes"):
            continue
        items = {}
        for it in s.get("items", []):
            k, i = it.get("kind", "node"), it.get("id", "")
            if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", i) or i in items:
                bad.append(f'{w}: item id "{i}" must be new and use a-z, 0-9 and -')
            items[i] = k
            if k not in KINDS:
                bad.append(f'{w}: item "{i}" kind must be one of {", ".join(KINDS)}')
            if it.get("icon") and it["icon"] not in ICONS:
                bad.append(f'{w}: item "{i}" icon must be one of {", ".join(ICONS)}')
            if it.get("shape", "box") not in SHAPES:
                bad.append(f'{w}: item "{i}" shape must be one of {", ".join(SHAPES)}')
            at = it.get("at", [.5, .5])
            if len(at) != 2 or not all(-1 <= v <= 2 for v in at):
                bad.append(f'{w}: item "{i}" at must be [x, y], 0 to 1 (a little less or more waits outside the picture)')
            need = {"text": "text", "number": "to", "bars": "data", "line": "data", "timeline": "rows", "list": "rows", "panel": "rows", "image": "file", "node": "label", "character": "cast", "backdrop": "place", "burst": "text"}.get(k)
            if need and need not in it:
                bad.append(f'{w}: item "{i}" ({k}) needs "{need}"')
            if k == "character" and it.get("cast") not in cfg["cast"]:
                bad.append(f'{w}: "{i}": "{it.get("cast")}" is not in the cast')
            for field, ok in (("place", PLACES), ("face", FACES), ("pose", POSES), ("prop", PROPS), ("art", ART)):
                if it.get(field) and it[field] not in ok:
                    bad.append(f'{w}: "{i}" {field} must be one of {", ".join(ok)}')
        if not items:
            bad.append(f"{w}: a motion scene needs items")
        for e in s.get("edges", []):
            bad += [f'{w}: an edge names "{e.get(k)}", which is not an item' for k in ("from", "to") if e.get(k) not in items]
        for a in s.get("actions", []):
            if a.get("do") not in VERBS:
                bad.append(f'{w}: "do" must be one of {", ".join(VERBS)}')
                continue
            what = f'action "{a["do"]}"'
            timed(a, what)
            bad += [f'{w}: {what} needs "{k}"' for k in VERBS[a["do"]][2].split() if k not in a]
            names = [a.get(k) for k in ("from", "to") if k in a] + (a["target"] if isinstance(a.get("target"), list) else [a["target"]] if "target" in a else [])
            for x in names:
                if x not in items:
                    bad.append(f'{w}: {what} names "{x}", which is not an item')
                elif any(a["do"] in v for v in KINDS.values()) and a["do"] not in KINDS.get(items[x], ()):
                    bad.append(f'{w}: "{a["do"]}" makes no sense for "{x}" ({items[x]})')
            ok = {"feel": FACES, "pose": POSES, "hold": PROPS}.get(a["do"])
            if ok and a.get("as") not in ok:
                bad.append(f'{w}: {a["do"]} as must be one of {", ".join(ok)}')
            if a["do"] == "connect" and not any((e["from"], e["to"]) == (a.get("from"), a.get("to")) for e in s.get("edges", [])):
                bad.append(f'{w}: connect {a.get("from")} to {a.get("to")}: add this edge to "edges" first')
        still = [i for i in range(n) if not any(a.get("line", 0) == i for a in s.get("actions", []))]
        if still:
            bad.append(f"{w}: nothing happens during line {', '.join(map(str, still))}. Show what the words mean, or join the lines")
    return bad
