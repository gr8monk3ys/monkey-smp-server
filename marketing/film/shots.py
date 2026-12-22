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

bots = {"Rook": Bot("Rook")}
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
mc(f"attribute {NAME} entity_interaction_range base set 4.5")            # so a knock back doesn't make a miss
mc("attribute Rook knockback_resistance base set 0.8")
bots["Rook"]("chat /newbie disable")
client.order("hud", on=True)


def fight() -> bool:
    """One fight, filmed. Whether Rook died in it: now and then a blow lands late and he lives."""
    before = bots["Rook"].said().count("died")
    for who, dz, yaw in ((NAME, 3.0, 180), ("Rook", 0, 0)):
        mc(f"gamemode survival {who}")
        mc(f"tp {who} {FX + 0.5} {FY} {FZ + dz + 0.5} {yaw} 0")
        mc(f"clear {who}")
        mc(f"effect clear {who}")
        mc(f"effect give {who} instant_health 1 5 true")
        sword = "netherite_sword[enchantments={sharpness:3}]" if who == NAME else "iron_sword"
        mc(f"item replace entity {who} hotbar.0 with {sword}")
        mc(f"item replace entity {who} armor.chest with iron_chestplate")
        mc(f"item replace entity {who} armor.legs with iron_leggings")
    client.order("hold", slot=0)
    client.order("grab")
    settle(30)
    time.sleep(22)                              # out of combat, and the chat faded
    client.still("still-fight.png")
    bots["Rook"]("rate 0.1")
    cues = {t: [{"op": "attack", "name": "Rook"}] for t in (24, 38, 56, 80, 94)}         # the fourth ends it
    cues[12] = [lambda: bots["Rook"]("swing"), f"{MC}damage {NAME} 5 player_attack by Rook"]
    cues[48] = [lambda: bots["Rook"]("swing"), f"{MC}damage {NAME} 4 player_attack by Rook"]
    for start, way, ticks in ((2, "left", 6), (16, "right", 6), (28, "forward", 5), (42, "forward", 4),
                              (50, "left", 5), (60, "forward", 6), (70, "right", 5)):  # and back in after each knock
        cues.setdefault(start, []).append(lambda way=way: bots["Rook"](f"go {way} 1"))
        cues.setdefault(start + ticks, []).append(lambda way=way: bots["Rook"](f"go {way} 0"))
    take("8-fight", 9, look=[[0, 180, 4], [9, 180, 6]], cues=cues)
    bots["Rook"]("rate 1")
    time.sleep(3)
    print(client.order("state"), bots["Rook"].said()[-300:])
    return bots["Rook"].said().count("died") > before


if not any(fight() for _ in range(4)):
    raise SystemExit("Rook lived through four fights")
client.still("still-heart.png")
time.sleep(1)

