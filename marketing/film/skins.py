"""Draws the stand-in players' skins, ours rather than the game's defaults, as a resource pack.

    python3 marketing/film/skins.py <folder>
"""
import json
import random
import sys
from pathlib import Path

from PIL import Image

PACK = Path(sys.argv[1])
OUT = PACK / "assets/minecraft/textures/entity/player"
# name (a default skin it stands in for): skin, hair, top, trim, trousers, shoes, and what it wears
WHO = {
    "steve": ("#8a5630", "#6b3f22", "#7d4a28", "#e9b98a", "#7d4a28", "#e9b98a", "monkey"),
    "alex": ("#f0c8a0", "#c8502d", "#2f7d4f", "#e8b23a", "#4a3a2c", "#2b221b", "scarf"),
    "ari": ("#c98d62", "#201a1c", "#b8392f", "#f0e2c0", "#2d3748", "#1a1f23", "band"),
    "efe": ("#7b4d33", "#17120f", "#e8b23a", "#8c5a1c", "#3b4a3a", "#23201d", "hood"),
    "kai": ("#e7b98f", "#e9d28a", "#2d6fa3", "#d7eef7", "#5a4a3a", "#2b221b", "band"),
    "makena": ("#5f3a28", "#0f0d10", "#8a3fa0", "#f2c04e", "#2b2440", "#16131c", "scarf"),
    "noor": ("#d9a27a", "#3a2418", "#d97a2f", "#5a2f16", "#2f3a33", "#1f1a17", "hood"),
    "sunny": ("#f3d0ac", "#7a4a26", "#4fa3a0", "#f5efe0", "#5e4b8b", "#2a2338", "scarf"),
    "zuri": ("#4b2d20", "#3b2a4a", "#cfd3c4", "#2f7d4f", "#6b3b2a", "#2a1a14", "band"),
}


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def skin(name: str) -> Image.Image:
    tone, hair, top, trim, legs, shoes, wears = WHO[name]
    rng = random.Random(name)
    im = Image.new("RGBA", (64, 64))

    def dot(x, y, colour, rough=8):
        n = rng.randint(-rough, rough)
        im.putpixel((x, y), (*[max(0, min(255, v + n)) for v in rgb(colour)], 255))

    def box(u, v, w, h, d, colour):
        """Paints a box's six faces; `colour(face, x, y)` with y down from the top."""
        for face, (fx, fy, fw, fh) in {"right": (u, v + d, d, h), "front": (u + d, v + d, w, h),
                                       "left": (u + d + w, v + d, d, h), "back": (u + 2 * d + w, v + d, w, h),
                                       "top": (u + d, v, w, d), "bottom": (u + d + w, v, w, d)}.items():
            for x in range(fw):
                for y in range(fh):
                    c = colour(face, x, y)
                    if c:
                        dot(fx + x, fy + y, c)

    monkey = wears == "monkey"

    def face_colour(face, x, y):
        if monkey:
            if y == 3 and face != "top" and face != "bottom" or (y == 4 and face == "front" and x in (0, 7)):
                if face == "front" and x in (1, 2, 5, 6):
                    return "#fff8e6" if x in (1, 6) else "#15181f"
                return "#26304a"
            if face == "front" and 1 <= x <= 6 and y >= 4:
                return "#4a1d16" if y == 6 and 2 <= x <= 5 else trim
            return hair if (x + y) % 5 == 0 else tone
        if face == "top" or face == "back" and y < 6 or face in ("left", "right") and y < 4:
            return hair
        if face == "front":
            if y < 2 or (y == 2 and x in (0, 7)):
                return hair
            if y == 4 and x in (1, 2, 5, 6):
                return "#f7f5ef" if x in (1, 6) else "#2a4a3a"
            if y == 6 and x in (3, 4):
                return "#a3614a"
        return tone

    def body(face, x, y):
        if monkey and face == "front" and 2 <= x <= 5 and 1 < y < 9:
            return trim
        if y == 10:
            return "#33241a" if not (face == "front" and x in (3, 4)) else "#f2b92f"
        if y > 10:
            return legs
        if not monkey and (y == 0 or (face == "front" and x in (3, 4) and y < 7)):
            return trim
        return top

    def arm(face, x, y):
        return (trim if monkey else tone) if y > 8 or face == "bottom" else trim if y == 8 and not monkey else top

    def leg(face, x, y):
        return shoes if y > 8 or face == "bottom" else legs

    box(0, 0, 8, 8, 8, face_colour)
    box(16, 16, 8, 12, 4, body)
    for u, v in ((40, 16), (32, 48)):
        box(u, v, 4, 12, 4, arm)
    for u, v in ((0, 16), (16, 48)):
        box(u, v, 4, 12, 4, leg)

    def over(face, x, y):                                      # the hat layer
        if monkey:
            return "#35426a" if y == 3 and face != "front" and face not in ("top", "bottom") else None
        if wears == "band":
            return trim if y == 2 and face not in ("top", "bottom") else None
        if wears == "hood":
            cloth = face in ("top", "back", "left", "right") and not (face == "left" and x == 0)
            return top if cloth or y < 1 else None
        return trim if y > 6 and face != "top" else None
    box(32, 0, 8, 8, 8, over)
    return im


for shape in ("wide", "slim"):
    (OUT / shape).mkdir(parents=True, exist_ok=True)
    for who in WHO:
        skin(who).save(OUT / shape / f"{who}.png")
(PACK / "pack.mcmeta").write_text(json.dumps({"pack": {"description": "Stand-ins", "pack_format": 46,
                                                      "supported_formats": [46, 999], "min_format": 46,
                                                      "max_format": 999}}))
