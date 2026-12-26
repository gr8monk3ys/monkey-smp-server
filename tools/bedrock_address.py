"""The address Bedrock players type, set in one place.

    python3 tools/bedrock_address.py check                  are the site, the art and the docs in step?
    python3 tools/bedrock_address.py set HOST [--port N]    change it everywhere players read it

Bedrock can't follow the SRV record Java uses, so players type the host name (and the port) themselves, and it is
written out in the site, the marketing art and a dozen docs and posts. At home (docs/LIVE.md) it becomes the name
playit.gg gives the Bedrock tunnel, which isn't known until that tunnel exists, so the move PR fills a few files with
the placeholder BEDROCK-ADDRESS-TBD. `set` replaces the old address and the placeholder in every file in MANAGED,
changes the port on the lines that name the address, records both here, so the next change starts from them, and
sets the site's BEDROCK_READY, so the pages show the address instead of saying it is coming.

The A record `play.monkeysmp.lscaturchio.xyz` in the hosting docs (docs/LIVE.md, docs/PROMOTION.md's DNS table) is a
DNS name, not what players type, so those lines are left alone. Stdlib only.
"""
import argparse
import re
import sys
from pathlib import Path

ADDRESS = "play.monkeysmp.lscaturchio.xyz"
PORT = 19132
PLACEHOLDER = "BEDROCK-ADDRESS-TBD"

ROOT = Path(__file__).resolve().parent.parent
HERE = "tools/bedrock_address.py"
# Every file players read the address in. "table" means only its table rows ("| ..."): platform.md's prose also
# names the placeholder, as an instruction, which must stay. "ports" also changes the port on lines without the
# address: SHARING.md's message template has a "Port:" blank of its own.
SITE = "site/src/content/front.tsx"
READY = re.compile(r"^(export const BEDROCK_READY = )false;", re.M)
MANAGED = {
    "site/src/content/front.tsx": "all",
    "marketing/season1/art.py": "all",
    "README.md": "all",
    "PRODUCT.md": "all",
    "GLOSSARY.md": "all",
    "docs/PLAYERS.md": "all",
    "docs/SHARING.md": "ports",
    "docs/MODRINTH.md": "all",
    "docs/PROMOTION.md": "all",
    "docs/relaunch/platform.md": "table",
    "docs/relaunch/marketing/server-lists.md": "all",
    "docs/relaunch/marketing/launch-posts.md": "all",
    "docs/relaunch/launch-kit/socials.md": "all",
}
LABEL = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
HOST = re.compile(rf"^(?=.{{1,253}}$){LABEL}(?:\.{LABEL})+$")
# The constants that hold it in code: the site's two exports, the art's default and port, and this file's own.
CONSTANTS = [
    (re.compile(r'(export const BEDROCK_ADDRESS = ")[^"]*(";)'), "address"),
    (re.compile(r"(export const BEDROCK_PORT = )\d+(;)"), "port"),
    (re.compile(r'(os\.environ\.get\("MONKEY_BEDROCK", ")[^"]*("\))'), "address"),
    (re.compile(r'(^BEDROCK_PORT = ")\d+(")', re.M), "port"),
    (re.compile(r'(^ADDRESS = ")[^"]*(")', re.M), "address"),
    (re.compile(r"(^PORT = )\d+()$", re.M), "port"),
]


def current(root: Path) -> tuple[str, int]:
    """The address and port this file holds (in root's copy of it, for tests on a copy)."""
    text = (root / HERE).read_text(encoding="utf-8")
    address = re.search(r'^ADDRESS = "([^"]*)"', text, re.M)
    port = re.search(r"^PORT = (\d+)$", text, re.M)
    return (address[1] if address else ADDRESS), (int(port[1]) if port else PORT)


def whole(name: str) -> re.Pattern:
    """name as a whole host: not part of a longer name, a URL or an e-mail address. A full stop after it may end a
    sentence."""
    return re.compile(rf"(?<![A-Za-z0-9.@/:-]){re.escape(name)}(?![A-Za-z0-9/:-]|\.[A-Za-z0-9])")


def rewrite(text: str, scope: str, old: str, new: str, old_port: int, port: int) -> str:
    hosts = whole(old), whole(PLACEHOLDER)
    # The port as a number of its own, never digits inside a host name.
    number = re.compile(rf"(?<![\w.:/-]){old_port}(?![\w-])")
    out = []
    for line in text.splitlines(keepends=True):
        if scope == "constants" or (scope == "table" and not line.lstrip().startswith("|")):
            out.append(line)
            continue
        named = any(h.search(line) for h in hosts)
        if port != old_port and (named or scope == "ports"):
            line = number.sub(str(port), line)   # before the host goes in, so the new host is never touched
        if named:
            for h in hosts:
                line = h.sub(new, line)
        out.append(line)
    text = "".join(out)
    for pattern, kind in CONSTANTS:
        text = pattern.sub(lambda m, k=kind: m[1] + (new if k == "address" else str(port)) + m[2], text)
    return text


def set_address(root: Path, new: str, port: int | None = None) -> list[str]:
    """Writes the new address (and port) into every managed file and this one; returns the files it changed."""
    old, old_port = current(root)
    port = old_port if port is None else port
    changed = []
    # This file keeps its docstring and PLACEHOLDER: only its ADDRESS and PORT change.
    for name, scope in [*MANAGED.items(), (HERE, "constants")]:
        path = root / name
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        updated = rewrite(text, scope, old, new, old_port, port)
        if name == SITE:
            # The site shows the address only once it is real (BEDROCK_READY); until then it says it's coming.
            updated = READY.sub(r"\1true;", updated)
        if updated != text:
            path.write_text(updated, encoding="utf-8", newline="")
            changed.append(name)
    return changed


def problems(root: Path, placeholder: bool = True) -> list[str]:
    """Files out of step with the address here: a constant that differs, or (with placeholder) the move PR's
    placeholder still in place, which is right until the tunnel exists."""
    address, port = current(root)
    found = []
    for name, scope in MANAGED.items():
        path = root / name
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        lines = [x for x in text.splitlines() if scope != "table" or x.lstrip().startswith("|")]
        if placeholder and any(PLACEHOLDER in line for line in lines):
            found.append(f"{name}: still says {PLACEHOLDER}")
        for pattern, kind in CONSTANTS[:4]:
            m = pattern.search(text)
            if m and m[0] != m[1] + (address if kind == "address" else str(port)) + m[2]:
                found.append(f"{name}: {m[0].strip()} is not {address} port {port}")
    return found


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="list files out of step (exit 1 if any)")
    check.add_argument("--root", type=Path, default=ROOT)
    put = sub.add_parser("set", help="change the address (and port) everywhere")
    put.add_argument("host")
    put.add_argument("--port", type=int)
    put.add_argument("--root", type=Path, default=ROOT)
    args = ap.parse_args(argv)
    if args.command == "check":
        found = problems(args.root)
        for line in found:
            print(line)
        print("in step" if not found else f"{len(found)} file(s) out of step: run `set` with the address")
        return 1 if found else 0
    if not HOST.match(args.host) or args.host == PLACEHOLDER:
        print(f"not a host name: {args.host!r} (just the name or address, no scheme, no port)", file=sys.stderr)
        return 2
    if args.port is not None and not 1 <= args.port <= 65535:
        print(f"not a port: {args.port}", file=sys.stderr)
        return 2
    changed = set_address(args.root, args.host, args.port)
    for name in changed:
        print(f"changed {name}")
    print(f"{len(changed)} file(s) changed; check `git diff` before committing")
    return 0


if __name__ == "__main__":
    sys.exit(main())
