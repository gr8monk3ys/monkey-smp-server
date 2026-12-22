"""What the staff page hides in a settings file, and how it is put back on a save (tools/staff_secrets.py). Every
secret in the samples says REAL, and nothing else does."""
import random
import time

import pytest
import staff_secrets as ss

# (file name, text): how plugins and mods really write their secrets, and the ways a value can go over several lines.
HIDDEN = [
    ("a.yml", "mysql:\n  host: db\n  password: REAL\n  port: 3306\n"),
    ("a.yml", "mysql:\r\n  password: 'REAL'\r\n  port: 1\r\n"),
    ("a.yml", "tokens:\n  discord: REAL\n  web: REAL2\nx: 1\n"),
    ("a.yml", "tokens:\n- REAL\n- 'REAL2'\nx: 1\n"),
    ("a.yml", "tokens:\n# a note\n  - REAL\nx: 1\n"),
    ("a.yml", "tokens: [REAL1,\n  REAL2]\nx: 1\n"),
    ("a.yml", "tokens:\n  - |\n    REAL\n  - b: REAL\nx: 1\n"),
    ("a.yml", "databases:\n  - {host: a, user: smp, password: REAL}\n"),
    ("a.yml", "mysql: {host: a,\n  user: smp, password: REAL}\nx: 1\n"),
    ("a.yml", "url: jdbc:mysql://localhost/db?user=a&password=REAL\n"),
    ("a.yml", "url: 'jdbc:mysql://localhost/db?user=a&password=REAL'\n"),
    ("a.yml", "url: mysql://smp:REAL@localhost/db\n"),
    ("a.yml", "alerts:\n  - https://discord.com/api/webhooks/1/REAL\n"),
    ("a.yml", "mysqlPass: REAL\ndbPwd: REAL\nuserPass: REAL\npw: REAL\npasscode: REAL\nbotKey: REAL\n"
              "signing-key: REAL\nserver-key: REAL\nauthorization: Bearer REAL\nheader: Bearer REAL\n"),
    ("a.yml", 'password: "a\\"REAL"\n'),
    ("a.yml", "password: 'a''REAL'\n"),
    ("a.yml", 'api-key: "-----BEGIN KEY-----\\n\\\n  REAL\\n\\\n  REAL"\nx: 1\n'),
    ("a.yml", "password:\n  REAL\nx: 1\n"),
    ("a.yml", "password: REAL and\n  REAL2\nx: 1\n"),
    ("a.yml", "password: &x |\n  REAL\nx: 1\n"),
    ("a.yml", "password: !!binary |\n  REAL\nx: 1\n"),
    ("a.yml", "credentials:\n  key: |\n    REAL\n\n    REAL\n  on: true\nx: 1\n"),
    ("a.yml", "private-key: |\n  REAL  \n  REAL\na: 1\n"),
    ("a.yml", '"my password": "REAL" # said\n'),
    ("a.toml", 'accounts = [\n  { user = "a", password = "REAL" },\n]\nx = 1\n'),
    ("a.toml", '[tokens]\ndiscord = "REAL"\n[other]\nx = 1\n'),
    ("a.toml", 'password = """\nREAL\nREAL"""\nx = 1\n'),
    ("a.toml", "password = '''\nREAL's\nREAL'''\nx = 1\n"),
    ("a.json", '{\n  "secrets": {\n    "a": "REAL",\n    "b": ["REAL"]\n  },\n  "x": 1\n}\n'),
    ("a.json", '{"user":"a","password":"REAL","x":1}\n'),
    ("a.json5", "{\n  token: 'REAL', // said\n  x: 1,\n}\n"),
    ("a.conf", 'secrets {\n  a = "REAL"\n  b = REAL\n}\nx = 1\n'),
    ("a.conf", 'database {\n  password = "REAL"\n}\n'),
    ("a.properties", "password=REAL\\\n  REAL\nx=1\n"),
    ("a.properties", "db.password = REAL # REAL\nx=1\n"),
    ("server.properties", "level-seed=REAL\nrcon.password=REAL\nx=1\n"),
    ("a.txt", "token: 'REAL\n"),
]
SHOWN = [
    ("a.yml", "deluxetags:\n  s1_pass:\n    tag: '&6[S1]'\n    lore:\n      - 'Season pass'\n    order: 1\n"),
    ("a.yml", "tokens:\n  max: 5\n  price: 5.5\n  enabled: true\nbypass: x\ncompass: y\npass-through: z\n"),
    ("a.yml", "webhook:\n  enabled: false\n"),
    ("a.yml", "password: ''\nuse-token: true\n# password: set below\n"),
    ("a.yml", "url: https://example.com/a?b=c\nkeys: 5\nmonkey: x\n"),
    ("a.toml", "[limits]\nmax = 5\n"),
]


def masked(text, name):
    return ss.mask(text, ss.find(text, name))


@pytest.mark.parametrize(("name", "text"), HIDDEN)
def test_no_secret_shows_and_an_unchanged_save_changes_nothing(name, text):
    shown = masked(text, name)
    assert "REAL" not in shown and ss.MASK in shown
    assert shown.count("\n") == text.count("\n") and ("\nx" in shown) == ("\nx" in text)
    assert ss.unmask(shown, text, name) == text
    # Something else changed, above and below: the secrets go back where they were.
    if name.endswith((".yml", ".properties")):
        assert ss.unmask("new: 1\n" + shown + "more: 2\n", text, name) == "new: 1\n" + text + "more: 2\n"


@pytest.mark.parametrize(("name", "text"), SHOWN)
def test_what_is_no_secret_stays_readable(name, text):
    assert masked(text, name) == text


def test_a_file_renamed_to_another_kind_is_masked_too():
    for _, text in HIDDEN:
        assert "REAL" not in masked(text, "") and "REAL" not in masked(text, "a.txt"), text


@pytest.mark.parametrize(("old", "before", "after"), [
    ("tokens:\n  discord: REAL\nx: 1\n", "tokens:", "zzz:"),            # the parent that made it a secret, renamed
    ("tokens:\n  - REAL\nx: 1\n", "tokens:", "zzz:"),
    ("mysql:\n  password: REAL\n", "password:", "host:"),
    ("credentials:\n  key: |\n    REAL\n", "credentials:", "x:"),
])
def test_a_secret_can_not_be_brought_out_by_renaming_what_hides_it(old, before, after):
    with pytest.raises(ss.Lost):
        ss.unmask(masked(old, "a.yml").replace(before, after), old, "a.yml")


def test_a_secret_can_not_be_brought_out_by_moving_its_mask():
    old = "tokens:\n  discord: REAL\nnote: hello\n"
    for new in ("tokens:\nnote: ********\n", "tokens:\n  discord: ********\nnote: ********\n",
                "# tokens:\n  discord: ********\nnote: hello\n",
                "tokens:\n  enabled: ********\n"):
        with pytest.raises(ss.Lost):
            ss.unmask(new, old, "a.yml")


def test_each_password_goes_back_to_its_own_section():
    old = "mysql:\n  password: OLD-A\nredis:\n  password: KEEP-B\n"
    shown = masked(old, "a.yml")
    assert ss.unmask(shown.replace("********", "NEW-A", 1), old, "a.yml") == old.replace("OLD-A", "NEW-A")
    assert ss.unmask("redis:\n  password: ********\n", old, "a.yml") == "redis:\n  password: KEEP-B\n"
    assert ss.unmask("redis:\n  password: ********\nmysql:\n  password: ********\n", old, "a.yml") == \
        "redis:\n  password: KEEP-B\nmysql:\n  password: OLD-A\n"


def test_one_line_of_a_hidden_list_can_be_replaced_but_not_guessed():
    old = "tokens:\n  - A\n  - B\n  - C\n"
    new = "tokens:\n  - ********\n  - NEW\n  - ********\n"
    assert ss.unmask(new, old, "a.yml") == "tokens:\n  - A\n  - NEW\n  - C\n"
    with pytest.raises(ss.Lost, match="type them all again"):
        ss.unmask("tokens:\n  - ********\n  - ********\n", old, "a.yml")
    assert ss.unmask("tokens: []\n", old, "a.yml") == "tokens: []\n"


def test_a_file_that_says_asterisks_itself_keeps_them():
    old = "note: '********'\npassword: REAL\n"
    shown = masked(old, "a.yml")
    assert ss.unmask(shown, old, "a.yml") == old


def _some_yaml(rng, depth=0, indent=0):
    """A YAML map with secrets (REAL) and other values (plain), nested, commented and written in many ways."""
    out, pad = [], " " * indent
    for n in range(rng.randint(1, 4)):
        secret = rng.random() < 0.4
        key = (rng.choice(["password", "api-key", "bot token", "dbPass", "webhook"]) if secret else
               rng.choice(["host", "name", "limits", "message", "url"])) + f"-{n}" * (not secret) + f"{n}" * secret
        key = "dbPass" if "dbPass" in key else key
        if any(line.startswith(f"{pad}{key}:") for line in out):
            continue
        said = "REAL" if secret else "plain"
        style = rng.randint(0, 9)
        if style == 0:
            out.append(f"{pad}# {rng.choice(['a note', 'say: this', '- x'])}")
        if style == 1 and depth < 3 and key != "dbPass":        # a section called pass may be a season pass
            inner = _some_yaml(rng, depth + 1, indent + 2)
            out += [f"{pad}{key}:", *(line.replace("plain", said) for line in inner)]
        elif style == 2:
            out += [f"{pad}{key}:", *(f"{pad}  - {said}{i}" for i in range(rng.randint(1, 3)))]
        elif style == 3:
            out += [f"{pad}{key}: {rng.choice('|>')}", f"{pad}  {said} one", "", f"{pad}   {said} two "]
        elif style == 4:
            out.append(f"{pad}{key}: [{said}, '{said}, b']")
        elif style == 5:
            out += [f"{pad}{key}: \"{said}", f"{pad}  {said}\""]
        elif style == 6:
            out.append(f"{pad}{key}: '{said} # it''s {said}' # note")
        else:
            out.append(f"{pad}{key}: {said}{rng.choice(['', ' ', ' # note'])}")
    return out


def test_many_made_up_files_hide_every_secret_and_come_back_whole():
    for seed in range(3000):
        rng = random.Random(seed)
        text = "\n".join(_some_yaml(rng)) + rng.choice(["\n", ""])
        text = text.replace("\n", "\r\n") if seed % 5 == 0 else text
        for name in ("a.yml", ""):
            shown = masked(text, name)
            assert "REAL" not in shown, (seed, name, text)
            assert ss.unmask(shown, text, name) == text, (seed, name, text)


def test_no_edit_of_a_masked_file_brings_a_secret_out():
    """Lines taken away, doubled, moved, renamed or indented differently: the save is refused, or hides it still."""
    saved = 0
    for seed in range(4000):
        rng = random.Random(seed)
        text = "\n".join(_some_yaml(rng)) + "\n"
        lines = masked(text, "a.yml").splitlines(keepends=True)
        for _ in range(rng.randint(1, 3)):
            n = rng.randrange(len(lines))
            what = rng.randint(0, 5)
            if what == 0:
                lines.insert(rng.randrange(len(lines)), lines.pop(n))
            elif what == 1:
                lines.insert(n, lines[n])
            elif what == 2 and len(lines) > 1:
                lines.pop(n)
            elif what == 3:
                lines[n] = rng.choice(["  ", "# ", "- "]) + lines[n]
            elif what == 4:
                key = rng.choice(["password", "api-key", "webhook", "bot token", "dbPass"])
                lines[n] = lines[n].replace(key, "name")
            else:
                lines[n] = lines[n].lstrip()
        try:
            new = ss.unmask("".join(lines), text, "a.yml")
        except ss.Lost:
            continue
        saved += 1
        for name in ("a.yml", ""):
            assert "REAL" not in masked(new, name), (seed, name, text, "".join(lines), new)
    assert saved > 1000


@pytest.mark.parametrize("line", ["# abc\n", "token: [\n", "a: 1\n", "  - x: 'y\n", "token: \"\n", "- - - - - -\n",
                                  "a b c d e f g h: {password: x}\n", "password: |\n"])
def test_a_big_file_does_not_hold_the_page_up(line):
    text = line * (500_000 // len(line))
    began = time.monotonic()
    ss.find(text, "a.yml")
    assert time.monotonic() - began < 20


@pytest.mark.parametrize("text", ["a" + " " * 60_000 + "b: 1\n", "a: b" + " " * 60_000 + "c\n",
                                  "token: " + "[" * 60_000,
                                  "token: " + "'a' " * 60_000, "a" * 200_000, "a: " + "b=" * 60_000])
def test_a_long_line_does_not_hold_the_page_up(text):
    began = time.monotonic()
    ss.find(text + "\npassword: x\n", "a.yml")
    assert time.monotonic() - began < 5
