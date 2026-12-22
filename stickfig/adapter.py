"""Adapter: then-and-again story JSON -> stick-figure scene plan.

Input is the "story" stage output of api/generate.js. Each scene has:
  n, beat, seconds, voice, visual, graphic {type, content}, camera, sound

Optional new field, added by PROMPT_ADDENDUM.md:
  pose: one of POSE_NAMES

If pose is missing or invalid, a keyword rule picks one from beat and voice.
"""

import re

from stick_renderer import POSE_NAMES
from style import PALETTES, pick_setting, pick_style
from cast import sprite_for

DEFAULT_SECONDS = 4.0
STYLE_CHOICES = ["auto", "bible", "modern", "plain"]
LAYOUT_CHOICES = ["comic", "fullbleed"]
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


def build_plan(story, style="auto", layout="comic", figures="sprite", cast=None):
    """style: auto | bible | modern | plain. layout: comic | fullbleed.
    figures: sprite (cut-out characters from cast/) | stick (drawn stick figures).
    cast: optional list of sprite paths (see cast.resolve); scenes take them in turn.

    With style="auto" each scene's beat picks its style (modern beats get the
    vector look, everything else the Bible-era look). The setting (background)
    comes from the scene's visual description, falling back to the voice line.
    """
    scenes_in = story.get("scenes") if isinstance(story, dict) else None
    if not scenes_in:
        raise ValueError("Story JSON has no 'scenes' list. Expected the story-stage output.")
    if style not in STYLE_CHOICES:
        raise ValueError(f"style must be one of {STYLE_CHOICES}, got {style!r}")
    if layout not in LAYOUT_CHOICES:
        raise ValueError(f"layout must be one of {LAYOUT_CHOICES}, got {layout!r}")

    scenes = []
    for idx, sc in enumerate(scenes_in):
        voice = str(sc.get("voice") or sc.get("beat") or "").strip()
        visual = str(sc.get("visual") or "").strip()
        explicit = str(sc.get("pose", "")).strip().lower()
        pose = pick_pose(sc)
        scene_style = pick_style(sc.get("beat", "")) if style == "auto" else style
        setting = pick_setting(f"{visual} {voice}")
        if figures not in ("sprite", "stick"):
            raise ValueError(f"figures must be sprite or stick, got {figures!r}")
        character = {"pose": pose, "x": 0.5, "robe": 0}
        if figures == "sprite":
            character["sprite"] = sprite_for(scene_style, idx, cast)
        scenes.append({
            "n": sc.get("n"),
            "duration": _seconds(sc.get("seconds")),
            "camera": pick_camera(sc.get("camera")),
            "characters": [character],
            "caption": voice,
            "banner": pick_banner(sc.get("graphic")),
            "pose_source": "story" if explicit in POSE_NAMES else "keyword",
            "style": scene_style,
            "setting": setting,
            "layout": layout,
        })
    return {"title": story.get("title", ""), "scenes": scenes}
