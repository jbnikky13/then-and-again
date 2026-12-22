# Prompt addendum for then-and-again's story stage

**Status:** applied in `jbnikky13/then-and-again`, branch `stick-figure-poses`, draft PR #1. Edits to `api/generate.js` only, inside the story-stage template string.

## What changed in the story prompt

1. **Graphic guidance.** After the existing graphic-types line:
   > For any on-screen sentence or stat, use stat_card or text_animation with content of 8 words or fewer.

2. **Pose field.** Added after the graphic-types line:
   > Each scene also gets "pose": exactly one of idle, talk, point, wave, think, celebrate, shrug, sad, for the stick-figure video. Choose by the scene's emotional job: HOOK and explainer narration use talk; BIBLICAL PROBLEM, loss or failure use sad; QUESTION uses think; naming a source or statistic uses point; a greeting or introduction uses wave; resolution or the modern solution working uses celebrate; open debate or uncertainty uses shrug; a silent beat uses idle. Never invent other pose names.

3. **JSON shape.** Each scene object gains `"pose":""` after `"sound"`.

## Why

The renderer can only draw the eight poses above. It reads `graphic.type` only for `stat_card` and `text_animation`, so the other graphic types are skipped in the stick-figure video. The adapter still falls back to keyword rules if `pose` is missing or invalid, so output without the field still renders.
