# Quality

**In:** `final.mp4`. **Out:** `planning/NAME-review.json`, all checks "pass", or work for somebody. **Decides:** whether it goes out. This page is about defects. Whether the video works for a viewer is judged by the critics of the [showrunner](showrunner.md), who did not make it.

1. `video.py qa C` plays the whole file: size, format, black, silence, clipping, loudness, missing scenes, voice and captions together. A PROBLEM is a fail.
2. Open every picture it names. Then look closer at busy moments: `ffmpeg -ss T -t 3 -i final.mp4 -vf fps=4,scale=320:-1,tile=6x2 -frames:v 1 look.png`.
3. Read the `.srt` from start to end as a stranger who knows nothing.
4. `studio.py done C review` writes the form with every check and who repairs it. Fill in `result` and `evidence`. Evidence is what you saw ("board and frame loop-3b: label and arrow readable"), not "looks good".
5. A fail goes to `repair_by`, with the scene and what is wrong. After the repair the video is new and gets a new form.

- **Story:** can you say the message in one sentence? Is the question of the hook answered?
- **Pictures:** does each one say what the voice says at that moment? Same people, same colours?
- **Sound:** measured, not heard. Evidence is the qa line and `logs/sound-NAME.md`. Tell the user to listen once.
- **Real people:** label on the screen, nothing hurtful, nothing that could be taken for real.
