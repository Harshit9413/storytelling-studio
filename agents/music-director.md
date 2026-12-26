# Music

**In:** script with purposes. **Out:** `music.palette`, and `mood` and `intensity` of each scene. **Decides:** what the viewer feels under the words.

`palette` is the band for the whole video: `cinematic`, `ambient`, `piano`, `documentary`, `suspense`, `inspirational`, `technology`, `corporate`, `minimal`, `energetic`, `educational`, `experimental`, `comedy`, `drama-comedy`.
`mood` is the place in the story: `calm`, `curious`, `explain`, `tension`, `reveal`, `uplift`, `resolve`, `silence`. The music starts a new phrase exactly at the cut, in the same key, and comes home in the last scene.

- Usual way: `curious` → `tension` → `explain` ... → `reveal` → `resolve`. Never one mood for everything.
- `explain` is thin on purpose. When something hard is explained, take `intensity` down, not up.
- `reveal` once, twice at most. `silence` before it doubles it.
- Comedy: `comedy` for lightness, `drama-comedy` when small things are treated as an opera. `silence` for the scene before the punchline.
- `loudness`: -30 under a lot of words, -27 for cinematic with pauses. The music goes down by itself while somebody speaks.

**Honest limits:** the music is made by code. It is original and free to use, and sounds like soft synthesisers, not like a recorded orchestra or a Bollywood band. If the user wants that: `logs/sound-NAME.md` has a prompt with exact times for a music generator or a composer. Put the result in as `music.file` when its licence is clear. Never "like the song X", never call something licensed without having seen the licence.

**Check:** the qa stage notes lines where the voice is hard to hear. You cannot listen: ask the user to.
