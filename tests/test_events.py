import json

import events
from repo import REPO

FILES = events.datapack_files()
FUNCTIONS = {k for k in FILES if k.endswith(".mcfunction")}


def fn(path: str) -> str:
    return FILES[f"{events.FN}/{path}.mcfunction"]


def test_arena_lets_nothing_out():
    join, leave, tick = fn("arena/join"), fn("arena/leave"), fn("arena/tick")
    for slots in ("container.* *", "weapon.offhand *"):
        assert f"if items entity @s {slots} run return" in join
    # armor.* includes the body slot, which holds a new player's PvP grace item (tools/rules.py)
    assert "if items entity @s armor.* *[!custom_data~{monkey_grace:{}}] run return" in join
    assert join.index("return") < join.index("tag @s add ev.arena")
    assert "gamemode adventure @s" in join
    assert "clear @s" in leave and "player.cursor" in leave and "gamemode survival @s" in leave
    # drops destroyed every tick, teleports taken out
    assert "kill @e[type=minecraft:item" in tick
    assert "ev.away" in tick
    # kit gear can't be carried out: it is marked and cleared outside the arena, stripped from the ender
    # chest on the way out, and no bundle in the ender chest can hide it; other people's things are left alone
    assert f"clear @a[tag=!ev.arena] {events.KIT_ITEM}" in fn("tick")
    for i in range(27):
        for what in (events.KIT_ITEM, "#minecraft:bundles"):
            assert (f"if items entity @s enderchest.{i} {what} run item replace entity @s "
                    f"enderchest.{i} with minecraft:air") in leave
    assert "if items entity @s enderchest.* #minecraft:bundles run return" in join
    assert join.index("#minecraft:bundles") < join.index("tag @s add ev.arena")
    # in the arena: nothing but kit gear in hand, and nothing that holds items survives a tick
    assert f"clear @a[tag=ev.arena] {events.NOT_KIT_ITEM}" in tick
    assert tick.index(f"kill @e[type=#{events.NS}:holds_items") < tick.index("kill @e[type=minecraft:item")


def test_holds_items_tag_covers_vehicles_and_pack_animals():
    tag = set(json.loads(FILES[f"data/{events.NS}/tags/entity_type/holds_items.json"])["values"])
    assert {"minecraft:chest_minecart", "minecraft:hopper_minecart", "minecraft:oak_chest_boat",
            "minecraft:bamboo_chest_raft", "minecraft:donkey", "minecraft:mule", "minecraft:llama",
            "minecraft:trader_llama"} <= tag


def test_arena_needs_no_mod_on_paper():
    # Season 1 runs on Paper: no Strength SMP mod and no corpses mod, so nothing in the pack touches their
    # scores, items or entities, and nothing tells players about Strength.
    for path in FUNCTIONS:
        body = FILES[path].lower()
        for gone in ("strength_smp", "withdraw_strength", "ev.strength", "player_corpses", "your strength"):
            assert gone not in body, (path, gone)
    assert "arena/strength_sync" not in " ".join(FUNCTIONS)


def test_arena_opens_only_once_staff_say_hearts_are_safe_there():
    # LifeStealZ moves a heart on every kill unless the WorldGuard region it happens in has heartloss deny.
    # The pack can't see WorldGuard, so staff confirm the region once (arena/hearts_safe) before it opens.
    opener, safe = fn("arena/open"), fn("arena/hearts_safe")
    flag = f"execute unless data storage {events.STORE} arena.hearts_safe run return"
    assert flag in opener
    assert opener.index(flag) < opener.index("scoreboard players set #arena ev.state 1")
    assert f"data modify storage {events.STORE} arena.hearts_safe set value 1b" in safe
    assert "heartloss deny" in opener and "heartloss deny" in safe
    assert "hearts don't move" in fn("arena/join").lower()
    assert "hearts don't move" in opener.lower()


def test_rejoining_takes_you_out_of_the_arena_and_takes_raid_flags():
    rejoined = fn("rejoined")
    assert "function monkey:events/arena/leave" in rejoined
    assert "clear @s *[custom_data~{monkey_flag:{}}]" in rejoined
    assert rejoined.index("#raid ev.state") < rejoined.index("clear @s")


def test_kits_follow_the_bans():
    for kit, items in events.KITS.items():
        body = fn(f"arena/kit/{kit}")
        names = [n for n, _ in items + events.FOOD] + list(events.ARMOR.values())
        assert not set(names) & events.BANNED, kit
        gear = [line for line in body.splitlines() if line.startswith(("give ", "item replace"))]
        assert gear and all("[custom_data={monkey_kit:{}}]" in line for line in gear), f"{kit}: every item marked"
        for line in gear:
            assert "[" not in line.replace("[custom_data={monkey_kit:{}}]", ""), f"{kit}: no other components"
        assert "unless entity @s[tag=ev.arena] run return" in body


def test_books_skip_banned_enchantments_and_stay_at_vanilla_max():
    assert not set(events.MAX_LEVEL) & events.NO_BOOK
    for ench, level in events.MAX_LEVEL.items():
        body = fn(f"book/{ench}")
        assert f'"minecraft:{ench}":{level}' in body
        assert "Monkey SMP event reward, Season $(season)" in body
    for banned in events.NO_BOOK:
        assert f"{events.FN}/book/{banned}.mcfunction" not in FILES


def test_anarchy_runs_90_minutes_then_a_10_minute_ceasefire_and_clears_contraband():
    assert [s for _, s, _, _ in events.TIMERS["anarchy"]] == [5400, 600]
    over = fn("anarchy/over")
    for item in ("totem_of_undying", "end_crystal", "enchanted_golden_apple"):
        assert f"clear @a minecraft:{item}" in over
    assert "ender_pearl" not in over
    second = fn("anarchy/second")
    end = "if score #anarchy ev.timer matches ..0 run return run function monkey:events/anarchy"
    assert f"matches 1 {end}/phase2" in second
    assert f"matches 2 {end}/over" in second


def test_flags_survive_being_placed_and_broken():
    for color in events.COLORS:
        table = json.loads(FILES[f"data/minecraft/loot_table/blocks/{color}_banner.json"])
        entry = table["pools"][0]["entries"][0]
        assert entry["name"] == f"minecraft:{color}_banner"
        [copy] = entry["functions"]
        include = copy["include"]
        assert {"minecraft:custom_data", "minecraft:lore", "minecraft:banner_patterns"} <= set(include)
    assert len(events.COLORS) == 16
    stamp = fn("flag/stamp")
    assert '"monkey_flag":{"id":"$(id)","n":$(n)}' in stamp
    assert '"function":"minecraft:set_count","count":1' in stamp


def test_help_lists_only_real_functions():
    assert fn("help").count("suggest_command") == len(events.HELP)


def test_season_lock_freezes_the_world_and_unlock_undoes_it():
    lock, unlock = fn("season/lock").splitlines(), fn("season/unlock").splitlines()
    assert "scoreboard players set #season_locked ev.state 1" in lock
    assert {"gamerule pvp false", "difficulty peaceful", "gamemode adventure @a[gamemode=survival]"} <= set(lock)
    assert {"gamerule pvp true", "difficulty normal", "gamemode survival @a[gamemode=adventure]",
            "scoreboard players set #season_locked ev.state 0"} <= set(unlock)
    # Players who log in while it is locked are caught too.
    assert ("execute if score #season_locked ev.state matches 1 run gamemode adventure @a[gamemode=survival]"
            in fn("second").splitlines())
    # Unlock puts back what server.properties sets.
    props = (REPO.monkey / "defaults" / "server.properties").read_text(encoding="utf-8").splitlines()
    assert "pvp=true" in props and "difficulty=normal" in props


# ---------------------------------------------------------------- the general event timer


def test_the_event_timer_starts_like_the_raid_and_refuses_a_second_one():
    start = fn("timer/start")
    assert start.index("if score #timer ev.state matches 1.. run return") < start.index("$scoreboard")
    # minutes go through a score first and are range-checked before anything changes
    assert "$scoreboard players set #timer_new ev.timer $(minutes)" in start
    assert start.index("matches 1..600 run return") < start.index("timer.name set value")
    assert start.index("timer.name set value") < start.index("scoreboard players set #timer ev.state 1")
    assert "scoreboard players operation #timer ev.timer *= #60 ev.timer" in start
    # the raid's look: boss bar, title, horn; the event counter moves so attendance counts once
    for line in ("bossbar add monkey:timer", "bossbar set monkey:timer players @a", "title @a title",
                 "playsound minecraft:event.raid.horn", "scoreboard players add #event ev.state 1"):
        assert line in start
    # the name only ever reaches players through an nbt component, never as command text outside storage
    macro_lines = [line for line in start.splitlines() if line.startswith("$")]
    assert [line for line in macro_lines if "$(name)" in line] == [
        '$data modify storage monkey:events timer.name set value "$(name)"']
    assert '"nbt":"timer.name"' in start


def test_the_event_timer_counts_down_warns_and_ends_with_event_over():
    assert "execute if score #timer ev.state matches 1.. run function monkey:events/timer/second" in fn("second")
    second = fn("timer/second")
    assert "scoreboard players remove #timer ev.timer 1" in second
    assert " min left" in second and "#timer_min" in second
    for s, words in ((600, "10 minutes"), (300, "5 minutes"), (60, "1 minute")):
        assert f"if score #timer ev.timer matches {s} run tellraw @a" in second and f"{words} left." in second
    assert second.rstrip().endswith("if score #timer ev.timer matches ..0 run return run function "
                                    "monkey:events/timer/over")
    over = fn("timer/over")
    assert "scoreboard players set #timer ev.state 0" in over and "bossbar remove monkey:timer" in over
    assert 'title @a title {"text":"Event over","color":"gold"}' in over
    assert over.index("title @a subtitle") < over.index("title @a title")    # a subtitle shows with the next title
    assert "ui.toast.challenge_complete" in over and "Thanks for playing!" in over
    assert "Cup" not in over                    # Season 1 has no Cup


def test_the_event_timer_can_be_cancelled_or_finished_early():
    stop, finish = fn("timer/stop"), fn("timer/finish")
    for f in (stop, finish):
        assert "unless score #timer ev.state matches 1.. run return" in f
    assert "title @a" not in stop and "bossbar remove monkey:timer" in stop
    assert "function monkey:events/timer/over" in finish
    assert "timer/start" in fn("help") and "timer/finish" in fn("help")


# ---------------------------------------------------------------- King of the Hill (Season 1, weeks 2 and 7)


def test_king_of_the_hill_hill_is_set_where_staff_stand_with_a_bounded_radius():
    hill = fn("koth/set_hill")
    assert "execute unless dimension minecraft:overworld run return" in hill
    for i, axis in enumerate("xyz"):
        assert (f"execute store result storage {events.STORE} koth.{axis} int 1 run data get entity @s Pos[{i}]"
                in hill)
    low, high = events.KOTH_RADIUS
    assert f"unless score #koth_r ev.timer matches {low}..{high} run return" in hill
    assert hill.index(f"matches {low}..{high} run return") < hill.index(f"storage {events.STORE} koth.x")
    assert f"$data modify storage {events.STORE} koth.r set value $(radius)" in hill


def test_king_of_the_hill_starts_only_with_a_hill_and_not_twice():
    start = fn("koth/start")
    no_hill = f"execute unless data storage {events.STORE} koth.x run return"
    running = "execute if score #koth ev.state matches 1.. run return"
    on = "scoreboard players set #koth ev.state 1"
    assert no_hill in start and running in start
    assert start.index(no_hill) < start.index(on) and start.index(running) < start.index(on)
    low, high = events.KOTH_MINUTES
    assert f"unless score #koth_new ev.timer matches {low}..{high} run return" in start
    # a fresh count each time, shown on the sidebar, and a boss bar of its own (the general timer stays free)
    assert "scoreboard players reset * ev.koth" in start
    assert start.index("scoreboard players reset * ev.koth") < start.index(on)
    assert "scoreboard objectives setdisplay sidebar ev.koth" in start
    assert f"bossbar add {events.KOTH_BAR}" in start
    assert events.KOTH_BAR != events.TIMER_BAR
    assert "scoreboard players add #event ev.state 1" in start


def test_king_of_the_hill_counts_living_survival_players_on_the_hill_each_second():
    second, count = fn("koth/second"), fn("koth/count")
    assert f"function monkey:events/koth/count with storage {events.STORE} koth" in second
    line = next(line for line in count.splitlines() if "scoreboard players add @s ev.koth 1" in line)
    # @e, not @a: a dead player lying on the hill doesn't count; spectators, vanished staff and the arena don't
    assert line.startswith("$execute in minecraft:overworld positioned $(x) $(y) $(z) as @e[type=player,")
    assert "distance=..$(r)" in line and "gamemode=survival" in line and "tag=!ev.arena" in line
    assert "scoreboard players remove #koth ev.timer 1" in second
    for s in events.WARNINGS:
        assert f"if score #koth ev.timer matches {s} run tellraw @a" in second
    assert second.rstrip().endswith("execute if score #koth ev.timer matches ..0 run return run function "
                                    "monkey:events/koth/finish")
    assert "execute if score #koth ev.state matches 1.. run function monkey:events/koth/second" in fn("second")


def test_king_of_the_hill_finish_names_whoever_held_it_longest():
    finish = fn("koth/finish")
    assert "scoreboard players set #koth ev.state 0" in finish
    assert f"bossbar remove {events.KOTH_BAR}" in finish
    # the best time across everyone counted, online or not; the online players with it are named
    assert "scoreboard players operation #koth_best ev.timer > * ev.koth" in finish
    assert "execute as @a if score @s ev.koth = #koth_best ev.timer run tag @s add ev.king" in finish
    assert finish.index("tag @s add ev.king") < finish.index('"selector":"@a[tag=ev.king]"')
    assert "tag @a remove ev.king" in finish
    assert finish.rindex("tag @a remove ev.king") > finish.index('"selector":"@a[tag=ev.king]"')
    # nobody stood on it: no winner line
    assert "if score #koth_best ev.timer matches ..0 run return run tellraw @a" in finish
    # the sidebar stays up for staff to read the full result until koth/clear
    assert "setdisplay sidebar" not in finish
    assert "scoreboard objectives setdisplay sidebar" in fn("koth/clear").splitlines()
    assert "scoreboard players reset * ev.koth" in fn("koth/clear")


def test_king_of_the_hill_stop_and_finish_refuse_when_nothing_runs():
    for name in ("koth/stop", "koth/finish_now"):
        assert "execute unless score #koth ev.state matches 1.. run return" in fn(name)
    assert "function monkey:events/koth/finish" in fn("koth/finish_now")
    assert "scoreboard players set #koth ev.state 0" in fn("koth/stop")


def test_king_of_the_hill_is_in_the_staff_help():
    helped = fn("help")
    for name in ("koth/set_hill", "koth/start", "koth/finish_now", "koth/stop", "koth/clear"):
        assert f"/function monkey:events/{name}" in helped
