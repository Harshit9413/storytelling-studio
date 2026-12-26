"""Listens to each spoken line with faster-whisper (MIT, on this computer) to learn when every word is said, and whether it can be understood."""
import difflib, json, re, subprocess
from functools import lru_cache


@lru_cache(1)
def model(name):
    try:
        from faster_whisper import WhisperModel
        return WhisperModel(name, device="cpu", compute_type="int8", local_files_only=True)
    except Exception:
        return None  # not here: word times are estimated by letters


def hear(path, lang):
    """[(word, start, end)] or None"""
    import numpy as np
    m = model("base.en" if lang.startswith("en") else "base")
    if not m:
        return None
    pcm = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-ar", "16000", "-ac", "1", "-f", "f32le", "-"], capture_output=True).stdout
    parts, _ = m.transcribe(np.frombuffer(pcm, np.float32), word_timestamps=True, language=lang.split("-")[0], condition_on_previous_text=False)
    return [(w.word.strip(), round(float(w.start), 3), round(float(w.end), 3)) for p in parts for w in p.words]


def fit(text, dur, heard):
    """Start of every written word. Words that were heard are anchors; the ones between them share the time by letters. Also: part of the words understood."""
    norm = lambda w: re.sub(r"[^\w]", "", w.lower())
    words = text.split()
    pos = [0]
    for w in words:
        pos.append(pos[-1] + len(w) + 1)
    anchors = [(0, 0.0)]
    match = difflib.SequenceMatcher(None, [norm(w) for w in words], [norm(h[0]) for h in heard], autojunk=False).get_matching_blocks()
    hit = 0
    for a, b, n in match:
        for k in range(n):
            hit += 1
            if a + k and heard[b + k][1] > anchors[-1][1]:
                anchors.append((a + k, heard[b + k][1]))
    if hit < len(words) / 2 and len(heard) == len(words):  # right words, other letters (Hindi heard as Urdu): go by their order
        return [h[1] for h in heard], 1.0
    anchors.append((len(words), dur))
    out = []
    for i in range(len(words)):
        (i0, t0), (i1, t1) = next((p, q) for p, q in zip(anchors, anchors[1:]) if p[0] <= i < q[0])
        out.append(round(t0 + (t1 - t0) * (pos[i] - pos[i0]) / max(1, pos[i1] - pos[i0]), 3))
    return out, round(hit / max(1, len(words)), 2)


def words(path, text, dur, lang):
    side = path.with_suffix(".words.json")
    if side.exists():
        return json.loads(side.read_text())
    heard = hear(path, lang)
    if not heard:
        return {}
    w, ok = fit(text, dur, heard)
    out = {"words": w, "heard": ok, "sounds_like": " ".join(h[0] for h in heard)}
    side.write_text(json.dumps(out, ensure_ascii=False))
    return out
