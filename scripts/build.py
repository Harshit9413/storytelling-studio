"""Stages "render" (one file per scene) and "join" (whole video, loudness, music, subtitle files)."""
import json, math, re, subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import cues, draw, motion, music, score, sfx
from common import GRADES, SOUND_ONLY, Problem, chunks, digest, ffmpeg, folder, pauses, probe, recording, timeline, timings

VERSION = 2  # raise when the look changes, so scenes are made again
CROSS = .5  # seconds of a transition


def plan(cfg, s, rows):
    """Everything about a scene that depends on time; used by render, subtitles and qa."""
    durs = [r["dur"] for r in rows]
    f, marks, length, cuts = None, None, 0, []
    if s["type"] not in ("card", "motion"):
        f, marks, length = recording(cfg, s)
        cuts = s.get("cuts", [])
    starts, L, holds = timeline(durs, marks, length, cuts, pauses(s))
    return f, starts, math.ceil(round(L * cfg["fps"], 3)) / cfg["fps"], holds  # whole pictures, so scenes join without drift


def ass_time(t):
    c = round(t * 100)
    return f"{c // 360000}:{c // 6000 % 60:02d}:{c // 100 % 60:02d}.{c % 100:02d}"


def ass_color(h):
    return f"&H00{h[5:7]}{h[3:5]}{h[1:3]}"


def captions(cfg, starts, rows):
    return [c for t, r in zip(starts, rows) for c in chunks(r["text"], t, r["dur"], cfg["cap"][2])]


def ass(cfg, caps, path, length):
    size, margin, _ = cfg["cap"]
    clean = lambda t: t.replace("\\", "/").replace("{", "(").replace("}", ")")
    path.write_text(
        f"[Script Info]\nPlayResX: {cfg['W']}\nPlayResY: {cfg['H']}\nWrapStyle: 0\n[V4+ Styles]\n"
        "Format: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,Bold,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV\n"
        f"Style: C,{cfg['style']['font']},{size},&H00FFFFFF,{ass_color(cfg['style']['dark'])},&H00000000,1,1,3,0,2,{int(cfg['W'] * .06)},{int(cfg['W'] * .06)},{margin}\n"
        f"Style: F,{cfg['style']['font']},{int(size * .8)},&H00FFFFFF,&H70000000,&H70000000,1,3,{max(4, size // 6)},0,9,0,{int(cfg['W'] * .025)},{int(cfg['H'] * .022)}\n"
        "[Events]\nFormat: Layer,Start,End,Style,Text\n"
        + "".join(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},C,{clean(t)}\n" for a, b, t in caps)
        + (f"Dialogue: 0,0:00:00.00,{ass_time(length)},F,{clean(cfg['fiction_label'])}\n" if cfg.get("fiction_label") else ""), "utf8")


def zoom(items, starts, durs, fps, w, h):
    """Smooth zoom to a part of the picture while its line is spoken."""
    z, fx, fy = "1", "0", "0"
    for it in items:
        i, (bx, by, bw, bh) = it.get("line", 0), it["box"]
        Z = min(2.5, 1 / max(bw, bh))
        if Z <= 1.01:
            continue
        a, b = starts[i], starts[i] + durs[i] + .3
        k = f"clip((it-{a:.2f})/0.7,0,1)*clip(({b:.2f}-it)/0.6,0,1)"
        pos = lambda c: min(1, max(0, (c - .5 / Z) / (1 - 1 / Z)))
        z += f"+{Z - 1:.3f}*({k})*({k})*(3-2*({k}))"
        fx = f"if(between(it,{a:.2f},{b:.2f}),{pos(bx + bw / 2):.4f},{fx})"
        fy = f"if(between(it,{a:.2f},{b:.2f}),{pos(by + bh / 2):.4f},{fy})"
    if z == "1":
        return ""
    # twice the size first: zoompan moves in whole pixels and would shake
    return f",scale={w * 2}:{h * 2},zoompan=z='{z}':x='(iw-iw/zoom)*({fx})':y='(ih-ih/zoom)*({fy})':d=1:s={w}x{h}:fps={fps}"


def fades(cfg, s, nxt):
    """Fade in, fade out: only where a scene is not joined by another transition or a hard cut. The video itself starts at once, or its first picture would be black."""
    return s.get("transition", "cut" if s is cfg["scenes"][0] else "fade") == "fade", (nxt or {}).get("transition", "fade") == "fade"


def scene(cfg, s, rows, out, nxt=None):
    fps, W, H = cfg["fps"], cfg["W"], cfg["H"]
    src, starts, L, holds = plan(cfg, s, rows)
    durs = [r["dur"] for r in rows]
    target, keyfile = out / f'{s["id"]}.mkv', out / f'{s["id"]}.key'
    if s["type"] == "motion":
        src = motion.render(cfg, s, rows, starts, L, out)
    image = cfg["root"] / s["image"] if s.get("image") else None
    stamp = lambda f: f and (f.stat().st_size, f.stat().st_mtime_ns)
    key = digest(VERSION, {k: v for k, v in s.items() if k not in (*SOUND_ONLY, "transition")}, rows, fades(cfg, s, nxt), cfg.get("grade"), cfg.get("fiction_label"), cfg["style"], cfg["format"], fps, cfg["captions"], stamp(src), stamp(image), starts, L)
    if target.exists() and keyfile.exists() and keyfile.read_text() == key:
        return f'{s["id"]}: already done'
    args, titles = [], folder(cfg, f"titles/{cfg['name']}")
    if s["type"] == "card":
        layers = draw.card(cfg, s, titles)
        for p, *_ in layers:
            args += ["-loop", 1, "-framerate", fps, "-t", f"{L:.3f}", "-i", p]
        v = "[0:v]null[x0]"
        for k, (_, line, order) in enumerate(layers[1:], 1):
            a = max(.15, starts[line] - .1) + .35 * order
            v += (f";[{k}:v]format=rgba,fade=in:st={a:.2f}:d=0.6:alpha=1[l{k}]"
                  f";[x{k - 1}][l{k}]overlay=y='26*pow(1-clip((t-{a:.2f})/0.7,0,1),3)'[x{k}]")
        n, last = len(layers), f"x{len(layers) - 1}"
    else:
        vid = next(x for x in probe(src)["streams"] if x["codec_type"] == "video")
        cx, cy, cw, ch = s.get("crop", [0, 0, 1, 1])
        w0, h0 = vid["width"] * cw, vid["height"] * ch
        whole = s.get("full") or s["type"] == "motion"
        bx, by, bw, bh = (0, 0, W, H) if whole else cfg["box"]
        narrow = w0 < h0 and W > H and not whole
        r = min(bw / w0, bh / h0)  # one scale for both sides: never stretched
        w, h = int(w0 * r) // 2 * 2, int(h0 * r) // 2 * 2
        x, y = (int(W * .92) - w if narrow else bx + (bw - w) // 2), by + (bh - h) // 2
        cuts = s.get("cuts", [])
        shift = "".join(f"-min(max(T-{a:.3f},0),{b - a:.3f})" for a, b in cuts) + "".join(f"+{d:.3f}*gte(T,{e:.3f})" for e, d in holds)
        keep = "*".join(f"not(between(t,{a:.3f},{b:.3f}))" for a, b in cuts)
        v = "[0:v]" + (f"select='{keep}'," if keep else "") + f"setpts='(T{shift})/TB',fps={fps},tpad=stop_mode=clone:stop_duration={L:.2f}"
        if "crop" in s:
            v += f",crop=iw*{cw}:ih*{ch}:iw*{cx}:ih*{cy}"
        for q in s.get("highlight", []):
            i, (qx, qy, qw, qh) = q.get("line", 0), q["box"]
            v += (f",drawbox=x=iw*{qx}:y=ih*{qy}:w=iw*{qw}:h=ih*{qh}:color={cfg['style']['accent'].replace('#', '0x')}:t=6"
                  f":enable='between(t,{starts[i]:.2f},{starts[i] + durs[i]:.2f})'")
        v += zoom(s.get("zoom", []), starts, durs, fps, w, h) or f",scale={w}:{h}:flags=lanczos"
        args = ["-i", src, "-loop", 1, "-framerate", fps, "-t", f"{L:.3f}", "-i", draw.frame(cfg, s, titles, narrow)]
        v += f",setsar=1[c];[1:v][c]overlay={x}:{y}[x]"
        n, last = 2, "x"
    if grade := GRADES[cfg.get("grade", "none")]:
        v += f";[{last}]{grade}[g]"
        last = "g"
    if s.get("captions", cfg["captions"]) or cfg.get("fiction_label"):
        a = out / f'{s["id"]}.ass'
        ass(cfg, captions(cfg, starts, rows) if s.get("captions", cfg["captions"]) else [], a, L)
        esc = re.sub(r"([\\':,\[\];])", r"\\\1", str(a))
        esc = esc.replace("\\", "\\\\")  # once for the filter, once for the graph
        v += f";[{last}]ass={esc}[z]"
        last = "z"
    fc = cfg["style"]["dark"].replace("#", "0x")
    fin, fout = fades(cfg, s, nxt)
    v += f";[{last}]" + (f"fade=t=in:d=0.3:color={fc}," if fin else "") + (f"fade=t=out:st={L - .3:.2f}:d=0.3:color={fc}," if fout else "") + "format=yuv420p[v]"
    for r in rows:
        args += ["-i", cfg["root"] / "audio" / r["file"]]
    v += "".join(f";[{n + i}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={int(t * 1000)}:all=1[a{i}]" for i, t in enumerate(starts))
    v += ";" + "".join(f"[a{i}]" for i in range(len(rows))) + f"amix={len(rows)}:normalize=0,apad[a]"
    part = out / f'{s["id"]}.part.mkv'
    ffmpeg(*args, "-filter_complex", v, "-map", "[v]", "-map", "[a]", "-t", f"{L:.3f}", "-r", fps, "-c:v", "libx264", "-preset", "medium",
           "-crf", 19, "-threads", 4, "-c:a", "pcm_s16le", part)
    part.replace(target)
    keyfile.write_text(key)
    return f'{s["id"]}: {L:.1f}s'


def cross(cfg, s, prev, out):
    """A real transition: the last picture of the scene before moves into the first half second of this one. Kept as SCENE.x.mkv; the clean scene stays."""
    f, before, target, keyfile = out / f'{s["id"]}.mkv', out / f'{prev["id"]}.mkv', out / f'{s["id"]}.x.mkv', out / f'{s["id"]}.x.key'
    key = digest((out / f'{s["id"]}.key').read_text(), (out / f'{prev["id"]}.key').read_text(), s["transition"], VERSION)
    if target.exists() and keyfile.exists() and keyfile.read_text() == key:
        return
    fps, L, png, part = cfg["fps"], float(probe(f)["format"]["duration"]), out / f'{s["id"]}.last.png', out / f'{s["id"]}.x.part.mkv'
    ffmpeg("-sseof", -.3, "-i", before, "-update", 1, png)
    ffmpeg("-loop", 1, "-framerate", fps, "-t", CROSS, "-i", png, "-i", f, "-filter_complex",
           f"[0:v]format=yuv420p,setsar=1,settb=1/{fps}[a];[1:v]fps={fps},setsar=1,settb=1/{fps}[b];[a][b]xfade=transition={s['transition']}:duration={CROSS}:offset=0,format=yuv420p[v]",
           "-map", "[v]", "-map", "1:a", "-t", f"{L:.3f}", "-r", fps, "-c:v", "libx264", "-preset", "medium", "-crf", 18, "-c:a", "copy", part)
    part.replace(target)
    keyfile.write_text(key)
    print(f'render: {s["id"]}: {s["transition"]} from {prev["id"]}', flush=True)


def picture(cfg, i, out):
    """The file of scene i as it goes into the video."""
    s = cfg["scenes"][i]
    return out / (s["id"] + (".x.mkv" if i and s.get("transition", "fade") not in ("fade", "cut") else ".mkv"))


def render(cfg, only=()):
    rows, out, bad = timings(cfg), folder(cfg, f"scenes/{cfg['name']}"), []

    if unknown := set(only) - {s["id"] for s in cfg["scenes"]}:
        raise Problem(f"no such scene: {', '.join(unknown)}")
    after = dict(zip([s["id"] for s in cfg["scenes"]], cfg["scenes"][1:]))

    def one(s):
        try:
            print("render:", scene(cfg, s, rows[s["id"]], out, after.get(s["id"])), flush=True)
        except Problem as e:
            bad.append(f'{s["id"]}: {e}')
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(one, [s for s in cfg["scenes"] if not only or s["id"] in only]))
    if bad:
        raise Problem("these scenes failed, the others are kept:\n  " + "\n  ".join(bad))
    for i, s in enumerate(cfg["scenes"]):
        p = cfg["scenes"][i - 1]
        if picture(cfg, i, out).name.endswith(".x.mkv") and all((out / f'{x["id"]}.mkv').exists() for x in (s, p)):
            cross(cfg, s, p, out)
    if not only:
        remember(cfg, "pictures")


def loudness(path, pre=""):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af", pre + "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    try:
        return json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    except ValueError:
        raise Problem(f"could not measure the sound of {path.name}")


def srt_time(t, dot=","):
    m = round(t * 1000)
    return f"{m // 3600000:02d}:{m // 60000 % 60:02d}:{m // 1000 % 60:02d}{dot}{m % 1000:03d}"


def join(cfg):
    rows, out, subs = timings(cfg), folder(cfg, f"scenes/{cfg['name']}"), folder(cfg, "subtitles")
    at, caps, index, files, hits, beds, sections = 0.0, [], [], [], [], [], []
    for n, s in enumerate(cfg["scenes"]):
        f = picture(cfg, n, out)
        files.append(f.name)
        if not f.exists():
            raise Problem(f'scene "{s["id"]}" is not rendered yet')
        length = float(probe(f)["format"]["duration"])
        _, starts, _, _ = plan(cfg, s, rows[s["id"]])
        caps += [(a + at, b + at, t) for a, b, t in captions(cfg, starts, rows[s["id"]])]
        index.append({"id": s["id"], "start": round(at, 3), "len": round(length, 3), "lines": [round(at + t, 3) for t in starts], "durs": [r["dur"] for r in rows[s["id"]]]})
        hits += [(at + t, *c) for t, *c in cues.sounds(cfg, s, rows[s["id"]], starts, n == 0)]
        if amb := s.get("ambience"):
            beds.append((at, length, amb["sound"], amb.get("gain", -38)))
        sections.append((length, s.get("mood", "explain"), s.get("intensity")))
        at += length
    (out / "list.txt").write_text("".join(f"file '{f}'\n" for f in files))
    (out / "index.json").write_text(json.dumps(index, indent=1))
    name = cfg["name"]
    (subs / f"{name}.srt").write_text("".join(f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{t}\n\n" for i, (a, b, t) in enumerate(caps, 1)), "utf8")
    (subs / f"{name}.vtt").write_text("WEBVTT\n\n" + "".join(f"{srt_time(a, '.')} --> {srt_time(b, '.')}\n{t}\n\n" for a, b, t in caps), "utf8")
    voice = out / "voice.wav"
    ffmpeg("-f", "concat", "-i", out / "list.txt", "-vn", "-c:a", "pcm_s16le", voice)
    m = loudness(voice)
    quiet = float(m["input_i"]) < -60 if m["input_i"] != "-inf" else True
    norm = "anull" if quiet else (f"loudnorm=I=-16:TP=-2:LRA=11:linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}"
                                  f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}")
    stems = folder(cfg, f"audio/stems-{name}")
    fx = sfx.stem(stems / "effects.wav", at, hits, beds)
    args, g = ["-f", "concat", "-i", out / "list.txt"], f"[0:a]{norm},aresample=48000"
    mu = cfg["music"]
    if mu["on"]:
        if mu["file"]:
            f = cfg["root"] / mu["file"]
            if not f.exists():
                raise Problem(f"music file not found: {mu['file']}")
            args += ["-stream_loop", -1, "-i", f]
        elif mu.get("palette"):
            f = stems / f"music-{digest(Path(score.__file__).read_text(), mu['palette'], sections)}.wav"
            if not f.exists():
                for old in stems.glob("music-*.wav"):
                    old.unlink()
                score.compose(f, mu["palette"], sections)
            args += ["-i", f]
        else:
            f = folder(cfg, "audio") / f"music-{int(at // 60 + 1)}min.wav"
            if not f.exists():
                music.make(f, int(at // 60 + 1) * 60)
            args += ["-i", f]
        gain = mu["loudness"] - float(loudness(f)["input_i"])
        g += (f",asplit[v][k];[1:a]volume={gain:.1f}dB,aresample=48000,aformat=channel_layouts=stereo,atrim=0:{at:.3f},afade=t=in:d=2.5,afade=t=out:st={max(0, at - 3.5):.2f}:d=3.5[m]"
              ";[m][k]sidechaincompress=threshold=0.03:ratio=2.5:attack=150:release=900[d];[v][d]amix=2:duration=first:normalize=0")
    if fx:
        args += ["-i", stems / "effects.wav"]
        g += f"[y];[{2 if mu['on'] else 1}:a]aresample=48000[fx];[y][fx]amix=2:duration=first:normalize=0"
    g += ",alimiter=limit=0.79:level=false[a]"
    part = out / "final.part.mp4"
    ffmpeg(*args, "-filter_complex", g, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{at:.3f}", "-movflags", "+faststart", part)
    part.replace(out / "final.mp4")
    sound_sheet(cfg, index, hits, sections)
    remember(cfg, "video")
    print(f"join: {at:.1f}s, {len(index)} scenes, {len(caps)} captions, {len(hits)} sound effects")


def fingerprint(cfg, what):
    """Changes when the pictures (or the whole video) would have to be made again."""
    pic = [{k: v for k, v in s.items() if what == "video" or k not in SOUND_ONLY} for s in cfg["scenes"]]
    files = [(p.name, p.stat().st_mtime_ns) for s in cfg["scenes"] if s["type"] not in ("card", "motion") for p in [cfg["root"] / (s.get("file") or f'recordings/{s["id"]}.mp4')] if p.exists()]
    return digest(VERSION, pic, files, *[cfg.get(k) for k in ("style", "format", "fps", "captions", "grade", "fiction_label", "cast", "voice")], cfg["music"] if what == "video" else 0)


def remember(cfg, what):
    f = folder(cfg, f"scenes/{cfg['name']}") / "made.json"
    made = json.loads(f.read_text()) if f.exists() else {}
    f.write_text(json.dumps({**made, what: fingerprint(cfg, what)}))


def made(cfg, what):
    f = cfg["root"] / "scenes" / cfg["name"] / "made.json"
    return f.exists() and json.loads(f.read_text()).get(what) == fingerprint(cfg, what)


def sound_sheet(cfg, index, hits, sections):
    """The sound of the video, scene by scene, as a page to read: logs/sound-NAME.md"""
    mu, clock = cfg["music"], lambda t: f"{int(t // 60)}:{t % 60:04.1f}"
    out = [f"# Sound of {cfg['name']}", "", f"Music: {'off' if not mu['on'] else mu['file'] or mu.get('palette') or 'soft pads'}, {mu['loudness']} LUFS, lower while somebody speaks. Voice: -16 LUFS.", ""]
    for x, s, (_, mood, power) in zip(index, cfg["scenes"], sections):
        out += [f"## {clock(x['start'])} {x['id']} ({x['len']:.1f} s): music {mood}, {round(100 * (score.MOOD[mood][2] if power is None else power))}%", "", "| Time | Layer | What | Why |", "|---|---|---|---|"]
        rows = [(t, "voice", f"{h.get('by', 'narrator')}: {l}", "") for t, l, h in zip(x["lines"], s["lines"], s["delivery"])]
        rows += [(t, "effect", f"{n} ({g:+d} dB)" if g else n, why) for t, n, g, why in hits if x["start"] <= t < x["start"] + x["len"]]
        if s.get("ambience"):
            rows.append((x["start"], "ambience", s["ambience"]["sound"], s["ambience"]["why"]))
        out += [f"| {clock(t)} | {a} | {b} | {c} |" for t, a, b, c in sorted(rows)] + [""]
    if mu.get("palette"):
        out += ["## Prompt for a music generator or a composer", "", "Only if the built-in music is not enough. Check the licence of the result, then use `music.file`.", "", score.prompt(mu["palette"], sections, [x["id"] for x in index])]
    (folder(cfg, "logs") / f"sound-{cfg['name']}.md").write_text("\n".join(out), "utf8")
