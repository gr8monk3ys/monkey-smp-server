---
name: Monkey SMP
description: The public site for a free lifesteal economy server, drawn as a walk down through its own world.
colors:
  shade: "#0a2419"
  ground: "#0f3324"
  leaf-2: "#1c5a3c"
  leaf-3: "#2b7a4b"
  bone: "#f9f8f5"
  bone-2: "#e2dcce"
  sage: "#b3dcbf"
  gold: "#e8b23a"
  gold-hi: "#f3cb6b"
  heart: "#f05a4f"
  ink: "#1a1f23"
  stone: "#b6bcad"
  dirt-layer: "#2a1b13"
  stone-layer: "#2a2e33"
  deep-layer: "#1c1b22"
  bedrock-layer: "#0f0f13"
typography:
  display: { fontFamily: "Bungee, Impact, sans-serif", fontWeight: 400 }
  body: { fontFamily: "Atkinson Hyperlegible Next, sans-serif", fontSize: "1.0625rem", lineHeight: 1.6 }
  mono: { fontFamily: "Atkinson Hyperlegible Mono, monospace" }
---

# Design: the Monkey SMP site

The page is the world. It opens in the sky over spawn, passes the market and the way out, goes underground, and ends
on bedrock. Everything on it is this server's: the spawn in the pictures is the one you stand in, the prices are the
shop's, the map is the season's. If a section could sit on another server's site unchanged, it isn't done.

The mood is a caper. A small masked monkey has somebody's heart under its arm, and it isn't sorry. It shows up three
times at most: running off at the top, sitting on bedrock at the bottom, and shrugging on the page that isn't there.

## The front page

| Depth | Section | What carries it |
| --- | --- | --- |
| Sky | The hook, the address, the countdown | The spawn, painted (`spawn`, `spawn-tall` on a phone), and the thief |
| Ground | The market | The auction house, and a price board with what the shop really pays (`content/prices.json`) |
| Ground, dusk | The gate | The monkey's mouth, and three buttons that show what lifesteal does to ten hearts |
| Dirt | The season | The border on a map, a week at a time (`content/season.ts`) |
| Stone | How to join | Two signs, Java and Bedrock |
| Deepslate | Rules, the store, questions, the kit | Words |
| Bedrock | The footer | The address again, and the thief |

Each underground layer starts with a ragged row of its own blocks (`img/strata-*.png`). On a wide screen a small gauge
on the right says how deep you are, from Y 94 to Y -64.

## Pictures

- **Painted:** `marketing/art/` renders the spawn build itself (`tools/spawn.py`, the grid the data pack places) with
  our own block textures in Blender. Change the build and render again; never draw a place that isn't in the game.
- **In game:** the gallery is stills from the real server and a real client (`marketing/film/`), and says so.
- No stock, no Mojang art outside of plain screenshots, no picture of something the server doesn't have.

## Colour

- **Gold is money and action.** A gold fill can always be pressed. Prices are gold text.
- **Heart red is hearts and PvP,** and nothing else, so red always means you can lose one.
- **Stone is reference:** the address plaque and the two join signs, in ink on stone.
- Each layer of ground sets its own background, line and secondary text colour; the rest is shared.

## Type

- **Bungee** for headings, the countdown, prices and dates in the season. It is a sign painter's face: loud, square and
  readable at any size, which the pixel face before it wasn't. Capitals only, so headings stay short.
- **Atkinson Hyperlegible Next** for everything you read, and its Mono for addresses and commands.
- The logo keeps its hand-drawn pixel letters. No other text is set in pixels.

## Objects

- Buttons, plaques, slots and cards are flat blocks with a two pixel outline, a stepped corner and one bevel
  (`--frame-*`). Nothing is rounded, blurred or glowing.
- Lists are rows between lines, not cards. A box means it can be pressed or it is a sign.
- The address and the store dock at the bottom of the screen once the page's own address has scrolled away.

## Movement

Things move the way blocks do, in steps: digits drop into the countdown, list items drop into place, the border jumps
to its next size. The thief hops, and runs off as you scroll. All of it stops for people who ask for less motion, and
the page reads in full without JavaScript.

## Words

Say what happens, with the number. "A diamond sells for $100", not "a thriving economy". Second person, short
sentences, the odd joke at the thief's expense. No slogans the rulebook doesn't back up: hearts, claims, prices and
dates come from `docs/relaunch/` and change there first.

## Staff page
Not part of `site/`: a React app in `staff-ui/` (Vite, Tailwind, the site's tokens and pixel frames), built into
`deploy/staff/` and served by Caddy behind a login, under a policy that allows no inline script or style, so every
look is a class (`staff-ui/README.md`). A tool for a quick look, so it keeps the ground, faces and frames and drops the
show: no placed blocks, no gallery. One word in the display face says how the server is, with the sentence that
explains it. Under it the Status tab is a dashboard: a row of cards (players, ticks a second, memory, disk, off-site
backups, uptime), each with its 24-hour line where the history has one, then the charts (crashes as coral lines,
stalls as amber ticks, the players' peak as a square), an hour-by-day heatmap, the problems on one 24-hour axis,
player cards with a pixel head drawn from the name (no skin service: the policy allows this site's images only), and
the staff's actions this week. Every chart is SVG with attributes, never a style attribute. The numbers use the body face, not the display face:
at this size the display face's 2 reads as an 8. Gold fills only what can be pressed to do something: the chosen time range and the main step of a view.

On a desktop the tabs are a rail on the left, in the shade colour, each with its icon, the open one filled gold; on a
phone they are one row of words under the header that scrolls sideways, with a bone bar under the open one, and the
header shows the monkey alone. The header stays at the top of every tab: it repeats the status word and its mark, so
the server's state is in view while you work in another tab, and holds the account menu (two-step login, password,
email, log out). The tabs are ordered by job: watching (Status, Players, Console, Reports), running (Server, Settings,
Mods, Mod settings, Files), then Users for owners. Each tab is panels in the site's framed blocks: a headline in the
display face, a line on what the tab does, then one panel per job, two side by side where the screen is wide. The
login, reset and confirm pages are one framed card under the leaf header, with the monkey above it.

A button that takes something away (stop, restart now, kick, ban, remove, delete, reset) has a coral outline and
coral text, never a gold fill, and always asks first. Messages come in three kinds, each with its own mark: a
warning is ink on bone with a triangle, an error has a coral outline with an octagon, and a note that something was
done is leaf with a tick.

The only status colours in the system live here: green for good, amber `#f0a13c` for busy, coral `#ff8675` for slow.
Each always comes with its word and its own pixel shape (filled square, triangle, octagon; a hollow square for offline,
with a dot when it can't tell). The chart lines are their own colours, never the status ones: Average `#c2871a` and P95
`#49a36e`, checked for colour blindness against the panel `#0e3122`, or `#b3dcbf` for a single line. Text stays bone and
sage; the colour is on the line and on the small swatch beside its label. Times without a reading are shaded and the
line breaks over them rather than drawing through. The same numbers are there as a table.
