# Review guide

For Claude Code Review, `/code-review` and human reviewers of this repo.

## Important

Report a finding as Important only when it is one of these:

- A bug that changes what a user or caller gets: wrong output, a crash, lost or corrupted data.
- A security problem: a secret in code or logs, missing validation or auth at a trust boundary, injection.
- Behaviour that changed with no test covering it, or a test weakened, skipped or deleted to get green.
- A change that breaks this repo's check (`make check`, which is `python tools/checks.py`) or a rule in `CLAUDE.md`.

Everything else is a nit.

## Nits

At most 3 nits per review, each prefixed `nit:`. If there are more, add one line saying "plus N similar" and stop. Do not report anything the formatter or linter already settles.

## Skip

Do not review, and do not count toward any finding:

- Lockfiles: `uv.lock`, `site/bun.lock`, `staff-ui/bun.lock`
- Generated or vendored files: the generated packs (`package/monkey/datapacks/monkey-*/`, `client/overrides/resourcepacks/Monkey SMP Wardrobe/`, written by `tools/datapacks.py`), `deploy/staff/` (the committed build of `staff-ui/`), `client/` (the modpack snapshot from `tools/snapshot.py client`), recorded fixtures in `tests/fixtures/`

## Evidence

Every finding cites `path/to/file:line` and says what breaks and which input or state triggers it. A finding without a `file:line` is not reported.
