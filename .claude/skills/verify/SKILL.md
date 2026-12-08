---
name: verify
description: Boots the Monkey SMP public site (site/, Next.js with bun) and checks the front page and the player guide render; says how the game server itself is boot-tested.
---

# Verify the running site

The site is the part of this repo that boots in seconds. It needs no secrets.

1. Install: `cd site && bun install --frozen-lockfile`
2. From `site/`, start, probe and stop in one shell (pick a free port):

   ```bash
   (bun dev -p 3113 >/dev/null 2>&1 &)
   for i in $(seq 90); do curl -fsS -o /dev/null localhost:3113 2>/dev/null && break; sleep 1; done
   curl -sS localhost:3113 | grep -o '<title>[^<]*</title>'
   curl -sS -o /dev/null -w '%{http_code}\n' localhost:3113/guide
   kill $(lsof -ti tcp:3113)
   ```

3. Expect `<title>Monkey SMP: a Minecraft factions SMP server on Fabric</title>` and `200`.
4. `next dev` writes an untracked `site/AGENTS.md`. Delete it before committing.

## The game server

A change under `package/` is proved by booting the real server, which this skill does not do:
`pwsh tests/smoke.ps1 -Root <a copy of package/>` installs Java and every pinned mod, boots, checks
each mod and datapack loaded, and stops. It downloads several hundred MB, wants 3 GB of memory and
free game, RCON, voice and map ports, and takes up to 20 minutes. CI's boot jobs run it;
`python tools/checks.py --boots` says which of them a change needs.

The gate before a PR is `make check` (`uv run python tools/checks.py`), not this skill.
