"""Render a then-and-again story JSON to a stick-figure mp4 with voice-over.

Pipeline:
  1. adapter.build_plan       story JSON -> scenes
  2. tts.make_scene_audio     one voice clip per scene (or none / pre-recorded)
  3. tts.scene_duration       each scene lasts as long as its voice clip (+ pause)
  4. StickRenderer + ffmpeg   frames -> video track
  5. tts.build_track + ffmpeg voice clips -> audio track, muxed into the mp4

Examples:
  python3 render_episode.py story.json -o out/ep.mp4 --tts files --files-dir voice/
  ELEVENLABS_API_KEY=... python3 render_episode.py story.json -o out/ep.mp4 \
      --tts elevenlabs --voice-id VOICE_ID
  python3 render_episode.py story.json -o out/ep.mp4 --tts edge
  python3 render_episode.py story.json -o out/ep.mp4            # silent draft
  python3 render_episode.py story.json -o out/ep.mp4 --cast ponytail,afro --tts none
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from adapter import build_plan
from cast import available, resolve
from stick_renderer import StickRenderer
from tts import build_track, make_scene_audio, scene_duration


def _render_video(scenes, out_path, width, height, fps, preview=None, preview_at=1.0, layout="comic"):
    renderer = StickRenderer(width=width, height=height, fps=fps, layout=layout)
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{width}x{height}", "-r", str(fps),
        "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p",
        str(out_path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    frame_idx = 0
    preview_frame = int(preview_at * fps)
    try:
        for scene in scenes:
            n_frames = max(1, round(scene["duration"] * fps))
            for i in range(n_frames):
                img = renderer.render_frame(scene, i / fps, frame_idx)
                if preview and frame_idx == preview_frame:
                    img.save(preview)
                proc.stdin.write(img.tobytes())
                frame_idx += 1
    finally:
        proc.stdin.close()
        rc = proc.wait()
    if rc != 0:
        sys.exit(f"ffmpeg (video) exited with status {rc}")
    return frame_idx / fps


def _mux(video, audio, out_path):
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", str(video), "-i", str(audio),
        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
        "-shortest", "-movflags", "+faststart",
        str(out_path),
    ]
    rc = subprocess.run(cmd).returncode
    if rc != 0:
        sys.exit(f"ffmpeg (mux) exited with status {rc}")


def render(story_path, out_path, width=1080, height=1920, fps=30, tts="none",
           voice_id=None, edge_voice=None, files_dir=None, work_dir=None,
           preview=None, preview_at=1.0, style="auto", layout="comic", figures="sprite",
           cast_names=None):
    with open(story_path, encoding="utf-8") as f:
        story = json.load(f)
    cast = resolve(cast_names) if cast_names else None
    plan = build_plan(story, style=style, layout=layout, figures=figures, cast=cast)
    scenes = plan["scenes"]

    work = Path(work_dir or Path(out_path).with_suffix("").as_posix() + "_work")
    clips = make_scene_audio(scenes, work, provider=tts, voice_id=voice_id,
                             edge_voice=edge_voice, files_dir=files_dir)
    for sc, clip in zip(scenes, clips):
        sc["duration"] = scene_duration(sc, clip)

    video_only = work / "video_only.mp4"
    work.mkdir(parents=True, exist_ok=True)
    total = _render_video(scenes, video_only, width, height, fps, preview, preview_at, layout=layout)

    track = work / "voice_track.wav"
    build_track(scenes, clips, track)
    _mux(video_only, track, out_path)

    used_voice = sum(1 for c in clips if c is not None)
    print(f"Wrote {out_path}: {len(scenes)} scenes, {total:.1f}s, "
          f"{used_voice} voiced scenes (tts={tts})")
    return plan


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("story", nargs="?", help="story-stage JSON from then-and-again")
    ap.add_argument("-o", "--out", default="episode.mp4")
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=1920)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--tts", choices=["none", "files", "elevenlabs", "edge"], default="none")
    ap.add_argument("--voice-id", default=os.environ.get("ELEVENLABS_VOICE_ID"),
                    help="ElevenLabs voice id")
    ap.add_argument("--edge-voice", default=None, help="edge-tts voice, e.g. en-US-GuyNeural")
    ap.add_argument("--files-dir", default=None, help="folder of scene_01.mp3, scene_02.mp3 ... for --tts files")
    ap.add_argument("--work-dir", default=None, help="where clips and intermediates go")
    ap.add_argument("--preview", help="save one frame to this PNG")
    ap.add_argument("--preview-at", type=float, default=1.0, help="seconds into the episode")
    ap.add_argument("--style", choices=["auto", "bible", "modern", "plain"], default="auto",
                    help="auto picks per scene from the beat; plain = original cream/ink look")
    ap.add_argument("--cast", default=None,
                    help="comma-separated characters for this video, e.g. ponytail,narrator (--list-cast shows names)")
    ap.add_argument("--list-cast", action="store_true", help="list available characters and exit")
    ap.add_argument("--figures", choices=["sprite", "stick"], default="sprite",
                    help="sprite = cut-out characters from cast/; stick = drawn stick figures")
    ap.add_argument("--layout", choices=["comic", "fullbleed"], default="comic",
                    help="comic = panel with gutter and speech bubble; fullbleed = full frame with caption box")
    args = ap.parse_args()
    if args.list_cast:
        from cast import DESCRIPTIONS
        for name in available():
            print(f"{name}: {DESCRIPTIONS.get(name, '')}")
        return
    if not args.story:
        ap.error("story is required unless --list-cast is given")
    cast_names = [c.strip() for c in args.cast.split(",") if c.strip()] if args.cast else None
    render(args.story, args.out, args.width, args.height, args.fps,
           tts=args.tts, voice_id=args.voice_id, edge_voice=args.edge_voice,
           files_dir=args.files_dir, work_dir=args.work_dir,
           preview=args.preview, preview_at=args.preview_at,
           style=args.style, layout=args.layout, figures=args.figures,
           cast_names=cast_names)


if __name__ == "__main__":
    main()
