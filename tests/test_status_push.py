"""deploy/monkey-status-push.sh: the website's status file, published without an open port.

At home (docs/LIVE.md) nothing serves /status.json, so monkey-status.sh hands the file to this script, which pushes
it as the only commit of a branch in a small public repo of its own. The site reads it from GitHub's raw files
(site/config.json's STATUS_URL). A repo of its own, because the deploy key that pushes is on the game machine:
it must not be able to push to this repo, whose tags go live.
"""
import json
import re
import shutil
import subprocess

import pytest

from repo import REPO

DEPLOY = REPO.root / "deploy"
SCRIPT = DEPLOY / "monkey-status-push.sh"
STATUS = '{"version": 1, "online": true, "players": 3}\n'


def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def setup(tmp_path):
    remote = tmp_path / "status.git"
    git("init", "-q", "--bare", str(remote))
    status = tmp_path / "status.json"
    status.write_text(STATUS, encoding="utf-8")
    env_file = tmp_path / "deploy.env"

    def run(settings="", file=status):
        env_file.write_text(settings, encoding="utf-8")
        env = {"PATH": "/usr/bin:/bin:/usr/local/bin", "HOME": str(tmp_path), "MONKEY_DEPLOY_ENV": str(env_file)}
        return subprocess.run(["sh", str(SCRIPT), str(file)], env=env, capture_output=True, text=True)
    return run, remote, status


def test_nothing_happens_without_a_repo(setup):
    run, remote, _ = setup
    done = run("")
    assert done.returncode == 0, done.stderr
    assert git("--git-dir", str(remote), "for-each-ref") == ""


def test_the_branch_holds_one_commit_with_only_the_status(setup):
    run, remote, status = setup
    for players in (3, 4):
        status.write_text(STATUS.replace("3", str(players)), encoding="utf-8")
        done = run(f"STATUS_PUSH_REPO={remote}\n")
        assert done.returncode == 0, done.stderr
    head = f"--git-dir={remote}"
    # One commit, no parent: the branch never grows, however often the timer runs.
    assert git(head, "rev-list", "--count", "main") == "1"
    assert git(head, "ls-tree", "--name-only", "main") == "status.json"
    assert json.loads(git(head, "show", "main:status.json"))["players"] == 4


def test_it_pushes_to_main_only(setup):
    run, remote, _ = setup
    # site/config.json reads main, so there is no setting for another branch.
    assert run(f"STATUS_PUSH_REPO={remote}\n").returncode == 0
    assert git(f"--git-dir={remote}", "for-each-ref", "--format=%(refname)") == "refs/heads/main"


def test_a_key_path_the_shell_would_read_is_refused(setup, tmp_path):
    run, remote, _ = setup
    bad = tmp_path / "key;touch x"
    bad.write_text("not a key", encoding="utf-8")
    done = run(f"STATUS_PUSH_REPO={remote}\nSTATUS_PUSH_KEY={bad}\n")
    assert done.returncode == 1 and "letters, digits" in done.stderr


def test_a_failed_push_fails_the_run(setup, tmp_path):
    run, _, _ = setup
    done = run(f"STATUS_PUSH_REPO={tmp_path / 'missing.git'}\n")
    # monkey-status.service then fails, and monkey-alert tells staff (at most once in 6 hours).
    assert done.returncode == 1 and "couldn't push" in done.stderr


def test_an_unreadable_key_or_file_stops_it(setup, tmp_path):
    run, remote, _ = setup
    done = run(f"STATUS_PUSH_REPO={remote}\nSTATUS_PUSH_KEY={tmp_path / 'no-key'}\n")
    assert done.returncode == 1 and "STATUS_PUSH_KEY" in done.stderr
    assert run(f"STATUS_PUSH_REPO={remote}\n", file=tmp_path / "none.json").returncode == 1


def test_the_script_is_plain_posix_sh_and_reads_only_its_settings():
    data = SCRIPT.read_bytes()
    assert data.isascii() and b"\r" not in data
    text = data.decode()
    assert text.startswith("#!/bin/sh\n") and "set -eu" in text
    assert '. "$ENV_FILE"' not in text and "WEBHOOK" not in text and "rcon" not in text
    assert set(re.findall(r"\$\(setting (\w+)", text)) == {"STATUS_PUSH_REPO", "STATUS_PUSH_KEY"}
    # A stalled network can't hold the run past systemd's 2 minutes, and no prompt can wait for an answer.
    assert "BatchMode=yes" in text and "ConnectTimeout=" in text and "timeout 60" in text
    assert "trap 'exit 1' HUP INT TERM" in text
    shell = shutil.which("dash")
    if shell:
        subprocess.run([shell, "-n", str(SCRIPT)], check=True)


def test_monkey_status_pushes_after_writing():
    text = (DEPLOY / "monkey-status.sh").read_text()
    write = text.index('--out "$STATUS_DIR/status.json"')
    push = text.index('monkey-status-push.sh" "$STATUS_DIR/status.json"')
    assert push > write


def test_the_site_reads_the_published_file():
    config = json.loads((REPO.root / "site" / "config.json").read_text(encoding="utf-8"))
    example = (DEPLOY / "monkey-deploy.env.example").read_text()
    repo = re.search(r"#STATUS_PUSH_REPO=git@github\.com:([\w.-]+/[\w.-]+)\.git", example)
    assert repo, "monkey-deploy.env.example shows STATUS_PUSH_REPO"
    assert config["STATUS_URL"] == f"https://raw.githubusercontent.com/{repo[1]}/main/status.json"
