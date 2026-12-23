"""The staff page against a made-up server (tools/staff_preview.py): every reading the page opens with is there, it is
the real panel's answer, and it can only be reached from this computer."""
import json
import re
import urllib.error
import urllib.request

import pytest
import staff_preview

READS = ["/staff.json", "/api/me", "/api/known-players", "/api/players", "/api/console", "/api/reports", "/api/power",
         "/api/mods", "/api/settings", "/api/gamerules", "/api/datapacks", "/api/java", "/api/mod-configs",
         "/api/strength", "/api/helper", "/api/schedules", "/api/event-timer", "/api/users", "/api/timers",
         "/api/files", "/api/history", "/api/mod-commands", "/api/tempbans", "/api/activity"]


@pytest.fixture(scope="module")
def page():
    with staff_preview.serving() as address:
        yield address


def fetch(address, path):
    try:
        with urllib.request.urlopen(address + path, timeout=20) as r:
            return r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()


@pytest.mark.parametrize("path", READS)
def test_every_tab_has_something_to_show(page, path):
    code, _, body = fetch(page, path)
    data = json.loads(body)
    assert code == 200 and data.get("ok", True) is True


def test_the_page_comes_with_caddys_policy_and_the_sites_files(page):
    for path in ("/", "/login", "/app.js", "/fonts/bungee-latin.woff2", "/img/monkey.svg"):
        code, headers, _ = fetch(page, path)
        assert code == 200 and headers["Content-Security-Policy"].startswith("default-src 'none'"), path
    assert fetch(page, "/img/../../deploy/Caddyfile")[0] == 404 and fetch(page, "/nothing")[0] == 404


def test_it_listens_here_only_and_leaves_no_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(staff_preview.tempfile, "tempdir", str(tmp_path))
    with staff_preview.serving() as address:
        assert re.fullmatch(r"http://127\.0\.0\.1:\d+", address) and list(tmp_path.iterdir())
    assert not list(tmp_path.iterdir())


def test_a_moderator_sees_a_moderators_page():
    with staff_preview.serving(role="moderator") as address:
        assert json.loads(fetch(address, "/api/me")[2])["role"] == "moderator"
        assert fetch(address, "/api/users")[0] == 403
