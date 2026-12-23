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
- **bukkit.yml:** per-player spawn caps a little under vanilla (monsters 50, animals 10), monster spawn attempts every 2 ticks, and the connection throttle off: behind a tunnel, or one household's router, several players share an address, and the throttle would refuse every join after the first for 4 seconds.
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
SMP make money?" doc): one small host, month to month, upgraded only when players fill it. Two checkpoints decide
what happens next: **1 Mar** (about 10 online on average and 6 or more paying players covers the host) and **31 Mar**
(under about 5 online on average: pause after Season 1).

**Decided 14 Dec 2026: stay on the Reizor VPS.** Lorenzo chose to keep the current server for now instead of
ordering a new one (a Netcup RS 1000 was the plan from 9 Dec). Nothing is bought. Season 1 launches on the same
machine Season I runs on, so the beta can't run beside Season I: the machine can't hold two heaps, and two servers
would share its two CPU threads (the same reason the load test stops the live server, docs/LIVE.md). The beta moves
to the days between Season I's end and the launch.

What two threads and 16 GB mean for the relaunch:

- **Capacity is unknown until the load test.** Launch night maxed this machine at 12 players on the modded
  server; Paper without the content mods is far lighter, but the game thread, chunk loading, Geyser, BlueMap and
  the garbage collector share two threads. The load test on 24 Jan aims at **30 players** with MSPT under about
  40 and gives the real number. `max-players` stays 60; lower it to what the load test carries.
- **Keep `MEMORY_GB=10`,** as Season I runs today.
- **If players outgrow it,** the upgrade is a new host (Reizor's 4-thread plans or the Netcup RS 1000 from
  9 Dec), set up with docs/LIVE.md's steps. That is Lorenzo's call and purchase, after the 1 Mar checkpoint or
  sooner if the server lags with real players.
- **No release tag before Season I ends.** The VPS deploys the newest `vX.Y.Z` tag (`TRACK=tags`), and `main`
  has carried the Paper build since 11 Dec, so a tag before 23 Jan would put Season 1 onto Season I's world.
  Merging to `main` is fine; tagging waits for cutover step 1.

### The week of the switch (Sat 23 Jan to Sat 30 Jan)

| When | What |
| --- | --- |
| Sat 23 Jan, evening | Season I ends. Stop the server and archive its world (cutover step 2). |
| Sun 24 Jan | Cutover steps 1 to 5: tag the release, open 19132, deploy with a new world, pre-generate with Chunky, then the load test and the restore drill. |
| Mon 25 to Thu 28 Jan | Closed beta on `play.monkeysmp`: turn the whitelist on and add the testers who signed up. Film the trailer takes on 25 and 26 Jan. |
| Fri 29 Jan | Wipe: deploy again with the launch seed, pre-generate again, and turn the whitelist off. |
| Sat 30 Jan, 5 PM PT | Launch. |

Chunky on two threads is slow, so pre-generate a border it can finish overnight, smaller than planned if need be,
and widen it during the season. DNS doesn't change: `play.monkeysmp` already points at this machine.

## Cutover

Season I runs on the Fabric server until it ends on 23 Jan 2027. No release is tagged and the live server isn't
touched before then. Everything below happens on the Reizor VPS, in the week above.

1. After 23 Jan: merge the Fabric removal PR, then tag a release (the relaunch build is on `main` since 11 Dec).
2. Back up the Season I world and keep it (the archive copy, not the live server).
   - Off-server backups keep running for the new world: `monkey-backup.timer` already sends the whole server folder (world, nether, end and every plugin's data, such as balances, claims, hearts, ranks and auction listings) to the R2 bucket every hour, without jars or BlueMap tiles (docs/LIVE.md, "Backups off the machine").
   - Before the beta, run the restore drill (`monkey-restore-drill.service`) and time it. Then check by hand that the restored copy still has a test player's balance, claim, hearts, rank and an auction listing, because the drill only checks the world and that the server boots. Run it again before the season finale.
3. On the host (Lorenzo):
   - Open 19132 UDP and TCP in the VPS firewall (ufw), and in Reizor's panel firewall if it has one.
   - Keep `BEDROCK_PORT` at 19132 and `MEMORY_GB=10` in `docker/.env`.
4. Deploy the release with a new world (new seed, `{{SEED}}` in server.properties), boot it, and run the test checklist.
5. Build spawn (below), then pre-generate with Chunky and run the load test.
6. Open the doors on Saturday 30 Jan at 5 PM Pacific (moved up from 6 Feb on 30 Nov 2026).

## Building spawn

The Season 1 spawn is a data pack, `monkey-spawn`, made by `tools/spawn.py`: a jungle plateau about 120 blocks
across with the market and the Heart Tree in the middle, and a stone monkey's head whose open mouth is the way out.
It is placed once, on a new world, before anyone joins.

1. Pick the middle: fairly flat ground in or near a jungle, and close to 0, 0 so the border stays centred on it.
2. As an admin in creative, stand where the middle of the plaza should be, and run
   `/function monkey:spawn/build`. The plaza floor goes in at your feet, one above the ground you stand on, and
   everything over it is cleared first.
3. Wait about ten seconds for "Spawn is up." It also sets the world spawn to the plaza, facing the gate. Stairs run
   down from both roads to the land outside, up to 18 blocks: walk both once, and join up any gap by hand.
4. Protect it: the WorldGuard region in [lifesteal.md](lifesteal.md) ("Safe zones"), 116 blocks across, so the
   safe zone ends a few steps outside the mouth. The market is inside the same region.

Running it again puts a fresh copy over the old one, so do it before staff add NPCs, chests or signs.

## Decisions

Lorenzo took every recommendation on 25 Nov 2026:

- **Minecraft 26.3.** Re-run the pins in mid-January (`relaunch-pins.yml`), and drop to 26.2 only if EssentialsX, EssentialsX Spawn, LPC, CoreProtect, Tebex and UltraCosmetics still have no 26.3 release. On 26.2 (pin run of 25 Nov, Paper build 135) everything but EssentialsX and EssentialsX Spawn has one, and our data packs already target it.
- **EssentialsX fallback:** OpenEco, if EssentialsX has no release by 15 Jan. It has a release for both 26.3 and 26.2 (1.6.1).
- **Auction house:** DonutAuctionHouse 2.0.1, pinned from its unlisted Modrinth project like any other plugin (ADR-0010).
- **Whitelist off.** The relaunch is public, so `white-list=false`. Staff moderate with GrimAC, GriefPrevention and bans instead.
- **New world seed** for Season 1.
- **Off-server backups and a restore drill before the beta** (cutover step 2).

Still Lorenzo's to do, because each changes or costs money on his host:

- **Hosting:** none to buy. Decided on 14 Dec: Season 1 launches on the Reizor VPS, and the beta runs there
  from 25 to 28 Jan, after Season I ends.
- **Firewall:** open 19132 UDP and TCP on the Reizor VPS on 24 Jan (cutover step 3).
