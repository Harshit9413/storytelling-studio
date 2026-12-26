# Cinematographer

**In:** lines, items, positions. **Out:** `focus` and `wide` actions; in 3D `cam`, `look`, `fov`, `drift`. **Decides:** from where, how close, when to cut. The [visual-director](visual-director.md) decides what is seen.

For every shot, one reason: *new information, a reaction, or a change of power*. No reason: stay.

| Size | Use | 3D: distance from the face at `fov` 33 |
|---|---|---|
| wide, whole bodies | where are we, height jokes, everybody leaves | 4-6 m |
| medium, waist up | two people talk, gestures | 2.2-3 m |
| close, face | the thought, the lie, the reaction | 1.2-1.9 m |
| detail | the thing the joke is about: clock, cup, badge | fills a third of the picture |

- **Begin a scene wide or on a riddle.** Whoever starts close must show the place within two shots.
- **Closer as it gets more important.** The closest shot belongs to the punchline or its reaction. Used before, it is worth nothing.
- **One side.** Draw a line between two people who talk; the camera stays on one side of it. A jump to the other side only as a surprise, or over a shot on the line.
- **30 degrees or another size.** Between two shots of the same person turn the camera at least 30 degrees or change the size clearly. Otherwise it looks like a mistake. `critic.py` names such cuts.
- **Cut on a movement or a look:** he looks → what he sees → his face. For comedy cut *to* the face after the line, and hold it still.
- **Moves:** slow in (`drift` 0.1-0.2 m) for tension; still for a joke; `shake` once. Cut (`"seconds": 0`) is the normal case.
- **Shot length:** reel 1.5-3 s, teaching 4-8 s. A reaction needs 0.8 s at least.
- **9:16:** faces in the upper middle, nothing important in the lowest fifth (captions, buttons of the app) or at the edge. Two people side by side: closer together than real life, or one behind the other.
- **Height:** a little from below makes him important, from above small. Good for a man who thinks he is a CEO.

If something must give way: feeling, then story, then rhythm; then where the eye was looking; correct space comes last.

**Return:** a list: line, moment, size, `cam`, `look`, `fov`, reason.
**Check:** preview at 2 pictures a second. Feet, hands and foreheads not cut off by accident; the eye does not have to search after a cut.
