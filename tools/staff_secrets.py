"""Which parts of a settings file are secrets, for everything on the staff page that shows a file: Files, its download
and search, and the settings forms. tools/staff_panel.py shows them as ******** and puts them back on a save.

Two readers look at a file, and what either calls a secret is hidden:
- Scanner goes down the lines of any text. It knows a secret by its key's name (LEAF), by standing under such a key
  (PARENT: the list, text block, map or section below it), or by its value (an address with a password in it, a
  webhook's address). It follows a value over its lines: quotes, brackets, YAML's | blocks, a backslash at the end.
- The settings forms' own parsers (staff_modcfg), when one of them follows the whole file, know every value's exact
  place and full name.

Nothing here is a setting's type or meaning: a switch (true, false) is never a secret, and neither is a short number
under a secret's name (tokens: {price: 5}), but one called a password or a seed itself is.

restore() puts the hidden text back in an edited copy: each ******** by its place in the file (its parents' names, its
own, and which one of those it is). One that can't be told apart, or that would show afterwards, refuses the save.

Stdlib only, Python 3.10 or newer.
"""
import os
import re

MASK = "********"
_KEYS = r"(?:api|private|license|auth|access|encryption|signing|server|client|shared|bot)[ _-]?key"
# Names whose children are hidden too, and names that count only on the value itself (a Season Pass is no password).
PARENT = re.compile(r"password|passwd|passphrase|passcode|secret|token|credential|webhook|authorization|" + _KEYS, re.I)
LEAF = re.compile(PARENT.pattern + r"|seed|(?<![a-z])(?:db_?)?(?:pass|pwd|pw)(?![a-z]|[ _-]?through)", re.I)
_CAMEL = re.compile(r"[a-z](?:Pass|Pwd|Pw)(?![a-z])")           # dbPass, but not bypass or compass
VALUE = re.compile(r"//[^\s/@:]*:[^\s/@]+@|//(?:\w+\.)?discord(?:app)?\.com/api/(?:v\d+/)?webhooks/|"
                   r"//hooks\.slack\.com/|^bearer\s+\S|-----BEGIN [A-Z ]*KEY", re.I)
_SWITCH = re.compile(r"(?:true|false|yes|no|on|off|null|~)?", re.I)
_SMALL = re.compile(r"-?\d{1,6}(?:\.\d{1,6})?")
_KEY_LINE = re.compile(r"^(?P<pre>\s*(?:- +){0,4}[\"']?)(?P<key>[^\s\"'=:#;\[\]{}]+(?: +[^\s\"'=:#;\[\]{}]+)*)"
                       r"(?P<sep>[\"']?\s*[=:]\s*)(?P<rest>.*)$")
_DASHES = re.compile(r"\s*(?:-(?:\s+|$)){0,4}")
_SECTION = re.compile(r"\s*\[+\s*([^\[\]]+?)\s*\]+\s*(?:#.*)?$")
_BRACE = re.compile(r"\s*[\"']?([^\s\"'{}=:]+)[\"']?\s*\{\s*$")     # HOCON: secrets {
_MARKS = re.compile(r"(?:[&!]\S*\s+)*")                             # YAML's &name and !!tag before a value
_BLOCK = re.compile(r"[|>][-+0-9]*\s*(?:#.*)?$")
_CLOSED = re.compile(r"\s*[,}\])]*\s*(?:(?:#|//).*)?$")
_MARK_AT = re.compile(r"[\"'=:{}\[\],?&;]")
COMMENT = ("#", ";", "//", "!")


def leaf(name: str) -> bool:
    return LEAF.search(name) is not None or _CAMEL.search(name) is not None


def harmless(value: str) -> bool:
    """A value under a secret's name that says nothing: a switch or a short number."""
    value = value.strip().rstrip(",")
    return _SWITCH.fullmatch(value) is not None or _SMALL.fullmatch(value) is not None


def named(path: str, last: str, value) -> bool:
    """Whether a setting read by a form's parser is a secret by its names. `path` is all of its name, `last` its end."""
    if isinstance(value, bool) or value in ("", None) or value == []:
        return False
    if leaf(last):
        return True
    return PARENT.search(path[:len(path) - len(last)]) is not None and not (
        isinstance(value, int | float) and harmless(str(value)))


def _close(text: str) -> int:
    """The index after the quoted text that `text` starts with, 0 when it doesn't end here."""
    quote, i = text[0], 1
    while i < len(text):
        if text[i] == "\\" and quote == '"':
            i += 2
            continue
        if text[i] == quote:
            if quote == "'" and text[i + 1:i + 2] == "'":
                i += 2
                continue
            return i + 1
        i += 1
    return 0


def _depth(text: str) -> int:
    """How many brackets `text` leaves open (quoted ones don't count)."""
    depth = i = 0
    while i < len(text):
        c = text[i]
        if c in "\"'":
            i += _close(text[i:]) or len(text)
            continue
        depth += (c in "[{") - (c in "]}")
        i += 1
    return depth


class Scanner:
    """Give it a file's lines in order: line() answers which part of each is secret, as (start, end), or None."""

    def __init__(self):
        self.under: list[tuple[int, str]] = []  # the keys this line may stand under: (indent, what is hidden there:
        #                                         "all" of a text block, "kids" of a secret, only its "text" or "")
        self.quote = ""                         # a quoted secret that has not ended yet
        self.depth = 0                          # brackets of a secret list or map still open
        self.more = False                       # the last line ended a secret with a backslash
        self.section = False                    # in a [secrets] section

    def line(self, body: str) -> tuple[int, int] | None:
        said = body.strip()
        start = len(body) - len(body.lstrip())
        whole = (start, len(body.rstrip())) if said else None
        if self.quote:
            if self.quote in body if len(self.quote) == 3 else _close(self.quote + body):
                self.quote = ""
            return whole
        if self.depth:
            self.depth = max(0, self.depth + _depth(body))
            return whole if said.strip("[]{}, ") else None
        if self.more:
            self.more = _odd(said)
            return whole
        if not said:
            return None
        comment = said.startswith(COMMENT)
        while self.under and not comment:
            at, how = self.under[-1]
            if start > at or start == at and how != "all" and said.startswith("- "):
                break
            self.under.pop()
        how = self.under[-1][1] if self.under and start >= self.under[-1][0] else ""
        if how == "all" and start > self.under[-1][0]:
            return whole
        if comment:
            return None
        header = _SECTION.match(body)
        if header and not self.under:
            self.section = PARENT.search(header[1]) is not None
            return None
        found = self._pair(body)
        if found:
            return self._value(body, start, *found)
        brace = _BRACE.match(body)
        if brace and PARENT.search(brace[1]):
            self.under.append((start, "kids"))
            return None
        m = _KEY_LINE.match(body)
        pair = m is not None and (m["rest"] == "" or m["sep"][0] in "\"'" or m["sep"][-1].isspace() or "=" in m["sep"])
        if how == "kids" or self.section and not how:
            if pair and m["rest"]:
                if harmless(re.split(r"\s#", m["rest"])[0]):
                    return None
                return self._value(body, start, m.start("rest"), "=" not in m["sep"], True)
            if pair:
                return None                     # its own children are still under the secret one
        if how == "text" and pair and not m["rest"] and not self.section:
            self.under.append((start, ""))      # a setting of its own in there: nothing below it is hidden
            return None
        if how in ("kids", "text") and not pair:
            at = _DASHES.match(body).end()
            if not said.strip("[]{}(), ") or at >= len(body.rstrip()):
                return None
            return self._value(body, start, at, True, how == "kids")
        if VALUE.search(m["rest"] if pair else body[_DASHES.match(body).end():]) or VALUE.search(body):
            return self._value(body, start, m.start("rest") if pair else _DASHES.match(body).end(), True, False)
        return None

    @staticmethod
    def _pair(body: str) -> tuple[int, bool, bool] | None:
        """(where the value of the line's first secret key starts, whether a : came before it, whether what stands
        below it is hidden by its name)."""
        quote, last = "", 0
        for m in _MARK_AT.finditer(body):
            c, i = m[0], m.start()
            if c in "\"'":
                if not quote and (i == 0 or body[i - 1] in " \t[{,:=("):
                    quote = c
                elif c == quote and not (c == '"' and body[i - 1] == "\\"):
                    quote = ""
                continue
            if quote and c in ":{}[],":         # in a quoted text only an address's ?password= counts
                last = i + 1 if c == "," else last
                continue
            if c in "=:":
                name = body[last:i][-160:].strip(" \t\"'-")
                if leaf(name) and not (quote and last == 0):
                    at = i + 1
                    while at < len(body) and body[at] in " \t":
                        at += 1
                    if quote:
                        return at, False, False
                    return at, c == ":", PARENT.search(name) is not None
            last = i + 1
        return None

    def _value(self, body: str, indent: int, at: int, colon: bool, kids: bool) -> tuple[int, int] | None:
        """The part of the line to hide from `at` on, and what of the next lines belongs to it."""
        end = len(body.rstrip())
        core = body[at:end]
        skip = _MARKS.match(core).end() if colon else 0
        text = core[skip:]
        below = (indent, "kids" if kids or self.under and self.under[-1][1] == "kids" else "text")
        if not text or colon and text[0] == "#" and body[at + skip - 1:at + skip].isspace():
            if colon:
                self.under.append(below)
            return None
        if colon and _BLOCK.match(text):
            self.under.append((indent, "all"))
            return None
        if _SWITCH.fullmatch(re.split(r"\s#", text)[0].rstrip(",} \t")):
            return None
        if text[0] in "\"'":
            closed = _close(text)
            if text.startswith(('"""', "'''")) and text[:3] not in text[3:] and closed < 3:   # TOML's long text
                self.quote = text[:3]
            elif not closed:
                self.quote = text[0]
            elif _CLOSED.match(text[closed:]):
                return (at + skip, at + skip + closed) if closed > 2 else None
            return at, end
        if text[0] in "[{":
            if not re.split(r"\s(?:#|//)", text)[0].strip("[{ \t"):
                self.under.append(below)            # its items or settings are on the lines below
                return None
            self.depth = max(0, _depth(text))
            return (at, end) if text.strip("[]{}, ") else None
        self.more = _odd(text)
        if colon:
            self.under.append(below)                # a plain text may go on, on deeper lines
        return at, end


def _odd(text: str) -> bool:
    return (len(text) - len(text.rstrip("\\"))) % 2 == 1


def _lines(text: str) -> list[tuple[int, str]]:
    """(where each line starts, the line without its line break). Every kind of line break counts, as splitlines()."""
    out, at = [], 0
    for line in text.splitlines(keepends=True):
        out.append((at, line.rstrip("\r\n\v\f\x1c\x1d\x1e\x85\u2028\u2029")))
        at += len(line)
    return out


def hidden(text: str, rows=()) -> dict[int, tuple[int, int]]:
    """{line number: (start, end) in the text} of what is secret. `rows` are the spans the forms' parsers gave."""
    lines, scanner, out = _lines(text), Scanner(), {}
    for n, (at, body) in enumerate(lines):
        found = scanner.line(body)
        if found:
            out[n] = (at + found[0], at + found[1])
    starts = [at for at, _ in lines]
    n = 0
    for start, end in sorted(rows):
        while n + 1 < len(lines) and starts[n + 1] <= start:
            n += 1
        k = n
        while k < len(lines) and starts[k] < end:
            at, body = lines[k]
            a, b = max(at, start), min(at + len(body.rstrip()), end)
            a += _DASHES.match(text[a:b]).end() if k > n or a == at else len(text[a:b]) - len(text[a:b].lstrip())
            if a < b and text[a:b].strip("[]{}, "):
                old = out.get(k, (a, b))
                out[k] = (min(a, old[0]), max(b, old[1]))
            k += 1
    return out


def rows_of(text: str, name: str) -> list[tuple[int, int]]:
    """The spans of the values the forms' parser for this file (by its name) knows as secrets by their names; none
    when there is no such parser or it doesn't follow the file."""
    import staff_modcfg
    fmt = staff_modcfg.FORMATS.get(os.path.splitext(name)[1].lower())
    if not fmt or not (LEAF.search(text) or _CAMEL.search(text)):
        return []
    try:
        rows = staff_modcfg.parse(fmt, text)[0]
    except (staff_modcfg.Bad, RecursionError):
        return []
    return [(r["start"], r["end"]) for r in rows if named(r["key"], staff_modcfg.staff_yaml.last(r["key"]), r["value"])]


def find(text: str, name: str = "") -> dict[int, tuple[int, int]]:
    """hidden() with both readers. `name` is the file's."""
    return hidden(text, rows_of(text, name))


def mask(text: str, spans: dict[int, tuple[int, int]]) -> str:
    out, last = [], 0
    for _, (a, b) in sorted(spans.items()):
        quote = text[a] if text[a] in "\"'" and b - a > 1 and text[b - 1] == text[a] else ""
        out += [text[last:a], quote, MASK, quote]
        last = b
    return "".join([*out, text[last:]])


def _places(text: str) -> list[tuple]:
    """Each line's place in the file: the names it stands under and its own ("" for one with none)."""
    out, under, section = [], [], ""
    for _, body in _lines(text):
        said = body.strip()
        if not said or said.startswith(COMMENT):
            out.append((section, "#"))
            continue
        header = _SECTION.match(body)
        indent = len(body) - len(body.lstrip())
        dashes = _DASHES.match(body)[0]
        while under and (indent < under[-1][0] or indent == under[-1][0] and not
                         (dashes.strip() and not under[-1][1].startswith("-"))):
            under.pop()
        if header and not under:
            section = header[1]
        m = _KEY_LINE.match(body)
        name = ("-" if dashes.strip() else "") + (m["key"] if m else "")
        out.append((section, *(n for _, n in under[-12:]), name))
        under.append((indent, name))
        if dashes.strip() and m:                # what follows in the same item stands under the item, not its key
            under[-1] = (indent, "-")
    return out


class Lost(ValueError):
    """A ******** that can't be put back; the text names the setting."""


def restore(new: str, old: str, spans: dict[int, tuple[int, int]]) -> tuple[str, dict[int, tuple[int, int]]]:
    """`new`, an edited copy of `old` as mask() showed it, with what was hidden put back; and {line number: (where in
    the line, how long)} of it. Lost when a ******** has nothing to go back to, or could be one of several."""
    olds, kept = _lines(old), {}
    for n, place in enumerate(_places(mask(old, spans))):       # as the editor saw it
        a, b = spans.get(n, (0, 0))
        kept.setdefault(place, []).append(old[a:b] if n in spans else None if MASK not in olds[n][1] else MASK)
    lines, places = new.splitlines(keepends=True), _places(new)
    here: dict[tuple, list[int]] = {}
    for n, place in enumerate(places):
        here.setdefault(place, []).append(n)
    done = {}
    for place, at in here.items():
        marked = [n for n in at if MASK in lines[n]]
        if not marked:
            continue
        name = next((p.strip("-") for p in reversed(place) if p.strip("-")), "") or "A line"
        was = kept.get(place, [])
        secrets = [v for v in was if v is not None]
        if not secrets:
            raise Lost(f"{name} says {MASK}, but the file had no hidden value there: type the real value.")
        if len(was) == len(at):
            pairs = [(n, was[i]) for i, n in enumerate(at) if n in marked]
        elif len(marked) == len(secrets):
            pairs = list(zip(marked, secrets, strict=True))
        else:
            raise Lost(f"Some of the hidden values under {name} are gone, and this page can't tell which: type them "
                       "all again.")
        for n, value in pairs:
            if value is None:
                raise Lost(f"{name} says {MASK}, but the file had no hidden value there: type the real value.")
            if value == MASK:
                continue                        # the file says ******** itself
            m = re.search(r"([\"']?)" + re.escape(MASK) + r"\1", lines[n])
            lines[n] = lines[n][:m.start()] + value + lines[n][m.end():]
            done[n] = m.start(), len(value)
    return "".join(lines), done


def unmask(new: str, old: str, name: str = "") -> str:
    """The text to save: `new` with what `old` hid put back, or Lost when some of it would no longer be hidden (its
    key renamed, or moved out of the section that made it a secret)."""
    if MASK not in new:
        return new
    text, done = restore(new, old, find(old, name))
    after, lines = find(text, name), _lines(text)
    for n, (at, size) in done.items():
        a, b = after.get(n, (0, 0))
        if not (a <= lines[n][0] + at and lines[n][0] + at + size <= b):
            key = _KEY_LINE.match(lines[n][1])
            raise Lost(f"{key['key'] if key else f'Line {n + 1}'} holds a hidden value that this change would show: "
                       "keep its name and place, or type the value again.")
    return text
