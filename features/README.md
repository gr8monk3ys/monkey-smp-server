# Top features

The five things a player must be able to do, each with the check the `verify` skill's Drive step runs against
`bun dev -p 3113` in `site/`. Every other feature is in `docs/feature-map.md`. `doc-gardening` reruns these weekly
and fixes this file when one drifts.

| Feature | Check | Expect |
|---|---|---|
| Find the server and copy its address | `curl -sS localhost:3113 \| grep -o 'monkeysmp.lscaturchio.xyz' \| head -1` | `monkeysmp.lscaturchio.xyz` |
| See what changes at the Season 1 cutover | `curl -sS localhost:3113/season-1 \| grep -o '<h1[^>]*>[^<]*'` | `<h1 ...>Season 1 opens Saturday 30 January.` |
| Learn the game: the player guide | `curl -sS localhost:3113/guide \| grep -o '<h1[^>]*>[^<]*'` | `<h1>Your first hour` |
| Follow changes: patch notes and their feed | `curl -sS localhost:3113/changes/feed.xml \| grep -c '<item>'` | a count above 0 (21 on 2026-12-10) |
| Add the season's events to a calendar | `curl -sS -o /dev/null -w '%{http_code}' localhost:3113/monkey-smp-season-1.ics` | `200` |
