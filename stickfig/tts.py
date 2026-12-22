"""Voice-over (TTS) for the stick-figure pipeline.

One clip per scene. Each scene's on-screen length is set from its clip's
duration (plus a short pause), not from the story's "seconds" guess.

Providers:
  elevenlabs  needs ELEVENLABS_API_KEY and a voice id (--voice-id or env ELEVENLABS_VOICE_ID)
  edge        free Microsoft neural voices via the edge-tts package; needs internet access
  files       use pre-recorded clips: <dir>/scene_01.mp3, scene_02.mp3, ...
  none        no audio; length estimated from word count (for silent drafts)
"""

import asyncio
import json
import math
import os
import subprocess
from pathlib import Path

import requests

SCENE_PAUSE_S = 0.4          # silence after each voice clip
MIN_SCENE_S = 1.5
WORDS_PER_SECOND = 2.6       # used only by the "none" provider
ELEVEN_URL = "https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
ELEVEN_MODEL = "eleven_multilingual_v2"
EDGE_VOICE_DEFAULT = "en-US-GuyNeural"


def audio_duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(json.loads(out.stdout)["format"]["duration"])


def _elevenlabs(text, out_path, voice_id):
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        raise RuntimeError("ELEVENLABS_API_KEY is not set")
    if not voice_id:
        raise RuntimeError("ElevenLabs needs a voice id (--voice-id or ELEVENLABS_VOICE_ID)")
    r = requests.post(
        ELEVEN_URL.format(voice_id=voice_id),
        params={"output_format": "mp3_44100_128"},
        headers={"xi-api-key": key, "content-type": "application/json", "accept": "audio/mpeg"},
        json={"text": text, "model_id": ELEVEN_MODEL},
        timeout=60,
    )
    r.raise_for_status()
    Path(out_path).write_bytes(r.content)


def _edge(text, out_path, voice):
    import edge_tts  # imported here so other providers don't need it

    async def run():
        await edge_tts.Communicate(text, voice or EDGE_VOICE_DEFAULT).save(str(out_path))

    asyncio.run(run())


def make_scene_audio(scenes, work_dir, provider="none", voice_id=None, edge_voice=None,
                     files_dir=None):
    """Return a list of clip paths (or None for the 'none' provider), one per scene.

    scenes: list of dicts with 'caption' (the voice-over text) and 'n'.
    """
    work_dir = Path(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)
    clips = []
    for i, sc in enumerate(scenes, start=1):
        text = sc.get("caption", "").strip()
        if provider == "none" or not text:
            clips.append(None)
            continue
        if provider == "files":
            src = Path(files_dir) / f"scene_{i:02d}.mp3"
            if not src.exists():
                raise FileNotFoundError(f"missing voice clip: {src}")
            clips.append(src)
            continue
        out = work_dir / f"scene_{i:02d}.mp3"
        if provider == "elevenlabs":
            _elevenlabs(text, out, voice_id)
        elif provider == "edge":
            _edge(text, out, edge_voice)
        else:
            raise ValueError(f"unknown TTS provider: {provider}")
        clips.append(out)
    return clips


def scene_duration(scene, clip):
    """Seconds this scene should last: voice length + pause, or an estimate."""
    if clip is not None:
        return max(MIN_SCENE_S, audio_duration(clip) + SCENE_PAUSE_S)
    words = len(scene.get("caption", "").split())
    if words == 0:
        return max(MIN_SCENE_S, scene.get("duration", 4.0))
    return max(MIN_SCENE_S, math.ceil(words / WORDS_PER_SECOND * 10) / 10 + SCENE_PAUSE_S)


def build_track(scenes, clips, out_wav):
    """Lay the scene clips end to end, each padded to its scene length, into one wav.

    Returns total duration in seconds. Scenes with no clip get silence.
    """
    parts = []
    for sc, clip in zip(scenes, clips):
        dur = sc["duration"]
        part = Path(out_wav).with_suffix("").as_posix() + f"_s{len(parts):02d}.wav"
        if clip is None:
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi",
                   "-i", "anullsrc=r=44100:cl=stereo", "-t", f"{dur:.3f}", part]
        else:
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(clip),
                   "-af", f"apad=whole_dur={dur:.3f}", "-t", f"{dur:.3f}",
                   "-ar", "44100", "-ac", "2", part]
        subprocess.run(cmd, check=True)
        parts.append(part)

    listing = Path(out_wav).with_suffix(".txt")
    listing.write_text("".join(f"file '{Path(p).resolve()}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", str(listing), "-c", "copy", str(out_wav)], check=True)
    return sum(sc["duration"] for sc in scenes)
