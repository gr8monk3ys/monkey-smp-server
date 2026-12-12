"""Builds the event tooling: the arena, the Anarchy and raid timers, official flags, event books and the Cup.

    python tools/datapacks.py          regenerate it with every other generated pack (--check: only compare)

It writes one generated folder (edit this file, not it):
  package/monkey/datapacks/monkey-events/

docs/SEASONS.md says what each event is and why its rules are what they are; docs/ADMIN.md lists the
commands staff type. Everything here is run by staff with `/function monkey:events/...`, except the
arena, which players join and leave with `/trigger arena`.

Scores (all in the data pack's load function):
  ev.state     #arena / #raid / #anarchy / #timer: 0 off, otherwise the phase; #flags and #event are counters
  ev.timer     seconds left in the running phase of each timer
  rw.events    events a player has turned up to (a retention score, like the wardrobe's rw.*)
  ev.cup       the Season Cup, one entry per faction
"""
import json
from pathlib import Path

from datapacks import NS, function_tag, lines, mcmeta, refuse, say, text
from repo import Repo

DATAPACK = "monkey-events"
FN = f"data/{NS}/function/events"
STORE = f"{NS}:events"   # the command storage that holds the arena's points and the flag being made
# Read by other packs (tools/rules.py, standings.py, drops.py, challenges.py): import these, don't copy the
# strings. datapacks.problems() fails when a pack reads an objective no pack creates, so a rename here that
# misses this pack's own commands is caught.
ARENA_TAG = "ev.arena"   # the players in the event arena
STATE = "ev.state"       # #arena, #raid, #anarchy, #season_locked: what is running
CUP = "ev.cup"
# The modded Season I's Strength scores, read only by tools/standings.py (its faction standings, which start off
# in Season 1). The arena no longer touches them: Season 1 runs on Paper, with no Strength SMP mod.
STRENGTH = "ev.strength"
LEVEL = "Strength_SMP+Strength_Level"
KIT_ITEM = "*[custom_data~{monkey_kit:{}}]"
NOT_KIT_ITEM = "*[!custom_data~{monkey_kit:{}}]"
# LifeStealZ moves a heart on every kill, except inside a WorldGuard region with its heartloss flag denied
# (docs/relaunch/staff-guide.md, "Arena"). The pack can't see WorldGuard, so staff confirm it once.
ARENA_REGION = "arena"

COLORS = ["white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray", "light_gray", "cyan",
          "purple", "blue", "brown", "green", "red", "black"]

# Enchantment books: every 26.2 enchantment at its vanilla maximum, except what the rules ban (B2 enchanted
# maces, B9 Fire Aspect and Flame) and the curses, which are no prize.
MAX_LEVEL = {
    "aqua_affinity": 1, "bane_of_arthropods": 5, "blast_protection": 4, "channeling": 1, "depth_strider": 3,
    "efficiency": 5, "feather_falling": 4, "fire_protection": 4, "fortune": 3, "frost_walker": 2, "impaling": 5,
    "infinity": 1, "knockback": 2, "looting": 3, "loyalty": 3, "luck_of_the_sea": 3, "lunge": 3, "lure": 3,
    "mending": 1, "multishot": 1, "piercing": 4, "power": 5, "projectile_protection": 4, "protection": 4,
    "punch": 2, "quick_charge": 3, "respiration": 3, "riptide": 3, "sharpness": 5, "silk_touch": 1, "smite": 5,
    "soul_speed": 3, "sweeping_edge": 3, "swift_sneak": 3, "thorns": 3, "unbreaking": 3,
}
NO_BOOK = {"fire_aspect", "flame", "breach", "density", "wind_burst", "binding_curse", "vanishing_curse"}

# Arena kits. Everyone gets the same unenchanted iron armor and food; nothing the bans cover (no totems,
# pearls, crystals, enchanted golden apples, enchantments or tipped arrows).
ARMOR = {"armor.head": "iron_helmet", "armor.chest": "iron_chestplate", "armor.legs": "iron_leggings",
         "armor.feet": "iron_boots"}
FOOD = [("cooked_beef", 8), ("golden_apple", 2)]
KITS = {
    "sword": [("iron_sword", 1), ("shield", 1)],
    "archer": [("bow", 1), ("crossbow", 1), ("arrow", 48), ("stone_sword", 1)],
    "axe": [("iron_axe", 1), ("shield", 1)],
    "spear": [("iron_spear", 1), ("shield", 1)],
    "mace": [("mace", 1), ("wind_charge", 8), ("stone_sword", 1)],
}
BANNED = {"totem_of_undying", "ender_pearl", "end_crystal", "enchanted_golden_apple", "tipped_arrow",
          "respawn_anchor", "tnt_minecart"}

# Anarchy's banned items: what staff clear from everyone online when the ceasefire ends (SEASONS.md).
CONTRABAND = ["totem_of_undying", "end_crystal", "enchanted_golden_apple"]

# Timers: each phase is (label, seconds, bossbar color, announcement). The last phase's end runs <name>/over.
TIMERS = {
    "anarchy": [
        ("Anarchy", 90 * 60, "red",
         "Anarchy for 90 minutes: the combat rules and gameplay bans are off. Griefing, cheating and "
         "conduct rules still apply."),
        ("Ceasefire", 10 * 60, "green",
         "Anarchy is over. 10-minute ceasefire: no fighting. Take down your traps and get rid of totems, "
         "end crystals and enchanted golden apples."),
    ],
    "raid": [
        ("Faction Raid", 120 * 60, "yellow",
         "The Faction Raid is on for 2 hours. Flags travel in your inventory only; every rule and ban "
         "applies."),
    ],
}
WARNINGS = (600, 300, 60)   # seconds left in the first phase when everyone is warned

# The general event timer (timer/start {name, minutes}): any event, one at a time, apart from the raid and Anarchy.
# Its name is kept in storage and shown through an nbt text component, so a name never becomes part of a command.
TIMER_BAR = f"{NS}:timer"
TIMER_COLOR = "blue"          # the boss bar's color; the text is aqua
TIMER_MINUTES = (1, 600)      # the staff page checks the same range (tools/staff_events.py)
TIMER_NAME = {"storage": STORE, "nbt": "timer.name"}

# King of the Hill (docs/relaunch/season-1.md, weeks 2 and 7): a small hill outside the safe zone; every second, each
# living survival player within the radius scores a second on ev.koth. Its own clock and boss bar, so the general
# event timer stays free.
KOTH = "ev.koth"
KOTH_BAR = f"{NS}:koth"
KOTH_RADIUS = (3, 16)         # blocks around the hill's centre
KOTH_MINUTES = (5, 120)
KOTH_NAME = {"text": "King of the Hill", "color": "gold"}


def item(name: str) -> str:
    return f"minecraft:{name}"


def kit_item(name: str) -> str:
    """A kit item, marked so it is cleared wherever it turns up outside the arena."""
    return f"minecraft:{name}[custom_data={{monkey_kit:{{}}}}]"


def at_point(prefix: str) -> str:
    """Macro: the overworld position of an arena point stored as <prefix>x/y/z."""
    return f"in minecraft:overworld positioned $({prefix}x) $({prefix}y) $({prefix}z)"


# ---------------------------------------------------------------- the data pack


def datapack_files() -> dict[str, str]:
    f: dict[str, str] = {}
    f["pack.mcmeta"] = mcmeta("Monkey SMP events: arena, Anarchy, raids, flags, the Cup (generated by tools/events.py)")
    f["data/minecraft/tags/function/load.json"] = function_tag(f"{NS}:events/load")
    f["data/minecraft/tags/function/tick.json"] = function_tag(f"{NS}:events/tick")

    objectives = ["ev.state dummy", "ev.timer dummy", "ev.deaths deathCount",
                  "ev.left minecraft.custom:minecraft.leave_game", "ev.seen dummy", "rw.events dummy",
                  "arena trigger", 'ev.cup dummy {"text":"Season Cup","color":"gold"}',
                  f"{KOTH} dummy " + text(KOTH_NAME)]
    f[f"{FN}/load.mcfunction"] = lines(
        "# Generated by tools/events.py. Scores and storage are kept across restarts.",
        *(f"scoreboard objectives add {o}" for o in objectives),
        "scoreboard players set #60 ev.timer 60",
        f"execute unless data storage {STORE} arena.size run data modify storage {STORE} arena.size set value 48",
        f"schedule function {NS}:events/second 20t replace",
    )
    f[f"{FN}/tick.mcfunction"] = lines(
        f"execute if score #arena ev.state matches 1 run function {NS}:events/arena/tick with storage {STORE} arena",
        f"execute as @a[scores={{arena=1..}}] run function {NS}:events/arena/use",
        "# Anyone still marked as in the arena once it has closed (they were dead or offline when it did).",
        f"execute unless score #arena ev.state matches 1 as @e[type=player,tag=ev.arena] run function "
        f"{NS}:events/arena/leave with storage {STORE} arena",
        f"execute as @e[type=player,scores={{ev.left=1..}}] run function {NS}:events/rejoined",
        "# Kit gear smuggled out (an ender chest, a chest boat, a hopper under the floor) is gone once picked up.",
        f"clear @a[tag=!ev.arena] {KIT_ITEM}",
    )
    f[f"{FN}/second.mcfunction"] = lines(
        f"schedule function {NS}:events/second 20t replace",
        "execute if score #arena ev.state matches 1 run scoreboard players enable @a arena",
        *(f"execute if score #{name} ev.state matches 1.. run function {NS}:events/{name}/second" for name in TIMERS),
        f"execute if score #timer ev.state matches 1.. run function {NS}:events/timer/second",
        f"execute if score #koth ev.state matches 1.. run function {NS}:events/koth/second",
        "# A locked season world: whoever logs in can look around but not change it.",
        "execute if score #season_locked ev.state matches 1 run gamemode adventure @a[gamemode=survival]",
    )
    f[f"{FN}/rejoined.mcfunction"] = lines(
        "# A player who logged out came back.",
        "scoreboard players reset @s ev.left",
        "execute if entity @s[tag=ev.arena] run " + say(
            {"text": "You logged out in the arena, so you're out.", "color": "yellow"}),
        f"execute if entity @s[tag=ev.arena] run function {NS}:events/arena/leave with storage {STORE} arena",
        "# A flag carried out of a raid by logging out goes back to its faction.",
        "execute unless score #raid ev.state matches 1.. run return 0",
        "execute store result score #taken ev.state run clear @s *[custom_data~{monkey_flag:{}}]",
        "execute if score #taken ev.state matches 1.. run tellraw @a " + text(
            {"selector": "@s", "color": "yellow"},
            {"text": " logged out with a flag. It goes back to its faction; staff will return it.",
             "color": "yellow"}),
    )
    f.update(arena_files())
    f.update(timer_files())
    f.update(event_timer_files())
    f.update(koth_files())
    f.update(flag_files())
    f.update(book_files())
    f.update(cup_files())
    f.update(season_files())
    f[f"{FN}/help.mcfunction"] = help_function(f)
    return {k: v if v.endswith("\n") else v + "\n" for k, v in f.items()}


def arena_files() -> dict[str, str]:
    f: dict[str, str] = {}
    fn = f"{FN}/arena"
    arena = f"with storage {STORE} arena"
    f[f"data/{NS}/tags/entity_type/holds_items.json"] = json.dumps({"values": [
        f"minecraft:{e}" for e in ("chest_minecart", "hopper_minecart", "bamboo_chest_raft", *(
            f"{wood}_chest_boat" for wood in ("oak", "spruce", "birch", "jungle", "acacia", "cherry", "dark_oak",
                                              "pale_oak", "mangrove")),
            "donkey", "mule", "llama", "trader_llama")]}, indent=2)
    f[f"{fn}/hearts_safe.mcfunction"] = lines(
        f"# Run once the arena's WorldGuard region exists with heartloss deny: /rg flag {ARENA_REGION} heartloss deny",
        "# (LifeStealZ's flag). Until then the arena won't open, since a kill there would move a heart.",
        f"data modify storage {STORE} arena.hearts_safe set value 1b",
        say({"text": "Noted: the arena region keeps hearts. You can open the arena now.", "color": "green"}),
    )
    for point, prefix, what in (("lobby", "l", "the arena's entrance: players join here and leave to here"),
                                ("pit", "p", "the waiting room inside: players arrive and respawn here")):
        f[f"{fn}/set_{point}.mcfunction"] = lines(
            f"# Run standing at {what}.",
            "execute unless dimension minecraft:overworld run " + refuse("The arena has to be in the overworld."),
            *(f"execute store result storage {STORE} arena.{prefix}{axis} int 1 run data get entity @s Pos[{i}]"
              for i, axis in enumerate("xyz")),
            say({"text": f"Arena {point} set here.", "color": "green"}),
        )
    f[f"{fn}/set_size.mcfunction"] = lines(
        "# Macro {size:N}: the arena's radius around the pit; keep it inside the walls. Items there, and",
        "# anything that holds items (minecarts, chest boats, donkeys, llamas), are removed every tick, and a",
        "# player in the arena who ends up farther away (a teleport) is taken out.",
        f"$data modify storage {STORE} arena.size set value $(size)",
        say({"text": "Arena size set.", "color": "green"}),
    )
    f[f"{fn}/open.mcfunction"] = lines(
        f"execute unless data storage {STORE} arena.lx run " + refuse(
            f"Set the entrance first: /function {NS}:events/arena/set_lobby"),
        f"execute unless data storage {STORE} arena.px run " + refuse(
            f"Set the waiting room first: /function {NS}:events/arena/set_pit"),
        f"execute unless data storage {STORE} arena.hearts_safe run " + refuse(
            f"Make the WorldGuard region {ARENA_REGION} around the arena with heartloss deny, then run "
            f"/function {NS}:events/arena/hearts_safe"),
        "scoreboard players set #arena ev.state 1",
        "scoreboard players enable @a arena",
        "tellraw @a " + text(
            {"text": "Arena Glory is open. ", "color": "gold"},
            {"text": "Come to the arena entrance with an empty inventory and ", "color": "gray"},
            {"text": "[join]", "color": "green",
             "click_event": {"action": "run_command", "command": "/trigger arena set 1"},
             "hover_event": {"action": "show_text", "value": "You fight with a kit, so your gear stays safe "
                                                              "because you bring none."}},
            {"text": ". Hearts don't move in the arena.", "color": "gray"}),
    )
    f[f"{fn}/close.mcfunction"] = lines(
        "scoreboard players set #arena ev.state 0",
        f"execute as @e[type=player,tag=ev.arena] run function {NS}:events/arena/leave {arena}",
        f"function {NS}:events/arena/round {arena}",
        "tellraw @a " + text({"text": "Arena Glory is closed. Thanks for fighting.", "color": "gold"}),
    )
    f[f"{fn}/round.mcfunction"] = lines(
        "# Between rounds: clear the floor (items go every tick anyway; this takes arrows and tridents too).",
        f"$execute {at_point('p')} run kill @e[type=#minecraft:arrows,distance=..$(size)]",
        f"$execute {at_point('p')} run kill @e[type=minecraft:trident,distance=..$(size)]",
        f"$execute {at_point('p')} run kill @e[type=minecraft:item,distance=..$(size)]",
    )
    f[f"{fn}/use.mcfunction"] = lines(
        "# /trigger arena: 1 joins, 2 leaves.",
        "execute if score @s arena matches 1 unless score #arena ev.state matches 1 run "
        + say({"text": "The arena is closed.", "color": "red"}),
        f"execute if score @s arena matches 1 if score #arena ev.state matches 1 run function "
        f"{NS}:events/arena/join {arena}",
        f"execute if score @s arena matches 2 if entity @s[tag=ev.arena] run function "
        f"{NS}:events/arena/leave {arena}",
        "scoreboard players set @s arena 0",
    )
    f[f"{fn}/join.mcfunction"] = lines(
        "execute if entity @s[tag=ev.arena] run " + refuse("You're already in. /trigger arena set 2 leaves."),
        "execute unless entity @s[gamemode=survival] run " + refuse("Only players in survival can join."),
        "$execute in minecraft:overworld unless entity @s[x=$(lx),y=$(ly),z=$(lz),distance=..8] run "
        + refuse("Come to the arena entrance to join."),
        "# armor.* takes in the body slot, where a new player's PvP grace item sits (tools/rules.py takes it",
        "# off in the arena and gives it back outside).",
        *(f"execute if items entity @s {slots} run " + refuse(
            "Empty your inventory, armor and offhand first: you fight with the round's kit, not your gear.")
          for slots in ("container.* *", "armor.* *[!custom_data~{monkey_grace:{}}]", "weapon.offhand *")),
        "# Leaving strips kit gear from the ender chest's slots, but not from inside a bundle kept there.",
        "execute if items entity @s enderchest.* #minecraft:bundles run " + refuse(
            "Take the bundles out of your ender chest first."),
        "tag @s add ev.arena",
        "scoreboard players set @s ev.deaths 0",
        "effect clear @s",
        "gamemode adventure @s",
        f"$execute {at_point('p')} run tp @s ~ ~ ~",
        f"function {NS}:events/attend",
        say({"text": "You're in. Hearts don't move in the arena, and nothing you get here leaves with you. ",
             "color": "green"},
            {"text": "[leave]", "color": "aqua",
             "click_event": {"action": "run_command", "command": "/trigger arena set 2"}}),
    )
    f[f"{fn}/leave.mcfunction"] = lines(
        "# Out of the arena: nothing comes with you.",
        "tag @s remove ev.arena",
        "tag @s remove ev.away",
        "clear @s",
        "item replace entity @s player.cursor with minecraft:air",
        *(f"item replace entity @s player.crafting.{i} with minecraft:air" for i in range(4)),
        "# Kit gear stashed in the ender chest stays here. So does any bundle: there was none at the join.",
        *(f"execute if items entity @s enderchest.{i} {what} run item replace entity @s enderchest.{i} "
          "with minecraft:air" for i in range(27) for what in (KIT_ITEM, "#minecraft:bundles")),
        "effect clear @s",
        "gamemode survival @s",
        f"$execute {at_point('l')} run tp @s ~ ~ ~",
        say({"text": "You left the arena.", "color": "gray"}),
    )
    f[f"{fn}/tick.mcfunction"] = lines(
        "# Every tick while the arena is open (macro: the arena's points).",
        "# Players in the arena hold kit gear and nothing else (no bundle to hide gear in).",
        f"clear @a[tag=ev.arena] {NOT_KIT_ITEM}",
        "# Nothing dropped in the arena survives a tick, so nothing can be passed over the wall, and nothing",
        "# that holds items (a chest minecart, a chest boat, a donkey) can carry gear or a bundle out: killing",
        "# one drops its contents, which the next line removes. Kit gear stashed anywhere else is marked, and",
        "# cleared from whoever takes it out (tick.mcfunction).",
        f"$execute {at_point('p')} run kill @e[type=#{NS}:holds_items,distance=..$(size)]",
        f"$execute {at_point('p')} run kill @e[type=minecraft:item,distance=..$(size)]",
        f"$execute {at_point('p')} run kill @e[type=minecraft:experience_orb,distance=..$(size)]",
        "# Died: back to the waiting room, still in the arena.",
        f"$execute as @e[type=player,tag=ev.arena,scores={{ev.deaths=1..}}] {at_point('p')} run tp @s ~ ~ ~",
        "scoreboard players set @e[type=player,tag=ev.arena,scores={ev.deaths=1..}] ev.deaths 0",
        "# Anyone in the arena who is somewhere else (a teleport, another dimension) is taken out.",
        "tag @a[tag=ev.arena] add ev.away",
        f"$execute {at_point('p')} run tag @a[tag=ev.arena,distance=..$(size)] remove ev.away",
        f"execute as @a[tag=ev.away] run function {NS}:events/arena/leave with storage {STORE} arena",
    )
    for kit, items in KITS.items():
        f[f"{fn}/kit/{kit}.mcfunction"] = lines(
            f"# Run as the players in the arena: execute as @a[tag=ev.arena] run function {NS}:events/arena/kit/{kit}",
            "execute unless entity @s[tag=ev.arena] run " + refuse("Kits are only for players in the arena."),
            "clear @s",
            "effect clear @s",
            "effect give @s minecraft:instant_health 1 10 true",
            "effect give @s minecraft:saturation 1 10 true",
            *(f"item replace entity @s {slot} with {kit_item(name)}" for slot, name in ARMOR.items()),
            *(f"give @s {kit_item(name)} {n}" for name, n in [*items, *FOOD]),
            say({"text": f"Kit: {kit}.", "color": "green"}),
        )
    return f


def timer_files() -> dict[str, str]:
    f: dict[str, str] = {}
    for name, phases in TIMERS.items():
        fn = f"{FN}/{name}"
        bar = f"{NS}:{name}"
        f[f"{fn}/start.mcfunction"] = lines(
            f"execute if score #{name} ev.state matches 1.. run " + refuse(
                f"It's already running. /function {NS}:events/{name}/stop ends it early."),
            f"bossbar add {bar} " + text(phases[0][0]),
            f"function {NS}:events/{name}/phase1",
        )
        for k, (label, seconds, color, announce) in enumerate(phases, 1):
            f[f"{fn}/phase{k}.mcfunction"] = lines(
                f"scoreboard players set #{name} ev.state {k}",
                f"scoreboard players set #{name} ev.timer {seconds}",
                f"bossbar set {bar} max {seconds}",
                f"bossbar set {bar} value {seconds}",
                f"bossbar set {bar} color {color}",
                f"bossbar set {bar} players @a",
                f"bossbar set {bar} visible true",
                f"bossbar set {bar} name " + text({"text": label, "color": color}),
                "title @a times 10 60 20",
                "title @a title " + text({"text": label, "color": color}),
                "tellraw @a " + text({"text": announce, "color": color}),
                "playsound minecraft:event.raid.horn master @a ~ ~ ~ 1000 1",
            )
        last = len(phases)
        second = [f"scoreboard players remove #{name} ev.timer 1",
                  f"execute store result bossbar {bar} value run scoreboard players get #{name} ev.timer",
                  f"scoreboard players operation #{name}_min ev.timer = #{name} ev.timer",
                  f"scoreboard players add #{name}_min ev.timer 59",
                  f"scoreboard players operation #{name}_min ev.timer /= #60 ev.timer",
                  f"bossbar set {bar} players @a"]
        for k, (label, _, color, _) in enumerate(phases, 1):
            second.append(f"execute if score #{name} ev.state matches {k} run bossbar set {bar} name " + text(
                {"text": f"{label}: ", "color": color},
                {"score": {"name": f"#{name}_min", "objective": "ev.timer"}, "color": "white"},
                {"text": " min left", "color": color}))
        for s in WARNINGS:
            what = f"{s // 60} minute{'s' if s > 60 else ''}"
            second.append(f"execute if score #{name} ev.state matches 1 if score #{name} ev.timer matches {s} "
                          "run tellraw @a " + text({"text": f"{phases[0][0]}: {what} left.",
                                                    "color": phases[0][2]}))
        for k in range(1, last + 1):
            then = f"phase{k + 1}" if k < last else "over"
            second.append(f"execute if score #{name} ev.state matches {k} if score #{name} ev.timer matches ..0 "
                          f"run return run function {NS}:events/{name}/{then}")
        f[f"{fn}/second.mcfunction"] = lines(*second)
        f[f"{fn}/stop.mcfunction"] = lines(
            f"# Ends {name} early, without what its end does.",
            f"scoreboard players set #{name} ev.state 0",
            f"scoreboard players set #{name} ev.timer 0",
            f"bossbar remove {bar}",
            "tellraw @a " + text({"text": f"Staff ended the {phases[0][0]} early.", "color": "gray"}),
        )
    f[f"{FN}/anarchy/over.mcfunction"] = lines(
        "# The ceasefire is over: normal rules again, and the banned items go.",
        "scoreboard players set #anarchy ev.state 0",
        "bossbar remove monkey:anarchy",
        *(f"clear @a {item(c)}" for c in CONTRABAND),
        "tellraw @a " + text({"text": "The ceasefire is over and the normal rules are back. Totems, end crystals "
                                      "and enchanted golden apples were cleared; any found later fall under the "
                                      "bans.", "color": "green"}),
    )
    f[f"{FN}/raid/over.mcfunction"] = lines(
        "scoreboard players set #raid ev.state 0",
        "bossbar remove monkey:raid",
        "title @a title " + text({"text": "Raid over", "color": "yellow"}),
        "tellraw @a " + text({"text": "The raid is over. Stop fighting: staff are counting the flags in every "
                                      "yard.", "color": "yellow"}),
    )
    return f


def event_timer_files() -> dict[str, str]:
    """The general event timer: the raid's look (a boss bar with the minutes left, warnings at 10, 5 and 1 minute,
    a start title and the horn) for any event, and an "Event over" title at the end. Prizes are handed out by staff;
    the staff page's Event timer card runs these over RCON (tools/staff_events.py)."""
    f: dict[str, str] = {}
    fn = f"{FN}/timer"
    name = dict(TIMER_NAME, color="aqua")
    low, high = TIMER_MINUTES
    f[f"{fn}/start.mcfunction"] = lines(
        '# Macro {name:"Boat Race",minutes:30}: starts the event timer. A name with a " in it, or minutes that are',
        "# not a whole number, make the macro fail as a whole, so nothing below runs.",
        "execute if score #timer ev.state matches 1.. run " + refuse(
            f"An event timer is already running. /function {NS}:events/timer/stop ends it early."),
        "$scoreboard players set #timer_new ev.timer $(minutes)",
        f"execute unless score #timer_new ev.timer matches {low}..{high} run " + refuse(
            f"minutes must be {low} to {high}."),
        f'$data modify storage {STORE} timer.name set value "$(name)"',
        "scoreboard players operation #timer ev.timer = #timer_new ev.timer",
        "scoreboard players operation #timer ev.timer *= #60 ev.timer",
        "scoreboard players set #timer ev.state 1",
        "# A new event, so everyone who turns up (attend) is counted once for it.",
        "scoreboard players add #event ev.state 1",
        f"bossbar remove {TIMER_BAR}",
        f"bossbar add {TIMER_BAR} " + text({"text": "Event"}),
        f"execute store result bossbar {TIMER_BAR} max run scoreboard players get #timer ev.timer",
        f"execute store result bossbar {TIMER_BAR} value run scoreboard players get #timer ev.timer",
        f"bossbar set {TIMER_BAR} color {TIMER_COLOR}",
        f"bossbar set {TIMER_BAR} players @a",
        f"bossbar set {TIMER_BAR} visible true",
        f"bossbar set {TIMER_BAR} name " + text(name),
        "title @a times 10 60 20",
        "title @a subtitle " + text({"score": {"name": "#timer_new", "objective": "ev.timer"}, "color": "white"},
                                    {"text": " minutes on the clock", "color": "gray"}),
        "title @a title " + text(name),
        "tellraw @a " + text(name, {"text": " has started: ", "color": "aqua"},
                             {"score": {"name": "#timer_new", "objective": "ev.timer"}, "color": "white"},
                             {"text": " minutes on the clock.", "color": "aqua"}),
        "playsound minecraft:event.raid.horn master @a ~ ~ ~ 1000 1",
    )
    second = [
        "scoreboard players remove #timer ev.timer 1",
        f"execute store result bossbar {TIMER_BAR} value run scoreboard players get #timer ev.timer",
        "scoreboard players operation #timer_min ev.timer = #timer ev.timer",
        "scoreboard players add #timer_min ev.timer 59",
        "scoreboard players operation #timer_min ev.timer /= #60 ev.timer",
        f"bossbar set {TIMER_BAR} players @a",
        f"bossbar set {TIMER_BAR} name " + text(
            name, {"text": ": ", "color": "aqua"},
            {"score": {"name": "#timer_min", "objective": "ev.timer"}, "color": "white"},
            {"text": " min left", "color": "aqua"}),
    ]
    for s in WARNINGS:
        what = f"{s // 60} minute{'s' if s > 60 else ''}"
        second.append(f"execute if score #timer ev.timer matches {s} run tellraw @a " + text(
            name, {"text": f": {what} left.", "color": "aqua"}))
    second.append(f"execute if score #timer ev.timer matches ..0 run return run function {NS}:events/timer/over")
    f[f"{fn}/second.mcfunction"] = lines(*second)
    f[f"{fn}/stop.mcfunction"] = lines(
        "# Cancels the event timer: no \"Event over\" (timer/finish ends it now with one).",
        "execute unless score #timer ev.state matches 1.. run " + refuse("No event timer is running."),
        "scoreboard players set #timer ev.state 0",
        "scoreboard players set #timer ev.timer 0",
        f"bossbar remove {TIMER_BAR}",
        "tellraw @a " + text({"text": "Staff stopped the timer for ", "color": "gray"}, dict(TIMER_NAME, color="gray"),
                             {"text": ".", "color": "gray"}),
    )
    f[f"{fn}/finish.mcfunction"] = lines(
        "# Ends the event now, as if its time had run out: the \"Event over\" title and all.",
        "execute unless score #timer ev.state matches 1.. run " + refuse("No event timer is running."),
        f"function {NS}:events/timer/over",
    )
    f[f"{fn}/over.mcfunction"] = lines(
        "# The event's time is up: the title, a sound and a thank-you.",
        "scoreboard players set #timer ev.state 0",
        "scoreboard players set #timer ev.timer 0",
        f"bossbar remove {TIMER_BAR}",
        "title @a times 10 70 20",
        "title @a subtitle " + text(name),
        "title @a title " + text({"text": "Event over", "color": "gold"}),
        "execute as @a at @s run playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1",
        "tellraw @a " + text(dict(TIMER_NAME, color="gold"),
                             {"text": " is over. Thanks for playing!", "color": "gold"}),
    )
    return f


def koth_files() -> dict[str, str]:
    """King of the Hill: staff set the hill where they stand, start it for an hour, and the player with the most
    seconds on it wins. Hearts are at stake as everywhere (it is outside the safe zone)."""
    f: dict[str, str] = {}
    fn = f"{FN}/koth"
    r_low, r_high = KOTH_RADIUS
    low, high = KOTH_MINUTES
    hill = {"text": "", "color": "white", "extra": [
        {"storage": STORE, "nbt": "koth.x"}, {"text": " "}, {"storage": STORE, "nbt": "koth.y"}, {"text": " "},
        {"storage": STORE, "nbt": "koth.z"}]}
    left = {"score": {"name": "#koth_min", "objective": "ev.timer"}, "color": "white"}
    f[f"{fn}/set_hill.mcfunction"] = lines(
        "# Macro {radius:6}, run standing at the hill's centre, outside spawn and the market (they have no PvP).",
        "execute unless dimension minecraft:overworld run " + refuse("The hill has to be in the overworld."),
        "execute if score #koth ev.state matches 1.. run " + refuse(
            f"King of the Hill is running. /function {NS}:events/koth/stop first."),
        "$scoreboard players set #koth_r ev.timer $(radius)",
        f"execute unless score #koth_r ev.timer matches {r_low}..{r_high} run " + refuse(
            f"radius must be {r_low} to {r_high} blocks."),
        *(f"execute store result storage {STORE} koth.{axis} int 1 run data get entity @s Pos[{i}]"
          for i, axis in enumerate("xyz")),
        f"$data modify storage {STORE} koth.r set value $(radius)",
        say({"text": "Hill set here, radius ", "color": "green"},
            {"storage": STORE, "nbt": "koth.r", "color": "white"}, {"text": " blocks.", "color": "green"}),
    )
    f[f"{fn}/start.mcfunction"] = lines(
        "# Macro {minutes:60}: starts King of the Hill on the hill set with koth/set_hill.",
        f"execute unless data storage {STORE} koth.x run " + refuse(
            f"Set the hill first: /function {NS}:events/koth/set_hill {{radius:6}}"),
        "execute if score #koth ev.state matches 1.. run " + refuse("King of the Hill is already running."),
        "$scoreboard players set #koth_new ev.timer $(minutes)",
        f"execute unless score #koth_new ev.timer matches {low}..{high} run " + refuse(
            f"minutes must be {low} to {high}."),
        f"scoreboard players reset * {KOTH}",
        "scoreboard players set #koth ev.state 1",
        "scoreboard players operation #koth ev.timer = #koth_new ev.timer",
        "scoreboard players operation #koth ev.timer *= #60 ev.timer",
        "# A new event, so everyone who turns up (attend) is counted once for it.",
        "scoreboard players add #event ev.state 1",
        f"scoreboard objectives setdisplay sidebar {KOTH}",
        f"bossbar remove {KOTH_BAR}",
        f"bossbar add {KOTH_BAR} " + text(KOTH_NAME),
        f"execute store result bossbar {KOTH_BAR} max run scoreboard players get #koth ev.timer",
        f"execute store result bossbar {KOTH_BAR} value run scoreboard players get #koth ev.timer",
        f"bossbar set {KOTH_BAR} color yellow",
        f"bossbar set {KOTH_BAR} players @a",
        f"bossbar set {KOTH_BAR} visible true",
        "title @a times 10 60 20",
        "title @a subtitle " + text({"text": "Stand on the hill. Most time wins.", "color": "gray"}),
        "title @a title " + text(KOTH_NAME),
        "tellraw @a " + text(KOTH_NAME, {"text": " has started! The hill is at ", "color": "yellow"}, hill,
                             {"text": ". Every second you stand on it counts; the most time after ", "color": "yellow"},
                             {"score": {"name": "#koth_new", "objective": "ev.timer"}, "color": "white"},
                             {"text": " minutes wins. Hearts are at stake.", "color": "yellow"}),
        "playsound minecraft:event.raid.horn master @a ~ ~ ~ 1000 1",
    )
    f[f"{fn}/count.mcfunction"] = lines(
        "# Macro: the hill. @e skips dead players (@a would count a body on the hill).",
        f"$execute in minecraft:overworld positioned $(x) $(y) $(z) as @e[type=player,gamemode=survival,"
        f"tag=!ev.arena,distance=..$(r)] run scoreboard players add @s {KOTH} 1",
    )
    second = [
        f"function {NS}:events/koth/count with storage {STORE} koth",
        "scoreboard players remove #koth ev.timer 1",
        f"execute store result bossbar {KOTH_BAR} value run scoreboard players get #koth ev.timer",
        "scoreboard players operation #koth_min ev.timer = #koth ev.timer",
        "scoreboard players add #koth_min ev.timer 59",
        "scoreboard players operation #koth_min ev.timer /= #60 ev.timer",
        f"bossbar set {KOTH_BAR} players @a",
        f"bossbar set {KOTH_BAR} name " + text(KOTH_NAME, {"text": ": ", "color": "gold"}, left,
                                               {"text": " min left", "color": "gold"}),
    ]
    for s in WARNINGS:
        what = f"{s // 60} minute{'s' if s > 60 else ''}"
        second.append(f"execute if score #koth ev.timer matches {s} run tellraw @a " + text(
            KOTH_NAME, {"text": f": {what} left.", "color": "yellow"}))
    second.append(f"execute if score #koth ev.timer matches ..0 run return run function {NS}:events/koth/finish")
    f[f"{fn}/second.mcfunction"] = lines(*second)
    f[f"{fn}/finish.mcfunction"] = lines(
        "# Time is up: whoever has the most seconds on the hill wins. The sidebar stays up (koth/clear takes it",
        "# down), so staff can read the whole result, offline players included.",
        "scoreboard players set #koth ev.state 0",
        "scoreboard players set #koth ev.timer 0",
        f"bossbar remove {KOTH_BAR}",
        "scoreboard players set #koth_best ev.timer 0",
        f"scoreboard players operation #koth_best ev.timer > * {KOTH}",
        "execute as @a at @s run playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1",
        "execute if score #koth_best ev.timer matches ..0 run return run tellraw @a " + text(
            KOTH_NAME, {"text": " is over. Nobody held the hill.", "color": "yellow"}),
        f"execute as @a if score @s {KOTH} = #koth_best ev.timer run tag @s add ev.king",
        "title @a times 10 70 20",
        "title @a subtitle " + text({"selector": "@a[tag=ev.king]", "color": "white"}),
        "title @a title " + text({"text": "King of the Hill", "color": "gold"}),
        "tellraw @a " + text(KOTH_NAME, {"text": " is over! ", "color": "yellow"},
                             {"selector": "@a[tag=ev.king]", "color": "white"},
                             {"text": " held the hill longest: ", "color": "yellow"},
                             {"score": {"name": "#koth_best", "objective": "ev.timer"}, "color": "white"},
                             {"text": " seconds. Staff will hand out the prize.", "color": "yellow"}),
        "tag @a remove ev.king",
    )
    f[f"{fn}/finish_now.mcfunction"] = lines(
        "# Ends King of the Hill now, as if its time had run out, winner and all.",
        "execute unless score #koth ev.state matches 1.. run " + refuse("King of the Hill isn't running."),
        f"function {NS}:events/koth/finish",
    )
    f[f"{fn}/stop.mcfunction"] = lines(
        "# Cancels King of the Hill with no winner (koth/finish_now ends it with one).",
        "execute unless score #koth ev.state matches 1.. run " + refuse("King of the Hill isn't running."),
        "scoreboard players set #koth ev.state 0",
        "scoreboard players set #koth ev.timer 0",
        f"bossbar remove {KOTH_BAR}",
        "tellraw @a " + text({"text": "Staff stopped King of the Hill.", "color": "gray"}),
    )
    f[f"{fn}/clear.mcfunction"] = lines(
        "# After the prize is handed out: takes the sidebar down and forgets the times.",
        "execute if score #koth ev.state matches 1.. run " + refuse("King of the Hill is still running."),
        "scoreboard objectives setdisplay sidebar",
        f"scoreboard players reset * {KOTH}",
        say({"text": "King of the Hill cleared.", "color": "green"}),
    )
    return f


def flag_files() -> dict[str, str]:
    f: dict[str, str] = {}
    fn = f"{FN}/flag"
    f[f"{fn}/make.mcfunction"] = lines(
        "# Macro {id:\"red\",name:\"Red Monkeys\"}, run holding the faction's banner: makes it the official flag.",
        "# Each flag gets the next number. A copy made by crafting has the same number, so two flags with one",
        "# number means one is a copy (B13).",
        "execute unless items entity @s weapon.mainhand #minecraft:banners run " + refuse(
            "Hold the faction's banner in your main hand."),
        f'$data modify storage {STORE} flag set value {{id:"$(id)",name:"$(name)"}}',
        f"execute store result storage {STORE} flag.n int 1 run scoreboard players add #flags ev.state 1",
        f"function {NS}:events/flag/stamp with storage {STORE} flag",
    )
    stamp = [
        {"function": "minecraft:set_count", "count": 1},
        {"function": "minecraft:set_components", "components": {
            "minecraft:custom_data": {"monkey_flag": {"id": "$(id)", "n": 0}},
            "minecraft:custom_name": {"text": "$(name) flag", "color": "gold", "italic": False},
            "minecraft:lore": [{"text": "Official flag no. $(n)", "color": "gray", "italic": False},
                               {"text": "Monkey SMP Faction Raid", "color": "dark_gray", "italic": False}],
            "minecraft:enchantment_glint_override": True}},
    ]
    modifier = json.dumps(stamp, separators=(",", ":")).replace('"n":0', '"n":$(n)')
    f[f"{fn}/stamp.mcfunction"] = lines(
        "# Macro {id, name, n} from flag/make. One banner only: extra banners in the stack are used up.",
        f"$item modify entity @s weapon.mainhand {modifier}",
        "$" + say({"text": "Official flag no. $(n) for $(name).", "color": "green"}),
    )
    # A banner keeps its components when placed, but vanilla only copies a few of them back when it is
    # broken. These copy the flag's tag and lore too, so a captured flag is still official.
    for color in COLORS:
        banner = f"minecraft:{color}_banner"
        f[f"data/minecraft/loot_table/blocks/{color}_banner.json"] = json.dumps({
            "type": "minecraft:block",
            "pools": [{
                "conditions": [{"condition": "minecraft:survives_explosion"}],
                "entries": [{
                    "type": "minecraft:item",
                    "functions": [{"function": "minecraft:copy_components", "source": "block_entity", "include": [
                        "minecraft:custom_name", "minecraft:item_name", "minecraft:tooltip_display",
                        "minecraft:banner_patterns", "minecraft:rarity",
                        "minecraft:custom_data", "minecraft:lore", "minecraft:enchantment_glint_override"]}],
                    "name": banner}],
                "rolls": 1}],
            "random_sequence": f"minecraft:blocks/{color}_banner"}, indent=2)
    return f


def book_files() -> dict[str, str]:
    f: dict[str, str] = {}
    for ench, level in MAX_LEVEL.items():
        components = (f'stored_enchantments={{"minecraft:{ench}":{level}}},'
                      'lore=[{text:"Monkey SMP event reward, Season $(season)",color:"gold",italic:false}],'
                      'custom_data={monkey_event_book:{season:"$(season)"}}')
        f[f"{FN}/book/{ench}.mcfunction"] = lines(
            f"# Macro {{season:\"I\"}}, run as the winner: one event book, {ench} {level}.",
            f"$give @s minecraft:enchanted_book[{components}]",
        )
    return f


def cup_files() -> dict[str, str]:
    f: dict[str, str] = {}
    fn = f"{FN}/cup"
    f[f"{fn}/faction.mcfunction"] = lines(
        "# Macro {id:\"red\",name:\"Red Monkeys\"}: puts a faction on the Cup with 0 points.",
        "$scoreboard players add $(id) ev.cup 0",
        '$scoreboard players display name $(id) ev.cup "$(name)"',
    )
    f[f"{fn}/add.mcfunction"] = lines(
        "# Macro {id:\"red\",points:30,why:\"Build Battle, 1st\"}.",
        "$scoreboard players add $(id) ev.cup $(points)",
        "$tellraw @a " + text({"text": "Season Cup: ", "color": "gold"},
                              {"text": "+$(points) to $(id)", "color": "white"},
                              {"text": " ($(why)). Now ", "color": "gray"},
                              {"score": {"name": "$(id)", "objective": "ev.cup"}, "color": "white"},
                              {"text": ".", "color": "gray"}),
    )
    f[f"{fn}/show.mcfunction"] = lines("scoreboard objectives setdisplay sidebar ev.cup")
    f[f"{fn}/hide.mcfunction"] = lines("scoreboard objectives setdisplay sidebar")
    f[f"{FN}/begin.mcfunction"] = lines(
        "# Macro {name:\"Faction Raid\"}: starts a new event, so everyone can be counted once for it.",
        "scoreboard players add #event ev.state 1",
        "$tellraw @a " + text({"text": "Event: $(name)", "color": "gold"}),
    )
    f[f"{FN}/attend.mcfunction"] = lines(
        "# Run as a player who turned up (the arena does it on join). Counts once per event.",
        "execute if score @s ev.seen = #event ev.state run return 0",
        "scoreboard players operation @s ev.seen = #event ev.state",
        "scoreboard players add @s rw.events 1",
    )
    return f


def season_files() -> dict[str, str]:
    """The season-end lock (docs/SEASONS.md, "Ending a season"): the world stays up to visit and screenshot,
    but nobody can build, break or fight while it is backed up and published."""
    f: dict[str, str] = {}
    f[f"{FN}/season/lock.mcfunction"] = lines(
        "# Locks the world at the end of a season. Undo with season/unlock.",
        "scoreboard players set #season_locked ev.state 1",
        "gamerule pvp false",
        "difficulty peaceful",
        "gamemode adventure @a[gamemode=survival]",
        "tellraw @a " + text({"text": "The season is over and the world is locked for the archive. ", "color": "gold"},
                             {"text": "Look around and take screenshots: building, breaking and fighting are off. "
                                      "The download goes up in Discord soon.", "color": "yellow"}),
    )
    f[f"{FN}/season/unlock.mcfunction"] = lines(
        "# Undoes season/lock: survival, PvP and normal difficulty, as in server.properties.",
        "scoreboard players set #season_locked ev.state 0",
        "gamerule pvp true",
        "difficulty normal",
        "gamemode survival @a[gamemode=adventure]",
        "tellraw @a " + text({"text": "The world is unlocked.", "color": "green"}),
    )
    return f


HELP = [
    ("arena/set_lobby", "stand at the entrance"), ("arena/set_pit", "stand in the waiting room"),
    ("arena/set_size {size:48}", "radius around the pit"), ("arena/open", ""), ("arena/round", "clear the floor"),
    ("arena/kit/sword", "as @a[tag=ev.arena]"), ("arena/close", ""),
    ("anarchy/start", "90 min, then 10 min ceasefire"), ("raid/start", "2 hours"),
    ("koth/set_hill {radius:6}", "stand on the hill"), ("koth/start {minutes:60}", "King of the Hill"),
    ("koth/finish_now", "winner now"), ("koth/stop", "cancel, no winner"), ("koth/clear", "after the prize"),
    ('timer/start {name:"Boat Race",minutes:30}', "any event"), ("timer/finish", "Event over now"),
    ("timer/stop", "cancel, no Event over"),
    ('flag/make {id:"red",name:"Red Monkeys"}', "hold the banner"),
    ('book/sharpness {season:"I"}', "as the winner"),
    ('cup/faction {id:"red",name:"Red Monkeys"}', ""), ('cup/add {id:"red",points:30,why:"Build Battle"}', ""),
    ("cup/show", ""), ('begin {name:"Faction Raid"}', ""), ("attend", "as each player who came"),
    ("season/lock", "season end: adventure, no PvP"), ("season/unlock", ""),
]


def help_function(files: dict[str, str]) -> str:
    out = ["# Lists the staff commands; click one to put it in the chat box."]
    out.append(say({"text": "Event commands (docs/ADMIN.md):", "color": "gold"}))
    for cmd, note in HELP:
        path = cmd.split(" ")[0]
        assert f"{FN}/{path}.mcfunction" in files, path
        full = f"/function {NS}:events/{cmd}"
        out.append(say({"text": f" {cmd}", "color": "aqua",
                        "click_event": {"action": "suggest_command", "command": full}},
                       {"text": f"  {note}" if note else "", "color": "dark_gray"}))
    return lines(*out)


# ---------------------------------------------------------------- writing


def packs(repo: Repo) -> dict[Path, dict[str, str]]:
    return {repo.monkey / "datapacks" / DATAPACK: datapack_files()}
