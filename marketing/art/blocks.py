"""Our own 16 x 16 block textures, drawn in code, for the site's pictures of the spawn (scene.py). Nothing here is
Mojang's art: the names are Minecraft's so the same grid (tools/spawn.py) can be built in the game and painted here.
"""
import numpy as np

N = 16


def rgb(h: str) -> np.ndarray:
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255


def speckle(colours: list[str], weights=None, seed=0, blotch=1) -> np.ndarray:
    """Pixels picked from a few near colours, in clumps `blotch` wide."""
    rng = np.random.default_rng(seed)
    n = -(-N // blotch)
    pick = rng.choice(len(colours), (n, n), p=weights).repeat(blotch, 0).repeat(blotch, 1)[:N, :N]
    return np.array([rgb(c) for c in colours])[pick]


def planks(light: str, mid: str, dark: str, seed: int, rows=4) -> np.ndarray:
    t = speckle([mid, mid, light], seed=seed)
    grain = np.random.default_rng(seed + 1).random((N, 1)) * 0.06
    t = t * (0.97 + grain[:, None, 0:1].reshape(N, 1, 1))
    step = N // rows
    for r in range(rows):
        t[r * step + step - 1] = rgb(dark)
        x = (r * 7 + seed * 3) % N
        t[r * step:r * step + step, x] = rgb(dark)
        t[r * step, :] = t[r * step, :] * 0.5 + rgb(light) * 0.5
    return t


def bricks(light: str, mid: str, dark: str, mortar: str, seed: int, w=8, h=4) -> np.ndarray:
    t = speckle([mid, mid, light, dark], [0.45, 0.25, 0.2, 0.1], seed)
    for r in range(N // h):
        t[r * h + h - 1] = rgb(mortar)
        for x in range((r % 2) * w // 2, N, w):
            t[r * h:r * h + h, x] = rgb(mortar)
        top = t[r * h, :]
        t[r * h, :] = np.where((top == rgb(mortar)).all(-1)[:, None], top, top * 0.4 + rgb(light) * 0.6)
    return t


def bark(light: str, mid: str, dark: str, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    t = np.zeros((N, N, 3))
    for x in range(N):
        c = rng.choice([light, mid, mid, dark])
        t[:, x] = rgb(c)
        for _ in range(3):
            y = rng.integers(N)
            t[y:y + rng.integers(1, 5), x] = rgb(rng.choice([light, dark, mid]))
    return t


def framed(t: np.ndarray, light: str, dark: str) -> np.ndarray:
    t = t.copy()
    t[0, :], t[:, 0], t[-1, :], t[:, -1] = rgb(light), rgb(light), rgb(dark), rgb(dark)
    return t


def leaves(light: str, mid: str, dark: str, deep: str, seed: int) -> np.ndarray:
    t = speckle([dark, mid, light, deep], [0.36, 0.34, 0.16, 0.14], seed)
    return t


def side(top: np.ndarray, below: np.ndarray, seed: int) -> np.ndarray:
    t = below.copy()
    rng = np.random.default_rng(seed)
    for x in range(N):
        n = 4 + rng.integers(0, 4)
        t[:n, x] = top[:n, x]
    return t


def gem(light: str, mid: str, dark: str, seed: int) -> np.ndarray:
    t = framed(speckle([mid, mid, light], seed=seed, blotch=2), light, dark)
    t[3:6, 3:7] = rgb(light)
    t[10:13, 9:13] = rgb(dark) * 0.4 + rgb(mid) * 0.6
    return t


GRASS = speckle(["#5fae3f", "#54a03b", "#6dbd46", "#4a9437"], [0.35, 0.3, 0.2, 0.15], 1)
DIRT = speckle(["#8a5a3b", "#7a4e33", "#9a6846", "#6b432c"], [0.4, 0.3, 0.2, 0.1], 2)
MOSS = speckle(["#6f9a35", "#628c2f", "#7fab3e", "#557d2a"], [0.35, 0.3, 0.2, 0.15], 3)
STONE = speckle(["#8b8f95", "#7f848b", "#979ba0", "#757a82"], [0.4, 0.3, 0.2, 0.1], 4, 2)
COBBLE = bricks("#9b9f9f", "#868b8b", "#73787a", "#575d61", 5, 6, 5)


def mossy(t: np.ndarray, seed: int, share=0.34) -> np.ndarray:
    mask = np.random.default_rng(seed).random((N // 2, N // 2)).repeat(2, 0).repeat(2, 1) < share
    return np.where(mask[..., None], MOSS, t)


SAND = ["#efd08c", "#e8c67e", "#f5dc9f"]
REDSAND = ["#d9843e", "#cd7834", "#e4934c"]

# block: texture, or (top, side, bottom)
TEXTURES: dict = {
    "grass_block": (GRASS, side(GRASS, DIRT, 6), DIRT), "dirt": DIRT, "moss_block": MOSS, "stone": STONE,
    "coarse_dirt": speckle(["#80553a", "#946646", "#6a4530", "#8d8378"], [0.4, 0.3, 0.2, 0.1], 7),
    "mossy_cobblestone": mossy(COBBLE, 8), "andesite": speckle(["#959a98", "#868b8a", "#a4a9a6"], seed=9),
    "polished_andesite": framed(speckle(["#9aa09d", "#90968f"], seed=10, blotch=4), "#b4bab5", "#737973"),
    "packed_mud": speckle(["#a8724c", "#9c6845", "#b37d55"], seed=11, blotch=2),
    "mud_bricks": bricks("#b98a62", "#a47650", "#946845", "#7b5538", 12),
    "smooth_sandstone": speckle(SAND, [0.6, 0.25, 0.15], 13, 4), "sandstone": bricks("#f5dc9f", "#e8c67e", "#dcb86e",
                                                                                      "#cda75d", 14, 16, 8),
    "smooth_red_sandstone": speckle(REDSAND, [0.6, 0.25, 0.15], 15, 4),
    "red_sandstone": bricks("#e4934c", "#d9843e", "#c97431", "#b36628", 16, 16, 8),
    "brown_terracotta": speckle(["#7d4a2a", "#744326", "#87522f"], seed=17, blotch=4),
    "terracotta": speckle(["#b1684a", "#a65f42"], seed=18, blotch=4),
    "red_terracotta": speckle(["#b64a37", "#aa4231", "#c25540"], seed=19, blotch=4),
    "pink_terracotta": speckle(["#c4696b", "#b95f62", "#cf7678"], seed=70, blotch=4),
    "orange_terracotta": speckle(["#d87a34", "#cd6f2c"], seed=20, blotch=4),
    "white_terracotta": speckle(["#efdcc2", "#e8d3b6", "#f5e5ce"], seed=21, blotch=4),
    "polished_blackstone_bricks": bricks("#3f3a46", "#322e38", "#28252e", "#1b1920", 22),
    "polished_blackstone": framed(speckle(["#35313b", "#2f2b35"], seed=23, blotch=4), "#4a4552", "#201d24"),
    "blackstone": speckle(["#312d36", "#28252d", "#3c3742"], seed=24, blotch=2),
    "smooth_quartz": speckle(["#fbf5ea", "#f5ecdd"], seed=25, blotch=8),
    "quartz_block": framed(speckle(["#fbf5ea", "#f1e7d6"], seed=26, blotch=4), "#ffffff", "#dccfb9"),
    "red_nether_bricks": bricks("#8e2430", "#751b27", "#651520", "#430c14", 27),
    "mossy_stone_bricks": mossy(bricks("#a2a6a6", "#8b9090", "#787d7e", "#5d6265", 28), 29, 0.3),
    "prismarine": bricks("#7fc9b4", "#5fae9d", "#4c9688", "#3c7d73", 30, 8, 8),
    "dark_prismarine": bricks("#3f8577", "#336f63", "#2a5f55", "#1e4a42", 31, 8, 8),
    "jungle_log": bark("#7a6233", "#65512a", "#4d3d1f", 32), "jungle_wood": bark("#7a6233", "#65512a", "#4d3d1f", 33),
    "stripped_jungle_wood": bark("#c9955e", "#bb8852", "#a87846", 34),
    "jungle_planks": planks("#cf9a68", "#b98455", "#8f6340", 35),
    "dark_oak_log": bark("#50371f", "#412b17", "#2f1f10", 36), "oak_log": bark("#8d7143", "#7a6138", "#5f4b2a", 37),
    "stripped_dark_oak_log": bark("#7a5533", "#6b492b", "#583b22", 38),
    "dark_oak_planks": planks("#5e4024", "#4d331c", "#352211", 39),
    "spruce_planks": planks("#94683d", "#7e5732", "#5c3e22", 40),
    "stripped_spruce_wood": bark("#8d683f", "#7e5b36", "#6c4d2c", 41),
    "bookshelf": bricks("#c0392b", "#2c6fbb", "#e0a526", "#6b4a2a", 42, 3, 8),
    "red_concrete": speckle(["#ef3b46", "#e93541"], seed=43, blotch=8), "pink_concrete": speckle(["#ffb3bd", "#ffc1c9"],
                                                                                                seed=44, blotch=8),
    "redstone_block": gem("#ff5a5f", "#dd2731", "#a51320", 45),
    "gold_block": gem("#ffe98a", "#f7c23b", "#cf8f1e", 46), "raw_gold_block": speckle(["#e9a93a", "#f6c452", "#c77f22"],
                                                                                      seed=47, blotch=2),
    "diamond_block": gem("#c8fff4", "#66e0d6", "#2fa8a8", 48),
    "emerald_block": gem("#9ff7b4", "#35cf66", "#189443", 49),
    "lapis_block": gem("#6f93ff", "#2f55c8", "#1d378f", 50),
    "netherite_block": gem("#6a6067", "#443d42", "#2a2529", 51),
    "amethyst_block": gem("#d9b0ff", "#9a65d9", "#6a3fa6", 52), "coal_block": speckle(["#25252b", "#1a1a1f", "#33333a"],
                                                                                    seed=53, blotch=2),
    "raw_iron_block": speckle(["#d3a88a", "#c1957a", "#e3bfa4"], seed=54, blotch=2),
    "raw_copper_block": speckle(["#c56f48", "#a95a38", "#d98a62", "#5fa889"], [0.4, 0.3, 0.2, 0.1], 55, 2),
    "bone_block": bricks("#f1ead2", "#e5dcbf", "#d8cca9", "#c6b892", 56, 16, 4),
    "honeycomb_block": gem("#ffc65c", "#ef9a2a", "#c97416", 57),
    "hay_block": bark("#e8c33a", "#d1a728", "#a88018", 58),
    "melon": bark("#8bbf3c", "#5f9a2c", "#3f7420", 59), "pumpkin": bark("#f29a34", "#e07f1f", "#b86113", 60),
    "barrel": bricks("#a07445", "#87603a", "#6f4d2d", "#4a3320", 61, 16, 5),
    "orange_stained_glass": speckle(["#ffb347", "#ffc063"], seed=62, blotch=8),
    "shroomlight": speckle(["#ffd27a", "#ffb84d", "#ffe3a3"], seed=63, blotch=2),
    "sea_lantern": speckle(["#e6fff6", "#bdf2e4"], seed=64, blotch=2),
    "lantern": speckle(["#ffd98a", "#ffc55c"], seed=65),
    "polished_blackstone_wall": speckle(["#35313b", "#2b2831"], seed=66, blotch=4),
    "water": speckle(["#3fb8c9", "#35aabf", "#52c7d3"], seed=67, blotch=4),
    "poppy": speckle(["#f0444b"], seed=68), "orange_tulip": speckle(["#ff9a3c"], seed=69),
    "azalea": MOSS, "flowering_azalea": speckle(["#6f9a35", "#e27ad0", "#628c2f"], [0.5, 0.25, 0.25], 70, 2),
    "fern": GRASS, "short_grass": GRASS,
}
for wool, (a, b) in {"white": ("#f6f1e6", "#ebe4d5"), "yellow": ("#ffcb3d", "#f5bd2a"), "lime": ("#8fd03f", "#80c234"),
                     "orange": ("#ff8f33", "#f58225"), "red": ("#e23b41", "#d43038")}.items():
    TEXTURES[f"{wool}_wool"] = speckle([a, a, b], seed=len(TEXTURES), blotch=2)
TEXTURES["jungle_leaves"] = leaves("#8ad14a", "#57ac3c", "#3b8a35", "#24672f", 80)
TEXTURES["mangrove_leaves"] = leaves("#b1d94c", "#7fbd3d", "#57992f", "#3a7a2c", 81)
TEXTURES["azalea_leaves"] = leaves("#7cc257", "#4f9d47", "#377f3d", "#215f33", 82)
for name, base in {"jungle_slab": "jungle_planks", "jungle_fence": "jungle_planks", "dark_oak_fence": "dark_oak_planks",
                   "spruce_slab": "spruce_planks", "mossy_stone_brick_slab": "mossy_stone_bricks"}.items():
    TEXTURES[name] = TEXTURES[base]

GLOW = {"shroomlight": 5.0, "sea_lantern": 4.0, "lantern": 9.0, "orange_stained_glass": 1.6}
PLANTS = {"poppy", "orange_tulip", "fern", "short_grass", "azalea", "flowering_azalea"}


def atlas() -> tuple[np.ndarray, dict[str, tuple[int, int, int]]]:
    """One picture of every texture, and where each block's top, side and bottom sit in it."""
    tiles, where = [], {}
    for name, t in TEXTURES.items():
        faces = t if isinstance(t, tuple) else (t, t, t)
        ids = []
        for face in faces:
            tiles.append(face)
            ids.append(len(tiles) - 1)
        where[name] = tuple(ids)
    cols = 16
    rows = -(-len(tiles) // cols)
    sheet = np.zeros((rows * N, cols * N, 3))
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols)
        sheet[r * N:r * N + N, c * N:c * N + N] = t
    return sheet, where
