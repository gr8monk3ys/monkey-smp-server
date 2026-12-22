"""YAML config files (Paper's, and every plugin's) for the staff page's settings forms: where each value stands in the
file, so tools/staff_modcfg.py can change one and leave every other byte alone.

It reads the YAML that config files are written in: nested keys, lists, plain and quoted text, comments, CRLF. A
value is one of a form's types (bool, int, float, text, or a list of one of those) or "fixed": shown, never changed,
because this can't promise to write it back as it was (empty, null, a date, a hex number, a {map} on one line, text
over several lines). What it does not follow (tabs, anchors, tags, two documents, the same key twice) refuses the
whole file with Bad, and the page then offers the Files tab. Words are typed as YAML 1.1 types them, as Bukkit's own
reader does: yes and on are true.

Stdlib only (the server has no PyYAML), Python 3.10 or newer. tests/test_staff_yaml.py checks it against PyYAML.
"""
import json
import re

BARE = re.compile(r"[A-Za-z0-9_-]+")
_BOOL = re.compile(r"(?:(true|yes|on)|false|no|off)", re.I)
_BOOL_CASE = re.compile(r"[a-z]+|[A-Z][a-z]*|[A-Z]+")
_INT = re.compile(r"-?(?:0|[1-9]\d*)")
_FLOAT = re.compile(r"-?(?:0|[1-9]\d*)(?:\.\d*(?:[eE][-+]?\d+)?|[eE][-+]?\d+)")
# What YAML 1.1 reads as something other than text, in a way this page won't write: null, a signed, hex, octal,
# grouped or sexagesimal number, infinity, a date, a merge key.
_ODD = re.compile(r"|~|null|Null|NULL|=|<<|[-+]?\.(?:inf|Inf|INF)|\.(?:nan|NaN|NAN)|[-+]?(?:0x[0-9a-fA-F_]+|0b[01_]+)|"
                  r"[-+]?\.?\d[\d_]*(?:\.[\d_]*)?(?:[eE][-+]?\d+)?|[-+]?\d[\d_]*(?::[0-5]?\d)+(?:\.[\d_]*)?|"
                  r"\d{4}-\d\d?-\d\d?(?:[Tt\s].*)?")
# Text that is safe with no quotes round it, wherever it stands.
_PLAIN = re.compile(r"[A-Za-z0-9_./][A-Za-z0-9_ ./+%-]*")
_NOT_PLAIN = tuple("&*!|>%@`?,[]{}#\"'")       # no plain word starts with one of these
_ESCAPES = {"0": "\0", "a": "\a", "b": "\b", "t": "\t", "\t": "\t", "n": "\n", "v": "\v", "f": "\f", "r": "\r",
            "e": "\x1b", " ": " ", '"': '"', "/": "/", "\\": "\\", "N": "\x85", "_": "\xa0", "L": "\u2028",
            "P": "\u2029"}


class Bad(ValueError):
    """A part of the file this reader doesn't follow."""


def scalar(word: str):
    """(kind, value) of a plain word."""
    m = _BOOL.fullmatch(word)
    if m and _BOOL_CASE.fullmatch(word):
        return "bool", m[1] is not None
    if _INT.fullmatch(word):
        return "int", int(word)
    if _FLOAT.fullmatch(word):
        return "float", float(word)
    return ("fixed" if _ODD.fullmatch(word) else "text"), word


def quoted(text: str, i: int) -> tuple[str, int, bool]:
    """The quoted text at i: (value, the index after its closing quote, whether it runs over several lines)."""
    quote, out, j, lines = text[i], [], i + 1, False
    while j < len(text):
        c = text[j]
        if c == quote:
            if quote == "'" and text[j + 1:j + 2] == "'":
                out.append("'")
                j += 2
                continue
            return "".join(out), j + 1, lines
        if c == "\n":
            lines = True
        elif c == "\\" and quote == '"':
            nxt = text[j + 1:j + 2]
            size = {"x": 2, "u": 4, "U": 8}.get(nxt)
            if size:
                digits = text[j + 2:j + 2 + size]
                if not re.fullmatch(f"[0-9A-Fa-f]{{{size}}}", digits) or int(digits, 16) > 0x10FFFF:
                    raise Bad("an unknown escape")
                out.append(chr(int(digits, 16)))
                j += 2 + size
                continue
            if nxt in ("\n", "\r"):
                lines = True
            elif nxt not in _ESCAPES:
                raise Bad("an unknown escape")
            else:
                out.append(_ESCAPES[nxt])
            j += 2
            continue
        out.append(c)
        j += 1
    raise Bad("a quote with no end")


class _Line:
    """One line: where it starts, where its content starts and ends (no line break), and its indent."""
    __slots__ = ("start", "at", "end", "indent", "kind")

    def __init__(self, start: int, at: int, end: int, kind: str):
        self.start, self.at, self.end, self.kind = start, at, end, kind
        self.indent = at - start


class _Reader:
    def __init__(self, text: str):
        self.t = text
        self.rows: list[dict] = []
        self.lines: list[_Line] = []
        start = 1 if text.startswith("\ufeff") else 0
        for m in re.finditer(r"[^\n]*\n|[^\n]+", text[start:]):
            line = m[0].rstrip("\n")
            line = line[:-1] if line.endswith("\r") else line
            body = line.lstrip(" ")
            at = start + m.start()
            kind = "blank" if not body.strip() else "comment" if body[0] == "#" else "content"
            self.lines.append(_Line(at, at + len(line) - len(body), at + len(line), kind))

    # ------------------------------------------------ going down the lines

    def next(self, n: int) -> tuple[int, list[str]]:
        """The next line with something on it, from n on, and the comments right above it (a blank line ends them)."""
        said: list[str] = []
        while n < len(self.lines) and self.lines[n].kind != "content":
            line = self.lines[n]
            if line.kind == "blank":
                said = []
            else:
                said.append(self.t[line.at + 1:line.end])
            n += 1
        if n < len(self.lines) and self.t[self.lines[n].at] == "\t":
            raise Bad("a tab where YAML wants spaces")
        return n, said

    def above(self, n: int) -> list[str]:
        """The comments right above line n, for the first setting of a map: its key's line came just before them."""
        first = n
        while first and self.lines[first - 1].kind == "comment":
            first -= 1
        return [self.t[line.at + 1:line.end] for line in self.lines[first:n]]

    def read(self) -> list[dict]:
        n, _ = self.next(0)
        if n < len(self.lines) and re.fullmatch(r"---\s*(?:#.*)?", self.body(n)):
            n, _ = self.next(n + 1)
        if n < len(self.lines):
            n = self.node(n, [])
            if self.next(n)[0] < len(self.lines):
                raise Bad("a line that doesn't belong to anything above it")
        return self.rows

    def body(self, n: int) -> str:
        return self.t[self.lines[n].at:self.lines[n].end]

    def dash(self, n: int) -> bool:
        return re.match(r"-(?:\s|$)", self.body(n)) is not None

    def node(self, n: int, path: list[str]) -> int:
        """The map or list whose first line is n: the line after it."""
        return (self.list if self.dash(n) else self.map)(n, self.lines[n].indent, path)

    # ------------------------------------------------ maps

    def key(self, at: int, end: int) -> tuple[str, int] | None:
        """(the key at `at`, the index after its colon), None when that is not "key:"."""
        t = self.t
        if t[at] in "\"'":
            name, i, lines = quoted(t, at)
            while i < end and t[i] in " \t":
                i += 1
            if lines or t[i:i + 1] != ":" or i >= end:
                return None
        else:
            m = re.search(r":(?=[ \t]|$)", t[at:end])
            name = t[at:at + m.start()].rstrip() if m else ""
            if not m or re.search(r"\s#", name) or t[at] in "[{":
                return None
            i = at + m.start()
            if not name or name.startswith(_NOT_PLAIN) or name == "<<":
                raise Bad("a key this page doesn't follow")
        return (name, i + 1) if i + 1 >= end or t[i + 1] in " \t" else None

    def map(self, n: int, indent: int, path: list[str]) -> int:
        seen, about = set(), self.above(n)
        while n < len(self.lines) and self.lines[n].indent >= indent:
            line = self.lines[n]
            if line.indent > indent or self.dash(n):
                raise Bad("a line indented differently from the ones above it")
            found = self.key(line.at, line.end)
            if not found:
                raise Bad("a line that is not a setting")
            name, after = found
            if name in seen:
                raise Bad("the same setting twice")
            seen.add(name)
            n = self.value(n, after, indent, [*path, name], about)
            n, about = self.next(n)
        return n

    def value(self, n: int, after: int, indent: int, path: list[str], about: list[str]) -> int:
        """The value after a key's colon (at `after`, on line n), added to the rows. Returns the line after it."""
        line, at = self.lines[n], after
        while at < line.end and self.t[at] in " \t":
            at += 1
        if at < line.end and self.t[at] != "#":
            return self.inline(n, at, indent, path, about)
        nxt, _ = self.next(n + 1)
        if nxt < len(self.lines):
            below = self.lines[nxt]
            if below.indent > indent or below.indent == indent and self.dash(nxt):
                if self.dash(nxt):
                    done = self.plain_list(n, nxt, after, path, [*about, self.t[at + 1:line.end]])
                    if done:
                        return done
                return self.node(nxt, path)
        self.row(path, "fixed", "(empty)", after, after, [*about, self.t[at + 1:line.end]])
        return n + 1

    def row(self, path: list[str], kind: str, value, start: int, end: int, about: list[str], **extra) -> None:
        self.rows.append({"path": path, "type": kind, "value": value, "start": start, "end": end, "about": about,
                          **extra})

    def line_of(self, at: int, n: int) -> int:
        while n + 1 < len(self.lines) and self.lines[n + 1].start <= at:
            n += 1
        return n

    def rest(self, i: int, n: int) -> str:
        """The comment after a value that ends at i on line n; Bad when anything else is there."""
        said = self.t[i:self.lines[n].end]
        if said.strip() and not re.match(r"[ \t]+#", said):
            raise Bad("text after a value")
        return said.strip()[1:]

    def inline(self, n: int, at: int, indent: int, path: list[str], about: list[str]) -> int:
        """A value that starts on its key's own line (or its dash's)."""
        t, line, c = self.t, self.lines[n], self.t[at]
        if c in "|>":
            if not re.match(r"[|>][-+0-9]*\s*(?:#.*)?$", t[at:line.end]):
                raise Bad("a text block this page doesn't follow")
            last = m = n
            while m + 1 < len(self.lines) and (self.lines[m + 1].kind == "blank" or
                                               self.lines[m + 1].indent > indent):
                m += 1
                last = last if self.lines[m].kind == "blank" else m
            self.row(path, "fixed", t[at:self.lines[last].end], at, self.lines[last].end, about)
            return last + 1
        if c in "\"'":
            value, end, lines = quoted(t, at)
            last = self.line_of(end - 1, n)
            said = self.rest(end, last)
            self.row(path, "fixed" if lines else "text", " ".join(value.split()) if lines else value, at, end,
                     [*about, said], quote=c)
            return self.no_more(last + 1, indent)
        if c in "[{":
            kind, value, end, extra = self.flow(at)
            last = self.line_of(end - 1, n)
            self.row(path, kind, value, at, end, [*about, self.rest(end, last)], **extra)
            return self.no_more(last + 1, indent)
        end, said = self.plain(at, line.end)
        if n + 1 < len(self.lines) and not said:            # a plain value may go on, on deeper lines
            m, last = n + 1, end
            while m < len(self.lines) and self.lines[m].kind == "content" and self.lines[m].indent > indent \
                    and not said:
                last, said = self.plain(self.lines[m].at, self.lines[m].end, first=False)
                m += 1
            if m > n + 1:
                self.row(path, "fixed", " ".join(t[at:last].split()), at, last, [*about, said])
                return self.no_more(m, indent)
        kind, value = scalar(t[at:end])
        self.row(path, kind, value, at, end, [*about, said])
        return self.no_more(n + 1, indent)

    def no_more(self, n: int, indent: int) -> int:
        """The line after a whole value: nothing deeper may follow it."""
        nxt, _ = self.next(n)
        if nxt < len(self.lines) and self.lines[nxt].indent > indent:
            raise Bad("a line indented under a value")
        return n

    def plain(self, at: int, end: int, first: bool = True) -> tuple[int, str]:
        """(where the plain text at `at` ends, the comment after it)."""
        body = self.t[at:end]
        m = re.search(r"(?<=[ \t])#", body)
        word = (body[:m.start()] if m else body).rstrip()
        if first and (word.startswith(_NOT_PLAIN) or re.match(r"[-?:](?:\s|$)", word)):
            raise Bad("a value this page doesn't follow")
        if re.search(r":(?:\s|$)", word):
            raise Bad("a second : on one line")
        return at + len(word), (body[m.end():] if m else "")

    # ------------------------------------------------ lists

    def item_at(self, n: int) -> int:
        """Where the content after line n's dash starts (its end when there is none)."""
        line = self.lines[n]
        at = line.at + 1
        while at < line.end and self.t[at] in " \t":
            at += 1
        return at

    def plain_list(self, n: int, first: int, after: int, path: list[str], about: list[str]) -> int | None:
        """A list of one kind of plain values, one to a line with no comments among them, as one setting. None when
        it is anything else (list() then takes it item by item)."""
        indent, items, raws, kinds, m, last = self.lines[first].indent, [], [], set(), first, first
        if first != n + 1:
            return None
        while m < len(self.lines) and self.lines[m].kind == "content" and self.lines[m].indent == indent \
                and self.dash(m):
            line, at = self.lines[m], self.item_at(m)
            if at >= line.end or self.t[at] in "[{|>#" or self.key(at, line.end):
                return None
            if self.t[at] in "\"'":
                value, end, lines = quoted(self.t, at)
                kind = "text"
                if lines:
                    return None
            else:
                end, _ = self.plain(at, line.end)
                kind, value = scalar(self.t[at:end])
            if end != line.end and self.t[end:line.end].strip() or kind == "fixed":
                return None
            items.append(value)
            raws.append(self.t[at:end])
            kinds.add(kind)
            last, m = m, m + 1
        nxt, _ = self.next(m)
        if nxt < len(self.lines) and (self.lines[nxt].indent > indent or
                                      self.lines[nxt].indent == indent and self.dash(nxt)) or len(kinds) != 1:
            return None
        head = self.t[after:self.lines[n].end]
        gap = self.t[self.lines[first].at + 1:self.item_at(first)]
        layout = {"block": True, "head": head, "dash": " " * indent + "-" + gap, "raw": list(zip(items, raws,
                                                                                              strict=True)),
                  "nl": "\r\n" if self.t[self.lines[n].end:self.lines[n].end + 1] == "\r" else "\n"}
        self.row(path, "list", items, after, self.lines[last].end, about, item=kinds.pop(),
                 quote=raws[0][0] if raws[0][0] in "\"'" else None, layout=layout, empty=False)
        return last + 1

    def list(self, n: int, indent: int, path: list[str]) -> int:
        count = 0
        while n < len(self.lines) and self.lines[n].indent >= indent:
            line = self.lines[n]
            if line.indent > indent:
                raise Bad("a line indented differently from the ones above it")
            if not self.dash(n):
                break                       # a list at its key's own indent ends at the next key
            here = [*path[:-1], (path[-1] if path else "") + f"[{count}]"]
            count += 1
            at = self.item_at(n)
            if at >= line.end or self.t[at] == "#":
                nxt, _ = self.next(n + 1)
                if nxt < len(self.lines) and self.lines[nxt].indent > indent:
                    n = self.node(nxt, here)
                else:
                    self.row(here, "fixed", "(empty)", line.at + 1, line.at + 1, [])
                    n += 1
            elif self.t[at] not in "[{" and self.key(at, line.end) or re.match(r"-\s", self.t[at:line.end]):
                # A map or list that starts on the dash's line: as if the dash were part of the indent.
                self.lines[n] = _Line(line.start, at, line.end, "content")
                n = self.node(n, here)
            else:
                n = self.inline(n, at, indent, here, [])
            n, _ = self.next(n)
        return n

    def flow(self, at: int):
        """(kind, value, end, extra) of the [list] or {map} at `at`: a list of one kind of plain values on one line,
        else fixed."""
        t, i, depth, simple = self.t, at, 0, self.t[at] == "["
        items, raws, kinds, word = [], [], set(), None     # word: where the plain item now being read starts
        ready = True                                        # whether an item may start here (a comma came before)

        def close(j: int) -> None:
            nonlocal word, simple
            if word is None:
                return
            raw = t[word:j].rstrip()
            kind, value = scalar(raw)
            if kind == "fixed" or re.search(r":(?:\s|$)", raw) or raw.startswith(_NOT_PLAIN):
                simple = False
            items.append(value)
            raws.append(raw)
            kinds.add(kind)
            word = None

        while i < len(t):
            c = t[i]
            if depth == 1 and word is None and not ready and c not in " \t\r\n,]}:":
                raise Bad("list items need commas between them")
            if c in "\"'" and word is None:
                value, end, lines = quoted(t, i)
                simple = simple and not lines and depth == 1 and t[end:end + 1] != ":"      # ['a':b] holds a map
                items.append(value)
                raws.append(t[i:end])
                kinds.add("text")
                ready, i = False, end
                continue
            if c == "#" and t[i - 1] in " \t\n":
                raise Bad("a comment inside a list")
            if c in "[{":
                close(i)
                depth += 1
                ready, simple = True, simple and depth == 1
            elif c in "]}":
                close(i)
                depth -= 1
                if depth == 0:
                    i += 1
                    break
                ready = False
            elif c == ",":
                close(i)
                if ready and depth == 1:
                    raise Bad("a list with nothing between two commas")
                ready = True
            elif c == ":":              # a {map}'s: its value may start here
                ready = ready or word is None
            elif c == "\n":
                simple = False
            elif c not in " \t\r" and word is None:
                ready, word = False, i
            i += 1
        else:
            raise Bad("a list with no end")
        if not simple or len(kinds) > 1:
            return "fixed", " ".join(t[at:i].split()), i, {}
        return "list", items, i, {
            "item": kinds.pop() if kinds else "text", "empty": not items,
            "quote": raws[0][0] if raws and raws[0][0] in "\"'" else None,
            "layout": {"block": False, "pad": t[at + 1:at + 2] == " " and bool(items),
                       "raw": list(zip(items, raws, strict=True))}}


def parse(text: str) -> list[dict]:
    """The file's settings in order: {"path": [names], "type", "value", "start", "end", "about": [comments], ...}."""
    return _Reader(text).read()


def dotted(path: list[str]) -> str:
    """A setting's name as one text: a.b, with quotes round a part that has other characters in it."""
    out = []
    for part in path:
        m = re.fullmatch(r"(.*?)((?:\[\d+\])*)", part, re.S)
        out.append((m[1] if not m[1] or BARE.fullmatch(m[1]) else json.dumps(m[1])) + m[2])
    return ".".join(out)


def last(key: str) -> str:
    """The last part of a setting's dotted() name."""
    return re.search(r'("(?:[^"\\]|\\.)*"|[^."]*)$', key)[1]


def top(text: str) -> dict[str, str]:
    """The plain values at the left edge of a plugin.yml (name, version, description, main), as text. It never fails:
    a jar's own file may hold anything further down."""
    found = {}
    for m in re.finditer(r"^([A-Za-z][A-Za-z-]*):[ \t]+(\S[^\n]*)$", text.replace("\r\n", "\n"), re.M):
        said = m[2]
        try:
            if said[0] in "\"'":
                value, _, lines = quoted(said, 0)
                if lines:
                    continue
            elif said[0] in "|>[{&*!#":
                continue
            else:
                value = re.split(r"\s#", said)[0].strip()
        except Bad:
            continue
        found.setdefault(m[1], value)
    return found


def write_text(value: str, quote: str | None) -> str:
    """The text as YAML, in the quotes it had; one with none gets them only when it needs them."""
    if quote is None and _PLAIN.fullmatch(value) and value == value.rstrip() and scalar(value)[0] == "text":
        return value
    if quote == '"':
        return json.dumps(value, ensure_ascii=False)
    return "'" + value.replace("'", "''") + "'"


def write_list(row: dict, value: list, one) -> str:
    """The list as it was laid out; an item it had already keeps its own spelling. `one` writes a new item."""
    layout = row["layout"]
    raw = list(layout["raw"])
    items = []
    for v in value:
        at = next((n for n, (old, _) in enumerate(raw) if old == v and type(old) is type(v)), None)
        items.append(one(v) if at is None else raw.pop(at)[1])
    if layout["block"]:
        if not items:
            return " []" + layout["head"]
        return layout["head"] + "".join(f"{layout['nl']}{layout['dash']}{item}" for item in items)
    if not items:
        return "[]"
    return "[ " + ", ".join(items) + " ]" if layout["pad"] else "[" + ", ".join(items) + "]"
