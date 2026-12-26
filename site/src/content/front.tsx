import type { ReactNode } from "react";
import type { ItemName } from "@/components/item";
import { ConfigLink } from "@/components/links";
import { config } from "@/lib/config";

// The front page's lists, as data: the page (src/app/page.tsx) lays them out. Season 1 relaunch copy, 30 Jan 2027
// (docs/relaunch/marketing/brand.md has the voice and the taglines).

/** The game the server runs (Paper). Older Java clients join through ViaVersion. */
export const GAME = "Minecraft Java 26.2";

/** The address Bedrock players type. Bedrock can't follow the SRV record Java uses (config.json's ADDRESS), so it
 * needs the A record that SRV points at, and Geyser's port. */
export const BEDROCK_ADDRESS = "play.monkeysmp.lscaturchio.xyz";
export const BEDROCK_PORT = 19132;
/** False until tools/bedrock_address.py set gives the Bedrock tunnel's name: the pages say it is coming instead. */
export const BEDROCK_READY = false;

/** How long Season 1 runs, in weeks (docs/relaunch/season-1.md). */
export const SEASON_WEEKS = 10;

/** The rest of how it plays (#world), after the market and the gate. */
export const features: { item: ItemName; title: string; text: ReactNode }[] = [
  {
    item: "clock",
    title: "3 hours to settle in",
    text: "Your first 3 hours of play time are protected: nobody can hurt you, and you can't hurt them. The clock "
      + "stops when you log off.",
  },
  {
    item: "banner",
    title: "Claims stop thieves, not fights",
    text: <>Mark two corners with a golden shovel and nobody can break in or open a chest. PvP stays on inside, so
      keep a sword by the door. <a href="/guide/claims">How claims work</a>.</>,
  },
  {
    item: "map",
    title: "Phone, console or PC",
    text: config.MAP_URL
      ? <>Java and Bedrock play in the same world. Nothing to install, and
        the <ConfigLink to="MAP_URL">live map</ConfigLink> opens in your browser.</>
      : <>Java and Bedrock play in the same world, and there&apos;s nothing to install.</>,
  },
];

/** The gallery (#gallery): stills from the game, img/<name>-800.webp and -1600.webp (marketing/film). */
export const shots: { name: string; alt: string; caption: string }[] = [
  { name: "in-game-plaza", caption: "The plaza at spawn. No PvP here.",
    alt: "The spawn plaza in Minecraft: market stalls, a pool with a red heart over it and a stone monkey's head behind" },
  { name: "in-game-tree", caption: "The Heart Tree. You can climb it.",
    alt: "A huge jungle tree with two wooden decks and a staircase round its trunk, lanterns in its leaves" },
  { name: "in-game-shop", caption: "The server shop. Hover to see what it pays best for.",
    alt: "The server shop's menu open in Minecraft, with Ores picked out: pays best for netherite scrap, $600" },
  { name: "in-game-gate", caption: "The way out, just after sunset.",
    alt: "The monkey gate at dusk: a stone monkey's head with lit eyes, and a red road through its open mouth" },
];

/** What the cosmetic store sells (#store). Prices come with the store itself, which isn't open yet. */
export const cosmetics: { name: string; text: string }[] = [
  { name: "Supporter ranks", text: "Monthly: a chat colour, tag, title and particles, plus a role in the Discord." },
  { name: "Season pass", text: "A cosmetic track you unlock by playing the season, on top of the free track." },
  { name: "One-offs", text: "Pets, particle trails, death effects and chat tags." },
];

/** Questions (#faq). */
export const faq: { q: string; a: ReactNode }[] = [
  {
    q: "Is it really free?",
    a: "Yes. The store only sells cosmetics. You can't buy money, hearts or gear, and nothing in it helps you fight, "
      + "earn or build.",
  },
  {
    q: "Can I play on Bedrock, console or phone?",
    a: <>Yes. Bedrock players on phones, consoles and Windows join the same world as Java players: add a server with
      {BEDROCK_READY
        ? <>the address <code>{BEDROCK_ADDRESS}</code> and port <code>{BEDROCK_PORT}</code></>
        : <>the address that goes up on this page before the beta</>}. Consoles don&apos;t let you
      add a server directly, so <ConfigLink to="DISCORD_INVITE">ask in the Discord</ConfigLink> how to get in.</>,
  },
  {
    q: "Do I need mods? Which version?",
    a: `No mods. The server runs ${GAME}, and older Java versions can join too. You can keep your own `
      + "performance mods and shaders on Java if you like.",
  },
  {
    q: "What happens when I lose all my hearts?",
    a: <>You&apos;re out for 24 hours, then you&apos;re back with 3. A friend can bring you back sooner with a Revive
      Beacon, and on two Saturdays staff bring everyone back. Your base stays yours the whole
      time. <a href="/guide/hearts">More on hearts</a>.</>,
  },
  {
    q: "What carries over between seasons?",
    a: "Your season titles and your cosmetics. Items, money, bases and hearts reset with the world.",
  },
  {
    q: "I played Season I on the modded server.",
    a: <>Thank you. Every Season I player gets a Founder cosmetic on the new server and an invite to the closed beta
      in late January. Watch <ConfigLink to="DISCORD_INVITE">the Discord</ConfigLink> for it.</>,
  },
  {
    q: "I'm under 18.",
    a: "Welcome. Ask a parent or guardian before buying anything in the store. The server and the Discord are "
      + "moderated all-ages spaces.",
  },
  {
    q: "How do I bring friends?",
    a: "Send them the address. Once the store is open, a friend who names you and plays for three days earns you "
      + "both a cosmetic; the details come with the store.",
  },
];
