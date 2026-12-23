"""The front page's small drawings: the ragged edge of each layer of ground, in our own blocks, and the season's map.

    python3 marketing/art/strata.py <output folder>
"""
import random
import sys
from pathlib import Path

import blocks
import numpy as np
from PIL import Image

WIDE, TALL = 32, 4      # blocks
# layer: (the page's colour under it, what caps it, what it is made of)
LAYERS = {
    "dirt": ("#2a1b13", "grass_block", ("dirt", "dirt", "dirt", "coarse_dirt")),
    "stone": ("#2a2e33", None, (*["stone"] * 5, "andesite", "andesite", "coal_block", "raw_iron_block")),
    "deep": ("#1c1b22", None, (*["blackstone"] * 12, "polished_blackstone", "redstone_block", "gold_block")),
    "bedrock": ("#0f0f13", None, ("bedrock",)),
}
blocks.TEXTURES["bedrock"] = blocks.speckle(["#5a5a5e", "#3a3a3f", "#242428", "#7b7b80"], [.35, .3, .25, .1], 90, 3)


def strip(name: str) -> Image.Image:
    under, cap, made_of = LAYERS[name]
    rng = random.Random(name)
    sheet = np.zeros((TALL * 16, WIDE * 16, 4))
    height = 2
    for x in range(WIDE):
        height = max(1, min(3, height + rng.choice((-1, 0, 0, 0, 1)))) if x < WIDE - 1 else 2
        for y in range(TALL - height, TALL):
            deep = y - (TALL - height)
            block = cap if cap and not deep else rng.choice(made_of)
            t = blocks.TEXTURES[block]
            t = t[1] if isinstance(t, tuple) else t
            fade = min(1, 0.12 + 0.3 * (y - 1))                # to the page's colour by the bottom row
            sheet[y * 16:y * 16 + 16, x * 16:x * 16 + 16, :3] = t * (1 - fade) + blocks.rgb(under) * fade
            sheet[y * 16:y * 16 + 16, x * 16:x * 16 + 16, 3] = 1
    return Image.fromarray((sheet * 255).round().astype("uint8"), "RGBA")


def land(size: int = 125) -> Image.Image:
    """Season 1's ten thousand blocks from above, 80 to a pixel: made up, as the seed is a secret."""
    rng = np.random.default_rng(3)

    def noise(scale):
        n = size // scale + 3
        g = rng.random((n, n))
        at = np.arange(size) / scale
        i, f = at.astype(int), at % 1
        f = f * f * (3 - 2 * f)
        rows = g[i] * (1 - f)[:, None] + g[i + 1] * f[:, None]
        return rows[:, i] * (1 - f) + rows[:, i + 1] * f
    high = 0.5 * noise(34) + 0.3 * noise(15) + 0.2 * noise(6)
    warm = 0.7 * noise(44) + 0.3 * noise(12)
    y, x = np.mgrid[:size, :size]
    middle = np.exp(-(((x - size / 2) ** 2 + (y - size / 2) ** 2) / (2 * 16 ** 2)))
    high, warm = high * (1 - middle) + 0.53 * middle, warm * (1 - middle) + 0.62 * middle   # jungle round spawn
    out = np.zeros((size, size, 3))
    for test, colour in ((high >= 0, "#1f5d8c"), (high > 0.36, "#2f7fae"), (high > 0.42, "#dcc98a"),
                         (high > 0.45, "#5f9e43"),
                         ((high > 0.45) & (warm > 0.52), "#2f7d33"), ((high > 0.45) & (warm < 0.4), "#c9ad62"),
                         (high > 0.64, "#7c8279"), (high > 0.72, "#eef1f0")):
        out[test] = blocks.rgb(colour)
    out *= (0.93 + 0.14 * rng.random((size, size)))[..., None]
    return Image.fromarray((out.clip(0, 1) * 255).astype("uint8"))


out = Path(sys.argv[1])
for layer in LAYERS:
    strip(layer).quantize(64).save(out / f"strata-{layer}.png", optimize=True)
land().quantize(128).save(out / "season-land.png", optimize=True)
