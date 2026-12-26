# /// script
# requires-python = ">=3.10,<3.14"
# dependencies = ["pillow", "numpy", "soundfile", "kokoro-onnx", "faster-whisper", "playwright"]
# ///
"""Makes tiny videos in a temporary folder and checks them. Voice lines are test tones, so no voice files are needed.

  uv run selfcheck.py                     all parts, side by side
  uv run selfcheck.py PART [PICTURES]     docs, recordings, shapes, motion, crash, desk, reference, or hyperframes (needs npx; not in "all")
"""
import json, math, os, re, shutil, signal, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import common, cues, studio, video
from common import SECRET, Problem, load

HERE = Path(__file__).resolve().parent


def fails(f, *a):
    try:
        f(*a)
    except Problem:
        return True
    return False


def says(word, f, *a):
    try:
        f(*a)
    except Problem as e:
        assert word in str(e), f'wanted "{word}" in: {e}'
        return
    raise AssertionError(f"must be refused: {word}")


def tones(base, c, name):
    """Sounds in place of silence, so that the checks of the voice mean something."""
    for i, r in enumerate(sorted({r["file"]: r["dur"] for s in common.timings(load(c)).values() for r in s}.items())):
        w = base / "audio" / r[0]
        common.ffmpeg("-f", "lavfi", "-i", f"sine=f={300 + 40 * i}:d={r[1]},volume=2", "-ar", 24000, "-ac", 1, w.with_suffix(f".{name}.wav"))
        w.with_suffix(f".{name}.wav").replace(w)


def make(base, shape):
    name = "t" + shape.replace(":", "x")
    c = base / "config" / f"{name}.json"
    c.write_text(json.dumps({"name": name, "format": shape, "voice": {"engine": "none"}, "scenes": [
        {"id": "open", "type": "card", "title": "Test video", "subtitle": "Made by the self-check", "points": [{"title": "One", "text": "First"}, "Two"],
         "lines": ["This is the first line, it's a test: 100% [ok].", "And this is the second line."]},
        {"id": f"term{name}", "type": "terminal", "label": "Terminal", "lines": ["We run a real command."], "commands": [{"run": "echo hello; echo me@real-mail.org"}]},
        {"id": "clip", "type": "clip", "label": "Clip", "file": "recordings/clip.mp4", "marks": [0, 4], "cuts": [[2.5, 3.5]],
         "lines": ["A clip with a cut.", "And a zoom."], "zoom": [{"line": 1, "box": [.5, .5, .5, .5]}], "highlight": [{"line": 0, "box": [.1, .1, .3, .3]}]}]}))
    run = lambda *a: video.main([a[0], str(c), *a[1:]])
    run("voice")
    tones(base, c, name)
    run("record"), run("render"), run("join"), run("qa")
    return c, run


def docs(keep=None):
    import critic
    shot = lambda deg, dist, fov=34: (0, [dist * math.sin(math.radians(deg)), 1, dist * math.cos(math.radians(deg))], [0, 1, 0], fov)
    assert critic.jump(shot(0, 2), shot(10, 2.1)), "a small turn at the same size is a jump"
    assert not critic.jump(shot(0, 2), shot(35, 2)) and not critic.jump(shot(0, 2), shot(5, 4)), "30 degrees or another size is fine"
    skill = (HERE.parent / "SKILL.md").read_text("utf8")
    for f in (HERE.parent / "agents").glob("*.md"):
        assert f"agents/{f.name}" in skill, f"SKILL.md does not know {f.name}"
    for bad in ("password=hunter22x", "jane@company.com", "ghp_" + "a" * 36, "postgres://u:pw12345@db/x"):
        assert SECRET.search(bad), bad
    for ok in ("jane@example.com", "a@hotel.test", "npm run build", "http://localhost:3000/a"):
        assert not SECRET.search(ok), ok
    pages = [HERE.parent / "SKILL.md", HERE.parent / "README.md", *(HERE.parent / "references").glob("*.md"), *(HERE.parent / "agents").glob("*.md")]
    for f in pages:  # every link leads somewhere
        for n in re.findall(r"\]\((?!http)([^)#]+)\)", f.read_text("utf8")):
            assert (f.parent / n).exists(), f"{f.name} links to {n}"
    for who in {w for v in studio.STAGES.values() for w in v[0].split(", ")} | set(studio.REVIEW.values()):
        assert (HERE.parent / "agents" / f"{who}.md").exists(), who
    ref = (HERE.parent / "references" / "scenes.md").read_text("utf8")  # the page and the code know the same words
    for w in (*cues.VERBS, *cues.KINDS, *cues.ICONS, *cues.FACES, *cues.POSES, *cues.PLACES, *cues.PROPS, *cues.ART, *(x for v in cues.LOOK.values() for x in v)):
        assert re.search(rf"\b{w}\b", ref), f"scenes.md does not explain {w}"
    music, sound = [(HERE.parent / "agents" / f).read_text("utf8") for f in ("music-director.md", "sound-design-agent.md")]
    import score, sfx
    assert set(cues.SOUNDS) == set(sfx.LEVEL) and set(cues.MOODS) == set(score.MOOD)
    for w in (*score.PALETTES, *cues.MOODS):
        assert f"`{w}`" in music, w
    for w in (*cues.SOUNDS, *cues.BEDS):
        assert w in sound, w
    js = (HERE / "motion.js").read_text("utf8") + (HERE / "character.js").read_text("utf8")
    for w in (*cues.FACES, *cues.POSES):
        assert re.search(rf"\b{w}: \[", js), w
    for k in cues.KINDS:
        assert f"it.kind === '{k}'" in js, k
    for f in (HERE.parent / "examples").glob("*.json"):
        load(f)
    for f in (HERE.parent / "SKILL.md", *(HERE.parent / "references").glob("*.md")):  # every script and page that is named exists
        for n in re.findall(r"(?:\$S/|scripts/)([\w]+\.(?:py|mjs|txt))|\((references/[\w]+\.md)\)|(?<![\w-])([a-z][a-z-]*\.md)\b", f.read_text("utf8")):
            n = next(filter(None, n))
            assert n in ("scenes.mjs", "brief.md") or any((d / n).exists() for d in (HERE, HERE.parent, HERE.parent / "references", HERE.parent / "agents")), f"{f.name} names {n}"


def recordings(keep=None):
    with tempfile.TemporaryDirectory(prefix="project-video-") as tmp:
        video.main(["init", tmp])
        base = Path(tmp, "presentation", "project-video")
        t = base / "config" / "project-demo-full.json"
        assert fails(load, t), "a template that is not filled in must be refused"
        t.write_text(t.read_text().replace("REPLACE", "Text"))
        load(t)
        common.ffmpeg("-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=9", "-pix_fmt", "yuv420p", base / "recordings" / "clip.mp4")
        c, run = make(base, "16:9")
        out = base / "scenes" / "t16x9"
        before = {f: f.stat().st_mtime_ns for f in out.glob("*.mkv")}
        (out / "open.mkv").unlink()
        run("render")
        same = [f.name for f, m in before.items() if f.stat().st_mtime_ns == m]
        assert len(same) == 2, f"finished scenes must be kept, kept: {same}"
        run("join"), run("export"), run("export")
        ex = base.parent / "exports"
        assert {f.name for f in ex.glob("*.mp4")} == {"t16x9.mp4", "t16x9-v2.mp4"}, "an export must never overwrite"
        broken = Path(tmp, "broken.mp4")
        common.ffmpeg("-i", ex / "t16x9.mp4", "-vf", "drawbox=c=black:t=fill:enable='between(t,3,6)'", "-af", "volume=0:enable='between(t,3,8)'", "-pix_fmt", "yuv420p", broken)
        assert fails(video.main, ["check", str(broken), tmp]), "a black, silent part must be found"
        if keep:  # the pictures, to look at
            shutil.copytree(base / "logs", keep, dirs_exist_ok=True)


def shapes(keep=None):
    with tempfile.TemporaryDirectory(prefix="project-video-") as tmp:
        video.main(["init", tmp])
        base = Path(tmp, "presentation", "project-video")
        common.ffmpeg("-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=9", "-pix_fmt", "yuv420p", base / "recordings" / "clip.mp4")
        with ThreadPoolExecutor(3) as p:
            list(p.map(lambda s: make(base, s), ("9:16", "1:1", "4:5")))
        if keep:
            shutil.copytree(base / "logs", keep, dirs_exist_ok=True)


CAST = {"r": {"name": "R", "real_person": True, "consent": True, "look": {"hair": {"style": "curly", "color": "#111111"}, "beard": "beard", "glasses": "round", "outfit": {"kind": "hoodie", "color": "#aa3355"}}}}


def show(name, **more):
    """Every kind of item and every verb, in four short scenes."""
    s = lambda t, **k: {"line": 0, "do": t, **k}
    return {"name": name, "format": "640x360", "voice": {"engine": "none"}, "music": {"palette": "educational"}, "cast": CAST, "grade": "film", "scenes": [
        {"id": "nodes", "type": "motion", "mood": "curious", "title": "Nodes", "lines": ["A sends to B, and B thinks a while."],
         "items": [{"id": "a", "label": "A", "icon": "task", "at": [.12, .5]}, {"id": "b", "label": "B", "shape": "iso", "at": [.5, .5]}, {"id": "l", "kind": "list", "rows": ["x", "y"], "at": [.85, .25]}, {"id": "p", "kind": "panel", "rows": ["ls -la"], "at": [.85, .78], "size": .8}],
         "edges": [{"from": "a", "to": "b", "label": "e"}],
         "actions": [s("connect", **{"from": "a", "to": "b"}), s("send", on="sends", label="hi", **{"from": "a", "to": "b"}), s("think", target="b", on="thinks"), s("step", target="l"), s("step", target="p"), s("change", target="a", label="AA", part=.5), s("mark", target="b", ok=False, part=.6), s("pulse", target="a"), s("dim", target="l", part=.6), s("undim", target="l", part=.8)]},
        {"id": "data", "type": "motion", "mood": "reveal", "transition": "slideleft", "lines": ["Bars, a line and a number grow."],
         "items": [{"id": "b", "kind": "bars", "data": [["x", 3], ["y", 9]], "at": [.18, .5], "width": .3, "height": .6}, {"id": "l", "kind": "line", "data": [["1", 1], ["2", 5], ["3", 9]], "at": [.52, .5], "width": .3, "height": .6}, {"id": "n", "kind": "number", "to": 42, "at": [.86, .2], "size": .7}, {"id": "q", "kind": "particles", "at": [.86, .75], "width": .2, "height": .3}],
         "actions": [s("grow", target=["b", "l"]), s("count", target="n"), s("gather", target="q"), s("focus", target="n", part=.6), s("wide", part=.8)]},
        {"id": "people", "type": "motion", "mood": "tension", "lines": [{"by": "r", "text": "I am very angry now!", "pause": 1}, "He goes."],
         "items": [{"id": "bg", "kind": "backdrop", "place": "office"}, {"id": "r", "kind": "character", "cast": "r", "at": [.4, .55], "size": 1}, {"id": "z", "kind": "burst", "text": "BOOM", "at": [.82, .3], "size": .5}, {"id": "w", "kind": "text", "text": "He goes", "at": [.8, .8], "size": .5}],
         "actions": [s("feel", target="r", **{"as": "furious"}), s("pose", target="r", **{"as": "point"}), s("say", target="r", label="No!"), s("shake"), s("show", target="z", part=.5), {"line": 1, "do": "move", "target": "r", "at": [.2, .55]}, {"line": 1, "do": "show", "target": "w"}, {"line": 1, "do": "hide", "target": "z"}],
         "sounds": [{"line": 0, "sound": "sting", "why": "anger"}], "ambience": {"sound": "office", "why": "office"}},
        {"id": "own", "type": "motion", "mood": "resolve", "transition": "dissolve", "page": "motion/own.html", "lines": ["A page of our own."]}], **more}


OWN = """<body style="margin:0"><canvas id=c></canvas><script>let D, g; window.setup = async d => { D = d; c.width = d.W; c.height = d.H; g = c.getContext('2d'); };
window.seek = t => { g.fillStyle = '#123'; g.fillRect(0, 0, D.W, D.H); g.fillStyle = '#fa0'; g.fillRect(40 + t * 60, 120, 80, 80); };</script>"""


def studio_base(tmp):
    base = Path(tmp, "presentation", "project-video")
    video.init(tmp, quiet=True)
    (base / "motion").mkdir()
    (base / "motion" / "own.html").write_text(OWN)
    return base


def put(c, cfg):
    c.write_text(json.dumps(cfg))
    return c


def motion(keep=None):
    with tempfile.TemporaryDirectory(prefix="studio-") as tmp:
        base = studio_base(tmp)
        cfg = show("m")
        c, out = put(base / "config" / "m.json", cfg), base / "scenes" / "m"
        run = lambda *a: video.main([a[0], str(c), *a[1:]])
        run("voice"), tones(base, c, "m"), run("board"), run("cast")
        run("render"), run("join"), run("qa")
        if keep:
            for d in ("logs", "storyboard"):
                shutil.copytree(base / d, keep, dirs_exist_ok=True)
        stamp = lambda: {f.name: f.stat().st_mtime_ns for f in out.glob("*.m*") if f.suffix in (".mkv", ".mp4") and f.stem != "final"}
        changed = lambda a, b: {k for k in b if a.get(k) != b[k]}
        video_sound = lambda: subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(out / "final.mp4"), "-vn", "-f", "md5", "-"], capture_output=True, text=True).stdout
        # other music, other effects: no picture is made again
        a, before = video_sound(), stamp()
        cfg["music"]["palette"] = "suspense"
        put(c, cfg), run("render"), run("join")
        b = video_sound()
        assert not changed(before, stamp()) and a != b, "other music must change only the sound"
        cfg["scenes"][2]["sounds"] = [{"line": 0, "sound": "boing", "why": "a joke"}]
        cfg["scenes"][0]["auto_sounds"] = False
        put(c, cfg), run("render"), run("join")
        assert not changed(before, stamp()) and b != video_sound(), "other effects must change only the sound"
        assert "boing" in (base / "logs" / "sound-m.md").read_text()
        # one scene, only the animation: that scene (and the transition out of it)
        cfg["scenes"][1]["items"][2]["to"] = 77
        put(c, cfg), run("render")
        got = changed(before, stamp())
        assert got == {"data.motion.mp4", "data.mkv", "data.x.mkv"}, got
        # mistakes that must be refused
        for word, change in (("overlap", lambda s: s[0]["items"][1].update(at=[.14, .5])), ("out of the stage", lambda s: s[0]["items"][0].update(at=[0, 0]))):
            x = show("bad")
            change(x["scenes"])
            says(word, video.board, load(put(base / "config" / "bad.json", x)), ["nodes"])
        for word, change in (("needs a \"why\"", lambda x: x["scenes"][2]["sounds"][0].pop("why")), ("does not say", lambda x: x["scenes"][0]["actions"][1].update(on="elephant")), ("consent", lambda x: x["cast"]["r"].pop("consent")),
                             ("nothing happens during line 1", lambda x: x["scenes"][2]["actions"].__delitem__(slice(5, 8))), ("not an item", lambda x: x["scenes"][0]["actions"][2].update(target="q")), ("makes no sense", lambda x: x["scenes"][0]["actions"][2].update(do="feel", **{"as": "angry"})),
                             ("cannot be read", lambda x: x.update(style={"text": "#222222"})), ("format", lambda x: x.update(format="5:7"))):
            x = json.loads(json.dumps(show("bad")))
            change(x)
            says(word, load, put(base / "config" / "bad.json", x))
        assert load(c)["fiction_label"], "a real person must be marked as fiction"
        assert load(put(base / "config" / "bad.json", show("bad", fiction_label="")))["fiction_label"], "the mark cannot be switched off"


def crash(keep=None):
    """Kill the program in the middle of the pictures; the second run keeps what was finished."""
    with tempfile.TemporaryDirectory(prefix="studio-") as tmp:
        base = studio_base(tmp)
        cfg = show("k")
        cfg["scenes"][1]["lines"] = [{"text": "Bars, a line and a number grow. " * 9}]  # one long scene
        cfg["scenes"][1]["transition"] = "cut"
        c, out = put(base / "config" / "k.json", cfg), base / "scenes" / "k"
        video.main(["voice", str(c)]), tones(base, c, "k")
        p = subprocess.Popen([sys.executable, str(HERE / "video.py"), "render", str(c)], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        end = time.time() + 90
        while not (out / "nodes.key").exists() and time.time() < end:
            time.sleep(.1)
        os.killpg(p.pid, signal.SIGKILL)
        p.wait()
        done = {f.name: f.stat().st_mtime_ns for f in out.glob("*.mkv") if f.with_suffix(".key").exists()}
        assert done and not (out / "data.key").exists(), f"the test must stop it in the middle: {done}"
        for s in ("render", "join", "qa"):
            video.main([s, str(c)])
        assert all((out / n).stat().st_mtime_ns == m for n, m in done.items()), "finished scenes must be kept after a crash"


def desk(keep=None):
    with tempfile.TemporaryDirectory(prefix="studio-") as tmp:
        base, go = Path(tmp, "presentation", "project-video"), lambda *a: studio.main([str(x) for x in a])
        for g in studio.GENRES:
            go("new", tmp, g, "--genre", g)
        says("already", go, "new", tmp, "cinematic")
        go("new", tmp, "d", "--genre", "character", "--mode", "guided", "--format", "640x360")
        c, plan = base / "config" / "d.json", base / "planning"
        (base / "motion").mkdir()
        (base / "motion" / "own.html").write_text(OWN)
        state = lambda: {k: v[0] for k, v in studio.survey(studio.loose(c), json.loads((plan / "d-state.json").read_text())).items()}
        why = lambda k: studio.survey(studio.loose(c), json.loads((plan / "d-state.json").read_text()))[k][1]
        says("comes after", go, "done", c, "story")
        says("not filled in", go, "done", c, "brief", "--user-ok")
        (plan / "d-brief.md").write_text("A brief that is long enough. " * 10)
        says("--user-ok", go, "done", c, "brief")
        go("done", c, "brief", "--user-ok")
        (plan / "d-research.json").write_text(json.dumps({"claims": [{"id": "c1", "claim": "x", "status": "verified"}]}))
        says("needs a source", go, "done", c, "research")
        (plan / "d-research.json").write_text(json.dumps({"claims": [{"id": "c1", "claim": "x", "status": "rejected"}, {"id": "c2", "claim": "y", "status": "verified", "source": "https://example.com"}]}))
        go("done", c, "research")
        (plan / "d-story.md").write_text("A story that is long enough. " * 10)
        go("done", c, "story", "--user-ok")
        cfg = show("d")
        for s in cfg["scenes"]:
            s["purpose"] = "test"
        put(c, cfg)
        go("done", c, "cast", "--user-ok")
        cfg["scenes"][0]["claims"] = ["c1"]
        put(c, cfg)
        says("did not accept", go, "done", c, "script")
        cfg["scenes"][0]["claims"] = ["c2"]
        put(c, cfg), go("done", c, "script")
        s = state()
        assert s["voice"] == s["storyboard"] == s["sound"] == "open" and s["render"] == "wait", f"three stages side by side: {s}"
        go("done", c, "storyboard", "--user-ok"), go("done", c, "sound"), go("set", c, "mode=auto"), go("decide", c, "a decision")
        for x in ("voice", "render", "join"):
            video.main([x, str(c)])
            if x == "voice":
                tones(base, c, "d")
        assert state()["join"] == "done" and state()["review"] == "open"
        says("review", video.main, ["export", str(c)])
        go("done", c, "review")  # makes the empty form
        assert state()["review"] == "open"
        says("->", go, "done", c, "review")
        f = plan / "d-review.json"
        r = json.loads(f.read_text())
        for x in r["checks"].values():
            x.update(result="pass", evidence="seen in the test")
        f.write_text(json.dumps(r))
        go("done", c, "review"), video.main(["export", str(c)])
        assert set(state().values()) == {"done"}, state()
        go("copy", c, "d2")
        c2 = base / "config" / "d2.json"
        s2 = studio.survey(studio.loose(c2), studio.read(studio.loose(c2)))
        assert s2["script"][0] == "done" and s2["voice"][0] != "done" and s2["review"][0] != "done", s2
        # a changed line is followed to its scene; music is not
        cfg["scenes"][2]["lines"][1] = "He really goes."
        put(c, cfg)
        assert "people" in why("script") and "nodes" not in why("script") and state()["voice"] != "done" and state()["cast"] == "done", (state(), why("script"))
        go("restore", c, len(json.loads((plan / "d-state.json").read_text())["versions"]))
        assert set(state().values()) == {"done"}, "an older version comes back"
        cfg = json.loads(c.read_text())
        cfg["music"]["palette"] = "piano"
        put(c, cfg)
        s = state()
        assert (s["script"], s["storyboard"], s["voice"], s["render"], s["sound"]) == ("done", "done", "done", "done", "again") and s["deliver"] != "done", s
        cfg["cast"]["r"]["look"]["hair"]["style"] = "long"
        put(c, cfg)
        assert state()["cast"] == "again", "another face must be noticed"


def reference(keep=None):
    with tempfile.TemporaryDirectory(prefix="studio-") as tmp:
        f = Path(tmp, "ref.mp4")
        common.ffmpeg(*[x for q in ("red", "blue", "green", "white") for x in ("-f", "lavfi", "-i", f"color={q}:s=320x180:d=2:r=25")], "-f", "lavfi", "-i", "sine=f=300:d=8", "-filter_complex", "[0][1][2][3]concat=n=4[v]", "-map", "[v]", "-map", "4", "-pix_fmt", "yuv420p", f)
        studio.main(["reference", str(f), tmp + "/out"])
        r = json.loads(Path(tmp, "out", "reference.json").read_text())
        assert r["shots"] == 4 and all(abs(a - b) < .1 for a, b in zip(r["cuts_at"], (2, 4, 6))), r
        assert len(r["main_colours"]) > 2 and list(Path(tmp, "out").glob("shots-*.png"))
        if shutil.which("yt-dlp"):
            says("nobody has seen the video", studio.main, ["reference", "http://127.0.0.1:9/none.mp4", tmp + "/out2"])
        says("no such file", studio.main, ["reference", tmp + "/no.mp4", tmp + "/out3"])


def hyperframes(keep=None):
    with tempfile.TemporaryDirectory(prefix="studio-") as tmp:
        base = studio_base(tmp)
        (base / "motion" / "hf").mkdir()
        (base / "motion" / "hf" / "index.html").write_text("""<!doctype html><html><head><meta charset="utf-8"><script src="timing.js"></script><style>body{margin:0;width:1920px;height:1080px;overflow:hidden;background:#123}#b{position:absolute;top:400px;left:0;width:300px;height:300px;background:#fa0}</style></head>
<body><div id="root" data-composition-id="main" data-start="0" data-duration="3" data-width="1920" data-height="1080"><div id="b"></div></div>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script><script>const tl = gsap.timeline({paused: true}); tl.to('#b', {x: 1500, duration: 2, ease: 'none'}, TIMING.lines[0].start); window.__timelines = window.__timelines || {}; window.__timelines["main"] = tl;</script></body></html>""")
        c = put(base / "config" / "h.json", {"name": "h", "voice": {"engine": "none"}, "music": {"palette": "minimal"}, "scenes": [{"id": "h", "type": "motion", "hyperframes": "motion/hf", "lines": ["A box moves to the right, slowly."]}]})
        video.main(["voice", str(c)]), tones(base, c, "h")
        for s in ("render", "join", "qa"):
            video.main([s, str(c)])
        if keep:
            shutil.copytree(base / "logs", keep, dirs_exist_ok=True)


PARTS = {f.__name__: f for f in (docs, recordings, shapes, motion, crash, desk, reference, hyperframes)}


def main():
    if len(sys.argv) > 1:
        if sys.argv[1] not in PARTS:
            sys.exit(__doc__)
        PARTS[sys.argv[1]](sys.argv[2] if len(sys.argv) > 2 else None)
        return print(f"selfcheck {sys.argv[1]}: ok")
    names = [n for n in PARTS if n != "hyperframes"]

    def one(n):
        t = time.time()
        r = subprocess.run([sys.executable, __file__, n], capture_output=True, text=True)
        print(f"{n:<12}{'ok' if not r.returncode else 'FAILED'}  {time.time() - t:.0f} s" + ("" if not r.returncode else "\n" + (r.stdout + r.stderr)[-2500:]), flush=True)
        return r.returncode
    with ThreadPoolExecutor(3) as pool:  # each part starts browsers and encoders of its own
        if any(list(pool.map(one, names))):
            sys.exit("selfcheck: FAILED")
    print("selfcheck: ok")


if __name__ == "__main__":
    main()
