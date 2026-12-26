import re

import bedrock_address as ba

from repo import REPO

OLD, NEW = "play.monkeysmp.lscaturchio.xyz", "monkey.example-tunnel.gg"


def fake_repo(tmp_path):
    """A few of the managed files, as they read on main, plus one file that only names the A record."""
    files = {
        "site/src/content/front.tsx": f'export const BEDROCK_ADDRESS = "{OLD}";\nexport const BEDROCK_PORT = 19132;\n'
                                      "export const BEDROCK_READY = false;\n",
        "marketing/season1/art.py": f'BEDROCK = os.environ.get("MONKEY_BEDROCK", "{OLD}")\nBEDROCK_PORT = "19132"\n',
        "README.md": f"- **Bedrock Edition**: address\n  `{OLD}`, port `19132`.\nJava uses port 25565.\n",
        "docs/relaunch/launch-kit/socials.md": f"> Bedrock: {OLD} port 19132\n",
        "docs/PROMOTION.md": f"> `{OLD}` port 19132.\n",
        "docs/PLAYERS.md": f"2. Server address `{ba.PLACEHOLDER}`, port `19132`.\n",
        "docs/SHARING.md": f"and `{ba.PLACEHOLDER}`, port `19132` (Bedrock):\n  Server Address: ____   Port: 19132\n",
        "docs/relaunch/platform.md": f"| Bedrock | `{ba.PLACEHOLDER}` | `19132` |\n"
                                     f"Then put the tunnel's name in every place that says `{ba.PLACEHOLDER}`.\n",
        "docs/LIVE.md": f"players --> SRV --> {OLD} (A) --> VPS :25565\n",
    }
    # The tool itself, holding OLD whatever address the real one holds now.
    tool = (REPO.root / "tools" / "bedrock_address.py").read_text(encoding="utf-8")
    tool = re.sub(r'^ADDRESS = "[^"]*"', f'ADDRESS = "{OLD}"', tool, flags=re.M)
    files["tools/bedrock_address.py"] = re.sub(r"^PORT = \d+$", "PORT = 19132", tool, flags=re.M)
    for name, text in files.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text, encoding="utf-8")
    return tmp_path


def read(root, name):
    return (root / name).read_text(encoding="utf-8")


def test_set_rewrites_every_managed_file_and_the_placeholder(tmp_path):
    root = fake_repo(tmp_path)
    changed = ba.set_address(root, NEW)
    assert f'BEDROCK_ADDRESS = "{NEW}"' in read(root, "site/src/content/front.tsx")
    assert f'"MONKEY_BEDROCK", "{NEW}"' in read(root, "marketing/season1/art.py")
    assert f"`{NEW}`, port `19132`" in read(root, "README.md")
    assert f"Bedrock: {NEW} port 19132" in read(root, "docs/relaunch/launch-kit/socials.md")
    # The move PR's placeholder is filled in wherever it is.
    assert f"`{NEW}`" in read(root, "docs/PLAYERS.md") and ba.PLACEHOLDER not in read(root, "docs/PLAYERS.md")
    # The A record in the hosting docs is a DNS name, not the address players type: left alone.
    assert OLD in read(root, "docs/LIVE.md")
    # And the tool remembers the new address, so the next change starts from it.
    tool = read(root, "tools/bedrock_address.py")
    assert f'ADDRESS = "{NEW}"' in tool
    # ...and only that: its own placeholder and its note on the A record stay as they were.
    assert f'PLACEHOLDER = "{ba.PLACEHOLDER}"' in tool and f"The A record `{OLD}`" in tool
    assert "docs/LIVE.md" not in changed and "docs/PLAYERS.md" in changed


def test_platform_md_changes_its_table_and_keeps_its_instruction(tmp_path):
    root = fake_repo(tmp_path)
    ba.set_address(root, NEW)
    table, prose = read(root, "docs/relaunch/platform.md").splitlines()
    assert NEW in table and ba.PLACEHOLDER in prose


def test_names_and_links_that_only_contain_the_address_are_left_alone(tmp_path):
    root = fake_repo(tmp_path)
    (root / "README.md").write_text(
        f"`{OLD}`, port `19132`; site https://{OLD}/guide, mail me@{OLD}, map map.{OLD}, also {OLD}.\n",
        encoding="utf-8")
    ba.set_address(root, NEW, port=24601)
    assert read(root, "README.md") == (f"`{NEW}`, port `24601`; site https://{OLD}/guide, mail me@{OLD}, "
                                       f"map map.{OLD}, also {NEW}.\n")


def test_a_new_host_holding_the_old_port_digits_is_not_mangled(tmp_path):
    root = fake_repo(tmp_path)
    ba.set_address(root, "19132-abc.joinmc.link", port=41234)
    assert "`19132-abc.joinmc.link`, port `41234`" in read(root, "README.md")


def test_a_new_port_changes_only_lines_that_name_the_address(tmp_path):
    root = fake_repo(tmp_path)
    ba.set_address(root, NEW, port=24601)
    assert "BEDROCK_PORT = 24601;" in read(root, "site/src/content/front.tsx")
    assert 'BEDROCK_PORT = "24601"' in read(root, "marketing/season1/art.py")
    assert "port 24601" in read(root, "docs/relaunch/launch-kit/socials.md")
    assert f"`{NEW}` port 24601." in read(root, "docs/PROMOTION.md")
    readme = read(root, "README.md")
    assert f"`{NEW}`, port `24601`" in readme and "port 25565" in readme
    assert "PORT = 24601" in read(root, "tools/bedrock_address.py")
    # SHARING.md's message template has its own Port: blank.
    assert "Port: 24601" in read(root, "docs/SHARING.md")


def test_setting_it_twice_changes_nothing_the_second_time(tmp_path):
    root = fake_repo(tmp_path)
    ba.set_address(root, NEW)
    assert ba.set_address(root, NEW) == []


def test_a_bad_address_is_refused(tmp_path):
    root = fake_repo(tmp_path)
    for bad in ("", "no spaces.gg x", "http://x.gg", "x.gg:19132", ba.PLACEHOLDER):
        assert ba.main(["set", bad, "--root", str(root)]) == 2
    assert OLD in read(root, "README.md")


def test_check_names_files_out_of_step(tmp_path, capsys):
    root = fake_repo(tmp_path)
    assert ba.main(["check", "--root", str(root)]) == 1
    out = capsys.readouterr().out
    assert all(name in out for name in ("docs/PLAYERS.md", "docs/SHARING.md", "docs/relaunch/platform.md"))
    ba.set_address(root, NEW)
    assert ba.main(["check", "--root", str(root)]) == 0


def test_the_real_repo_is_in_step():
    # The site and the marketing art hold the tool's address and port. The move PR's placeholder is allowed until
    # the tunnel exists (`check` still lists it).
    assert ba.problems(REPO.root, placeholder=False) == []
    assert ba.HOST.match(ba.ADDRESS) and 1 <= ba.PORT <= 65535


def test_set_tells_the_site_the_address_is_real(tmp_path):
    # Until `set` runs, the site says the address is coming instead of showing one that leads nowhere.
    root = fake_repo(tmp_path)
    ba.set_address(root, NEW)
    assert "export const BEDROCK_READY = true;" in read(root, "site/src/content/front.tsx")


def test_the_site_waits_for_set():
    front = (REPO.root / "site/src/content/front.tsx").read_text(encoding="utf-8")
    assert re.search(r"^export const BEDROCK_READY = (true|false);$", front, flags=re.M)
