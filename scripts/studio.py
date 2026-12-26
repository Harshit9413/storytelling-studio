# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = ["pillow", "numpy", "soundfile", "kokoro-onnx", "faster-whisper", "playwright"]
# ///
"""The production desk: which stage is done, what a change touches, who does it next. video.py makes the media.

  uv run studio.py new       FOLDER NAME [--genre G] [--mode M] [--format F]   start a production
  uv run studio.py status    CONFIG            every stage: done, open, or to do again, and why
  uv run studio.py next      CONFIG            the stages that can start now (more than one: they can run side by side)
  uv run studio.py done      CONFIG STAGE [--user-ok] [--note "..."]           check a stage and close it; keeps a version
  uv run studio.py copy      CONFIG NEWNAME    another version (language, shape, story); the first one stays as it is
  uv run studio.py set       CONFIG genre=G | mode=M                           change the way of working at any time
  uv run studio.py decide    CONFIG "..."      write down a decision
  uv run studio.py versions  CONFIG            list the versions;  restore CONFIG NUMBER  brings the settings file back
  uv run studio.py reference FILE_OR_URL OUTDIR                                measure a reference video
"""
import argparse, json, re, shutil, sys, time
from pathlib import Path
from common import SOUND_ONLY, Problem, digest, load, timings

HERE = Path(__file__).resolve().parent
MODES = {"auto": "decide yourself, report the choices", "guided": "the user says yes to brief, story, cast and storyboard", "director": "the user leads; do what is asked and nothing more"}
GENRES = {  # starting values; everything can be changed in the settings file
    "educational": dict(palette="educational", voice="af_heart", speed=.98), "cinematic": dict(palette="cinematic", voice="am_michael", speed=.92, grade="film"),
    "documentary": dict(palette="documentary", voice="bm_george", speed=.95, grade="documentary"), "short-form": dict(palette="energetic", voice="af_bella", speed=1.08, format="9:16"),
    "showcase": dict(palette="technology", voice="af_heart", speed=1.0), "reference": dict(palette="minimal", voice="af_heart", speed=1.0),
    "character": dict(palette="comedy", voice="am_puck", speed=1.05, format="9:16")}
# stage: (specialist, needs, what it leaves behind)
STAGES = {
    "brief": ("creative-director", [], "planning/NAME-brief.md"), "research": ("research-agent", ["brief"], "planning/NAME-research.json"),
    "story": ("storytelling-agent", ["brief", "research"], "planning/NAME-story.md"), "cast": ("character-agent", ["brief"], "cast in the settings file"),
    "script": ("storytelling-agent", ["story"], "lines in the settings file"), "voice": ("voice-director", ["script", "cast"], "video.py voice"),
    "storyboard": ("visual-director, motion-graphics-agent", ["script", "cast"], "items, actions, transitions; video.py board"),
    "sound": ("music-director, sound-design-agent", ["script"], "moods, sounds, music"), "render": ("video-editor", ["voice", "storyboard"], "video.py record + render"),
    "join": ("video-editor", ["render", "sound"], "video.py join"), "review": ("quality-director", ["join"], "planning/NAME-review.json"), "deliver": ("video-editor", ["review"], "video.py export")}
MACHINE = ("voice", "render", "join", "deliver")  # their state is read from the files, nobody has to say "done"
ASK = ("brief", "story", "cast", "storyboard")  # guided and director mode: only with the user's yes
REVIEW = {  # check: who repairs it
    "message comes across": "storytelling-agent", "facts are right": "research-agent", "easy to follow": "storytelling-agent", "opening makes you stay": "storytelling-agent", "ending means something": "storytelling-agent",
    "every picture says what the voice says": "visual-director", "same look and same people everywhere": "visual-director", "animations can be understood": "motion-graphics-agent", "all text can be read": "motion-graphics-agent", "nothing is repeated for no reason": "visual-director",
    "voice is clear": "voice-director", "music stays under the voice": "music-director", "every effect has a reason": "sound-design-agent", "no clipping, voice and captions together": "video-editor",
    "transitions fit": "video-editor", "pace fits": "video-editor", "no black or missing part, file plays": "video-editor", "nothing private, false or hurtful": "care-critic", "somebody who did not make it has judged it": "showrunner"}

FORM = 'the form is ready to fill in. Run `video.py qa`, look at every picture, give each check "pass" or "fail" and the evidence, then say done again'


def files(cfg):
    p, n = cfg["root"] / "planning", cfg["name"]
    return {"brief": p / f"{n}-brief.md", "research": p / f"{n}-research.json", "story": p / f"{n}-story.md", "review": p / f"{n}-review.json", "state": p / f"{n}-state.json"}


def read(cfg):
    f = files(cfg)["state"]
    if not f.exists():
        raise Problem(f"this video has no production yet (no {f.name}). Start with: studio.py new")
    return json.loads(f.read_text("utf8"))


def write(cfg, st):
    f = files(cfg)["state"]
    f.with_suffix(".part").write_text(json.dumps(st, indent=1, ensure_ascii=False), "utf8")
    f.with_suffix(".part").replace(f)


def stages(st):
    return {k: ([d for d in v[1] if d != "cast" or st["genre"] == "character" or st.get("cast")]) for k, v in STAGES.items() if k != "cast" or st["genre"] == "character" or st.get("cast")}


def content(cfg, stage):
    """What a stage made, as {part: fingerprint}. Parts are scenes, so a change can be followed to one scene."""
    fs = files(cfg)
    if stage in ("brief", "research", "story", "review"):
        return {"file": digest(fs[stage].read_text("utf8"))} if fs[stage].exists() else {}
    if stage == "cast":
        return {k: digest(v, (cfg["root"] / v["photo"]).stat().st_mtime_ns if v.get("photo") and (cfg["root"] / v["photo"]).exists() else 0) for k, v in cfg["cast"].items()}
    words = ("id", "lines", "delivery")
    if stage == "script":
        return {s["id"]: digest([s[k] for k in words]) for s in cfg["scenes"]}
    if stage == "storyboard":
        return {s["id"]: digest({k: v for k, v in s.items() if k not in (*words, *SOUND_ONLY)}, cfg["style"], cfg["format"], cfg.get("grade")) for s in cfg["scenes"]}
    if stage == "sound":
        return {**{s["id"]: digest({k: v for k, v in s.items() if k in SOUND_ONLY and k not in ("purpose", "claims")}) for s in cfg["scenes"]}, "music": digest(cfg["music"])}
    return {}


def machine(cfg, stage):
    import build
    if stage == "voice":
        try:
            t = timings(cfg)
            return all((cfg["root"] / "audio" / r["file"]).exists() for s in t.values() for r in s)
        except Problem:
            return False
    if stage in ("render", "join"):
        return build.made(cfg, {"render": "pictures", "join": "video"}[stage]) and machine(cfg, "voice")
    f = cfg["root"] / "scenes" / cfg["name"] / "final.mp4"
    return f.exists() and any(e.stat().st_size == f.stat().st_size and e.read_bytes() == f.read_bytes() for e in (cfg["root"].parent / "exports").glob(f"{cfg['name']}*.mp4"))


def final_print(cfg):
    f = cfg["root"] / "scenes" / cfg["name"] / "final.mp4"
    return digest(f.stat().st_size, f.stat().st_mtime_ns) if f.exists() else None


def survey(cfg, st):
    """{stage: (state, why)}"""
    out, order = {}, stages(st)
    for k, needs in order.items():
        waits = [n for n in needs if out[n][0] != "done"]
        if k in MACHINE:
            out[k] = ("wait", "needs " + ", ".join(waits)) if waits else ("done", "") if machine(cfg, k) else ("open", STAGES[k][2])
            continue
        rec, now = st["done"].get(k), content(cfg, k)
        if not rec:
            out[k] = ("wait", "needs " + ", ".join(waits)) if waits else ("open", STAGES[k][2])
            continue
        mine = sorted(p for p in {*now, *rec["made"]} if now.get(p) != rec["made"].get(p))
        above = sorted({p for n, was in rec["needs"].items() for p in {*content(cfg, n), *was} if content(cfg, n).get(p) != was.get(p)})
        if k == "review" and rec.get("video") != final_print(cfg):
            above.append("the video")
        out[k] = ("again", "changed: " + ", ".join(mine)) if mine else ("again", "look again, changed before it: " + ", ".join(above)) if above else ("done", "")
        if waits:  # nothing is finished while something it rests on is open: an old video can never pass as the new one
            out[k] = ("again", (out[k][1] + f" (first: {', '.join(waits)})").strip())
    return out


def research_problems(cfg):
    f = files(cfg)["research"]
    try:
        r = json.loads(f.read_text("utf8"))
    except (FileNotFoundError, ValueError) as e:
        return [f"{f.name}: {e}"], {}
    bad, claims = [], {}
    for c in r.get("claims", []):
        claims[c.get("id")] = c
        if c.get("status") not in ("verified", "from-user", "common", "fiction", "rejected"):
            bad.append(f'claim {c.get("id")}: status is verified, from-user, common, fiction or rejected')
        if c.get("status") == "verified" and not str(c.get("source", "")).strip():
            bad.append(f'claim {c.get("id")}: "verified" needs a source')
    if not claims and not r.get("no_claims_because"):
        bad.append('no claims: list them, or say why in "no_claims_because"')
    return bad, claims


def check(cfg, stage):
    """Reasons why a stage cannot be closed, and things to look at."""
    bad, notes, fs = [], [], files(cfg)
    if stage in ("brief", "story"):
        t = fs[stage].read_text("utf8") if fs[stage].exists() else ""
        if len(t) < 200 or "REPLACE" in t:
            bad.append(f"{fs[stage].name} is not filled in")
    if stage == "research":
        bad += research_problems(cfg)[0]
    if stage == "script":
        claims = research_problems(cfg)[1]
        for s in cfg["scenes"]:
            if not s.get("purpose"):
                bad.append(f'scene "{s["id"]}" has no "purpose"')
            for c in s.get("claims", []):
                if c not in claims or claims[c]["status"] == "rejected":
                    bad.append(f'scene "{s["id"]}" uses claim {c}, which research did not accept')
            if re.search(r"\d", " ".join(s["lines"])) and not s.get("claims") and not cfg["cast"]:
                bad.append(f'scene "{s["id"]}" says a number but names no "claims"')
        words = sum(len(x.split()) for s in cfg["scenes"] for x in s["lines"])
        notes.append(f"{words} words, about {words / 2.5 + len(cfg['scenes']):.0f} s")
    if stage == "cast" and not cfg["cast"]:
        bad.append('no "cast" in the settings file')
    if stage == "storyboard":
        kinds = [s["type"] for s in cfg["scenes"]]
        if len(kinds) > 4 and max(kinds.count(k) for k in ("card",)) > len(kinds) / 2:
            bad.append("more than half of the scenes are cards with text: show the thing")
        try:
            import video
            video.board(cfg, [])
        except Problem as e:
            bad.append(str(e))
    if stage == "sound":
        moods = [s.get("mood", "explain") for s in cfg["scenes"]]
        if cfg["music"]["on"] and not cfg["music"]["file"] and not cfg["music"]["palette"]:
            bad.append("music has no palette and no file")
        if len(moods) > 3 and len(set(moods)) == 1:
            bad.append(f'every scene has the mood "{moods[0]}": the music would not follow the story')
        n = sum(len(s.get("sounds", [])) for s in cfg["scenes"])
        notes.append(f"{n} chosen effects, moods: {' > '.join(moods)}")
    if stage == "review":
        r = json.loads(fs["review"].read_text("utf8")) if fs["review"].exists() else None
        if not r or r.get("video") != final_print(cfg):  # a new video always gets an empty form
            fs["review"].write_text(json.dumps({"video": final_print(cfg), "checks": {k: {"result": "", "evidence": "", "repair_by": v} for k, v in REVIEW.items()}}, indent=1), "utf8")
            return [FORM], []
        for k, who in REVIEW.items():
            c = r["checks"].get(k, {})
            if c.get("result") != "pass" or len(c.get("evidence", "")) < 8:
                bad.append(f'{k}: {c.get("result") or "not checked"}. {c.get("evidence", "")} -> {who}')
    return bad, notes


def reviewed(cfg):
    if not files(cfg)["state"].exists():
        return True  # a video made without a production
    st = read(cfg)
    return survey(cfg, st)["review"][0] == "done"


def snapshot(cfg, st, stage):
    n = len(st["versions"]) + 1
    d = cfg["root"] / "versions" / cfg["name"] / f"{n:03d}-{stage}"
    d.mkdir(parents=True)
    for f in (cfg["path"], *files(cfg).values()):
        if f.exists():
            shutil.copy2(f, d / f.name)
    st["versions"].append({"number": n, "stage": stage, "at": time.strftime("%Y-%m-%d %H:%M")})


def new(a):
    import video
    from common import layout
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", a.name):
        raise Problem("NAME uses a-z, 0-9 and -")
    g = GENRES[a.genre]
    fmt = a.format or g.get("format", "16:9")
    layout(fmt)
    Path(a.folder).mkdir(parents=True, exist_ok=True)
    video.init(a.folder, quiet=True)
    root = Path(a.folder).resolve() / "presentation" / "project-video"
    c = root / "config" / f"{a.name}.json"
    if c.exists():
        raise Problem(f"{c} is already there. Take another name")
    cfg = {"name": a.name, "format": fmt, "fps": 30, "captions": True, "grade": g.get("grade", "none"), "style": {"bg": "#14213d", "dark": "#0b1222", "accent": "#fca311", "text": "#ffffff", "muted": "#b8c4dc", "font": "Noto Sans"},
           "voice": {"engine": "kokoro", "name": g["voice"], "speed": g["speed"], "lang": "en-us", "say": {}}, "music": {"palette": g["palette"], "loudness": -30}, "cast": {},
           "scenes": [{"id": "open", "type": "motion", "purpose": "REPLACE", "mood": "curious", "lines": ["REPLACE"], "items": [{"id": "a", "kind": "text", "text": "REPLACE"}], "actions": [{"line": 0, "do": "show", "target": "a"}]}]}
    c.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), "utf8")
    fake = {"root": root, "name": a.name}
    fs = files(fake)
    for k, t in (("brief", "production-brief.md"), ("story", "story.md"), ("research", "research.json")):
        shutil.copy(HERE.parent / "templates" / t, fs[k])
    write(fake, {"genre": a.genre, "mode": a.mode, "done": {}, "versions": [], "decisions": []})
    print(f"production: {c}\nfirst: fill {fs['brief']}, then studio.py done {c} brief")


def copy(cfg, st, name):
    c = cfg["path"].with_name(f"{name}.json")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name) or c.exists():
        raise Problem(f"{name} is not a good name, or it is already there")
    raw = json.loads(cfg["path"].read_text("utf8"))
    c.write_text(json.dumps({**raw, "name": name}, indent=2, ensure_ascii=False), "utf8")
    old, twin = files(cfg), {"root": cfg["root"], "name": name}
    for k in ("brief", "research", "story"):
        if old[k].exists():
            shutil.copy(old[k], files(twin)[k])
    write(twin, {**st, "done": {k: v for k, v in st["done"].items() if k != "review"}, "versions": [], "decisions": [*st["decisions"], {"at": time.strftime("%Y-%m-%d %H:%M"), "what": f"copy of {cfg['name']}"}]})
    print(f"{c}\nchange it now; studio.py status names what is touched")


def show(cfg, st, only_next=False):
    s = survey(cfg, st)
    ready = [k for k, (state, why) in s.items() if state == "open" or (state == "again" and "(first:" not in why)]
    if not only_next:
        print(f"{cfg['name']}: genre {st['genre']}, mode {st['mode']} ({MODES[st['mode']]})")
        for k, (state, why) in s.items():
            print(f"  {k:<11}{state:<7}{STAGES[k][0]:<42}{why}")
    print("next:", "; ".join(f"{k} ({STAGES[k][0]}: {STAGES[k][2].replace('NAME', cfg['name'])})" for k in ready) or "nothing, the video is delivered")


def loose(path):
    """The settings file, also while it still has REPLACE in it (needed for the first stages)."""
    path = Path(path).resolve()
    try:
        cfg = load(path)
    except Problem as e:
        if "REPLACE" not in str(e):
            raise
        raw = json.loads(path.read_text("utf8"))
        cfg = {**raw, "root": path.parent.parent, "cast": raw.get("cast", {}), "scenes": [], "unfinished": True}
    cfg["path"] = path
    return cfg


def main(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="do", required=True)
    n = sub.add_parser("new")
    n.add_argument("folder"), n.add_argument("name")
    n.add_argument("--genre", choices=GENRES, default="educational"), n.add_argument("--mode", choices=MODES, default="auto"), n.add_argument("--format")
    for k in ("status", "next", "versions"):
        sub.add_parser(k).add_argument("config")
    d = sub.add_parser("done")
    d.add_argument("config"), d.add_argument("stage", choices=[k for k in STAGES if k not in MACHINE]), d.add_argument("--user-ok", action="store_true"), d.add_argument("--note", default="")
    for k in ("set", "decide", "restore", "copy"):
        q = sub.add_parser(k)
        q.add_argument("config"), q.add_argument("value")
    r = sub.add_parser("reference")
    r.add_argument("source"), r.add_argument("outdir")
    a = p.parse_args(argv)
    if a.do == "new":
        return new(a)
    if a.do == "reference":
        import reference
        return reference.run(a.source, a.outdir)
    if a.do == "restore":  # must also work when the settings file is broken
        c = Path(a.config).resolve()
        hits = [f for f in (c.parent.parent / "versions").glob(f"*/{int(a.value):03d}-*/{c.name}")]
        if not hits:
            raise Problem(f"no version {a.value} of {c.name}")
        keep = c.with_name(f"{c.stem}.before-restore-{int(time.time())}.bak")
        shutil.copy2(c, keep)
        shutil.copy2(hits[0], c)
        return print(f"restored {c.name} from {hits[0].parent.name}; the file of a moment ago is {keep.name}")
    cfg = loose(a.config)
    st = read(cfg)
    if cfg["cast"] and not st.get("cast"):
        st["cast"] = True
    if a.do in ("status", "next"):
        return show(cfg, st, a.do == "next")
    if a.do == "copy":
        return copy(cfg, st, a.value)
    if a.do == "versions":
        return print("\n".join(f"{v['number']:03d} {v['at']} {v['stage']}" for v in st["versions"]) or "none yet")
    if a.do == "decide":
        st["decisions"].append({"at": time.strftime("%Y-%m-%d %H:%M"), "what": a.value})
    if a.do == "set":
        k, _, v = a.value.partition("=")
        if v not in {"genre": GENRES, "mode": MODES}.get(k, ()):
            raise Problem(f"genre is one of {', '.join(GENRES)}; mode is one of {', '.join(MODES)}")
        st["decisions"].append({"at": time.strftime("%Y-%m-%d %H:%M"), "what": f"{k}: {st[k]} -> {v}"})
        st[k] = v
    if a.do == "done":
        needs = stages(st).get(a.stage)
        if needs is None:
            raise Problem("this production has no cast")
        now = survey(cfg, st)
        if first := [x for x in needs if now[x][0] != "done"]:
            raise Problem(f"{a.stage} comes after {', '.join(first)}")
        if cfg.get("unfinished") and a.stage not in ("brief", "research", "story"):
            load(a.config)  # says what is missing
        if a.stage in ASK and st["mode"] != "auto" and not a.user_ok:
            raise Problem(f"{st['mode']} mode: show the {a.stage} to the user first, and add --user-ok after a yes")
        bad, notes = check(cfg, a.stage)
        if bad == [FORM]:
            return print(f"{files(cfg)['review']}: {FORM}")
        if bad:
            raise Problem(f"{a.stage} is not ready:\n  - " + "\n  - ".join(bad))
        st["done"][a.stage] = {"at": time.strftime("%Y-%m-%d %H:%M"), "made": content(cfg, a.stage), "needs": {x: content(cfg, x) for x in needs}, "note": a.note, "user_ok": a.user_ok, **({"video": final_print(cfg)} if a.stage == "review" else {})}
        snapshot(cfg, st, a.stage)
        for x in notes:
            print("note:", x)
        print(f"{a.stage}: done, version {len(st['versions']):03d}")
    write(cfg, st)
    if a.do == "done":
        show(cfg, st, True)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Problem as e:
        sys.exit(f"ERROR: {e}")
