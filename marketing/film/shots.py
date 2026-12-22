wait_in()
print(client.order("state"))
rcon(f"op {NAME}")
rcon(f"gamemode spectator {NAME}")
rcon("gamerule advance_time false")
rcon("gamerule advance_weather false")
rcon("time set 2000")
rcon("weather clear")
rcon("forceload add -80 -80 80 80")
time.sleep(5)
rcon("execute positioned 0 0 0 positioned over motion_blocking_no_leaves run summon marker ~ ~ ~ {Tags:[\"probe\"]}")
where = rcon("data get entity @e[type=marker,tag=probe,limit=1] Pos")
x, y, z = (float(v) for v in re.findall(r"(-?[\d.]+)d", where))
y = max(y, 80)
rcon("locate biome minecraft:jungle")
rcon(f"tp {NAME} {x} {y + 40} {z + 70} 180 30")
rcon(f"execute as {NAME} positioned {x} {y} {z} run function monkey:spawn/build")
time.sleep(25)
settle(40)
rcon("datapack list")
P = (x, y, z)


def at(dx, dy, dz, yaw, pitch, fov=60):
    return [P[0] + dx, P[1] + dy, P[2] + dz, yaw, pitch, fov]


client.order("hud", on=False)
views = {
    "south": at(0, 34, 78, 180, 20, 60), "gate": at(0, 5, -8, 180, -8, 70), "plaza": at(14, 4, 26, 150, -4, 70),
    "tree": at(6, 6, 18, 118, -22, 75), "hall": at(8, 5, 4, -100, -6, 70), "top": at(0, 110, 1, 180, 89, 60),
    "east": at(80, 40, 40, 118, 22, 55),
}
for name, view in views.items():
    client.order("view", path=[[0, *view]])
    settle(20)
    client.still(f"view-{name}.png")
take("test-orbit", 3, path=[[0, *at(-60, 40, 60, 225, 25)], [3, *at(50, 26, 66, 143, 16)]])
rcon(f"gamemode survival {NAME}")
rcon(f"tp {NAME} {x} {y + 1} {z + 14} 180 0")
client.order("hud", on=True)
client.order("view", path=None)
settle()
client.still("hud.png")
for command in ("shop", "ah", "tags", "balance", "help"):
    client.order("cmd", text=command)
    time.sleep(2.5)
    client.still(f"menu-{command}.png")
    print(client.order("state"))
    client.order("close")
    time.sleep(0.5)
rcon("swing " + NAME)
rcon("summon mannequin ~ ~ ~")
