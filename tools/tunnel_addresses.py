"""Players' own addresses behind the playit.gg tunnel (docs/relaunch/platform.md, "Players come in through playit.gg").

    python3 tools/tunnel_addresses.py on [SERVER]       before you turn on Proxy Protocol v2 on the Java tunnel
    python3 tools/tunnel_addresses.py off [SERVER]      before you turn it off there
    python3 tools/tunnel_addresses.py check [SERVER]    is it set right, and do players show addresses of their own?

Behind a tunnel every player has the tunnel's address, and LifeStealZ moves no heart between two players with the same
one. With Proxy Protocol the tunnel says who is behind each connection, and three places have to agree: the Java tunnel
on playit.gg, Paper, and Geyser. Paper then refuses every connection that doesn't say it, Geyser's own included, so with
Geyser left out no Bedrock player can join. `on` and `off` change Paper's and Geyser's files, one value in each. Restart
the server afterwards. SERVER is the server/ folder (default: the live one). It never prints an address. Stdlib only.
"""
import argparse
import re
import socket
import sys
from pathlib import Path

import staff_yaml

LIVE = Path("/srv/monkey/MonkeySMP-Server/server")
# Both files are written in full by the first start.
SETTINGS = {
    "Paper": ("config/paper-global.yml", ["proxies", "proxy-protocol"]),
    "Geyser": ("plugins/Geyser-Spigot/config.yml", ["advanced", "java", "use-haproxy-protocol"]),
}
JOINED = re.compile(r"^\[[^\]]*\] \[Server thread/INFO\]: ([.\w]+)\[/([0-9A-Fa-f.:%\[\]]+):\d+\] "
                    r"logged in with entity id ", re.M)


class Stop(Exception):
    """Something the owner has to put right first."""


def setting(server: Path, name: str) -> tuple[Path, str, dict]:
    """The file, its text and where the on/off value stands in it."""
    file, key = SETTINGS[name]
    path = server / file
    if not path.is_file():
        raise Stop(f"there is no {path}. Start the server once, so that it writes its settings.")
    text = path.read_bytes().decode("utf-8")
    try:
        row = next((r for r in staff_yaml.parse(text) if r["path"] == key), None)
    except staff_yaml.Bad as e:
        raise Stop(f"can't read {path}: {e}") from e
    if row is None or row["type"] != "bool":
        raise Stop(f"{path} has no on/off setting {'.'.join(key)}. Start the server once, so that it writes them all.")
    return path, text, row


def switch(server: Path, on: bool) -> list[str]:
    """Sets both and returns the names of the ones that changed. Nothing is written unless both can be read."""
    found = {name: setting(server, name) for name in SETTINGS}
    changed = []
    for name, (path, text, row) in found.items():
        if row["value"] is not on:
            path.write_bytes((text[:row["start"]] + ("true" if on else "false") + text[row["end"]:]).encode("utf-8"))
            changed.append(name)
    return changed


def shared(log: str) -> list[str]:
    """What the joins in a server log say about addresses, one line for each edition. Bedrock names start with a dot."""
    said = []
    for edition, dot in (("Java", False), ("Bedrock", True)):
        last = {name: address for name, address in JOINED.findall(log) if name.startswith(".") is dot}
        if len(last) < 2:
            said.append(f"{edition}: {len(last)} joined since the last start, and it takes two to tell.")
        elif len(set(last.values())) == 1:
            said.append(f"{edition}: {len(last)} players, ALL FROM ONE ADDRESS. No heart moves between them.")
        else:
            said.append(f"{edition}: {len(last)} players from {len(set(last.values()))} addresses.")
    return said


def _varint(n: int) -> bytes:
    out = b""
    while n > 0x7F:
        out, n = out + bytes([n & 0x7F | 0x80]), n >> 7
    return out + bytes([n])


def answers(port: int, tunnel: bool, host: str = "127.0.0.1", timeout: float = 5) -> bool:
    """Does the server answer a server-list ping, sent as the tunnel sends it (with a Proxy Protocol v2 header from a
    made-up address) or straight?"""
    name = b"localhost"
    hello = b"\x00" + _varint(767) + _varint(len(name)) + name + port.to_bytes(2, "big") + b"\x01"
    header = b"".join((b"\r\n\r\n\x00\r\nQUIT\n\x21\x11\x00\x0c", socket.inet_aton("203.0.113.7"),
                       socket.inet_aton("127.0.0.1"), (40000).to_bytes(2, "big"), port.to_bytes(2, "big")))
    got = b""
    try:
        with socket.create_connection((host, port), timeout=timeout) as s:
            s.sendall((header if tunnel else b"") + _varint(len(hello)) + hello + b"\x01\x00")
            while b'"version"' not in got and len(got) < 1 << 20 and (more := s.recv(65536)):
                got += more
    except OSError:
        pass
    return b'"version"' in got


def check(server: Path, port: int) -> tuple[bool, list[str]]:
    """(right as far as this can tell, what to say)."""
    on = {name: setting(server, name)[2]["value"] for name in SETTINGS}
    said = [f"{name}: Proxy Protocol is {'on' if value else 'off'}" for name, value in on.items()]
    good = len(set(on.values())) == 1
    if not good:
        said.append("They DON'T AGREE, so no Bedrock player can join. Run `on` or `off`, then restart the server.")
    straight, tunnel = answers(port, False), answers(port, True)
    if straight or tunnel:
        if tunnel is not on["Paper"]:
            good = False
            said.append("The running server still has the old setting: restart it.")
        else:
            how = "with Proxy Protocol v2, and only that way" if tunnel else "without Proxy Protocol, or straight"
            said.append(f"The running server takes players through a tunnel {how}.")
    else:
        said.append(f"The server doesn't answer on port {port}, so only its files were checked.")
    log = server / "logs" / "latest.log"
    joins = shared(log.read_text(encoding="utf-8", errors="replace") if log.is_file() else "")
    return good and not any("ALL FROM ONE" in line for line in joins), said + joins


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["on", "off", "check"])
    ap.add_argument("server", nargs="?", type=Path, default=LIVE)
    ap.add_argument("--port", type=int, default=25565, help="the game port on this machine (check)")
    args = ap.parse_args(argv)
    try:
        if args.command == "check":
            good, said = check(args.server, args.port)
            print("\n".join(said))
            return 0 if good else 1
        changed = switch(args.server, args.command == "on")
    except (Stop, OSError) as e:
        print(e, file=sys.stderr)
        return 2
    print(f"changed: {', '.join(changed)}" if changed else f"both were {args.command} already")
    print(f"Now set Proxy Protocol to {'v2' if args.command == 'on' else 'none'} on playit.gg's Java tunnel, "
          "and restart the server.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
