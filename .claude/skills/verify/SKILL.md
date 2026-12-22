---
name: verify
description: Launch the Monkey SMP public site (site/, Next.js with bun), drive its top features from features/README.md, and collect evidence for a PR; says how the game server itself is boot-tested.
---

# Verify the running site

The site boots in seconds and needs no secrets. Work from `site/` and use one shell, so Cleanup can find the server.

## Launch

```bash
bun install --frozen-lockfile
(bun dev -p 3113 >/tmp/monkey-dev.log 2>&1 &)
for i in $(seq 90); do curl -fsS -o /dev/null localhost:3113 2>/dev/null && break; sleep 1; done
```

## Doctor

When `localhost:3113` does not answer after 90 seconds:
- `tail -20 /tmp/monkey-dev.log` shows the build error.
- `lsof -ti tcp:3113` prints a PID: another server holds the port. Pick another port.
- `bun run typecheck` and `bun run lint` find what broke the build.
- `site/config.json` holds the address, links and launch time. A bad edit there breaks every page.

## Drive

Run the check for each feature in `features/README.md` that your change touches, and always the front page:

```bash
curl -sS localhost:3113 | grep -o '<title>[^<]*</title>'
# Monkey SMP: a free economy lifesteal SMP for Java and Bedrock
```

`docs/feature-map.md` has every feature, when a change reaches past the top five.

## Evidence

Paste under `## Evidence` in the PR: each command you ran and its output line. For a visual change, also add a
screenshot of the page, taken with Playwright's Chromium.

## Cleanup

```bash
kill $(lsof -ti tcp:3113)
rm -f AGENTS.md   # `next dev` writes it; never commit it
```

## The game server

A change under `package/` is proved by booting the real server, which this skill does not do:
`pwsh tests/smoke.ps1 -Root <a copy of package/>` installs Java and every pinned download, boots, checks
each plugin and datapack loaded, and stops. It downloads several hundred MB, wants 3 GB of memory and
free game, RCON, voice and map ports, and takes up to 20 minutes. CI's boot jobs run it;
`python tools/checks.py --boots` says which of them a change needs.

The gate before a PR is `make check` (`uv run python tools/checks.py`), not this skill.
