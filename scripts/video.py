# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = ["pillow", "numpy", "soundfile", "kokoro-onnx", "faster-whisper", "playwright"]
# ///
"""Make a project video, stage by stage. Every stage keeps finished work, so run it again after a failure.

  uv run video.py init   PROJECT                 make presentation/project-video/ with a settings file to fill in
  uv run video.py status CONFIG                  what is done and what is missing
  uv run video.py voice  CONFIG                  speak the lines
  uv run video.py cast   CONFIG                  character sheet: every face and pose of the cast, beside the photo
  uv run video.py board  CONFIG [SCENE ...]      storyboard: a picture per line of the motion scenes, and layout mistakes (seconds, not minutes)
  uv run video.py record CONFIG [SCENE ...]      record missing (or the named) terminal and web scenes
  uv run video.py render CONFIG [SCENE ...]      make the scenes: picture, captions, voice
  uv run video.py join   CONFIG                  join, loudness, music, .srt and .vtt
  uv run video.py qa     CONFIG                  play and check the whole video, make contact sheets
  uv run video.py export CONFIG [--replace]      copy to presentation/exports/ and check the copy
  uv run video.py all    CONFIG                  voice to qa (not export: look at the pictures first)
  uv run video.py check  VIDEO.mp4 [OUTDIR]      check any video file
"""
import shutil, subprocess, sys
from pathlib import Path
from common import Problem, folder, load, probe, timings, recording

HERE = Path(__file__).resolve().parent
IGNORE = "# big or temporary files; settings, scripts and subtitles stay in git\naudio/\nrecordings/\nscenes/\nstoryboard/\nreferences/\ntitles/\nlogs/\n"


def init(project, quiet=False):
    root = Path(project).resolve()
    if not root.is_dir():
        raise Problem(f"not a folder: {project}")
    base = root / "presentation" / "project-video"
    for d in ("planning", "config", "scripts", "audio", "recordings", "subtitles", "logs"):
        (base / d).mkdir(parents=True, exist_ok=True)
    for src, dst in (("scenes.mjs", "scripts/scenes.mjs"), *(() if quiet else (("brief.md", "planning/brief.md"), ("video.json", "config/project-demo-full.json")))):
        if not (base / dst).exists():
            shutil.copy(HERE.parent / "templates" / src, base / dst)
    if not (base / ".gitignore").exists():
        (base / ".gitignore").write_text(IGNORE)
    if not quiet:
        print(f"ready: {base}\nnext: fill planning/brief.md, then config/project-demo-full.json")


def record(cfg, only):
    import terminal
    if unknown := set(only) - {s["id"] for s in cfg["scenes"]}:
        raise Problem(f"no such scene: {', '.join(unknown)}")
    timings(cfg)
    web = []
    for s in cfg["scenes"]:
        done = (cfg["root"] / (s.get("file") or f'recordings/{s["id"]}.mp4')).exists()
        if s["type"] in ("card", "motion") or (only and s["id"] not in only) or (done and not only):
            continue
        if s["type"] == "terminal":
            terminal.record(cfg, s)
        elif s["type"] == "web":
            web.append(s["id"])
        else:
            raise Problem(f'scene "{s["id"]}" is a clip: record it with screen.py or your own tool, and save it as recordings/{s["id"]}.mp4')
    if web:
        # "web_command" starts the project's own test system around the recorder (VIDEO_RECORDER, VIDEO_CONFIG and VIDEO_SCENES are set for it)
        own = cfg.get("web_command")
        cmd = ["node", str(HERE / "record_web.mjs"), str(cfg["path"]), *web]
        env = {**__import__("os").environ, "VIDEO_RECORDER": str(HERE / "record_web.mjs"), "VIDEO_CONFIG": str(cfg["path"]), "VIDEO_SCENES": " ".join(web)}
        r = subprocess.run(own if own else cmd, shell=bool(own), cwd=cfg["root"].parent.parent, env=env)
        if r.returncode:
            raise Problem("web recording failed; see the message above and logs/err-SCENE.png. Finished scenes are kept")


def status(cfg):
    try:
        timings(cfg)
        print("voice    done")
    except Problem as e:
        print("voice    MISSING:", e)
    out = cfg["root"] / "scenes" / cfg["name"]
    for s in cfg["scenes"]:
        rec = "-"
        if s["type"] not in ("card", "motion"):
            try:
                rec = f"{recording(cfg, s)[2]:.0f}s recorded"
            except Problem as e:
                rec = f"MISSING ({e})"
        print(f'{s["id"]:<16}{s["type"]:<10}{rec:<18}{"rendered" if (out / (s["id"] + ".mkv")).exists() else "not rendered"}')
    print("joined  ", "yes" if (out / "final.mp4").exists() else "no")
    print("exports ", ", ".join(p.name for p in sorted((cfg["root"].parent / "exports").glob("*.mp4"))) or "none")


def sheet(cfg, name, pics, cols, w, h):
    """Pictures with a name under each, on one page."""
    from PIL import Image, ImageDraw
    from draw import font
    page = Image.new("RGB", (cols * w, -(-len(pics) // cols) * (h + 40)), "#20242b")
    d = ImageDraw.Draw(page)
    for i, (f, label) in enumerate(pics):
        im = Image.open(f).convert("RGB")
        im.thumbnail((w - 8, h))
        x, y = i % cols * w, i // cols * (h + 40)
        page.paste(im, (x + (w - im.width) // 2, y))
        d.text((x + 8, y + h + 6), label[:int(w / 9.5)], font=font("Noto Sans", 18), fill="white")
    p = folder(cfg, "storyboard") / name
    page.save(p)
    return p


def board(cfg, only):
    """Needs no voice: without it the times are guessed from the number of letters."""
    import motion
    from build import plan
    out, bad = folder(cfg, "storyboard"), []
    if unknown := set(only) - {s["id"] for s in cfg["scenes"]}:
        raise Problem(f"no such scene: {', '.join(unknown)}")
    try:
        rows, silent = timings(cfg), False
    except Problem:
        rows, silent = {s["id"]: [{"text": x, "dur": max(1, len(x) / 15)} for x in s["lines"]] for s in cfg["scenes"]}, True
    pics = []
    for s in cfg["scenes"]:
        if s["type"] != "motion" or s.get("hyperframes") or (only and s["id"] not in only):
            continue
        r = rows[s["id"]]
        _, starts, L, _ = plan(cfg, s, r)
        quiet = {**s, "delivery": [{} for _ in s["lines"]]} if silent else s
        try:
            made = motion.still(cfg, quiet, r, starts, L, [0.0, *(a + x["dur"] * .92 for a, x in zip(starts, r))], out)
            pics.append((made[0], f'{s["id"]}: first picture'))
            pics += [(f, f'{s["id"]} {i}: {x["text"]}') for i, (f, x) in enumerate(zip(made[1:], r))]
        except Problem as e:
            bad.append(str(e))
    if pics:
        wide = cfg["W"] > cfg["H"]
        print("look at:", sheet(cfg, f"board-{cfg['name']}.png", pics, 3 if wide else 5, 640 if wide else 380, 640 * cfg["H"] // cfg["W"] if wide else 380 * cfg["H"] // cfg["W"]))
    if bad:
        raise Problem("layout mistakes:\n  " + "\n  ".join(bad))


def cast(cfg):
    """A page per character. The user approves it once; after that every scene uses the same record."""
    import cues, motion
    if not cfg["cast"]:
        raise Problem('there is no "cast" in the settings file')
    for cid, p in cfg["cast"].items():
        faces, poses = list(cues.FACES), list(cues.POSES)
        looks = [("face", f) for f in faces] + [("pose", q) for q in poses]
        c = {**cfg, "W": 480, "H": 560, "captions": False}
        pics, out = [], folder(cfg, "storyboard")
        items = [{"id": f"x{i}", "kind": "character", "cast": cid, k: v, "at": [.5, .5], "size": 1.9 if k == "pose" else 2, "over": True} for i, (k, v) in enumerate(looks)]
        s = {"id": f"cast-{cid}", "lines": ["x"], "delivery": [{}], "items": items,
             "actions": [a for i in range(len(items)) for a in ({"do": "show", "target": f"x{i}", "delay": i, "seconds": .1}, {"do": "hide", "target": f"x{i}", "delay": i + .9, "seconds": .05})]}
        made = motion.still(c, s, [{"dur": 1}], [0.0], len(items) + 1, [i + .7 for i in range(len(items))], out)
        if p.get("photo"):
            pics.append((cfg["root"] / p["photo"], "photo"))
        pics += [(f, f"{k}: {v}") for f, (k, v) in zip(made, looks)]
        print("look at:", sheet(cfg, f"cast-{cid}.png", pics, 6, 300, 350))
        for f in made:
            f.unlink()


def export(cfg, replace):
    import qa, studio
    if not studio.reviewed(cfg):
        raise Problem("the review of this video has not passed yet: studio.py done CONFIG review")
    src = cfg["root"] / "scenes" / cfg["name"] / "final.mp4"
    qa.run(cfg)
    ex = cfg["root"].parent / "exports"
    ex.mkdir(exist_ok=True)
    name, n = cfg["name"], 1
    while not replace and (ex / f"{name}.mp4").exists():  # never over an older video without a clear yes
        n += 1
        name = f"{cfg['name']}-v{n}"
    shutil.copy2(src, ex / f"{name}.mp4")
    for e in ("srt", "vtt"):
        shutil.copy2(cfg["root"] / "subtitles" / f"{cfg['name']}.{e}", ex / f"{name}.{e}")
    qa.run(cfg, ex / f"{name}.mp4")
    print(f"export: {ex / name}.mp4 (and .srt, .vtt), {float(probe(ex / f'{name}.mp4')['format']['duration']):.0f}s")


def main(a):
    if len(a) < 2 or a[0] in ("-h", "--help"):
        sys.exit(__doc__)
    stage, target, rest = a[0], a[1], a[2:]
    for tool in ("ffmpeg", "ffprobe"):
        if stage != "init" and not shutil.which(tool):
            raise Problem(f"{tool} is not installed; see references/dependencies.md")
    if stage == "init":
        return init(target)
    if stage == "check":
        import qa
        return qa.run_file(target, rest[0] if rest else ".")
    cfg = load(target)
    cfg["path"] = Path(target).resolve()
    ids = [x for x in rest if not x.startswith("--")]
    import build, qa, voice
    steps = {"status": lambda: status(cfg), "voice": lambda: voice.run(cfg), "record": lambda: record(cfg, ids), "board": lambda: board(cfg, ids), "cast": lambda: cast(cfg), "render": lambda: build.render(cfg, ids),
             "join": lambda: build.join(cfg), "qa": lambda: qa.run(cfg), "export": lambda: export(cfg, "--replace" in rest)}
    if stage != "all" and stage not in steps:
        sys.exit(__doc__)
    for s in ("voice", "record", "render", "join", "qa") if stage == "all" else (stage,):
        steps[s]()


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Problem as e:
        sys.exit(f"ERROR: {e}")
