"""tools/staff_yaml.py: a YAML config file as spans that can be changed one value at a time. The reader is checked
against PyYAML where it is installed (CI has it), on the server's own plugin settings."""
import json

import pytest
import staff_modcfg as m
import staff_yaml
from staff_yaml import Bad

from repo import REPO

DEFAULTS = REPO.root / "package" / "monkey" / "defaults"
PACKED = sorted(p for p in DEFAULTS.rglob("*.yml"))

TEXT = """\
# About the file, not a key.

checkForUpdates: false   # pinned by the release
startHearts: 10
ratio: 0.5
big: 1.0E9
name: Monkey SMP
quoted: "say \\"hi\\""
single: 'it''s on'
odd: yes
nothing:
tilde: ~
hex: 0x1F
when: 2027-01-30
Combat Tag:
  # Seconds a fight keeps you tagged
  Time: 20
  Command List: ['tell', "msg", r]
heart:
  lore:
    - "&7Right-click"
    - 'two'
  perms:
  - weight.900
  - essentials.*
  worlds: []
prices:
  DIAMOND: {min: 100}
pages:
  1:
    slot: 0
steps:
  - name: one
    wait: 5
  - name: two
long: this value goes on
  over two lines
wrapped: "first
  second"
note: |
  # not a comment
  key: not a key

last: 3
"""


def rows(text):
    return {r["key"]: r for r in m.parse("yaml", text)[0]}


def edited(text, **values):
    return m.edit("yaml", text, values)[0]


def lines_changed(old, new):
    return [(a, b) for a, b in zip(old.split("\n"), new.split("\n"), strict=True) if a != b]


def test_it_reads_types_nesting_lists_and_comments():
    r = rows(TEXT)
    assert r["checkForUpdates"]["type"] == "bool" and r["checkForUpdates"]["value"] is False
    assert r["checkForUpdates"]["about"] == "pinned by the release"        # and not the file's own comment
    assert (r["startHearts"]["type"], r["startHearts"]["value"]) == ("int", 10)
    assert (r["ratio"]["value"], r["big"]["value"], r["big"]["type"]) == (0.5, 1e9, "float")
    assert r["name"]["value"] == "Monkey SMP" and r["quoted"]["value"] == 'say "hi"'
    assert r["single"]["value"] == "it's on"
    assert r["odd"]["type"] == "bool" and r["odd"]["value"] is True         # YAML 1.1, as Bukkit reads it
    tag = r['"Combat Tag".Time']
    assert tag["value"] == 20 and tag["label"] == "Combat Tag.Time" and tag["about"].startswith("Seconds a fight")
    assert r['"Combat Tag"."Command List"']["value"] == ["tell", "msg", "r"]
    assert r["heart.lore"]["value"] == ["&7Right-click", "two"] and r["heart.perms"]["value"] == ["weight.900",
                                                                                               "essentials.*"]
    assert r["heart.worlds"]["value"] == [] and r["pages.1.slot"]["value"] == 0
    assert r["steps[0].name"]["value"] == "one" and r["steps[0].wait"]["value"] == 5 and r["last"]["value"] == 3
    # Shown, never changed: what a form can't write back as it was.
    for key in ("nothing", "tilde", "hex", "when", "prices.DIAMOND", "long", "wrapped", "note"):
        assert r[key]["type"] == "fixed", key
    assert "not a key" in r["note"]["value"] and "key" not in r


@pytest.mark.parametrize("key,value,line", [
    ("checkForUpdates", True, "checkForUpdates: true   # pinned by the release"),
    ("startHearts", 12, "startHearts: 12"),
    ("ratio", 2, "ratio: 2.0"),
    ("name", "The Grove", "name: The Grove"),
    ("name", "#1: best", "name: '#1: best'"),
    ("name", "yes", "name: 'yes'"),                 # plain, it would become true
    ("name", "12", "name: '12'"),
    ("name", "2027-01-30", "name: '2027-01-30'"),
    ("name", "it's &a", "name: 'it''s &a'"),
    ("name", "", "name: ''"),
    ("name", "ends ", "name: 'ends '"),
    ("name", "a, [b]", "name: 'a, [b]'"),
    ("quoted", 'C:\\x "y"', 'quoted: "C:\\\\x \\"y\\""'),
    ("single", "don't", "single: 'don''t'"),
    ("odd", False, "odd: false"),
    ('"Combat Tag".Time', 30, "  Time: 30"),
    ('"Combat Tag"."Command List"', ["tell", "r", "tag"], "  Command List: ['tell', r, 'tag']"),
    ("heart.worlds", ["world"], "  worlds: [world]"),
    ("steps[0].wait", 6, "    wait: 6"),
])
def test_an_edit_changes_only_that_value(key, value, line):
    new = m.edit("yaml", TEXT, {key: value})[0]
    assert [b for _, b in lines_changed(TEXT, new)] == [line]
    again = rows(new)
    assert again[key]["value"] == value and {k: v["value"] for k, v in again.items() if k != key} == \
        {k: v["value"] for k, v in rows(TEXT).items() if k != key}


def test_a_block_list_grows_shrinks_and_empties_in_its_own_layout():
    more = m.edit("yaml", TEXT, {"heart.lore": ["&7Right-click", "new", "two"]})[0]
    assert '    - "&7Right-click"\n    - "new"\n    - \'two\'\n  perms:' in more       # kept items keep their quotes
    none = m.edit("yaml", TEXT, {"heart.perms": []})[0]
    assert "  perms: []\n  worlds: []\n" in none and rows(none)["heart.perms"]["value"] == []
    commented = "a:   # why\n  - x\nb: 1\n"
    assert m.edit("yaml", commented, {"a": ["x", "y"]})[0] == "a:   # why\n  - x\n  - y\nb: 1\n"
    assert rows(m.edit("yaml", commented, {"a": []})[0])["b"]["value"] == 1


def test_windows_line_ends_and_a_byte_order_mark_stay():
    text = "\ufeffa: 1\r\nb:\r\n  - x\r\nc: z # hi\r\n"
    assert m.edit("yaml", text, {"a": 2, "b": ["x", "y"], "c": "w"})[0] == \
        "\ufeffa: 2\r\nb:\r\n  - x\r\n  - y\r\nc: w # hi\r\n"


@pytest.mark.parametrize("text", [
    "a: 1\n\tb: 2\n", "a: 1\na: 2\n", "a: &x 1\nb: *x\n", "a: !!str 1\n", "a: 'no end\n", "a: [1, 2\n", "a: b: c\n",
    "just text\n", "a: 1\n   b: 2\n  c: 3\n", "a: 1\n---\nb: 2\n", "? a\n: b\n", "<<: x\n", "a: 1\n- b\n",
    "a: @x\n", "a:\n    b: 1\n  c: 2\n",
])
def test_what_it_does_not_follow_is_refused_whole(text):
    with pytest.raises(Bad):
        staff_yaml.parse(text)


def flat(value, split=(), path=""):
    """PyYAML's answer as {key: value}, named as the form names them; a list of plain values is one value, unless the
    form took it item by item (`split`: the lists with comments among their items)."""
    if isinstance(value, dict) and value:
        out = {}
        for k, v in value.items():
            part = str(k).lower() if isinstance(k, bool) else str(k)
            part = part if m._BARE.fullmatch(part) else json.dumps(part)
            out |= flat(v, split, f"{path}.{part}" if path else part)
        return out
    if isinstance(value, list) and (path in split or any(isinstance(v, list | dict) for v in value)):
        return {k: v for n, item in enumerate(value) for k, v in flat(item, split, f"{path}[{n}]").items()}
    return {path: value}


@pytest.mark.parametrize("path", PACKED, ids=lambda p: p.relative_to(DEFAULTS).as_posix())
def test_the_servers_own_files_read_as_yaml_does_and_one_edit_moves_nothing(path):
    yaml = pytest.importorskip("yaml")
    text = path.read_text(encoding="utf-8")
    r = rows(text)
    split = {k[:-3] for k in r if k.endswith("[0]")}
    truth = flat(yaml.safe_load(text), split) if yaml.safe_load(text) else {}
    for key, row in r.items():
        if row["type"] != "fixed" and not (row["type"] == "float" and isinstance(truth[key], str)):    # 1.0E9
            assert row["value"] == truth[key] and type(row["value"]) is type(truth[key]), key
    fixed = [k for k, v in r.items() if v["type"] == "fixed"]
    assert all(any(t == k or t.startswith((k + ".", k + "[")) for k in r) for t in truth), "a setting was missed"
    assert len(fixed) < len(r) or not r
    for key, row in list(r.items())[::max(1, len(r) // 25)]:
        new = {"bool": lambda v: not v, "int": lambda v: v + 1, "float": lambda v: v + 0.5,
               "text": lambda v: v + "x: #y", "list": lambda v: v + ([v[0]] if v else ["one"])}.get(row["type"])
        if not new or row["type"] == "list" and row["item"] != "text":
            continue
        want = new(row["value"])
        out = yaml.safe_load(m.edit("yaml", text, {key: want})[0])
        got = flat(out, split)
        if isinstance(got[key], str) and row["type"] == "float":
            got[key] = float(got[key])
        assert got[key] == want and {k: v for k, v in got.items() if k != key} == \
            {k: v for k, v in truth.items() if k != key}, key


def test_the_top_of_a_plugin_yml_is_read_without_the_rest():
    text = ("name: LifeStealZ\nversion: '2.21.1'\nmain: x.Y\ndescription: \"Steal hearts\"   # nice\n"
            "api-version: 1.21\ncommands:\n  hearts:\n    description: no\n  weird: [\n")
    top = staff_yaml.top(text)
    assert top["name"] == "LifeStealZ" and top["version"] == "2.21.1" and top["description"] == "Steal hearts"
    assert "commands" not in top


TEXTS = ["plain", "yes", "12", "a: b", "a #b", "- x", "'", '"', "", " pad ", "50%", "&cRed", "é", "null", "1.5e3",
         "a,b", "[x]", "12:30:45", "{n}", "C:\\x", "~", "0x10", "2027-01-30 10:00:00"]


def test_random_files_read_as_pyyaml_reads_them_or_not_at_all():
    """Made-up files of the odd shapes config writers produce. This reader may refuse one PyYAML takes; it may never
    read a value differently, nor take a file that PyYAML refuses."""
    import random
    yaml = pytest.importorskip("yaml")
    rand = random.Random(7)
    words = ["1", "-3", "0.5", "true", "No", "off", "text", "two words", "'q: #'", '"a\\tb"', "[1, 2]", "[a, 'b, c']",
             "{a: 1}", "[]", "~", "", "x # said", "a#b", "http://x.y/z", "a:b", "- x", "*", "&c", "'open", "0x1F",
             "12:30", "|", ">-", "[a, [b]]", "[a,", "[a,, b]", "['a' b]", "[a, b, ]", "[ 'a', b ]",
             "{a: b, 'c': [1]}", "%x%", "1_000", "2027-01-30", "a,b", "null", "-", "?", "'it''s'"]
    taken = 0
    for _ in range(20000):
        lines, depth = [], 0
        for _ in range(rand.randint(1, 7)):
            depth = max(0, min(3, depth + rand.choice([-1, -1, 0, 0, 0, 1])))
            pad = "  " * depth
            lines.append(rand.choice([f"{pad}k{rand.randint(0, 9)}: {rand.choice(words)}"] * 5 + [
                f"{pad}k{rand.randint(0, 9)}:"] * 3 + [f"{pad}- {rand.choice(words)}"] * 3 + [
                f"{pad}- k: {rand.choice(words)}", f"{pad}# note", "", f"{pad}{rand.choice(words)}"]))
        text = "\n".join(lines) + "\n"
        try:
            r = rows(text)
        except Bad:
            continue
        try:
            truth = yaml.safe_load(text)
        except yaml.YAMLError as e:
            raise AssertionError(f"PyYAML refuses what this took:\n{text}") from e
        taken += 1
        got = flat(truth, {k[:-3] for k in r if k.endswith("[0]")}) if truth else {}
        for key, row in r.items():
            if row["type"] != "fixed":
                assert got.get(key) == row["value"] and type(got[key]) is type(row["value"]), (key, text)
        assert all(any(t == k or t.startswith((k + ".", k + "[")) for k in r) for t in got), text
        change = [k for k, v in r.items() if v["type"] != "fixed"]
        if change:                      # and one change to it is that change, to PyYAML too
            key = rand.choice(change)
            old, kind = r[key]["value"], r[key]["type"]
            if kind == "list":
                fresh = rand.choice([[], ["new: #1"], [*old, "w"]]) if r[key]["item"] == "text" else old[1:]
            else:
                fresh = {"bool": True, "int": 77, "float": 7.25, "text": rand.choice(TEXTS)}[kind]
            new = m.edit("yaml", text, {key: fresh})[0]
            after = flat(yaml.safe_load(new), {k[:-3] for k in r if k.endswith("[0]")})
            assert after == {**got, key: fresh}, (key, fresh, text, new)
    assert taken > 4000


def test_a_quoted_key_in_a_one_line_list_is_a_map_not_two_items():
    rows = {r["path"][0]: r for r in staff_yaml.parse("a: ['a':b]\nb: ['a', c]\n")}
    assert rows["a"]["type"] == "fixed" and rows["b"]["value"] == ["a", "c"]
