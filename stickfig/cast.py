"""Cast of cut-out characters (cast/*.png, transparent backgrounds).

Each sprite is one front-facing figure with arms at its sides, so poses are
shown with body motion (bob, sway) rather than limb changes.

Choosing characters for a video (render_episode.py):
  --cast ponytail,narrator       these characters, in turn, scene by scene
  --cast cast/mine.png           any PNG path works too
  --list-cast                    show the available names
Without --cast, Bible-era scenes use the narrator and modern scenes use ponytail.
"""

from pathlib import Path

CAST_DIR = Path(__file__).resolve().parent / "cast"

DESCRIPTIONS = {
    "ponytail": "yellow jacket, ponytail with lightning clip",
    "pigtails": "teal hoodie, pigtails with sun clips",
    "blue_dress": "blue dress, long hair, flower clip",
    "green_tee": "green tee, short spiky hair",
    "narrator": "older man, glasses, bow tie",
    "grey_jacket": "grey jacket, short dark hair",
    "afro": "red hoodie, afro, star badge",
}

STYLE_DEFAULT = {"bible": "narrator", "modern": "ponytail", "plain": "ponytail"}


def available():
    return sorted(p.stem for p in CAST_DIR.glob("*.png"))


def resolve(names):
    """Turn a list of names or paths into sprite file paths, checking each exists."""
    paths = []
    for name in names:
        p = Path(name)
        if not p.suffix:
            p = CAST_DIR / f"{name}.png"
        if not p.is_absolute() and not p.exists():
            p = CAST_DIR / Path(name).name
        if not p.exists():
            raise ValueError(f"no cast image {name!r}; available: {', '.join(available())}")
        paths.append(str(p))
    return paths


def sprite_for(style, index=0, chosen=None):
    """Sprite for a scene. chosen: list of paths from resolve(); scenes take them in turn."""
    if chosen:
        return chosen[index % len(chosen)]
    return str(CAST_DIR / f"{STYLE_DEFAULT.get(style, 'ponytail')}.png")
