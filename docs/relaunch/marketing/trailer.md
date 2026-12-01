# Season 1 trailer brief

Draft for Lorenzo. A 45-second trailer (cut-downs at 30 s and 15 s), for YouTube, the site, and TikTok and Shorts
as 9:16 crops. The old trailer (`marketing/trailer.py`) is built from modded footage, so this needs new footage from
the closed beta (late January).

## The job

In 45 seconds a viewer should know: it's **free**, it's an **economy SMP with lifesteal**, **Java and Bedrock**, and
**Season 1 starts 30 January**. Every shot shows one of those, or a reason to care about one.

## Tone and look

Fast, playful, a little sly. Bright daylight footage, gold and heart red in the text cards (brand.md). Text on
screen does the talking; no voice-over needed. Music: an upbeat track with a hard drop at the first heart steal.
`marketing/music.py` made the last one; anything else needs a licence you hold.

## Shot list

Updated 1 Dec 2026 for the 30 Jan launch and the Season 1 calendar (`docs/relaunch/season-1.md`). "Drawn" shots
reuse the teaser's art (`marketing/season1/teaser.py`) and need no footage. Every other shot is filmed on the beta
server, 18 to 27 Jan; the takes are in `docs/relaunch/launch-kit/recording.md`.

| # | Time | Shot | On-screen text | Where it comes from |
| --- | --- | --- | --- | --- |
| 1 | 0:00-0:03 | Black. A pixel heart beats twice, then a monkey's hand snatches it. | (none) | Drawn: the teaser's opener |
| 2 | 0:03-0:06 | Dawn on a fresh world, players spawning in together, empty inventories. | EVERYONE STARTS BROKE | Beta, day 1 (18 Jan), the first group join |
| 3 | 0:06-0:10 | Quick cuts: mining diamonds, a crop farm harvest, a mob grinder. | GRIND | Beta, any session |
| 4 | 0:10-0:14 | The /shop menu selling a stack, coins counter ticking up. | SELL | Beta, any session |
| 5 | 0:14-0:18 | The auction house, a bid war, a player outbid at the last second. | TRADE | Beta, staged with 3 testers |
| 6 | 0:18-0:20 | A player in a big base counting chests, smug. | GET RICH | Beta, late (a base needs a few days) |
| 7 | 0:20-0:22 | The same player steps outside the safe zone. A shadow behind them. | ...THEN LEAVE THE SAFE ZONE | Beta, staged |
| 8 | 0:22-0:28 | The drop: a fast fight, a kill, the heart flies to the attacker, hearts bar grows. | STEAL HEARTS | Beta, staged (protection off for both players) |
| 9 | 0:28-0:31 | Split screen: a phone (Bedrock UI) and a PC (Java UI) in the same fight. | JAVA + BEDROCK. NO MODS. | Beta, needs a Bedrock tester on a phone |
| 10 | 0:31-0:36 | King of the Hill or a Supply Drop (weeks 2 and 8): players race to the spot from every side. | NEW EVENTS EVERY WEEK | Beta, staged run of the event |
| 11 | 0:36-0:40 | The border closing in, the Edgewalker rising at the edge, a final crowd fight. | EVERY SEASON ENDS | Beta, staged finale rehearsal |
| 12 | 0:40-0:45 | End card: logo, monkey holding the heart. | FREE TO PLAY · SEASON 1 · SAT 30 JAN · (the Java address) | Drawn: the teaser's end card |

Cut-downs: 30 s drops shots 3, 6 and 10. 15 s is shots 1, 2, 8, 9 and 12.

The end card shows whichever Java address is live when it's rendered: `playmonkeysmp.com` once its DNS record
exists (`docs/relaunch/launch-kit/domain.md`), otherwise `monkeysmp.lscaturchio.xyz`.

## When it goes out

The research (`docs/relaunch/research-top-servers.md`, item 8) says a trailer about two weeks before launch. Beta
footage can't land before about 23 Jan, so the trailer goes out about 25 Jan, five days out. The drawn teaser
(no footage needed) fills the two-weeks-out slot: re-render it with the 30 Jan date and the new address and post it
around 16 Jan, once the handles exist. If an earlier trailer matters more, shots 3 to 8 can be staged sooner on a
private test copy of the relaunch build with two or three friends, and only shots 2, 9 and 11 wait for the beta.

## Filming notes

- Film on the beta server with real players where you can; where it's staged, say so in the description, as the
  old trailer's notes did.
- Bedrock footage needs a phone or tablet capture; it's the shot that sells crossplay, so get a clean one.
- Hide coordinates, real player names in chat (unless they agree), and the F3 screen.
- No Mojang logo or the word "Minecraft" in a way that suggests it's official, and nothing cape-like on the end card.
- Export 1920 x 1080 at 30 fps for YouTube and the site, and a 1080 x 1920 vertical crop for TikTok and Shorts with
  the text cards moved into the safe area away from the app buttons.
