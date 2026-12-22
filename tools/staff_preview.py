"""The staff page on this computer, against a server that is made up: to look at a change to staff-ui/ and to test it.

    python3 tools/staff_preview.py               http://127.0.0.1:8140, as an owner; /login is the login page
    python3 tools/staff_preview.py --role moderator --port 8150

The page is the build in deploy/staff and the answers come from the real panel (tools/staff_panel.py), so what shows
here is what the server would show. Only the server behind it is invented: a temporary folder with players, a log,
reports and readings of the last day, and a stand-in for docker that answers the console. Nothing reaches a real
server, nobody in it is real, and the folder goes when this stops.

It stands in for Caddy too: the same security headers (read from deploy/Caddyfile.staff-login), the site's fonts and
pictures, and the login's name and role on every /api request. There is no login to pass, so it only ever listens on
127.0.0.1. staff-ui/e2e runs its browser checks against it. Stdlib only (plus tools/), as the panel is.
"""
import argparse
import contextlib
import datetime as dt
import http.client
import json
import math
import mimetypes
import re
import shutil
import sys
import tempfile
import threading
import uuid
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit

import staff_host
import staff_lookup
import staff_panel
import staff_status
import staff_watch

from repo import REPO

PORT = 8140
USER = "mango"
PAGE = REPO.root / "deploy" / "staff"
SITE = REPO.root / "site" / "public"
CADDY = REPO.root / "deploy" / "Caddyfile.staff-login"

ONLINE = ["Mangojack", "PipSqueak_", "BanjoBay", "TinCanTuna", "Figgy", "Coconaut", "Wickerby"]
# name: (hours played, days since they were last on)
PLAYERS = {"Mangojack": (212.4, 0), "PipSqueak_": (96.1, 0), "BanjoBay": (41.7, 0), "TinCanTuna": (33.0, 0),
           "Figgy": (1.2, 0), "Coconaut": (18.6, 0), "Wickerby": (64.9, 0), "OliveDrabby": (12.3, 1),
           "Peelgood": (77.7, 2), "Moss_Boss": (5.5, 3), "Sir_Vine": (0.4, 4), "Kiwibird": (143.2, 9),
           "Tangerine8": (9.8, 12), "Lemur_Lee": (2.1, 20)}
GB = 1024 ** 3
MIB = 1024 ** 2


def _id(name: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"monkey-preview:{name}"))


# ---------------------------------------------------------------- the server that isn't there


class NoDocker:
    """`docker compose` as the panel calls it, with a console that always answers."""

    def __init__(self):
        self.running = True

    def answer(self, command: str) -> str:
        first, _, rest = command.partition(" ")
        if command == "list":
            return f"There are {len(ONLINE)} of a max of 60 players online: {', '.join(ONLINE)}"
        if first == "gamerule":
            name = rest.split(" ")[0]
            return f"Gamerule {name} is currently set to: {'false' if name in ('keep_inventory', 'raids') else 'true'}"
        if first == "datapack":
            return "There are 2 data pack(s) enabled: [vanilla (built-in)], [file/monkey-spawn (world)]"
        if first == "scoreboard":
            return f"{rest.split(' ')[2]} has {0 if ' ev.' in rest else 1} [score]"
        if first == "say":
            return ""
        return f"Done: {command}"

    def __call__(self, argv, **_):
        def said(out="", code=0):
            return SimpleNamespace(returncode=code, stdout=out, stderr="")

        if argv[0] == "systemctl":
            soon = int((dt.datetime.now(dt.UTC) + dt.timedelta(hours=7)).timestamp() * 1e6)
            day = int(86400e6)
            return said(json.dumps([{"unit": f"monkey-{n}.timer", "next": soon + i * 3600 * 10 ** 6,
                                     "last": soon + i * 3600 * 10 ** 6 - day}
                                    for i, n in enumerate(("backup", "logs", "report", "restart", "staff"))]))
        if argv[:2] == ["docker", "inspect"]:
            return said(f"{dt.datetime.now(dt.UTC) - dt.timedelta(hours=31):%Y-%m-%dT%H:%M:%S}.0Z\n")
        if "ps" in argv and "-q" in argv:
            return said("" if "--status" in argv and not self.running else "0123456789abcdef\n")
        if "ps" in argv:
            return said(json.dumps({"State": "running", "Status": "Up 31 hours (healthy)", "Health": "healthy"}
                                   if self.running else {"State": "exited", "Status": "Exited (0)"}))
        if "exec" in argv:
            return said(self.answer(argv[-1]))
        self.running = "stop" not in argv
        return said()


LOG = [
    ("INFO", "BanjoBay joined the game"),
    ("INFO", "<BanjoBay> who has spare rails"),
    ("INFO", "<Mangojack> check the market, first stall"),
    ("INFO", "PipSqueak_ was slain by Mangojack using [Fig Splitter]"),
    ("INFO", "Mangojack stole a heart from PipSqueak_ (12 hearts)"),
    ("INFO", "Coconaut sold 64 Diamond for $6,400.00"),
    ("WARN", "Can't keep up! Is the server overloaded? Running 2310ms or 46 ticks behind"),
    ("INFO", "Figgy joined the game"),
    ("INFO", "Figgy has made the advancement [Stone Age]"),
    ("INFO", "<TinCanTuna> welcome figgy, spawn is safe, nowhere else is"),
    ("ERROR", "Could not pass event PlayerInteractEvent to MarketBoard v1.4.2"),
    ("INFO", "Wickerby listed 1 Totem of Undying for $4,200.00"),
    ("INFO", "[mango: Set the weather to clear]"),
    ("INFO", "<Coconaut> sold my whole mine, buying armor"),
]

FILES = {
    "server.properties": "motd=Monkey SMP\nmax-players=60\nview-distance=8\nsimulation-distance=6\ndifficulty=hard\n"
                         "pvp=true\nwhite-list=false\nspawn-protection=0\nrcon.password=made-up-for-the-preview\n",
    "world/datapacks/monkey-spawn/pack.mcmeta": json.dumps(
        {"pack": {"pack_format": 101, "description": "Builds the spawn: the tree, the market and the gate"}}),
    "crash-reports/README.txt": "The game writes its crash reports here.\n",
}

# Season 1's plugins by their slug in the release's manifest: the name each one's plugin.yml gives, and what it does.
PLUGINS = {
    "bluemap": ("BlueMap", "The live map on the web"), "chunkspawnerlimiter": ("ChunkSpawnerLimiter", ""),
    "chunky": ("Chunky", "Pre-generates chunks"), "coreprotect": ("CoreProtect", "Who changed which block"),
    "deluxetags": ("DeluxeTags", "The tags players pick with /tags"),
    "donut-auction": ("DonutAuctionHouse", "The auction house, /ah"),
    "economyshopgui": ("EconomyShopGUI", "The server's own shop"), "essentialsx": ("Essentials", "Homes and /tpa"),
    "essentialsx-spawn": ("EssentialsSpawn", ""), "fancynpcs": ("FancyNpcs", ""), "floodgate": ("floodgate", ""),
    "geyser": ("Geyser-Spigot", "Lets Bedrock players join"), "griefprevention": ("GriefPrevention", "Land claims"),
    "grimac": ("GrimAC", "Anti-cheat"), "lifestealz": ("LifeStealZ", "Hearts"), "lpc-chat": ("LPC", "Chat format"),
    "luckperms": ("LuckPerms", "Ranks and permissions"), "placeholderapi": ("PlaceholderAPI", ""),
    "pvpmanager": ("PvPManager", "Combat tag and new players' protection"), "tebex": ("Tebex", "The store"),
    "ultracosmetics": ("UltraCosmetics", ""), "vaultunlocked": ("Vault", ""), "viabackwards": ("ViaBackwards", ""),
    "viaversion": ("ViaVersion", "Newer game versions can join"), "worldedit": ("WorldEdit", ""),
    "worldguard": ("WorldGuard", "Protects spawn and the market"),
}


def reading(now: dt.datetime) -> dict:
    """staff.json as tools/staff_status.py writes it, after a quiet morning and a busy evening."""
    end = int(now.timestamp())
    rows = []
    for i in range(719, -1, -1):
        t, part = end - i * 120, 1 - i / 719
        crowd = max(0.0, math.sin(part * 2.6 * math.pi - 1.1))
        wobble = math.sin(i * 1.7) * 0.6 + math.sin(i * 0.31)
        avg = round(9 + crowd * 21 + wobble, 1)
        rows.append([t, avg, round(avg * 1.5 + abs(wobble) * 3, 1), round(crowd * 21 + abs(wobble) / 2),
                     round(52 + crowd * 14 + wobble, 1), round(18 + crowd * 47 + wobble * 2, 1)])
    for r in rows[200:206]:
        r[1:4] = [None, None, None]                      # the daily restart
    rows[-1][3] = len(ONLINE)

    def ago(**how):
        return f"{now - dt.timedelta(**how):%Y-%m-%dT%H:%M:%SZ}"

    data = {
        "version": staff_status.VERSION, "checked": ago(seconds=20), "online": True,
        "container": {"state": "running", "uptime": "31 hours", "health": "healthy"},
        "tick": {"state": "The game is running normally", "target": 20.0, "tps": 20.0, "avg": rows[-1][1],
                 "p50": 11.9, "p95": rows[-1][2], "p99": 31.0, "sample": 100},
        "players": {"count": len(ONLINE), "max": 60, "names": ONLINE},
        "host": {"memory": {"total": 16 * MIB, "available": 6 * MIB}, "swap": {"total": 2 * MIB, "free": 2 * MIB},
                 "load": [1.2, 1.1, 0.9], "threads": 8, "disk": {"total": 480 * GB, "free": 301 * GB}},
        "release": "4.0.0", "backups": {"local": ago(hours=31), "offsite": "on"},
        "problems": {"read": True, "log": {"size": 1, "head": "0", "up": True, "startup": 3},
                     "errors": [{"text": "Could not pass event PlayerInteractEvent to MarketBoard v1.4.2", "count": 3,
                                 "first": ago(hours=6), "last": ago(hours=2)}],
                     "lag": {"count": 2, "worst": 2310, "first": ago(hours=5), "last": ago(hours=4)}, "crashes": []},
        "history": rows, "packs": {"read": ago(minutes=8), "off": [], "on": []}, "growth": [], "alerts": {},
    }
    data["advice"] = staff_watch.advice(data)
    return data


def report(now: dt.datetime) -> dict:
    """One week's rule check, as tools/staff_report.py writes it."""
    monday = (now - dt.timedelta(days=now.weekday() + 7)).replace(hour=8, minute=0, second=0, microsecond=0)
    year, week, _ = monday.isocalendar()
    checks = [{"id": "theft", "rule": "Rule 4", "title": "Spawn chests"},
              {"id": "combatlog", "rule": "Rule 9", "title": "Combat logging"},
              {"id": "xray", "rule": "Rule 2", "title": "X-ray"}]

    def cell(what, count, level, *rows):
        return {"what": what, "count": count, "level": level, "more": 0, "clear": 0, "likely": 0, "unclear": 0,
                level: count,
                "evidence": [{"time": f"{monday + dt.timedelta(days=d, hours=11):%Y-%m-%d %H:%M:%S}",
                              "world": "overworld", "pos": [412, 71, -96], "what": text, "level": level}
                             for d, text in rows]}

    return {
        "week": f"{year}-W{week:02d}", "from": f"{monday:%Y-%m-%dT%H:%M:%SZ}",
        "to": f"{monday + dt.timedelta(days=7):%Y-%m-%dT%H:%M:%SZ}",
        "made": f"{monday + dt.timedelta(days=7, hours=2):%Y-%m-%dT%H:%M:%SZ}", "partial": "", "checks": checks,
        "players": [
            {"name": "Peelgood", "cells": {
                "combatlog": cell("left in a fight", 2, "clear", (1, "left 3 s after a hit from Mangojack"),
                                  (4, "left 5 s after a hit from Wickerby")),
                "theft": cell("took from the spawn chests", 1, "likely", (2, "took 12 bread from the starter chest"))}},
            {"name": "Moss_Boss", "cells": {
                "xray": cell("diamond ore per 1,000 stone", 9, "unclear", (3, "mined 9 diamond ore in 11 minutes"))}},
        ],
        "notes": ["Two logs of Wednesday are short: the server restarted twice."],
        "clean": [{"id": "dupe", "rule": "Rule 3", "title": "Copied items", "result": "nothing found"}],
        "skipped": [],
        "mining": [{"name": "Moss_Boss", "stone": 1210, "diamond": 9, "debris": 0, "rate": 7.4},
                   {"name": "Coconaut", "stone": 8840, "diamond": 21, "debris": 2, "rate": 2.4}],
        "sources": {},
    }


def make_up(folder: Path, now: dt.datetime) -> tuple[Path, Path]:
    """The server's folder and the staff page's, filled in. Returns (LIVE_DIR, STAFF_DIR)."""
    live, staff = folder / "live", folder / "staff"
    root = live / "server"
    data, stats = root / "world" / "players" / "data", root / "world" / "players" / "stats"
    for made in (live / "docker", data, stats, root / "logs", staff / "reports"):
        made.mkdir(parents=True)

    def write(path: Path, content) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content if isinstance(content, str) else json.dumps(content), encoding="utf-8", newline="\n")

    package = REPO.root / "package" / "monkey"
    shutil.copytree(package / "defaults", root, dirs_exist_ok=True)     # the settings the release ships
    for rel, text in FILES.items():
        write(root / rel, text)
    # Season 1 is a Paper server: the release's plugins as empty jars that only say who they are, one the owner added
    # and one turned off. Tebex's own settings hold a made-up key, to see it hidden.
    release = json.loads((package / "manifest.json").read_text(encoding="utf-8"))
    jars = {p["file"]: (*PLUGINS.get(p["slug"], (p["slug"], "")), p["version"]) for p in release["plugins"]}
    jars |= {"TreeFeller-1.4.jar": ("TreeFeller", "Fells a tree in one go", "1.4"),
             "OldMotd-0.9.jar.disabled": ("OldMotd", "", "0.9")}
    (root / "plugins").mkdir(exist_ok=True)
    for name, (plugin, about, version) in jars.items():
        with zipfile.ZipFile(root / "plugins" / name, "w") as z:
            z.writestr("plugin.yml", f"name: {plugin}\nversion: '{version}'\ndescription: {json.dumps(about)}\n")
    write(root / "plugins" / "Tebex" / "config.yml",
          "# The store's plugin\nbuy-command:\n  name: buy\n  enabled: true\nserver:\n"
          "  secret-key: made-up-for-the-preview\n")
    write(root / ".monkey-state.json", {"version": release["version"], "server_type": "paper",
                                        "plugins": [p["file"] for p in release["plugins"]], "mods": []})
    write(root / "usercache.json", [{"uuid": _id(n), "name": n} for n in PLAYERS])
    write(root / "whitelist.json", [])
    write(root / "ops.json", [{"uuid": _id("Mangojack"), "name": "Mangojack", "level": 4}])
    write(root / "banned-players.json", [{"uuid": _id("Lemur_Lee"), "name": "Lemur_Lee", "reason": "Flying"}])
    write(root / "banned-ips.json", [])
    for name, (hours, days) in PLAYERS.items():
        write(stats / f"{_id(name)}.json",
              {"stats": {"minecraft:custom": {"minecraft:play_time": int(hours * 72000)}}})
        seen = data / f"{_id(name)}.dat"
        seen.write_bytes(b"")
        when = (now - dt.timedelta(days=days, minutes=len(name))).timestamp()
        staff_panel.os.utime(seen, (when, when))
    write(root / "logs" / "latest.log", "".join(
        f"[{now - dt.timedelta(minutes=3 * (len(LOG) * 3 - i)):%H:%M:%S}] [Server thread/{level}]: {text}\n"
        for i, (level, text) in enumerate(LOG * 3)))

    week = report(now)
    write(staff / "reports" / f"{week['week']}.json", week)
    done = [(2, "mango", "command", "weather clear"), (9, "papaya", "command", "kick Peelgood Mind the rules"),
            (26, "mango", "save", "server/plugins/PvPManager/config.yml"), (50, "papaya", "note", "Moss_Boss"),
            (74, "mango", "restart", "")]
    write(staff / "actions.log", "".join(
        f"{staff_panel.stamp(now - dt.timedelta(hours=h))} {who} {what} {on}".rstrip() + "\n"
        for h, who, what, on in reversed(done)))
    return live, staff


def make_panel(folder: Path) -> staff_panel.Panel:
    now = dt.datetime.now(dt.UTC)
    live, staff = make_up(folder, now)
    nothing = folder / "nothing"
    panel = staff_panel.Panel(live, staff, REPO.root, lock_file=folder / "lock", run=NoDocker(),
                              spawn=lambda argv, log: 0, alive=lambda pid: False, post=lambda url, line: None,
                              backup_settings=nothing, backup_failing=nothing, standings=folder / "standings")
    for name, role in ((USER, "owner"), ("papaya", "admin"), ("guava", "moderator")):
        panel.auth.add_user("preview", name, role)
    # Modrinth is not asked: it knows of no newer file, and a search finds nothing.
    updates = staff_lookup.updates(panel)
    updates.post, updates.get = lambda url, body: {}, lambda url: []
    staff_host.host(panel).fetch = lambda url, most: b'{"hits": []}'
    return panel


# ---------------------------------------------------------------- Caddy, in short


def headers() -> dict[str, str]:
    """The security headers deploy/Caddyfile.staff-login sends with everything."""
    block = re.search(r"\n\theader \{\n(.*?)\n\t\}", CADDY.read_text(encoding="utf-8"), re.S)
    return dict(re.findall(r'^\s*([\w-]+) "([^"]*)"$', block[1], re.M))


def static(path: str) -> Path | None:
    """The file Caddy would serve for `path`, or None."""
    root = SITE if path.startswith(("/fonts/", "/img/")) else PAGE
    for name in (path.lstrip("/") or "index.html", f"{path.lstrip('/')}.html"):
        found = (root / name).resolve()
        if found.is_relative_to(root.resolve()) and found.is_file():
            return found
    return None


class Front(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format, *args):
        pass

    def do(self):
        path = urlsplit(self.path).path
        if path.startswith(("/api/", "/auth/")):
            return self.panel()
        if path == "/staff.json":                    # taken now, as the 2-minute job would have it
            return self.send(200, json.dumps(reading(dt.datetime.now(dt.UTC))).encode(),
                             {"Content-Type": "application/json"})
        found = static(path) if self.command == "GET" else None
        kind = mimetypes.guess_type(found.name)[0] if found else None
        return self.send(200 if found else 404, found.read_bytes() if found else b"",
                         {"Content-Type": kind or "application/octet-stream"})

    do_GET = do_POST = do_PUT = do_DELETE = do

    def panel(self):
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        sent = {k: v for k, v in self.headers.items()
                if k.lower() not in ("host", "connection", "content-length", "x-staff-user", "x-staff-role")}
        if self.path.startswith("/api/"):
            sent |= {"X-Staff-User": USER, "X-Staff-Role": self.server.role}
        ask = http.client.HTTPConnection("127.0.0.1", self.server.behind, timeout=60)
        with contextlib.closing(ask):
            ask.request(self.command, self.path, body=body or None, headers=sent)
            got = ask.getresponse()
            self.send(got.status, got.read(), {k: v for k, v in got.getheaders()
                                               if k.lower() in ("content-type", "content-disposition", "set-cookie")})

    def send(self, code: int, body: bytes, extra: dict[str, str]):
        self.send_response(code)
        for name, value in {**self.server.headers, **extra, "Content-Length": str(len(body))}.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)


class Door(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        """A browser that closes a page drops its open connections: nothing to print a traceback for."""
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(request, client_address)


@contextlib.contextmanager
def serving(port: int = 0, role: str = "owner"):
    """The staff page against the made-up server, while the block runs. Gives its address."""
    with tempfile.TemporaryDirectory(prefix="staff-preview-", ignore_cleanup_errors=True) as folder:
        panel = make_panel(Path(folder))
        behind = staff_panel.PanelServer(panel, "127.0.0.1", 0)
        front = Door(("127.0.0.1", port), Front)
        front.behind, front.role, front.headers = behind.server_address[1], role, headers()
        for each in (behind, front):
            threading.Thread(target=each.serve_forever, args=(0.05,), daemon=True).start()
        try:
            yield f"http://127.0.0.1:{front.server_address[1]}"
        finally:
            for each in (front, behind):
                each.shutdown()
                each.server_close()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--role", choices=staff_panel.ROLES, default="owner")
    args = ap.parse_args(argv)
    with serving(args.port, args.role) as address:
        print(f"The staff page with a made-up server: {address} (login page: {address}/login). Ctrl+C stops it.",
              flush=True)
        with contextlib.suppress(KeyboardInterrupt):
            threading.Event().wait()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
