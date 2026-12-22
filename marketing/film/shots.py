wait_in()
client.order("close")
rcon(f"op {NAME}")
rcon(f"minecraft:gamemode spectator {NAME}")
rcon("minecraft:gamerule advance_time false")
rcon("minecraft:gamerule advance_weather false")
rcon("minecraft:gamerule respawn_radius")
rcon("minecraft:time set 1500")
rcon("minecraft:weather clear")
found = rcon("minecraft:locate biome minecraft:jungle")
X, Z = (int(v) for v in re.search(r"\[(-?\d+), [-~\d]+, (-?\d+)\]", found).groups())
rcon(f"minecraft:worldborder center {X} {Z}")
rcon(f"minecraft:tp {NAME} {X} 160 {Z + 60} 180 30")
time.sleep(12)
rcon(f"minecraft:forceload add {X - 70} {Z - 70} {X + 70} {Z + 70}")
time.sleep(8)
heights = []
for dx in (-40, 0, 40):
    for dz in (-40, 0, 40):
        rcon(f"minecraft:execute positioned {X + dx} 0 {Z + dz} positioned over ocean_floor run "
             'summon marker ~ ~ ~ {Tags:["probe"]}')
        where = rcon("minecraft:data get entity @e[type=marker,tag=probe,limit=1] Pos")
        heights.append(float(re.findall(r"(-?[\d.]+)d", where)[1]))
        rcon("minecraft:kill @e[type=marker,tag=probe]")
Y = max(70, round(sorted(heights)[4]) + 4)
print("heights", heights, "spawn at", X, Y, Z)
rcon(f"minecraft:execute as {NAME} positioned {X} {Y} {Z} run function monkey:spawn/build")
time.sleep(25)
rcon("minecraft:kill @e[type=item]")
settle(60)
client.order("close")
P = (X + 0.5, Y, Z + 0.5)


def at(dx, dy, dz, yaw, pitch, fov=60):
    return [P[0] + dx, P[1] + dy, P[2] + dz, yaw, pitch, fov]


client.order("hud", on=False)
FACES = "steve alex ari efe kai makena noor sunny zuri".split()
for i, who in enumerate(FACES):
    rcon(f"minecraft:summon mannequin {P[0] - 8 + i * 2} {P[1] + 1} {P[2] + 18} "
         f'{{Rotation:[0f,0f],immovable:1b,hide_description:1b,profile:{{texture:"entity/player/wide/{who}",model:"wide"}}}}')
views = {
    "south": at(0, 34, 78, 180, 20, 60), "gate": at(0, 5, -8, 180, -14, 70), "plaza": at(0, 5, 34, 180, -4, 70),
    "tree": at(6, 6, 18, 118, -22, 75), "hall": at(4, 5, 14, -118, -4, 70), "top": at(0, 110, 1, 180, 89, 60),
    "east": at(80, 40, 40, 118, 22, 55), "cast": at(0, 2.4, 24, 180, 8, 60), "out": at(0, 4, -62, 0, -6, 70),
}
for name, view in views.items():
    client.order("view", path=[[0, *view]])
    settle(20)
    client.still(f"view-{name}.png")
rcon("minecraft:time set 12900")
client.order("view", path=[[0, *views["gate"]]])
settle(20)
client.still("view-gate-dusk.png")

# The fight, tried out: a second player from an older client, both out of newbie protection, the same-address rule off.
rcon("minecraft:time set 1500")
bot = Bot("Rook")
rcon(f"minecraft:gamemode survival {NAME}")
for who, x, turn in ((NAME, 0, 180), ("Rook", 0, 0)):
    rcon(f"minecraft:tp {who} {P[0] + x} {P[1] + 1} {P[2] + (-50 if who == 'Rook' else -47)} {turn} 0")
rcon(f"minecraft:give {NAME} diamond_sword")
client.order("cmd", text="newbie disable")
bot("chat /newbie disable")
time.sleep(2)
client.order("view", path=None)
client.order("hud", on=True)
settle()
client.still("fight-0.png")
for i in range(14):
    client.order("attack", name="Rook")
    time.sleep(0.8)
client.still("fight-1.png")
print(client.order("state"))
rcon(f"minecraft:attribute {NAME} max_health get")
time.sleep(1)
print(bot.said())
rcon("minecraft:list")
