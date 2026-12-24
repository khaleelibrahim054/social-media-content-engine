Build the HyperFrames composition for this reel.

1. Read `script.json`, `durations.json`, `page.json`, `feedback.json`, and `agent_errors.txt` if present.
2. If `previous/composition/` exists, start from it and make the smallest change that satisfies the feedback and the
   new durations. Otherwise start from the template in `composition/`.
3. One scene per script scene, lasting exactly its `durations.json` value; `audio/voice.wav` as the voice track;
   `on_screen_text` as the caption; `visual` describes what to animate. Follow the composition rules in CLAUDE.md.
4. Use `npx hyperframes preview` only if you need to inspect; do **not** render — the worker renders.
5. Append the changes to `CHANGES.md`. Stop.
