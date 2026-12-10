import datetime as dt
import json
import re

import pytest

import challenges
import rcon
import rules
import season
import season_calendar
import wardrobe
from repo import REPO

FN = "data/monkey/function/challenges"


def at(text: str) -> dt.datetime:
    return rcon.parse_time(text)


def pacific(*args) -> dt.datetime:
    return dt.datetime(*args, tzinfo=season_calendar.PACIFIC)


# ---------------------------------------------------------------- the pool


def test_the_pool_is_well_formed():
    ids = [c["id"] for c in challenges.POOL]
    assert len(ids) == len(set(ids))
    for c in challenges.POOL:
        assert re.fullmatch(r"[a-z]+", c["id"]), c["id"]
        assert c["kind"] in challenges.KINDS
        assert 0 < len(c["name"]) <= challenges.NAME_MAX, c["name"]
        assert c["goal"] > 0 and c["about"]
        assert [way for way in challenges.WAYS if way in c] != [] and sum(way in c for way in challenges.WAYS) == 1
    for kind in challenges.KINDS:
        # Two or more of each, so no kind repeats the same challenge two weeks running.
        assert len(challenges.of_kind(kind)) >= 2, kind


def test_the_rotation_is_one_of_each_kind_and_never_repeats_a_week_running():
    for week in range(0, 60):
        this, last = challenges.picks(week), challenges.picks(week - 1) if week else None
        assert set(this) == set(challenges.KINDS)
        for kind, c in this.items():
            assert c["kind"] == kind
            assert c is challenges.of_kind(kind)[week % len(challenges.of_kind(kind))]
            if last:
                assert c is not last[kind]
    assert challenges.picks(0) == {kind: challenges.of_kind(kind)[0] for kind in challenges.KINDS}
    assert challenges.picks(-1) == challenges.picks(0)
    # The same week always gives the same three.
    assert [challenges.picks(w) for w in range(30)] == [challenges.picks(w) for w in range(30)]


def test_a_season_shows_most_of_the_pool():
    seen = {c["id"] for week in range(1, 13) for c in challenges.picks(week).values()}
    assert seen == {c["id"] for c in challenges.POOL}


def run_pick(week: int) -> dict[str, int]:
    """Runs pick.mcfunction the way the server would, for one #week."""
    scores = {"#week": week}
    for line in datapack(f"{FN}/pick.mcfunction").splitlines():
        if line.startswith("#") or line == "function monkey:goal/pick":   # the server goal's (test_goal.py)
            continue
        if m := re.fullmatch(r"scoreboard players operation (#\w+) rc\.week = (#\w+) rc\.week", line):
            scores[m[1]] = scores[m[2]]
        elif m := re.fullmatch(r"execute if score (#\w+) rc\.week matches \.\.-1 run "
                               r"scoreboard players set (#\w+) rc\.week 0", line):
            if scores[m[1]] <= -1:
                scores[m[2]] = 0
        elif m := re.fullmatch(r"scoreboard players set (#\w+) rc\.week (\d+)", line):
            scores[m[1]] = int(m[2])
        elif m := re.fullmatch(r"scoreboard players operation (#\w+) rc\.week %= (#\w+) rc\.week", line):
            scores[m[1]] %= scores[m[2]]
        else:
            raise AssertionError(line)
    return {kind: scores[f"#{kind}"] for kind in challenges.KINDS}


def datapack(path: str) -> str:
    return wardrobe.datapack_files()[path]


@pytest.mark.parametrize("week", [-1, 0, 1, 2, 3, 4, 5, 9, 10, 11, 12, 13, 40])
def test_the_server_picks_what_the_schedule_says(week):
    indexes = run_pick(week)
    show = datapack(f"{FN}/lines.mcfunction")
    second = datapack(f"{FN}/second.mcfunction")
    for kind, c in challenges.picks(week).items():
        assert challenges.of_kind(kind)[indexes[kind]] is c
        i = indexes[kind]
        assert (f"execute if score #{kind} rc.week matches {i} run function monkey:challenges/line/{c['id']}"
                in show.splitlines())
        assert (f"execute if score #{kind} rc.week matches {i} as @a run function monkey:challenges/progress/"
                f"{c['id']}" in second.splitlines())


def test_the_schedule_command_prints_the_weeks():
    out = challenges.schedule(0, 13).splitlines()
    assert len(out) == 13
    assert out[0].startswith("week 0   from launch, 07 Nov 2026")
    assert out[1].startswith("week 1   from Mon 09 Nov 2026")
    for week, line in enumerate(out):
        for c in challenges.picks(week).values():
            assert c["name"] in line


# ---------------------------------------------------------------- the clock




# ---------------------------------------------------------------- the launch weekend


def test_seconds_left_in_the_launch_weekend():
    assert challenges.founder_left(season_calendar.LAUNCH) == season_calendar.LAUNCH_SECONDS
    assert challenges.founder_left(at("2026-11-09T07:59:59Z")) == 1
    assert challenges.founder_left(at("2026-11-09T07:59:59.5Z")) == 1   # rounds up: never ends early
    assert challenges.founder_left(at("2026-11-09T08:00:00Z")) == 0
    assert challenges.founder_left(at("2026-12-01T00:00:00Z")) == 0


def test_send_skips_a_stopped_server_and_reports_a_refusal():
    when = at("2026-11-23T08:00:30Z")
    log = []
    assert challenges.send(rcon.Recorder(running=False), when, log.append) == 0
    assert log == ["server not running: nothing sent (the next hour catches up)"]
    server = rcon.Recorder()
    assert challenges.send(server, when, log.append) == 0 and server.sent == challenges.commands(when)
    refusing = rcon.Recorder({"function monkey:challenges/": "Unknown function monkey:challenges/sync"})
    assert challenges.send(refusing, when, log.append) == 1
    assert refusing.sent == challenges.commands(when)[1:]   # the refused one is logged; the rest still go


def test_the_hourly_commands():
    assert challenges.commands(at("2026-11-08T01:00:30Z")) == [
        "function monkey:challenges/sync {week:0}", "function monkey:wardrobe/founder/sync {seconds:111570}"]
    assert challenges.commands(at("2026-11-09T08:00:30Z")) == [
        "function monkey:challenges/sync {week:1}", "function monkey:wardrobe/founder/sync {seconds:0}"]
    # A day after the window there is nothing left to keep in step: only the week.
    assert challenges.commands(at("2026-11-10T07:59:59Z"))[1:] == ["function monkey:wardrobe/founder/sync {seconds:0}"]
    assert challenges.commands(at("2026-11-10T08:00:00Z")) == ["function monkey:challenges/sync {week:1}"]
    assert challenges.commands(at("2027-01-11T08:00:30Z")) == ["function monkey:challenges/sync {week:10}"]
    assert challenges.main(["commands", "--at", "2026-11-30T08:00:00Z"]) == 0


def founder(name: str) -> list[str]:
    return datapack(f"data/monkey/function/wardrobe/founder/{name}.mcfunction").splitlines()


def test_the_launch_opens_the_window_for_both_launches_only():
    # Season I (1) and the relaunch (2, season_calendar.SEASONS) each had a launch weekend; later seasons don't.
    assert max(season_calendar.SEASONS) == 2
    launch = rules.rules_files()["data/monkey/function/rules/launch.mcfunction"].splitlines()
    assert "execute unless score #launched rw.day matches 1 run function monkey:wardrobe/founder/open" in launch
    opening = founder("open")
    guard = next(i for i, line in enumerate(opening) if not line.startswith("#"))
    assert opening[guard].startswith("execute unless score #season rw.day matches 1..2 run return run tellraw @s ")
    assert "scoreboard players set #founder.open rw.day 1" in opening
    assert "scoreboard players set #founder.auto rw.day 1" in opening
    # It closes on its own after the launch weekend's length of game time, even if nothing on the VPS runs.
    assert "execute store result score #founder.until rw.day run time query gametime" in opening
    assert f"scoreboard players add #founder.until rw.day {season_calendar.LAUNCH_SECONDS * 20}" in opening
    for name in ("open", "open_for"):
        assert founder(name)[[i for i, line in enumerate(founder(name)) if not line.startswith("#")][0]] == \
            opening[guard]


def test_ten_minutes_online_while_the_window_is_open_earns_the_circlet():
    second = founder("second")
    body = [line for line in second if not line.startswith("#")]
    assert body[0] == "execute unless score #founder.open rw.day matches 1 run return 0"
    assert ("execute if score #founder.now rw.day >= #founder.until rw.day run return run "
            "function monkey:wardrobe/founder/close") in body
    assert "scoreboard players add @a rw.launchtime 1" in body
    assert f"scoreboard players set @a[scores={{rw.launchtime={challenges.FOUNDER_MINUTES * 60}..}}] rw.launch 1" \
        in body
    # Counted for whoever is online, so players who join after the launch hour count the same.
    assert body.index("scoreboard players add @a rw.launchtime 1") > body.index(
        "execute unless score #founder.open rw.day matches 1 run return 0")
    wardrobe_second = datapack("data/monkey/function/wardrobe/second.mcfunction").splitlines()
    assert "function monkey:wardrobe/founder/second" in wardrobe_second


def test_the_wall_clock_moves_only_a_window_the_launch_opened():
    sync = [line for line in founder("sync") if not line.startswith("#")]
    assert sync[0] == "execute unless score #founder.auto rw.day matches 1 run return 0"
    assert "$scoreboard players set #founder.left rw.day $(seconds)" in sync
    assert ("execute if score #founder.left rw.day matches ..0 run return run function monkey:wardrobe/founder/close"
            in sync)
    assert "scoreboard players operation #founder.left rw.day *= #second rw.const" in sync
    assert "scoreboard players set #second rw.const 20" in datapack("data/monkey/function/wardrobe/load.mcfunction")
    # Staff's open_for is manual: the wall clock leaves it alone. close stops both.
    assert "scoreboard players set #founder.auto rw.day 0" in founder("open_for")
    assert "$scoreboard players set #founder.until rw.day $(hours)" in founder("open_for")
    assert "scoreboard players operation #founder.until rw.day *= #hour rw.const" in founder("open_for")
    close = founder("close")
    assert "scoreboard players set #founder.open rw.day 0" in close
    assert "scoreboard players set #founder.auto rw.day 0" in close


def test_the_launch_weekend_score_carries_and_its_counter_does_not():
    assert "rw.launchtime" in season.NOT_CARRIED
    assert "rw.launch" not in season.NOT_CARRIED and "rw.challenges" not in season.NOT_CARRIED
    load = datapack("data/monkey/function/wardrobe/load.mcfunction")
    for objective in ("rw.launch", "rw.launchtime", "rw.challenges"):
        assert f"scoreboard objectives add {objective} dummy" in load


# ---------------------------------------------------------------- the week on the server


def test_sync_starts_a_new_week_once_and_keeps_a_fresh_world():
    sync = [line for line in datapack(f"{FN}/sync.mcfunction").splitlines() if not line.startswith("#")]
    assert sync == [
        "$execute if score #week rc.week matches $(week) run return 0",
        "execute unless score #week rc.week matches -1 run function monkey:challenges/restart",
        "$scoreboard players set #week rc.week $(week)",
        "function monkey:challenges/pick",
    ]
    load = datapack(f"{FN}/load.mcfunction")
    # Only a world with no week yet gets -1; a restart keeps the week it had.
    assert ("execute unless score #week rc.week matches -2147483648.. run scoreboard players set #week rc.week -1"
            in load.splitlines())
    assert "function monkey:challenges/load" in datapack("data/monkey/function/wardrobe/load.mcfunction")


def test_a_new_week_clears_every_challenge_score_and_nothing_else():
    restart = datapack(f"{FN}/restart.mcfunction").splitlines()
    cleared = {line.split()[-1] for line in restart if line.startswith("scoreboard players reset * ")}
    made = {o for o, _ in challenges.objectives()}
    assert cleared == made - {"challenges", "rc.week", "rc.seen"}
    for c in challenges.POOL:
        assert f"rc.{c['id']}.done" in cleared
        assert {o for o, _, _ in challenges.counters(c)} <= cleared
    assert {"rc.days", "rc.lastday", *(f"rc.{k}" for k in challenges.KINDS)} <= cleared
    assert not any(o.startswith("rw.") for o in cleared)   # the challenges done stay
    # Events from the restart on count for the event challenge.
    assert "scoreboard players operation #firstevent rc.week = #event ev.state" in restart
    assert "scoreboard players add #firstevent rc.week 1" in restart


def test_challenge_scores_are_never_carried_to_the_next_season():
    # tools/season.py carries rw.* only.
    assert all(o.startswith("rc.") or o == "challenges" for o, _ in challenges.objectives())


def test_the_launch_clears_test_play():
    launch = rules.rules_files()["data/monkey/function/rules/launch.mcfunction"].splitlines()
    assert "function monkey:challenges/launch" in launch
    clear = datapack(f"{FN}/launch.mcfunction").splitlines()
    assert "function monkey:challenges/restart" in clear
    # Challenges done and the launch-weekend founder mark earned before Season I's launch were test play,
    # however many weeks the timer counted before it. A later season's launch keeps the carried count, and a
    # launch run again by mistake wipes nothing: #launched is set after the first.
    for objective in ("rw.challenges", "rw.launch", "rw.launchtime"):
        assert ("execute if score #season rw.day matches 1 unless score #launched rw.day matches 1 run "
                f"scoreboard players reset * {objective}") in clear
    assert not [line for line in clear if "reset * rw." in line and "#season rw.day matches 1 " not in line]
    assert clear[-1] == "scoreboard players set #launched rw.day 1"
    # rules/launch opens the window first, so the reset clears only the minutes from before it. It reads the same
    # score before it opens the launch weekend's window, so only the first launch opens it.
    opening = "execute unless score #launched rw.day matches 1 run function monkey:wardrobe/founder/open"
    assert launch.index(opening) < launch.index("function monkey:challenges/launch")


# ---------------------------------------------------------------- no farming


ALLOWED_STATS = {"fish_caught", "animals_bred", "traded_with_villager", "enchant_item", "raid_win"}


def test_stat_challenges_use_only_stats_that_take_real_play():
    """No movement (an AFK water stream, a boat, a minecart or a horse in a loop counts it), no time online,
    and nothing about other players: kills, deaths or damage."""
    for c in challenges.POOL:
        for stat in c.get("stat", []):
            assert stat in ALLOWED_STATS, stat
            assert not stat.endswith("_one_cm") and "time" not in stat and "player" not in stat


def test_mining_counts_blocks_mined_minus_the_same_blocks_placed():
    for c in challenges.POOL:
        if "mine" not in c:
            continue
        counted = challenges.counters(c)
        mined = [crit.split(":", 1)[1] for _, crit, sign in counted if sign > 0]
        placed = [crit.split(":", 1)[1] for _, crit, sign in counted if sign < 0]
        assert all(crit.startswith("minecraft.mined:") for _, crit, sign in counted if sign > 0)
        assert all(crit.startswith("minecraft.used:") for _, crit, sign in counted if sign < 0)
        assert mined == placed == [f"minecraft.{b}" for b in c["mine"]]
        progress = datapack(f"{FN}/progress/{c['id']}.mcfunction")
        for objective, _, sign in counted:
            assert f"@s rc.{c['kind']} {'+=' if sign > 0 else '-='} @s {objective}" in progress
        assert f"execute if score @s rc.{c['kind']} matches ..-1 run scoreboard players set @s rc.{c['kind']} 0" \
            in progress


def test_kill_challenges_never_count_players():
    for c in challenges.POOL:
        if "kill" not in c:
            continue
        assert "player" not in c["kill"]
        tag = json.loads(datapack(f"data/monkey/tags/entity_type/challenges/{c['id']}.json"))
        ids = [v if isinstance(v, str) else v["id"] for v in tag["values"]]
        assert "minecraft:player" not in ids
        assert set(ids) >= {f"minecraft:{m}" for m in c["kill"]}
        optional = [v for v in tag["values"] if isinstance(v, dict)]
        assert all(v["required"] is False for v in optional)
        advancement = json.loads(datapack(f"data/monkey/advancement/challenges/{c['id']}.json"))
        criterion = advancement["criteria"]["kill"]
        assert criterion["trigger"] == "minecraft:player_killed_entity"
        assert criterion["conditions"]["entity"] == [{
            "condition": "minecraft:entity_properties", "entity": "this",
            "predicate": {"minecraft:entity_type": f"#monkey:challenges/{c['id']}"}}]


def test_loot_counts_a_structure_chest_once_from_any_table():
    loot = next(c for c in challenges.POOL if c.get("loot"))
    advancement = json.loads(datapack(f"data/monkey/advancement/challenges/{loot['id']}.json"))
    assert len(advancement["requirements"]) == 1   # any one criterion fires it (OR)
    assert set(advancement["requirements"][0]) == set(advancement["criteria"])
    tables = [c["conditions"]["loot_table"] for c in advancement["criteria"].values()]
    assert all(t.startswith("minecraft:chests/") for t in tables)
    assert len(tables) == len(set(tables)) == len(challenges.LOOT_TABLES)
    assert "minecraft:chests/spawn_bonus_chest" not in tables


def test_rewards_count_one_and_take_the_advancement_back():
    data = wardrobe.datapack_files()
    for path, text in data.items():
        if path.startswith("data/monkey/advancement/challenges/"):
            reward = json.loads(text)["rewards"]["function"]
            name = path.removeprefix("data/monkey/advancement/").removesuffix(".json")
            body = data[f"data/{reward.replace(':', '/function/', 1)}.mcfunction"]
            assert f"advancement revoke @s only monkey:{name}" in body


def test_visits_are_checked_only_while_the_challenge_is_on():
    for c in challenges.POOL:
        for group, structures in c.get("visit", {}).items():
            advancement = json.loads(datapack(f"data/monkey/advancement/challenges/{c['id']}/{group}.json"))
            [player] = advancement["criteria"]["visit"]["conditions"]["player"]
            assert player["condition"] == "minecraft:all_of"
            week, flag, place = player["terms"]
            index = challenges.of_kind(c["kind"]).index(c)
            assert week["condition"] == "minecraft:value_check"
            assert week["range"] == {"min": index, "max": index}
            assert week["value"] == {"type": "minecraft:score", "score": "rc.week",
                                     "target": {"type": "minecraft:fixed", "name": f"#{c['kind']}"}}
            assert flag["condition"] == "minecraft:inverted"
            assert flag["term"] == {"condition": "minecraft:entity_scores", "entity": "this",
                                    "scores": {f"rc.{c['id']}.{group}": {"min": 1}}}
            assert place["predicate"] == {"minecraft:location": {"structures": [f"minecraft:{s}" for s in structures]}}
            assert len(c["visit"]) >= c["goal"]


def test_every_generated_pack_uses_26_2s_shapes():
    """26.2 reads a condition's kind from "condition" and a function's from "function", takes a list of conditions
    per criterion field and a "functions" list per loot entry. 26.3's shapes fail the whole pack's load (seen in a
    boot), and a bare object in a criterion field can parse as a predicate that matches anything."""
    old_keys = {"test", "loot_tables", "type_specific", "modifier"}
    # No generated pack defines an enchantment since the relaunch dropped PvP grace and the Fire Aspect ban.
    kinds = ("advancement", "loot_table", "predicate", "item_modifier")
    not_a_type = re.compile(r"minecraft:(.*_of|inverted|entity_.*|value_check|int_value_check|survives_explosion"
                            r"|location_check|set_.*|copy_.*|fill_player_head)")

    def walk(node, path):
        if isinstance(node, dict):
            assert not old_keys & set(node), f"{path}: 26.3 key in {sorted(old_keys & set(node))}"
            assert not not_a_type.fullmatch(str(node.get("type"))), f"{path}: 26.3 names this by type: {node['type']}"
            for key, value in node.items():
                walk(value, f"{path}.{key}")
        elif isinstance(node, list):
            for i, value in enumerate(node):
                walk(value, f"{path}[{i}]")

    seen = dict.fromkeys(kinds, 0)
    packs = REPO.monkey / "datapacks"
    for file in packs.rglob("data/*/*/**/*.json"):
        kind = file.relative_to(packs).parts[3]   # <pack>/data/<namespace>/<kind>/...
        if kind not in kinds:
            continue
        seen[kind] += 1
        document = json.loads(file.read_text(encoding="utf-8"))
        walk(document, str(file))
        for criterion in document.get("criteria", {}).values() if kind == "advancement" else ():
            for field, value in criterion.get("conditions", {}).items():
                if field in ("player", "entity", "location"):
                    assert isinstance(value, list), f"{file}: {field} is not a list"
        for pool in document.get("pools", []) if kind == "loot_table" else ():
            assert "condition" not in pool, file
    # No pack writes item modifiers since the wardrobe skins were retired: any that come back are walked too.
    assert all(n for kind, n in seen.items() if kind != "item_modifier"), seen


def test_events_count_only_from_this_week():
    event = next(c for c in challenges.POOL if c.get("event"))
    progress = datapack(f"{FN}/progress/{event['id']}.mcfunction")
    assert f"execute if score @s ev.seen >= #firstevent rc.week run scoreboard players set @s rc.{event['kind']} 1" \
        in progress


def test_each_challenge_finishes_once_a_week():
    for c in challenges.POOL:
        progress = datapack(f"{FN}/progress/{c['id']}.mcfunction")
        assert (f"execute if score @s rc.{c['kind']} matches {c['goal']}.. unless score @s rc.{c['id']}.done "
                f"matches 1 run function monkey:challenges/done/{c['id']}") in progress
        done = datapack(f"{FN}/done/{c['id']}.mcfunction").splitlines()
        assert f"scoreboard players set @s rc.{c['id']}.done 1" in done
        assert done.count("scoreboard players add @s rw.challenges 1") == 1


# ---------------------------------------------------------------- the pack as a whole


def test_every_function_the_wardrobe_pack_calls_exists():
    data = wardrobe.datapack_files()
    defined = {p.removeprefix("data/monkey/function/").removesuffix(".mcfunction")
               for p in data if p.startswith("data/monkey/function/")}
    other_packs = {p.removeprefix("data/monkey/function/").removesuffix(".mcfunction")
                   for p in rules.rules_files() if p.startswith("data/monkey/function/")}
    called = set()
    for path, text in data.items():
        if path.endswith(".mcfunction"):
            called |= set(re.findall(r"function monkey:([a-z0-9_/.]+)", text))
        elif "/advancement/" in path:
            called.add(json.loads(text)["rewards"]["function"].removeprefix("monkey:"))
    assert called - defined - other_packs == set()


def test_the_trigger_is_enabled_and_opens_the_page():
    second = datapack(f"{FN}/second.mcfunction").splitlines()
    assert "scoreboard players enable @a challenges" in second
    use = datapack(f"{FN}/use.mcfunction").splitlines()
    assert use == ["# Runs as a player who just used /trigger challenges: the wardrobe's menu (its challenges page).",
                   "function monkey:wardrobe/menu_challenges", "scoreboard players set @s challenges 0",
                   "scoreboard players enable @s challenges"]


def test_the_weekly_hello_lists_the_three():
    greet = datapack(f"{FN}/greet.mcfunction").splitlines()
    assert "scoreboard players operation @s rc.seen = #week rc.week" in greet
    assert "function monkey:challenges/lines" in greet
    assert '"command":"/trigger challenges"' in greet[2]


# ---------------------------------------------------------------- the VPS


def test_the_week_script_sends_the_commands_hourly():
    script = (REPO.root / "deploy" / "monkey-week.sh").read_bytes()
    assert b"\r" not in script and script.isascii()
    text = script.decode()
    assert text.startswith("#!/bin/sh\n")
    # A timed job: it names its tool, and deploy/lib.sh's timed_job runs `commands` and `send`.
    assert "JOB_TOOL=challenges.py\n" in text and text.endswith('\ntimed_job "$@"\n')
    lib = (REPO.root / "deploy" / "lib.sh").read_text(encoding="utf-8")
    assert 'python3 -B "$lib_tool" commands "$@"' in lib
    # Python sends and reads the answers (tools/rcon.py); the shell keeps no copy of the refusals.
    assert '"$lib_tool" send "$@" --docker "$LIVE_DIR/docker"' in lib and "Unknown function" not in text + lib
    assert "--check" in text and "--install" in text
    # Its three settings are read without sourcing the env file (which holds the webhooks), and never a password.
    assert "monkey-deploy.env" in text and "monkey-deploy.env" in lib
    assert re.findall(r"^\s*(?:\.|source)\s.*", text, re.M) == ['. "$(dirname -- "$0")/lib.sh"']
    assert "WEBHOOK_URL" not in text and "rcon.password" not in text and "RCON_PASSWORD" not in text
    service = (REPO.root / "deploy" / "monkey-week.service").read_text(encoding="utf-8")
    assert "User=monkey" in service and "ExecStart=/bin/sh /srv/monkey/repo/deploy/monkey-week.sh" in service
    timer = (REPO.root / "deploy" / "monkey-week.timer").read_text(encoding="utf-8")
    assert "Persistent=true" in timer
    assert re.search(r"^OnCalendar=\*-\*-\* \*:00:30$", timer, re.M)
    for unit in ("monkey-week.service", "monkey-week.timer"):
        assert b"\r" not in (REPO.root / "deploy" / unit).read_bytes()
