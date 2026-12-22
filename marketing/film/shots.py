"""The shots, in the order they are filmed.

    python3 shots.py <server folder> <output folder>
"""
import json
import math
import re
import time

from direct import NAME, SERVER, Bot, client, rcon, settle, take, wait_in

MC = "minecraft:"


def mc(command: str) -> str:
    return rcon(MC + command)


def ground(x: int, z: int, kind: str = "ocean_floor") -> float:
    for _ in range(60):                         # the land there may still be loading
        if "not loaded" not in mc(f'execute positioned {x} 0 {z} positioned over {kind} run '
                                  'summon marker ~ ~ ~ {Tags:["probe"]}'):
            break
        time.sleep(1)
    y = float(re.findall(r"(-?[\d.]+)d", mc("data get entity @e[type=marker,tag=probe,limit=1] Pos"))[1])
    mc("kill @e[type=marker,tag=probe]")
    return y


def find(biome: str) -> tuple[int, int]:
    x, z = re.search(r"\[(-?\d+), [-~\d]+, (-?\d+)\]", mc(f"locate biome minecraft:{biome}")).groups()
    return int(x), int(z)


def stand_in(skin: str, x, y, z, yaw=0.0, tags="", hand="", name="") -> None:
    held = f',equipment:{{mainhand:{{id:"minecraft:{hand}",count:1}}}}' if hand else ""
    shown = f',CustomName:"{name}",CustomNameVisible:1b' if name else ""
    mc(f'summon mannequin {x:.2f} {y:.2f} {z:.2f} {{Rotation:[{yaw}f,0f],immovable:1b,hide_description:1b,'
       f'Tags:["cast",{tags}],profile:{{texture:"entity/player/wide/{skin}",model:"wide"}}{held}{shown}}}')


# --- set up: the clock stopped, the film's own data pack for the walking stand-ins, the spawn in a jungle
wait_in()
time.sleep(4)
client.order("close")
client.order("cmd", text="newbie disable")
rcon(f"op {NAME}")
mc(f"gamemode spectator {NAME}")
mc("gamerule advance_time false")
mc("gamerule advance_weather false")
mc("gamerule spawn_mobs false")
mc("gamerule show_advancement_messages false")
mc("time set 1000")
mc("weather clear")
level = re.search(r"^level-name=(.*)$", (SERVER / "server.properties").read_text(), re.M).group(1)
walk = SERVER / level / "datapacks" / "film" / "data"
for path, text in {
    "../pack.mcmeta": json.dumps({"pack": {"description": "film", "min_format": 88, "max_format": 999}}),
    "minecraft/tags/function/tick.json": json.dumps({"values": ["film:walk"]}),
    "film/function/walk.mcfunction": "execute as @e[type=mannequin,tag=ring] at @s run tp @s ^ ^ ^0.17 ~0.62 ~\n"
                                     "execute as @e[type=mannequin,tag=back] at @s run tp @s ^ ^ ^0.17 ~-0.62 ~\n"
                                     "execute as @e[type=mannequin,tag=line] at @s run tp @s ^ ^ ^0.2 ~ ~\n",
}.items():
    (walk / path).parent.mkdir(parents=True, exist_ok=True)
    (walk / path).write_text(text)

X, Z = find("jungle")
mc(f"worldborder center {X} {Z}")
mc(f"tp {NAME} {X} 160 {Z + 60} 180 30")
time.sleep(12)
mc(f"forceload add {X - 70} {Z - 70} {X + 70} {Z + 70}")
time.sleep(8)
Y = max(70, round(sorted(ground(X + dx, Z + dz) for dx in (-40, 0, 40) for dz in (-40, 0, 40))[4]) + 4)
mc(f"execute as {NAME} positioned {X} {Y} {Z} run function monkey:spawn/build")
time.sleep(25)
mc("kill @e[type=item]")
mc("reload")
mc('datapack enable "file/film"')
settle(60)
client.order("close")
P = (X + 0.5, Y, Z + 0.5)


def at(dx, dy, dz, yaw, pitch, fov=60):
    return [P[0] + dx, P[1] + dy, P[2] + dz, yaw, pitch, fov]


def still(name: str, view, clock=None) -> None:
    if clock is not None:
        mc(f"time set {clock}")
    client.order("view", path=[[0, *view]])
    settle(20)
    client.still(f"still-{name}.png")


client.order("hud", on=False)

# --- the cast: some stand at the stalls, some walk the ring round the pool
WALKERS = (("steve", 10, "ring", ""), ("ari", 75, "back", "iron_pickaxe"), ("kai", 130, "ring", ""),
           ("zuri", 200, "ring", "diamond_sword"), ("sunny", 245, "back", ""), ("makena", 320, "ring", "bread"),
           ("noor", 290, "back", ""))
for skin, a, way, hand in WALKERS:
    r = 15.7
    x, z = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
    stand_in(skin, P[0] + x, P[1] + 1, P[2] + z, a if way == "ring" else a + 180, f'"{way}"', hand)
STANDERS = (("alex", 15.5, 14.5, -45, "emerald"), ("efe", 14, 16.5, -30, ""), ("makena", -12, 17, 40, "wheat"),
            ("steve", 22, 2, -90, ""), ("sunny", 21, -4, -100, "gold_ingot"), ("kai", 24, -1, 90, ""),
            ("zuri", -4, 27, 160, ""), ("ari", -2.4, 28, 110, "iron_sword"))
for skin, x, z, yaw, hand in STANDERS:
    stand_in(skin, P[0] + x, P[1] + 1, P[2] + z, yaw, '"stand"', hand)
time.sleep(1)

bots = {"Rook": Bot("Rook")}
mc(f"clear {NAME}")
client.order("view", path=None)
# 7. The fight.
FX, FZ = find("plains")
mc(f"gamemode spectator {NAME}")
mc(f"tp {NAME} {FX} 140 {FZ}")
time.sleep(12)


def flattest() -> tuple[int, int, float]:
    """The flattest dry ground within sight: the same height 7 blocks each way, and no water or tree over it."""
    best = (999.0, FX, FZ, 64.0)
    for x in range(FX - 80, FX + 81, 20):
        for z in range(FZ - 80, FZ + 81, 20):
            y = ground(x, z)
            if y < 63 or ground(x, z, "motion_blocking") != y:
                continue
            rough = sum(abs(ground(x + dx, z + dz, "motion_blocking") - y)
                        for dx, dz in ((0, 7), (0, -7), (5, 0), (-5, 0)))
            best = min(best, (rough, x, z, y))
            if rough == 0:
                break
    return best[1:]


FX, FZ, FY = flattest()
mc(f"tp {NAME} {FX} 100 {FZ}")
settle(20)
mc("time set 11600")
for who, dz, yaw in ((NAME, 3.2, 180), ("Rook", 0, 0)):
    mc(f"tp {who} {FX + 0.5} {FY} {FZ + dz + 0.5} {yaw} 0")
mc("attribute Rook knockback_resistance base set 0.75")
mc(f"gamemode survival {NAME}")
for who in (NAME, "Rook"):
    mc(f"clear {who}")
    mc(f"effect clear {who}")
    sword = "netherite_sword[enchantments={sharpness:3}]" if who == NAME else "iron_sword"
    mc(f"item replace entity {who} hotbar.0 with {sword}")
    mc(f"item replace entity {who} armor.chest with iron_chestplate")
    mc(f"item replace entity {who} armor.legs with iron_leggings")
bots["Rook"]("chat /newbie disable")
client.order("hud", on=True)
client.order("hold", slot=0)
client.order("grab")
settle(30)
time.sleep(11)
client.still("still-fight.png")
bots["Rook"]("rate 0.1")
hits = [24, 38, 52, 66, 80, 94, 108]                  # the fifth one usually ends it
cues = {t: [{"op": "attack", "name": "Rook"}] for t in hits}
cues[12] = [lambda: bots["Rook"]("swing"), f"{MC}damage {NAME} 5 player_attack by Rook"]
cues[56] = [lambda: bots["Rook"]("swing"), f"{MC}damage {NAME} 4 player_attack by Rook"]
for start, way, ticks in ((2, "left", 6), (16, "right", 6), (28, "forward", 4), (42, "right", 5), (54, "left", 8),
                          (68, "forward", 4)):          # side to side, and back in after each knock
    cues.setdefault(start, []).append(lambda way=way: bots["Rook"](f"go {way} 1"))
    cues.setdefault(start + ticks, []).append(lambda way=way: bots["Rook"](f"go {way} 0"))
take("8-fight", 9, look=[[0, 180, 4], [9, 180, 6]], cues=cues)
bots["Rook"]("rate 1")
print(client.order("state"), bots["Rook"].said()[-300:])
client.still("still-heart.png")
time.sleep(1)

# 8. The border closes on spawn.
mc("time set 6000")
client.order("hud", on=False)
mc(f"gamemode spectator {NAME}")
mc(f"tp {NAME} {X} {Y + 60} {Z + 60}")
mc("worldborder warning distance 0")
mc("worldborder set 176")                 # the camera starts just outside it
client.order("view", path=[[0, *at(-70, 74, 92, 217, 34)]])
settle(40)
time.sleep(15)
mc("worldborder set 60 120")
take("9-border", 5, path=[[0, *at(-70, 74, 92, 217, 34)], [5, *at(-52, 66, 84, 212, 36)]])
mc("worldborder set 6000")

# 9. The gate at night, for the last card.
mc("time set 13400")
client.order("view", path=[[0, *at(0, 5, -6, 180, -13, 70)]])
settle(30)
take("10-end", 8, path=[[0, *at(0, 5, -6, 180, -13, 70)], [8, *at(0, 5, -13, 180, -17, 70)]])
