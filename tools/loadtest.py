"""Load-test an installed server package with fake players, and profile it.

  python tools/loadtest.py C:/temp/monkey-test/MonkeySMP-Server --carpet C:/Downloads/fabric-carpet-26.2.jar
  python tools/loadtest.py /tmp/monkey-test/MonkeySMP-Server --bots
      --bots is for the Paper build, which has no Carpet: it installs mineflayer with npm into the results folder and
      joins real clients (tools/loadtest_bots.mjs) that log in, stand or walk, and stay. For the run it sets the copy's
      server.properties to offline mode with the whitelist off (the bots have no accounts), and proxy protocol off in
      config/paper-global.yml (they connect straight, not through the tunnel); it puts both back after.
      Starts the server in that folder (an unzipped release installed once, e.g. by tests/smoke.ps1, so it
      has its own ports and a world), spawns --players fake players with Carpet over RCON, waits --warmup
      seconds, then samples `tick query` every 10 s for --minutes while Java Flight Recorder records CPU
      samples. Writes <folder>/loadtest/<name>/: summary.json, samples.jsonl, profile.txt (where the main
      thread spent that window) and server.log. Then stops the server and takes Carpet out again.

  Scenarios (--scenario):
      still    players stand on the ground: the steady cost of having them online
      walk     players sprint and jump in a straight line: they load and generate chunks as they go
      explore  players are teleported outward along spokes every 5 s: worst case, all new terrain

  --without SLUG [SLUG ...] moves those mods (manifest slugs) out of server/mods for the run and puts them
  back afterwards, to measure what a mod costs.

  --spark also runs spark's profiler on every thread over the measured minutes and puts its viewer link
  (spark.lucko.me) in summary.json. profile.txt covers only the main thread; on a machine with few cores
  the other threads (chunk workers, Distant Horizons, BlueMap, GC) compete with it for CPU.

Use a throwaway copy: fake players leave player data behind, and walk/explore generate terrain, so later
runs on the same world measure something different. Carpet is not part of the pack; download the Fabric
build for the pack's Minecraft version from https://modrinth.com/mod/carpet.
"""
import argparse
import contextlib
import json
import math
import os
import re
import shutil
import socket
import statistics
import struct
import subprocess
import sys
import time
import zipfile
from collections import Counter
from datetime import datetime
from pathlib import Path

SAMPLE_EVERY_S = 10
SPAWN_TIMEOUT_S = 120
FORMATTING = re.compile("\u00a7.")
# Mixin handlers carry the mod id in their name: handler$ben000$fabric-biome-api-v1$finalizeWorldGen.
MIXIN = re.compile(r"\$[a-z]{3}\d{3}\$([A-Za-z0-9_.-]+)\$")
VANILLA = ("net.minecraft.", "com.mojang.", "java.", "javax.", "jdk.", "sun.", "it.unimi.", "com.google.",
           "io.netty.", "org.slf4j.", "org.apache.", "net.fabricmc.loader.", "org.spongepowered.", "org.objectweb.")
# A viewer link, not one of spark's pointers to its docs (https://spark.lucko.me/docs/...), which it also prints.
SPARK_URL = re.compile(r"https://spark\.lucko\.me/(?!docs\b)[A-Za-z0-9]+(?![A-Za-z0-9/])")


class Rcon:
    def __init__(self, port: int, password: str):
        self.sock = socket.create_connection(("127.0.0.1", port), timeout=300)
        self.id = 0
        self._send(3, password)
        if self._recv()[0] == -1:
            raise SystemExit("RCON login failed: check rcon.password in server.properties")

    def _send(self, kind: int, body: str):
        self.id += 1
        data = struct.pack("<ii", self.id, kind) + body.encode() + b"\x00\x00"
        self.sock.sendall(struct.pack("<i", len(data)) + data)

    def _recv(self) -> tuple[int, str]:
        data = self._exact(struct.unpack("<i", self._exact(4))[0])
        return struct.unpack("<i", data[:4])[0], data[8:-2].decode(errors="replace")

    def _exact(self, n: int) -> bytes:
        buf = b""
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise ConnectionError("RCON connection closed")
            buf += chunk
        return buf

    def cmd(self, command: str) -> str:
        self._send(2, command)
        return FORMATTING.sub("", self._recv()[1])


def read_properties_text(text: str) -> dict[str, str]:
    props = {}
    for line in text.splitlines():
        if "=" in line and not line.startswith("#"):
            key, value = line.split("=", 1)
            props[key] = value
    return props


def read_properties(path: Path) -> dict[str, str]:
    return read_properties_text(path.read_text(encoding="utf-8"))


# What --bots changes in the copy's server.properties, and puts back afterwards: the bots have no Mojang accounts
# and aren't on the whitelist.
OFFLINE = {"online-mode": "false", "white-list": "false", "enforce-whitelist": "false",
           "enforce-secure-profile": "false"}


def offline_properties(text: str) -> str:
    """server.properties with OFFLINE's settings, everything else as it was."""
    lines, seen = [], set()
    for line in text.splitlines():
        key = line.split("=", 1)[0] if "=" in line and not line.startswith("#") else None
        if key in OFFLINE:
            lines.append(f"{key}={OFFLINE[key]}")
            seen.add(key)
        else:
            lines.append(line)
    lines += [f"{k}={v}" for k, v in OFFLINE.items() if k not in seen]
    return "\n".join(lines) + "\n"


# Behind the playit.gg tunnel Paper expects a PROXY header first (docs/relaunch/home-box.md); the bots connect
# straight to the copy, so --bots turns it off there for the run.
PROXY_PROTOCOL = re.compile(r"^(\s+proxy-protocol:\s*)true\s*$", re.M)


def without_proxy_protocol(text: str) -> str:
    """paper-global.yml with proxies.proxy-protocol off, everything else as it was."""
    return PROXY_PROTOCOL.sub(r"\1false", text)


BOTS_SCRIPT = Path(__file__).with_name("loadtest_bots.mjs")
# mineflayer speaks 26.1; ViaBackwards in the pack lets it onto the 26.2 server, as it does older real clients.
MINEFLAYER = "mineflayer@4.39.1"


def bots_command(node: str, script: Path, port: int, names: list[str], scenario: str) -> list[str]:
    """The command that joins the bots: real clients that log in, move and stay, on Paper where Carpet doesn't run."""
    return [node, str(script), "--port", str(port), "--scenario", scenario, *names]


def install_bots(npm: str, folder: Path) -> Path:
    """Copies the bot script into folder and installs mineflayer beside it, so its import finds it."""
    folder.mkdir(parents=True, exist_ok=True)
    script = folder / BOTS_SCRIPT.name
    shutil.copy2(BOTS_SCRIPT, script)
    (folder / "package.json").write_text('{"private": true, "type": "module"}\n', encoding="utf-8")
    subprocess.run([npm, "install", "--no-save", "--no-audit", "--no-fund", "--loglevel=error", MINEFLAYER],
                   cwd=folder, check=True)
    return script


def parse_tick_query(text: str) -> dict:
    """mspt_avg, p50, p95, p99 (ms) from the reply to `tick query`; {} if it has none."""
    row = {}
    if m := re.search(r"Average time per tick: ([\d.]+)ms", text):
        row["mspt_avg"] = float(m.group(1))
    if m := re.search(r"P50: ([\d.]+)ms P95: ([\d.]+)ms P99: ([\d.]+)ms", text):
        row["p50"], row["p95"], row["p99"] = map(float, m.groups())
    return row


def summarize(rows: list[dict]) -> dict:
    avg = [r["mspt_avg"] for r in rows if "mspt_avg" in r]
    if not avg:
        return {"samples": 0}
    mean = statistics.fmean(avg)
    p50 = [r["p50"] for r in rows if "p50" in r]
    return {"samples": len(avg), "mspt_mean": round(mean, 1), "mspt_median": round(statistics.median(avg), 1),
            "tps": round(min(20.0, 1000 / mean), 1), "samples_over_50ms": sum(v > 50 for v in avg),
            # the typical tick, which a few multi-second stalls (chunk generation, saving) don't skew
            "p50_median": round(statistics.median(p50), 1) if p50 else None,
            "p95_max": max((r["p95"] for r in rows if "p95" in r), default=None),
            "p99_max": max((r["p99"] for r in rows if "p99" in r), default=None)}


def owner(frames: list[str]) -> str:
    """Which mod's code a stack is running: the first mixin handler or non-vanilla class from the top. Fabric API
    hooks are skipped: they wrap vanilla code (every command passes through fabric-entity-events-v1)."""
    for frame in frames:
        if m := MIXIN.search(frame):
            if m.group(1).startswith("fabric-"):
                continue
            return m.group(1)
        if not frame.startswith(VANILLA):
            return ".".join(frame.split(".")[:3])
    return "minecraft"


def read_samples(lines, start: datetime, end: datetime, thread: str = "Server thread"):
    """Stack traces (top frame first, methods without arguments) of `thread` from `jfr print` text output,
    for samples taken between start and end (local time)."""
    when, name, frames, in_stack = None, None, [], False
    for line in lines:
        line = line.strip()
        if line.startswith("startTime = "):
            m = re.match(r"startTime = ([\d:.]+) \((\d{4}-\d{2}-\d{2})\)", line)
            when = datetime.fromisoformat(f"{m.group(2)}T{m.group(1)}") if m else None
        elif line.startswith("sampledThread = "):
            name = line.split('"')[1]
        elif line == "stackTrace = [":
            frames, in_stack = [], True
        elif in_stack and line == "]":
            in_stack = False
            if name == thread and when and start <= when <= end:
                yield frames
        elif in_stack and line != "...":
            frames.append(line.split("(", 1)[0])


def profile_report(stacks) -> str:
    total, top, owners, commands, advancements = 0, Counter(), Counter(), 0, 0
    for frames in stacks:
        total += 1
        if frames:
            top[frames[0]] += 1
        owners[owner(frames)] += 1
        if any(f.startswith("net.minecraft.commands.") for f in frames):
            commands += 1
            advancements += any("AdvancementRewards" in f for f in frames)
    if not total:
        return "no main-thread samples in the measured window\n"

    def pct(n):
        return f"{n * 100 / total:5.1f}%"
    out = [f"main-thread samples: {total}",
           f"{pct(commands)}  running commands (datapack functions, /commands); "
           f"{pct(advancements)} started by advancement rewards",
           "", "== first mod on the stack"]
    out += [f"{pct(n)}  {name}" for name, n in owners.most_common(15)]
    out += ["", "== top frames (self time)"]
    out += [f"{pct(n)}  {name}" for name, n in top.most_common(25)]
    return "\n".join(out) + "\n"


PERF_LINE = re.compile(r"^\[(\d+)\][\s|]*(.+?)\((\d+)/(\d+)\) - ([\d.]+)%/([\d.]+)%")


def perf_report(profiling_txt: str, top: int = 25) -> str:
    """The costliest parts of a `perf` report (server/profiling.txt), as % of the whole tick: the tick's main
    sections, the entity types and the datapack functions."""
    rows = [(int(m[1]), m[2].strip(), int(m[4]), float(m[6]))
            for m in map(PERF_LINE.match, profiling_txt.splitlines()) if m]
    if not rows:
        return "no profile sections found\n"
    out = ["== tick (% of the whole tick, how many per tick)"]
    out += [f"{share:5.1f}%  {'  ' * depth}{name} ({per})" for depth, name, per, share in rows
            if depth <= 5 and share >= 1]
    # An entity type's section sits right under "entities > tick" and is named like minecraft:creeper.
    entities = sorted(((share, name, per) for depth, name, per, share in rows
                       if depth == 6 and re.fullmatch(r"[a-z0-9_.-]+:[a-z0-9_/.-]+", name)), reverse=True)
    out += ["", "== entity types (% of the whole tick, how many tick per tick)"]
    out += [f"{share:5.1f}%  {name} ({per})" for share, name, per in entities[:top]] or ["(none)"]
    functions = sorted(((share, name) for _, name, _, share in rows if name.startswith("function ")), reverse=True)
    out += ["", "== datapack functions (% of the whole tick)"]
    out += [f"{share:5.1f}%  {name[len('function '):]}" for share, name in functions[:top]] or ["(none)"]
    return "\n".join(out) + "\n"


def spark_url(text: str) -> str:
    """The last spark viewer link in `text`, or "". spark answers RCON from its own thread after the reply has
    gone, but it also prints the link to the console."""
    links = SPARK_URL.findall(text)
    return links[-1] if links else ""


def wait_for_spark_url(log: Path, offset: int, timeout_s: int = 60) -> str:
    """The spark link the server prints to `log` after byte `offset`, waiting up to timeout_s for the upload."""
    deadline = time.time() + timeout_s
    while True:
        with open(log, "rb") as f:
            f.seek(offset)
            url = spark_url(f.read().decode(errors="replace"))
        if url or time.time() >= deadline:
            return url
        time.sleep(2)


def online_names(reply: str) -> set[str]:
    """Lower-cased names from the reply to `list`. Carpet can take a real account's spelling (Load12 -> load12)."""
    _, _, names = reply.partition(":")
    return {n.strip().lower() for n in names.split(",") if n.strip()}


def wait_for(check, timeout_s: int = SPAWN_TIMEOUT_S) -> bool:
    deadline = time.time() + timeout_s
    while not check():
        if time.time() >= deadline:
            return False
        time.sleep(0.5)
    return True


def kit_commands(name: str, torch: bool) -> list[str]:
    """A worn-in survival inventory for --kit. An empty fake player flatters the server: the datapacks scan every slot
    every tick, and a whole-player data read (`data get entity`, `nbt=`) has to encode every item."""
    gear = "[enchantments={unbreaking:3,mending:1}]"
    hotbar = [f"{tool}{gear}" for tool in ("diamond_sword", "diamond_pickaxe", "diamond_axe", "diamond_shovel", "bow")]
    hotbar += ["shield", "iron_spear", "cooked_beef 64", "torch 64"]
    bulk = ("cobblestone", "deepslate", "dirt", "oak_log", "oak_planks", "stick", "iron_ingot", "gold_ingot", "coal",
            "redstone", "lapis_lazuli", "copper_ingot", "bread", "arrow", "rotten_flesh", "bone", "string", "gunpowder")
    slots = [(f"hotbar.{i}", item) for i, item in enumerate(hotbar)]
    slots += [(f"inventory.{i}", f"{item} 32") for i, item in enumerate(bulk)]
    slots += [(f"armor.{part}", f"diamond_{piece}{gear}") for part, piece in
              (("head", "helmet"), ("chest", "chestplate"), ("legs", "leggings"), ("feet", "boots"))]
    if torch:
        slots.append(("weapon.offhand", "torch 64"))
    return [f"item replace entity {name} {slot} with minecraft:{item}" for slot, item in slots]


def give_kit(rcon: Rcon, name: str, torch: bool) -> int:
    """Give the kit and return how many commands the server refused: a refused one leaves the slot empty, which is the
    flattered run --kit exists to prevent, and only its reply says so."""
    refused = 0
    for command in kit_commands(name, torch):
        reply = rcon.cmd(command)
        if "Replaced" not in reply:
            refused += 1
            print(f"WARNING: {command} -> {reply.strip()[:120]}", flush=True)
    return refused


def spawn_players(rcon: Rcon, names: list[str], scenario: str, radius: int, kit: bool = False,
                  bots: bool = False) -> int:
    """Carpet removes a fake player that dies, so each must be protected before it can fall: its chunk loaded first
    (a player over a chunk still generating falls into the void) and its effects given once it has really joined
    (`player spawn` returns before that, and the commands after it then find nobody). A player that can't get in is
    skipped with a warning, not fatal: players_online_min records it, and one miss shouldn't lose a whole run. Returns
    how many kit commands the server refused."""
    refused = 0
    for i, name in enumerate(names):
        angle = 2 * math.pi * i / len(names)
        x, z = (0, 0) if scenario == "explore" else (radius * math.cos(angle), radius * math.sin(angle))
        rcon.cmd(f"forceload add {x:.0f} {z:.0f}")
        if not wait_for(lambda x=x, z=z: "passed" in rcon.cmd(f"execute if loaded {x:.0f} 64 {z:.0f}")):
            print(f"WARNING: the chunk for {name} at {x:.0f} {z:.0f} did not load; skipping them", flush=True)
            rcon.cmd(f"forceload remove {x:.0f} {z:.0f}")
            continue
        if not bots:
            rcon.cmd(f"player {name} spawn at {x:.0f} 200 {z:.0f} facing {math.degrees(angle):.0f} 0 "
                     "in minecraft:overworld in survival")
        # A bot joins by itself (bots_command), at spawn: wait for it, then move it like a fake player.
        if not wait_for(lambda name=name: name.lower() in online_names(rcon.cmd("list"))):
            print(f"WARNING: {name} did not join; skipping them", flush=True)
            rcon.cmd(f"forceload remove {x:.0f} {z:.0f}")
            continue
        rcon.cmd(f"effect give {name} minecraft:resistance infinite 255 true")
        rcon.cmd(f"effect give {name} minecraft:saturation infinite 255 true")
        if bots:
            rcon.cmd(f"gamemode survival {name}")
            rcon.cmd(f"tp {name} {x:.0f} 200 {z:.0f}")
        rcon.cmd(f"spreadplayers {x:.0f} {z:.0f} 0 1 false {name}")
        rcon.cmd(f"forceload remove {x:.0f} {z:.0f}")
        if kit:
            refused += give_kit(rcon, name, torch=i % 2 == 0)
        if scenario == "walk" and not bots:  # bots walk by themselves (loadtest_bots.mjs)
            for action in ("sprint", "move forward", "jump continuous"):
                rcon.cmd(f"player {name} {action}")
        time.sleep(0.5)
    return refused


def java_tool(root: Path, name: str) -> Path:
    """The package's own java or jfr: java/<build>/bin/ on Windows and Linux, deeper (Contents/Home/bin) on macOS."""
    exe = name + (".exe" if os.name == "nt" else "")
    found = sorted(p for p in (root / "java").rglob(exe) if p.parent.name == "bin")
    if not found:
        raise SystemExit(f"no {exe} under {root / 'java'}: is this an installed server package?")
    return found[0]


def powershell(root: Path) -> list[str]:
    """The PowerShell the package's launchers use: Windows PowerShell, else pwsh from the PATH or the pinned copy."""
    if os.name == "nt":
        return ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass"]
    pwsh = shutil.which("pwsh") or next((str(p) for p in sorted((root / "pwsh").rglob("pwsh")) if p.is_file()), None)
    if not pwsh:
        raise SystemExit("PowerShell 7 (pwsh) not found: start the server once with sh start.sh, which installs it")
    return [pwsh, "-NoProfile"]


def launch_arguments(root: Path, memory_gb: int) -> list[str]:
    """The JVM and server arguments the package's own launcher uses (Get-LaunchArguments in Monkey.psm1)."""
    script = (f"Import-Module '{root / 'monkey' / 'Monkey.psm1'}'; "
              f"$ctx = New-MonkeyContext -Root '{root}' -MonkeyDir '{root / 'monkey'}' -NonInteractive; "
              f"Get-LaunchArguments -Manifest $ctx.Manifest -MemoryGB {memory_gb}")
    out = subprocess.run([*powershell(root), "-Command", script],
                         capture_output=True, text=True, check=True).stdout
    return [line for line in out.splitlines() if line.strip()]


def wait_for_rcon(proc: subprocess.Popen, port: int, password: str, timeout_s: int) -> Rcon:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if proc.poll() is not None:
            raise SystemExit(f"the server exited with code {proc.returncode} while starting; see server.log")
        try:
            rcon = Rcon(port, password)
            rcon.cmd("list")
            return rcon
        except (OSError, ConnectionError):
            time.sleep(5)
    raise SystemExit(f"RCON did not answer within {timeout_s} s")


def planned_parking(root: Path, slugs: list[str], parked: Path) -> list[tuple[Path, Path]]:
    """(jar in server/mods, where it waits during the run) for each mod slug to leave out."""
    manifest = json.loads((root / "monkey" / "manifest.json").read_text(encoding="utf-8"))
    files = {m["slug"]: m["file"] for m in manifest.get("mods", [])}
    unknown = [s for s in slugs if s not in files]
    if unknown:
        raise SystemExit(f"not mods in the manifest: {', '.join(unknown)}")
    return [(root / "server" / "mods" / files[s], parked / files[s]) for s in slugs]


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    ap.add_argument("root", type=Path, help="an installed server package (the folder with monkey/ and server/)")
    driver = ap.add_mutually_exclusive_group(required=True)
    driver.add_argument("--carpet", type=Path, help="the Carpet mod jar for the pack's Minecraft version (Fabric)")
    driver.add_argument("--bots", action="store_true",
                        help="join real clients with mineflayer (Paper has no Carpet); needs node and npm")
    ap.add_argument("--node", default="node", help="--bots: the node to run them with")
    ap.add_argument("--npm", default="npm", help="--bots: the npm that installs mineflayer")
    ap.add_argument("--players", type=int, default=25)
    ap.add_argument("--scenario", choices=("still", "walk", "explore"), default="still")
    ap.add_argument("--minutes", type=float, default=5)
    ap.add_argument("--warmup", type=int, default=120, help="seconds between spawning players and measuring")
    ap.add_argument("--memory-gb", type=int, default=8)
    ap.add_argument("--radius", type=int, default=500, help="still/walk: players start this far from 0,0")
    ap.add_argument("--kit", action="store_true", help="give each player a survival inventory (half hold a torch)")
    ap.add_argument("--without", nargs="*", default=[], metavar="SLUG", help="mods to leave out for this run")
    ap.add_argument("--keep-recording", action="store_true",
                    help="keep rec.jfr (the whole run, startup included) to dig into a stall with `jfr print`")
    ap.add_argument("--spark", action="store_true",
                    help="also profile every thread with spark while measuring; the link goes in summary.json")
    ap.add_argument("--name", help="results folder name (default: scenario-players[-without-...]-time)")
    args = ap.parse_args(argv)

    root = args.root.resolve()
    server = root / "server"
    props = read_properties(server / "server.properties")
    port, rcon_port = int(props["server-port"]), int(props["rcon.port"])
    for p in (port, rcon_port):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", p)) == 0:
                raise SystemExit(f"something already listens on port {p}; stop it or use another installed copy")
    name = args.name or "-".join([args.scenario, str(args.players)] + (["without", *args.without] if args.without
                                                                         else []) + [time.strftime("%Y%m%d-%H%M")])
    out = root / "loadtest" / name
    out.mkdir(parents=True, exist_ok=True)
    java = java_tool(root, "java")
    jfr = java_tool(root, "jfr")
    jvm = launch_arguments(root, args.memory_gb)
    recording = out / "rec.jfr"
    # JFR writes its chunks here as it goes, so a server that hangs and gets killed still leaves a readable trail.
    repository = out / "jfr-chunks"
    repository.mkdir(exist_ok=True)

    # Planned first: it can refuse (an unknown --without), and nothing has been changed yet to put back.
    moves = planned_parking(root, args.without, root / "loadtest" / "parked")
    added_carpet, carpet, bots_proc, bots_log = False, None, None, None
    properties, paper_global = server / "server.properties", server / "config" / "paper-global.yml"
    original_properties = properties.read_text(encoding="utf-8")
    original_paper = paper_global.read_text(encoding="utf-8") if paper_global.exists() else None
    if args.carpet:
        carpet = server / "mods" / args.carpet.name
        added_carpet = not carpet.exists()
        if added_carpet:
            shutil.copy2(args.carpet, carpet)
    else:
        bots_script = install_bots(args.npm, out / "bots")
        properties.write_text(offline_properties(original_properties), encoding="utf-8")
        if original_paper is not None:
            paper_global.write_text(without_proxy_protocol(original_paper), encoding="utf-8")
    proc = None
    try:
        for src, dst in moves:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(src, dst)
        log = open(out / "server.log", "w", encoding="utf-8")
        cmd = [str(java), f"-XX:FlightRecorderOptions=repository={repository}",
               f"-XX:StartFlightRecording=settings=profile,filename={recording},dumponexit=true", *jvm]
        proc = subprocess.Popen(cmd, cwd=server, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
        print(f"started java (pid {proc.pid}); waiting for RCON on {rcon_port}", flush=True)
        rcon = wait_for_rcon(proc, rcon_port, props["rcon.password"], 900)
        names = [f"Load{i:02d}" for i in range(args.players)]
        if args.bots:
            bots_log = open(out / "bots.log", "w", encoding="utf-8")
            bots_proc = subprocess.Popen(bots_command(args.node, bots_script, port, names, args.scenario),
                                         cwd=out / "bots", stdin=subprocess.DEVNULL, stdout=bots_log,
                                         stderr=subprocess.STDOUT)
        kit_refused = spawn_players(rcon, names, args.scenario, args.radius, args.kit, bots=args.bots)
        print(rcon.cmd("list"), flush=True)
        print(f"warming up {args.warmup} s", flush=True)
        time.sleep(args.warmup)

        start = datetime.now()
        if args.spark:
            rcon.cmd("spark profiler start --thread *")
        end_at = time.time() + args.minutes * 60
        perf_at = start.timestamp() + args.minutes * 30  # Minecraft's own 10 s profile, halfway through
        rows, last = [], 0.0
        with open(out / "samples.jsonl", "w", encoding="utf-8") as samples:
            while time.time() < end_at:
                if args.scenario == "explore":
                    far = 32 + 5.6 * (time.time() - start.timestamp())  # sprinting pace (5.6 blocks/s)
                    for i, n in enumerate(names):
                        a = 2 * math.pi * i / len(names)
                        rcon.cmd(f"tp {n} {far * math.cos(a):.1f} 200 {far * math.sin(a):.1f}")
                if perf_at and time.time() >= perf_at:
                    rcon.cmd("perf start")  # names each datapack function; JFR can't
                    perf_at = 0
                if time.time() - last >= SAMPLE_EVERY_S:
                    row = {"t": round(time.time(), 1), "online": len(online_names(rcon.cmd("list"))),
                           **parse_tick_query(rcon.cmd("tick query"))}
                    rows.append(row)
                    samples.write(json.dumps(row) + "\n")
                    samples.flush()
                    last = time.time()
                    print(time.strftime("%H:%M:%S"), row, flush=True)
                time.sleep(5 if args.scenario == "explore" else 1)
        end = datetime.now()
        # ServerCore lowers view and simulation distance while ticks run long, so a good tick time can come at
        # the price of shorter distances: this says where they ended up.
        servercore = rcon.cmd("servercore status").strip() if args.carpet else ""
        spark = ""
        if args.spark:
            seen = (out / "server.log").stat().st_size
            rcon.cmd(f"spark profiler stop --comment {name}")  # uploads the profile
            spark = wait_for_spark_url(out / "server.log", seen)
            print(f"spark profile: {spark or 'no link (see server.log)'}", flush=True)
        if bots_proc:
            bots_proc.terminate()
        else:
            for n in names:
                rcon.cmd(f"player {n} kill")
        with contextlib.suppress(ConnectionError):  # the server can close RCON before it replies
            rcon.cmd("stop")
        proc.wait(timeout=300)
    finally:
        if proc and proc.poll() is None:
            proc.kill()
            print(f"killed the server; JFR chunks (with periodic thread dumps) are in {repository}", flush=True)
            proc.wait()
        if bots_proc and bots_proc.poll() is None:
            bots_proc.kill()
        if bots_proc:
            bots_proc.wait()
        if bots_log:
            bots_log.close()
        if added_carpet:
            carpet.unlink(missing_ok=True)
        properties.write_text(original_properties, encoding="utf-8")
        if original_paper is not None:
            paper_global.write_text(original_paper, encoding="utf-8")
        for src, dst in moves:
            if dst.exists():
                shutil.move(dst, src)

    for report in sorted((server / "debug").rglob("*.zip")):
        if report.stat().st_mtime >= start.timestamp():
            with zipfile.ZipFile(report) as z:
                text = next((z.read(n).decode(errors="replace") for n in z.namelist()
                             if n.endswith("server/profiling.txt")), "")
            (out / "perf.txt").write_text(perf_report(text), encoding="utf-8")
            shutil.move(report, out / report.name)
    log_text = (out / "server.log").read_text(encoding="utf-8", errors="replace")
    summary = {"scenario": args.scenario, "players": args.players, "driver": "bots" if args.bots else "carpet",
               "kit": args.kit, "kit_refused": kit_refused,
               "without": args.without,
               "memory_gb": args.memory_gb, "minutes": args.minutes, "warmup_s": args.warmup,
               **summarize(rows),
               # a run that lost players measured fewer than it says
               "players_online_min": min((r["online"] for r in rows), default=0),
               "command_limit_hits": log_text.count("Command execution stopped due to limit"),
               "cant_keep_up_warnings": log_text.count("Can't keep up!"),
               "servercore_status": servercore}
    if args.spark:
        summary["spark_profile"] = spark
    if recording.exists():
        with subprocess.Popen([str(jfr), "print", "--events", "jdk.ExecutionSample", "--stack-depth", "96",
                               str(recording)], stdout=subprocess.PIPE, text=True, encoding="utf-8",
                              errors="replace") as printer:
            (out / "profile.txt").write_text(profile_report(read_samples(printer.stdout, start, end)),
                                             encoding="utf-8")
        if not args.keep_recording:
            recording.unlink()
        shutil.rmtree(repository, ignore_errors=True)
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=1))
    if summary["players_online_min"] < args.players:
        print(f"WARNING: only {summary['players_online_min']} of {args.players} players stayed online; "
              "this run doesn't measure what it says (see server.log)")
    print(f"results: {out}")


if __name__ == "__main__":
    sys.exit(main())
