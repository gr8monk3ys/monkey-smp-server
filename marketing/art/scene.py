"""Paints the site's pictures of the spawn: the real build (tools/spawn.py) in our own textures (blocks.py), with
Blender's Cycles
(pip install bpy numpy).

    python marketing/art/scene.py -- <shot> <out.png> [width height samples]
"""
import math
import pickle
import random
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "tools")]
import blocks  # noqa: E402
import spawn  # noqa: E402

SHEET, WHERE = blocks.atlas()
ROWS, COLS = SHEET.shape[0] // 16, 16
G = spawn.GROUND
C = spawn.C
FACES = {   # normal: corners, in x, y (up), z
    (0, 1, 0): ((0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0)), (0, -1, 0): ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)),
    (0, 0, 1): ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)), (0, 0, -1): ((1, 0, 0), (0, 0, 0), (0, 1, 0), (1, 1, 0)),
    (1, 0, 0): ((1, 0, 1), (1, 0, 0), (1, 1, 0), (1, 1, 1)), (-1, 0, 0): ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)),
}


def shape(block: str) -> tuple | None:
    """The box a block fills, or None for a plant."""
    name = block.partition("[")[0]
    if name in blocks.PLANTS:
        return None
    if name.endswith("_slab"):
        return (0, 0.5, 0, 1, 1, 1) if "type=top" in block else (0, 0, 0, 1, 0.5, 1)
    if name.endswith("_fence"):
        return (0.36, 0, 0.36, 0.64, 1, 0.64)
    if name.endswith("_wall"):
        return (0.25, 0, 0.25, 0.75, 1, 0.75)
    if name == "lantern":
        return (0.3, 0.1, 0.3, 0.7, 0.7, 0.7)
    if name == "water":
        return (0, 0, 0, 1, 0.86, 1) if "level=8" not in block else (0.0, 0, 0.0, 1, 1, 0.5)
    return (0, 0, 0, 1, 1, 1)


FULL = (0, 0, 0, 1, 1, 1)
HAZE = {"colour": "#ffd9a8", "near": 90, "far": 420, "most": 0.8}


class Mesh:
    def __init__(self) -> None:
        self.verts, self.uvs, self.glow = [], [], []

    def quad(self, corners, tile: int, glow: float, uv=None) -> None:
        self.verts.extend((x, -z, y) for x, y, z in corners)          # Blender's z is up
        r, c = divmod(tile, COLS)
        for u, v in uv or ((0, 0), (1, 0), (1, 1), (0, 1)):
            self.uvs.append(((c + u * 0.998 + 0.001) / COLS, 1 - (r + 1 - (v * 0.998 + 0.001)) / ROWS))
        self.glow.append(glow)

    def box(self, x, y, z, b, tiles, glow, hidden=()) -> None:
        for n, face in FACES.items():
            if n in hidden:
                continue
            corners = [(x + b[0] + (b[3] - b[0]) * i, y + b[1] + (b[4] - b[1]) * j, z + b[2] + (b[5] - b[2]) * k)
                       for i, j, k in face]
            tile = tiles[0] if n[1] == 1 else tiles[2] if n[1] == -1 else tiles[1]
            uv = None
            if b != FULL and n[1] == 0:
                a0, a1 = (b[0], b[3]) if n[0] == 0 else (b[2], b[5])
                uv = ((a0, b[1]), (a1, b[1]), (a1, b[4]), (a0, b[4]))
            self.quad(corners, tile, glow, uv)

    def make(self, name: str, material) -> bpy.types.Object:
        n = len(self.verts) // 4
        mesh = bpy.data.meshes.new(name)
        mesh.vertices.add(n * 4)
        mesh.vertices.foreach_set("co", np.array(self.verts, "f").ravel())
        mesh.loops.add(n * 4)
        mesh.loops.foreach_set("vertex_index", np.arange(n * 4, dtype="i"))
        mesh.polygons.add(n)
        mesh.polygons.foreach_set("loop_start", np.arange(0, n * 4, 4, dtype="i"))
        mesh.polygons.foreach_set("loop_total", np.full(n, 4, "i"))
        mesh.uv_layers.new(name="uv").data.foreach_set("uv", np.array(self.uvs, "f").ravel())
        glow = mesh.attributes.new("glow", "FLOAT", "FACE")
        glow.data.foreach_set("value", np.array(self.glow, "f"))
        mesh.update()
        mesh.validate()
        obj = bpy.data.objects.new(name, mesh)
        mesh.materials.append(material)
        bpy.context.collection.objects.link(obj)
        return obj


def materials():
    image = bpy.data.images.new("atlas", COLS * 16, ROWS * 16, float_buffer=False)
    rgba = np.ones((ROWS * 16, COLS * 16, 4), "f")
    rgba[..., :3] = SHEET[::-1]
    image.pixels.foreach_set(rgba.ravel())
    image.pack()

    def base(name):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        t = m.node_tree
        tex = t.nodes.new("ShaderNodeTexImage")
        tex.image, tex.interpolation = image, "Closest"
        return m, t, tex, t.nodes["Principled BSDF"]

    solid, t, tex, bsdf = base("solid")
    t.links.new(tex.outputs[0], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.85
    bsdf.inputs["Specular IOR Level"].default_value = 0.2
    attr = t.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "glow"
    t.links.new(tex.outputs[0], bsdf.inputs["Emission Color"])
    t.links.new(attr.outputs["Fac"], bsdf.inputs["Emission Strength"])

    leaf, t, tex, bsdf = base("leaf")
    diff, trans, mix = (t.nodes.new(f"ShaderNode{k}") for k in ("BsdfDiffuse", "BsdfTranslucent", "MixShader"))
    for n in (diff, trans):
        t.links.new(tex.outputs[0], n.inputs[0])
    mix.inputs[0].default_value = 0.35
    t.links.new(diff.outputs[0], mix.inputs[1])
    t.links.new(trans.outputs[0], mix.inputs[2])
    t.links.new(mix.outputs[0], t.nodes["Material Output"].inputs[0])

    water, t, tex, bsdf = base("water")
    t.links.new(tex.outputs[0], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.06
    bsdf.inputs["Emission Color"].default_value = (0.1, 0.55, 0.6, 1)
    bsdf.inputs["Emission Strength"].default_value = 0.18
    for m in (solid, leaf, water):                             # distance haze, mixed in by how far the camera is
        t = m.node_tree
        out = t.nodes["Material Output"]
        surface = out.inputs[0].links[0].from_socket
        far, fade, air, mix = (t.nodes.new(k) for k in ("ShaderNodeCameraData", "ShaderNodeMapRange",
                               "ShaderNodeEmission", "ShaderNodeMixShader"))
        fade.inputs[1].default_value, fade.inputs[2].default_value = HAZE["near"], HAZE["far"]
        fade.inputs[4].default_value = HAZE["most"]
        air.inputs[0].default_value = (*[v ** 2.2 for v in blocks.rgb(HAZE["colour"])], 1)
        t.links.new(far.outputs["View Distance"], fade.inputs[0])
        t.links.new(fade.outputs[0], mix.inputs[0])
        t.links.new(surface, mix.inputs[1])
        t.links.new(air.outputs[0], mix.inputs[2])
        t.links.new(mix.outputs[0], out.inputs[0])
    return {"solid": solid, "leaf": leaf, "water": water}


def add_grid(cells: dict, mats: dict, name: str, origin=(0, 0, 0), stretch: float = 1) -> None:
    parts = {k: Mesh() for k in mats}
    rng = random.Random(5)
    opaque = {p for p, b in cells.items() if shape(b) == FULL and not b.startswith(("water", "orange_stained"))}
    for (x, y, z), block in cells.items():
        plain = block.partition("[")[0]
        tiles, glow = WHERE[plain], blocks.GLOW.get(plain, 0.0)
        leafy = plain.endswith("_leaves") or plain in blocks.PLANTS
        kind = "water" if plain == "water" else "leaf" if leafy else "solid"
        b = shape(block)
        wx, wy, wz = x + origin[0], y + origin[1], z + origin[2]
        if b is None:                                          # a plant: a few small cubes, not a flat cross
            for _ in range(5 if plain in ("fern", "short_grass") else 7):
                s = rng.uniform(0.09, 0.2)
                px, pz, h = rng.uniform(0.1, 0.8), rng.uniform(0.1, 0.8), rng.uniform(0.1, 0.55)
                parts["leaf"].box(wx, wy, wz, (px, 0, pz, px + s * 0.6, h, pz + s * 0.6), WHERE["short_grass"], 0)
                if plain not in ("fern", "short_grass"):
                    parts["leaf"].box(wx, wy, wz, (px - 0.06, h, pz - 0.06, px + s, h + s, pz + s), tiles, 0)
            continue
        hidden = [n for n in FACES if b == FULL and (x + n[0], y + n[1], z + n[2]) in opaque]
        if plain == "water":
            hidden = [n for n in FACES if (x + n[0], y + n[1], z + n[2]) in cells and n != (0, 1, 0)]
        if len(hidden) < 6:
            parts[kind].box(wx, wy, wz, b, tiles, glow, hidden)
    for kind, part in parts.items():
        if part.verts:
            part.make(f"{name}-{kind}", mats[kind])


def jungle_around(cells: dict) -> dict:
    """The canopy the plateau stands over. Only in the pictures: in the game the world's own land is there."""
    kept = Path("/tmp/monkey-around.pickle")
    if kept.exists():
        return pickle.loads(kept.read_bytes())
    out = {}
    rng = random.Random(9)
    grid = spawn.Grid()
    grid.set = lambda x, y, z, b, over=True: out.setdefault((round(x), round(y), round(z)), b)
    for ring, (near, far, step) in enumerate(((66, 150, 10), (150, 330, 20))):
        for x in range(C - far, C + far, step):
            for z in range(C - far, C + far, step):
                px, pz = x + rng.uniform(-4, 4), z + rng.uniform(-4, 4)
                d = math.hypot(px - C, pz - C)
                if not near < d < far:
                    continue
                y = G - 17 + 10 * spawn._noise(px, pz, 40, 20) + (d - 66) * 0.05
                r = (7.5 if ring == 0 else 14) * rng.uniform(0.85, 1.2)
                spawn.blob(grid, px, y, pz, r, r * 0.6, r, rng, hang=0)
    out = {p: b for p, b in out.items() if any((p[0] + a, p[1] + h, p[2] + c) not in out for a, h, c in
                                               ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, -1)))}
    kept.write_bytes(pickle.dumps(out))
    return out


def light(sun_from, colour, strength, angle, sky, sky_strength) -> None:
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.color, sun.data.angle = strength, colour, math.radians(angle)
    x, y, z = sun_from
    import mathutils
    sun.rotation_euler = mathutils.Vector((-x, z, -y)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(sun)
    world = bpy.context.scene.world or bpy.data.worlds.new("w")
    bpy.context.scene.world = world
    world.use_nodes = True
    t = world.node_tree
    t.nodes.clear()
    coord, sep, ramp, bg, out = (t.nodes.new(k) for k in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ",
                                 "ShaderNodeValToRGB", "ShaderNodeBackground", "ShaderNodeOutputWorld"))
    t.links.new(coord.outputs["Generated"], sep.inputs[0])
    t.links.new(sep.outputs["Z"], ramp.inputs[0])
    t.links.new(ramp.outputs[0], bg.inputs[0])
    t.links.new(bg.outputs[0], out.inputs[0])
    bg.inputs[1].default_value = sky_strength
    stops = ramp.color_ramp.elements
    while len(stops) < len(sky):
        stops.new(0.5)
    for stop, (pos, c) in zip(stops, sky, strict=True):
        stop.position, stop.color = pos, (*[v ** 2.2 for v in blocks.rgb(c)], 1)


def camera(eye, target, lens, shift=(0, 0)) -> None:
    import mathutils
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    e, t = (mathutils.Vector((p[0], -p[2], p[1])) for p in (eye, target))
    cam.location = e
    cam.rotation_euler = (t - e).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens, cam.data.clip_end = lens, 3000
    cam.data.shift_x, cam.data.shift_y = shift
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam


GOLDEN = dict(sun_from=(-0.75, 0.62, 0.7), colour=(1.0, 0.80, 0.55), strength=5.2, angle=1.2,
              sky=((0.0, "#ffe9bd"), (0.14, "#ffd9a6"), (0.36, "#9fdde0"), (0.8, "#3f9fcf")), sky_strength=0.75)
DUSK = dict(sun_from=(0.8, 0.34, -0.5), colour=(1.0, 0.46, 0.34), strength=2.6, angle=2.5,
            sky=((0.0, "#ff9a6b"), (0.2, "#e0637a"), (0.42, "#6b4a9b"), (0.9, "#1b2350")), sky_strength=0.5)

SHOTS = {
    "hero": dict(eye=(C, G + 11, C + 50), target=(C, G + 11, C - 40), lens=27, shift=(0, 0.15)),
    "phone": dict(eye=(C, G + 12, C + 56), target=(C, G + 12, C - 40), lens=40, shift=(0, 0.14)),
    "gate": dict(eye=(C + 9, G + 4, C - 12), target=(C - 2, G + 14, C - 40), lens=24),
    "market": dict(eye=(C - 1, G + 4, C + 21), target=(C + 25, G + 10, C + 1), lens=22),
    "tree": dict(eye=(C + 2, G + 4, C + 14), target=(C - 25, G + 24, C - 3), lens=22),
    "plaza": dict(eye=(C + 4, G + 6, C + 44), target=(C - 2, G + 14, C - 20), lens=26),
    "top": dict(eye=(C, G + 170, C + 1), target=(C, G, C), lens=40),
}
NEAR = {"gate", "market", "tree"}      # shots with nothing of the jungle beyond in them


def setup(w: int, h: int, samples: int, clear: bool = False) -> None:
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device, s.cycles.samples, s.cycles.use_denoising = "CPU", samples, True
    s.cycles.max_bounces, s.cycles.transparent_max_bounces = 5, 4
    s.cycles.use_adaptive_sampling = True
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.film_transparent = clear
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.exposure = 0.35


def render(out: str) -> None:
    s = bpy.context.scene
    s.render.filepath = str(Path(out).resolve())
    s.render.image_settings.color_mode = "RGBA"
    bpy.ops.render.render(write_still=True)


def main() -> None:
    args = sys.argv[sys.argv.index("--") + 1:]
    shot, out = args[0], args[1]
    dusk = "dusk" in args
    w, h, samples = [int(v) for v in args[2:] if v.isdigit()] or (1280, 720, 24)
    if dusk:
        HAZE.update(colour="#a4527e", near=60)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    setup(w, h, samples)
    mats = materials()
    cells = spawn.design().blocks
    add_grid(cells, mats, "spawn")
    if shot not in NEAR:
        add_grid(jungle_around(cells), mats, "around")
    light(**DUSK if dusk else GOLDEN)
    camera(**SHOTS[shot])
    render(out)


if __name__ == "__main__":
    main()
