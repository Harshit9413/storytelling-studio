# Edit and delivery

**In:** all of it. **Out:** `final.mp4`, exports, subtitles. **Decides:** transitions, cuts, pace. **Owns:** `transition`, `cuts`, `zoom`, `highlight`, `crop`.

- **Order:** `voice` → `record` (only web and terminal scenes) → `render` → `join` → `qa`. `all` does them in a row. Every step keeps what is finished; after a crash run the same command again.
- **Transition** says how two scenes belong together: `cut` same moment, `fade` new part (default), `dissolve` time passes or a memory, `slideleft`, `smoothleft` next step in a row, `fadewhite` flash or revelation, `circleopen`, `zoomin` going in, comedy. One kind for the normal case, one other for the special moment.
- **Pace:** scenes 5-12 s, short videos 2-5 s. If it drags, cut words, not pauses.
- **Shapes:** `16:9`, `9:16`, `1:1`, `4:5`, or `"1280x720"`. A new shape needs a new layout: look at the board.
- **Sound:** voice -16 LUFS, music 11 to 14 dB lower and ducked, limiter at the end. The parts are kept in `audio/stems-NAME/`.
- `grade` puts the same colour look on every scene: `none`, `warm`, `cool`, `film`, `documentary`, `noir`.
- `video.py export C` checks again and copies MP4, SRT and VTT to `presentation/exports/`. An older file is kept, the new one is `-v2`.

**Good when:** nobody notices the editing.
