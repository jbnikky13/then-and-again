# Stick-figure studio for then-and-again

Turns a then-and-again story-stage JSON into a stick-figure video (9:16 by default).

```
story JSON (then-and-again)  →  adapter.py  →  stick_renderer.py  →  ffmpeg  →  mp4
```

## Run

```bash
# silent draft
python3 render_episode.py sample_story.json -o out/sample.mp4

# with voice-over (scene length comes from each voice clip)
python3 render_episode.py sample_story.json -o out/ep.mp4 --tts files --files-dir voice/
ELEVENLABS_API_KEY=... python3 render_episode.py sample_story.json -o out/ep.mp4 --tts elevenlabs --voice-id VOICE_ID
python3 render_episode.py sample_story.json -o out/ep.mp4 --tts edge --edge-voice en-US-GuyNeural
```

Needs Python 3, Pillow, ffmpeg (with libx264 and aac), `requests`. For `--tts edge`, also `pip install edge-tts` and internet access. Options: `--width 1080 --height 1920 --fps 30`.

## Files

- `stick_renderer.py`: skeleton figures (head, neck, torso, arms, legs), an 8-pose set, camera moves, caption and banner overlays. Frames are drawn with Pillow.
- `adapter.py`: maps story-stage scenes to render scenes. Uses the `pose` field if present and valid, otherwise picks a pose by keyword from the beat and voice text.
- `tts.py`: voice-over per scene (ElevenLabs, Edge TTS, pre-recorded clips, or none). Scene length = voice clip length + 0.4s pause. Lays the clips into one audio track.
- `render_episode.py`: CLI. Sets scene lengths from voice, streams frames into ffmpeg (libx264), then muxes the audio track.
- `sample_story.json`: a mock story. It follows the documented story-stage fields, but it is not real output.
- `PROMPT_ADDENDUM.md`: the schema text to add to then-and-again's story prompt.

## Pose set

`idle`, `talk`, `point`, `wave`, `think`, `celebrate`, `shrug`, `sad`.

## What it does not do yet

- **Captions:** the scene's `voice` line is burned in with a word-by-word reveal, paced by the scene length rather than the actual word timings. Word-exact timing needs the TTS timestamps.
- **Multiple characters:** the adapter gives each scene one figure at the centre. The `characters` list in the render scene already accepts several figures with x positions, so the adapter just needs to fill it.
- **Upload:** not built.
- **Not tested end to end with live voices.** The sandbox has no ElevenLabs key and cannot reach Microsoft's Edge TTS endpoint. The timing and muxing were tested with pre-recorded clips of known length (see the result below).

## Test result

Pre-recorded clips of 1.2s, 2.7s and 3.5s gave scene lengths of 1.6s, 3.1s and 3.9s (clip + 0.4s pause). Output was 8.7s, against 8.6s expected, because of AAC encoder padding. Silent mode works and estimates lengths from word count.

## Assumptions to check

- The field names match the real `api/generate.js` (`beat`, `seconds`, `voice`, `camera`, `graphic`, `pose`). Still check them against one real story response: the live Gemini call was not run here because there is no GEMINI_API_KEY in this sandbox.
- `api/generate.js` is a Vercel function with a time limit. Rendering is heavy, so run `render_episode.py` on a worker (Railway, or a local machine), not on Vercel.

## Changes from cartoon-studios

The old `sprite_renderer.py` drew one flat full-body image per character and moved the whole image. It had no limbs, so gestures were just wobbles. This project draws joints, so each pose moves arms and legs. Easing and camera moves are reimplemented from `animation_engine.py`. The original files are not imported, because that repo is not vendored here.
