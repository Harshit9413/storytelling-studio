"""What is heard in every candidate recording."""
from pathlib import Path
from faster_whisper import WhisperModel
for name in ("deepdml/faster-whisper-large-v3-turbo-ct2", "small"):
    try: m = WhisperModel(name, device="cpu", compute_type="int8", local_files_only=True, cpu_threads=5)
    except Exception as e: print(name, "not here"); continue
    for f in sorted(Path("voices/cand").glob("*.wav")): p, _ = m.transcribe(str(f), language="hi", condition_on_previous_text=False); print(name[-6:], f.stem, " ".join(f"{q.text} ({q.avg_logprob:.2f})" for q in p), flush=True)
