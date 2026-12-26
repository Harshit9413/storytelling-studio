"""Motion graphics: draws a "motion" scene frame by frame in a hidden browser. Three ways, same result (a silent full-frame video):

  "items" + "edges" + "actions"   the built-in language of cues.py, drawn by motion.js
  "page": "motion/x.html"         your own page (canvas, SVG, WebGL, three.js) with window.setup(data) and window.seek(seconds)
  "hyperframes": "motion/x"       a HyperFrames project (Apache 2.0, runs here through npx); it can load timing.js for the line times
"""
import base64, json, os, shutil, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from common import SOUND_ONLY, Problem, digest, ffmpeg, folder
import cues

HERE = Path(__file__).resolve().parent
HYPERFRAMES = "hyperframes@0.10.70"  # tested version
WORKERS = 4


def stage(cfg, title):
    """Where things may be drawn: above the captions, below the title."""
    W, H, (size, below, _) = cfg["W"], cfg["H"], cfg["cap"]
    top = H * (.075 if W >= H else .1)
    y = top + (75 * min(W, H) / 1080 if title else 0)
    end = H - below - size * 2.9 - H * .015 if cfg["captions"] else H * .95
    return [W * .05, y, W * .9, end - y], top


def browser(p):
    try:
        return p.chromium.launch(channel="chrome")
    except Exception:
        try:
            return p.chromium.launch()
        except Exception as e:
            raise Problem(f"no browser for motion scenes: install Google Chrome, or `uvx playwright install chromium` ({str(e).splitlines()[0]})")


def mouth(cfg, s, rows, starts):
    """How far a character's mouth is open, 30 times a second, from the loudness of that character's own lines."""
    import numpy as np, wave
    out = {}
    for how, r, a in zip(s["delivery"], rows, starts):
        if how.get("by") in cfg["cast"] and r.get("file"):
            with wave.open(str(cfg["root"] / "audio" / r["file"])) as w:
                x, step = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768, w.getframerate() // 30
            v = np.sqrt((x[:len(x) // step * step].reshape(-1, step) ** 2).mean(1))
            v = np.clip(v / (np.percentile(v, 92) + 1e-6), 0, 1) ** .8 if len(v) else v
            out.setdefault(how["by"], []).append({"start": a, "open": [0, *[round(float(q), 2) if q > .12 else 0 for q in v], 0]})
    return out


def data(cfg, s, rows, starts, length):
    images = {}
    for it in s.get("items", []):
        if it.get("kind") == "image":
            f = cfg["root"] / it["file"]
            if not f.exists():
                raise Problem(f'scene "{s["id"]}": no picture {it["file"]}')
            from PIL import Image
            w, h = Image.open(f).size
            images[it["id"]] = {"w": w, "h": h, "src": f"data:image/{f.suffix[1:].replace('jpg', 'jpeg')};base64," + base64.b64encode(f.read_bytes()).decode()}
    st, ty = stage(cfg, s.get("title"))
    return {"W": cfg["W"], "H": cfg["H"], "style": cfg["style"], "stage": st, "titleY": ty, "title": s.get("title"), "items": s.get("items", []), "edges": s.get("edges", []),
            "actions": cues.actions(s, rows, starts), "length": length, "images": images, "cast": cfg["cast"], "mouth": mouth(cfg, s, rows, starts), "lines": [{"text": t, "start": a, "dur": r["dur"]} for t, a, r in zip(s["lines"], starts, rows)]}


def frames(cfg, s, d, times, out, layout_only=False):
    from playwright.sync_api import sync_playwright
    page_file = cfg["root"] / s["page"] if s.get("page") else None
    if page_file and not page_file.exists():
        raise Problem(f'scene "{s["id"]}": no page {s["page"]}')

    n = 1 if layout_only or len(times) < 8 else WORKERS

    def part(k):
        with sync_playwright() as p:
            b = browser(p)
            try:
                pg, errors = b.new_page(viewport={"width": cfg["W"], "height": cfg["H"]}), []
                pg.on("pageerror", lambda e: errors.append(str(e)))
                if page_file:
                    pg.goto(page_file.as_uri())
                else:
                    pg.set_content("<!doctype html><meta charset=utf-8><body style='margin:0;overflow:hidden'></body>")
                    pg.add_script_tag(content=(HERE / "motion.js").read_text("utf8") + (HERE / "character.js").read_text("utf8"))
                bad = pg.evaluate("d => window.setup(d)", d) or []
                if bad:
                    raise Problem(f'scene "{s["id"]}": ' + "; ".join(bad))
                for i, t in [] if layout_only else list(enumerate(times))[k::n]:
                    pg.evaluate("t => window.seek(t)", t)
                    pg.screenshot(path=str(out / f"{i:05d}.jpg"), type="jpeg", quality=94)
                if errors:
                    raise Problem(f'scene "{s["id"]}": error in the page: {errors[0]}')
            except Problem:
                raise
            except Exception as e:
                raise Problem(f'scene "{s["id"]}": {str(e).splitlines()[0]}')
            finally:
                b.close()
    with ThreadPoolExecutor(WORKERS) as pool:
        list(pool.map(part, range(n)))


def hyperframes(cfg, s, d, target):
    proj = cfg["root"] / s["hyperframes"]
    if not (proj / "index.html").exists():
        raise Problem(f'scene "{s["id"]}": {s["hyperframes"]} has no index.html')
    (proj / "timing.js").write_text("window.TIMING = " + json.dumps({"lines": d["lines"], "length": d["length"]}))
    tmp = target.with_name(target.stem + ".part.mp4")
    r = subprocess.run(["npx", "-y", HYPERFRAMES, "render", str(proj), "-o", str(tmp), "-f", str(cfg["fps"]), "--quiet"], capture_output=True, text=True,
                       env={**os.environ, "HYPERFRAMES_NO_TELEMETRY": "1", "DO_NOT_TRACK": "1"})
    if r.returncode or not tmp.exists():
        raise Problem(f'scene "{s["id"]}": HyperFrames failed: {(r.stderr or r.stdout).strip()[-500:]}')
    tmp.replace(target)


def key(cfg, s, d):
    src = [HERE / "motion.js", HERE / "character.js"] if not (s.get("page") or s.get("hyperframes")) else sorted(p for p in (cfg["root"] / (s.get("hyperframes") or Path(s["page"]).parent)).rglob("*") if p.is_file() and p.name != "timing.js" and "node_modules" not in p.parts and "renders" not in p.parts)
    return digest({k: v for k, v in s.items() if k not in (*SOUND_ONLY, "transition", "delivery")}, {k: v for k, v in d.items() if k != "images"}, cfg["fps"], [(p.name, p.read_bytes().hex() if p.stat().st_size < 3e5 else p.stat().st_mtime_ns) for p in src], [digest(i["src"]) for i in d["images"].values()])


def render(cfg, s, rows, starts, length, out):
    """Makes (or keeps) the silent video of a motion scene and returns its path."""
    d = data(cfg, s, rows, starts, length)
    target, keyfile, k = out / f'{s["id"]}.motion.mp4', out / f'{s["id"]}.motion.key', None
    k = key(cfg, s, d)
    if target.exists() and keyfile.exists() and keyfile.read_text() == k:
        return target
    if s.get("hyperframes"):
        hyperframes(cfg, s, d, target)
    else:
        tmp = Path(tempfile.mkdtemp(prefix="motion-", dir=out))
        try:
            frames(cfg, s, d, [i / cfg["fps"] for i in range(int(length * cfg["fps"] + .999))], tmp)
            part = target.with_name(target.stem + ".part.mp4")
            ffmpeg("-framerate", cfg["fps"], "-i", tmp / "%05d.jpg", "-c:v", "libx264", "-preset", "veryfast", "-crf", 14, "-pix_fmt", "yuv420p", part)
            part.replace(target)
        finally:
            shutil.rmtree(tmp)
    keyfile.write_text(k)
    return target


def still(cfg, s, rows, starts, length, times, out):
    """Pictures at some moments, for the storyboard. Also finds layout mistakes, in about a second per scene."""
    d = data(cfg, s, rows, starts, length)
    tmp = folder(cfg, "storyboard")
    with tempfile.TemporaryDirectory(dir=tmp) as t:
        frames(cfg, s, d, times, Path(t))
        made = []
        for i, f in enumerate(sorted(Path(t).glob("*.jpg"))):
            made.append(out / f'{s["id"]}-{i}.jpg')
            shutil.move(f, made[-1])
    return made
