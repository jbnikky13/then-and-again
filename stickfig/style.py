"""Palettes, style choice per beat, and background choice per scene.

Styles:
  bible   warm illuminated-manuscript look: ochre, indigo, terracotta, parchment
  modern  flat vector look: bright sky, bold colours, clean shapes
  plain   the original cream-and-ink stick figure (no colour, no scenery)

Backgrounds ("settings") are chosen from the story's `visual` text.
"""

import re

PALETTES = {
    "bible": dict(
        sky_top=(72, 98, 150), sky_bottom=(240, 184, 118),
        night_top=(20, 26, 58), night_bottom=(62, 58, 96),
        ground=(190, 146, 94), hill=(160, 118, 78), dune=[(206, 164, 108), (182, 136, 86)],
        sun=(255, 206, 110), sun_glow=(255, 236, 178), moon=(246, 236, 210),
        sea=(58, 102, 132), foam=(226, 240, 236),
        stone=(206, 176, 136), stone_light=(226, 204, 166), stone_dark=(160, 130, 96),
        wall=(214, 186, 146), window=(132, 170, 206),
        mountain=(132, 96, 72), mountain_dark=(96, 68, 52), snow=(246, 240, 228),
        crop=(140, 150, 70), crowd=[(122, 70, 52), (70, 84, 120), (150, 110, 60)],
        cloud=(250, 240, 220), bars=[(176, 64, 40)] * 5,
        ink=(58, 36, 26), paper=(241, 226, 190), frame=(94, 60, 34),
        skin=(226, 176, 132), robes=[(44, 62, 120), (160, 64, 46), (196, 140, 44)],
        hair=(40, 26, 20), accent=(176, 64, 40), banner_text=(241, 226, 190),
    ),
    "modern": dict(
        sky_top=(70, 160, 230), sky_bottom=(196, 236, 250),
        night_top=(24, 34, 70), night_bottom=(60, 72, 118),
        ground=(120, 190, 140), hill=(92, 168, 118), dune=[(140, 200, 150), (110, 180, 130)],
        sun=(255, 200, 70), sun_glow=(255, 240, 180), moon=(250, 250, 240),
        sea=(40, 140, 210), foam=(240, 250, 255),
        stone=(200, 210, 222), stone_light=(230, 236, 242), stone_dark=(150, 162, 176),
        wall=(236, 240, 244), window=(160, 214, 246),
        mountain=(110, 130, 160), mountain_dark=(80, 96, 124), snow=(255, 255, 255),
        crop=(96, 170, 100), crowd=[(232, 92, 70), (40, 140, 160), (250, 190, 60)],
        cloud=(255, 255, 255), bars=[(232, 92, 70), (40, 140, 160), (250, 190, 60), (90, 80, 170), (60, 170, 110)],
        ink=(24, 28, 34), paper=(248, 249, 251), frame=(24, 28, 34),
        skin=(240, 196, 160), robes=[(232, 92, 70), (40, 140, 160), (250, 190, 60)],
        hair=(30, 30, 36), accent=(250, 90, 120), banner_text=(255, 255, 255),
    ),
    "plain": dict(
        sky_top=(246, 242, 232), sky_bottom=(246, 242, 232),
        ink=(28, 28, 32), paper=(246, 242, 232), frame=(28, 28, 32),
        banner_text=(246, 242, 232), robes=None,
    ),
}

# beat -> style. Matched against the story's beat name (case-insensitive).
BIBLE_BEATS = r"\b(hook|biblical|what happened|principle|question)\b"
MODERN_BEATS = r"\b(modern)\b"


def pick_style(beat, default="auto"):
    if default != "auto":
        return default
    text = str(beat or "").lower()
    if re.search(MODERN_BEATS, text):
        return "modern"
    if re.search(BIBLE_BEATS, text):
        return "bible"
    return "bible"


# Background choice. First match wins; order matters.
SETTING_RULES = [
    ("water", r"\b(sea|water|flood|flooding|river|ocean|waves|lake|rain)\b"),
    ("desert", r"\b(desert|sand|dust|dunes|wilderness|drought)\b"),
    ("city", r"\b(walls?|city|gate|tower|fortress|town)\b"),
    ("temple", r"\b(temple|altar|columns?|palace|shrine)\b"),
    ("night", r"\b(night|dark|stars|shadows?|midnight)\b"),
    ("field", r"\b(fields?|harvest|grain|wheat|crops?|farm|vineyard)\b"),
    ("mountain", r"\b(mountains?|hills?|peaks?|cliffs?)\b"),
    ("crowd", r"\b(crowds?|people|village|market|street|villagers)\b"),
    ("chart", r"\b(chart|graph|data|statistics?|stats?|percent|bars?)\b|%"),
    ("room", r"\b(room|house|kitchen|office|inside|desk|screen|phone|bed)\b"),
]


def pick_setting(text):
    t = str(text or "").lower()
    for name, pattern in SETTING_RULES:
        if re.search(pattern, t):
            return name
    return "horizon"
