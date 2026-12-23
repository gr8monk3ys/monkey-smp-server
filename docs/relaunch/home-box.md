# Season 1 on the Linux box: dates, checks and the drive

On 21 Dec 2026 Lorenzo chose to cancel the VPS and run Monkey SMP on his own Linux machine. That machine goes
with him to Austin, where his new job starts Mon 15 Feb 2027, so it is on the road during week 2 of Season 1.

Three other places already cover parts of this:

- **The move itself:** `deploy/home/move.sh` in gr8monk3ys/discord-server, with its docs/HOSTING.md, "Moving off
  the VPS".
- **What changes for the server at home:** [LIVE.md](../LIVE.md), at the top.
- **The tunnels:** [platform.md](platform.md), "Players come in through playit.gg". That covers Java and
  Bedrock (NetherNet), and proxy protocol so that hearts and `ban-ip` work.

This page adds what those leave open: the dates, a rehearsal before Season I ends, the check that decides
whether the box is ready, what happens if it isn't, the gaps still to close, and the drive.

## The VPS stopped answering on 21 Dec

The VPS has not answered since about 7:49 PM PT on 21 Dec. Its SSH and web timed out, and a public status
check timed out on the Minecraft port on 22 Dec. The cause is unknown, and nothing has been changed on it.
Until it answers again, plan as if it won't:

- **There is no rented fallback.** The box is plan A, and only a new rented host could stand in for it. That
  would be Lorenzo's purchase. The Netcup RS 1000 from 9 Dec (re-priced 13 Dec at €23.33 a month on a
  one-month term, before backups) is the one already written up, set up with LIVE.md's steps, and it would need ordering by **Mon 18 Jan** to be ready for 24 Jan.
- **`move.sh` needs the VPS.** `look`, `copy`, `switch` (the Discord bot) and `last-copy` read from it, and
  `minecraft` starts from the copy `last-copy` made. How the bot moves without the VPS is the discord-server
  thread's to work out. If it is gone for
  good, the box is set up with LIVE.md's "Set up" steps instead. The settings `/etc/monkey-*.env` were only on
  the VPS (RCON password, R2 keys, Discord webhooks), so they get made again: the R2 keys come from Lorenzo's
  Cloudflare account, the webhooks from Discord.
- **Season I's world is in R2.** `monkey-backup.timer` sent the server folder there every hour, so the newest
  copy is from about 21 Dec, 7 PM PT. Restoring it on the box lets Season I finish on 23 Jan, and keeps the
  world for the archive (cutover step 2). Reading it needs the restic password, which LIVE.md's setup said to
  keep in a password manager as well as on the VPS. If the VPS doesn't come back, the move
  thread restores from R2 instead of `move.sh copy`.
- **Season 1 doesn't need the VPS.** It starts on a new world, from a release, so none of the launch hangs on
  the VPS coming back. Only Season I's last weeks and the copied settings do.

If the VPS does come back, the plan below runs as written, with `move.sh`.

## The plan, by date

| When | What | Who |
|---|---|---|
| By Fri 15 Jan | Make a playit.gg account. If the VPS is back, move the Discord bot, and Season I if wanted (the discord-server PR's steps). | Lorenzo |
| Sat 16 or Sun 17 Jan | **Rehearsal** on the box (below). | Lorenzo runs the commands |
| **Mon 18 Jan** | **Go or no-go** on the box, by the checks below. On a no-go: order a rented host that day, or move the launch. | Claude reads the results; the purchase or the new date is Lorenzo's |
| By Fri 22 Jan | A PR with what the build still needs: the throttle setting, the status fix and the Bedrock address everywhere ("Gaps to close"). It merges on 24 Jan, before the release is published, so the beta has it. | Claude |
| Sat 23 Jan, after the finale | Season I ends. If it still runs on the VPS: `move.sh last-copy`, then `move.sh minecraft`. Either way, archive Season I's world that same night (cutover step 2). `move.sh minecraft` turns `monkey-deploy.timer` back on, and a release keeps `server/`, so the world has to be archived before any release is published. | Lorenzo |
| Sun 24 Jan | platform.md's cutover on the box: the release (his yes), the tunnels' Season 1 settings, a new world, Chunky, the load test and the restore drill. | Lorenzo's yes for the release |
| Mon 25 to Thu 28 Jan | Closed beta, whitelisted. It is the first real test of the home connection and the tunnels: watch ping and MSPT with the testers on, and check that hearts move. | testers |
| Fri 29 Jan | Wipe: deploy again with the launch seed, pre-generate, whitelist off. | |
| Sat 30 Jan, 5 PM PT | Launch. | |
| Sun 31 Jan | Tell players about the drive (below). | Claude drafts, Lorenzo posts |

**No release before Season I ends.** Wherever Season I runs on 23 Jan, it deploys the newest published release.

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

## Gaps to close before the beta

What `move.sh`, PR 249 and the Season 1 build don't yet cover together. 1 to 3 go in the PR due 22 Jan.

1. **Java joins refused at launch.** Through the Java tunnel without proxy protocol, players share one
   address, and Paper turns away a second join from the same address within 4 seconds (`connection-throttle`
   under `settings:` in `bukkit.yml`, 4000 ms by default, which our `bukkit.yml` doesn't set). Proxy protocol
   fixes it. If proxy protocol doesn't work and the rehearsal shows refused joins, add `settings:` with
   `connection-throttle: -1` under it to `package/monkey/defaults/bukkit.yml`. At 5 PM on launch day, many
   players join in the same few seconds. (Bedrock players come in through Geyser inside the server, so this
   limit probably doesn't reach them; the beta shows it.)
2. **The website's live status.** At home nothing serves `status.json` (LIVE.md's table). The fix that needs
   no open port is for `monkey-status` to publish the file somewhere public on a timer, the way Front Desk
   pushes its site data to a git branch, and for `site/config.json`'s `STATUS_URL` to read it from there.
   Until then, the site's live section has nothing to show. The live map and the staff page need a web tunnel
   and wait until after launch.
3. **The Bedrock address in the places PR 249 leaves alone:** `site/src/content/front.tsx`, README.md,
   PRODUCT.md, GLOSSARY.md, docs/MODRINTH.md and the posts in `launch-kit/` and `marketing/`. The server lists
   go live Fri 15 Jan with Season I's address, so on 24 Jan they get the new one too.
4. **Staff work without the staff page.** `move.sh minecraft` leaves `monkey-staff`, `monkey-panel` and
   `monkey-staff-helper` off, so until a web tunnel exists staff work in game and over RCON
   (`docker compose exec -T monkey monkey rcon "..."` in `/srv/monkey/MonkeySMP-Server/docker`).

## The drive to Austin

The box is off for the whole drive. That's about 20 hours of driving from Los Angeles, two or three days on the
road. Add a day to set up in Austin and however long the internet there takes: up to four days in all. The
drive's dates aren't set yet. The best gap in Season 1 is **after King of the Hill I (Sat 6 Feb) and before the
border opens (Sat 13 Feb)**: leave Sun 7 Feb, be back online by Thu 11 Feb.

- **Before leaving:** follow docs/HOSTING.md, "Taking it on the road". It takes one more backup to R2, stops
  Minecraft so the world is saved, copies the settings to an encrypted USB disk, and shuts the machine down.
- **Publish no release during the drive.** The deploy check runs a minute after the box boots, and a
  release published on the road goes live in the next deploy window, before anyone has looked at the box.
  The daily and weekly timers with `Persistent=true` (backup, border, day, logs, report, standings, updates
  and week) also catch up on a missed run at the first boot, several at once.
- **In Austin:** on any connection with internet, start the containers and run `move.sh check`. No address or
  DNS record changes. If the disk is encrypted, nothing starts until someone types its password, after a
  power cut too.
- **Internet:** book the Austin installation for the arrival day. A phone hotspot works with playit.gg, but
  only for a handful of players, within its data allowance.
- **The game:** nothing needs pausing. No one can play while the server is off, so hearts, claims and balances
  stay as they were. Saturday events stay at 6 PM Pacific in Austin: the event scripts work out Pacific time
  themselves (`tools/season_calendar.py`), and the daily and weekly timers name their own time zone.
- **What players are told,** a week ahead (Sun 31 Jan, in announcements and on the site's Season 1 strip):
  "Monkey SMP is moving house with its owner. The server is offline from Sun 7 Feb and back by Thu 11 Feb.
  Nothing is lost: the world is saved and backed up, and no one can raid or be raided while it's off.
  Saturday's border opening goes ahead as planned." Then a post when it's back.

**If a rented host stands in during the drive** (only if Lorenzo has one by then, from the no-go above or the
VPS coming back): restore the newest backup there, start the playit.gg agent there with the same key
(LIVE.md's "Fallback" row), and do the same in reverse in Austin. Every address stays the same, and the
outages are two of about an hour instead of up to four days.

## What this does to the hobby plan's numbers

The hobby plan's break-even was about 10 players online on average, sized to pay for a host. On the box, the
host costs electricity and playit.gg's free plan, so Season 1 pays for itself with far fewer players. The 1 Mar
and 31 Mar checkpoints stay as they are: they measure whether people play, which matters the same either way.
