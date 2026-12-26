"""The first-run Paper settings that decide who can join (package/monkey/defaults).

Season 1 runs behind a playit.gg tunnel, on the owner's own machine (decided 21 Dec 2026). Through a tunnel,
players can arrive from one shared address: without proxy protocol, every tunnel player reaches the container from
Docker's gateway address (so Bukkit's exemption for 127.0.0.1 doesn't apply), and households and schools share one
address anyway. Bukkit's connection-throttle turns away a second join from the same address within 4 seconds by
default, which on launch night, or for a household or school behind one router, refuses real players. Paper's
max-joins-per-tick already paces a rush, so the throttle is off. Proxy protocol stays off in the defaults: it
must match the tunnel, and a server with it on can't be joined directly (a test server, a rented fallback), so
the host turns it on.
"""
from pathlib import Path

import pytest

DEFAULTS = Path(__file__).resolve().parent.parent / "package" / "monkey" / "defaults"


def value(name, *keys, folder=None):
    """The value at keys in a defaults file of plain nested maps (two-space indents), or None, with matching quotes
    taken off. Stdlib only, so it refuses what it can't read rather than guess: other indents, tabs, inline maps."""
    depth, found, last = 0, None, 0
    for raw in ((folder or DEFAULTS) / name).read_text(encoding="utf-8").splitlines():
        line = raw.split(" #")[0].rstrip() if raw.count('"') + raw.count("'") == 0 else raw.rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        spaces = len(line) - len(line.lstrip(" "))
        assert "\t" not in line[:spaces + 1] and spaces % 2 == 0, f"{name}: not a two-space indent: {raw!r}"
        indent = spaces // 2
        assert indent <= last + 1, f"{name}: indented more than one step: {raw!r}"
        last = indent
        key, _, rest = line.strip().partition(":")
        if indent < depth:
            depth = indent
        if indent == depth and depth < len(keys) and key == keys[depth]:
            if depth == len(keys) - 1:
                found = rest.strip()
                assert not found.startswith(("{", "[")), f"{name}: an inline map or list: {raw!r}"
                if len(found) > 1 and found[0] == found[-1] and found[0] in "'\"":
                    found = found[1:-1]
            depth += 1
    return found


def test_griefprevention_lets_more_than_three_new_players_share_an_address():
    # GriefPrevention kicks a new player (no logs picked up, no claim) when 3 other new players from the same address
    # are online. On launch night everyone is new, so through a tunnel without proxy protocol only 3 could play, and
    # a household or school group of 4 is turned away ("too many players logged in with your IP address"). 0 is off.
    gp = "plugins/GriefPreventionData/config.yml"
    assert value(gp, "GriefPrevention", "MaxPlayersPerIpAddress") == "0"


def test_the_connection_throttle_is_off():
    # Bukkit reads it from settings:, so a top-level key would be ignored and the 4000 ms default would stay.
    assert value("bukkit.yml", "connection-throttle") is None
    assert value("bukkit.yml", "settings", "connection-throttle") == "-1"


def test_joins_are_still_paced_per_tick():
    assert value("config/paper-global.yml", "misc", "max-joins-per-tick") == "3"


def test_proxy_protocol_is_left_to_the_host():
    assert value("config/paper-global.yml", "proxies", "proxy-protocol") in (None, "false")


def test_the_reader_follows_nesting(tmp_path):
    (tmp_path / "x.yml").write_text("a:\n  b: 1\nc:\n  b: '2'\n  d:\n    e: 3 # note\n", encoding="utf-8")
    assert value("x.yml", "a", "b", folder=tmp_path) == "1"
    assert value("x.yml", "c", "b", folder=tmp_path) == "2"
    assert value("x.yml", "c", "d", "e", folder=tmp_path) == "3"
    assert value("x.yml", "b", folder=tmp_path) is None


def test_the_reader_refuses_what_it_cannot_read(tmp_path):
    for text in ("a:\n    b: 1\n", "a:\n\tb: 1\n", "a: {b: 1}\n"):
        (tmp_path / "x.yml").write_text(text, encoding="utf-8")
        with pytest.raises(AssertionError):
            value("x.yml", "a", "b", folder=tmp_path) if "{" not in text else value("x.yml", "a", folder=tmp_path)
