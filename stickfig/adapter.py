"""Adapter: then-and-again story JSON -> stick-figure scene plan.

Input is the "story" stage output of api/generate.js. Each scene has:
  n, beat, seconds, voice, visual, graphic {type, content}, camera, sound

Optional new field, added by PROMPT_ADDENDUM.md:
  pose: one of POSE_NAMES

If pose is missing or invalid, a keyword rule picks one from beat and voice.
"""

import re

from stick_renderer import POSE_NAMES

DEFAULT_SECONDS = 4.0
# Types from the story prompt in api/generate.js that carry on-screen text.
BANNER_TYPES = {"stat_card", "text_animation"}

POSE_RULES = [
    ("celebrate", r"\b(finally|won|wins|win|success\w*|solved|solution|celebrat\w*|breakthrough)\b"),
    ("wave", r"\b(hello|hi|hey|welcome|meet|introduc\w*)\b"),
    ("point", r"\b(look|notice|here|this is where|key|the real|evidence|source|study)\b"),
    ("think", r"\b(why|how|what if|wonder\w*|question\w*|think\w*|maybe)\b"),
    ("sad", r"\b(loss|lost|fail\w*|collapse\w*|broke|suffer\w*|death|died|crisis|pain)\b"),
    ("shrug", r"\b(unclear|debate\w*|some say|nobody knows|not sure|uncertain)\b"),
]

CAMERA_RULES = [
    ("slow_pull", r"\b(pull|wide|out)\b"),
    ("slow_push", r"\b(push|close|zoom in|in)\b"),
    ("pan_left", r"\bleft\b"),
    ("pan_right", r"\bright\b"),
    ("shake", r"\b(shake|tremor|impact)\b"),
]


def _seconds(value):
    try:
        s = float(value)
    except (TypeError, ValueError):
        return DEFAULT_SECONDS
    return min(max(s, 1.0), 30.0)


def pick_pose(scene):
    explicit = str(scene.get("pose", "")).strip().lower()
    if explicit in POSE_NAMES:
        return explicit
    text = f"{scene.get('beat', '')} {scene.get('voice', '')}".lower()
    for pose, pattern in POSE_RULES:
        if re.search(pattern, text):
            return pose
    return "talk" if scene.get("voice") else "idle"


def pick_camera(text):
    t = str(text or "").lower()
    for kind, pattern in CAMERA_RULES:
        if re.search(pattern, t):
            return kind
    return "slow_push"


def pick_banner(graphic):
    if not isinstance(graphic, dict):
        return None
    if str(graphic.get("type", "")).lower() not in BANNER_TYPES:
        return None
    content = graphic.get("content")
    if isinstance(content, (list, tuple)):
        content = " ".join(str(c) for c in content)
    content = str(content or "").strip()
    return content[:70] or None


def build_plan(story):
    scenes_in = story.get("scenes") if isinstance(story, dict) else None
    if not scenes_in:
        raise ValueError("Story JSON has no 'scenes' list. Expected the story-stage output.")

    scenes = []
    for sc in scenes_in:
        voice = str(sc.get("voice") or sc.get("beat") or "").strip()
        explicit = str(sc.get("pose", "")).strip().lower()
        pose = pick_pose(sc)
        scenes.append({
            "n": sc.get("n"),
            "duration": _seconds(sc.get("seconds")),
            "camera": pick_camera(sc.get("camera")),
            "characters": [{"pose": pose, "x": 0.5}],
            "caption": voice,
            "banner": pick_banner(sc.get("graphic")),
            "pose_source": "story" if explicit in POSE_NAMES else "keyword",
        })
    return {"title": story.get("title", ""), "scenes": scenes}
