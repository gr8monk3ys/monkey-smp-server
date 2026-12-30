# Season 1 on the Linux box: dates, checks and downtime

On 21 Dec 2026 Lorenzo chose to cancel the VPS and run Monkey SMP on his own Linux machine. The VPS was shut down
for good on 23 Dec. The machine may also go offline for a few days during Season 1 ("Planned downtime").

Three other places already cover parts of this:

- **The move itself:** `deploy/home/move.sh` in gr8monk3ys/discord-server, with its docs/HOSTING.md, "When the
  VPS is already gone". It sets up the Discord bot, and brings Season I back if Lorenzo wants it.
- **What changes for the server at home:** [LIVE.md](../LIVE.md), at the top.
- **The tunnels:** [platform.md](platform.md), "Players come in through playit.gg". That covers Java and
  Bedrock (NetherNet), and proxy protocol so that hearts and `ban-ip` work.

This page adds what those leave open: the dates, a rehearsal before Season I ends, the check that decides
whether the box is ready, what happens if it isn't, the gaps still to close, and planned downtime.

## The VPS is gone

The VPS stopped answering on 21 Dec and was cancelled on 23 Dec, before anything was copied off it. So the box is set
up from backups instead of a copy:

- **There is no rented fallback.** The box is plan A, and only a new rented host could stand in for it. That
  would be Lorenzo's purchase. The Netcup RS 1000 from 9 Dec (re-priced 13 Dec at €23.33 a month on a
  one-month term, before backups) is the one already written up, set up with LIVE.md's steps, and it would need
  ordering by **Mon 18 Jan** to be ready for 24 Jan.
- **Two commands replace the copy,** both in discord-server's `deploy/home/move.sh` (its docs/HOSTING.md, "When the VPS
  is already gone"): `move.sh rebuild` for the Discord bot, `move.sh rebuild-minecraft` for Season I. `look`, `copy`,
  `switch`, `last-copy` and `minecraft` need the VPS, so they no longer work. `check` and `players` still do.
- **Season I is over unless Lorenzo brings it back.** Its newest copy, from about 21 Dec, 7 PM PT, is the
  encrypted backup in R2. `move.sh rebuild-minecraft` puts it on the box, which needs the restic password Lorenzo
  keeps in his password manager. "Launch steps", 1, covers both cases.
- **The settings in `/etc/monkey-*.env` were only on the VPS.** `move.sh rebuild-minecraft` asks for a new R2 key from
  Lorenzo's Cloudflare account, and the RCON password is in the server folder it restores. Without Season I, LIVE.md's
  "Set up" makes them. The Discord webhooks are made again in Discord when they are wanted.
- **Season 1 doesn't need any of it.** It starts on a new world, from a release.

## The plan, by date

| When | What | Who |
|---|---|---|
| Any time | Make the empty public repo `monkey-smp-status` (step 1 of "The website's status at home" in [LIVE.md](../LIVE.md)). | Lorenzo |
| By Fri 15 Jan | Make a playit.gg account. Set up the Discord bot with `move.sh rebuild`, and Season I if wanted with `move.sh rebuild-minecraft`. Without Season I, set the box up with LIVE.md's "Set up" steps 1 to 4 ("Launch steps", 1). | Lorenzo |
| Sat 16 or Sun 17 Jan | **Rehearsal** on the box (below). | Lorenzo runs the commands |
| **Mon 18 Jan** | **Go or no-go** on the box, by the checks below. On a no-go: order a rented host that day, or move the launch. | Claude reads the results; the purchase or the new date is Lorenzo's |
| Mon 18 to Fri 22 Jan | The release PR: the Bedrock tunnel's name everywhere (`python3 tools/bedrock_address.py set NAME`), the version and its CHANGELOG section, and a load test that works on Paper ("Still open", 1). A draft until his yes. | Claude |
| Sat 23 Jan | Season I's end. If it was brought back, put its folder aside that night ("Launch steps", 1) before any release is published. If not, nothing to do. | Lorenzo |
| Sun 24 Jan | "Launch steps" 2 to 9: the release (his yes), a clean Season 1 folder, the tunnels' Season 1 settings, spawn, Chunky, the load test, the restore drill and the live player count. | Lorenzo, with Claude reading results |
| Mon 25 to Thu 28 Jan | Closed beta, whitelisted. It is the first real test of the home connection and the tunnels: watch ping and MSPT with the testers on, and check that hearts move. | testers |
| Fri 29 Jan | Wipe: deploy again with the launch seed, pre-generate, whitelist off. | |
| Sat 30 Jan, 5 PM PT | Launch. | |
| A week before any downtime | Tell players ("Planned downtime"). | Claude drafts, Lorenzo posts |

**No release before 23 Jan.** If Season I is restored on the box, the deploy timer would put the newest release onto its world.

### The rehearsal (Sat 16 or Sun 17 Jan)

It tests the tunnels and the home connection a week before anything depends on them. Run this on the box. It
boots Season 1 from `main` in its own folder and Compose project, so it touches no real server. Ports 25565,
19132, 24454 and 8100 must be free on the box: if Season I already runs there, stop it for the hour first.

```bash
git clone https://github.com/gr8monk3ys/monkey-smp-server ~/monkey-rehearsal
cd ~/monkey-rehearsal/package/docker && cp .env.example .env
sed -i 's/^EULA=.*/EULA=TRUE/; s/^OWNER=.*/OWNER=YOUR_MINECRAFT_NAME/; s/^MEMORY_GB=.*/MEMORY_GB=10/' .env
docker compose -p monkey-rehearsal up -d && docker compose -p monkey-rehearsal logs -f
```

Then:

1. If the playit.gg agent isn't running yet, run `move.sh players` and paste its key. Set up the tunnels as
   platform.md, "Players come in through playit.gg", says, with the Geyser settings in this folder's
   `server/plugins/Geyser-Spigot/config.yml`. The Bedrock tunnel is the real one, which stays for the launch.
   **If Season I already runs behind the Java tunnel, don't turn proxy protocol on there:** Season I can't
   read it, and nobody could join it until 23 Jan. Add a second, temporary Java tunnel with proxy protocol for
   the rehearsal and delete it afterwards. The real Java tunnel gets proxy protocol on 24 Jan.
2. Join from Java through the Java address, and from Bedrock on a phone using mobile data (not the house's
   wifi). If proxy protocol didn't work, have two Java players join at the same moment ("Gaps to close", 1).
3. Run a speed test on the box and note the **upload** speed.
4. Paste back the Bedrock tunnel's name, the upload speed, whether the joins worked, and what `nproc` and
   `free -g` print on the box.
5. Remove it: `docker compose -p monkey-rehearsal down` and `rm -rf ~/monkey-rehearsal`. The tunnels stay.

### Go or no-go (Mon 18 Jan)

The box is ready if all of these hold:

- **Java and Bedrock joined through the tunnels** from another network, two players at once.
- **About 14 GB of memory is free** with the box's usual jobs running: 10 for Minecraft, the rest for Java's
  own overhead and the bot. docs/HOSTING.md says the Claude Code jobs there use up to 24 GB, so on a box under
  about 40 GB those jobs get capped during Season 1.
- **Upload of roughly 20 Mbit/s or more.** This is a rule of thumb, not a measurement. A player uses most
  bandwidth while chunks load, and 30 players at view distance 8 need about that much at peaks. With less,
  lower `max-players`, and the beta shows where lag starts.

On a no-go, the launch needs a rented host (ordered that day, Lorenzo's purchase) or a later date. Both are his
call on 18 Jan.

## Launch steps (Sat 23 and Sun 24 Jan)

Run as root on the box, in this order. The folder is `/srv/monkey/MonkeySMP-Server`, as LIVE.md sets it
up. A clean Season 1 folder is what CI and the rehearsal boot, so it is what has been tested: an upgrade in place
over Season I's Fabric folder never has been.

1. **Sat 23 Jan: Season I.**

   **If Season I was brought back** (`move.sh rebuild-minecraft`), put it aside after its last evening:

   ```bash
   systemctl stop monkey-deploy.timer monkey-backup.timer
   cd /srv/monkey/MonkeySMP-Server/docker && docker compose stop
   mkdir -p /srv/monkey/seasons/season-I && mv /srv/monkey/MonkeySMP-Server/server /srv/monkey/seasons/season-I/server
   sh /opt/monkey/deploy/monkey-backup.sh --restic backup --tag season-I-final /srv/monkey/seasons/season-I/server
   ```

   The last line puts one more copy in R2, tagged, so the archive doesn't rest on the box's disk alone. The hourly
   backup stays off until step 3: with no world it would fail every hour and post that it does.

   **If it wasn't,** Season I's last copy stays in R2 as it is. Set the box up with LIVE.md's "Set up" steps 1 to 4
   any time before, and leave out step 5 (the first deploy): before 24 Jan it would install Season I's release.
   Launch step 3 is that first deploy. Nothing to do on 23 Jan.
2. **Sun 24 Jan: the release.** Claude merges the release PR and pushes its tag on Lorenzo's yes; the release
   workflow publishes it once CI passes, within the hour.
3. **Deploy it now,** not in the 4 AM window: `systemctl start monkey-deploy.timer monkey-backup.timer`, then
   `runuser -u monkey -- sh /srv/monkey/repo/deploy/monkey-deploy.sh --now`. With no `server/` the install makes a
   new one and a new world. On a box's first deploy it stops once to ask for `docker/.env` (LIVE.md, "Set up",
   step 5: `EULA=TRUE`, `OWNER`, `MEMORY_GB=10`, `TZ=America/Los_Angeles`); fill it in and run the same command
   again. `OWNER` becomes the admin.
4. **The tunnels' Season 1 settings** (platform.md, "Players come in through playit.gg"): the NetherNet settings in
   `server/plugins/Geyser-Spigot/config.yml`, then `python3 tools/tunnel_addresses.py on` and proxy protocol v2 on
   the Java tunnel at the same time, then `docker compose restart`. Join from Java and from Bedrock on mobile data,
   and run `python3 tools/tunnel_addresses.py check`.
5. **Spawn:** platform.md, "Building spawn", then the WorldGuard safe zone.
6. **Chunky** (LIVE.md, step 6), overnight if it must.
7. **The load test** ("Still open", 1) and the **restore drill**:
   `systemctl start monkey-restore-drill && journalctl -u monkey-restore-drill -n 40`.
8. **The live player count:** steps 2 to 5 of LIVE.md's "The website's status at home".
9. **Bans:** if Season I was brought back, its `banned-players.json` and `banned-ips.json` are in the folder from
   step 1. Copy them into `server/` before the beta if they should carry over.

## Still open

What the build doesn't cover yet. The join throttle (PR 251), the website's status (PR 253) and setting the
Bedrock address in one command (PR 254) are merged.

1. **The load test needs Carpet, a Fabric mod.** `tools/loadtest.py` and `deploy/monkey-loadtest.sh` spawn
   Carpet's fake players, and the Paper build has no Carpet, so the 24 Jan load test can't run as written. It
   needs fake players that work on Paper before 22 Jan, or the beta's real players are the only load test.
2. **The Bedrock address goes in before the tag.** `tools/bedrock_address.py set NAME` changes the site and the
   docs, so it runs in the release PR, as soon as the rehearsal gives the NetherNet tunnel's name.
3. **Staff work without the staff page until it has its own setup.** `move.sh rebuild-minecraft` leaves `monkey-staff`,
   `monkey-panel` and `monkey-staff-helper` off. [The staff page at home](../STAFF-HOME.md) runs it over Tailscale; until then
   staff work in game and over RCON (`docker compose exec -T monkey monkey rcon "..."` in
   `/srv/monkey/MonkeySMP-Server/docker`).

## Planned downtime

If the box has to be offline for a few days during the season (moved, rewired, repaired), plan for it like this.
Pick a gap between two Saturday events; the dates go to players, not into this repo.

- **Before it goes off:** follow docs/HOSTING.md in gr8monk3ys/discord-server, "Taking it on the road". It takes one
  more backup to R2, stops Minecraft so the world is saved, copies the settings to an encrypted USB disk, and shuts
  the machine down.
- **Publish no release while it's off.** The deploy check runs a minute after the box boots, and a release
  published meanwhile goes live in the next deploy window, before anyone has looked at the box. The daily and
  weekly timers with `Persistent=true` (backup, border, day, logs, report, standings, updates and week) also catch
  up on a missed run at the first boot, several at once.
- **When it's back:** on any connection with internet, start the containers and run `move.sh check`. No address or
  DNS record changes. If the disk is encrypted, nothing starts until someone types its password, after a power cut
  too.
- **Internet:** a phone hotspot works with playit.gg, but only for a handful of players, within its data allowance.
- **The game:** nothing needs pausing. No one can play while the server is off, so hearts, claims and balances stay
  as they were. Saturday events keep their time: the event scripts work out Pacific time themselves
  (`tools/season_calendar.py`), and the daily and weekly timers name their own time zone.
- **What players are told,** a week ahead, in announcements and on the site's Season 1 strip: "Monkey SMP is
  offline from DAY and back by DAY. Nothing is lost: the world is saved and backed up, and no one can raid or be
  raided while it's off." Then a post when it's back.
- **If a rented host stands in:** restore the newest backup there, start the playit.gg agent there with the same
  key (LIVE.md's "Fallback" row), and do the same in reverse afterwards. Every address stays the same, and the
  outages are two of about an hour instead of days.

## What this does to the hobby plan's numbers

The hobby plan's break-even was about 10 players online on average, sized to pay for a host. On the box, the
host costs electricity and playit.gg's free plan, so Season 1 pays for itself with far fewer players. The 1 Mar
and 31 Mar checkpoints stay as they are: they measure whether people play, which matters the same either way.
