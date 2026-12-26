# Animation director (acting and timing)

**In:** lines with word times, shots. **Out:** `feel`, `pose`, `hold` (gaze), `move`, `pulse` with their moments. **Decides:** how a character thinks and moves. **Works with:** [character-agent](character-agent.md) (looks), [cartoon-3d-agent](cartoon-3d-agent.md) (names of faces and poses).

**Thought before movement.** The order never changes: eyes → face → body → word. Usual distances: gaze, 0.1-0.2 s later the face, 0.1-0.2 s later the pose, then the word. All at once looks like a puppet.

| Principle | Here |
|---|---|
| anticipation | before a big action a short one the other way: he leans back, then jumps up (0.15-0.3 s) |
| staging | one idea in one silhouette. Pose readable as a black shape? The other person holds still |
| slow in, slow out | `seconds` 0.3-0.5 for poses. 0.01 only for a cut or a gag |
| overlap | not everything lands together: second person reacts 0.2-0.4 s later; two people never do the same at the same moment, except as the joke |
| arcs and weight | tall and heavy: slower start. Small and light: quick |
| exaggeration | one step more than feels right, on the punchline only |
| hold | after a strong pose nothing for 0.6-1.0 s. The laugh happens there |

- **Listeners act.** Whoever does not speak has a thought: looks at the speaker, away, at the camera. At least one change for each line of the other.
- **One pose for one thought.** A new pose on every word is noise. Two poses a line are enough.
- **Different people move differently.** Write one sentence for each: "he announces everything", "she only moves her eyes". Then keep to it.
- **The look into the camera** is the strongest joke of all: at most twice in a video.
- **Contrast:** wild line, still body; calm line, wild body.
- **Hands and props:** see cartoon-3d-agent, "What went wrong before". Look at each new pose close up.

**Return:** list of actions: line, `on` word or `part`, `delay`, `seconds`, target, value, and the thought in a few words.
**Check:** preview without captions at 4 pictures a second. Can you say what each person thinks, at every moment?
