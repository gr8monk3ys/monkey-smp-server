# Feature map

Every feature a player or visitor can reach, one row each, in their words. The other loops and the reviewers name a
feature by its row here. "How to check it works" was first done on 2026-12-09 against the built
site (`cd site && bun install --frozen-lockfile && bun run build`, then `bun e2e/serve.ts 4317`, which serves
`site/out/` as Vercel does, and a headless Chromium from Playwright's own browser folder). Pages and text were
rechecked with `curl` against `bun dev` on 2026-12-21; clicks and browser behaviour were not.

## The public site (reached)

| Feature | Where | How to reach it | How to check it works |
|---|---|---|---|
| Front page: "Survive. Trade. Steal hearts." | `/` | open the site | `GET /` is 200; sections, top to bottom: Get rich in the market, Then walk out through its mouth, In game, 10 weeks then the world ends, How to join, What gets you banned, The store can't help you win, Questions, Logo and banners |
| Countdown to Season 1 | `/` (top) | open the site | the launch label reads "Saturday 30 January 2027, 5 PM Pacific (8 PM Eastern)" (`LAUNCH_AT` in `site/config.json`) |
| Copy the server address | `/` (top, and the bar that follows you down) | press **Copy** beside `monkeysmp.lscaturchio.xyz` | the button reads "Copied" and the clipboard holds `monkeysmp.lscaturchio.xyz` |
| Server status | `/` (top) | open the site during a season | "Online" with the number playing; before the launch the countdown stands alone |
| Shop prices, the store, rules summary | `/` (`#world`, `#store`, `#rules`) | the header links Store, Rules | each anchor exists; the prices match `tools/economy.py` (`tests/test_site_links.py`) |
| Hearts to try | `/` (`#hearts`) | press **Win a fight**, **Lose a fight**, **Fall in lava** | the row of hearts and the line under it change; at 0 the button reads "Come back tomorrow" |
| Season map | `/` (`#season`) | hover or press a week | the border on the map moves and the week's text opens; 10 weeks |
| Questions (FAQ) | `/` (`#faq`) | press a question | the `details` opens; there are 8 questions |
| How to join: a plain client, no downloads | `/` (`#join`) | Copy the Java address | the section says "No whitelist, no mods, nothing to pay" |
| What changes at the Season 1 cutover | `/season-1` | the "What's changing" strip | 200, h1 "Season 1 opens Saturday 30 January." |
| Logo and banners (press kit) | `/` (`#kit`) | links Wide, Stacked, Monkey only, server-list banner, Discord banner | the five files are in `site/public/kit/`, served at `/kit/...` |
| The player guide: Your first hour | `/guide` | header "Guide" | 200, h1 "Your first hour" |
| Claims, hearts and money | `/guide/claims`, `/guide/hearts`, `/guide/money` | guide sidebar | 200, h1 "Claims and teams", "Hearts and lifesteal", "Money, shop and auction house" |
| The full rulebook | `/guide/rules` | guide sidebar, or "The full rulebook" on `/` | 200, h1 "The full rulebook" |
| The week and the season (with Add to calendar) | `/guide/week` | guide sidebar | 200, h1 "The week and the season", links `/monkey-smp-season-1.ics` |
| Commands by rank | `/guide/commands`, `/guide/commands/players`, `/supporters`, `/moderators`, `/admins` | guide sidebar "Commands" | all five are 200 |
| Monkey SMP on Discord (channels, `/smp` commands) | `/guide/discord` | guide sidebar | 200, h1 "Monkey SMP on Discord" |
| What changed (patch notes) | `/changes` | header "News" | 200, h1 "What changed" |
| Patch-notes feed (RSS) | `/changes/feed.xml` | subscribe in a reader | 200, RSS 2.0 with `item`s (21 on 2026-12-21) |
| Creator code terms | `/creators` | footer "Creator codes" | 200, h1 "Make videos on Monkey SMP." |
| Privacy policy, Terms of service | `/privacy`, `/terms` | footer | both 200 with h1 "Privacy policy" and "Terms of service" |
| Search and install metadata | `/sitemap.xml`, `/robots.txt`, `/manifest.webmanifest`, `/llms.txt` | crawlers, browsers | each is 200; the sitemap lists 18 pages |
| A missing page | any unknown address, e.g. `/nope` | type a wrong address | 404 with h1 "Nothing here." |

## Not reached

These are features a player or staff member can use, but they need a live server, a store, a Discord, a host
or credentials that this sandbox does not have (no Docker, no Minecraft server, no sign-in). They are listed so
the map is honest about its edges, not as rows.

- **In-game play**: hearts, claims, the economy and shop, combat tagging and cosmetics from the plugins pinned in
  `package/monkey/manifest.json`, as documented in `/guide`. Check with `tests/smoke.ps1` and docs/QA.md on a real server.
- **Host launchers**: `Start Server.bat`, `start.sh`, `Add Player`, `Backup World`, `Prepare for Hosting`,
  `Stop Server` and the Docker compose run (README.md, "Run it on your own computer"). They download Java and
  plugins on first start.
- **The staff page** (`staff-ui/`, the Status, Players, Console, Reports, Server, Settings, Mods, Mod settings,
  Files and Users tabs, and its login, reset and verify pages): it needs the staff API and a session.
- **Live map** (`MAP_URL`), **store** (`STORE_URL`), **Discord** (`DISCORD_INVITE`) and the status and standings
  feeds: external services the site only links to or reads.
- **Season Wrapped** (`/wrapped/season-<n>/`): no season has ended, so none is built.
