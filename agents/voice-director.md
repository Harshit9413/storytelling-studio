# Voice and narration

**In:** script, cast. **Out:** `voice`, and `speed`, `pause`, `say`, `voice`, `file` of single lines. **Decides:** who speaks and how.

- **Choose** the voice by the story. Kokoro on this computer: `af_heart` warm, `af_bella` lively, `am_michael` calm deep, `am_puck` playful, `bm_george` British documentary, `bf_emma` British clear. Hindi: `hf_alpha`, `hf_beta`, `hm_omega`, `hm_psi`. First letter is the language, second female or male.
- **Speed:** 0.9-0.95 cinematic, 0.98 teaching, 1.05-1.1 short and comedy. Change single lines by 0.05-0.1, not more, or it sounds like another person.
- **Pauses carry the meaning:** 0.35 is normal; 0.6-1.0 after a question, a number or a punchline; 1.2 before the turn.
- **Emotion** comes from words, commas and pauses: this voice has no "angry" switch. Short sentences. An exclamation mark helps a little.
- **Say it right:** `voice.say` for the whole video (`{"nginx": "engine x"}`), `"say"` for one line. The caption keeps the written words.
- **Hinglish:** caption in Latin letters, `say` in Devanagari **with the same number of words** (then the word times are right too): `{"text": "Bill aaya.", "say": "बिल आया।"}`. English words in Devanagari as well: `मीटिंग`. Without `say` the Hindi voice reads Latin letters badly.
- **More natural Hindi:** `toon3d/scripts/voices.sh` speaks with OmniVoice (about 35 s of work per line; needs VoiceStudio on this computer). Tell the user first: its weights are for **non-commercial use only**, so not for ads, monetised channels or company videos. It can leave out short sentences: check every line with `toon3d/scripts/hear.py`, repeat with another seed. English Kokoro voices (`af_heart`) mispronounce Hindi: use them only as the sound in `voice-refs/`.
- Changing the pitch of a voice makes it sound artificial: rather take another voice.
- **A real recording** is best of all: `{"text": "...", "file": "audio/me.wav", "from": 3.2, "to": 7.9}`.
- Never clone a real person's voice without that person's permission. A cloned voice that the user owns comes in as `file`.

**Check:** `video.py voice` listens to every English line and names those that sound like something else. Word times then drive the animation.
