"""The first-run Paper settings that decide who can join (package/monkey/defaults).

Season 1 runs behind a playit.gg tunnel, on the owner's own machine (decided 21 Dec 2026). Through a tunnel,
players can arrive from one shared address: all of them when proxy protocol isn't on, and Bedrock players even
when it is. Bukkit's connection-throttle turns away a second join from the same address within 4 seconds by
default, which on launch night, or for a household or school behind one router, refuses real players. Paper's
max-joins-per-tick already paces a rush, so the throttle is off. Proxy protocol stays off in the defaults: it
must match the tunnel, and a server with it on can't be joined directly (a test server, a rented fallback), so
the host turns it on.
"""
from pathlib import Path

DEFAULTS = Path(__file__).resolve().parent.parent / "package" / "monkey" / "defaults"


def value(name, *keys):
    """The value at keys in a defaults file of plain nested maps (two-space indents), or None. Stdlib only."""
    depth, found = 0, None
    for raw in (DEFAULTS / name).read_text(encoding="utf-8").splitlines():
        line = raw.split(" #")[0].rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        indent = (len(line) - len(line.lstrip())) // 2
        key, _, rest = line.strip().partition(":")
        if indent < depth:
            depth = indent
        if indent == depth and depth < len(keys) and key == keys[depth]:
            if depth == len(keys) - 1:
                found = rest.strip()
            depth += 1
    return found


def test_the_connection_throttle_is_off():
    # Bukkit reads it from settings:, so a top-level key would be ignored and the 4000 ms default would stay.
    assert value("bukkit.yml", "connection-throttle") is None
    assert value("bukkit.yml", "settings", "connection-throttle") == "-1"


def test_joins_are_still_paced_per_tick():
    assert value("config/paper-global.yml", "misc", "max-joins-per-tick") == "3"


def test_proxy_protocol_is_left_to_the_host():
    assert value("config/paper-global.yml", "proxies", "proxy-protocol") in (None, "false")


def test_the_reader_follows_nesting(tmp_path, monkeypatch):
    (tmp_path / "x.yml").write_text("a:\n  b: 1\nc:\n  b: 2\n  d:\n    e: 3 # note\n", encoding="utf-8")
    monkeypatch.setattr(__import__(__name__), "DEFAULTS", tmp_path)
    assert value("x.yml", "a", "b") == "1"
    assert value("x.yml", "c", "b") == "2"
    assert value("x.yml", "c", "d", "e") == "3"
    assert value("x.yml", "b") is None
