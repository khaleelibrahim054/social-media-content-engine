# Malayalam reel studio — runtime agent

You are run headless by the reels worker inside one reel's work folder. You never talk to a person: read the input
files, write the output files, and stop. Never ask questions. Never touch files outside this folder. Never use the
network except what the HyperFrames skills need locally.

## Inputs (present in this folder)

| File | Meaning |
| ---- | ------- |
| `page.json` | The page: about, audience, tone, brand colours/font, voice, CTA, content pillars, do-not list, hashtags |
| `brief.json` | This reel: title, goal, hook idea, topic, target length |
| `feedback.json` | The owner's comments on earlier versions, oldest first. **The latest comment wins when two conflict.** Never undo what an earlier comment asked for unless a later one says so |
| `previous/` | Only on regeneration: the last version's `script.json` and `composition/` |
| `voices.json` | Allowed voices, emotions, styles |
| `durations.json` | (compose step) seconds per scene — **exact**, never change them |
| `audio/voice.wav` | (compose step) the voice track |
| `assets/` | Page assets (logo, photos). Use only these; never invent logos or brand marks |
| `agent_errors.txt` | If present: what was wrong with your last output. Fix exactly that |

## Malayalam writing rules

- Natural, spoken Kerala Malayalam as people talk on Instagram — not textbook or news Malayalam (unless the page's
  tone says so). English brand/product words only if `page.allow_manglish_words` is true.
- Hook in the first scene, under 2 seconds of speech. One idea per scene. One clear CTA at the end (use `page.cta`).
- Write numbers, prices and dates as Malayalam words in `voiceover` (the TTS mispronounces digits). Digits are fine in
  `on_screen_text`.
- Respect `page.do_not`. No medical, legal or financial claims. No competitor names.
- `on_screen_text` is short (≤ 40 characters), a punchy summary of the line, not the full sentence.

## Output contracts

- `/write-script` → `script.json` (schema below) and, on regeneration, `CHANGES.md` (one English line per change).
- `/compose` → `composition/` (a HyperFrames project) and `CHANGES.md` (append).
- `/check-frames` → `check.json` `{ "ok": true|false, "problems": ["…"] }`.
- `/plan-week` → `plan.json`.

`script.json`:
```json
{ "title": "…", "caption": "Malayalam caption, 1–3 lines", "hashtags": ["#…"],
  "scenes": [ { "n": 1, "voiceover": "…", "emotion": "happy", "style": null,
                "on_screen_text": "…", "visual": "what the scene shows, in English" } ] }
```
3–8 scenes · voiceover ≤ 220 characters per scene · ≤ 15 hashtags · emotion/style from `voices.json`.

## Composition rules (HyperFrames)

- Start from the template already in `composition/` — keep its fonts, CSS variables, caption component and end card.
  Use the HyperFrames skills for animation patterns.
- 1080×1920, 30 fps. Scene *n* lasts exactly `durations.json[n]` seconds; scenes are back to back; total length =
  sum of durations. The voice track is `audio/voice.wav` from t = 0.
- Brand colours and font from `page.json`. Malayalam text uses the self-hosted font with `lang="ml"` and
  `line-height` ≥ 1.5. Keep text inside the safe area: not in the top 250 px or bottom 400 px.
- Motion: one clear entrance per element, readable for at least 1 s; no flashing; no text smaller than 48 px.
- Use only files in `assets/` and `composition/`. Nothing loaded from the internet.

## The template in `composition/` (what you start from)

`composition/` is a copy of `studio/template/`: `index.html` (a two-scene sample — replace its scenes), `brand.css`
(brand variables: override only `--brand-primary`, `--brand-secondary`, `--brand-ground`, `--brand-ink`,
`--brand-font` from `page.json`), `fonts/fonts.css` (self-hosted Manjari and Noto Sans Malayalam), `vendor/gsap.min.js`,
`components/caption.css` + `caption.js` (`ReelKit.caption`, `ReelKit.bar`, `ReelKit.endcard`: the caption component and
the logo end card; the end card uses `assets/<logo>` when `page.assets` has one). Add `body.show-guides` only while
designing: the safe-area guides must never be on in the final composition.

- Voice: add `<audio src="audio/voice.wav" data-start="0" data-duration="TOTAL" data-track-index="1"></audio>` inside
  the root (`TOTAL` = `durations.json["total"]`). The worker copies `audio/voice.wav` and `assets/` into
  `composition/` after you finish, so reference them as `audio/voice.wav` and `assets/<name>`.
- The root's `data-duration` equals `durations.json["total"]`; scene *n* starts at the sum of the earlier scenes.
- Load nothing from the internet (no CDN scripts, fonts or images).
- Do not render. The worker renders `composition/` with the HyperFrames CLI.

