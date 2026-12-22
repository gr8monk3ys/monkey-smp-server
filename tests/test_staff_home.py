"""The staff page at home (deploy/monkey-staff-home.sh, deploy/Caddyfile.staff-home, docs/STAFF-HOME.md): the same
login and rules as the public one, on this machine only, reached through the owner's Tailscale network."""
import contextlib
import http.client
import json
import os
import re
import shutil
import socket
import subprocess
import threading
import time
from types import SimpleNamespace

import pytest
import staff_panel
import staff_preview

from repo import REPO

DEPLOY = REPO.root / "deploy"
HOME, PUBLIC = ((DEPLOY / f"Caddyfile.{n}").read_text(encoding="utf-8") for n in ("staff-home", "staff-login"))
UNIT = (DEPLOY / "monkey-staff-web.service").read_text(encoding="utf-8")
DOC = (REPO.root / "docs" / "STAFF-HOME.md").read_text(encoding="utf-8")


def rules(caddy: str) -> str:
    """The site's rules from its headers on, without comments or spacing."""
    body = caddy[caddy.index("\n\theader {"):]
    return re.sub(r"\s+", " ", re.sub(r"^\s*#.*$", "", body, flags=re.M)).strip()


# ---------------------------------------------------------------- the files


def test_the_rules_are_the_public_sites():
    """What differs is what is meant to: who may ask for the page, and the visitor's address."""
    home = rules(HOME).replace("@elsewhere not host *.*.ts.net 127.0.0.1 ", "").replace("respond @elsewhere 403 ", "")
    assert home.replace("import controls", "reverse_proxy 127.0.0.1:8130") == rules(PUBLIC)


def test_it_listens_on_this_machine_only():
    assert re.findall(r"^\s*bind (.+)$", HOME, re.M) == ["127.0.0.1"]
    assert re.findall(r"^(\S+) \{$", HOME, re.M) == ["(controls)", "http://:8131"]
    assert "\n\tadmin off\n" in HOME and "\n\tauto_https off\n" in HOME
    assert "IPAddressDeny=any\nIPAddressAllow=localhost\n" in UNIT and "DynamicUser=yes\n" in UNIT
    assert "/srv/monkey/staff/auth" in UNIT


def test_the_steps_never_open_the_page_to_the_internet():
    commands = [line.strip() for block in re.findall(r"```sh\n(.*?)```", DOC, re.S) for line in block.splitlines()]
    assert "sudo tailscale serve --bg 8131" in commands
    assert DOC.index('"autogroup:shared"') < DOC.index("share the box with them")       # narrowed first, then shared
    assert not [c for c in commands if "funnel" in c and not c.split("#")[0].rstrip().endswith("off")]
    assert not [c for c in commands if re.search(r"ufw|iptables|firewall", c)]
    for name in re.findall(r"deploy/[\w.-]+\.sh", DOC):
        assert (REPO.root / name).is_file(), name


# ---------------------------------------------------------------- the installer

NAME = "monkeybox.tail1234.ts.net"
SERVED = {"TCP": {"443": {"HTTPS": True}},
          "Web": {f"{NAME}:443": {"Handlers": {"/": {"Proxy": "http://127.0.0.1:8131"}}}}}
FAKES = {
    "id": 'echo "${FAKE_ID:-0}"',
    "sleep": ":",
    "systemctl": 'echo "systemctl $*" >>"$FAKE_CALLS"\n'
                 'case "$*" in\n  "is-active --quiet caddy.service") exit "${FAKE_CADDY_ON:-3}" ;;\n'
                 '  is-active*) case " $FAKE_ON " in *" $3 "*) exit 0 ;; esac; exit 3 ;;\n'
                 '  "restart $FAKE_WONT_START") echo "Job for $2 failed." >&2; exit 1 ;;\nesac',
    "runuser": 'while [ "$1" != -- ]; do shift; done\nshift\necho "1 owner ready"',
    "caddy": 'echo "caddy $*" >>"$FAKE_CALLS"\n'
             'case $1 in version) echo "${FAKE_CADDY:-v2.11.4 h1:abc=}"; exit 0 ;; esac\nexit "${FAKE_RC_caddy:-0}"',
    "chown": 'echo "chown $*" >>"$FAKE_CALLS"',
    "tailscale": 'echo "tailscale $*" >>"$FAKE_CALLS"\ncase $1 in\n'
                 '  status) printf %s "$FAKE_STATUS" ;;\n  serve) printf %s "$FAKE_SERVE" ;;\nesac',
    "curl": 'case "$*" in\n  *staff.json*) printf %s "${FAKE_DATA:-401}" ;;\n'
            '  */login*) printf %s "${FAKE_LOGIN:-200}" ;;\n  *) printf %s "${FAKE_PAGE:-302}" ;;\nesac',
    "install": 'echo "install $*" >>"$FAKE_CALLS"\n'
               'case $1 in -d) for last in "$@"; do :; done; mkdir -p "$last"; exit 0 ;; esac\n'
               'shift 6\ncase $2 in /etc/*) ;; *) cp "$1" "$2" ;; esac',
}


@pytest.fixture
def box(tmp_path):
    """Runs the real script under dash, as root unless asked, with what needs root, Caddy or Tailscale faked."""
    shell = shutil.which("dash")
    if not shell:
        pytest.skip("needs dash")
    bin_dir, calls = tmp_path / "bin", tmp_path / "calls"
    bin_dir.mkdir()
    for name, body in FAKES.items():
        (bin_dir / name).write_text(f"#!/bin/sh\n{body}\n", newline="\n")
        (bin_dir / name).chmod(0o755)
    site, mail = tmp_path / "web.caddyfile", tmp_path / "mail.env"

    def run(*args, **env):
        calls.unlink(missing_ok=True)
        environ = {**os.environ, "PATH": str(bin_dir) + os.pathsep + os.environ["PATH"], "FAKE_CALLS": calls.as_posix(),
                   "MONKEY_DEPLOY_ENV": (tmp_path / "none").as_posix(), "REPO_DIR": REPO.root.as_posix(),
                   "STAFF_DIR": (tmp_path / "staff").as_posix(), "MONKEY_STAFF_MAIL_ENV": mail.as_posix(),
                   "STAFF_WEB_FILE": site.as_posix(), "FAKE_SERVE": "{}",
                   "FAKE_STATUS": json.dumps({"Self": {"DNSName": NAME + "."}}), **env}
        done = subprocess.run([shell, (DEPLOY / "monkey-staff-home.sh").as_posix(), *args], env=environ,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        return SimpleNamespace(code=done.returncode, out=done.stdout,
                               calls=calls.read_text().splitlines() if calls.exists() else [])
    return SimpleNamespace(run=run, site=site, mail=mail)


def changes(calls):
    return [c for c in calls if c.startswith("tailscale ") and c not in ("tailscale status --json",
                                                                         "tailscale serve status --json")]


def test_install_starts_the_page_and_leaves_tailscale_to_the_owner(box):
    done = box.run("--install")
    assert done.code == 0, done.out
    assert box.site.read_text() == HOME
    for unit in ("monkey-staff.timer", "monkey-panel.service", "monkey-staff-web.service"):
        assert {f"systemctl enable --now {unit}", f"systemctl restart {unit}"} & set(done.calls)
        assert [c for c in done.calls if c.startswith("systemctl enable") and c.endswith(unit)]
    assert f"next: sudo tailscale serve --bg 8131, and the page is at https://{NAME}" in done.out
    assert changes(done.calls) == []
    # The logins' folder is there, and private, before the web server that must not see it starts.
    auth = next(n for n, c in enumerate(done.calls) if re.match(r"install -d -m 700 -o monkey .*/auth$", c))
    assert auth < done.calls.index("systemctl restart monkey-staff-web.service")
    # Once it is shared, the last line is the address.
    assert box.run("--install", FAKE_SERVE=json.dumps(SERVED)).out.rstrip().endswith(f"the staff page: https://{NAME}")


def test_the_links_use_the_private_address_and_the_mail_settings_stay(box):
    box.mail.write_text("MAIL_FROM=staff@example.com\nSTAFF_URL=https://old.example.com\nRESEND_API_KEY=a=b$c\n")
    done = box.run("--install")
    assert done.code == 0 and "a=b$c" not in done.out
    assert box.mail.read_text() == f"MAIL_FROM=staff@example.com\nRESEND_API_KEY=a=b$c\nSTAFF_URL=https://{NAME}\n"
    assert box.mail.stat().st_mode & 0o777 == 0o640 and any(c.startswith("chown root:monkey ") for c in done.calls)
    before = box.mail.stat().st_mtime_ns
    assert box.run("--install").code == 0 and box.mail.stat().st_mtime_ns == before


@pytest.mark.parametrize("wrong", [{"FAKE_PAGE": "200"}, {"FAKE_DATA": "200"}, {"FAKE_LOGIN": "403"},
                                   {"FAKE_PAGE": "000", "FAKE_DATA": "000", "FAKE_LOGIN": "000"}])
def test_a_page_that_lets_a_visit_in_or_does_not_answer_is_taken_away(box, wrong):
    done = box.run("--install", **wrong)
    assert done.code == 1 and "the page's web server is off again" in done.out
    assert done.calls[-1] == "systemctl disable --now monkey-staff-web.service" and not box.site.exists()


@pytest.mark.parametrize("unit", ["monkey-staff-web.service", "monkey-panel.service"])
def test_a_service_that_does_not_start_is_said_and_the_web_server_is_off(box, unit):
    done = box.run("--install", FAKE_WONT_START=unit)
    assert done.code == 1 and f"journalctl -u {unit}" in done.out and "did not start" in done.out
    assert not box.site.exists()
    if "web" in unit:
        assert done.calls[-1] == f"systemctl disable --now {unit}"


# Every way Tailscale can hold a page open to the internet: in the background or in a terminal, web or plain TCP, on
# any of Funnel's three ports, to the page or straight to the controls behind it.
def web(port, to, funnel=True):
    return {"Web": {f"{NAME}:{port}": {"Handlers": {"/": {"Proxy": to}}}},
            **({"AllowFunnel": {f"{NAME}:{port}": True}} if funnel else {})}


OPEN = [(web(443, "http://127.0.0.1:8131"), "funnel --https=443"),
        (web(8443, "http://localhost:8131/"), "funnel --https=8443"),
        ({"Foreground": {"abc": web(443, "http://127.0.0.1:8131")}}, "funnel --https=443"),
        ({**SERVED, "Foreground": {"abc": web(10000, "http://127.0.0.1:8131")}}, "funnel --https=10000"),
        ({"TCP": {"10000": {"TCPForward": "127.0.0.1:8131"}}, "AllowFunnel": {f"{NAME}:10000": True}}, "=10000"),
        (web(443, "http://127.0.0.1:8130"), "funnel --https=443"),
        (web(443, "http://127.0.0.1:8130", funnel=False), "no login in front")]


@pytest.mark.parametrize(("served", "said"), OPEN)
def test_a_page_open_to_the_internet_is_a_problem(box, served, said):
    done = box.run("--check", FAKE_SERVE=json.dumps(served))
    assert "PROBLEM: Tailscale" in done.out and said in done.out
    done = box.run("--install", FAKE_SERVE=json.dumps(served))
    assert done.code == 1 and said in done.out and not box.site.exists()


@pytest.mark.parametrize(("env", "said"), [
    ({"FAKE_CADDY": "2.6.2"}, "older than 2.11.4"),
    ({"FAKE_CADDY": "v2.11.3 h1:abc="}, "older than 2.11.4"),
    ({"FAKE_ID": "1000"}, "run as root"),
    ({"FAKE_STATUS": ""}, "Tailscale is not signed in"),
    ({"FAKE_STATUS": '{"Self": {"DNSName": "evil.example.com."}}'}, "Tailscale is not signed in"),
    ({"FAKE_RC_caddy": "1"}, "nothing was changed"),
    ({"FAKE_SERVE": json.dumps({**SERVED, "AllowFunnel": {f"{NAME}:443": True}})}, "whole internet"),
])
def test_install_stops_before_it_changes_anything(box, env, said):
    done = box.run("--install", **env)
    assert done.code == 1 and said in done.out
    assert not box.site.exists() and not box.mail.exists()
    assert not [c for c in done.calls if c.startswith(("install ", "systemctl enable"))]


def test_check_says_who_can_reach_it_and_changes_nothing(box):
    assert "Tailscale: not sharing it yet" in box.run("--check").out
    assert f"Tailscale: private, at https://{NAME}" in box.run("--check", FAKE_SERVE=json.dumps(SERVED)).out
    done = box.run("--check", FAKE_SERVE=json.dumps({**SERVED, "AllowFunnel": {f"{NAME}:443": True}}), FAKE_PAGE="200")
    assert done.out.count("PROBLEM") == 2 and "tailscale funnel --https=443 off" in done.out
    assert "Tailscale: can't tell" in box.run("--check", FAKE_SERVE="no").out
    # Another service shared from the same machine isn't the page.
    other = {"Web": {f"{NAME}:443": {"Handlers": {"/": {"Proxy": "http://127.0.0.1:3000"}}}},
             "AllowFunnel": {f"{NAME}:443": True}}
    assert "not sharing it yet" in box.run("--check", FAKE_SERVE=json.dumps(other)).out
    assert changes(done.calls) == [] and not box.site.exists() and not box.mail.exists()
    assert not [c for c in done.calls if c.startswith(("install ", "systemctl enable", "systemctl disable"))]


def test_remove_stops_it_and_keeps_the_logins(box, tmp_path):
    assert box.run("--install").code == 0
    done = box.run("--remove", FAKE_SERVE=json.dumps(SERVED))
    assert done.code == 0 and not box.site.exists() and (tmp_path / "staff").is_dir()
    assert "systemctl disable --now monkey-staff-web.service" in done.calls
    assert "sudo tailscale serve --https=443 off" in done.out and changes(done.calls) == []
    assert "can't tell" in box.run("--remove", FAKE_SERVE="").out
    done = box.run("--remove", FAKE_ON="monkey-panel.service")
    assert done.code == 1 and "monkey-panel.service still runs" in done.out and "page is off" not in done.out
    assert box.run("--on").code == 2


# ---------------------------------------------------------------- the real Caddy, where there is one


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    """deploy/Caddyfile.staff-home as it is, but for its ports and folders, before the real panel."""
    if not shutil.which("caddy"):
        assert not os.environ.get("GITHUB_ACTIONS"), "CI must run these: ci.yml installs Caddy"
        pytest.skip("needs caddy")
    folder = tmp_path_factory.mktemp("home")
    panel = staff_preview.make_panel(folder)
    behind = staff_panel.PanelServer(panel, "127.0.0.1", 0)
    threading.Thread(target=behind.serve_forever, args=(0.05,), daemon=True).start()
    (panel.staff / "staff.json").write_text("{}")
    port = free_port()
    text = HOME.replace(":8130", f":{behind.server_address[1]}").replace(":8131", f":{port}")
    text = text.replace("/srv/monkey/repo", REPO.root.as_posix()).replace("/srv/monkey/staff", panel.staff.as_posix())
    (folder / "caddyfile").write_text(text)
    with subprocess.Popen(["caddy", "run", "--config", str(folder / "caddyfile"), "--adapter", "caddyfile"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                          env={**os.environ, "XDG_CONFIG_HOME": str(folder), "XDG_DATA_HOME": str(folder)}) as caddy:
        for _ in range(100):
            with contextlib.suppress(OSError), socket.create_connection(("127.0.0.1", port), 1):
                break
            time.sleep(0.05)
        yield SimpleNamespace(port=port, panel=panel)
        caddy.terminate()
    behind.shutdown()
    behind.server_close()


def ask(page, path, method="GET", body=None, **headers):
    c = http.client.HTTPConnection("127.0.0.1", page.port, timeout=10)
    with contextlib.closing(c):
        c.request(method, path, body=json.dumps(body) if body is not None else None,
                  headers={"Host": NAME, "Content-Type": "application/json", "X-Monkey-Staff": "1",
                           "Sec-Fetch-Site": "same-origin", **{k.replace("_", "-"): v for k, v in headers.items()}})
        r = c.getresponse()
        return r.status, dict(r.getheaders()), r.read()


def test_a_visit_with_no_session_sees_the_login_and_nothing_else(page):
    code, headers, _ = ask(page, "/")
    assert (code, headers["Location"]) == (302, "/login")
    assert ask(page, "/login")[0] == 200 and ask(page, "/img/monkey.svg")[0] == 200
    for path in ("/staff.json", "/api/users", "/api/me"):
        assert ask(page, path)[0] == 401, path
        # Saying who you are doesn't make it so.
        assert ask(page, path, X_Staff_User="mango", X_Staff_Role="owner")[0] == 401, path
    assert ask(page, "/", Host="evil.example.com")[0] == 403
    assert ask(page, "/login", Host="127.0.0.1")[0] == 200


def test_a_login_works_and_carries_its_role(page):
    token = page.panel.auth.handover_link("test", "guava")["link"].split("#token=")[1]
    assert ask(page, "/auth/reset", "POST", {"token": token, "password": "a long enough phrase"})[0] == 200
    code, headers, _ = ask(page, "/auth/login", "POST", {"name": "guava", "password": "a long enough phrase"},
                           X_Forwarded_For="100.64.0.9")
    assert code == 200
    cookie = headers["Set-Cookie"].split(";")[0]
    assert "Secure" in headers["Set-Cookie"] and ask(page, "/", Cookie=cookie)[0] == 200
    assert json.loads(ask(page, "/api/me", Cookie=cookie, X_Staff_Role="owner")[2])["role"] == "moderator"
    assert ask(page, "/api/users", Cookie=cookie)[0] == 403


def test_wrong_passwords_count_against_the_device_that_typed_them(page, monkeypatch):
    seen = []
    monkeypatch.setattr(page.panel.auth, "login", lambda name, password, ip: seen.append(ip) or ({}, None))
    for device in ("100.64.0.1", "100.64.0.2"):
        ask(page, "/auth/login", "POST", {"name": "x", "password": "y"}, X_Forwarded_For=device)
    ask(page, "/auth/login", "POST", {"name": "x", "password": "y"})
    assert seen == ["100.64.0.1", "100.64.0.2", "127.0.0.1"]
