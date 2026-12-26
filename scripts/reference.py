"""Measures a reference video: cuts, pace, colours, loudness, words. Takes principles from it, never its pictures or music."""
import json, re, shutil, subprocess, tempfile
from pathlib import Path
from common import Problem, probe


def fetch(url, out):
    if not shutil.which("yt-dlp"):
        raise Problem("yt-dlp is not installed. Ask the user for the file itself")
    r = subprocess.run(["yt-dlp", "--no-playlist", "-f", "bv*[height<=720]+ba/b[height<=720]/b", "--merge-output-format", "mp4", "-o", str(out / "reference.%(ext)s"), "--", url], capture_output=True, text=True, timeout=600)
    got = [p for p in out.glob("reference.*") if p.suffix in (".mp4", ".mkv", ".webm", ".mov")]
    if r.returncode or not got:
        raise Problem("this link cannot be opened, so nobody has seen the video: " + (r.stderr.strip().splitlines() or ["no reason given"])[-1][:300] + "\nAsk the user for the file, or for screenshots. Do not describe the video from memory")
    return got[0]


def cuts(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-an", "-vf", "scale=320:-2,select='gt(scene,0.28)',showinfo", "-f", "null", "-"], capture_output=True, text=True)
    out = []
    for t in map(float, re.findall(r"pts_time:([\d.]+)", r.stderr)):
        if not out or t - out[-1] > .25:
            out.append(t)
    return out


def loudness_curve(path, seconds):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    pts = [(float(a), float(b)) for a, b in re.findall(r"t:\s*([\d.]+)\s.*?S:\s*(-?[\d.]+)", r)]
    n = min(12, max(1, int(seconds // 3)))
    bins = [[v for t, v in pts if i * seconds / n <= t < (i + 1) * seconds / n and v > -70] for i in range(n)]
    return [round(sum(b) / len(b), 1) if b else None for b in bins]


def colours(path, seconds, tmp):
    from PIL import Image
    page = Image.new("RGB", (64 * 8, 36))
    for i in range(8):
        f = tmp / f"{i}.png"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(seconds * (i + .5) / 8), "-i", str(path), "-frames:v", "1", "-vf", "scale=64:36", str(f)], check=False)
        if f.exists():
            page.paste(Image.open(f).convert("RGB"), (64 * i, 0))
    q = page.quantize(6)
    pal = q.getpalette()
    return ["#%02x%02x%02x" % tuple(pal[i * 3:i * 3 + 3]) for _, i in sorted(q.getcolors(), reverse=True)]


def run(source, outdir):
    import align, qa
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    web = re.match(r"https?://", source)
    path = fetch(source, out) if web else Path(source).expanduser()
    if not path.exists():
        raise Problem(f"no such file: {source}")
    info = probe(path)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    if not v:
        raise Problem("this file has no picture")
    sound = any(s["codec_type"] == "audio" for s in info["streams"])
    sec = float(info["format"]["duration"])
    c = cuts(path)
    edges = [0, *c, sec]
    shots = [round(b - a, 2) for a, b in zip(edges, edges[1:])]
    mid = sorted(shots)[len(shots) // 2]
    third = [sum(1 for t in c if i * sec / 3 <= t < (i + 1) * sec / 3) for i in range(3)]
    res = {"file": str(path), "seconds": round(sec, 1), "size": f"{v['width']}x{v['height']}", "shots": len(shots), "cuts_at": [round(t, 2) for t in c], "shot_seconds": {"shortest": min(shots), "middle": mid, "longest": max(shots)},
           "first_cut_at": round(c[0], 2) if c else None, "cuts_per_third": third}
    with tempfile.TemporaryDirectory(dir=out) as t:
        res["main_colours"] = colours(path, sec, Path(t))
    if sound:
        res["loudness_over_time"] = loudness_curve(path, sec)
        if sec <= 600:
            heard = align.hear(path, "en")
            if heard is not None:
                res["words"] = " ".join(w[0] for w in heard)
                res["words_per_minute"] = round(len(heard) / sec * 60)
        else:
            res["words"] = "not transcribed: longer than 10 minutes"
    times = [(f"{a:.1f}s", (a + b) / 2) for a, b in zip(edges, edges[1:])][:48] if len(shots) > 5 else [(f"{sec * (i + .5) / 16:.1f}s", sec * (i + .5) / 16) for i in range(16)]
    pics = qa.sheets(path, times, out / "shots")
    (out / "reference.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), "utf8")
    print(json.dumps({k: v for k, v in res.items() if k not in ("cuts_at", "words")}, indent=1, ensure_ascii=False))
    print("words and cuts are in", out / "reference.json")
    print("look at:", *pics)
