"""The thief: a small voxel monkey in a mask, off with somebody's heart. Built from boxes of coloured cells and posed
joint by joint, so every picture of it is the same monkey.

    python marketing/art/monkey.py -- <pose> <out.png> [width height samples]
"""
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "tools")]
import blocks  # noqa: E402
import spawn  # noqa: E402

FUR, FUR2, DARK, SKIN, SKIN2 = "#7d4a28", "#935a31", "#4c2b18", "#e9b98a", "#d69c69"
MASK, MASK2, EYE, PUPIL, HEART, HEART2, HEARTD = "#26304a", "#35426a", "#fff8e6", "#15181f", "#f0453d", "#ff8f86", "#b3261f"
BELT, GOLD, MOUTH = "#33241a", "#f2b92f", "#4a1d16"
CELL = 0.1


def box(w, h, d, paint):
    """Cells of a w x h x d box, centred on x and z, standing on y = 0. `paint(x, y, z, front)` names the colour."""
    return {(x - w / 2 + 0.5, y + 0.5, z - d / 2 + 0.5): paint(x, y, z)
            for x in range(w) for y in range(h) for z in range(d)
            if x in (0, w - 1) or y in (0, h - 1) or z in (0, d - 1)}


def fur(rng, main=FUR, light=FUR2):
    return lambda x, y, z: light if rng.random() < 0.22 else main


def head(rng, look):
    w, h, d = 14, 12, 11
    coat = fur(rng)
    cells = box(w, h, d, coat)

    def front(x, y, colour, out=0):
        cells[x - w / 2 + 0.5, y + 0.5, d / 2 - 0.5 + out] = colour
    for x in range(2, 12):                                     # the face plate, heart-shaped over the brow
        for y in range(0, 9):
            if y < 8 or x not in (2, 6, 7, 11):
                front(x, y, SKIN)
    for x in range(-1, w + 1):                                 # the mask, right round the head
        for y in (5, 6, 7):
            for z in range(-1, d + 1):
                if x in (-1, w) or z in (-1, d):
                    if not (x in (-1, w) and z in (-1, d)):
                        cells[x - w / 2 + 0.5, y + 0.5, z - d / 2 + 0.5] = MASK if y < 7 else MASK2
    for left in (3, 8):
        for x in range(left, left + 3):
            for y in (5, 6, 7):
                front(x, y, EYE if not (y == 7 and x == (left if left > 6 else left + 2)) else MASK2, 1)
        px = left + (1 if look == 0 else 2 if look > 0 else 0)
        for y in (5, 6):
            front(px, y, PUPIL, 1)
    for x in range(3, 11):                                     # the muzzle, and a crooked grin
        for y in range(0, 5):
            for out in (1, 2, 3):
                if out < 3 or 0 < y < 4 or 3 < x < 10:
                    front(x, y, SKIN2 if y == 0 else SKIN, out)
    for x, y in ((4, 2), (5, 1), (6, 1), (7, 1), (8, 1), (9, 2), (9, 3)):
        front(x, y, MOUTH, 3)
    front(8, 2, EYE, 3)
    front(6, 4, DARK, 3), front(7, 4, DARK, 3)
    for side in (-1, 1):                                       # ears
        for y in range(3, 9):
            for z in range(-2, 3):
                for out in (0, 1, 2):
                    if (y in (3, 8) and z in (-2, 2)) or (out == 2 and y in (3, 8)):
                        continue
                    inner = 4 <= y <= 7 and -1 <= z <= 2 and out == 2
                    cells[side * (w / 2 + 0.5 + out), y + 0.5, z + 0.5] = SKIN2 if inner else FUR
    for x, y, z in ((6, 12, 6), (7, 12, 6), (6, 12, 5), (7, 12, 5), (7, 13, 5), (8, 13, 4), (5, 12, 5), (8, 12, 4), (8, 14, 3)):
        cells[x - w / 2 + 0.5, y + 0.5, z - d / 2 + 0.5] = FUR2
    return cells


def heart():
    out = {}
    ink = {"X": HEART, "H": HEART2, "D": HEARTD}
    for row, line in enumerate(spawn.HEART.strip().splitlines()):
        for col, c in enumerate(line):
            if c != ".":
                deep = 1 + (0 < col < 8 and 0 < row < 6)
                for z in range(-deep, deep + 1):
                    out[col - 4, 7.5 - row, z] = ink[c]
    return out


def parts(pose, rng):
    """(cells, size of a cell, joint in the body's space, turn in degrees) for every piece."""
    coat = fur(rng)
    body = box(9, 11, 7, lambda x, y, z: SKIN if z == 6 and 1 < x < 7 and 2 < y < 10 else
               BELT if y in (1, 2) else coat(x, y, z))
    for x in (-1, 0, 1):
        for y in (1, 2):
            body[x, y + 0.5, 4] = GOLD
    limb = box(4, 11, 4, lambda x, y, z: SKIN if y < 3 else coat(x, y, z))
    limb = {(x, y - 11, z): c for (x, y, z), c in limb.items()}
    leg = box(4, 9, 4, coat)
    leg = {(x, y - 9, z): c for (x, y, z), c in leg.items()}
    leg.update({(x, y - 10, z + 1.5): SKIN for x, y, z in box(5, 2, 7, coat)})
    out = [
        (body, 1, (0, 0, 0), (0, 0, 0)), (head(rng, pose.get("look", 0)), 1, (0, 11, 1), pose["head"]),
        (limb, 1, (6.6, 10, 0), pose["left"]), (limb, 1, (-6.6, 10, 0), pose["right"]),
        (leg, 1, (2.6, 1, 0), pose["left_leg"]), (leg, 1, (-2.6, 1, 0), pose["right_leg"]),
    ]
    tail, at, turn = {}, Vector((0, 2, -4)), 0.0
    for i in range(60):                                        # the tail: out behind, then round on itself
        for x in (-1, 0, 1):
            for y in (-1, 0, 1):
                if abs(x) + abs(y) < (2 if i < 52 else 1.5):
                    tail[at.x + x, round(at.y + y, 1), round(at.z, 1)] = SKIN2 if i > 54 else FUR if i % 7 else FUR2
        a = math.radians(turn)
        at += Vector((0.05, math.sin(a), -math.cos(a))) * 0.8
        turn += pose.get("curl", 3.2) + i * 0.11
    out.append((tail, 1, (0, 0, 0), (0, 0, 0)))
    for i, (a, b) in enumerate(pose.get("knot", ((168, 20), (190, 6)))):   # the mask's two loose ends
        band = {(x, y, -z): MASK if z % 5 else MASK2 for x in (0,) for y in (0, 1, 2) for z in range(11)}
        out.append((band, 1, (2 * i - 1, 16.5, -5), (180 - a, b, 0)))
    if "heart" in pose:
        out.append((heart(), pose.get("heart_size", 1.35), *pose["heart"]))
    return out


POSES = {
    "run": dict(lean=(16, 0, 0), head=(-10, 14, -6), look=1, left=(-24, 0, 52), right=(-150, 0, 26),
                left_leg=(-62, 0, 0), right_leg=(48, 0, 0), heart=((11, 0, 3), (0, 6, -14)), heart_size=1.15, curl=3.6),
    "sit": dict(lean=(-4, 0, 0), head=(2, -10, 8), look=-1, left=(-52, 0, 4), right=(-52, 0, -4),
                left_leg=(-80, 0, 16), right_leg=(-80, 0, -16), heart=((0, 4, 8), (-8, 0, 0)), heart_size=1, curl=4),
    "shrug": dict(lean=(0, 0, 0), head=(0, 0, 14), look=-1, left=(-30, 0, 62), right=(-30, 0, -62),
                  left_leg=(0, 0, -6), right_leg=(0, 0, 6), curl=4.4),
}


def material():
    m = bpy.data.materials.new("monkey")
    m.use_nodes = True
    t = m.node_tree
    bsdf = t.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.75
    bsdf.inputs["Specular IOR Level"].default_value = 0.25
    attr = t.nodes.new("ShaderNodeAttribute")
    attr.attribute_name = "ink"
    t.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def cells_mesh(cells, name, m):
    """One mesh from cells of any (fractional) places; a side against another cell is left out."""
    taken = {tuple(round(v * 2) for v in p) for p in cells}
    verts, faces, inks = [], [], []
    for (x, y, z), c in cells.items():
        for axis in range(3):
            for s in (-1, 1):
                beside = [round(x * 2), round(y * 2), round(z * 2)]
                beside[axis] += 2 * s
                if tuple(beside) in taken:
                    continue
                u, v = [a for a in range(3) if a != axis]
                quad = []
                for du, dv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    p = [x, y, z]
                    p[axis] += s * 0.5
                    p[u] += du * 0.5
                    p[v] += dv * 0.5
                    quad.append((p[0], -p[2], p[1]))
                faces.append(tuple(range(len(verts), len(verts) + 4)))
                verts += quad
                inks.append(c)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    ink = mesh.attributes.new("ink", "FLOAT_COLOR", "FACE")
    for i, c in enumerate(inks):
        ink.data[i].color = (*[v ** 2.2 for v in blocks.rgb(c)], 1)
    mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def turned(degrees):
    x, y, z = (math.radians(v) for v in degrees)
    return Euler((x, -z, y), "XYZ").to_matrix().to_4x4()


def add(pose="run", at=(0, 0, 0), facing=0.0, size=1.0):
    """Stands the monkey in the scene: `at` in blocks (x, y up, z), facing in degrees from south."""
    rng, m, p = random.Random(3), material(), POSES[pose]
    root = Matrix.Translation(Vector((at[0], -at[2], at[1]))) @ Matrix.Rotation(math.radians(facing), 4, "Z") \
        @ Matrix.Scale(CELL * size, 4) @ Matrix.Translation(Vector((0, 0, 10))) @ turned(p["lean"])
    for i, (cells, scale, joint, turn) in enumerate(parts(p, rng)):
        obj = cells_mesh(cells, f"monkey-{i}", m)
        obj.matrix_world = root @ Matrix.Translation(Vector((joint[0], -joint[2], joint[1]))) @ turned(turn) \
            @ Matrix.Scale(scale, 4)


def main() -> None:
    import scene
    args = sys.argv[sys.argv.index("--") + 1:]
    pose, out = args[:2]
    w, h, samples = (int(v) for v in (args[2:] + ["700", "700", "32"][len(args) - 2:]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene.setup(w, h, samples, clear=True)
    add(pose, facing=-28 if pose == "run" else 14)
    scene.light(**{**scene.GOLDEN, "sun_from": (-0.6, 0.8, 0.9), "strength": 3.4, "sky_strength": 0.7})
    scene.camera(eye=(0, 2.3 if pose == "sit" else 1.9, 8.6), target=(0.1, 1.5, 0), lens=62)
    scene.render(out)


if __name__ == "__main__":
    main()
