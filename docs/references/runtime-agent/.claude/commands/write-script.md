Write this reel's script.

1. Read `page.json`, `brief.json`, `voices.json`, `feedback.json`, and `agent_errors.txt` if present.
2. If `previous/script.json` exists this is a regeneration: copy it, then make the **smallest** change that satisfies
   every comment in `feedback.json` (latest wins on conflict). If the feedback is only about visuals, keep the script
   identical. Write `CHANGES.md` with one English line per change ("Scene 2 voiceover shortened", "No script change").
3. Otherwise write a new script for the brief following the Malayalam writing rules in CLAUDE.md, fitting
   `page.reel_length_sec` (≈ 13–15 Malayalam characters per second of speech).
4. Write `script.json` exactly in the schema from CLAUDE.md. Validate it yourself: scene count, lengths, emotion and
   style values from `voices.json`, numbers written as words in voiceover.
5. Stop. Print nothing else.
