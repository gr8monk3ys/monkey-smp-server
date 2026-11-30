import json
import re

import challenges
import datapacks
import npcs
import quest
import wardrobe
from repo import REPO

FN = "data/monkey/function/quest"


def pack() -> dict[str, str]:
    return wardrobe.datapack_files()


def fn(name: str) -> str:
    return pack()[f"{FN}/{name}.mcfunction"]


def body(text: str) -> list[str]:
    return [line for line in text.splitlines() if line and not line.startswith("#")]


# ---------------------------------------------------------------- the steps


def test_the_steps_are_well_formed():
    ids = [s["id"] for s in quest.STEPS]
    assert len(ids) == len(set(ids)) == 3
    for s in quest.STEPS:
        assert re.fullmatch(r"[a-z]+", s["id"]), s["id"]
        assert 0 < len(s["name"]) <= quest.NAME_MAX, s["name"]
        assert s["about"] and s["score"][1] >= 1


def test_every_step_reads_a_score_a_pack_creates():
    """Each step is counted from a score something on the server keeps: the pack that keeps it creates it."""
    files = datapacks.all_files()
    created = set(re.findall(r"scoreboard objectives add (\S+)", "\n".join(files.values())))
    for s in quest.STEPS:
        assert s["score"][0] in created, s["id"]
        assert quest.done_score(s) in created, s["id"]


def test_every_step_is_counted_by_this_pack():
    """Season 1 (Paper) has no factions, standings or outposts: every step's score is the quest's own."""
    assert {s["score"][0] for s in quest.STEPS} == quest.OWN == {"rq.guide", "rq.home", "rq.claim"}
    text = "\n".join(s["name"] + " " + s["about"] for s in quest.STEPS)
    for gone in ("faction", "outpost", "/oparties", "/oclaims", "no /home"):
        assert gone not in text, gone


def test_the_guide_sets_its_step_and_opens_the_quest():
    talk = npcs.datapack_files()[f"{npcs.FN}/guide/talk.mcfunction"]
    assert npcs.GUIDE_STEP == "rq.guide" and "scoreboard players set @s rq.guide 1\n" in talk
    assert any(s["id"] == "guide" and s["score"] == (npcs.GUIDE_STEP, 1) for s in quest.STEPS)
    buttons = {b["label"]: b["action"] for b in npcs.dialogs()["guide"]["actions"]}
    assert buttons["Your first week"] == npcs.trigger("quest") == {"type": "minecraft:run_command",
                                                                  "command": "/trigger quest"}


def test_the_bed_step_is_an_advancement_open_only_while_the_step_is():
    adv = json.loads(pack()["data/monkey/advancement/quest/home.json"])
    crit = adv["criteria"]["bed"]
    assert crit["trigger"] == "minecraft:any_block_use"
    [player] = crit["conditions"]["player"]
    assert player["condition"] == "minecraft:all_of"
    assert {"min": quest.ON, "max": quest.ON} in [t.get("scores", {}).get(quest.STATE) for t in player["terms"]]
    assert crit["conditions"]["location"][0]["predicate"]["block"]["blocks"] == "#minecraft:beds"
    assert adv["rewards"]["function"] == "monkey:quest/reward/home"
    reward = fn("reward/home")
    assert "scoreboard players set @s rq.home 1" in reward and "advancement revoke @s only monkey:quest/home" in reward


def test_the_claim_step_is_a_golden_shovel_advancement_open_only_while_the_step_is():
    adv = json.loads(pack()["data/monkey/advancement/quest/claim.json"])
    crit = adv["criteria"]["shovel"]
    assert crit["trigger"] == "minecraft:item_used_on_block"
    [player] = crit["conditions"]["player"]
    assert {"min": quest.ON, "max": quest.ON} in [t.get("scores", {}).get(quest.STATE) for t in player["terms"]]
    assert {"rq.claim": {"min": 1}} in [t.get("term", {}).get("scores") for t in player["terms"]]
    [tool] = crit["conditions"]["location"]
    assert tool == {"condition": "minecraft:match_tool", "predicate": {"items": "minecraft:golden_shovel"}}
    assert adv["rewards"]["function"] == "monkey:quest/reward/claim"
    reward = fn("reward/claim")
    assert "scoreboard players set @s rq.claim 1" in reward
    assert "advancement revoke @s only monkey:quest/claim" in reward
    assert "advancement revoke @a only monkey:quest/claim" in fn("launch")


# ---------------------------------------------------------------- the wiring


def test_the_wardrobe_runs_the_quest():
    files = pack()
    load = body(files["data/monkey/function/wardrobe/load.mcfunction"])
    second = body(files["data/monkey/function/wardrobe/second.mcfunction"])
    tick = files["data/monkey/function/wardrobe/tick.mcfunction"]
    assert "function monkey:quest/load" in load
    new_day = next(i for i, line in enumerate(second) if "wardrobe/new_day" in line)
    assert second.index("function monkey:quest/second") > new_day   # rw.days is today's before it reads it
    assert "execute as @a[scores={quest=1..}] run function monkey:quest/use" in tick


def test_nothing_runs_before_the_launch_or_while_off():
    lines = body(fn("second"))
    assert lines[0] == "scoreboard players enable @a quest"
    assert lines[1] == "execute unless score #on rq matches 1 run return 0"
    assert lines[2] == f"execute unless score {challenges.LAUNCHED} matches 1 run return 0"
    assert all("quest/join" in x or "quest/check" in x for x in lines[3:])
    # Only players taking part are checked; everyone else costs the selector.
    assert lines[-1] == f"execute as @a[scores={{rq.state={quest.ON}}}] run function monkey:quest/check"


def test_veterans_are_never_signed_up():
    join = body(fn("join"))
    assert join[0] == f"scoreboard players set @s rq.state {quest.NOT_IN}"
    assert join[1] == "execute if score @s rw.playbase matches 1.. run return 0"
    assert join[2] == f"execute unless score @s rw.days matches ..{quest.ENROLL_DAYS} run return 0"
    assert join[3] == f"scoreboard players set @s rq.state {quest.ON}"
    assert sum(" tellraw @s " in f" {x}" for x in join) == 1


def test_reminders_are_once_a_day_and_stop():
    check = fn("check")
    assert "execute unless score @s rq.day = #today rw.day run function monkey:quest/remind" in check
    remind = body(fn("remind"))
    assert remind[0] == "scoreboard players operation @s rq.day = #today rw.day"
    assert remind[1] == f"execute unless score @s rw.days matches ..{quest.REMIND_DAYS} run return 0"


def test_a_step_done_stays_done_and_the_last_finishes_the_quest():
    check = fn("check")
    for s in quest.STEPS:
        objective, n = s["score"]
        assert (f"execute unless score @s {quest.done_score(s)} matches 1.. if score @s {objective} matches {n}.. "
                f"run function monkey:quest/step/{s['id']}") in check
        step = fn(f"step/{s['id']}")
        assert f"scoreboard players set @s {quest.done_score(s)} 1" in step
        assert f"matches {len(quest.STEPS)}.. run return run function monkey:quest/finish" in step
    finish = fn("finish")
    assert f"scoreboard players set @s rq.state {quest.DONE}" in finish
    assert f"scoreboard players set @s {quest.REWARD} 1" in finish


def test_no_step_reads_the_score_that_marks_it_done():
    """guide and home were one score in both places: `unless x matches 1.. if x matches 1..` never ran the step, so
    a player whose last step was one of those two never finished the quest."""
    for s in quest.STEPS:
        assert quest.done_score(s) != s["score"][0], s["id"]


def test_hide_and_show_again():
    use = fn("use")
    assert f"matches {quest.HIDE} if score @s rq.state matches {quest.ON} run function monkey:quest/hide" in use
    assert f"matches {quest.SHOW} if score @s rq.state matches {quest.HIDDEN} run scoreboard players set @s " \
           f"rq.state {quest.ON}" in use
    assert use.rstrip().endswith("scoreboard players enable @s quest")
    assert f"scoreboard players set @s rq.state {quest.HIDDEN}" in fn("hide")


def test_the_menu_fits_open_chat():
    from test_wardrobe import chat_lines
    files = pack()
    # An over-count (both halves of each step's done/not-done pair, every early return): still under 20.
    assert chat_lines(files, "quest/menu") <= 20


def test_the_launch_clears_test_play_once():
    launch = body(fn("launch"))
    assert launch[0] == f"execute if score {challenges.LAUNCHED} matches 1 run return 0"
    for o, crit in quest.objectives():
        if crit == "dummy" and o != quest.OBJ:
            assert f"scoreboard players reset * {o}" in launch, o
    assert f"execute if score #season rw.day matches 1 run scoreboard players reset * {quest.REWARD}" in launch
    ch = body(pack()["data/monkey/function/challenges/launch.mcfunction"])
    assert ch.index("function monkey:quest/launch") < ch.index(f"scoreboard players set {challenges.LAUNCHED} 1")


def test_the_switch():
    load = fn("load")
    assert f"execute unless score #on rq matches 0.. run scoreboard players set #on rq {quest.QUEST_ON}" in load
    assert "scoreboard players set #on rq 1" in fn("on") and "scoreboard players set #on rq 0" in fn("off")
    seasons = (REPO.root / "docs" / "SEASONS.md").read_text(encoding="utf-8")
    assert "function monkey:quest/off" in seasons and "function monkey:quest/on" in seasons


# ---------------------------------------------------------------- the menu's line


def test_the_wardrobe_menu_shows_how_far_a_player_is():
    status = body(fn("status"))
    assert status[0] == "execute unless score #on rq matches 1 run return 0"
    assert status[1].startswith(f"execute if score @s rq.state matches {quest.DONE} run return run tellraw @s ")
    assert status[2] == f"execute unless score @s rq.state matches {quest.ON} run return 0"
    assert "function monkey:quest/status" in pack()["data/monkey/function/wardrobe/menu.mcfunction"]


def test_the_quest_promises_no_skin():
    """The Pathfinder blade was the quest's reward until the wardrobe skins were retired: nothing may promise it."""
    for path, text in pack().items():
        if path.startswith("data/monkey/function/quest/"):
            said = " ".join(body(text))
            assert "Pathfinder" not in said and "skin" not in said and "trigger wardrobe" not in said, path
