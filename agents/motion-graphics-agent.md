# Semantic motion graphics

**In:** script, the visual director's picture. **Out:** `items`, `edges`, `actions` ([scenes.md](../references/scenes.md)). **Decides:** what moves, when and how.

**Method.** Take the sentence apart. Nouns become items, verbs become actions, the moment is the word itself (`"on": "plans"`).

> "An agent receives a task, plans, and uses tools."
> receives → `send` task to agent · plans → `think`, then a `list` appears · uses tools → `send` to the tool · (result) → `send` back, `step` the list

| The words say | Show |
|---|---|
| goes to, asks, gives, sends | `send`, with what travels as `label` |
| depends on, belongs to, connects | `connect` |
| thinks, waits, calculates | `think` |
| first, then, finally | `step` in a `list` or `timeline` |
| grows, more, faster than | `grow` of `bars` or `line`, `count` of a `number` |
| becomes | `change`, `move` |
| chaos, finds order | `particles` with `gather` or `scatter` |
| right, wrong, fails | `mark` |
| inside, in detail / altogether | `focus` / `wide` |
| no longer matters | `dim`, `hide` |

- Every line needs an action; the settings check refuses a line where nothing happens. The opposite is worse: more than one action a second cannot be read.
- The thing appears with its word, never before: showing the answer early kills the question.
- Leave the last second of a scene still, so it can be understood.
- Not explained by any row? Then it is decoration: leave it out.

**More than the built-in language can do** (3D, maps, special charts, painted styles): `"page"` for your own canvas, SVG or WebGL page, or `"hyperframes"` for a HyperFrames project. Same clock, same sound, same checks. See scenes.md. Use them for a scene that needs them, not for all.

**Check:** `video.py board C [SCENE]` takes seconds. It refuses things that overlap, leave the picture, or lines that run through other things. Look at the picture too.
