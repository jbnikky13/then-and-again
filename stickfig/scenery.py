"""Backgrounds for each setting.

paint_base() draws the static scene once per (setting, style) and is cached by
the renderer. paint_dynamic() redraws the moving parts every frame: clouds,
waves, swaying crops and growing chart bars.
"""

import math
import random

from PIL import Image, ImageDraw


def _ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def _sky(W, H, gy, top, bottom):
    img = Image.new("RGB", (W, H), bottom)
    d = ImageDraw.Draw(img)
    steps = max(1, int(gy))
    for y in range(steps):
        k = y / steps
        d.line([(0, y), (W, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * k) for i in range(3)))
    return img


def _sun(d, pal, W, H):
    cx, cy, r = W * 0.78, H * 0.16, W * 0.07
    d.ellipse([cx - r * 1.8, cy - r * 1.8, cx + r * 1.8, cy + r * 1.8], fill=pal["sun_glow"])
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=pal["sun"])


def _p_horizon(d, pal, W, H, gy, rnd):
    _sun(d, pal, W, H)
    pts = [(0, gy)] + [(W * i / 8, gy - H * 0.05 * (0.6 + rnd.random())) for i in range(9)] + [(W, gy)]
    d.polygon(pts, fill=pal["hill"])


def _p_desert(d, pal, W, H, gy, rnd):
    _sun(d, pal, W, H)
    for k, rise in enumerate([0.05, 0.09, 0.13]):
        pts = [(0, gy)]
        for i in range(21):
            x = W * i / 20
            pts.append((x, gy - H * rise * (0.7 + 0.5 * math.sin(i * 1.3 + k))))
        pts += [(W, gy)]
        d.polygon(pts, fill=pal["dune"][k % 2])


def _p_water(d, pal, W, H, gy, rnd):
    _sun(d, pal, W, H)
    d.rectangle([0, gy - H * 0.22, W, gy], fill=pal["sea"])


def _p_city(d, pal, W, H, gy, rnd):
    _sun(d, pal, W, H)
    top = gy - H * 0.24
    d.rectangle([0, top, W, gy], fill=pal["stone"])
    step = W * 0.08
    x = 0.0
    while x < W:
        d.rectangle([x, top - H * 0.035, x + step * 0.5, top], fill=pal["stone"])
        x += step
    d.rectangle([W * 0.1, gy - H * 0.12, W * 0.2, gy], fill=pal["stone_dark"])  # gate
    d.rectangle([W * 0.82, gy - H * 0.40, W * 0.98, gy], fill=pal["stone_dark"])  # tower


def _p_temple(d, pal, W, H, gy, rnd):
    _sun(d, pal, W, H)
    d.polygon([(W * 0.15, gy - H * 0.30), (W * 0.5, gy - H * 0.40), (W * 0.85, gy - H * 0.30)],
              fill=pal["stone_light"])
    for i in range(6):
        x = W * (0.18 + i * 0.128)
        d.rectangle([x - W * 0.018, gy - H * 0.30, x + W * 0.018, gy - H * 0.02], fill=pal["stone_light"])
    d.rectangle([W * 0.12, gy - H * 0.02, W * 0.88, gy], fill=pal["stone"])


def _p_night(d, pal, W, H, gy, rnd):
    d.ellipse([W * 0.14, H * 0.12, W * 0.26, H * 0.24], fill=pal["moon"])
    for _ in range(140):
        x, y = rnd.uniform(0, W), rnd.uniform(0, gy * 0.85)
        r = rnd.uniform(1, 3)
        d.ellipse([x - r, y - r, x + r, y + r], fill=pal["moon"])


def _p_field(d, pal, W, H, gy, rnd):
    _sun(d, pal, W, H)
    for i in range(8):
        y = gy + H * (0.02 + i * 0.012)
        d.line([(0, y), (W, y)], fill=pal["crop"], width=3)


def _p_mountain(d, pal, W, H, gy, rnd):
    _sun(d, pal, W, H)
    d.polygon([(0, gy), (W * 0.25, gy - H * 0.35), (W * 0.5, gy)], fill=pal["mountain"])
    d.polygon([(W * 0.35, gy), (W * 0.7, gy - H * 0.42), (W, gy)], fill=pal["mountain_dark"])
    for px, py in ((W * 0.25, gy - H * 0.35), (W * 0.7, gy - H * 0.42)):
        d.polygon([(px - W * 0.05, py + H * 0.04), (px, py), (px + W * 0.05, py + H * 0.04)],
                  fill=pal["snow"])


def _p_crowd(d, pal, W, H, gy, rnd):
    _sun(d, pal, W, H)
    for _ in range(16):
        x = rnd.uniform(0, W)
        base = gy - H * rnd.uniform(0.0, 0.03)
        r = H * 0.022
        col = pal["crowd"][rnd.randrange(len(pal["crowd"]))]
        d.rounded_rectangle([x - r * 1.4, base - r * 4, x + r * 1.4, base], radius=r, fill=col)
        d.ellipse([x - r, base - r * 5.2, x + r, base - r * 3.2], fill=col)


def _p_chart(d, pal, W, H, gy, rnd):
    x0 = W * 0.12
    for k in range(1, 5):
        y = gy - H * 0.1 * k
        d.line([(x0, y), (W * 0.92, y)], fill=pal["stone_dark"], width=2)
    d.line([(x0, gy - H * 0.55), (x0, gy)], fill=pal["ink"], width=5)
    d.line([(x0, gy), (W * 0.92, gy)], fill=pal["ink"], width=5)


def _p_room(d, pal, W, H, gy, rnd):
    d.rectangle([0, 0, W, gy], fill=pal["wall"])
    wx0, wy0, wx1, wy1 = W * 0.6, H * 0.26, W * 0.9, H * 0.50
    d.rectangle([wx0, wy0, wx1, wy1], fill=pal["window"], outline=pal["ink"], width=8)
    d.line([((wx0 + wx1) / 2, wy0), ((wx0 + wx1) / 2, wy1)], fill=pal["ink"], width=6)
    d.line([(wx0, (wy0 + wy1) / 2), (wx1, (wy0 + wy1) / 2)], fill=pal["ink"], width=6)


PAINTERS = {
    "horizon": _p_horizon,
    "desert": _p_desert,
    "water": _p_water,
    "city": _p_city,
    "temple": _p_temple,
    "night": _p_night,
    "field": _p_field,
    "mountain": _p_mountain,
    "crowd": _p_crowd,
    "chart": _p_chart,
    "room": _p_room,
}


def paint_base(setting, pal, W, H, gy, seed=3):
    rnd = random.Random(seed)
    if setting == "night":
        img = _sky(W, H, gy, pal["night_top"], pal["night_bottom"])
    elif setting == "room":
        img = Image.new("RGB", (W, H), pal["wall"])
    else:
        img = _sky(W, H, gy, pal["sky_top"], pal["sky_bottom"])
    d = ImageDraw.Draw(img)
    d.rectangle([0, gy, W, H], fill=pal["ground"])
    PAINTERS.get(setting, _p_horizon)(d, pal, W, H, gy, rnd)
    return img


def paint_dynamic(img, setting, pal, W, H, gy, t, dur):
    """Draw the moving parts on top of a copy of the base image."""
    d = ImageDraw.Draw(img)
    if setting not in ("room", "night"):
        for c in range(3):
            speed = 0.012 * (1 + c * 0.4)
            cx = (W * (c * 0.37) + t * W * speed) % (W * 1.4) - W * 0.2
            cy = H * (0.07 + 0.05 * c)
            for dx, dy, r in ((0, 0, 0.05), (0.05, -0.01, 0.06), (0.11, 0, 0.045)):
                rr = W * r
                d.ellipse([cx + W * dx - rr, cy + H * dy - rr * 0.6,
                           cx + W * dx + rr, cy + H * dy + rr * 0.6], fill=pal["cloud"])

    if setting == "water":
        for k in range(6):
            y = gy - H * 0.2 + k * H * 0.034
            pts = [(x, y + 4 * math.sin(x * 0.02 + t * 2 + k)) for x in range(0, W + 1, 24)]
            d.line(pts, fill=pal["foam"], width=3)

    if setting == "field":
        for i in range(40):
            x = W * i / 40
            base = gy + H * (0.02 + (i % 5) * 0.03)
            sway = math.sin(t * 2 + i * 0.5) * W * 0.006
            d.line([(x, base), (x + sway, base - H * 0.05)], fill=pal["crop"], width=4)

    if setting == "chart":
        values = [0.35, 0.5, 0.62, 0.8, 0.95]
        grow = _ease(t / max(0.1, dur * 0.7))
        for i, v in enumerate(values):
            x = W * (0.2 + i * 0.14)
            h = H * 0.5 * v * grow
            d.rectangle([x, gy - h, x + W * 0.09, gy], fill=pal["bars"][i % len(pal["bars"])])
    return img
