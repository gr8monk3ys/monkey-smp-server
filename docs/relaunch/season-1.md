# Season 1 (relaunch): the plan

Ten weeks, from the launch on **Saturday 30 January 2027** to the finale on **Saturday 3 April 2027**,
then an off-week and Season 2 on **Saturday 10 April**. (Moved up a week from 6 February on 30 November
2026: the launch is now the Saturday after Season I's finale.) Every season after follows the same shape in 8 to
10 weeks. Times are Pacific; Saturday events start at **6 PM Pacific (9 PM Eastern)**. US clocks go
forward on Sunday 14 March, which moves nothing in Pacific time.

`tools/season_calendar.py` has these dates as `RELAUNCH`, `RELAUNCH_FINALE` and `RELAUNCH_NEXT`. Its `SEASON`
stays on the modded Season I, which the live server's timers read, until the release that switches the tools to
Paper after that season's finale on 23 January 2027. The tool counts the launch weekend as week 0, so its week N
is week N+1 in the table below.

## The calendar

| Week | Saturday | Event | Also |
| --- | --- | --- | --- |
| 1 | 30 Jan | **Launch, 5 PM.** Spawn and the market open. The world border is 6,000 wide; the End is closed. | Everyone starts with 10 hearts and 3 hours of newbie protection. |
| 2 | 6 Feb | **King of the Hill I.** Hold the hill outside spawn for the most time over an hour. | |
| 3 | 13 Feb | **The border opens** to 8,000 at 6 PM. | |
| 4 | 20 Feb | **Revival Night I** at 6 PM, then **Dragon Night**: the End opens at 7 PM. | Late-joiner catch-up turns on (below). |
| 5 | 27 Feb | **Base of the Week**: staff tour and judge claimed bases. No PvP stakes. | |
| 6 | 6 Mar | **The border opens** to 10,000, and **the Edgewalker** rises at the new edge. | |
| 7 | 13 Mar | **Revival Night II**, then **King of the Hill II**. Season 2's date is announced, 4 weeks ahead. | Last revival by staff this season. Clocks go forward Sunday. |
| 8 | 20 Mar | **Supply Drop**: a guarded chest at an announced spot, with Crafted Hearts inside. | |
| 9 | 27 Mar | **The closing.** The finale's details are posted, and over the week the border shrinks from 10,000 to 3,000. | Revive Beacons and the 24-hour return still work; staff revive no one. Easter is Sunday 28 March. |
| 10 | 3 Apr | **The finale** (below). The world locks after it. | |
| | 4 to 9 Apr | **Off-week**: the world download goes up, the finale video goes out, the Season 2 vote, a creative night. | |
| | 10 Apr | **Season 2 opens.** | |

- **Say the end date on day one:** Season 1 ends with the finale on Saturday 3 April 2027. It's in the
  launch announcement, the welcome message and the website from the start, so nobody is surprised by a reset
  and creators can plan a story around it.
- **Event rewards** are Crafted Hearts (they only work below 15, so they can't crown anyone) and
  cosmetics. Money prizes are the economy's call.
- **King of the Hill:** a small capture area outside the safe zone; the player with the most time on it
  wins. Hearts are at stake as everywhere. The events pack runs it (`monkey:events/koth/...`, from
  `tools/events.py`): a boss bar, a sidebar of seconds held, and the winner named at the end. Every event's run
  sheet is in `staff-guide.md`, "Event nights".

## The finale

1. **6 PM:** chat warns that the border closes in 10 minutes.
2. **6:10 PM:** the border shrinks from 3,000 to 256 around the finale monument, over 40 minutes. Players
   outside take border damage.
3. **6:50 PM:** the last hour. The border holds at 256. Every second, each team scores a point for each of its
   members within 24 blocks of the monument. Kills still move hearts; eliminated players stay out.
4. **7:50 PM:** the team with the most points wins (a solo player is a team of one). A tie goes to the team
   with the most hearts between its members still in, which staff check.
5. The champion gets the season's champion title and cosmetic, which carry into Season 2.

- **It's filmed.** A staff member records the finale in spectator mode from above the ring, and the brand
  team cuts a recap video for the off-week. Players are told in the finale announcement that it's being filmed.
- **Nobody comes back during it.** Revive Beacons and the 24-hour return stop at 6 PM; eliminated players stay
  out until Season 2.
- **The world download:** once the world is locked, staff publish it (spawn, the market and the finale ring,
  with player bases as they stood) for anyone to explore. Nothing in it identifies players beyond their builds
  and signs.

### Teams, the finale and the boss on Paper

The finale and the border boss (`tools/finale.py`, `tools/boss.py`) are datapacks, which Paper still runs. They
score by team, the scoreboard `st.team`, not by the modded season's factions:

- **Registering a team:** players register a team of up to 4 by ticket before week 9. Staff give each member
  the same number below 100, `scoreboard players set <name> st.team <n>`, and note it on the ticket. No team
  plugin.
- **Everyone else is a team of one:** the first time a player without a number counts at the monument, the
  finale gives them the next number from 100 up.
- **The boss's kill** is announced with the player and, if they have a team number, their team's members.
- `python3 tools/finale.py result WORLD` reads the winner and each team's members after the close.

Still to do before week 3, in `tools/border.py` (which the platform PR also changes): its `ACTS` at 8,000 in
week 3 and 10,000 in week 6, and a step for the week 9 shrink to 3,000, since acts only ever grow the border.
Vanilla `/worldborder` works on Paper over RCON as before.

### The faction packs, and two modded-season packs, start switched off

Season 1 has no factions, so the three packs built for them start **off** in the new world (decided 30 November
2026): `monkey-standings` (weekly faction standings, bounties, the wanted board and diplomacy), `monkey-outposts`
and `monkey-sieges`. Two packs from the modded season start off too: `monkey-no-netherite-armor` (Season I's rule 24,
which the relaunch doesn't have) and `monkey-armor-repair` (diamonds repairing netherite armor, only there for
Strength SMP's Armor power). The package's `server.properties` lists all five in `initial-disabled-packs`, which
Minecraft reads once, when it makes the world; the smoke test checks they are the only packs left off, and
`site/live-packs.json` marks them off so the site doesn't sell them. Staff can turn one on later without a restart, for example
`monkey rcon "datapack enable \"file/monkey-outposts\""` (and `datapack disable` to turn it off again); add a line
to the player changelog when one comes on.

## Late joiners

- **From week 4:** newbie protection rises from 3 to 8 hours. Staff set `Newbie Protection.Time` to `28800`
  in `PvPManager/config.yml` and run `/pvpmanager reload`.
- **A starter kit on first join**, from week 4: iron tools and sword, 24 cooked beef, 32 torches and a bed
  (`tools/catchup.py`, in the rules pack). It ships off: staff run `function monkey:catchup/on` once, any time
  before week 4.
- **Hearts don't change**: a late joiner starts with 10 like everyone. Crafted Hearts and Revival Nights
  are the catch-up for hearts.
- Claim blocks build up with play time as for everyone; staff don't hand them out.

## What resets and what carries over

| Resets every season | Carries over |
| --- | --- |
| The world and the border | Cosmetics: titles, tags, the season badge, the champion cosmetic |
| Hearts, heart items, revives | Permanent bans |
| Items, money, shops | |
| Claims and claim blocks | |
| Warnings and temporary bans | |

What paid ranks keep between seasons is set by the store's terms, not here.

## Running the week

- **Monday:** post the week's event in game and on the Discord.
- **Saturday, 30 minutes before:** remind in game; check spark for lag before the event starts.
- **Revival Nights:** `staff-guide.md`, "Revival Night".
- **Border changes:** announce 24 hours ahead and again at the moment it moves.
