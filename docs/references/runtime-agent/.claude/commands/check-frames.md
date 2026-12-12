Check the rendered frames in `thumbs/` (three JPEGs from the start, middle and end of the reel).

Look at each image and list concrete problems only:
- Malayalam shown as boxes (□) or broken conjuncts
- text cut off, overlapping, or inside the top 250 px / bottom 400 px
- text too small to read on a phone, or low contrast against the background
- an empty or black frame

Write `check.json`: `{ "ok": true, "problems": [] }` when nothing is wrong, otherwise `ok: false` and one short
English sentence per problem naming the frame. Stop.
