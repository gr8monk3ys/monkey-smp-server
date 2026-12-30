"""The staff page on a Paper server (Season 1): the Mods and Mod settings tabs show its plugins and their settings,
under the same roles, checks and record as a Fabric server's mods."""
import hashlib
import io
import json
import shutil
import urllib.parse
import zipfile

import pytest
import staff_apex
import staff_host
import staff_lookup
import staff_modcfg
import staff_panel
import test_staff_apex
import test_staff_panel
from test_staff_apex import actions, as_role, jar

from repo import REPO

apex, box = test_staff_apex.apex, test_staff_panel.box       # their fixtures: a server folder and the real panel
DEFAULTS = REPO.root / "package" / "monkey" / "defaults"
MANIFEST = json.loads((REPO.root / "package" / "monkey" / "manifest.json").read_text(encoding="utf-8"))
SHOP = "# Money\nprice: 5   # dollars\nmysql:\n  host: localhost\n  password: db-real\napi-token: tok-real\n"


def plugin_bytes(name="Shop", version="1.2", file="plugin.yml", extra="") -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr(file, f"name: {name}\nversion: '{version}'\nmain: a.B\ndescription: Sells things\n{extra}")
        z.writestr("a/B.class", b"\xca\xfe")
    return out.getvalue()


@pytest.fixture
def paper(apex):
    """A Paper server the release installed: two of its plugins, one the owner added, and their settings."""
    shutil.rmtree(apex.root / "mods")
    plugins = apex.root / "plugins"
    files = {"Shop.jar": plugin_bytes(), "Hearts.jar": plugin_bytes("Hearts", "2.0", "paper-plugin.yml"),
             "Mine.jar": plugin_bytes("Mine", "0.1"), "Shop/config.yml": SHOP.encode(),
             "Shop/lang/en.yml": b"hello: Hi\n", "Shop/userdata/u1.yml": b"ip-address: 203.0.113.9\n",
             "LuckPerms/yaml-storage/groups/admin.yml": b"name: admin\n", "LuckPerms/config.yml": b"server: smp\n",
             "Shop/notes.conf": b"a: 1\n"}
    for rel, data in files.items():
        (plugins / rel).parent.mkdir(parents=True, exist_ok=True)
        (plugins / rel).write_bytes(data)
    (apex.root / "bukkit.yml").write_text("settings:\n  allow-end: true\n")
    (apex.root / "help.yml").write_text("a: 1\n")
    (apex.root / ".monkey-state.json").write_text(json.dumps(
        {"version": "3.7.0", "server_type": "paper", "plugins": ["Shop.jar", "Hearts.jar"], "mods": []}))
    (apex.live / "monkey").mkdir(exist_ok=True)
    (apex.live / "monkey" / "manifest.json").write_text(json.dumps({
        "minecraft": "26.2", "server": {"type": "paper"}, "mods": [],
        "plugins": [{"file": "Shop.jar", "slug": "shop", "project_id": "AANobbMI"},
                    {"file": "Hearts.jar", "slug": "hearts", "project_id": "BBNobbMI"}]}))
    (apex.live / "monkey" / "Monkey.psm1").write_text("function Get-HeldMods($Context) { }\n")
    (apex.panel.repo / "deploy" / "staff").mkdir(parents=True, exist_ok=True)
    shutil.copy(REPO.root / staff_modcfg.IMPORTANT, apex.panel.repo / staff_modcfg.IMPORTANT)
    return apex


# ---------------------------------------------------------------- which server it is


@pytest.mark.parametrize("state,jars,manifest,want", [
    ({"server_type": "paper"}, ["fabric-server-launch.jar"], None, "paper"),
    ({"server_type": "Fabric"}, ["paper.jar"], None, "fabric"),
    ({"version": "1.4.0"}, [], None, "paper"),                  # every 1.x release was Paper, and didn't say so
    (None, ["paper.jar"], None, "paper"),
    (None, ["fabric-server-launch.jar"], None, "fabric"),
    (None, [], "paper", "paper"),
    (None, [], None, "fabric"),
    ("not json", [], None, "fabric"),
])
def test_the_server_type_is_read_as_the_start_script_reads_it(apex, state, jars, manifest, want):
    if state is not None:
        (apex.root / ".monkey-state.json").write_text(state if isinstance(state, str) else json.dumps(state))
    for name in jars:
        (apex.root / name).write_bytes(b"jar")
    if manifest:
        (apex.live / "monkey").mkdir()
        (apex.live / "monkey" / "manifest.json").write_text(json.dumps({"server": {"type": manifest}}))
    assert staff_apex.kind(apex.panel).type == want
    assert apex.call("GET", "/api/me")[1]["server_type"] == want


# ---------------------------------------------------------------- the plugins


def test_the_list_shows_the_plugins(paper):
    (paper.root / "plugins" / "broken.jar").write_bytes(b"no zip")
    jar(paper.root / "plugins" / "fabric.jar", {"id": "x"})
    code, data = paper.call("GET", "/api/mods", headers=as_role("moderator"))
    assert code == 200 and data["server_type"] == "paper"
    rows = {r["file"]: r for r in data["mods"]}
    assert set(rows) == {"Shop.jar", "Hearts.jar", "Mine.jar", "broken.jar", "fabric.jar"}
    shop = rows["Shop.jar"]
    assert (shop["name"], shop["version"], shop["description"]) == ("Shop", "1.2", "Sells things")
    assert shop["pinned"] and rows["Hearts.jar"]["pinned"] and not rows["Mine.jar"]["pinned"]
    assert "not a jar" in rows["broken.jar"]["error"] and "plugin.yml" in rows["fabric.jar"]["error"]
    # Players never need a plugin, and the start script holds only mods off.
    assert data["players_missing"] == [] and data["pack_waiting"] == [] and data["holds_supported"] is False
    assert all(r["held"] is None and not r["holdable"] and r["client_side"] == "unsupported" for r in data["mods"])


def test_the_owner_turns_off_and_removes_a_plugin_and_an_admin_cannot(paper):
    plugins = paper.root / "plugins"
    shop = (plugins / "Shop.jar").read_bytes()      # a jar made again later holds another time
    off = {"file": "Mine.jar", "enabled": False, "confirm": "Mine.jar"}
    assert paper.call("POST", "/api/mod-toggle", off, headers=as_role("admin"))[0] == 403
    code, done = paper.call("POST", "/api/mod-toggle", off)
    assert code == 200 and (plugins / "Mine.jar.disabled").exists() and not done["pinned"]
    code, done = paper.call("POST", "/api/mod-remove", {"file": "Shop.jar", "confirm": "Shop.jar"})
    assert code == 200 and done["pinned"] and done["kept_in"].startswith("plugins-removed/")
    assert (paper.root / done["kept_in"] / "Shop.jar").read_bytes() == shop
    assert (plugins / "Shop" / "config.yml").read_text() == SHOP                  # its settings stay
    log = actions(paper)
    assert "mod-disable Mine.jar" in log and "mod-remove Shop.jar, kept in plugins-removed/" in log
    # Keeping one off after restarts is something the start script does for mods only.
    code, answer = paper.call("POST", "/api/mod-toggle", {"file": "Hearts.jar", "enabled": False,
                                                          "confirm": "Hearts.jar", "hold": True})
    assert code == 409 and "plugin" in answer["error"] and (plugins / "Hearts.jar").exists()
    assert not (paper.root / ".monkey-mod-sides.json").exists()
    assert not (paper.root / ".monkey-pack-changes.json").exists()


def test_an_uploaded_plugin_is_checked_and_replaces_the_one_of_its_name(paper, tmp_path):
    def upload(name, data):
        return paper.call("POST", "/api/mod-upload?" + urllib.parse.urlencode({"name": name, "confirm": name}), data)

    def ask(url, most):
        raise AssertionError("a plugin needs no look-up: players never need one")

    staff_host.host(paper.panel).fetch = ask
    jar(tmp_path / "f.jar", {"id": "lithium", "name": "Lithium"})
    code, answer = upload("lithium.jar", (tmp_path / "f.jar").read_bytes())
    assert code == 400 and "plugin.yml" in answer["error"]
    code, done = upload("Shop-1.3.jar", plugin_bytes(version="1.3"))
    assert code == 200, done
    assert done["replaced"] == ["Shop.jar"] and done["pinned"] and done["client_side"] == "unsupported"
    assert sorted(p.name for p in (paper.root / "plugins").glob("*.jar")) == ["Hearts.jar", "Mine.jar", "Shop-1.3.jar"]
    assert "mod-install Shop-1.3.jar" in actions(paper)


def test_modrinth_is_asked_for_paper_plugins(paper):
    data, urls = plugin_bytes("Lift", "2"), []
    answers = {"/project/lift": {"slug": "lift", "id": "gvQqBUqZ"},
               "/project/gvQqBUqZ/version": [{"version_type": "release", "version_number": "2", "files": [
                   {"primary": True, "filename": "Lift.jar", "hashes": {"sha512": hashlib.sha512(data).hexdigest()},
                    "url": "https://cdn.modrinth.com/data/gvQqBUqZ/versions/abcd1234/Lift.jar"}]}],
               "/search": {"hits": [{"slug": "lift", "title": "Lift"}]}}

    def fetch(url, most):
        urls.append(urllib.parse.unquote_plus(url))
        path = url.removeprefix(staff_host.MODRINTH).split("?")[0]
        return data if url.startswith("https://cdn.") else json.dumps(answers[path]).encode()

    staff_host.host(paper.panel).fetch = fetch
    assert paper.call("GET", "/api/modrinth?q=lift")[1]["hits"][0]["slug"] == "lift"
    assert "categories:paper" in urls[0] and "categories:spigot" in urls[0] and "fabric" not in urls[0]
    code, done = paper.call("POST", "/api/modrinth-install", {"project": "lift", "confirm": "lift"})
    assert code == 200 and done["name"] == "Lift" and (paper.root / "plugins" / "Lift.jar").read_bytes() == data
    assert any('loaders=["paper","spigot","bukkit"]' in u for u in urls)


def test_updates_are_looked_up_for_the_plugins(paper):
    asked = []
    updates = staff_lookup.updates(paper.panel)
    digest = hashlib.sha512(plugin_bytes()).hexdigest()

    def post(url, body):
        asked.append(body)
        return {digest: {"id": "v2v2v2v2", "project_id": "gvQqBUqZ", "version_number": "1.3", "files": [
            {"primary": True, "filename": "Shop.jar", "hashes": {"sha512": "0" * 128}}]}}

    updates.post, updates.get = post, lambda url: [{"id": "gvQqBUqZ", "slug": "shop"}]
    code, answer = paper.call("GET", "/api/mod-updates")
    assert code == 200 and answer["checked"] == 3 and asked[0]["loaders"] == ["paper", "spigot", "bukkit"]
    assert answer["updates"][0]["pinned"] and answer["updates"][0]["url"].startswith("https://modrinth.com/plugin/shop/")


def test_a_modpack_and_the_players_question_are_for_fabric(paper):
    code, answer = paper.call("POST", "/api/modpack?name=a.mrpack&confirm=a.mrpack", b"zip")
    assert code == 409 and "Fabric" in answer["error"]
    code, answer = paper.call("POST", "/api/mod-side", {"file": "Shop.jar", "players": "required"})
    assert code == 409 and "plugin" in answer["error"]


# ---------------------------------------------------------------- their settings


def test_the_settings_list_groups_files_by_plugin_and_leaves_player_data_out(paper):
    code, data = paper.call("GET", "/api/mod-configs", headers=as_role("admin"))
    assert code == 200
    groups = {g["name"]: g for g in data["mods"]}
    paths = {f["path"]: f["format"] for g in data["mods"] for f in g["files"]}
    assert groups["shop"]["title"] == "Shop" and groups["bukkit"]["title"] == "Bukkit"
    assert paths["plugins/Shop/config.yml"] == "yaml" and paths["plugins/Shop/lang/en.yml"] == "yaml"
    assert paths["plugins/Shop/notes.conf"] == "raw" and paths["bukkit.yml"] == "yaml"
    assert paths["plugins/LuckPerms/config.yml"] == "yaml" and "help.yml" not in paths
    assert not any("userdata" in p or "yaml-storage" in p for p in paths)
    # config/ still lists (Paper's own files are there), and the files at the top of plugins/ are nobody's settings.
    assert any(p.startswith("config/") for p in paths)
    (paper.root / "plugins" / "stray.yml").write_text("a: 1\n")
    assert "stray" not in json.dumps(paper.call("GET", "/api/mod-configs")[1])


def test_a_setting_saves_one_value_with_history_and_hides_the_secrets(paper):
    path = paper.root / "plugins" / "Shop" / "config.yml"
    code, data = paper.call("GET", "/api/mod-config?path=plugins/Shop/config.yml", headers=as_role("admin"))
    assert code == 200 and "-real" not in json.dumps(data)
    f = {r["key"]: r for r in data["fields"]}
    assert f["price"]["about"] == "Money dollars" and f["mysql.host"]["value"] == "localhost"
    for secret in ("mysql.password", "api-token"):
        assert f[secret]["value"] == staff_panel.MASK and f[secret]["type"] == "fixed"
        body = {"path": "plugins/Shop/config.yml", "mtime": data["mtime"], "values": {secret: "mine"}}
        assert paper.call("PUT", "/api/mod-config", body)[0] == 403
    code, done = paper.call("PUT", "/api/mod-config", {"path": "plugins/Shop/config.yml", "mtime": data["mtime"],
                                                       "values": {"price": 7}}, headers=as_role("admin"))
    assert code == 200 and done["changed"] == ["price"]
    assert path.read_text() == SHOP.replace("price: 5 ", "price: 7 ")
    log = actions(paper)
    assert "save plugins/Shop/config.yml" in log and "mod-setting plugins/Shop/config.yml: price" in log
    assert "-real" not in log
    kept = [p for p in (paper.staff / "history").rglob("config.yml")]
    assert len(kept) == 1 and kept[0].read_text() == SHOP
    body = {"path": "plugins/Shop/config.yml", "mtime": path.stat().st_mtime, "values": {"price": 8}}
    assert paper.call("PUT", "/api/mod-config", body, headers=as_role("moderator"))[0] == 403


def test_an_address_with_a_password_in_it_is_hidden_whatever_its_key(paper):
    text = ("uri: mongodb://smp:uri-real@db.example/smp\nhook: https://discord.com/api/webhooks/1/hook-real\n"
            "tokens:\n  shop: child-real\n  enabled: true\nlist:\n  - 'https://discord.com/api/webhooks/2/list-real'\n"
            "db: {user: smp, password: flow-real}\nplain: ok\n")
    (paper.root / "plugins" / "Shop" / "config.yml").write_text(text)
    _, data = paper.call("GET", "/api/mod-config?path=plugins/Shop/config.yml")
    assert "-real" not in json.dumps(data)
    f = {r["key"]: r for r in data["fields"]}
    assert f["plain"]["value"] == "ok" and f["tokens.enabled"]["value"] is True and f["db"]["value"] == staff_panel.MASK


@pytest.mark.parametrize("path", ["plugins/Shop.jar", "plugins/stray.yml", "plugins/Shop/userdata/u1.yml", "help.yml",
                                  "plugins/LuckPerms/yaml-storage/groups/admin.yml", "world/paper-world.yml"])
def test_only_settings_files_open_as_forms(paper, path):
    (paper.root / "plugins" / "stray.yml").write_text("a: 1\n")
    (paper.root / "world" / "paper-world.yml").write_text("a: 1\n")
    assert paper.call("GET", f"/api/mod-config?path={path}")[0] == 403


def test_a_fabric_server_has_no_plugin_settings(apex):
    (apex.root / "plugins" / "Shop").mkdir(parents=True)
    (apex.root / "plugins" / "Shop" / "config.yml").write_text(SHOP)
    assert "plugins/" not in json.dumps(apex.call("GET", "/api/mod-configs")[1])
    assert apex.call("GET", "/api/mod-config?path=plugins/Shop/config.yml")[0] == 403


def test_season_1s_own_settings_all_open_and_the_named_ones_are_there(paper):
    """Every settings file the release ships: read as a form through the page, and every main setting that
    deploy/staff/mod-settings.json names for a plugin is in one of its files."""
    shutil.copytree(DEFAULTS, paper.root, dirs_exist_ok=True)
    _, data = paper.call("GET", "/api/mod-configs")
    named = json.loads((REPO.root / staff_modcfg.IMPORTANT).read_text(encoding="utf-8"))["plugins"]
    seen: dict[str, set] = {}
    for group in data["mods"]:
        for file in group["files"]:
            if file["format"] == "yaml" and (DEFAULTS / file["path"]).is_file():
                code, form = paper.call("GET", "/api/mod-config?" + urllib.parse.urlencode({"path": file["path"]}))
                assert code == 200 and "error" not in form and form["fields"], file["path"]
                seen.setdefault(group["name"], set()).update(f["key"] for f in form["fields"])
    assert {"lifestealz", "pvpmanager", "economyshopgui", "donutauctionhouse", "ultracosmetics", "bukkit", "spigot",
            "paper-global", "paper-world-defaults"} <= set(seen)
    for name, info in named.items():
        assert set(info.get("keys", [])) <= seen.get(name, set()), name
    donut = paper.call("GET", "/api/mod-config?path=plugins/DonutAuctionHouse/config.yml")[1]["fields"]
    assert {f["key"]: f["value"] for f in donut}["storage.mysql.password"] == staff_panel.MASK


def test_every_plugin_of_the_release_is_checked_for_updates_as_a_plugin():
    assert MANIFEST["server"]["type"] == "paper" and not MANIFEST["mods"]
    assert staff_apex.PAPER.folder == "plugins" and staff_apex.FABRIC.folder == "mods"


# ---------------------------------------------------------------- what a review found (Dec 2026)


def _put(sp, rel, text):
    path = sp.root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def _save(sp, rel, text):
    return sp.call("PUT", "/api/file", {"path": rel, "text": text, "mtime": (sp.root / rel).stat().st_mtime},
                   headers=as_role("admin"))


def test_an_admin_cannot_bring_a_secret_out_by_renaming_its_section(paper):
    text = "tokens:\n  discord: tok-real\nx: 1\n"
    path = _put(paper, "plugins/Shop/config.yml", text)
    _, read = paper.call("GET", "/api/file?path=plugins/Shop/config.yml", headers=as_role("admin"))
    code, answer = _save(paper, "plugins/Shop/config.yml", read["text"].replace("tokens:", "zzz:"))
    assert code == 400 and "tok-real" not in json.dumps(answer) and path.read_text() == text


def test_one_password_changed_leaves_the_others_alone(paper):
    path = _put(paper, "plugins/Shop/config.yml", "mysql:\n  password: old-a\nredis:\n  password: keep-b\n")
    assert _save(paper, "plugins/Shop/config.yml", "mysql:\n  password: new-a\nredis:\n  password: ********\n"
                 )[0] == 200
    assert path.read_text() == "mysql:\n  password: new-a\nredis:\n  password: keep-b\n"


def test_a_form_saves_a_webhook_and_touches_nothing_else(paper):
    text = "alerts:\n  url: ''\nprivate-key: |\n  AAA  \n  BBB\na: 1\n"
    path = _put(paper, "plugins/Shop/config.yml", text)
    hook = "https://discord.com/api/webhooks/1/hook-real"
    code, _ = paper.call("PUT", "/api/mod-config", {"path": "plugins/Shop/config.yml", "mtime": path.stat().st_mtime,
                                                    "values": {"alerts.url": hook, "a": 2}}, headers=as_role("admin"))
    assert code == 200 and path.read_text() == text.replace("''", f"'{hook}'").replace("a: 1", "a: 2")
    _, data = paper.call("GET", "/api/mod-config?path=plugins/Shop/config.yml")
    assert "hook-real" not in json.dumps(data)


def test_an_admin_cannot_name_or_write_a_script_the_server_runs(paper):
    """Spigot's /restart runs settings.restart-script."""
    path = _put(paper, "spigot.yml", "settings:\n  restart-script: ./start.sh\n  timeout-time: 60\n")
    admin = as_role("admin")
    _, data = paper.call("GET", "/api/mod-config?path=spigot.yml", headers=admin)
    row = {r["key"]: r for r in data["fields"]}["settings.restart-script"]
    assert row["type"] == "fixed" and "owner" in row["locked"]
    body = {"path": "spigot.yml", "mtime": path.stat().st_mtime}
    for values, want in (({"settings.restart-script": "x.sh"}, 403), ({"settings.timeout-time": 90}, 200)):
        assert paper.call("PUT", "/api/mod-config", {**body, "values": values}, headers=admin)[0] == want
    assert _save(paper, "spigot.yml", "settings:\n  restart-script: x.sh\n")[0] == 403
    for rel in ("start.sh", "config/x.SH", "plugins/Shop/go.sh", "plugins/Shop/go.ps1"):
        body = {"path": rel, "text": "id\n", "mtime": None}
        assert paper.call("PUT", "/api/file", body, headers=admin)[0] == 403, rel
    for command in ("restart", "/spigot:restart", "minecraft:restart", "execute as @a run restart"):
        assert paper.call("POST", "/api/command", {"command": command}, headers=admin)[0] == 403, command


def test_many_plugin_files_do_not_push_papers_own_out_of_the_list(paper):
    for n in range(9):
        for i in range(90):
            _put(paper, f"plugins/P{n}/f{i}.yml", "a: 1\n")
    _put(paper, "config/paper-global.yml", "a: 1\n")
    data = paper.call("GET", "/api/mod-configs")[1]
    paths = [f["path"] for g in data["mods"] for f in g["files"]]
    assert data["cut"] and "config/paper-global.yml" in paths and "bukkit.yml" in paths


def test_paper_comes_with_spark(paper):
    assert paper.call("GET", "/api/spark")[1]["installed"] is True


def test_a_new_name_cannot_bring_a_secret_out(paper):
    """In a language file, words under password: are only words, and show."""
    text = "password:\n  hint: 'tok-real is it'\n"
    path = _put(paper, "plugins/Shop/secret.yml", text)
    _put(paper, "plugins/Shop/lang/x.yml", "a: 1\n")
    admin = as_role("admin")

    def rename(to):
        return paper.call("POST", "/api/rename", {"path": "plugins/Shop/secret.yml", "to": to}, headers=admin)
    code, answer = rename("plugins/Shop/lang/secret.yml")
    assert code == 400 and "hidden" in answer["error"] and path.read_text() == text
    assert rename("plugins/Shop/other.yml")[0] == 200
    _, read = paper.call("GET", "/api/file?path=plugins/Shop/other.yml", headers=admin)
    assert "tok-real" not in read["text"]


def test_a_save_cannot_grow_a_file_past_what_the_download_masks(paper):
    text = "mysql:\n  password: hunter2-hunter2-hunter2\nx: 1\n"
    path = _put(paper, "plugins/Shop/config.yml", text)
    shown = "mysql:\n  # note\r  password: ********\nx: 1\n"
    code, _ = _save(paper, "plugins/Shop/config.yml", shown + "#" * (staff_panel.TEXT_MAX - len(shown) - 1) + "\n")
    assert code in (400, 413) and path.read_text() == text
    # And one that is bigger already doesn't go out with a secret in it, whatever its lines end with.
    path.write_bytes(b"#" * staff_panel.TEXT_MAX + b"\nmysql:\n  # note\r  password: hunter2-real\nx: 1\n")
    assert paper.call("GET", "/api/download?path=plugins/Shop/config.yml", headers=as_role("admin"))[0] == 413


def test_text_that_cannot_be_written_and_a_deep_file_get_a_sentence(paper):
    _put(paper, "plugins/Shop/config.yml", "a: 1\n")
    code, answer = _save(paper, "plugins/Shop/config.yml", "a: \ud800\n")
    assert code == 400 and "half a character" in answer["error"]
    _put(paper, "config/deep.json", "[" * 5000 + "]" * 5000)
    code, data = paper.call("GET", "/api/mod-config?path=config/deep.json")
    assert code == 200 and "too deep" in data["error"] and data["fields"] == []


def test_a_secrets_own_note_is_hidden_in_the_form(paper):
    _put(paper, "plugins/Shop/config.yml", "password: new-real # was old-real\nport: 1 # the port\n")
    _, data = paper.call("GET", "/api/mod-config?path=plugins/Shop/config.yml")
    assert "-real" not in json.dumps(data) and "the port" in json.dumps(data)
