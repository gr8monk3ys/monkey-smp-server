# Feature map

Every feature a player or visitor can reach, one row each, in their words. The other loops and the reviewers name a
feature by its row here. "How to check it works" is what was done to see it work on 2026-12-09 against the built
site (`cd site && bun install --frozen-lockfile && bun run build`, then `bun e2e/serve.ts 4317`, which serves
`site/out/` as Vercel does, and a headless Chromium from Playwright's own browser folder).

## The public site (reached)

| Feature | Where | How to reach it | How to check it works |
|---|---|---|---|
| Front page: "Claim land. Make allies. Keep what you can hold." | `/` | open the site | `GET /` is 200 and its one h1 is that line; sections Server status, The world, How to join, Pricing, Rules, Questions, Spread the word |
| Countdown to launch, or "The server is open" | `/` (top) | open the site | the launch label reads "Saturday 7 November 2026, 5 PM Pacific (8 PM Eastern)" and, after `LAUNCH_AT` in `site/config.json`, "The server is open: copy the address below and join." |
| Copy the server address | `/` (top and How to join) | press **Copy** beside `monkeysmp.lscaturchio.xyz` | the button reads "Copied" and the clipboard holds `monkeysmp.lscaturchio.xyz` |
| Server status (online, players, next event, border) | `/` under Server status; one line on `/guide` | open the site | offline from the live feed it shows the quiet fallback "Status not available", "The weekly event: Saturdays, 6 PM Pacific", "Border: On the live map" |
| Trailer | `/` | scroll to the trailer | the `#trailer` block is on the page (autoplay needs a real browser with motion allowed) |
| The world, Pricing, Rules summary | `/` (`#world`, `#pricing`, `#rules`) | the header links Join, Pricing, Rules | each anchor exists and the header link scrolls to it |
| Questions (FAQ) | `/` (`#faq`) | press a question such as "Why does it cost money?" | the `details` opens; there are 9 questions |
| How to join: modpack and installer downloads | `/` (`#join`) | "Get the modpack", "Get the installer", `SHA256SUMS.txt` | the three files are in `site/public/pack/`, served at `/pack/...` |
| Logo and banners (press kit) | `/` (`#kit`) | links Wide, Stacked, Monkey only, server-list banner, Discord banner | the five files are in `site/public/kit/`, served at `/kit/...` |
| The player guide: Your first hour | `/guide` | header "Guide" | 200, h1 "Your first hour", sidebar with 30 links |
| Factions and land | `/guide/factions` | guide sidebar | 200, h1 "Factions and land" |
| The full rulebook | `/guide/rules` | guide sidebar, or "The full rulebook" on `/` | 200, h1 "The full rulebook" |
| A week on the server (with Add to calendar) | `/guide/week` | guide sidebar | 200, h1 "A week on the server", one link to `/monkey-smp-season-1.ics`, which is 200 |
| Weekly standings | `/guide/standings` | guide sidebar | 200; with no `STANDINGS_URL` feed it shows "No standings yet" |
| Commands by rank | `/guide/commands`, `/guide/commands/players`, `/leaders`, `/supporters`, `/moderators`, `/admins` | guide sidebar "Commands" | all six are 200 with h1 Ranks, Players, Faction leaders, Supporters, Moderators, Admins |
| Monkey SMP on Discord (channels, `/smp` commands) | `/guide/discord` | guide sidebar | 200, h1 "Monkey SMP on Discord" |
| What changed (patch notes) | `/changes` | header "News" | 200, h1 "What changed" |
| Patch-notes feed (RSS) | `/changes/feed.xml` | subscribe in a reader | 200, RSS 2.0 with 21 `item`s |
| Creator code terms | `/creators` | footer "Creator codes" | 200, h1 "Make videos on Monkey SMP." |
| Privacy policy, Terms of service | `/privacy`, `/terms` | footer | both 200 with h1 "Privacy policy" and "Terms of service" |
| Search and install metadata | `/sitemap.xml`, `/robots.txt`, `/manifest.webmanifest` | crawlers, browsers | each is 200; the sitemap lists 17 pages |
| A missing page | any unknown address, e.g. `/nope` | type a wrong address | 404 with h1 "Nothing here." |

## Not reached

These are features a player or staff member can use, but they need a live server, a store, a Discord, a host
or credentials that this sandbox does not have (no Docker, no Minecraft server, no sign-in). They are listed so
the map is honest about its edges, not as rows.

- **In-game play**: the Guide NPC at spawn, factions, claims, parties, the weekly challenges, supply drops, omens,
  outposts, the Saturday event, and ranks and commands as typed in the game (documented in `/guide`, run by
  `package/monkey/datapacks/` and the Fabric mods). Check with `tests/smoke.ps1` and docs/QA.md on a real server.
- **Host launchers**: `Start Server.bat`, `start.sh`, `Add Player`, `Backup World`, `Prepare for Hosting`,
  `Stop Server` and the Docker compose run (README.md, "Run it on your own computer"). They download Java and
  mods on first start.
- **Player installer** (`MonkeySMP-Player-<version>.zip`) and the modpack opened in the Modrinth App.
- **The staff page** (`staff-ui/`, the Status, Players, Console, Reports, Server, Settings, Mods, Mod settings,
  Files and Users tabs, and its login, reset and verify pages): it needs the staff API and a session.
- **Live map** (`MAP_URL`), **store** (`STORE_URL`), **Discord** (`DISCORD_INVITE`) and the status and standings
  feeds: external services the site only links to or reads.
- **Season Wrapped** (`/wrapped/season-<n>/`): no season has ended, so none is built.
