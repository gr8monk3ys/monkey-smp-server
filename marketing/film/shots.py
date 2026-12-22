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


def ground(x: int, z: int) -> float:
    mc(f'execute positioned {x} 0 {z} positioned over ocean_floor run summon marker ~ ~ ~ {{Tags:["probe"]}}')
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
rcon(f"op {NAME}")
mc(f"gamemode spectator {NAME}")
mc("gamerule advance_time false")
mc("gamerule advance_weather false")
mc("gamerule spawn_mobs false")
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

still("plaza", at(-3, 4.5, 33, 183, -5, 70), 1000)
still("gate", at(0, 5, -8, 180, -14, 70))
still("market", at(2, 5, 16, -118, -4, 70))
still("tree", at(8, 5, 20, 120, -20, 75))
still("above", at(30, 38, 62, 154, 24, 60))
still("mouth", at(0, 3, -66, 0, -2, 70))
still("gate-dusk", at(0, 5, -8, 180, -14, 70), 12700)
still("plaza-dusk", at(-3, 4.5, 33, 183, -5, 70))

# 1. Over the trees to the monkey.
mc("time set 1000")
client.order("view", path=[[0, *at(-46, 58, 150, 196, 14)]])
settle(40)
take("1-arrive", 6, path=[[0, *at(-46, 58, 150, 196, 14)],
                          [3.4, *at(-16, 34, 88, 190, 10)], [6, *at(0, 9, 36, 180, 2)]])
# 2. Round the plaza, among people.
take("2-plaza", 5, path=[[0, *at(17, 4, 25, 142, 4, 65)], [5, *at(-9, 5.5, 26, 196, -4, 65)]])

# 3. Digging: a lit tunnel well below spawn.
mx, my, mz = X + 100, -40, Z
mc(f"tp {NAME} {mx} {my} {mz} 180 0")
time.sleep(6)
mc(f"fill {mx - 7} {my - 5} {mz - 14} {mx + 7} {my + 6} {mz + 6} deepslate")
mc(f"fill {mx - 1} {my} {mz - 4} {mx + 1} {my + 2} {mz + 4} air")
for dx, dy, dz in ((0, 1, -5), (1, 1, -5), (0, 0, -5), (0, 1, -6), (-1, 2, -5), (0, 0, -6), (1, 0, -6)):
    mc(f"setblock {mx + dx} {my + dy} {mz + dz} deepslate_diamond_ore")
mc(f"setblock {mx - 1} {my + 1} {mz - 3} wall_torch[facing=east]")
mc(f"setblock {mx + 1} {my + 1} {mz + 1} wall_torch[facing=west]")
mc(f"clear {NAME}")
mc(f"give {NAME} diamond_pickaxe[enchantments={{efficiency:5,fortune:3}}]")
mc(f"give {NAME} diamond_sword")
mc(f"give {NAME} torch 24")
mc(f"tp {NAME} {mx + 0.5} {my} {mz - 1.6} 180 14")
mc(f"gamemode survival {NAME}")
mc(f"recipe give {NAME} *")
time.sleep(8)
client.order("cmd", text="newbie disable")
client.order("view", path=None)
client.order("hud", on=True)
client.order("hold", slot=0)
client.order("grab")
settle()
take("3-dig", 4, look=[[0, 180, 6], [1.0, 180, 6], [1.5, 180, 32], [2.4, 180, 32], [2.9, 206, 6], [4, 206, 6]],
     cues={6: [{"op": "key", "name": "keyAttack", "down": True}],
           74: [{"op": "key", "name": "keyAttack", "down": False}]})
print(client.order("state"), mc(f"clear {NAME} diamond 0"))

# 4. Selling, and the shop.
mc(f"give {NAME} diamond 11")
mc(f"tp {NAME} {P[0] + 6} {P[1] + 1} {P[2] + 14} -112 -3")
settle(20)
client.order("cmd", text="shop")
time.sleep(2)
client.still("still-shop.png")
take("4-shop", 5, mouse=[[0, 13], [0.8, 28], [1.5, 28], [2.4, 16], [3.2, 12], [5, 12]],
     cues={28: [{"op": "click", "slot": 28}]})
client.still("still-ores.png")
client.order("close")
time.sleep(1)
take("5-sell", 3, look=[[0, -112, -3], [3, -106, -4]], cues={8: [{"op": "cmd", "text": "sellall"}]})
client.still("still-sold.png")
client.order("cmd", text="help")
time.sleep(1.5)
client.still("still-help.png")

# 5. The auction house, with other people's things in it.
sellers = {"Rook": (("netherite_sword[enchantments={sharpness:5}]", 48000),
                    ("totem_of_undying", 12500), ("elytra", 95000), ("golden_apple 16", 3200)),
           "Juniper": (("diamond_chestplate[enchantments={protection:4}]", 9800),
                       ("ender_pearl 16", 2400), ("shulker_box", 6000), ("diamond 32", 3100), ("beacon", 30000)),
           "Moss": (("trident", 15000), ("enchanted_golden_apple", 41000), ("obsidian 64", 900),
                    ("experience_bottle 64", 5200), ("netherite_ingot 2", 18500))}
bots = {name: Bot(name) for name in sellers}
for name, lots in sellers.items():
    rcon(f"eco give {name} 100000")
    mc(f"tp {name} {P[0]} {P[1] + 1} {P[2] + 30}")
    for item, price in lots:
        mc(f"item replace entity {name} hotbar.0 with {item}")
        time.sleep(0.6)
        bots[name](f"chat /ah sell {price}")
        time.sleep(1.6)
        bots[name]("window")
        time.sleep(1)
client.order("cmd", text="ah")
time.sleep(2)
client.still("still-ah.png")
take("6-auction", 4, mouse=[[0, 0], [1.2, 2], [2.2, 2], [3, 5], [4, 5]])
client.order("close")
mc(f"tp Juniper {P[0] + 30} {P[1] + 1} {P[2]}")
mc(f"tp Moss {P[0] + 31} {P[1] + 1} {P[2]}")

# 6. Out through the mouth at sundown.
mc("time set 12500")
client.order("hud", on=False)
mc(f"tp {NAME} {P[0]} {P[1] + 1} {P[2] - 22} 180 -8")
settle(20)
client.order("grab")
take("7-leave", 5, look=[[0, 180, -16], [2, 180, -8], [5, 180, 0]],
     cues={0: [{"op": "key", "name": "keyUp", "down": True}, {"op": "key", "name": "keySprint", "down": True}],
           98: [{"op": "key", "name": "keyUp", "down": False}, {"op": "key", "name": "keySprint", "down": False}]})

# 7. The fight.
FX, FZ = find("plains")
mc(f"gamemode spectator {NAME}")
mc(f"tp {NAME} {FX} 140 {FZ}")
time.sleep(12)
FY = ground(FX, FZ)
mc("time set 12000")
for who, dz, yaw in ((NAME, 5, 180), ("Rook", 0, 0)):
    mc(f"tp {who} {FX + 0.5} {FY + 1} {FZ + dz + 0.5} {yaw} 0")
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
client.still("still-fight.png")
bots["Rook"]("rate 0.1")
hits = [16, 32, 48, 62, 76, 90, 104]
cues = {t: [{"op": "attack", "name": "Rook"}] for t in hits}
cues[0] = [{"op": "key", "name": "keyUp", "down": True}]
cues[8] = [lambda: bots["Rook"]("swing")]
cues[24] = [lambda: bots["Rook"]("walk 1"), f"{MC}damage {NAME} 5 player_attack by Rook"]
cues[56] = [lambda: bots["Rook"]("swing"), f"{MC}damage {NAME} 4 player_attack by Rook"]
take("8-fight", 9, look=[[0, 180, 4], [9, 180, 6]], cues=cues)
client.order("key", name="keyUp", down=False)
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
mc("worldborder set 210")
client.order("view", path=[[0, *at(-70, 74, 92, 217, 34)]])
settle(40)
mc("worldborder set 70 90")
take("9-border", 5, path=[[0, *at(-70, 74, 92, 217, 34)], [5, *at(-52, 66, 84, 212, 36)]])
mc("worldborder set 6000")

# 9. The gate at night, for the last card.
mc("time set 13400")
client.order("view", path=[[0, *at(0, 5, 2, 180, -13, 70)]])
settle(30)
take("10-end", 7, path=[[0, *at(0, 5, 2, 180, -13, 70)], [7, *at(0, 5, -5, 180, -15, 70)]])
