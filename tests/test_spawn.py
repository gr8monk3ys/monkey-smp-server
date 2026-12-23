"""tools/spawn.py: the Season 1 spawn is whole, walkable, and placed by commands the game accepts."""
import math
import re

import pytest
import spawn

SOLID_FREE = (None, "short_grass", "fern")


@pytest.fixture(scope="module")
def grid():
    return spawn.design()


def test_new_players_arrive_on_solid_ground_with_room_to_stand(grid):
    place = spawn.functions()["place.mcfunction"]
    dz = int(re.search(r"setworldspawn ~ ~1 ~(\d+)", place)[1])
    for dx in range(-2, 3):
        for step in range(-2, 3):
            x, z = spawn.C + dx, spawn.C + dz + step      # respawn_radius is 2
            assert grid.get(x, spawn.GROUND, z), f"no floor at {dx}, {dz + step}"
            assert not grid.get(x, spawn.GROUND + 1, z) and not grid.get(x, spawn.GROUND + 2, z)


def test_the_way_out_runs_from_the_plaza_through_the_monkeys_mouth(grid):
    """A walker going north from the pool never meets a wall: some x within the mouth is open at every step."""
    level = spawn.GROUND
    for z in range(spawn.C - 12, 2, -1):
        steps = [y for x in range(spawn.C - 3, spawn.C + 4) for y in range(level - 2, level + 2)
                 if grid.get(x, y, z) and not grid.get(x, y + 1, z) and not grid.get(x, y + 2, z)]
        if not steps:
            assert spawn.C - z >= spawn.RADIUS - 8, f"blocked {spawn.C - z} blocks out"
            return
        level = min(steps, key=lambda y: abs(y - level))


def test_both_roads_have_stairs_down_from_the_plateaus_edge(grid):
    text = spawn.functions()["place.mcfunction"]
    for way, rise in ((-1, "south"), (1, "north")):
        first = way * (spawn.RADIUS + 1)
        assert grid.get(spawn.C, spawn.GROUND, spawn.C + first - way)          # the road reaches the first step
        assert not grid.get(spawn.C, spawn.GROUND, spawn.C + first)
        steps = re.findall(rf"~(-?\d+) ~(-?\d+) ~\d ~\1 ~\2 \w+_stairs\[facing={rise}\]", text)
        assert [(int(y), int(z)) for y, z in steps] == [(-i, first + way * i) for i in range(spawn.STEPS)]


def test_a_flight_of_stairs_stops_for_good_where_it_meets_the_land():
    """Otherwise a cave or an ore under the jungle floor would start it again, and dig a trench across the road."""
    text = spawn.functions()["place.mcfunction"]
    down = "@e[type=marker,tag=monkey.spawn,tag=monkey.down]"
    fills = [line for line in text.splitlines() if " fill " in line]
    assert len(fills) == 2 * 3 * spawn.STEPS
    assert all(line.startswith(f"execute unless entity {down} run fill ") for line in fills)
    assert text.count(f"tag {down} remove monkey.down") == 2       # each road starts with a clean slate


def test_railings_join_up_and_no_light_hangs_in_the_air(grid):
    """The pieces are placed as they are written, so a fence with no arms would leave gaps a player fits through."""
    blocks = spawn.joined(grid.blocks)
    for (x, y, z), block in blocks.items():
        if "_fence" in block and "_fence" in (blocks.get((x + 1, y, z)) or ""):
            assert "east=true" in block and "west=true" in blocks[x + 1, y, z]
        if block == "lantern":
            assert grid.get(x, y - 1, z), f"nothing under the lantern at {x, y, z}"


def test_every_piece_is_placed_once_and_fits_the_games_limit():
    pieces = spawn.pieces()
    placed = re.findall(r"place template monkey:spawn/p(\d)(\d)(\d)", spawn.functions()["place.mcfunction"])
    assert sorted(placed) == sorted(tuple(map(str, corner)) for corner in pieces)
    assert all(max(max(p) for p in blocks) < 48 for blocks in pieces.values())


def test_the_commands_use_names_this_minecraft_has():
    text = "".join(spawn.functions().values())
    assert "spawnRadius" not in text and "gamerule spawn_radius" not in text    # it's respawn_radius: a wrong
    assert "gamerule respawn_radius 2" in text                                  # name stops the whole function
    regions = re.findall(r"fill(biome)?((?: ~-?\d*){6}) ", text)
    assert len(regions) > 100
    for biome, region in regions:
        x1, y1, z1, x2, y2, z2 = (int(v[1:] or 0) for v in region.split())
        sides = [x2 - x1, y2 - y1, z2 - z1]
        if biome:                                               # the game widens these to whole 4-block cells
            sides = [math.ceil(side / 4) * 4 for side in sides]
        assert math.prod(side + 1 for side in sides) <= 32768
