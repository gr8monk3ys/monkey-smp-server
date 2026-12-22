import json
import zipfile
from pathlib import Path

import pytest

import checksums
import economy
import site_links
from repo import REPO, Repo

LAUNCH = "2026-11-22T01:00:00Z"   # Saturday 21 November 2026, 5 PM Pacific
SETTINGS = {
    "ADDRESS": "play.example.com",
    "DISCORD_INVITE": "https://discord.gg/abc",
    "CONTACT_URL": "",
    "STORE_URL": "",
    "MODPACK_URL": "pack/MonkeySMP-Client-1.2.3.mrpack",
    "INSTALLER_URL": "pack/MonkeySMP-Player-1.2.3.zip",
    "MAP_URL": "https://map.example.com/?a=1&b=2",
    "STATUS_URL": "https://map.example.com/status.json",
    "STANDINGS_URL": "https://map.example.com/standings.json",
    "CALENDAR_URL": "https://cal.example.com/season.ics",
    "LAUNCH_AT": LAUNCH,
}


def links(**changed):
    return {**SETTINGS, **changed}


def test_reads_config_json():
    assert site_links.load_links(json.dumps(SETTINGS)) == SETTINGS


def test_config_json_must_be_an_object():
    with pytest.raises(ValueError):
        site_links.load_links("[1, 2]")


def test_the_real_config_has_every_setting_and_nothing_else():
    assert site_links.config_problems(site_links.links()) == []
    assert set(site_links.KEYS) <= set(site_links.links()) <= set(site_links.SETTINGS)


def test_the_old_pack_and_installer_settings_may_be_left_out():
    """The relaunch has no client pack or player installer: config.json may drop their two settings."""
    given = {k: v for k, v in SETTINGS.items() if k not in ("MODPACK_URL", "INSTALLER_URL")}
    assert site_links.config_problems(given) == []
    assert site_links.config_problems(links(MODPACK_URL=3)) == ["config.json: MODPACK_URL should be a string"]


def test_a_missing_misspelt_or_non_string_setting_is_reported():
    given = {k: v for k, v in links(MAP_URL=3, STORE_URLS="x").items() if k != "ADDRESS"}
    assert site_links.config_problems(given) == [
        "config.json: ADDRESS is missing",
        f"config.json: STORE_URLS is not a setting the site has (the settings: {', '.join(site_links.SETTINGS)})",
        "config.json: MAP_URL should be a string",
    ]


def test_a_bad_launch_time_is_reported():
    for value in ["", "next Saturday", "2026-11-21T17:00:00"]:
        [error] = site_links.config_problems(links(LAUNCH_AT=value))
        assert "LAUNCH_AT should be an ISO 8601 time with its offset" in error, value


def test_a_set_link_goes_to_its_url():
    assert site_links.target(links(), "MAP_URL") == ("https://map.example.com/?a=1&b=2", None)


def test_an_empty_link_points_at_the_discord_and_says_soon():
    assert site_links.target(links(), "STORE_URL") == ("https://discord.gg/abc", site_links.SOON)
    assert site_links.target(links(STORE_URL="https://shop.example"), "STORE_URL") == ("https://shop.example", None)
    assert site_links.target(links(DISCORD_INVITE="", STORE_URL=""), "STORE_URL") == ("#", None)


def test_launch_words_follow_daylight_saving_and_the_eastern_date():
    summer = site_links.launch_words(site_links.launch_time("2027-06-19T19:00:00-07:00"))
    assert summer == {"date": "Saturday 19 June 2027", "pacific": "7 PM Pacific", "eastern": "10 PM Eastern"}
    late = site_links.launch_words(site_links.launch_time("2026-11-22T06:00:00Z"))
    assert late == {"date": "Saturday 21 November 2026", "pacific": "10 PM Pacific", "eastern": "Sunday 1 AM Eastern"}
    noon = site_links.launch_words(site_links.launch_time("2026-12-01T20:00:00Z"))
    assert noon["pacific"] == "12 PM Pacific"
    half = site_links.launch_words(site_links.launch_time("2027-02-21T01:30:00+00:00"))
    assert half["pacific"] == "5:30 PM Pacific"


# What the built site writes for a link and a launch time (src/components/links.tsx), escaped as React does.
GOOD_LINKS = ('<a class="button" data-link="STORE_URL" href="https://discord.gg/abc" '
              f'title="{site_links.SOON}">Get a pass</a> '
              '<a data-link="MAP_URL" href="https://map.example.com/?a=1&amp;b=2">map</a>')
GOOD_LAUNCH = (f'<p class="when"><span>Season I launch</span> <time data-launch="{{date}}, {{pacific}} ({{eastern}})" '
               f'dateTime="{LAUNCH}">Saturday 21 November 2026<!-- -->, 5 PM Pacific (8 PM Eastern)</time></p>')


def test_a_page_that_says_what_config_json_does_passes():
    assert site_links.page_problems(GOOD_LINKS + GOOD_LAUNCH, links()) == []


def test_a_page_without_links_or_a_launch_needs_nothing():
    assert site_links.page_problems("<p>Nothing to launch.</p>", {}) == []


def test_a_link_built_from_an_old_config_is_reported():
    filled = links(STORE_URL="https://shop.example")
    assert site_links.page_problems(GOOD_LINKS, filled) == [
        'data-link="STORE_URL" goes to https://discord.gg/abc (title '
        f"'{site_links.SOON}'), but config.json says https://shop.example (title None)"]


def test_an_unknown_key_is_reported():
    assert site_links.page_problems('<a data-link="NOPE" href="#">x</a>', links()) == [
        'data-link="NOPE" is not set in config.json']


def test_a_launch_built_from_an_old_time_is_reported():
    moved = links(LAUNCH_AT="2027-02-21T01:30:00+00:00")
    assert site_links.page_problems(GOOD_LAUNCH, moved) == [
        '<time data-launch="{date}, {pacific} ({eastern})"> says "Saturday 21 November 2026, 5 PM Pacific '
        '(8 PM Eastern)", not "Saturday 20 February 2027, 5:30 PM Pacific (8:30 PM Eastern)"',
        f'<time data-launch="{{date}}, {{pacific}} ({{eastern}})"> has datetime="{LAUNCH}", '
        'not "2027-02-21T01:30:00+00:00"']


def test_text_around_a_launch_element_is_not_part_of_it():
    page = f'<p><time data-launch="{{date}}" dateTime="{LAUNCH}">Saturday 21 November 2026</time> at the spawn</p>'
    assert site_links.page_problems(page, links()) == []


def test_a_launch_template_can_only_use_known_words():
    assert site_links.page_problems('<span data-launch="{when}">x</span>', links()) == [
        'data-launch="{when}" can only use {date}, {pacific} and {eastern}']


def test_a_meta_tag_is_checked_by_its_content():
    meta = '<meta name="description" content="Season I launch: {}." data-launch="Season I launch: {{date}}.">'
    assert site_links.page_problems(meta.format("Saturday 21 November 2026"), links()) == []
    assert len(site_links.page_problems(meta.format("soon"), links())) == 1


def fake_site(tmp_path, pack_version="1.2.3", manifest_version="1.2.3", settings=None):
    repo = Repo(tmp_path)
    site = tmp_path / "site"
    (site / "public" / "pack").mkdir(parents=True)
    (site / "src" / "app").mkdir(parents=True)
    (site / "config.json").write_text(json.dumps(settings or SETTINGS), encoding="utf-8")
    (site / "src" / "app" / "style.css").write_text("body { color: green; }\n", encoding="utf-8")
    with zipfile.ZipFile(site / "public" / "pack" / "MonkeySMP-Client-1.2.3.mrpack", "w") as z:
        z.writestr("modrinth.index.json", json.dumps({"versionId": pack_version}))
    (site / "public" / "pack" / "MonkeySMP-Player-1.2.3.zip").write_bytes(b"the installer")
    checksums.write(site / "public" / "pack")
    repo.manifest.parent.mkdir(parents=True)
    repo.manifest.write_text(json.dumps({"version": manifest_version}), encoding="utf-8")
    return repo


def test_check_reports_a_stale_wrapped_stylesheet_and_writing_fixes_it(tmp_path):
    repo = fake_site(tmp_path)
    assert site_links.problems(repo) == [
        "site/public/wrapped/site.css is not a copy of site/src/app/style.css (run python tools/site_links.py)"]
    assert site_links.main(["--check"], repo=repo) == 1
    assert site_links.main([], repo=repo) == 0
    assert site_links.main(["--check"], repo=repo) == 0
    copy = tmp_path / "site" / "public" / "wrapped" / "site.css"
    assert copy.read_text(encoding="utf-8") == "body { color: green; }\n"
    (tmp_path / "site" / "src" / "app" / "style.css").write_text("body { color: red; }\n", encoding="utf-8")
    assert site_links.main(["--check"], repo=repo) == 1


def test_the_served_pack_need_not_be_the_pinned_version(tmp_path):
    """Nothing builds a client pack any more, so an old one left on the site is not held to the manifest."""
    repo = fake_site(tmp_path, manifest_version="1.3.0")
    site_links.main([], repo=repo)
    assert site_links.problems(repo) == []


def test_a_missing_pack_is_reported(tmp_path):
    repo = fake_site(tmp_path)
    site_links.main([], repo=repo)
    (tmp_path / "site" / "public" / "pack" / "MonkeySMP-Client-1.2.3.mrpack").unlink()
    assert site_links.problems(repo) == [
        "site: MODPACK_URL is pack/MonkeySMP-Client-1.2.3.mrpack, but "
        "site/public/pack/MonkeySMP-Client-1.2.3.mrpack doesn't exist",
        "site/public/pack/SHA256SUMS.txt: lists MonkeySMP-Client-1.2.3.mrpack, which isn't in site/public/pack/ "
        "(run python tools/site_links.py)"]


def test_the_served_files_need_their_checksum_list(tmp_path):
    repo = fake_site(tmp_path)
    site_links.main([], repo=repo)
    pack = tmp_path / "site" / "public" / "pack"
    (pack / "SHA256SUMS.txt").unlink()
    assert site_links.problems(repo) == [
        "site/public/pack/SHA256SUMS.txt: missing (run python tools/site_links.py)"]
    assert site_links.main([], repo=repo) == 0, "writing makes the list again"
    assert sorted(checksums.load(pack)) == ["MonkeySMP-Client-1.2.3.mrpack", "MonkeySMP-Player-1.2.3.zip"]
    assert site_links.main(["--check"], repo=repo) == 0


def test_a_checksum_list_that_drifted_from_the_files_is_reported(tmp_path):
    repo = fake_site(tmp_path)
    site_links.main([], repo=repo)
    pack = tmp_path / "site" / "public" / "pack"
    (pack / "MonkeySMP-Player-1.2.3.zip").write_bytes(b"another installer")
    [error] = site_links.problems(repo)
    assert error.startswith("site/public/pack/SHA256SUMS.txt: MonkeySMP-Player-1.2.3.zip is listed as ")
    (pack / "MonkeySMP-Player-1.2.4.zip").write_bytes(b"the next installer")
    assert len(site_links.problems(repo)) == 2, "a file the list doesn't name is reported too"
    assert site_links.main(["--check"], repo=repo) == 1
    assert site_links.main([], repo=repo) == 0 and site_links.problems(repo) == []


def test_downloads_served_elsewhere_need_no_checksum_list(tmp_path):
    repo = fake_site(tmp_path, settings=links(MODPACK_URL="https://modrinth.com/modpack/monkeysmp",
                                              INSTALLER_URL="https://example.com/MonkeySMP-Player-1.2.3.zip"))
    site_links.main([], repo=repo)
    (tmp_path / "site" / "public" / "pack" / "SHA256SUMS.txt").unlink()
    assert site_links.problems(repo) == []


def test_a_pack_served_elsewhere_is_not_looked_for(tmp_path):
    repo = fake_site(tmp_path, settings=links(MODPACK_URL="https://modrinth.com/modpack/monkeysmp"))
    (tmp_path / "site" / "public" / "pack" / "MonkeySMP-Client-1.2.3.mrpack").unlink()
    site_links.main([], repo=repo)
    assert site_links.problems(repo) == []


def test_a_broken_config_is_reported_before_anything_else(tmp_path):
    repo = fake_site(tmp_path)
    (tmp_path / "site" / "config.json").write_text("{ not json", encoding="utf-8")
    [error] = site_links.problems(repo)
    assert error.startswith("site/config.json: ")
    (tmp_path / "site" / "config.json").write_text(json.dumps(links(LAUNCH_AT="soon")), encoding="utf-8")
    [error] = site_links.problems(repo)
    assert "LAUNCH_AT" in error


def sitemap(*paths):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "".join(f"<url>\n<loc>https://example.com{p}</loc>\n</url>\n" for p in paths) + "</urlset>\n")


def built_paths():
    return [site_links.page_path(Path("out"), Path("out") / name) for name in site_links.PAGES]


def write_build(out, listed=None):
    """Every page the build must have, with a sitemap.xml that lists `listed` (every page by default)."""
    for name in site_links.PAGES:
        (out / name).parent.mkdir(parents=True, exist_ok=True)
        (out / name).write_text(GOOD_LINKS + GOOD_LAUNCH, encoding="utf-8")
    (out / "sitemap.xml").write_text(sitemap(*(built_paths() if listed is None else listed)), encoding="utf-8")


def test_a_page_is_served_at_its_clean_address():
    out = Path("out")
    assert site_links.page_path(out, out / "index.html") == "/"
    assert site_links.page_path(out, out / "changes.html") == "/changes"
    assert site_links.page_path(out, out / "guide" / "commands" / "players.html") == "/guide/commands/players"


def test_the_sitemap_must_list_every_built_page_but_the_404(tmp_path):
    out = tmp_path / "out"
    write_build(out)
    (out / "404.html").write_text("", encoding="utf-8")
    (out / "_not-found.html").write_text("", encoding="utf-8")
    assert site_links.sitemap_problems(out) == []
    write_build(out, [p for p in built_paths() if p != "/guide/week"] + ["/guide/gone"])
    assert site_links.sitemap_problems(out) == [
        "out/sitemap.xml: no /guide/week (add it to site/src/app/sitemap.ts)",
        "out/sitemap.xml: lists /guide/gone, which the build doesn't have",
    ]
    (out / "sitemap.xml").unlink()
    assert site_links.sitemap_problems(out) == ["out/sitemap.xml: missing (site/src/app/sitemap.ts)"]


def test_built_checks_every_page(tmp_path):
    repo = fake_site(tmp_path)
    site_links.main([], repo=repo)
    out = tmp_path / "site" / "out"
    out.mkdir()
    assert site_links.main(["--check", "--built", str(out)], repo=repo) == 1
    write_build(out)
    assert site_links.main(["--check", "--built", str(out)], repo=repo) == 0
    (out / "guide.html").write_text(GOOD_LINKS.replace("discord.gg/abc", "discord.gg/old"), encoding="utf-8")
    [error] = site_links.problems(repo, built=out)
    assert error.startswith("out/guide.html: data-link=\"STORE_URL\" goes to https://discord.gg/old")


def test_built_checks_pages_in_folders_too(tmp_path):
    repo = fake_site(tmp_path)
    site_links.main([], repo=repo)
    out = tmp_path / "site" / "out"
    write_build(out)
    (out / "guide" / "week.html").write_text(GOOD_LINKS.replace("discord.gg/abc", "discord.gg/old"), encoding="utf-8")
    [error] = site_links.problems(repo, built=out)
    assert error.startswith("out/guide/week.html: data-link=\"STORE_URL\" goes to https://discord.gg/old")


def test_a_repo_without_the_site_has_nothing_to_check(tmp_path):
    assert site_links.problems(Repo(tmp_path)) == []


def test_a_missing_calendar_file_is_reported(tmp_path):
    repo = fake_site(tmp_path, settings=links(CALENDAR_URL="/season.ics"))
    site_links.main([], repo=repo)
    assert site_links.problems(repo) == ["site: CALENDAR_URL is /season.ics, but site/public/season.ics doesn't "
                                         "exist (run python tools/season_ics.py)"]
    (tmp_path / "site" / "public" / "season.ics").write_bytes(b"BEGIN:VCALENDAR\r\n")
    assert site_links.problems(repo) == []


def test_a_calendar_kept_elsewhere_is_not_looked_for(tmp_path):
    repo = fake_site(tmp_path)
    site_links.main([], repo=repo)
    assert site_links.problems(repo) == []
    assert site_links.local_file("https://cal.example.com/season.ics") == ""
    assert site_links.local_file("/season.ics") == site_links.local_file("season.ics") == "season.ics"
    assert site_links.local_file("") == ""
    assert site_links.local_file("//cdn.example.com/season.ics") == ""
    assert site_links.local_file("/season.ics?v=2") == site_links.local_file("season.ics#top") == "season.ics"


def test_the_build_must_hold_the_calendar_and_link_it_from_the_week(tmp_path):
    repo = fake_site(tmp_path, settings=links(CALENDAR_URL="/season.ics"))
    (tmp_path / "site" / "public" / "season.ics").write_bytes(b"BEGIN:VCALENDAR\r\n")
    site_links.main([], repo=repo)
    out = tmp_path / "site" / "out"
    write_build(out)
    errors = site_links.problems(repo, built=out)
    assert errors[0].endswith("no season.ics (CALENDAR_URL; it is site/public/season.ics)")
    (out / "season.ics").write_bytes(b"x")
    [error] = site_links.problems(repo, built=out)
    assert error == "out/guide/week.html: no link to CALENDAR_URL (players look for the schedule there)"
    link = '<a data-link="CALENDAR_URL" href="/season.ics">Add to calendar</a>'
    (out / "guide" / "week.html").write_text(GOOD_LINKS + GOOD_LAUNCH + link, encoding="utf-8")
    assert site_links.problems(repo, built=out) == []


def test_the_real_site_matches_its_config():
    assert site_links.problems(REPO) == []


def test_the_real_config_is_what_the_site_reads():
    # src/lib/config.ts imports config.json through the "@config" path in tsconfig.json.
    tsconfig = json.loads((site_links.site() / "tsconfig.json").read_text(encoding="utf-8"))
    assert tsconfig["compilerOptions"]["paths"]["@config"] == ["./config.json"]
    assert 'from "@config"' in (site_links.site() / "src" / "lib" / "config.ts").read_text(encoding="utf-8")


def test_the_rulebook_page_is_the_players_part_of_the_rulebook():
    assert site_links.rulebook_copy().read_text(encoding="utf-8") == site_links.rulebook_text(
        site_links.rulebook().read_text(encoding="utf-8"))
    copy = site_links.rulebook_copy().read_text(encoding="utf-8")
    # Season 1's rulebook from its short version on: the note for maintainers above it stays out.
    assert "1. **No cheats.**" in copy and "replaces `docs/RULES.md`" not in copy
    # MDX would read these as JSX, and it has no tables: the punishment ladder comes as a list.
    assert "<" not in copy.split("*/}", 1)[1]
    assert not [line for line in copy.splitlines() if line.startswith("|")]
    assert "* **Severe**: Rules: 1, 2, 4, 18, 22, 27; 1st: 30-day ban; 2nd: Permanent." in copy


def test_a_stale_rulebook_is_reported_or_replaced(tmp_path):
    repo = Repo(tmp_path)
    (tmp_path / "docs" / "relaunch").mkdir(parents=True)
    book = "# Title\n\nFor maintainers.\n\n## The short version\n\n1. Rule.\n"
    (tmp_path / "docs" / "relaunch" / "rules.md").write_text(book, encoding="utf-8")
    assert "run python tools/site_links.py" in site_links.rulebook_problems(repo)[0]
    assert site_links.rulebook_problems(repo, write=True) == []
    assert site_links.rulebook_problems(repo) == []
    copy = site_links.rulebook_copy(repo).read_text(encoding="utf-8")
    assert "For maintainers" not in copy and "1. Rule." in copy


def test_a_table_in_the_rulebook_becomes_a_list():
    table = ["| Kind | Rules | 1st | 2nd |", "| --- | --- | --- | --- |", "| Minor | 8, 9 | Warning | |"]
    assert site_links.table_as_list(table) == ["* **Minor**: Rules: 8, 9; 1st: Warning."]
    book = "## The short version\n\nBefore.\n\n" + "\n".join(table) + "\n\n- After.\n"
    assert site_links.rulebook_text(book).endswith("Before.\n\n* **Minor**: Rules: 8, 9; 1st: Warning.\n\n- After.\n")


def test_every_old_pack_redirect_lands_on_the_current_file(tmp_path):
    """Each release rewrites site/vercel.json's old-pack redirects by hand; one left behind 404s an old link."""
    repo = fake_site(tmp_path)
    site_links.main([], repo=repo)
    links = site_links.links(repo)
    pack, installer = site_links.local_file(links["MODPACK_URL"]), site_links.local_file(links["INSTALLER_URL"])
    vercel = site_links.site(repo) / "vercel.json"

    def redirects(*rules):
        vercel.write_text(json.dumps({"redirects": [{"source": s, "destination": d, "permanent": False}
                                                    for s, d in rules]}))
        return site_links.redirect_problems(links, repo)

    assert redirects(("/pack/Old-1.0.0.mrpack", f"/{pack}"), ("/pack/Old-1.0.0.zip", f"/{installer}"),
                     ("/elsewhere", "/x")) == []
    [stale] = redirects(("/pack/Old-1.0.0.mrpack", "/pack/MonkeySMP-Client-0.9.0.mrpack"))
    assert "not the current .mrpack" in stale
    [crossed] = redirects(("/pack/Old-1.0.0.zip", f"/{pack}"))           # an installer link sent to the pack
    assert "not the current .zip" in crossed
    assert site_links.problems(repo)                                     # and --check fails with it


def test_the_front_page_names_the_minecraft_version_the_server_runs():
    import re
    front = (REPO.root / "site" / "src" / "content" / "front.tsx").read_text(encoding="utf-8")
    (game,) = re.findall(r'export const GAME = "Minecraft Java ([^"]+)";', front)
    assert game == REPO.load_manifest()["minecraft"]


def test_the_front_page_prices_are_the_shops():
    board = json.loads((REPO.root / "site" / "src" / "content" / "prices.json").read_text(encoding="utf-8"))
    pays = {i.material: i.sell for i in economy.read_table(REPO.root / economy.TABLE)}
    assert board and [[name, item, pays[item]] for name, item, _ in board] == board
