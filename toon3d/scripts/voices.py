"""Natural Hindi and Hinglish lines with OmniVoice -> voices/SCENE-LINE-WHO.wav, and "file" in the settings.
Its weights are for NON-COMMERCIAL use only. The voices come from voice-refs/ID.wav: computer voices (Kokoro), no real person.
"speak": a fully English line in English letters, clearer than Devanagari ("say" stays, for the mouth).
Start it with scripts/voices.sh [SEED SCENE-LINE ...]; without names: every line that has no file yet."""
import json, os, sys, time, torch, numpy as np, soundfile as sf
from pathlib import Path
from omnivoice import OmniVoice
R = Path(__file__).resolve().parent.parent; torch.set_num_threads(8); f = R / os.environ["CFG"]; cfg = json.loads(f.read_text()); (R / "voices").mkdir(exist_ok=True)
REF = "Every morning, the office has the same problem. Everybody is busy, but nobody is working!"  # what voice-refs/*.wav say
seed = int(sys.argv[1]) if len(sys.argv) > 1 else 11; only = sys.argv[2:]; V = {}
m = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map="cpu", dtype=torch.float32)
for s in cfg["scenes"]:
    for i, l in enumerate(s.get("lines", [])):
        k = f'{s["id"]}-{i}'; who = l.get("by", "narrator"); o = R / f"voices/{k}-{who}.wav"
        if (k not in only) if only else o.exists():
            if o.exists(): l["file"] = f"voices/{o.name}"
            continue
        if who not in V: V[who] = m.create_voice_clone_prompt(str(R / f"voice-refs/{who}.wav"), REF)
        torch.manual_seed(seed); b = time.time(); a = np.asarray(m.generate(text=l.get("speak") or l.get("say", l["text"]), language="en" if l.get("speak") else "hi", voice_clone_prompt=V[who], num_step=16, speed=float(os.environ.get("SPEED", 1.08)))[0]).squeeze()
        q = np.where(np.abs(a) > .02 * np.abs(a).max())[0]; a = a[max(0, q[0] - 480):q[-1] + 1900]
        sf.write(o, a / np.abs(a).max() * .7, 24000, subtype="PCM_16"); l["file"] = f"voices/{o.name}"; print(k, who, f"{len(a) / 24000:.2f}s made in {time.time() - b:.0f}s", flush=True)
f.write_text(json.dumps(cfg, indent=1, ensure_ascii=False))
