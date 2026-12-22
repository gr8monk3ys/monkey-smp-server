# Monkey SMP server

Everything is named Monkey SMP / `monkey`: what players see and the code, folders, command, data pack namespace
and download names alike (see `GLOSSARY.md`). Don't bring back the old name; only `tools/migrate_names.py` (old
worlds and server folders) still has to know it.

Server package for a Paper economy lifesteal server (ADR-0010; the manifest pins the version) that runs natively on
Windows (`.bat`), Linux and macOS (`.sh` launchers + the `monkey/monkey.sh` PowerShell bootstrap) and in
Docker (`package/docker/`), with one PowerShell installer (ADR-0007), plus a "Prepare for Hosting" bundle for
panel hosts (ADR-0006). Players join with a plain client, Java or Bedrock (through Geyser), with no mods, so there
is no client pack or player installer. `package/` is exactly what ships in the release zip; `package/monkey/manifest.json`
pins every download (Java per platform) and `package/monkey/pwsh.lock` the portable PowerShell 7; `tools/`
are maintainer scripts (Python stdlib); `tests/smoke.ps1` boots the real server. See `README.md` and
`docs/MAINTAINING.md`.

- Checks: `make check` (= `python tools/checks.py`) or `uv run python tools/checks.py` (uv installs ruff and pytest) (ruff, pytest, validate.py, datapacks.py --check, dash -n, Pester 5, the site via bun); CI runs the same file.
  Before a PR leaves draft: `/code-review`, fix its findings (docs/MAINTAINING.md, "Review"). No Actions minutes? `python tools/local_ci.py <PR>`
- `package/monkey/*.ps1`/`*.psm1` must stay plain ASCII and run on both Windows PowerShell 5.1 and PowerShell 7
  on Linux/macOS (ADR-0003, ADR-0007): Windows-only calls go behind a platform check.
- `package/*.sh`, `package/monkey/monkey.sh` and `Start Server.command` are POSIX `sh` (no bash-isms), LF line endings.
- `site/` is the public website: Next.js built as a static export with bun; links, the address and the launch
  time live in `site/config.json`. See `site/README.md`.
- Domain terms: `GLOSSARY.md`. Decisions not to re-litigate: `docs/adr/`.
- Never commit worlds, jars, datapacks or a live `server.properties` (it holds the RCON password).

## How we work

`.claude/settings.json` loads four plugins from the `lorenzos-claude-code`
marketplace (gr8monk3ys/skills), in every clone and every cloud session. Use
them every time, not only when one happens to trigger:

- **Matt Pocock's skills** (`mattpocock-skills`) for the engineering process:
  `grilling` before building something new, `tdd` for any behaviour change,
  `diagnosing-bugs` for bugs, `code-review` before calling work done and `pr`
  for the PR body. Prefer them over overlapping skills from other plugins.
- **Impeccable** for any UI, layout, styling or on-screen copy: run
  `/impeccable critique` or `/impeccable audit` on it before you're done.
- **Ponytail** is always on: the simplest code that works, no unrequested
  abstractions or dependencies. Run `ponytail-review` on the diff before
  opening a PR and cut what the task didn't need. Simplest correct fix at the
  root cause, not the smallest diff.
- **Corrections become checks:** a mistake corrected twice becomes a lint,
  type or test whose error names the fix; delete the prose once it lands.
  `tools/agent_ratchet.py` fails any new suppression or uncited TODO.
- **Tests:** `./scripts/verify` is the fast gate (`tools/checks.py` minus the
  site's build and browser checks: ruff, pytest, validate, datapacks, `dash -n`,
  Pester where PowerShell is installed, the staff page, then the site's lint,
  typecheck, depcruise and unit tests). A hook runs it before a session can
  finish and won't let it end while it fails. Still run `make check` before a
  PR, as "Checks" says. Never skip, weaken or delete a test to get it green.

## Working agreements

- Feature freeze for the rest of Season I: fixes, monitoring and simplification only. New gameplay packs and new
  staff page features wait for Season II.
- Keep a PR under about 800 changed lines, generated output (builds, fixtures, lock files) aside.
- No two live releases within 48 hours unless the second fixes something broken live.
- A release needs CI's boot tests green (docs/MAINTAINING.md, "Releasing").
- When something breaks on the live server, start with `docs/RUNBOOK.md`.

## Agent skills

### Issue tracker

GitHub Issues on `gr8monk3ys/monkey-smp-server`, via the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

The five canonical roles, label string equal to role name. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` + `docs/adr/` at the repo root. See `docs/agents/domain.md`.
