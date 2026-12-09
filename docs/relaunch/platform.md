# Relaunch platform: Paper, Geyser and hosting

Season 1 of the relaunch runs Paper on Minecraft 26.3. Anyone can join from Java or Bedrock without client
mods. This page covers what changes from the Fabric server, how the server is tuned, what to host it on, and
how to cut over. The plugin list is in [plugin-stack.md](plugin-stack.md), and the decision is ADR-0010.

## Join addresses

| Client | Address | Port |
|---|---|---|
| Java | `monkeysmp.lscaturchio.xyz` | none (the SRV record gives 25565) |
| Bedrock | `play.monkeysmp.lscaturchio.xyz` | `19132` |

Bedrock doesn't read SRV records, so Bedrock players type the A-record host and the port. Geyser listens on
19132 by default. On Paper it finds Floodgate by itself and lets Bedrock players in with their Xbox accounts,
so no Geyser config ships. Floodgate gives Bedrock names a `.` prefix, so a Bedrock player and a Java player
can't end up with the same name.

## From Fabric to Paper

| Fabric server | Relaunch | Why |
|---|---|---|
| Fabric loader and about 175 mods | Paper and 26 plugins | Bedrock and vanilla clients can't run the content mods, and the brief is "no client mods" |
| Open Parties and Claims | GriefPrevention | claims on a plugin, and HuskClaims can't be pinned |
| LuckPerms (Fabric) | LuckPerms (Paper) | same groups: `defaults/plugins/LuckPerms/yaml-storage/groups` |
| BlueMap (Fabric) | BlueMap (Paper) | same maps, now in `defaults/plugins/BlueMap`; `map_border.py`, `border.py` and `outposts.py` follow the new folder |
| Chunky (Fabric) | Chunky (Paper) | same command |
| Lithium, Krypton, ServerCore, the anti-xray mod | Paper's own patches and settings, plus ChunkSpawnerLimiter | see Performance; Paper rather than Purpur, so every plugin runs on the platform it's built for |
| Simple Voice Chat | dropped | needs a client mod |
| Easy NPC | FancyNpcs | the Guide and the Town Crier keep their behaviour in `monkey-npcs`; staff create the NPC bodies with FancyNpcs |
| Wardrobe skins (`monkey-wardrobe`) | retired | their models came with the client pack; UltraCosmetics covers cosmetics, and the menu keeps challenges, goals and quests |
| Ledger, Tebex (Fabric), content and worldgen mods | dropped | Fabric only; Tebex comes back as the Paper plugin |
| The 13 patched mod and data packs (`package/monkey/patches`) | dropped | they patched Fabric mods and the Fabric data pack |
| Client pack (`client/`) and player installer (`player/`) | not needed | players join with a plain client |
| Our own data packs (`package/monkey/datapacks`) | kept | vanilla data packs run on Paper unchanged |

Three of our data packs still call Fabric content and need a change from the rules workstream before launch.
`monkey-npcs` placed Easy NPC characters (now FancyNpcs, below), `monkey-events` syncs the Strength SMP arena, and
`monkey-nights` mentions Open Parties and Claims in its grace-period text. The other 15 only use vanilla commands.
All 18 are generated for Minecraft 26.2 (`tools/datapacks.py`: `MINECRAFT`, `DATA_FORMAT`, and the rules
pack's treasure list). On 26.3 those need bumping and re-checking, and
`tests/test_datapacks.py` fails until they are. On 26.2 they stay as they are.

Removing the Fabric files (patches, Fabric mod configs, Fabric-only tests and tools, and the voice chat port) is a
separate follow-up PR, and removing the client pack and the player installer is the PR after that. This PR
switches the manifest, so `validate.py` reports the unused patches and the client pack until both land. The three
merge together.

## Performance

Launch night maxed the 2-thread VPS at 12 players on the modded server. Paper without the content mods is far
lighter, but a public server needs headroom for 40 to 60 players. These are the first-run settings, each in
`package/monkey/defaults`:

- **server.properties:** view distance 8, simulation distance 5 (fewer chunks tick per player), sync chunk writes off, and the watchdog back at 60 seconds now that no mod world generation can stall a tick.
- **paper-world-defaults.yml:**
  - Alternate Current redstone.
  - Faster explosions.
  - Grass spread every 4 ticks, mob spawners every 2.
  - Lighter villager point-of-interest checks.
  - Armor stands don't tick.
  - At most 2 entity collisions.
  - Treasure maps don't search for new structures.
  - Per-chunk caps on arrows, pearls, snowballs and XP orbs, which stops lag machines.
  - Cobblestone, dirt and similar junk items despawn after 15 seconds.
- **Anti-xray, engine mode 2.** Ores are money on an economy server. Mode 2 hides real ores among fake ones up to Y 64. It costs a little CPU and bandwidth, and Paper recommends it against current x-ray clients.
- **spigot.yml:** shorter entity activation ranges (animals 16, monsters 24), wider item and XP merging.
- **Villagers** (ServerCore's job on the Fabric server):
  - `spigot.yml` stops villagers outside the 16-block activation range from ticking at all (`tick-inactive-villagers: false`). A trading hall or farm next to a player works as normal; an abandoned one costs nothing.
  - `paper-world-defaults.yml` runs villagers' job-site and bed searches less often. Villagers notice a new workstation a few seconds later; trading and breeding are unchanged.
  - **ChunkSpawnerLimiter** caps animals and villagers per chunk, so a breeding farm can't grow without end. It ships with its own defaults; set the caps after the load test. VillagerOptimizer and AntiVillagerLag have no 26.3 release.
- **bukkit.yml:** per-player spawn caps a little under vanilla (monsters 50, animals 10), monster spawn attempts every 2 ticks.
- **paper-global.yml:** chunk sending limits sized for a pre-generated world, and at most 3 joins per tick so a rush at launch doesn't stall the server.
- **Pre-generate before launch.** Run `chunky radius <border>` on the new world after the boot test, so players never wait for chunk generation.

Paper fills in every setting left out of these files. After the first boot, check that the files still hold
these values (the test checklist in the PR covers it).

Profile with spark (`/spark profiler --timeout 300`) during the load test and in the first week, and change
one setting at a time.

## Hosting

The game thread runs on one core, so single-core speed matters most. Chunk loading, Geyser and BlueMap use
the other cores. The current Reizor VPS has the right CPU (Ryzen 9 9950X, Dallas) but only 2 threads, which is
why launch night maxed out.

**Decided 9 Dec 2026: the hobby plan.** Lorenzo chose to run Monkey SMP as a self-funding hobby (the "Can Monkey
SMP make money?" doc): one small host, month to month, upgraded only when players fill it. It runs the beta (18 to 27
Jan) beside Season I, which keeps the Reizor VPS until 23 Jan, and then the launch on 30 Jan. Two checkpoints decide
what happens next: **1 Mar** (about 10 online on average and 6 or more paying players covers the host) and **31 Mar**
(under about 5 online on average: pause after Season 1). Nothing is bought yet: the order is Lorenzo's.

### The host: Netcup Root Server RS 1000 G12.5 (prices read on Netcup's own pages, 9 Dec 2026)

- **What it is:** 4 dedicated AMD EPYC 9645/9655 cores (up to 3.7 GHz), 8 GB DDR5 ECC, 128 GB NVMe, 2.5 Gbit/s,
  traffic flat rate (slowed to 300 Mbit/s after 3 TB in 24 hours, which this server won't reach). DDoS protection
  is included.
- **Where:** Manassas, Virginia (US East). A little more ping for West Coast evenings than Dallas.
- **Cost:** about €23 a month on a 1-month term (€15.52 base, +€5.48 for the 1-month term, +€2.33 for Manassas;
  no setup fee), about $34 a month with off-site backups and the domain.
- **One host for the beta and the launch.** The hobby doc suggested a beta on the RS 500 first, but its 4 GB can't
  hold the server with a useful heap, so its load test wouldn't say anything about launch night, and moving hosts
  between beta and launch means doing the setup twice. A month of RS 1000 costs about €6 more.
- **Buy it on the 1-month term**, so it can go back within Netcup's 30-day money-back guarantee if the load test
  fails. Keep it month to month until the 31 Mar decision.
- **If players fill it:** upgrade in place to the RS 2000 (8 cores, 16 GB, about €44 a month on a 1-month term)
  in Netcup's customer panel. Same generation, so no move, only a restart. Netcup's guarantee doesn't cover
  upgrades, so upgrade only after the load test or real players show the need.
- **Order by Fri 8 Jan 2027,** so it has a week before the beta. Netcup's order page warned (9 Dec) that some
  locations were temporarily unavailable and setup could be slightly delayed: check that Manassas can be booked
  when ordering. Prices change, so read them again on the day.

What 8 GB and 4 cores mean for the relaunch, compared with the 16 GB plan:

- **About half the headroom.** The load test aims at **30 to 40 players** with MSPT under about 40, not 60 to 100.
  The hobby plan needs about 10 online on average, and launch weekend's peak is the real test. `max-players` stays
  60; the view distance (8) and simulation distance (5) stay as they are unless the load test says otherwise.
- **A 5 GB heap** (`MEMORY_GB=5`), leaving about 3 GB for Debian, Docker, Java's own memory outside the heap and
  Caddy. BlueMap keeps one render thread (its default here).
- **The restore drill can't run beside the live server.** It boots a second server and needs 3 GB free. Run it on
  the new VPS before the beta opens, while nothing is live, and later on the home PC ("The restore drill on the
  VPS" and the home PC drill in docs/LIVE.md). Don't turn on its monthly timer on this host.
- **Chunky pre-generation takes longer** on 4 cores. Start it as soon as the server is up, so it is done before
  18 Jan.

### Setting up the new VPS (about a week, before Mon 18 Jan)

The steps are the live server's (docs/LIVE.md), with these differences for the relaunch:

1. **Debian 12**, SSH key only, then "Set up (once)" steps 1 to 4 in docs/LIVE.md. In step 2's firewall, also
   open **19132 UDP and TCP** for Bedrock, and open it in the provider's own firewall too if it has one.
2. **Follow this PR's branch for the beta.** In `/etc/monkey-deploy.env` set `TRACK=relaunch/integration`, so the
   deploy timer runs the branch without a merge (the release gate still waits for CI on each commit). Set it
   back to `TRACK=tags` at cutover, once the release is tagged.
3. **First deploy** (step 5) with a new world: in `docker/.env` set `MEMORY_GB=5` (the RS 1000 has 8 GB) and
   leave `BEDROCK_PORT` at 19132.
4. **DNS for the beta:** an `A` record `beta.monkeysmp` to the new address, "DNS only". Testers join there, and
   Season I stays on `play.monkeysmp` until cutover.
5. **Pre-generate** with Chunky (step 6), then the **timers** (step 7).
6. **Off-site backups** to a second R2 bucket with its own token and restic password, so the beta and Season I
   never share a repository ("Set up the off-site copy (once)"). Then **the restore drill** and its manual checks
   (cutover step 2), with the server stopped, since the RS 1000 can't run two servers at once. Leave the drill's
   monthly timer off.
7. **The load test** ("Load test" in docs/LIVE.md) at 30 to 40 fake players, with a spark profile. This is the
   keep-or-return test for the first week: if MSPT stays well over 40, upgrade to the RS 2000 or return it.
8. **DDoS:** Netcup includes DDoS protection. Before the address is public, ask Netcup support the rest of the
   question in "DDoS protection" in docs/LIVE.md: whether it covers game traffic (TCP 25565, UDP 19132 and 24454)
   and whether it filters or null-routes.

At cutover (step 3 below) the `play.monkeysmp` A record and the SRV record move to the new VPS, and the Reizor
VPS can be cancelled once Season I's world is archived.

## Cutover

Season I runs on the Fabric server until it ends on 23 Jan 2027. Nothing here merges or deploys before then,
and the live server isn't touched until cutover.

1. After 23 Jan: merge this PR and the Fabric removal PR together, then tag a release.
2. Back up the Season I world and keep it (the archive copy, not the live server).
   - Off-server backups keep running for the new world: `monkey-backup.timer` already sends the whole server folder (world, nether, end and every plugin's data, such as balances, claims, hearts, ranks and auction listings) to the R2 bucket every hour, without jars or BlueMap tiles (docs/LIVE.md, "Backups off the machine").
   - Before the beta, run the restore drill (`monkey-restore-drill.service`) on the new server and time it. Then check by hand that the restored copy still has a test player's balance, claim, hearts, rank and an auction listing, because the drill only checks the world and that the server boots. Run it again before the season finale.
3. On the host (Lorenzo):
   - Open 19132 UDP and TCP in the VPS firewall.
   - Set `BEDROCK_PORT` if it isn't 19132, and set `MEMORY_GB`.
   - Point the `play.monkeysmp` A record at the new VPS (Hosting, above) and set `TRACK=tags` there.
4. Deploy the release with a new world (new seed, `{{SEED}}` in server.properties), boot it, and run the test checklist.
5. Pre-generate with Chunky and run the load test.
6. Open the doors on Saturday 30 Jan at 5 PM Pacific (moved up from 6 Feb on 30 Nov 2026).

## Decisions

Lorenzo took every recommendation on 25 Nov 2026:

- **Minecraft 26.3.** Re-run the pins in mid-January (`relaunch-pins.yml`), and drop to 26.2 only if EssentialsX, EssentialsX Spawn, LPC, CoreProtect, Tebex and UltraCosmetics still have no 26.3 release. On 26.2 (pin run of 25 Nov, Paper build 135) everything but EssentialsX and EssentialsX Spawn has one, and our data packs already target it.
- **EssentialsX fallback:** OpenEco, if EssentialsX has no release by 15 Jan. It has a release for both 26.3 and 26.2 (1.6.1).
- **Auction house:** DonutAuctionHouse 2.0.1, pinned from its unlisted Modrinth project like any other plugin (ADR-0010).
- **Whitelist off.** The relaunch is public, so `white-list=false`. Staff moderate with GrimAC, GriefPrevention and bans instead.
- **New world seed** for Season 1.
- **Off-server backups and a restore drill before the beta** (cutover step 2).

Still Lorenzo's to do, because each changes or costs money on his host:

- **Hosting:** order the Netcup RS 1000 in Manassas, 1-month term, by 8 Jan (Hosting, above). Decided on 9 Dec:
  the hobby plan, on one small host that runs the beta beside Season I and then the launch.
- **Firewall:** open 19132 UDP and TCP on the new VPS.
