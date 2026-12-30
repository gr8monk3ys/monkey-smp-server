"""tools/tunnel_addresses.py: Proxy Protocol on Paper and Geyser together, and whether players show their own address.
tests/docker-smoke.sh runs it against the real server."""
import json
import socketserver
import threading

import pytest
import tunnel_addresses as ta

PAPER = """# This is the global configuration file for Paper.
proxies:
  bungee-cord:
    online-mode: true
  proxy-protocol: false
  velocity:
    enabled: false
    secret: ''
"""
GEYSER = """bedrock:
  # The port that will listen for connections.
  port: 19132
advanced:
  bedrock:
    # A setting of the same name, for proxies in front of Geyser. Never this one.
    use-haproxy-protocol: false
  java:
    # Whether to enable HAPROXY protocol when connecting to the Java server.
    use-haproxy-protocol: false # keep
    use-direct-connection: true
"""


def server(tmp_path, paper=PAPER, geyser=GEYSER, log=""):
    for (file, _), text in zip(ta.SETTINGS.values(), (paper, geyser), strict=True):
        if text is not None:
            (tmp_path / file).parent.mkdir(parents=True, exist_ok=True)
            (tmp_path / file).write_bytes(text.encode())
    (tmp_path / "logs").mkdir()
    (tmp_path / "logs" / "latest.log").write_text(log)
    return tmp_path


def both(root):
    return [(root / file).read_bytes().decode() for file, _ in ta.SETTINGS.values()]


def joins(*players):
    line = "[12:00:0{}] [Server thread/INFO]: {}[/{}:5000] logged in with entity id 5 at (0.5, 64.0, 0.5)\n"
    return "".join(line.format(n, name, address)
                   for n, (name, address) in enumerate(players))


def test_on_changes_paper_and_geyser_and_nothing_else(tmp_path):
    root = server(tmp_path)
    assert ta.switch(root, True) == ["Paper", "Geyser"]
    assert both(root) == [PAPER.replace("proxy-protocol: false", "proxy-protocol: true"),
                          GEYSER.replace("use-haproxy-protocol: false # keep", "use-haproxy-protocol: true # keep")]
    assert ta.switch(root, True) == []
    assert ta.switch(root, False) == ["Paper", "Geyser"]
    assert both(root) == [PAPER, GEYSER]


def test_windows_line_ends_stay(tmp_path):
    root = server(tmp_path, paper=PAPER.replace("\n", "\r\n"))
    ta.switch(root, True)
    assert both(root)[0] == PAPER.replace("proxy-protocol: false", "proxy-protocol: true").replace("\n", "\r\n")


@pytest.mark.parametrize("geyser", [None, "bedrock:\n  port: 19132\n", "a: &x 1\n"])
def test_nothing_changes_when_one_of_them_cannot(tmp_path, capsys, geyser):
    # Half of it is the state in which nobody on Bedrock can join.
    root = server(tmp_path, geyser=geyser)
    assert ta.main(["on", str(root)]) == 2
    assert "Geyser-Spigot" in capsys.readouterr().err
    assert (root / "config/paper-global.yml").read_text() == PAPER


def test_shared_addresses_show_for_each_edition():
    java, bedrock = ta.shared(joins(("Ann", "203.0.113.7"), ("Bob", "203.0.113.7"), (".Cy", "198.51.100.1"),
                                    (".Di", "2001:db8::1")))
    assert "2 players, ALL FROM ONE ADDRESS" in java
    assert "2 players from 2 addresses" in bedrock
    assert "203.0.113.7" not in java


def test_one_player_joining_twice_tells_nothing():
    java, _ = ta.shared(joins(("Ann", "203.0.113.7"), ("Ann", "203.0.113.8")))
    assert "takes two" in java


def test_a_login_line_typed_in_chat_does_not_count():
    chat = "[12:00:00] [Server thread/INFO]: <Ann> Bob[/203.0.113.7:5000] logged in with entity id 5 at (0.5)\n"
    assert "0 joined" in ta.shared(chat)[0]


class Minecraft(socketserver.ThreadingTCPServer):
    """Answers a server-list ping the way Paper does: with Proxy Protocol on, only behind its header."""
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, proxy):
        self.proxy = proxy
        super().__init__(("127.0.0.1", 0), Handler)


class Handler(socketserver.BaseRequestHandler):
    def handle(self):
        got = self.request.recv(4096)
        header = got.startswith(b"\r\n\r\n\x00\r\nQUIT\n\x21\x11\x00\x0c")
        if header is self.server.proxy:
            handshake = got[28:] if header else got
            assert handshake[0] == len(handshake) - 3 and handshake.endswith(b"\x01\x01\x00")
            self.request.sendall(b"\x20\x00\x1e" + json.dumps({"version": {"name": "Paper"}}).encode())


@pytest.fixture
def running():
    up = []

    def start(proxy):
        up.append(Minecraft(proxy))
        threading.Thread(target=up[-1].serve_forever, daemon=True).start()
        return up[-1].server_address[1]
    yield start
    for one in up:
        one.shutdown()
        one.server_close()


def test_check_is_happy_when_everything_agrees(tmp_path, running, capsys):
    root = server(tmp_path, log=joins(("Ann", "203.0.113.7"), ("Bob", "203.0.113.8")))
    ta.switch(root, True)
    assert ta.main(["check", str(root), "--port", str(running(True))]) == 0
    out = capsys.readouterr().out
    assert "with Proxy Protocol v2, and only that way" in out and "2 players from 2 addresses" in out


@pytest.mark.parametrize("wrong, said", [("geyser", "DON'T AGREE"), ("restart", "restart it"),
                                         ("shared", "ALL FROM ONE")])
def test_check_says_what_is_wrong(tmp_path, running, capsys, wrong, said):
    root = server(tmp_path, log=joins(("Ann", "203.0.113.7"), ("Bob", "203.0.113.7")) if wrong == "shared" else "")
    ta.switch(root, True)
    if wrong == "geyser":
        (root / ta.SETTINGS["Geyser"][0]).write_text(GEYSER)
    assert ta.main(["check", str(root), "--port", str(running(wrong != "restart"))]) == 1
    assert said in capsys.readouterr().out


def test_check_without_a_running_server_reads_the_files(tmp_path, capsys):
    assert ta.main(["check", str(server(tmp_path)), "--port", "1"]) == 0
    assert "only its files were checked" in capsys.readouterr().out
