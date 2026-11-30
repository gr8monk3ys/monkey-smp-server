"""Checks the site's settings (site/config.json) and what the site serves from them.

    python tools/site_links.py --check             exit 1 if something is wrong (validate.py runs this too)
    python tools/site_links.py                     the same, after copying Season Wrapped's stylesheet and the rulebook
                                                   and writing the pack files' checksum list
    python tools/site_links.py --built site/out    also check a build's pages (checks.py's site step, after the build)

config.json is the one place the site's links, the server address and the launch time live. The site (Next.js,
site/README.md) reads it when it is built and writes every link and the launch time into its pages, so they
work without JavaScript; this checks the same file from the Python side:
  - every key is there and is a string, and nothing else is (a misspelt key would otherwise go unnoticed);
    MODPACK_URL and INSTALLER_URL may be left out: the client pack and the player installer went with the
    relaunch (players join with a plain client), and nothing in the repo builds them any more;
  - LAUNCH_AT is an ISO 8601 time with its offset ("2026-11-08T01:00:00Z");
  - when MODPACK_URL names a file of the site's own (site/public/pack/), that file is there;
  - the pack and the installer, when the site serves them itself, have a SHA256SUMS.txt beside them that lists
    exactly the files in that folder, each with the hash it has now (tools/checksums.py): the front page tells
    players to check a download against it. Without --check, a missing or stale list is written again;
  - site/public/wrapped/site.css is a copy of the site's stylesheet (src/app/style.css): Season Wrapped's pages
    (tools/wrapped.py) are plain HTML that load it, since the built site's own CSS has a new name every build.
    Without --check, a stale copy is replaced instead of reported;
  - site/src/content/guide/rulebook.mdx is Season 1's rulebook, docs/relaunch/rules.md, from its short version on,
    for the guide's rulebook page (its tables as lists, since the site's MDX has no tables). It's replaced or
    reported the same way.
With --built DIR, the built pages are checked too: every data-link anchor goes where config.json says (a link
whose URL is empty points at the Discord with a "coming soon" title) and every data-launch element says the
launch as tools/season_calendar.py does ({date} the day in Pacific time, "Saturday 7 November 2026"; {pacific}
"5 PM Pacific"; {eastern} "8 PM Eastern", with the weekday when it falls on the next day), with a <time>'s
datetime set to LAUNCH_AT. The site works those out in TypeScript; this is what keeps the two in step. And
sitemap.xml (site/src/app/sitemap.ts, a list kept by hand) must name every built page but the 404 page, and
nothing that isn't one. Every old pack URL that site/vercel.json redirects must land on the current pack or
installer. The live-pack list (site/live-packs.json) is checked too, and with --built, that no page
sells a feature of a pack that isn't running (tools/live_packs.py).
"""
import argparse
import datetime as dt
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

import checksums
import live_packs
import season_calendar
from repo import REPO

SOON = "Coming soon: ask in the Discord"
KEYS = ("ADDRESS", "DISCORD_INVITE", "CONTACT_URL", "STORE_URL", "MAP_URL", "STATUS_URL", "STANDINGS_URL",
        "CALENDAR_URL", "LAUNCH_AT")
# Settings config.json may still have but needn't: the old client pack's and player installer's downloads.
OPTIONAL = ("MODPACK_URL", "INSTALLER_URL")
SETTINGS = KEYS + OPTIONAL
# Every page the build must have. The guide's are site/src/content/guide/pages.ts, one file each (cleanUrls).
GUIDE = ("guide", "guide/hearts", "guide/claims", "guide/money", "guide/rules", "guide/week", "guide/commands",
         "guide/discord", *(f"guide/commands/{rank}" for rank in ("players", "supporters", "moderators", "admins")))
PAGES = ("index.html", "changes.html", "creators.html", "privacy.html", "terms.html",
         *(f"{page}.html" for page in GUIDE))
# The page for a missing address (and Next's own copy of it): never in the sitemap.
NOT_FOUND = ("404.html", "_not-found.html")
RULEBOOK_START = "## The short version"   # docs/relaunch/rules.md: what comes before is for maintainers
SITEMAP_LOC = re.compile(r"<loc>\s*https?://[^/<]+(/[^<]*?)\s*</loc>")
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


def site(repo=REPO) -> Path:
    return repo.root / "site"


def config_file(repo=REPO) -> Path:
    return site(repo) / "config.json"


def load_links(config_json: str) -> dict[str, str]:
    """config.json's settings (its text); ValueError when it isn't a JSON object."""
    links = json.loads(config_json)
    if not isinstance(links, dict):
        raise ValueError("config.json must hold one JSON object")
    return links


def links(repo=REPO) -> dict[str, str]:
    """The site's settings, {} when the checkout has no site."""
    path = config_file(repo)
    return load_links(path.read_text(encoding="utf-8")) if path.is_file() else {}


def target(links: dict[str, str], key: str) -> tuple[str, str | None]:
    """The href a link to config.json's `key` gets, and its title (None: no title). The site does the same
    (src/lib/config.ts)."""
    if links[key]:
        return links[key], None
    if key != "DISCORD_INVITE" and links.get("DISCORD_INVITE"):
        return links["DISCORD_INVITE"], SOON
    return "#", None


def launch_time(value: str) -> dt.datetime:
    """LAUNCH_AT as a time; ValueError unless it is an ISO 8601 time with an offset."""
    when = dt.datetime.fromisoformat(value)
    if when.tzinfo is None:
        raise ValueError("no time zone")
    return when


def launch_words(when: dt.datetime) -> dict[str, str]:
    """What a data-launch template can say: {date}, {pacific} and {eastern} (season_calendar.words)."""
    return season_calendar.words(when)


def config_problems(links: dict) -> list[str]:
    errors = [f"config.json: {key} is missing" for key in KEYS if key not in links]
    errors += [f"config.json: {key} is not a setting the site has (the settings: {', '.join(SETTINGS)})"
               for key in links if key not in SETTINGS]
    errors += [f"config.json: {key} should be a string" for key in SETTINGS
               if key in links and not isinstance(links[key], str)]
    if isinstance(links.get("LAUNCH_AT"), str):
        try:
            launch_time(links["LAUNCH_AT"])
        except ValueError:
            errors.append("config.json: LAUNCH_AT should be an ISO 8601 time with its offset, like "
                          f'"2026-11-22T01:00:00Z", not "{links["LAUNCH_AT"]}"')
    return errors


def pack_problems(links: dict[str, str], repo=REPO) -> list[str]:
    url = links.get("MODPACK_URL", "")
    if not isinstance(url, str) or not url.endswith(".mrpack") or re.match(r"[a-z]+:", url):
        return []
    path = site(repo) / "public" / url.lstrip("/")
    if not path.is_file():
        return [f"site: MODPACK_URL is {url}, but site/public/{url.lstrip('/')} doesn't exist"]
    return []


def local_file(url: str) -> str:
    """The path under site/public a setting names ("/a.ics", "a.ics" and "/a.ics?v=2" are a.ics), or "" for a link
    elsewhere ("https://...", "//host/...")."""
    if not url or url.startswith("//") or re.match(r"[a-z][a-z0-9+.-]*:", url, re.IGNORECASE):
        return ""
    return re.split(r"[?#]", url, maxsplit=1)[0].lstrip("/")


def checksum_problems(links: dict[str, str], repo=REPO, write=False) -> list[str]:
    """Each folder the site serves the pack or the installer from has a SHA256SUMS.txt for its files (the front
    page links to the one beside the first of the two: src/lib/config.ts, checksumsBeside)."""
    errors = []
    public = site(repo) / "public"
    names = [name for key in ("MODPACK_URL", "INSTALLER_URL") if (name := local_file(links.get(key, "")))]
    for folder in dict.fromkeys((public / name).parent for name in names if (public / name).is_file()):
        label = folder.relative_to(repo.root).as_posix()
        found = checksums.problems(folder, label)
        if found and write:
            checksums.write(folder)
            print(f"updated {label}/{checksums.NAME}")
            continue
        errors += [f"{e} (run python tools/site_links.py)" for e in found]
    return errors


def redirect_problems(links: dict[str, str], repo=REPO) -> list[str]:
    """site/vercel.json sends each old pack URL (/pack/...) to the current one: every such redirect must land on
    the pack or installer config.json names, of the same kind (.mrpack to the pack, .zip to the installer), and
    that file must be on the site. Each release rewrites these by hand; one left behind points at a deleted file."""
    path = site(repo) / "vercel.json"
    if not path.is_file():
        return []
    try:
        rules = json.loads(path.read_text(encoding="utf-8")).get("redirects") or []
    except (ValueError, AttributeError):
        return ["site/vercel.json: not a JSON object"]
    current = {".mrpack": local_file(links.get("MODPACK_URL", "")), ".zip": local_file(links.get("INSTALLER_URL", ""))}
    errors = []
    for rule in rules:
        source = rule.get("source", "") if isinstance(rule, dict) else ""
        if not source.startswith("/pack/"):
            continue
        kind = ".mrpack" if source.endswith(".mrpack") else ".zip" if source.endswith(".zip") else None
        want = current.get(kind) if kind else None
        if not want:
            continue      # served elsewhere (Modrinth): nothing on the site to point at
        dest = rule.get("destination", "")
        if dest.lstrip("/") != want:
            errors.append(f"site/vercel.json: {source} redirects to {dest}, not the current {kind} (/{want})")
        elif not (site(repo) / "public" / want).is_file():
            errors.append(f"site/vercel.json: {source} redirects to /{want}, which isn't in site/public")
    return errors


def calendar_problems(links: dict[str, str], repo=REPO) -> list[str]:
    """CALENDAR_URL, when it is a file of the site's own, must be there (tools/season_ics.py makes it and
    validate.py checks it is current)."""
    name = local_file(links.get("CALENDAR_URL", ""))
    if name and not (site(repo) / "public" / name).is_file():
        return [f"site: CALENDAR_URL is {links['CALENDAR_URL']}, but site/public/{name} doesn't exist "
                "(run python tools/season_ics.py)"]
    return []


def stylesheet(repo=REPO) -> Path:
    return site(repo) / "src" / "app" / "style.css"


def wrapped_stylesheet(repo=REPO) -> Path:
    return site(repo) / "public" / "wrapped" / "site.css"


def stylesheet_problems(repo=REPO, write=False) -> list[str]:
    source, copy = stylesheet(repo), wrapped_stylesheet(repo)
    if not source.is_file():
        return []
    if copy.is_file() and copy.read_bytes() == source.read_bytes():
        return []
    if write:
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_bytes(source.read_bytes())
        print("updated site/public/wrapped/site.css")
        return []
    return ["site/public/wrapped/site.css is not a copy of site/src/app/style.css (run python tools/site_links.py)"]


def rulebook(repo=REPO) -> Path:
    return repo.root / "docs" / "relaunch" / "rules.md"


def rulebook_copy(repo=REPO) -> Path:
    return site(repo) / "src" / "content" / "guide" / "rulebook.mdx"


def table_as_list(lines: list[str]) -> list[str]:
    """A Markdown table as a list, one item a row: "* **first cell**: header: cell; header: cell." (empty cells
    left out). The site's MDX has no tables. The "*" starts a list of its own even next to a "-" list."""
    rows = [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in lines]
    head, body = rows[0], rows[2:]
    items = []
    for row in body:
        rest = "; ".join(f"{name}: {cell}" for name, cell in zip(head[1:], row[1:], strict=False) if cell)
        items.append(f"* **{row[0]}**: {rest}.")
    return items


def rulebook_text(book: str) -> str:
    """What the guide's rulebook page shows of docs/relaunch/rules.md: everything from the short version on."""
    lines, out, table = book[book.index(RULEBOOK_START):].rstrip().split("\n"), [], []
    for line in [*lines, ""]:
        if line.startswith("|"):
            table.append(line)
            continue
        if table:
            out += table_as_list(table)
            table = []
        out.append(line)
    players = "\n".join(out).rstrip()
    return f"{{/* Copied from docs/relaunch/rules.md by tools/site_links.py: change it there. */}}\n\n{players}\n"


def rulebook_problems(repo=REPO, write=False) -> list[str]:
    source, copy = rulebook(repo), rulebook_copy(repo)
    if not source.is_file():
        return []
    text = rulebook_text(source.read_text(encoding="utf-8"))
    if copy.is_file() and copy.read_text(encoding="utf-8") == text:
        return []
    if write:
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_text(text, encoding="utf-8", newline="\n")
        print("updated site/src/content/guide/rulebook.mdx")
        return []
    return ["site/src/content/guide/rulebook.mdx is not a copy of docs/relaunch/rules.md "
            "(run python tools/site_links.py)"]


class _Page(HTMLParser):
    """The data-link anchors and data-launch elements of a page, with their text."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.anchors: list[dict[str, str | None]] = []
        self.launches: list[tuple[str, dict[str, str | None], list[str]]] = []
        self._open: list[tuple[str, list[str]]] = []

    def handle_starttag(self, tag, attrs):
        found = dict(attrs)
        if tag == "a" and "data-link" in found:
            self.anchors.append(found)
        if "data-launch" in found:
            text: list[str] = []
            self.launches.append((tag, found, text))
            if tag not in VOID:
                self._open.append((tag, text))
        elif self._open and tag not in VOID:
            self._open.append((tag, self._open[-1][1]))

    def handle_endtag(self, tag):
        if self._open:
            self._open.pop()

    def handle_data(self, data):
        if self._open:
            self._open[-1][1].append(data)


def page_problems(page: str, links: dict[str, str]) -> list[str]:
    """What in one built page doesn't say what config.json does."""
    parsed = _Page()
    parsed.feed(page)
    errors = []
    for a in parsed.anchors:
        key = a["data-link"] or ""
        if key not in links or key not in SETTINGS:
            errors.append(f'data-link="{key}" is not set in config.json')
            continue
        href, title = target(links, key)
        if (a.get("href"), a.get("title")) != (href, title):
            errors.append(f'data-link="{key}" goes to {a.get("href")} (title {a.get("title")!r}), but config.json '
                          f"says {href} (title {title!r})")
    if parsed.launches:
        try:
            when = launch_time(links.get("LAUNCH_AT") or "")
        except ValueError:
            return errors + ["data-launch needs LAUNCH_AT in config.json"]
        words = launch_words(when)
        for tag, attrs, text in parsed.launches:
            template = attrs["data-launch"] or ""
            try:
                said = template.format_map(words)
            except (KeyError, ValueError, IndexError):
                errors.append(f'data-launch="{template}" can only use {{date}}, {{pacific}} and {{eastern}}')
                continue
            shown = attrs.get("content") if tag == "meta" else "".join(text)
            if shown != said:
                errors.append(f'<{tag} data-launch="{template}"> says "{shown}", not "{said}"')
            if tag == "time" and attrs.get("datetime") != links["LAUNCH_AT"]:
                errors.append(f'<time data-launch="{template}"> has datetime="{attrs.get("datetime")}", '
                              f'not "{links["LAUNCH_AT"]}"')
    return errors


def page_path(out: Path, page: Path) -> str:
    """The address a built page is served at (cleanUrls): index.html is "/", guide/week.html "/guide/week"."""
    path = "/" + page.relative_to(out).with_suffix("").as_posix()
    return "/" if path == "/index" else path


def sitemap_problems(out: Path) -> list[str]:
    """What sitemap.xml leaves out of the build's pages, or lists that the build doesn't have."""
    sitemap = out / "sitemap.xml"
    if not sitemap.is_file():
        return [f"{out.name}/sitemap.xml: missing (site/src/app/sitemap.ts)"]
    listed = {m.group(1) for m in SITEMAP_LOC.finditer(sitemap.read_text(encoding="utf-8"))}
    built = {page_path(out, page) for page in out.rglob("*.html")
             if page.relative_to(out).as_posix() not in NOT_FOUND}
    return ([f"{out.name}/sitemap.xml: no {path} (add it to site/src/app/sitemap.ts)"
             for path in sorted(built - listed)]
            + [f"{out.name}/sitemap.xml: lists {path}, which the build doesn't have"
               for path in sorted(listed - built)])


def built_problems(out: Path, links: dict[str, str]) -> list[str]:
    """What in a build (site/out) is missing or out of step with config.json."""
    errors = [f"{out}: no {name} (is next.config.mjs's output still 'export'?)" for name in PAGES
              if not (out / name).is_file()]
    for page in sorted(out.rglob("*.html")):  # the guide's pages sit in out/guide/
        errors += [f"{out.name}/{page.relative_to(out).as_posix()}: {e}"
                   for e in page_problems(page.read_text(encoding="utf-8"), links)]
    if name := local_file(links.get("CALENDAR_URL", "")):
        if not (out / name).is_file():
            errors.append(f"{out}: no {name} (CALENDAR_URL; it is site/public/{name})")
        week = out / "guide" / "week.html"
        if week.is_file() and 'data-link="CALENDAR_URL"' not in week.read_text(encoding="utf-8"):
            errors.append(f"{out.name}/guide/week.html: no link to CALENDAR_URL (players look for the schedule there)")
    return errors + sitemap_problems(out)


def problems(repo=REPO, write=False, built: Path | None = None) -> list[str]:
    """What is wrong with config.json and what is served from it; with write, refresh the copied files."""
    path = config_file(repo)
    if not path.is_file():
        return []
    try:
        settings = load_links(path.read_text(encoding="utf-8"))
    except ValueError as e:
        return [f"site/config.json: {e}"]
    errors = config_problems(settings)
    if errors:
        return errors
    errors += pack_problems(settings, repo) + checksum_problems(settings, repo, write)
    errors += redirect_problems(settings, repo)
    errors += calendar_problems(settings, repo) + stylesheet_problems(repo, write)
    errors += rulebook_problems(repo, write) + live_packs.list_problems(repo)
    if built is not None:
        errors += built_problems(built, settings) + live_packs.built_problems(built, repo)
    return errors


def main(argv=None, repo=REPO) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true",
                    help="report a stale copied file or checksum list instead of writing it")
    ap.add_argument("--built", type=Path, metavar="DIR", help="also check a build's pages (site/out)")
    a = ap.parse_args(argv)
    errors = problems(repo, write=not a.check, built=a.built)
    for e in errors:
        print("ERROR", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
