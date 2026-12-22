"""Stick-figure renderer for the then-and-again pipeline.

Each character is a real skeleton: head, neck, torso, two arms and two legs,
drawn as joints that move between poses. Frames are drawn with Pillow and
streamed to ffmpeg by render_episode.py.

Angle convention (degrees, both arms and legs):
  0   = straight down
  +   = swung outward (right side = screen right, left side = screen left)
  90  = horizontal
  180 = straight up

Easing and camera moves are reimplemented from cartoon-studios'
animation_engine.py. They are not imported, because that repo is not
vendored in this project.
"""

import math
import random
from dataclasses import dataclass

from PIL import Image, ImageDraw, ImageFont

PAPER = (246, 242, 232)
INK = (28, 28, 32)
DOODLE = (205, 198, 184)

POSE_NAMES = ["idle", "talk", "point", "wave", "think", "celebrate", "shrug", "sad"]


# ---------------------------------------------------------------- helpers

def _clamp01(v):
    return max(0.0, min(1.0, float(v)))


def _between(v, lo, hi):
    return max(lo, min(hi, v))


def _lerp(a, b, t):
    return a + (b - a) * t


def ease_in_out(t):
    t = _clamp01(t)
    return t * t * (3.0 - 2.0 * t)


def ease_out(t):
    t = _clamp01(t)
    return 1.0 - (1.0 - t) ** 3


def _noise(seed, step, joint):
    """Stable pseudo-random pair in [-1, 1]. Changes every 2 frames for a boil."""
    r = random.Random((seed * 1_000_003) ^ (step * 9_176) ^ (joint * 131))
    return r.uniform(-1, 1), r.uniform(-1, 1)


def _font(size, bold=False):
    names = (
        ["DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
        if bold
        else ["DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    )
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def _wrap(draw, text, font, max_w):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if not cur or draw.textlength(trial, font=font) <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---------------------------------------------------------------- poses

@dataclass
class Pose:
    bob: float = 0.0        # vertical offset, fraction of figure unit x5
    lean: float = 0.0       # torso lean in degrees, + leans right
    head_tilt: float = 0.0  # degrees, relative to torso
    shake: float = 0.0      # horizontal head offset in pixels
    l_arm: float = 10.0
    r_arm: float = 10.0
    l_leg: float = 4.0
    r_leg: float = 4.0
    mouth: float = 0.0      # 0 closed .. 1 wide open
    frown: float = 0.0      # 0 .. 1


def _idle(t):
    s = math.sin(t * 2.8)
    return Pose(bob=0.010 * s, l_arm=10 + 3 * s, r_arm=10 - 3 * s)


def _talk(t):
    p = _idle(t)
    p.mouth = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 4.5)
    p.r_arm = 28 + 12 * math.sin(t * 2 * math.pi * 1.2)
    p.l_arm = 16 + 8 * math.sin(t * 2 * math.pi * 0.9 + 1.0)
    p.head_tilt = 4 * math.sin(t * 2 * math.pi * 0.6)
    return p


def _point(t):
    p = _idle(t)
    k = ease_out(t / 0.5)
    tremor = 3 * math.sin(t * 9) * k
    p.r_arm = _lerp(p.r_arm, 90, k) + tremor
    p.lean = 5 * k
    p.head_tilt = -6 * k
    return p


def _wave(t):
    p = _idle(t)
    k = ease_out(t / 0.35)
    p.r_arm = _lerp(p.r_arm, 150 + 12 * math.sin(t * 2 * math.pi * 2.4), k)
    p.head_tilt = 5 * math.sin(t * 2 * math.pi * 1.2) * k
    return p


def _think(t):
    p = _idle(t)
    k = ease_out(t / 0.4)
    p.r_arm = _lerp(p.r_arm, 140 + 4 * math.sin(t * 2.2), k)
    p.head_tilt = _lerp(p.head_tilt, -12, k)
    p.lean = -2 * k
    return p


def _celebrate(t):
    p = _idle(t)
    s = math.sin(t * 2 * math.pi * 1.6)
    # arms held out and up, not straight up, so hands don't land on the head
    p.r_arm = 138 + 12 * s
    p.l_arm = 138 - 12 * s
    p.bob = -0.035 * abs(math.sin(t * 2 * math.pi * 1.6))
    p.mouth = 0.4 + 0.4 * abs(math.sin(t * 2 * math.pi * 3.2))
    return p


def _shrug(t):
    p = _idle(t)
    k = ease_out(t / 0.3)
    p.r_arm = _lerp(p.r_arm, 70, k)
    p.l_arm = _lerp(p.l_arm, 70, k)
    p.bob = _lerp(p.bob, 0.01, k)
    return p


def _sad(t):
    p = _idle(t)
    k = ease_out(t / 0.5)
    p.lean = _lerp(p.lean, -7, k)
    p.bob = _lerp(p.bob, 0.02, k)
    p.frown = k
    p.l_arm = _lerp(p.l_arm, 4, k)
    p.r_arm = _lerp(p.r_arm, 4, k)
    return p


POSE_FUNCS = {
    "idle": _idle,
    "talk": _talk,
    "point": _point,
    "wave": _wave,
    "think": _think,
    "celebrate": _celebrate,
    "shrug": _shrug,
    "sad": _sad,
}


def pose_at(name, t):
    return POSE_FUNCS.get(name, _idle)(t)


# ---------------------------------------------------------------- camera

@dataclass
class CameraState:
    x: float = 0.5
    y: float = 0.5
    zoom: float = 1.0


def camera_state(kind, t, duration):
    q = ease_in_out(t / max(0.001, duration))
    c = CameraState()
    kind = (kind or "slow_push").lower()
    if kind == "slow_push":
        c.zoom = 1.0 + 0.10 * q
    elif kind == "slow_pull":
        c.zoom = 1.10 - 0.10 * q
    elif kind == "pan_left":
        c.zoom, c.x = 1.12, 0.55 - 0.10 * q
    elif kind == "pan_right":
        c.zoom, c.x = 1.12, 0.45 + 0.10 * q
    elif kind == "shake":
        c.zoom = 1.03
        c.x += math.sin(t * 42) * 0.004
        c.y += math.cos(t * 47) * 0.004
    return c


# ---------------------------------------------------------------- renderer

class StickRenderer:
    def __init__(self, width=1080, height=1920, fps=30, seed=7):
        self.w, self.h, self.fps = width, height, fps
        self.seed = seed
        self.unit = height * 0.062          # figure unit: body scale in pixels
        self.ground_y = height * 0.80
        self.font_banner = _font(int(width * 0.055), bold=True)
        self.font_caption = _font(int(width * 0.046))
        self.base = self._make_base()

    def _make_base(self):
        img = Image.new("RGB", (self.w, self.h), PAPER)
        d = ImageDraw.Draw(img)
        rnd = random.Random(self.seed)
        ground = [
            (self.w * (0.04 + 0.92 * i / 40), self.ground_y + rnd.uniform(-2, 2))
            for i in range(41)
        ]
        d.line(ground, fill=INK, width=5, joint="curve")
        for _ in range(40):
            x = rnd.uniform(0, self.w)
            y = rnd.uniform(0, self.ground_y - self.unit * 3)
            if rnd.random() < 0.5:
                dx, dy = rnd.uniform(-25, 25), rnd.uniform(-25, 25)
                d.line([(x, y), (x + dx, y + dy)], fill=DOODLE, width=3)
            else:
                r = rnd.uniform(4, 12)
                d.ellipse([x - r, y - r, x + r, y + r], outline=DOODLE, width=3)
        return img

    # --- figure

    def _draw_figure(self, draw, x, pose, blink, frame_idx, seed):
        H = self.unit
        lw = max(5, int(H * 0.09))
        leg_len, torso, head_r, arm_len = 1.6 * H, 1.7 * H, 0.42 * H, 1.05 * H

        def J(joint, pt):
            dx, dy = _noise(seed, frame_idx // 2, joint)
            return (pt[0] + dx * 1.6, pt[1] + dy * 1.6)

        bob_px = pose.bob * H * 5
        hip = (x, self.ground_y - leg_len + bob_px)
        lean = math.radians(pose.lean)
        up = (math.sin(lean), -math.cos(lean))
        neck = (hip[0] + up[0] * torso, hip[1] + up[1] * torso)
        head_ang = lean + math.radians(pose.head_tilt)
        head_c = (
            neck[0] + math.sin(head_ang) * head_r + pose.shake,
            neck[1] - math.cos(head_ang) * head_r,
        )
        shoulder = (neck[0], neck[1] + 0.12 * H)

        def limb_end(origin, angle_deg, length, side):
            a = math.radians(angle_deg)
            return (origin[0] + side * math.sin(a) * length,
                    origin[1] + math.cos(a) * length)

        r_hand = limb_end(shoulder, pose.r_arm, arm_len, +1)
        l_hand = limb_end(shoulder, pose.l_arm, arm_len, -1)
        r_foot = limb_end(hip, pose.r_leg, leg_len, +1)
        l_foot = limb_end(hip, pose.l_leg, leg_len, -1)

        # legs, torso, arms
        # fixed joint ids so each joint keeps its own wobble as it moves
        for jid, origin, foot in ((10, hip, r_foot), (11, hip, l_foot)):
            a, b = J(jid * 2, origin), J(jid * 2 + 1, foot)
            draw.line([a, b], fill=INK, width=lw)
            draw.ellipse([b[0] - lw * 0.6, b[1] - lw * 0.6,
                          b[0] + lw * 0.6, b[1] + lw * 0.6], fill=INK)
        draw.line([J(1, hip), J(2, neck)], fill=INK, width=lw)
        for jid, hand in ((30, r_hand), (31, l_hand)):
            a, b = J(jid * 2, shoulder), J(jid * 2 + 1, hand)
            draw.line([a, b], fill=INK, width=lw)
            draw.ellipse([b[0] - lw * 0.55, b[1] - lw * 0.55,
                          b[0] + lw * 0.55, b[1] + lw * 0.55], fill=INK)

        # head
        hx, hy = J(3, head_c)
        draw.ellipse([hx - head_r, hy - head_r, hx + head_r, hy + head_r],
                     fill=PAPER, outline=INK, width=lw)

        # face
        ex, ey = 0.38 * head_r, -0.12 * head_r
        er = max(3, int(0.12 * head_r))
        for sx in (-1, 1):
            cx, cy = hx + sx * ex, hy + ey
            if blink > 0.5:
                draw.line([(cx - er, cy), (cx + er, cy)], fill=INK, width=3)
            else:
                draw.ellipse([cx - er, cy - er, cx + er, cy + er], fill=INK)
        my = hy + 0.42 * head_r
        if pose.mouth > 0.05:
            mh = 0.08 * head_r + 0.28 * head_r * pose.mouth
            draw.ellipse([hx - 0.22 * head_r, my - mh / 2,
                          hx + 0.22 * head_r, my + mh / 2], fill=INK)
        elif pose.frown > 0.5:
            draw.arc([hx - 0.25 * head_r, my - 0.1 * head_r,
                      hx + 0.25 * head_r, my + 0.2 * head_r],
                     start=200, end=340, fill=INK, width=3)
        else:
            draw.line([(hx - 0.2 * head_r, my), (hx + 0.2 * head_r, my)],
                      fill=INK, width=3)

    def _draw_characters(self, img, scene, t, frame_idx):
        draw = ImageDraw.Draw(img)
        blink = 1.0 if (t % 3.4) < 0.12 else 0.0
        for i, ch in enumerate(scene.get("characters", [])):
            pose = pose_at(ch.get("pose", "idle"), t)
            x = self.w * float(ch.get("x", 0.5))
            self._draw_figure(draw, x, pose, blink, frame_idx,
                              seed=self.seed + 101 * (i + 1))

    # --- overlays (drawn after camera, so they are never cropped)

    def _draw_banner(self, img, text):
        d = ImageDraw.Draw(img)
        font = self.font_banner
        lines = _wrap(d, text.upper(), font, self.w * 0.86)[:2]
        lh = font.size * 1.25
        box_h = len(lines) * lh + 36
        top = self.h * 0.05
        d.rounded_rectangle([self.w * 0.07, top, self.w * 0.93, top + box_h],
                            radius=20, fill=INK)
        for i, line in enumerate(lines):
            d.text((self.w / 2, top + 18 + i * lh + lh / 2), line,
                   font=font, fill=PAPER, anchor="mm")

    def _draw_caption(self, img, text, t, duration):
        d = ImageDraw.Draw(img)
        font = self.font_caption
        words = text.split()
        if not words:
            return
        shown = min(len(words), max(1, math.ceil(len(words) * _clamp01(t / (duration * 0.8)))))
        lines = _wrap(d, " ".join(words[:shown]), font, self.w * 0.84)[:4]
        lh = font.size * 1.3
        box_h = len(lines) * lh + 40
        bottom = self.h * 0.95
        d.rounded_rectangle([self.w * 0.06, bottom - box_h, self.w * 0.94, bottom],
                            radius=24, fill=(255, 255, 255), outline=INK, width=4)
        for i, line in enumerate(lines):
            d.text((self.w / 2, bottom - box_h + 20 + i * lh + lh / 2), line,
                   font=font, fill=INK, anchor="mm")

    # --- camera

    def _apply_camera(self, img, cam):
        if abs(cam.zoom - 1) < 1e-3 and abs(cam.x - 0.5) < 1e-3 and abs(cam.y - 0.5) < 1e-3:
            return img
        cw, ch = self.w / cam.zoom, self.h / cam.zoom
        cx = _between(self.w * cam.x, cw / 2, self.w - cw / 2)
        cy = _between(self.h * cam.y, ch / 2, self.h - ch / 2)
        box = tuple(int(round(v)) for v in (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))
        return img.crop(box).resize((self.w, self.h), Image.BILINEAR)

    # --- public

    def render_frame(self, scene, t, frame_idx):
        """scene: normalized dict from adapter.build_plan. t: seconds into the scene."""
        img = self.base.copy()
        self._draw_characters(img, scene, t, frame_idx)
        cam = camera_state(scene.get("camera"), t, scene["duration"])
        img = self._apply_camera(img, cam)
        if scene.get("banner"):
            self._draw_banner(img, scene["banner"])
        if scene.get("caption"):
            self._draw_caption(img, scene["caption"], t, scene["duration"])
        return img
