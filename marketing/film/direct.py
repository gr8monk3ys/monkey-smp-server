"""The crew: talks to the server over RCON and to the camera (marketing/film/mod) over a socket. shots.py says what
to film."""
import json
import re
import socket
import struct
import subprocess
import sys
import time
from pathlib import Path

SERVER, OUT = Path(sys.argv[1]), Path(sys.argv[2])
NAME = "Kiko"


class Rcon:
    def __init__(self) -> None:
        props = dict(line.split("=", 1) for line in (SERVER / "server.properties").read_text().splitlines()
                     if "=" in line and not line.startswith("#"))
        self.sock = socket.create_connection(("127.0.0.1", int(props["rcon.port"])), 60)
        self._send(3, props["rcon.password"])

    def _send(self, kind: int, body: str) -> str:
        raw = struct.pack("<ii", 7, kind) + body.encode() + b"\0\0"
        self.sock.sendall(struct.pack("<i", len(raw)) + raw)
        size = struct.unpack("<i", self._read(4))[0]
        return self._read(size)[8:-2].decode(errors="replace")

    def _read(self, n: int) -> bytes:
        out = b""
        while len(out) < n:
            part = self.sock.recv(n - len(out))
            if not part:
                raise ConnectionError("RCON closed")
            out += part
        return out

    def __call__(self, command: str) -> str:
        answer = self._send(2, command)
        print("  /" + command[:150], "->", re.sub("§.", "", answer)[:200].replace("\n", " | "))
        return answer


class Client:
    def __init__(self) -> None:
        for _ in range(180):
            try:
                self.sock = socket.create_connection(("127.0.0.1", 7777), 5)
                break
            except OSError:
                time.sleep(2)
        else:
            sys.exit("the client never opened its port")
        self.sock.settimeout(600)
        self.file = self.sock.makefile("rw", encoding="utf-8")

    def order(self, op: str, **more) -> str:
        self.file.write(json.dumps({"op": op, **more}) + "\n")
        self.file.flush()
        return self.read("ok", "state", "error", "what")

    def read(self, *starts: str) -> str:
        while True:
            line = self.file.readline().strip()
            if not line:
                raise ConnectionError("the client went away")
            if line.startswith(starts):
                if line.startswith(("error", "what")):
                    print("  client:", line)
                return line

    def still(self, name: str) -> None:
        self.order("still", file=str(OUT / name))
        self.read("done")


class Bot:
    """A second player (bot.js). Call it with a line of what it should do."""
    def __init__(self, name: str) -> None:
        self.log = open(OUT / f"bot-{name}.log", "w")
        self.run = subprocess.Popen(["node", str(Path(__file__).parent / "bot.js"), name], stdin=subprocess.PIPE,
                                    stdout=self.log, stderr=subprocess.STDOUT, text=True)
        for _ in range(60):
            time.sleep(1)
            if "spawned" in self.said():
                return
        sys.exit(f"{name} never got in: {self.said()[-500:]}")

    def __call__(self, line: str) -> None:
        self.run.stdin.write(line + "\n")
        self.run.stdin.flush()

    def said(self) -> str:
        return Path(self.log.name).read_text()


rcon = Rcon()
client = Client()
TICK_RATE = 2.0


def wait_in() -> None:
    for _ in range(120):
        state = client.order("state")
        if state.startswith("state in"):                 # perhaps with the rules open: shots.py closes them
            return
        time.sleep(1)
    sys.exit(f"the client never got in: {state}")


def settle(seconds: float = 6) -> None:
    """Until the client has drawn every chunk it can see."""
    time.sleep(2)
    for _ in range(int(seconds * 2)):
        if client.order("state").endswith("true"):
            break
        time.sleep(0.5)


def take(name: str, seconds: float, path=None, look=None, mouse=None, cues=None) -> None:
    """Films one take. `cues` are {game tick: [server command, or a dict for the client, or a function]}."""
    if name not in ("8-fight", "9-border", "10-end"):
        return
    cues = dict(cues or {})
    ticks = round(seconds * 20)
    rcon(f"tick rate {TICK_RATE}")
    started = time.time()
    client.order("rec", file=str(OUT / f"{name}.mp4"), frames=ticks * 3, ms=1000 / (TICK_RATE * 3), path=path,
                 look=look, mouse=mouse)
    while True:
        line = client.file.readline().strip()
        if line.startswith("done"):
            break
        if line.startswith("error"):
            sys.exit(f"take {name}: {line}")
        if line.startswith("tick "):
            for cue in cues.pop(int(line.split()[1]), []):
                if callable(cue):
                    cue()
                elif isinstance(cue, dict):
                    client.file.write(json.dumps(cue) + "\n")
                    client.file.flush()
                else:
                    rcon(cue)
        if not line:
            raise ConnectionError("the client went away")
    took = time.time() - started
    print(f"take {name}: {ticks * 3} frames in {took:.0f} s, {ticks * 3 / took:.1f} a second")
    rcon("tick rate 20")

