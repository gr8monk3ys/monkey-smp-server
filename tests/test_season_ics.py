import datetime as dt
import hashlib
import re
import subprocess
import sys

import pytest

import season_calendar
import season_ics
from repo import REPO

UTC = dt.timezone.utc  # noqa: UP017 (the tools keep to 3.10)
SITE = REPO.root / "site"
COMMITTED = (SITE / "public" / season_ics.NAME).read_bytes()


# ---------------------------------------------------------------- a small RFC 5545 reader, to read the file back


def unfold(raw: bytes) -> list[str]:
    """The content lines of a calendar, after checking what RFC 5545 asks of the bytes: CRLF ends every physical
    line (and nothing else does), none is over 75 octets, and a fold is a CRLF and one space."""
    assert raw.endswith(b"\r\n")
    assert b"\n" not in raw.replace(b"\r\n", b"") and b"\r" not in raw.replace(b"\r\n", b"")
    physical = raw.decode("utf-8").split("\r\n")[:-1]
    assert all(len(p.encode("utf-8")) <= 75 for p in physical), [p for p in physical if len(p.encode()) > 75]
    out: list[str] = []
    for p in physical:
        if p.startswith(" "):
            out[-1] += p[1:]
        else:
            out.append(p)
    return out


def unescape(value: str) -> str:
    return re.sub(r"\\(.)", lambda m: "\n" if m[1] in "nN" else m[1], value)


def parse(raw: bytes) -> tuple[dict[str, str], list[dict[str, str]]]:
    """(the calendar's own properties, each VEVENT's properties): a property's name without parameters."""
    lines = unfold(raw)
    assert lines[0] == "BEGIN:VCALENDAR" and lines[-1] == "END:VCALENDAR"
    calendar_props: dict[str, str] = {}
    events: list[dict[str, str]] = []
    current = None
    for line in lines[1:-1]:
        name, _, value = line.partition(":")
        name = name.split(";")[0]
        if line == "BEGIN:VEVENT":
            assert current is None
            current = {}
        elif line == "END:VEVENT":
            assert current is not None
            events.append(current)
            current = None
        else:
            assert name not in (current if current is not None else calendar_props), f"{name} twice"
            (current if current is not None else calendar_props)[name] = value
    assert current is None
    return calendar_props, events


def instant(value: str) -> dt.datetime:
    assert re.fullmatch(r"\d{8}T\d{6}Z", value), value
    return dt.datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)


def pacific(when: dt.datetime) -> dt.datetime:
    return when.astimezone(season_calendar.PACIFIC)


# ---------------------------------------------------------------- the committed file


def test_the_committed_file_is_what_the_tool_makes():
    assert season_ics.render() == COMMITTED, "run python tools/season_ics.py"
    assert season_ics.problems(REPO) == []


def test_a_missing_or_stale_file_is_reported(tmp_path):
    class Fake:
        root = tmp_path
    assert "is missing" in season_ics.problems(Fake())[0]
    (tmp_path / "site" / "public").mkdir(parents=True)
    (tmp_path / "site" / "public" / season_ics.NAME).write_bytes(COMMITTED.replace(b"Saturday", b"Sunday"))
    assert "is out of date" in season_ics.problems(Fake())[0]


def test_the_check_flag_changes_nothing_and_fails_on_a_stale_file(tmp_path, capsys):
    class Fake:
        root = tmp_path
    assert season_ics.main(["--check"], Fake()) == 1
    assert not (tmp_path / "site").exists()
    assert season_ics.main([], Fake()) == 0
    assert (tmp_path / "site" / "public" / season_ics.NAME).read_bytes() == COMMITTED
    assert season_ics.main(["--check"], Fake()) == 0


def test_the_script_runs_from_the_command_line():
    run = subprocess.run([sys.executable, str(REPO.root / "tools" / "season_ics.py"), "--check"],
                         capture_output=True, text=True, cwd=REPO.root / "tools")
    assert run.returncode == 0, run.stdout + run.stderr


def test_git_keeps_the_crlf_line_endings():
    # `* text=auto eol=lf` would turn every CRLF into LF on commit: .ics files are left alone.
    assert "*.ics -text" in (REPO.root / ".gitattributes").read_text(encoding="utf-8").splitlines()


# ---------------------------------------------------------------- RFC 5545


def test_the_file_parses_and_has_the_required_properties():
    props, events = parse(COMMITTED)
    assert props["VERSION"] == "2.0" and props["PRODID"] and props["CALSCALE"] == "GREGORIAN"
    assert props["METHOD"] == "PUBLISH"
    assert events
    for e in events:
        for name in ("UID", "DTSTAMP", "DTSTART", "SUMMARY"):
            assert e[name], name
        assert e["DURATION"] == season_ics.LENGTH and "DTEND" not in e   # the site gives no length: one for all
        assert e["SEQUENCE"] == str(season_ics.SEQUENCE)
        instant(e["DTSTART"])


def test_uids_are_unique_stable_and_do_not_depend_on_the_time():
    uids = [e["UID"] for e in parse(COMMITTED)[1]]
    assert len(uids) == len(set(uids)) == 9
    assert all(re.fullmatch(r"season-1-week-\d\d-(launch|event|finale)@monkeysmp\.lscaturchio\.xyz", u)
               for u in uids)
    # A season a week later (every moment moves) keeps every UID, so a phone updates its events, not adds copies.
    later = season_calendar.Season(season_calendar.RELAUNCH.launch + dt.timedelta(weeks=1))
    assert [e.uid for e in season_ics.events(later)] == [e.uid for e in season_ics.events()]
    assert [e.start for e in season_ics.events(later)] != [e.start for e in season_ics.events()]


def test_dtstamp_comes_from_the_data_not_the_clock():
    _, events = parse(COMMITTED)
    assert {e["DTSTAMP"] for e in events} == {e["LAST-MODIFIED"] for e in events} == {"20261130T230000Z"}
    assert season_calendar.RELAUNCH.launch > season_ics.PUBLISHED
    assert "datetime.now" not in (REPO.root / "tools" / "season_ics.py").read_text(encoding="utf-8")
    assert season_ics.render() == season_ics.render()


# The events as of the last SEQUENCE bump. When this fails: bump SEQUENCE and PUBLISHED in tools/season_ics.py, rerun
# it, then copy the digest and the new values here.
EVENTS_AS_PUBLISHED = ("914b4a77c20966a2d20a39f09866f4346b22aaf7c4c4e7a1ce806a2ceb257a7d", 2, "20261130T230000Z")


def test_changed_events_come_with_a_new_sequence_so_phones_take_them():
    words = "\n".join(f"{e.uid}|{season_ics.utc(e.start)}|{e.summary}|{e.description}|{e.url}"
                      for e in season_ics.events())
    digest = hashlib.sha256(words.encode("utf-8")).hexdigest()
    assert (digest, season_ics.SEQUENCE, season_ics.utc(season_ics.PUBLISHED)) == EVENTS_AS_PUBLISHED


def test_events_are_in_time_order_and_nothing_is_before_the_launch():
    starts = [instant(e["DTSTART"]) for e in parse(COMMITTED)[1]]
    assert starts == sorted(starts)
    assert starts[0] == season_calendar.RELAUNCH.launch


def test_text_is_escaped():
    assert season_ics.escape("a, b; c\\d\ne") == "a\\, b\\; c\\\\d\\ne"
    assert unescape(season_ics.escape("a, b; c\\d\r\ne")) == "a, b; c\\d\ne"
    props, events = parse(COMMITTED)
    # Read back, the description is the sentence the tool wrote, commas and all.
    first = events[1]
    assert unescape(first["DESCRIPTION"]) == season_ics.events()[1].description
    assert "," in season_ics.events()[1].description and "\\," in first["DESCRIPTION"]


def test_lines_fold_at_75_octets_and_never_inside_a_character():
    line = "DESCRIPTION:" + "Monkey é中\U0001f412 " * 30
    parts = season_ics.fold(line)
    assert len(parts) > 3
    assert all(len(p.encode("utf-8")) <= 75 for p in parts)
    assert all(p.startswith(" ") for p in parts[1:])
    assert "".join([parts[0], *(p[1:] for p in parts[1:])]) == line
    parts[0].encode("utf-8").decode("utf-8")   # every piece is whole characters
    # A line that fits is left alone, and so is one exactly 75 octets long.
    assert season_ics.fold("A" * 75) == ["A" * 75]
    assert len(season_ics.fold("A" * 76)) == 2


def test_folded_lines_read_back_whole():
    raw = season_ics.render()
    assert any(len(line.encode()) > 75 for line in unfold(raw))   # unfolding joined something that was folded


# ---------------------------------------------------------------- what is in it


def test_it_matches_the_season_calendar():
    # The launch, then each Saturday of Season 1 at 6 PM Pacific that has an event: every week up to the closing
    # week (the doc's week 9, the tools' week 8), which has no moment of its own, then the finale.
    season = season_calendar.RELAUNCH
    weeks = [week for week, _, _ in season_ics.SCHEDULE]
    assert weeks == [0, 1, 2, 3, 4, 5, 6, 7, season_calendar.RELAUNCH_FINALE_WEEK]
    expected = [season.launch] + [dt.datetime.combine(season.saturday(w), dt.time(18), season_calendar.PACIFIC)
                                  for w in weeks[1:]]
    assert [instant(e["DTSTART"]) for e in parse(COMMITTED)[1]] == expected
    assert pacific(expected[-1]).date() == season_calendar.RELAUNCH_FINALE


def test_the_times_are_the_pacific_ones_the_site_gives():
    by_kind: dict[str, list[dt.datetime]] = {"launch": [], "event": [], "finale": []}
    for e in parse(COMMITTED)[1]:
        by_kind[e["UID"].split("-")[4].split("@")[0]].append(pacific(instant(e["DTSTART"])))
    assert [(w.weekday(), w.hour, w.minute) for w in by_kind["launch"]] == [(5, 17, 0)]
    assert {(w.weekday(), w.hour, w.minute) for w in by_kind["event"] + by_kind["finale"]} == {(5, 18, 0)}
    assert len(by_kind["event"]) == 7 and len(by_kind["finale"]) == 1
    assert by_kind["launch"][0].date() == dt.date(2027, 1, 30)
    assert by_kind["finale"][0].date() == dt.date(2027, 4, 3)


def test_the_site_says_every_event_and_time_the_file_gives():
    guide = SITE / "src" / "content" / "guide"
    week = (guide / "week.ts").read_text(encoding="utf-8")
    assert 'at: "6 PM", text: "The week\'s event:' in week
    notes = (guide / "week-notes.mdx").read_text(encoding="utf-8")
    assert "starts at 6 PM Pacific" in notes and "**Launch, at 5 PM.**" in notes
    for name in ("King of the Hill", "The border opens** to 8,000", "Revival Night", "Dragon Night", "Base of the Week",
                 "The border opens** to 10,000", "Revival Night II", "King of the Hill II", "A guarded chest",
                 "The finale"):
        assert name in notes, name
    # The launch time itself is config.json's (the site spells it out from LAUNCH_AT): the same moment.
    config = (SITE / "config.json").read_text(encoding="utf-8")
    assert f'"LAUNCH_AT": "{season_calendar.RELAUNCH.launch.strftime("%Y-%m-%dT%H:%M:%SZ")}"' in config


def test_every_summary_is_a_name_the_site_gives():
    summaries = [unescape(e["SUMMARY"]) for e in parse(COMMITTED)[1]]
    assert summaries.count("Monkey SMP: Season 1 opens") == 1
    assert summaries.count("Monkey SMP: Season 1 finale") == 1
    assert summaries == [f"Monkey SMP: {title}" for _, title, _ in season_ics.SCHEDULE]
    text = unfold(COMMITTED)
    assert not [line for line in text if "standings" in line.lower() or "Season I " in line]


def test_the_address_and_site_are_the_sites_own():
    config = (SITE / "config.json").read_text(encoding="utf-8")
    assert f'"ADDRESS": "{season_ics.ADDRESS}"' in config
    lib = (SITE / "src" / "lib" / "config.ts").read_text(encoding="utf-8")
    assert f'SITE_URL = "{season_ics.SITE}"' in lib
    assert season_ics.DOMAIN == season_ics.ADDRESS


# ---------------------------------------------------------------- daylight saving


def test_six_pm_pacific_stays_six_pm_across_a_daylight_saving_change():
    # Season 1 runs over 14 March 2027, when the clocks go forward: the UTC instants move an hour, the Pacific times
    # don't.
    mine = [e for e in season_ics.events() if "-event@" in e.uid or "-finale@" in e.uid]
    assert len(mine) == 8
    offsets = {e.start.astimezone(season_calendar.PACIFIC).utcoffset() for e in mine}
    assert offsets == {dt.timedelta(hours=-8), dt.timedelta(hours=-7)}   # the change really falls inside
    for e in mine:
        local = pacific(e.start)
        assert (local.weekday(), local.hour, local.minute) == (5, 18, 0), e.uid
    utc_hours = {instant(season_ics.utc(e.start)).hour for e in mine}
    assert utc_hours == {1, 2}
    # The UIDs say which season.
    assert all(e.uid.startswith("season-2-") for e in season_ics.events(season_calendar.RELAUNCH, 2))


def test_the_utc_text_of_an_instant():
    assert season_ics.utc(dt.datetime(2026, 11, 7, 17, tzinfo=season_calendar.PACIFIC)) == "20261108T010000Z"
    assert season_ics.utc(dt.datetime(2027, 3, 20, 18, tzinfo=season_calendar.PACIFIC)) == "20270321T010000Z"
    assert season_ics.utc(dt.datetime(2027, 3, 13, 18, tzinfo=season_calendar.PACIFIC)) == "20270314T020000Z"


def test_it_is_linked_from_the_site_config():
    # The week page is where players look for the schedule; the link is a plain anchor, so it works without JS.
    config = (SITE / "config.json").read_text(encoding="utf-8")
    assert f'"CALENDAR_URL": "/{season_ics.NAME}"' in config
    page = (SITE / "src" / "app" / "guide" / "week" / "page.tsx").read_text(encoding="utf-8")
    assert 'ConfigLink to="CALENDAR_URL"' in page


@pytest.mark.parametrize("value", ["a" * 74, "a" * 75, "a" * 76, "é" * 37, "é" * 38])
def test_fold_edges_stay_within_75_octets(value):
    parts = season_ics.fold(value)
    assert all(len(p.encode("utf-8")) <= 75 for p in parts)
    assert "".join([parts[0], *(p[1:] for p in parts[1:])]) == value
