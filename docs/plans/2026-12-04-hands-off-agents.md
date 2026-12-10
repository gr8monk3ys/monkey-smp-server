# Plan: monkey-smp-server ready for hands-off agents

Date: 2026-12-04. Part of making the three flagships (`orchestrator/docs/flagships.md`)
places where an agent can change code and prove the change without the owner watching.

## Where it stands (measured 2026-12-04)

| | |
|---|---|
| `./scripts/verify` in a cloud session | green in 208 s: ruff, pytest (3,295 passed, 3 skipped), validate, datapacks, sh, staff-ui, then the site's lint, types, depcruise and tests. Pester is skipped there: no PowerShell in the cloud image |
| Python coverage of `tools/` | 92% of 19,107 statements (measured with `uv run --with pytest-cov`; nothing gates it). Lowest: `staff_ui_fresh.py` 0%, `loadtest.py` 43%, `macelimiter_patch.py` 58%, `block_wheel.py` 64% |
| What CI proves beyond tests | the packaged server boots on Windows and in Docker on every PR, and a clean install runs on demand |
| CI on PRs, last 30 days | 241 green, 23 red, 68 cancelled (superseded by a newer push). Every red run was a real failure on a relaunch draft branch; main had 1 red push in 99 |
| Required checks | the Windows boot, the Docker boot, and Checks (lint, tests, packs, sh, Pester), build |
| Merged PRs since 2026-11-04 | Claude sessions 97 (1 closed unmerged), loops 3; no reverts |
| Evidence in merged PR bodies | Claude sessions 21 of 97 |
| `verify:` in orchestrator's `repos.yml` | missing, so `pr-review` had no command to run at a head; added in orchestrator #194 |

## The constraint

The Season 1 relaunch lives in draft PR #225 (744 files: Fabric to Paper, with `tools/`, `tests/`
and `.github/workflows/ci.yml` rewritten), with #226 and #227 beside it, all waiting on the owner.
Test or CI work on `main` now would either conflict with #225 or test code it deletes, so the
work below waits until #225 merges. Nothing in this plan touches those PRs.

## Gaps that stop an agent proving its own change

1. **Coverage is high but not gated.** 92% today can fall without any check noticing.
2. **PowerShell changes cannot be proven in a cloud session.** Pester and PSScriptAnalyzer run
   only on CI's Windows job; a cloud agent editing `package/monkey/*.ps1` learns the result from CI.
3. **Evidence is missing from most PR bodies** (21 of 97), though `verify` prints a pass line per
   stage.
4. **The new Paper stack in #225 has its own tests (`test_relaunch.py`, `test_store.py`,
   `test_economy.py`, `test_timed_return.py`)**, but no boot of the Paper server with Geyser
   (Bedrock) in CI yet; the beta week is the only proof planned.

## After #225 merges

- Add `--cov=tools --cov-fail-under` at the measured figure to the pytest stage of
  `tools/checks.py`, with `pytest-cov` in the dev group (gap 1).
- Install PowerShell in the fleet's cloud setup script so `verify` runs Pester there too (gap 2).
- Extend the Docker boot job to check the Geyser listener on port 19132 (gap 4).
