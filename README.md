<h1><img src="marketing/logo/png/logo-704w.png" width="352" alt="Monkey SMP"></h1>

A free Minecraft survival server with an economy and lifesteal: kill a player and you take one of their hearts. Java and Bedrock share one world, with nothing to install. Season 1 opens **Saturday 30 January 2027 at 5 PM Pacific** and runs ten weeks.

[playmonkeysmp.com](https://playmonkeysmp.com) · [Discord](https://playmonkeysmp.com/discord) · [Run your own](#run-your-own)

![The plaza at spawn: market stalls, a pool with a red heart over it, and a stone monkey's head behind](site/public/img/in-game-plaza-1600.webp)

*Spawn, filmed in the game. The two players are stand-ins. The whole build comes out of a Python script, [`tools/spawn.py`](tools/spawn.py).*

## The season

- **Hearts.** Everyone starts with 10 and can hold 20. Only a player kill moves one. Dying to a creeper costs you nothing.
- **Out, but not for long.** At 0 hearts you're gone for 24 hours, then back with 3. A friend can bring you back sooner.
- **Money.** Everyone starts at $0. Sell to the server shop or undercut each other in the auction house. The shop never sells anything that wins fights.
- **Claims** stop thieves. They don't stop fights.
- **Three hours of protection** for every new player, counted only while you're online.
- **An ending.** The border opens twice, then closes for a two-hour finale in a ring 256 blocks wide. Then the world locks.
- **Free means free.** The store, once it opens, sells cosmetics only. No money, no hearts, no gear.

| | |
|---|---|
| ![A huge jungle tree with wooden decks and a staircase round its trunk](site/public/img/in-game-tree-800.webp) | ![A stone monkey's head at dusk with lit eyes and a red road through its open mouth](site/public/img/in-game-gate-800.webp) |
| The Heart Tree. You can climb it. | The way out, just after sunset. |

## Join

- **Java Edition:** Multiplayer > Add Server, address `monkeysmp.lscaturchio.xyz`. It runs 26.2, and recent older versions can join too.
- **Bedrock Edition** (phones, consoles, Windows): the address goes up on [the site](https://playmonkeysmp.com) before the opening.

The site has the [guide](https://playmonkeysmp.com/guide) and the [rules](https://playmonkeysmp.com/guide/rules).

## Run your own

This repo is the whole server, packaged so anyone can host it. The download is under 1 MB because it holds no Minecraft, no Java and no plugins. On first start it fetches Paper, a Java runtime and 26 plugins from their official sources, and checks each file against a pinned hash. Every copy comes out the same, down to the world seed.

> [!IMPORTANT]
> Season 1 isn't on the [releases page](https://github.com/gr8monk3ys/monkey-smp-server/releases) yet. Releases up to 3.6.0 are the old factions servers, a different game. Until Season 1's release, build the zip from `main` with Python 3.11 or newer:
>
> `python tools/build.py`

Unzip it somewhere permanent. The computer needs 8 GB of RAM, or 16 GB if you also play on it.

| | Start | Stop |
|---|---|---|
| **Windows** 10/11 | double-click `Start Server.bat` | type `stop` in its window, or `Stop Server.bat` |
| **macOS** | double-click `Start Server.command`, or `sh start.sh` | type `stop`, or `sh stop.sh` |
| **Linux** (x64, arm64) | `sh start.sh` | type `stop`, or `sh stop.sh` |
| **Docker** | in `docker/`: `cp .env.example .env`, set `EULA=TRUE` and `OWNER`, then `docker compose up -d` | `docker compose down` |

The first start downloads about 500 MB, asks you to agree to the Minecraft EULA, and asks for your Minecraft name, which becomes the admin. [`READ ME FIRST.txt`](package/READ%20ME%20FIRST.txt) covers the rest in plain language: friends, backups, building spawn, hosting.

<details>
<summary>macOS and Linux requirements, ports, and hosting companies</summary>

**macOS and Linux.** The `.sh` launchers run the same installer as Windows, under PowerShell 7. If `pwsh` isn't installed they first download a pinned, hash-checked portable copy from Microsoft (about 70 MB) into the folder. Besides that they only need `curl` (or `wget`), `tar` and `sha256sum` (or `shasum`) ([ADR-0007](docs/adr/0007-one-installer-on-every-platform.md)). The first time on a Mac, right-click `Start Server.command` and choose Open.

**Ports.** Open 25565/tcp for Java players and 19132/udp for Bedrock players. Without a public address, friends can join through [playit.gg](https://playit.gg); the steps are in the READ ME.

**Docker.** The release folder is mounted into the container, so the world and `backups/` live there exactly as with a native run.

**Your own Linux VPS.** Run it natively (`sh start.sh` inside `screen` or `tmux`) or with Docker.

**Minecraft hosts** (Shockbyte, Apex, BisectHosting, any Pterodactyl panel) only take a finished server:

1. Run `Prepare for Hosting.bat` (Windows) or `sh prepare-for-hosting.sh` (macOS, Linux) on your computer.
2. It installs everything, then writes `exports/MonkeySMP-<version>-hosting.zip`: the finished server plus `start.sh`, `start.bat`, `docker-compose.yml` and `HOSTING.txt`.
3. Extract that zip into the panel's server root and follow `HOSTING.txt`.

The bundle is built from the official downloads on your own computer, so nothing is redistributed ([ADR-0006](docs/adr/0006-online-hosting-via-a-bundle-built-on-the-hosts-pc.md)).

</details>

## How it holds together

- **One manifest.** [`manifest.json`](package/monkey/manifest.json) pins every download by URL, size and hash. Nothing third-party is committed or re-uploaded ([ADR-0002](docs/adr/0002-download-and-verify-instead-of-redistributing.md)).
- **Installs repeat safely.** Files that match the manifest are skipped, outdated ones replaced, dropped ones removed. Your config edits are never overwritten.
- **CI plays host.** It unzips the release as a user would, boots it on Windows, natively on Linux and in Docker, checks that every plugin loads, and stops it cleanly. macOS is booted for releases.
- **No secrets in the repo.** The RCON password is generated on each machine at first install.

| Folder | What's in it |
|---|---|
| [`package/`](package) | exactly what ships in the zip: launchers, installer, manifest, first-run configs, our data packs |
| [`tools/`](tools) | maintainer scripts, Python standard library only |
| [`site/`](site) | playmonkeysmp.com, a static Next.js site |
| [`staff-ui/`](staff-ui), [`deploy/`](deploy) | the staff page, and the live server's units and scripts |
| [`marketing/`](marketing) | logo, art, and the rig that films the server on GitHub's runners |
| [`docs/`](docs) | [running it](docs/ADMIN.md), [the live server](docs/LIVE.md), [the runbook](docs/RUNBOOK.md), [the Season 1 plan](docs/relaunch/season-1.md), [decisions](docs/adr) |

## Work on it

```bash
uv run python tools/checks.py   # lint, tests, manifest, data packs, shell, site (the site needs bun)
python tools/build.py           # the release zip, in dist/
```

[docs/MAINTAINING.md](docs/MAINTAINING.md) covers updating plugins and cutting a release. Terms are in [GLOSSARY.md](GLOSSARY.md).

## License

The scripts, configs and docs here are [MIT](LICENSE). Minecraft, Paper and the plugins are separate projects under their own licenses; this repo only links to them.
