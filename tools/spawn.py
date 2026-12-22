"""Builds the Season 1 spawn: the market, the Heart Tree, and the monkey gate whose mouth is the way out.

    python tools/datapacks.py          regenerate it with every other generated pack (--check: only compare)

It writes (edit this file, not them):
  package/monkey/datapacks/monkey-spawn/         the build as structure files, and the functions that place it

Staff place it once, on a new world, before anyone joins: stand where the middle should go and run
`/function monkey:spawn/build` (docs/relaunch/platform.md, "Building spawn"). The other three functions are its steps.
Nothing here runs by itself.

The whole build is one grid of block names (`Grid`), made by `design()` from a fixed random seed, so a run always
gives the same bytes.

Axes are Minecraft's: +x east, +z south, +y up. The gate is north of the plaza and faces it. The plaza floor is
GROUND: it goes in at the feet of the player who builds it, one above the block they stand on.
"""
import gzip
import json
import math
import random
import struct
from functools import cache

import drops
from datapacks import NS, lines, mcmeta
from repo import Repo

DATAPACK = "monkey-spawn"
FN = f"data/{NS}/function/spawn"
STRUCTURES = f"data/{NS}/structure/spawn"
SEED = 71            # any number: change it for a different scatter of trees and leaves
SIZE = 129           # x and z
HEIGHT = 96
C = SIZE // 2
GROUND = 30          # the plaza floor's y inside the grid
RADIUS = 58          # the edge of the plateau, and of the safe zone
STEPS = 18           # how far the stairs at the end of each road can go down to meet the land
PIECE = 43           # three structure files a side; the game's own limit for one is 48
DATA_VERSION = 4440  # 1.21.8, whose block names these are; the game updates older structures as it loads them

AIR = None
LEAF = "jungle_leaves[persistent=true]"
LEAF_2 = "azalea_leaves[persistent=true]"
LEAF_3 = "mangrove_leaves[persistent=true]"


class Grid:
    """Blocks by (x, y, z). Setting outside the grid is ignored, so a shape can hang over the edge."""

    def __init__(self) -> None:
        self.blocks: dict[tuple[int, int, int], str] = {}

    def set(self, x: float, y: float, z: float, block: str | None, over: bool = True) -> None:
        p = (round(x), round(y), round(z))
        if not (0 <= p[0] < SIZE and 0 <= p[1] < HEIGHT and 0 <= p[2] < SIZE):
            return
        if block is AIR:
            self.blocks.pop(p, None)
        elif over or p not in self.blocks:
            self.blocks[p] = block

    def get(self, x: int, y: int, z: int) -> str | None:
        return self.blocks.get((x, y, z))

    def box(self, x0, y0, z0, x1, y1, z1, block, over=True) -> None:
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for y in range(min(y0, y1), max(y0, y1) + 1):
                for z in range(min(z0, z1), max(z0, z1) + 1):
                    self.set(x, y, z, block, over)

    def top(self, x: int, z: int) -> int:
        """The highest block's y in a column, or 0."""
        return next((y for y in range(HEIGHT - 1, -1, -1) if (x, y, z) in self.blocks), 0)


# ---------------------------------------------------------------- the land


@cache
def _corner(i: int, j: int, salt: int) -> float:
    return random.Random((i * 73856093) ^ (j * 19349663) ^ (salt * 83492791)).random()


def _noise(x: float, z: float, scale: float, salt: int) -> float:
    """Smooth value noise in 0 to 1."""
    x, z = x / scale, z / scale
    i, j = math.floor(x), math.floor(z)
    u, v = x - i, z - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    top = _corner(i, j, salt) * (1 - u) + _corner(i + 1, j, salt) * u
    low = _corner(i, j + 1, salt) * (1 - u) + _corner(i + 1, j + 1, salt) * u
    return top * (1 - v) + low * v


@cache
def surface(x: int, z: int) -> int | None:
    """The land's height at a column, or None off the plateau."""
    dx, dz = x - C, z - C
    d = math.hypot(dx, dz)
    ragged = 0 if abs(dx) < 7 else 3 * (_noise(x, z, 9, 1) - 0.5) * 2      # but straight where a road leaves
    if (abs(dz) if abs(dx) < 7 else d) > RADIUS + ragged:
        return None
    rise = 0.0
    if dz < -14:                                     # the cliffs either side of the gate
        shoulder = min(1.0, (-dz - 14) / 16) * min(1.0, max(0.0, abs(dx) - 14) / 7)
        rise = shoulder * (9 + 7 * _noise(x, z, 14, 2))
    elif d > 34:                                     # a low wooded bank round the rest, open to the south
        rise = min(1.0, (d - 34) / 12) * (1 + 5 * _noise(x, z, 12, 3)) * (0.0 if abs(dx) < 9 and dz > 0 else 1.0)
    return GROUND + round(rise)


def land(g: Grid) -> None:
    rng = random.Random(SEED)
    for x in range(SIZE):
        for z in range(SIZE):
            h = surface(x, z)
            if h is None:
                continue
            d = math.hypot(x - C, z - C)
            depth = int(26 * (1 - (d / (RADIUS + 4)) ** 5)) + round(5 * _noise(x, z, 6, 4)) + 3
            steep = any((surface(x + a, z + b) or 0) < h - 2 for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            for y in range(max(0, h - depth), h + 1):
                if y == h and not steep:
                    block = "moss_block" if _noise(x, z, 5, 5) > 0.62 else "grass_block"
                elif y > h - 4 and not steep:
                    block = "dirt"
                else:
                    n = _noise(x + y * 3, z - y * 2, 5, 6)
                    block = "mossy_cobblestone" if n > 0.72 else "andesite" if n < 0.25 else "stone"
                g.set(x, y, z, block)
            east, south = (x > C) - (x < C), (z > C) - (z < C)
            edge = surface(x + east, z) is None or surface(x, z + south) is None
            if edge and abs(x - C) > 7 and rng.random() < 0.6:    # leaves over the edge, so it ends in jungle
                for y in range(h - rng.randrange(1, 9), h + 2):
                    g.set(x + east, y, z + south, LEAF, over=False)
            if not steep and d > 24 and rng.random() < 0.10:
                g.set(x, h + 1, z, rng.choice(("fern", "short_grass", "short_grass", "poppy", "orange_tulip",
                                               "azalea", "flowering_azalea")))


def plaza(g: Grid) -> None:
    """The square, its paths out, and the ring road the stalls stand on."""
    rng = random.Random(SEED + 1)
    paving = ("mud_bricks", "mud_bricks", "packed_mud", "packed_mud", "mud_bricks", "coarse_dirt")
    for x in range(SIZE):
        for z in range(SIZE):
            dx, dz = x - C, z - C
            d = math.hypot(dx, dz)
            road = d < 21 or (abs(dx) <= 4 and dz > 0) or (abs(dx) <= 5 and -46 < dz < 0)
            if not road or surface(x, z) is None:
                continue
            h = surface(x, z)
            block = rng.choice(paving)
            if 19.5 < d < 21:
                block = "polished_andesite"
            elif 9 < d < 10.4 or (d < 19 and abs(math.sin(4 * math.atan2(dz, dx))) < 0.09):
                block = "smooth_sandstone"
            for y in range(h + 1, h + 4):
                g.set(x, y, z, AIR)
            g.set(x, h, z, block)


# ---------------------------------------------------------------- the monkey gate

# The logo's face (marketing/logo.py), as depth in front of the head and what it is carved from. Two blocks a pixel.
FACE = """
.....OOOOOO.....
...OOBBBBBBOO...
..OBBHHHBBBBBO..
.OBHHBBBBBBBBBO.
.OBBBBBOOBBBBBO.
OOOBOSSOOSSOBOOO
OSOBSOOSSOOSBOSO
OSOSEEWSSWEESOSO
OSOSEEESSEEESOSO
.OOBSTTTTTTSBOO.
..OBTTOTTOTTBO..
..OBTTTTTTTTBO..
..OBTWWWWWWTBO..
...OBKKKKKKBO...
...OBKKKKKKBO...
...OBKKKKKKBO...
"""
CARVED = {
    "O": ("polished_blackstone_bricks", "blackstone"), "B": ("brown_terracotta", "packed_mud"),
    "H": ("packed_mud", "terracotta"), "S": ("smooth_red_sandstone", "red_sandstone"),
    "T": ("smooth_sandstone", "sandstone"), "E": ("polished_blackstone", "blackstone"),
    "W": ("smooth_quartz", "quartz_block"),
}
RELIEF = {"O": 1, "B": 0, "H": 1, "S": 1, "T": 3, "E": 0, "W": 3}
GATE_Z = C - 40      # the face's plane; the head runs north from it


def gate(g: Grid) -> None:
    """A monkey's head cut into the cliff, 32 blocks across. You leave the safe zone through its mouth."""
    rng = random.Random(SEED + 2)
    rows = FACE.strip().splitlines()
    left, base = C - 16, GROUND + 1
    for row, line in enumerate(rows):
        for col, c in enumerate(line):
            for sub in range(4):
                x = left + col * 2 + sub % 2
                y = base + (len(rows) - 1 - row) * 2 + sub // 2
                if c == ".":
                    continue
                edge = min(col, 15 - col, row)
                ear = col < 2 or col > 13
                deep = 5 if ear else 9 + min(edge, 4) * 2
                if c == "K":                                  # the mouth: a passage right through the head
                    for z in range(GATE_Z - deep - 3, GATE_Z + 6):
                        g.set(x, y, z, AIR)
                    continue
                out = RELIEF[c] + (1 if row >= 9 and not ear else 0) - (3 if ear else 0)
                for z in range(GATE_Z - deep, GATE_Z + out + 1):
                    main, worn = CARVED[c]
                    block = main if rng.random() < 0.82 else worn
                    if row < 6 and rng.random() < 0.05 + 0.02 * (6 - row):
                        block = "moss_block"
                    g.set(x, y, z, block)
    for z in range(GATE_Z - 20, GATE_Z + 6):                   # the roof of the mouth, in ridges
        for x in range(C - 9, C + 10):
            y = next((y for y in range(GROUND + 2, GROUND + 16) if g.get(x, y, z)), None)
            if y and g.get(x, y, z) and not g.get(x, y - 1, z) and z < GATE_Z:
                g.set(x, y, z, "pink_terracotta" if z % 4 else "red_terracotta")
    # Lit eyes, moss on the brow, and roots over the forehead.
    for col in (6, 9):
        for sub in range(4):
            g.set(left + col * 2 + sub % 2, base + 16 + sub // 2, GATE_Z + 2, "shroomlight")
    for _ in range(34):
        x = rng.randrange(left + 6, left + 27)
        y = g.top(x, GATE_Z - 4)
        for z in range(GATE_Z - 10, GATE_Z + 1):
            if g.get(x, y, z) and rng.random() < 0.7:
                g.set(x, y + 1, z, LEAF if rng.random() < 0.6 else "moss_block")
        for drop in range(rng.randrange(1, 7)):
            g.set(x, y - drop, GATE_Z + 2, LEAF, over=False)
    # The tongue: a red road out, and a line of lamps either side of it.
    for z in range(GATE_Z - 20, GATE_Z + 9):
        for x in range(C - 5, C + 6):
            edge = abs(x - C)
            if g.get(x, GROUND, z):
                g.set(x, GROUND, z, "red_nether_bricks" if edge < 4 else "polished_blackstone_bricks")
        if z % 6 == 0:
            for side in (-6, 6):
                if not g.get(C + side, GROUND + 1, z):
                    g.set(C + side, GROUND + 1, z, "polished_blackstone_wall")
                    g.set(C + side, GROUND + 2, z, "lantern")
    for x in range(C - 5, C + 6):                             # the bottom teeth, one step high at the sides
        if abs(x - C) > 3:
            g.set(x, GROUND + 1, GATE_Z + 3, "smooth_quartz")


# ---------------------------------------------------------------- trees


def blob(g: Grid, cx, cy, cz, rx, ry, rz, rng, leaves=(LEAF, LEAF, LEAF, LEAF_3), hang=0.05) -> None:
    for x in range(round(cx - rx), round(cx + rx) + 1):
        for y in range(round(cy - ry), round(cy + ry) + 1):
            for z in range(round(cz - rz), round(cz + rz) + 1):
                d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + ((z - cz) / rz) ** 2
                if d < 0.72 + 0.4 * _noise(x + y * 7, z + y * 3, 3, 8):
                    g.set(x, y, z, rng.choice(leaves), over=False)
                    if y < cy and rng.random() < hang:
                        for drop in range(1, rng.randrange(2, 7)):
                            g.set(x, y - drop, z, LEAF, over=False)


def tree(g: Grid, x: int, z: int, height: int, rng: random.Random) -> None:
    base = surface(x, z)
    if base is None:
        return
    lean = rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12)
    for y in range(height):
        for a in (0, 1):
            for b in (0, 1):
                g.set(x + a + lean[0] * y, base + y, z + b + lean[1] * y, "jungle_log")
    tx, tz = x + lean[0] * height, z + lean[1] * height
    r = 4.5 + height / 9
    blob(g, tx, base + height, tz, r, r * 0.55, r, rng)
    blob(g, tx + rng.uniform(-2, 2), base + height + 3, tz + rng.uniform(-2, 2), r * 0.6, r * 0.45, r * 0.6, rng)
    if height > 16:
        a = rng.uniform(0, 6.3)
        blob(g, tx + 3.4 * math.cos(a), base + height * 0.62, tz + 3.4 * math.sin(a), 3.2, 2, 3.2, rng)


TREE = (C - 25, C - 3)   # the Heart Tree's foot


def heart_tree(g: Grid) -> None:
    """The big one: a trunk eight blocks through, two decks round it, stairs up, and lights in the crown."""
    rng = random.Random(SEED + 3)
    tx, tz = TREE
    height = 44
    for y in range(-3, height):
        t = max(0.0, y / height)
        r = 4.4 - 2.0 * t + (3.4 * math.exp(-max(0, y) / 2.6))
        cx, cz = tx + 1.6 * math.sin(t * 2.6), tz + 1.4 * math.sin(t * 3.4 + 1)
        for x in range(round(cx - r - 1), round(cx + r) + 2):
            for z in range(round(cz - r - 1), round(cz + r) + 2):
                a = math.atan2(z - cz, x - cx)
                if math.hypot(x - cx, z - cz) <= r * (0.86 + 0.14 * math.sin(5 * a + y * 0.12)):
                    g.set(x, GROUND + y, z, "jungle_wood" if (round(a * 4) + y // 5) % 4 else "stripped_jungle_wood")
    for i in range(7):                                         # roots
        a = i * 0.9 + 0.3
        for step in range(13):
            d = 5 + step
            x, z = tx + d * math.cos(a + step * 0.03), tz + d * math.sin(a + step * 0.03)
            top = max(0, round(3.4 - step * 0.33))
            for y in range(-1, top + 1):
                g.set(x, GROUND + y, z, "jungle_wood")
    crown = GROUND + height
    for i in range(9):                                         # boughs, each with its own cloud of leaves
        a, reach = i * 0.72, 9 + (i * 5) % 8
        y0, up = GROUND + 24 + i * 2.4, 5 + i % 3
        for step in range(reach):
            t = step / reach
            for w in (0, 1):
                g.set(tx + (3 + step) * math.cos(a), y0 + up * t + w, tz + (3 + step) * math.sin(a), "jungle_wood")
        r = 7.4 + (i % 3)
        blob(g, tx + (3 + reach) * math.cos(a), y0 + up + 1, tz + (3 + reach) * math.sin(a), r, r * 0.52, r, rng)
    blob(g, tx + 1, crown + 2, tz, 13, 7, 13, rng, hang=0.03)
    blob(g, tx + 2, crown + 7, tz - 1, 8, 5, 8, rng, hang=0.0)
    for y, r in ((11, 9), (21, 8)):
        deck(g, tx, GROUND + y, tz, r, rng)
    for step in range(62):                                     # stairs round the trunk, up to the second deck
        y = step / 3
        a = 0.6 + step * 0.21
        r = 6.6 - y * 0.03
        for w in (0, 1):
            x, z = round(tx + (r + w) * math.cos(a)), round(tz + (r + w) * math.sin(a))
            g.set(x, GROUND + 1 + int(y), z, "jungle_slab[type=bottom]" if y % 1 < 0.4 else
                  "jungle_slab[type=top]" if y % 1 < 0.7 else "jungle_planks")
            for clear in range(1, 4):
                if (g.get(x, GROUND + 1 + int(y) + clear, z) or "").startswith(("jungle_planks", "jungle_fence")):
                    g.set(x, GROUND + 1 + int(y) + clear, z, AIR)
                    if g.get(x, GROUND + 2 + int(y) + clear, z) == "lantern":       # it stood on that post
                        g.set(x, GROUND + 2 + int(y) + clear, z, AIR)
    for _ in range(150):                                       # lights in the leaves
        x, z = tx + rng.gauss(0, 9), tz + rng.gauss(0, 9)
        for y in range(GROUND + 26, crown + 10):
            p = (round(x), y, round(z))
            if (g.blocks.get(p) or "").endswith("persistent=true]") and (p[0], y - 1, p[2]) not in g.blocks:
                g.set(*p, "shroomlight")
                break


def deck(g: Grid, cx: int, y: int, cz: int, r: float, rng: random.Random) -> None:
    for x in range(round(cx - r) - 1, round(cx + r) + 2):
        for z in range(round(cz - r) - 1, round(cz + r) + 2):
            d = math.hypot(x - cx, z - cz)
            if d <= r:
                g.set(x, y, z, "jungle_planks" if d < r - 1.1 else "stripped_jungle_wood", over=False)
                if d > r - 1.1:
                    g.set(x, y + 1, z, "jungle_fence", over=False)
                    if (x * 3 + z * 5) % 7 == 0:
                        g.set(x, y + 2, z, "lantern", over=False)
                    if (x * 5 + z * 3) % 9 == 0:
                        for drop in range(1, rng.randrange(2, 5)):
                            g.set(x, y - drop, z, LEAF, over=False)


# ---------------------------------------------------------------- the market


def turned(cx: int, cz: int, quarter: int):
    """A mapping from a building's own (side, forward) to the grid; quarter turns, 0 faces south."""
    s, c = ((0, 1), (1, 0), (0, -1), (-1, 0))[quarter % 4]
    return lambda a, b: (cx + a * c + b * s, cz - a * s + b * c)


GOODS = {
    "gold": ("gold_block", "raw_gold_block", "barrel[facing=up]"), "farm": ("melon", "pumpkin", "hay_block"),
    "ore": ("raw_iron_block", "coal_block", "raw_copper_block"), "wood": ("jungle_log", "oak_log", "bookshelf"),
    "hunt": ("bone_block", "honeycomb_block", "barrel[facing=up]"), "gems": ("diamond_block", "emerald_block",
                                                                             "lapis_block"),
}


def stall(g: Grid, cx: int, cz: int, quarter: int, colour: str, goods: str, rng: random.Random) -> None:
    """A market stall seven wide: posts, a counter, a striped awning that slopes to the front, and its goods."""
    at = turned(cx, cz, quarter)
    y = GROUND + 1
    for a in (-3, 3):
        for b, tall in ((-2, 5), (2, 4)):
            for h in range(tall):
                g.set(at(a, b)[0], y + h, at(a, b)[1], "stripped_dark_oak_log" if h else "dark_oak_log")
    for a in range(-4, 5):
        stripe = f"{colour}_wool" if a % 2 else "white_wool"
        for b, h in ((-3, 5), (-2, 5), (-1, 5), (0, 4), (1, 4), (2, 4), (3, 3)):
            x, z = at(a, b)
            g.set(x, y + h, z, stripe)
        if a % 2:
            x, z = at(a, 3)
            g.set(x, y + 2, z, stripe)
    for a in range(-3, 4):
        x, z = at(a, 2)
        if a not in (-3, 3):
            g.set(x, y, z, "spruce_planks" if a % 2 else "stripped_spruce_wood")
            if a in (-2, 2):
                g.set(x, y + 1, z, rng.choice(GOODS[goods]))
        x, z = at(a, -2)
        g.set(x, y, z, "barrel[facing=up]")
        g.set(x, y + 1, z, rng.choice(GOODS[goods]))
        if rng.random() < 0.5:
            g.set(x, y + 2, z, rng.choice(GOODS[goods]))
    x, z = at(0, 0)
    g.set(x, y + 3, z, "lantern[hanging=true]")
    for a, b in ((-5, 1), (5, 0), (5, 1)):
        x, z = at(a, b)
        if not g.get(x, y, z):
            g.set(x, y, z, rng.choice(GOODS[goods]))


def auction_house(g: Grid, cx: int, cz: int) -> None:
    """The auction house, east of the plaza and open to it: a long hall, a gold-trimmed roof, a stage."""
    at = turned(cx, cz, 3)                                     # faces west
    y = GROUND + 1
    half, deep = 11, 8
    for a in range(-half - 1, half + 2):
        for b in range(-deep - 1, deep + 2):
            x, z = at(a, b)
            for h in range(0, 22):
                g.set(x, y + h, z, AIR)
            g.set(x, y - 1, z, "polished_andesite" if abs(a) > half or abs(b) > deep else "spruce_planks")
            for down in range(2, 8):
                g.set(x, y - down, z, "stone", over=False)
    for a in range(-half, half + 1):
        for b in (-deep, deep):
            x, z = at(a, b)
            post = abs(a) % 11 in (0, 6)
            for h in range(8):
                if post:
                    g.set(x, y + h, z, "stripped_dark_oak_log")
                elif b < 0:
                    g.set(x, y + h, z, "mud_bricks" if h < 2 or h > 6 else "white_terracotta")
                elif h == 7:
                    g.set(x, y + h, z, "dark_oak_planks")
    for b in range(-deep, deep + 1):
        for a in (-half, half):
            x, z = at(a, b)
            for h in range(8):
                window = h in (3, 4, 5) and abs(b) in (3, 4)
                g.set(x, y + h, z, "stripped_dark_oak_log" if abs(b) in (0, deep) else
                      "orange_stained_glass" if window else "mud_bricks" if h < 2 else "white_terracotta")
    for b in range(-deep - 2, deep + 3):                       # the roof: steps up to a gold ridge
        lift = min(9, deep + 2 - abs(b))
        for a in range(-half - 2, half + 3):
            x, z = at(a, b)
            edge = abs(a) > half + 1
            block = "gold_block" if lift == 9 or (edge and lift % 3 == 0) else "dark_oak_planks" if edge else (
                "red_terracotta" if (a // 2 + lift) % 3 else "orange_terracotta")
            for h in ((lift, lift - 1) if lift else (lift,)):
                g.set(x, y + 7 + h, z, block)
        if abs(b) <= deep:
            for a in (-half, half):
                x, z = at(a, b)
                for h in range(8, 7 + lift - 1):
                    g.set(x, y + h, z, "white_terracotta")
    for a in range(-6, 7):                                     # the stage, and the lots on it
        for b in range(-7, -2):
            x, z = at(a, b)
            g.set(x, y, z, "red_wool" if abs(a) < 6 and b < -3 else "dark_oak_planks")
    for a, block in ((-4, "diamond_block"), (-2, "emerald_block"), (0, "gold_block"), (2, "netherite_block"),
                     (4, "amethyst_block")):
        x, z = at(a, -6)
        g.set(x, y + 1, z, "polished_blackstone_wall")
        g.set(x, y + 2, z, block)
    for a in range(-9, 10, 3):                                 # benches and hanging lamps
        for b in (1, 4):
            x, z = at(a, b)
            g.set(x, y, z, "spruce_slab[type=bottom]")
            g.set(at(a + 1, b)[0], y, at(a + 1, b)[1], "spruce_slab[type=bottom]")
        x, z = at(a, 0)
        for h in (7, 8, 9, 10, 11, 12, 13, 14):
            g.set(x, y + h, z, "dark_oak_fence")
        g.set(x, y + 6, z, "lantern[hanging=true]")
    heart(g, *at(0, deep + 1), y + 11, small=True, axis="z")   # the sign: a gold coin with a heart in it


HEART = """
.RRR.RRR.
RHHRRRRRR
RHRRRRRRD
RRRRRRRRD
.RRRRRRD.
..RRRRD..
...RRD...
....D....
"""


def heart(g: Grid, x0: int, z0: int, y0: int, small: bool = False, axis: str = "x") -> None:
    """The stolen heart, over the pool in the middle of the plaza, or a flat one as a sign."""
    rows = HEART.strip().splitlines()
    ink = {"R": "red_concrete", "H": "pink_concrete", "D": "red_terracotta"}
    for row, line in enumerate(rows):
        for col, c in enumerate(line):
            if c == ".":
                continue
            deep = 0 if small else 1 + (0 < col < 8 and 0 < row < 6)
            for d in range(-deep, deep + 1):
                where = (x0 + col - 4, y0 + 7 - row, z0 + d) if axis == "x" else (x0 + d, y0 + 7 - row, z0 + col - 4)
                g.set(*where, ink[c])


def pool(g: Grid) -> None:
    for x in range(C - 8, C + 9):
        for z in range(C - 8, C + 9):
            d = math.hypot(x - C, z - C)
            if d < 8.4:
                g.set(x, GROUND, z, "prismarine" if (x + z) % 3 else "dark_prismarine")
                g.set(x, GROUND + 1, z, "water" if d < 7 else "mossy_stone_bricks")
            if 7 <= d < 8.4 and (x + z) % 5 == 0:
                g.set(x, GROUND + 2, z, "mossy_stone_brick_slab[type=bottom]")
    for dx, dz in ((3, 0), (-3, 0), (0, 3), (0, -3)):
        g.set(C + dx, GROUND, C + dz, "sea_lantern")
    heart(g, C, C, GROUND + 4)


STALLS = (   # where on the ring (degrees, 0 is south, turning east), colour, goods
    (38, "yellow", "gold"), (-38, "lime", "farm"), (128, "orange", "ore"), (-64, "red", "hunt"),
)


def market(g: Grid) -> None:
    rng = random.Random(SEED + 4)
    auction_house(g, C + 33, C - 2)
    for degrees, colour, goods in STALLS:
        a = math.radians(degrees)
        x, z = round(C + 24 * math.sin(a)), round(C + 24 * math.cos(a))
        quarter = {0: 2, 1: 3, 2: 0, 3: 1}[round((degrees % 360) / 90) % 4]
        for i in range(x - 6, x + 7):
            for j in range(z - 6, z + 7):
                h = surface(i, j)
                if h and h > GROUND:
                    for y in range(GROUND + 1, h + 3):
                        g.set(i, y, j, AIR)
                    g.set(i, GROUND, j, "grass_block")
        stall(g, x, z, quarter, colour, goods, rng)
    # Lamp posts along the road south, and round the ring.
    spots = [(C + s, C + d) for d in range(24, 56, 8) for s in (-6, 6)]
    spots += [(round(C + 20.5 * math.sin(math.radians(a))), round(C + 20.5 * math.cos(math.radians(a))))
              for a in range(15, 360, 30)]
    for x, z in spots:
        h = surface(x, z)
        if h is None or g.get(x, h + 1, z):
            continue
        for y in range(1, 4):
            g.set(x, h + y, z, "dark_oak_fence" if y > 1 else "polished_blackstone_wall")
        g.set(x, h + 4, z, "lantern")


def falls(g: Grid) -> None:
    """Water off the cliffs either side of the gate, into two pools that meet the plaza's edge."""
    for side in (-1, 1):
        fx = C + side * 23
        for x in range(fx - 6, fx + 7):
            for z in range(C - 30, C - 18):
                if math.hypot((x - fx) / 6, (z - (C - 24)) / 5.4) < 1:
                    for y in range(GROUND, GROUND + 14):
                        if y > GROUND:
                            g.set(x, y, z, AIR)
                    g.set(x, GROUND, z, "water")
                    g.set(x, GROUND - 1, z, "mossy_cobblestone")
        for x in (fx - 1, fx, fx + 1):
            tops = [(z, surface(x, z) or 0) for z in range(C - 40, C - 28)]
            lip = max(h for _, h in tops)
            g.set(x, lip + 1, C - 32, "water")
            for y in range(GROUND + 1, lip + 1):
                g.set(x, y, C - 30, "water[level=8]")
                g.set(x, y, C - 31, "stone")
            g.set(x, lip + 1, C - 31, "water[level=1]")
            g.set(x, lip + 1, C - 30, "water[level=2]")


def woods(g: Grid) -> None:
    rng = random.Random(SEED + 5)
    placed = [TREE]
    for _ in range(900):
        a, d = rng.uniform(0, 2 * math.pi), rng.uniform(37, RADIUS - 3)
        x, z = round(C + d * math.sin(a)), round(C + d * math.cos(a))
        if (abs(x - C) < 21 and z < C) or (abs(x - C) < 11 and z > C) or (x > C + 18 and abs(z - C + 2) < 17):
            continue
        if any(math.hypot(x - px, z - pz) < 9.5 for px, pz in placed) or math.hypot(x - TREE[0], z - TREE[1]) < 17:
            continue
        placed.append((x, z))
        tree(g, x, z, rng.randrange(12, 25), rng)


@cache
def design() -> Grid:
    g = Grid()
    land(g)
    plaza(g)
    falls(g)
    gate(g)
    woods(g)
    heart_tree(g)
    market(g)
    pool(g)
    return g


# ---------------------------------------------------------------- the pack


def _string(s: str) -> bytes:
    raw = s.encode()
    return struct.pack(">H", len(raw)) + raw


def _int_list(name: str, values) -> bytes:
    return b"\x09" + _string(name) + b"\x03" + struct.pack(f">i{len(values)}i", len(values), *values)


def structure(blocks: dict[tuple[int, int, int], str], size: tuple[int, int, int]) -> bytes:
    """A structure file (gzipped NBT, big-endian) of `blocks`; a place with no block is left as the world has it."""
    names = sorted(set(blocks.values()))
    palette = b""
    for name in names:
        block, _, states = name.rstrip("]").partition("[")
        entry = b"\x08" + _string("Name") + _string(f"minecraft:{block}")
        if states:
            pairs = b"".join(b"\x08" + _string(k) + _string(v) for k, v in
                             (s.split("=") for s in states.split(",")))
            entry += b"\x0a" + _string("Properties") + pairs + b"\x00"
        palette += entry + b"\x00"
    index = {name: i for i, name in enumerate(names)}
    placed = b"".join(b"\x03" + _string("state") + struct.pack(">i", index[blocks[p]]) + _int_list("pos", p) + b"\x00"
                      for p in sorted(blocks))
    body = (b"\x03" + _string("DataVersion") + struct.pack(">i", DATA_VERSION) + _int_list("size", size)
            + b"\x09" + _string("palette") + b"\x0a" + struct.pack(">i", len(names)) + palette
            + b"\x09" + _string("blocks") + b"\x0a" + struct.pack(">i", len(blocks)) + placed
            + b"\x09" + _string("entities") + b"\x0a" + struct.pack(">i", 0))
    return gzip.compress(b"\x0a" + _string("") + body + b"\x00", 9, mtime=0)


def shell(blocks: dict) -> dict:
    """Without the blocks that touch nothing but other blocks inside ground or rock: the world's own ground stays."""
    solid = {"stone", "andesite", "dirt", "mossy_cobblestone"}
    beside = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
    return {p: b for p, b in blocks.items()
            if b not in solid or any((p[0] + x, p[1] + y, p[2] + z) not in blocks for x, y, z in beside)}


def joined(blocks: dict) -> dict:
    """With every fence's arms written in: a piece placed `strict` never works out which neighbours to join."""
    ways = {"east": (1, 0), "north": (0, -1), "south": (0, 1), "west": (-1, 0)}
    full = ("_fence", "_planks", "_wood", "_log", "_bricks")
    out = dict(blocks)
    for (x, y, z), block in blocks.items():
        if block.endswith("_fence"):
            arms = [f"{way}=true" for way, (dx, dz) in ways.items()
                    if (blocks.get((x + dx, y, z + dz)) or "").partition("[")[0].endswith(full)]
            out[x, y, z] = f"{block}[{','.join(arms)}]" if arms else block
    return out


def pieces() -> dict[tuple[int, int, int], dict[tuple[int, int, int], str]]:
    out: dict = {}
    for (x, y, z), block in shell(joined(design().blocks)).items():
        corner = (x // PIECE, y // 48, z // PIECE)
        out.setdefault(corner, {})[x - corner[0] * PIECE, y % 48, z - corner[2] * PIECE] = block
    return dict(sorted(out.items()))


def stairs() -> list[str]:
    """Down from the end of each road to whatever land is there: out of the mouth on its tongue, and south to the
    jungle. A flight stops at the first step that meets the ground, and never starts again under it."""
    out, down = [], "@e[type=marker,tag=monkey.spawn,tag=monkey.down]"
    for way, rise, half, step, under in ((-1, "south", 5, "red_nether_brick_stairs", "red_nether_bricks"),
                                         (1, "north", 4, "mud_brick_stairs", "mud_bricks")):
        out.append(f"tag {down} remove monkey.down")
        for i in range(STEPS):
            y, z = -i, way * (RADIUS + 1 + i)
            out.append(f"execute if block ~ ~{y} ~{z} #{NS}:spawn/land run "
                       "tag @e[type=marker,tag=monkey.spawn] add monkey.down")
            unless = f"execute unless entity {down} run fill ~-{half}"
            out += [f"{unless} ~{y + 1} ~{z} ~{half} ~{y + 5} ~{z} air",
                    f"{unless} ~{y - 3} ~{z} ~{half} ~{y - 1} ~{z} {under}",
                    f"{unless} ~{y} ~{z} ~{half} ~{y} ~{z} {step}[facing={rise}]"]
    return out


def biome() -> list[str]:
    """Jungle from under the plateau to over the tree, in boxes: one command may change 32,768 blocks, counted after the
    box is widened to the 4-block cells biomes come in."""
    return [f"fillbiome ~{x} ~{y} ~{z} ~{x + 31} ~{y + 23} ~{z + 31} jungle"
            for x in range(-C, C, 32) for y in range(-20, 66, 24) for z in range(-C, C, 32)]


def functions() -> dict[str, str]:
    """`build` keeps the chunks loaded, clears the air above the plateau a slab at a time, places the pieces, and
    puts everyone's first steps on the plaza."""
    clear, place = [], []
    reach, top = RADIUS + 1 + STEPS, RADIUS + 2
    for y in range(GROUND + 1, HEIGHT):
        clear.append(f"fill ~{-top} ~{y - GROUND} ~{-top} ~{top} ~{y - GROUND} ~{top} air strict")
    for (i, j, k) in pieces():
        place.append(f"place template {NS}:spawn/p{i}{j}{k} ~{i * PIECE - C} ~{j * 48 - GROUND} ~{k * PIECE - C} "
                     "none none 1.0 0 strict")
    return {
        "build.mcfunction": lines(
            "# Run once, standing where the middle of the plaza should be. Takes a few seconds.",
            f"forceload add ~{-reach} ~{-reach} ~{reach} ~{reach}",
            "tellraw @s " + '{"text":"Building spawn. Don\'t move for a few seconds.","color":"gold"}',
            f"schedule function {NS}:spawn/raise 5s",
            "kill @e[type=marker,tag=monkey.spawn]",
            'summon marker ~ ~ ~ {Tags:["monkey.spawn"]}'),
        "raise.mcfunction": lines(
            f"execute at @e[type=marker,tag=monkey.spawn,limit=1] align xyz run function {NS}:spawn/clear",
            f"execute at @e[type=marker,tag=monkey.spawn,limit=1] align xyz run function {NS}:spawn/place"),
        "clear.mcfunction": lines(*clear),
        "place.mcfunction": lines(
            *place,
            *stairs(),
            *biome(),
            "setworldspawn ~ ~1 ~14 180 0",
            "gamerule respawn_radius 2",
            f"forceload remove ~{-reach} ~{-reach} ~{reach} ~{reach}",
            'tellraw @a[gamemode=creative] {"text":"Spawn is up.","color":"gold"}'),
    }


def packs(repo: Repo) -> dict:
    out: dict[str, str | bytes] = {"pack.mcmeta": mcmeta("Monkey SMP: the Season 1 spawn")}
    for (i, j, k), blocks in pieces().items():
        size = tuple(1 + max(p[a] for p in blocks) for a in range(3))
        out[f"{STRUCTURES}/p{i}{j}{k}.nbt"] = structure(blocks, size)
    out[f"data/{NS}/tags/block/spawn/land.json"] = json.dumps({"values": drops.GROUND}, indent=2) + "\n"
    out.update({f"{FN}/{name}": body for name, body in functions().items()})
    return {repo.monkey / "datapacks" / DATAPACK: out}
