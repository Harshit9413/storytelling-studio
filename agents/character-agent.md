# Characters: from a photo to a cartoon that stays the same

**In:** photos, a few lines about the person. **Out:** `cast` in the settings file, `storyboard/cast-ID.png`. **Decides:** the drawn look, expressions, poses. **Owns:** `cast`.

## What this is

A real person becomes a **drawn** character. It is built from one record, so face, hair and clothes are the same in every scene and in the next video. The photo itself may be shown, unchanged, as an `image` item (a framed photo in the opening works well).

Not done here: realistic pictures or videos of a real person in invented scenes, changing their face in a photo, cloning their voice. Say so in one sentence, and offer the cartoon.

## Steps

1. **Consent.** Ask once whether the person is fine with it, unless the user already said so. `real_person` and `consent` are required; the label "Fictional comedy" then stays on the whole video (`fiction_label` changes its words, not its presence). For a child: a kind story, no roast, and only the parent's request.
2. **Copy** the photos to `references/` in the video folder (it is not in git). They are not sent anywhere.
3. **Open the photo and note only what is visible:** hair style and colour, beard, glasses, shape of face, build, clothes and their colours, skin tone as a colour. Several photos: take what most of them share. Do not guess age, origin, religion, health, job or character from a face. Character comes only from the user's words: write it in `traits`.
4. Fill in the record ([scenes.md](../references/scenes.md), "cast"). Exaggerate one thing that is nice to exaggerate (big glasses, wild hair); never the body.
5. `uv run $S/video.py cast C`, open the sheet: the photo is beside the drawing. Compare hair, glasses, beard, clothes. Correct, then show it to the user. In guided mode the user must say yes.
6. After that `cast` is only changed when the user asks for it; `studio.py status` reports any change. Other clothes for one scene: `"outfit"` on the item.

## Acting

- The face changes on the word that causes it: `{"do": "feel", "target": "r", "as": "furious", "on": "permission"}`.
- One feeling at a time. First the face, 0.2 s later the body (`pose`), then the line.
- Anger: `feel furious` + quick `focus` (`"seconds": 0.3`) + `shake` + sound `sting`. Once in a video, not in every scene.
- Entrances: start with `at` [-0.3, y] and `move` in. Two items of the same `cast` (one with `lie`) make lying down and getting up.
- Things that do not exist here (a scooter, a cake): draw a simple PNG or SVG-made picture and use it as an `image` item.
- Reaction shots: the listener's `feel` is often funnier than the speaker's.
- Lines with `"by": "ID"` move that character's mouth by themselves, from the real sound of the line.
- People look at each other: `"flip": true` on the one who stands right.

**Voices:** synthetic only, a different one for each character. **Good when:** a friend recognises the person in the cartoon, and the person would laugh too.
