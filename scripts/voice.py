"""Stage "voice": one WAV per spoken line. A line is made again only when its words or voice change."""
import json, os, threading, wave
from functools import lru_cache
from pathlib import Path
import align
from common import Problem, ffmpeg, folder, language, line_file, said

KOKORO = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"


def kokoro_dir():
    for d in (os.environ.get("KOKORO_DIR"), "~/.cache/kokoro-onnx", "~/.cache/pipecat/kokoro-onnx"):
        if d and (p := Path(d).expanduser()).joinpath("kokoro-v1.0.onnx").exists() and p.joinpath("voices-v1.0.bin").exists():
            return p


def speaker(v):
    """Returns speak(text, file). Only local voices: nothing is sent out and nothing costs money."""
    if v["engine"] == "kokoro":
        d = kokoro_dir()
        if not d:
            raise Problem("Kokoro voice files not found. Download both (about 340 MB) into ~/.cache/kokoro-onnx, "
                          f"or set KOKORO_DIR:\n  {KOKORO}kokoro-v1.0.onnx\n  {KOKORO}voices-v1.0.bin")
        try:
            import soundfile
            from kokoro_onnx import Kokoro
        except ImportError as e:
            raise Problem(f"{e}. Start this script with `uv run`, or install requirements.txt")
        k = Kokoro(str(d / "kokoro-v1.0.onnx"), str(d / "voices-v1.0.bin"))

        def speak(text, f, how):
            name = how.get("voice", v["name"])
            if name not in k.get_voices():
                raise Problem(f'voice "{name}" not found. Voices: {", ".join(k.get_voices())}')
            a, rate = k.create(text, voice=name, speed=how.get("speed", v["speed"]), lang=how["lang"])
            soundfile.write(f, a, rate, subtype="PCM_16")
    elif v["engine"] == "piper":  # "name" is the path of a .onnx voice
        try:
            from piper import PiperVoice
            from piper.config import SynthesisConfig
        except ImportError:
            raise Problem("Piper is not installed. Start with `uv run --with piper-tts ...`")
        load = lru_cache(None)(lambda name: PiperVoice.load(str(Path(name).expanduser())))

        def speak(text, f, how):
            with wave.open(str(f), "wb") as w:
                load(how.get("voice", v["name"])).synthesize_wav(text, w, syn_config=SynthesisConfig(length_scale=1 / how.get("speed", v["speed"])))
    elif v["engine"] == "none":  # silent draft, to test timing only; the qa stage refuses it

        def speak(text, f, how):
            with wave.open(str(f), "wb") as w:
                w.setparams((1, 2, 24000, 0, "NONE", ""))
                w.writeframes(b"\0\0" * int(24000 * max(1, len(text) / 15)))
    else:
        raise Problem('voice engine must be "kokoro", "piper" or "none"')
    return speak


def run(cfg):
    v, out, made, speak, table = cfg["voice"], folder(cfg, "audio"), 0, None, {}
    for s in cfg["scenes"]:
        rows = table[s["id"]] = []
        for i, (text, how) in enumerate(zip(s["lines"], s["delivery"])):
            f = out / line_file(cfg, s, i)
            if not f.exists():
                tmp = f.with_name(f"{f.stem}.{os.getpid()}-{threading.get_ident()}.part.wav")  # two videos may speak at the same time
                if how.get("file"):  # a real person's recording, or a part of one
                    a, b = how.get("from", 0), how.get("to")
                    ffmpeg("-ss", a, *(["-t", b - a] if b else []), "-i", cfg["root"] / how["file"], "-vn", "-ac", 1, "-ar", 24000, "-c:a", "pcm_s16le", tmp)
                else:
                    speak = speak or speaker(v)
                    speak(said(cfg, s, i), tmp, {**how, "lang": language(cfg, how)})
                tmp.replace(f)
                made += 1
            with wave.open(str(f)) as w:
                rows.append({"text": text, "file": f.name, "dur": round(w.getnframes() / w.getframerate(), 3)})
            words = how.get("say") or text  # "say" in another script gives word times only when it has the same words
            if v["engine"] != "none" and len(words.split()) == len(text.split()):
                rows[-1].update(align.words(f, words, rows[-1]["dur"], language(cfg, how)))
    (out / f"timings-{cfg['name']}.json").write_text(json.dumps(table, indent=1, ensure_ascii=False))
    n = sum(map(len, table.values()))
    print(f"voice: {n} lines, {made} new, {sum(r['dur'] for x in table.values() for r in x):.0f}s of speech")
    for sid, rs in table.items():
        for i, r in enumerate(rs):
            if r.get("heard", 1) < .6 and cfg["voice"]["lang"].startswith("en"):
                print(f'  listen to {sid} line {i}: it sounds like "{r["sounds_like"]}". If the voice is wrong, use "say"')
    if v["engine"] != "none" and not any("words" in r for rs in table.values() for r in rs):
        print("  note: word times are estimated (faster-whisper base.en is not on this computer; see references/dependencies.md)")
