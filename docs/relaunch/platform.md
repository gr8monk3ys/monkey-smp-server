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

What the relaunch needs: **4 or more dedicated threads** on a high-clock CPU, **16 GB** of RAM, NVMe storage,
US Central, plus:

- **Heap of 8 GB** (`MEMORY_GB=8` in the host's `.env`). The installer picks 5 GB on a 16 GB machine because it
  was sized for the modded pack. Paper with these plugins needs less per player, but 60 players and BlueMap
  renders fit better in 8.
- **Load-test before launch** with `tools/loadtest.py` at 60 to 100 fake players on the launch host. Then read the
  spark profile, and keep MSPT under about 40 at the target player count.

**Decided 8 Dec 2026: a second VPS** with 4+ dedicated threads and 16 GB. It runs the beta (18 to 27 Jan) beside
Season I, which keeps the Reizor VPS until 23 Jan, and then runs the launch. Upgrading the Reizor plan was dropped
on 7 Dec, and the beta-after-Season-I option would have cut the beta to about four days. Nothing is bought yet:
the order is Lorenzo's.

### The shortlist (prices read on the providers' own pages, 8 Dec 2026)

| | Plan | Cores, RAM, disk | Where | Price a month |
|---|---|---|---|---|
| 1 (pick) | Netcup Root Server RS 2000 G12.5 | 8 dedicated AMD EPYC 9645/9655 cores (up to 3.7 GHz), 16 GB DDR5 ECC, 256 GB NVMe, 2.5 Gbit/s | Manassas, Virginia (US East) | about €44 on a 1-month term (€29.07 base, +€10.26 for the 1-month term, +€4.36 for Manassas; no VAT to the US) |
| 2 | Vultr Optimized Cloud, General Purpose 4 vCPU / 16 GB | 4 dedicated EPYC vCPUs, 16 GB, 80 GB NVMe | Dallas or Chicago (US Central) | $120 ($0.179 an hour, billed hourly; can vary by location) |
| 3 | Hetzner Cloud CCX23 | 4 dedicated vCPUs, 16 GB, NVMe | Ashburn, Virginia or Hillsboro, Oregon | $102.99, plus $0.60 for IPv4; 2 TB traffic included, then $1.20 a TB |

**Why Netcup first:** twice the dedicated cores of the others for less than half the price, and first orders
have a 30-day money-back guarantee. Its catches: US East rather than Central (a little more ping for the West
Coast evenings), each EPYC core is slower than the Reizor 9950X's (the load test decides whether that matters),
and its order page warned that some locations were temporarily unavailable and setup could be slightly delayed.
Traffic is a flat rate, slowed to 300 Mbit/s after 3 TB in 24 hours, which this server won't reach.

**How to buy it:** the 1-month term, so it can go back inside the 30 days. Load-test it in the first week. If
MSPT stays under 40 at 60 players, keep it (a 12-month term costs less later). If not, or if Netcup can't
provision Manassas in time, take Vultr in Dallas: it bills by the hour, so a failed load test there costs a few
dollars.

Set aside: Akamai's dedicated 4-core plan (about $153 a month, no transfer included), Contabo's VDS S (an older
2.8 GHz EPYC), and Vultr High Frequency (shared vCPUs).

**Order by Fri 8 Jan 2027,** so the new VPS has a week before the beta. Prices change, so read them again on the
day.

### Setting up the new VPS (about a week, before Mon 18 Jan)

The steps are the live server's (docs/LIVE.md), with these differences for the relaunch:

1. **Debian 12**, SSH key only, then "Set up (once)" steps 1 to 4 in docs/LIVE.md. In step 2's firewall, also
   open **19132 UDP and TCP** for Bedrock, and open it in the provider's own firewall too if it has one.
2. **Follow this PR's branch for the beta.** In `/etc/monkey-deploy.env` set `TRACK=relaunch/integration`, so the
   deploy timer runs the branch without a merge (the release gate still waits for CI on each commit). Set it
   back to `TRACK=tags` at cutover, once the release is tagged.
3. **First deploy** (step 5) with a new world: in `docker/.env` set `MEMORY_GB=8` (not 10: this is Paper, not
   the modded pack) and leave `BEDROCK_PORT` at 19132.
4. **DNS for the beta:** an `A` record `beta.monkeysmp` to the new address, "DNS only". Testers join there, and
   Season I stays on `play.monkeysmp` until cutover.
5. **Pre-generate** with Chunky (step 6), then the **timers** (step 7).
6. **Off-site backups** to a second R2 bucket with its own token and restic password, so the beta and Season I
   never share a repository ("Set up the off-site copy (once)"). Then **the restore drill** and its manual checks (cutover
   step 2).
7. **The load test** ("Load test" in docs/LIVE.md) at 60 to 100 fake players, with a spark profile. This is the
   keep-or-return test for the first week.
8. **DDoS:** ask the new provider the same question as in "DDoS protection" in docs/LIVE.md before the address
   is public.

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

- **Hosting:** order the new VPS (Hosting, above; Netcup RS 2000 recommended, Vultr Dallas as the fallback) by
  8 Jan. Decided on 8 Dec: a second VPS, so the beta runs beside Season I.
- **Firewall:** open 19132 UDP and TCP on the new VPS.
