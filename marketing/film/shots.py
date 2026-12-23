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

still("plaza", at(-3, 4.5, 33, 183, -5, 70), 1000)
still("gate", at(0, 5, -8, 180, -14, 70))
still("market", at(2, 5, 16, -118, -4, 70))
still("tree", at(8, 5, 20, 120, -20, 75))
still("above", at(30, 38, 62, 154, 24, 60))
still("mouth", at(0, 3, -66, 0, -2, 70))
still("outside", at(12, 1, -84, 18, -8, 70))
still("gate-dusk", at(0, 5, -8, 180, -14, 70), 12700)
still("plaza-dusk", at(-3, 4.5, 33, 183, -5, 70))

# 1. Over the trees to the monkey.
mc("time set 1000")
client.order("view", path=[[0, *at(-46, 58, 150, 196, 14)]])
settle(40)
take("1-arrive", 6, path=[[0, *at(-46, 58, 150, 196, 14)],
                          [3.6, *at(5, 40, 84, 183, 13)], [6, *at(0, 9, 36, 180, 2)]])
# 2. Round the plaza, among people.
take("2-plaza", 5, path=[[0, *at(9, 4, 27, 160, -2, 65)], [5, *at(-9, 5.5, 26, 196, -4, 65)]])

# 3. Digging: a lit tunnel well below spawn.
mx, my, mz = X + 100, -40, Z
mc(f"tp {NAME} {mx} {my} {mz} 180 0")
time.sleep(6)
mc(f"fill {mx - 7} {my - 5} {mz - 14} {mx + 7} {my + 6} {mz + 6} deepslate")
mc(f"fill {mx - 1} {my} {mz - 4} {mx + 1} {my + 2} {mz + 4} air")
for dx, dy, dz in ((0, 1, -5), (1, 1, -5), (0, 0, -5), (0, 1, -6), (-1, 2, -5), (0, 0, -6), (1, 0, -6)):
    mc(f"setblock {mx + dx} {my + dy} {mz + dz} deepslate_diamond_ore")
mc(f"setblock {mx - 1} {my + 1} {mz - 3} wall_torch[facing=east]")
mc(f"setblock {mx + 1} {my + 1} {mz - 3} wall_torch[facing=west]")
mc(f"setblock {mx} {my + 2} {mz - 3} light[level=15]")
mc(f"clear {NAME}")
mc(f"give {NAME} diamond_pickaxe[enchantments={{efficiency:5,fortune:3}}]")
mc(f"give {NAME} diamond_sword")
mc(f"give {NAME} torch 24")
mc(f"tp {NAME} {mx + 0.5} {my} {mz - 1.6} 180 14")
mc(f"gamemode survival {NAME}")
mc(f"recipe give {NAME} *")
time.sleep(12)                              # long enough for the chat to fade
client.order("view", path=None)
client.order("hud", on=True)
client.order("hold", slot=0)
client.order("grab")
settle()
take("3-dig", 4, look=[[0, 180, 6], [0.8, 180, 6], [1.1, 180, 30], [1.8, 180, 30], [2.1, 204, 4], [2.8, 204, 4],
                       [3.1, 180, 4], [4, 180, 4]],
     cues={6: [{"op": "key", "name": "keyAttack", "down": True}],
           74: [{"op": "key", "name": "keyAttack", "down": False}]})
print(client.order("state"), mc(f"clear {NAME} diamond 0"))

# 4. Selling, and the shop, as an ordinary player: staff see extra lines in the menus.
rcon(f"deop {NAME}")
mc(f"give {NAME} diamond 11")
mc(f"tp {NAME} {P[0] + 9} {P[1] + 1} {P[2] + 17} -124 -4")
settle(20)
time.sleep(10)
client.order("cmd", text="shop")
time.sleep(2)
client.still("still-shop.png")
take("4-shop", 5, mouse=[[0, 16], [0.4, 16], [0.9, 28], [1.8, 28], [2.4, 18], [5, 18]],
     cues={34: [{"op": "click", "slot": 28}]})
client.still("still-ores.png")
client.order("close")
time.sleep(1)
client.order("hold", slot=3)
take("5-sell", 3, look=[[0, -124, -4], [3, -120, -5]], cues={8: [{"op": "cmd", "text": "sellall hand"}]})
client.still("still-sold.png")
client.order("cmd", text="help")
time.sleep(1.5)
client.still("still-help.png")

# 5. The auction house, with other people's things in it. Five listings each is the server's own limit.
sellers = {"Rook": (("netherite_sword[enchantments={sharpness:5}]", 48000), ("totem_of_undying", 12500),
                    ("elytra", 95000), ("golden_apple 16", 3200), ("trident", 15000)),
           "Juniper": (("diamond_chestplate[enchantments={protection:4}]", 9800), ("ender_pearl 16", 2400),
                       ("shulker_box", 6000), ("diamond 32", 3100), ("beacon", 30000))}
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
take("6-auction", 4, mouse=[[0, 0], [1.2, 0], [1.7, 2], [2.8, 2], [3.2, 4], [4, 4]])
client.order("close")
mc(f"tp Juniper {P[0] + 30} {P[1] + 1} {P[2]}")

# 6. Out through the mouth at sundown, behind two others.
mc("time set 12200")
client.order("hud", on=False)
mc(f"gamemode spectator {NAME}")
for skin, x, z, hand in (("kai", -1.4, -24, "iron_sword"), ("zuri", 1.6, -26.5, "diamond_axe")):
    stand_in(skin, P[0] + x, P[1] + 1, P[2] + z, 180, '"line"', hand)
client.order("view", path=[[0, *at(0, 3.2, -13, 180, -10, 70)]])
settle(20)
take("7-leave", 5, path=[[0, *at(0, 3.2, -13, 180, -12, 70)], [2.4, *at(0, 3, -28, 180, -4, 70)],
                         [5, *at(0, 2.8, -52, 180, 4, 70)]])
mc("kill @e[type=mannequin,tag=line]")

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
