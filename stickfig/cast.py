"""Cast of cut-out characters (cast/*.png, transparent backgrounds).

Each sprite is a single front-facing figure with arms at its sides, so poses
are shown with motion (bob, lean, sway) rather than limb changes.
"""

from pathlib import Path

CAST_DIR = Path(__file__).resolve().parent / "cast"

CAST = {
    "lead": CAST_DIR / "lead.png",        # yellow jacket, ponytail
    "narrator": CAST_DIR / "narrator.png",  # older man, glasses, bow tie
    "friend": CAST_DIR / "friend.png",    # green tee, short hair
}

# Who appears on screen, by the scene's style. Bible-era scenes get the narrator;
# modern scenes get the lead.
STYLE_CAST = {
    "bible": "narrator",
    "modern": "lead",
    "plain": "lead",
}


def sprite_for(style):
    key = STYLE_CAST.get(style, "lead")
    return str(CAST[key])
