import type { ReactNode } from "react";
import { ConfigLink } from "@/components/links";
import type { Pack } from "@/lib/live";

// Commands by rank: /guide/commands lists the ranks, and each rank with an `id` has its own page,
// /guide/commands/<id> (pages.ts lists them). Each rank can do everything the ranks above it can.
// A row or group with a `pack` shows only while that data pack runs on the live server (live-packs.json).
// Season 1's commands come from its plugins: docs/relaunch/economy.md, lifesteal.md and staff-guide.md, and the
// LuckPerms groups in package/monkey/defaults/plugins/LuckPerms.

/** A rank in the summary at the top; `id` links it to its own commands below. */
export const ranks: { name: string; id?: string; does: string }[] = [
  { name: "Player", id: "players", does: "Play, claim land, buy, sell and trade, and wear the cosmetics you've unlocked." },
  {
    name: "Supporter", id: "supporters",
    does: "Ember, Banner or Crown: a chat prefix and colour, and more cosmetics. Nothing that helps in a fight or "
      + "makes money.",
  },
  {
    name: "Builder",
    does: "A player staff trust to build spawn, the market and event areas, with WorldEdit, creative and fly only "
      + "while they build.",
  },
  {
    name: "Moderator", id: "moderators",
    does: "Warns, mutes, kicks and bans; watches quietly; looks into claims, hearts and cheat alerts.",
  },
  { name: "Admin", id: "admins", does: "Everything: hearts, revives, claims, ranks, and the server's own commands." },
];

/** One row: a command (set in mono), a key, or a few words, and what it does. */
export type Command = ({ code: string } | { kbd: string } | { term: string }) & { does: ReactNode; pack?: Pack };

/** A group of rows under a heading; `note` comes between the heading and the rows, `text` stands instead of
 * rows. */
export type Group = { heading?: string; note?: ReactNode; text?: ReactNode; cmds?: Command[]; pack?: Pack };

export type Role = { id: string; intro: ReactNode; groups: Group[]; after?: ReactNode };

export const roles: Role[] = [
  {
    id: "players",
    intro: <>Bedrock has no tab completion, so here is every command you&apos;ll need. Fill in the parts in{" "}
      <code>&lt;angle brackets&gt;</code> yourself.</>,
    groups: [
      {
        heading: "Getting around",
        note: "None of these work for 20 seconds after a hit.",
        cmds: [
          { code: "/spawn", does: "Back to spawn, a safe zone." },
          { code: "/sethome", does: "Sets your home where you stand." },
          { code: "/home", does: "Takes you home. Costs $10." },
          { code: "/tpa <player>", does: "Asks to teleport to a player. Costs $25." },
          { code: "/tpahere <player>", does: "Asks a player to teleport to you. Costs $25." },
          { code: "/tpaccept", does: <>Accepts a teleport request; <code>/tpdeny</code> turns it down.</> },
        ],
      },
      {
        heading: "Money",
        cmds: [
          { code: "/bal", does: <>Your balance. <code>/baltop</code> shows the richest players.</> },
          { code: "/pay <player> <amount>", does: "Sends money, $1 or more, with no fee." },
          { code: "/shop", does: "The server shop: buy blocks, farm goods, redstone and tools, or sell to it." },
          { code: "/sellall inventory", does: "Sells everything in your inventory the shop buys." },
          { code: "/sellgui", does: "A menu to drop items into and sell." },
          { code: "/ah", does: "Browses the auction house." },
          { code: "/ah sell <price>", does: "Lists what's in your hand. 1% to list, 5% when it sells; five listings each." },
          { code: "/ah search <text>", does: "Finds listings by name." },
          { code: "/ah collect", does: "Picks up what you bought, and listings that came back unsold." },
        ],
      },
      {
        heading: "Hearts and combat",
        cmds: [
          { code: "/withdrawheart", does: "Turns hearts above the starting 10 into Heart items, to keep or give away." },
          { code: "/newbie disable", does: "Ends your new-player protection now. There's no getting it back." },
        ],
      },
      {
        heading: "Claims",
        cmds: [
          { term: "Golden shovel", does: "Right-click two corners to claim the land between them." },
          { term: "Stick", does: "Right-click to see claim borders near you." },
          { code: "/trust <player>", does: "Lets a player build and open everything in the claim you stand in." },
          { code: "/containertrust <player>", does: "Lets a player open chests and other containers, but not build." },
          { code: "/accesstrust <player>", does: "Lets a player use doors, buttons and beds." },
          { code: "/untrust <player>", does: "Takes any of those back." },
        ],
      },
      {
        heading: "Chat and looks",
        cmds: [
          { code: "/msg <player> <message>", does: <>A private message; <code>/r</code> answers the last one. Works in combat.</> },
          { code: "/uc menu", does: "Your cosmetics: pets, particle effects, death effects and arrow trails you've unlocked." },
          { code: "/tags", does: "Picks the chat tag shown before your name." },
        ],
      },
      {
        heading: "On the web",
        cmds: [
          {
            term: "The live map",
            does: <>The world in your browser, without players or claims: <ConfigLink to="MAP_URL">open it</ConfigLink>.</>,
          },
          {
            term: "The store",
            does: <>Cosmetics only, never money, hearts or gear: <ConfigLink to="STORE_URL">the store</ConfigLink>.</>,
          },
        ],
      },
    ],
  },
  {
    id: "supporters",
    intro: <>Nothing to type: your rank&apos;s prefix and chat colour show by themselves, and its cosmetics show up
      in <code>/uc menu</code> and <code>/tags</code>. Every rank is cosmetic only.</>,
    groups: [{
      heading: "What each rank adds",
      note: "Each rank includes everything in the one before it.",
      cmds: [
        {
          term: "Ember",
          does: "An orange [Ember] prefix, chat colour, 3 pets, 3 particle effects, 2 arrow trails, 3 chat tags and a "
            + "Discord role.",
        },
        {
          term: "Banner",
          does: "A blue [Banner] prefix, 11 pets, 9 particle effects, 3 death effects, 7 arrow trails and 8 chat tags.",
        },
        {
          term: "Crown",
          does: "A gold [Crown] prefix, 21 pets, 16 particle effects (Angel Wings and the halos among them), 5 death "
            + "effects, 22 arrow trails and 12 chat tags. A Crown supporter names one landmark each season.",
        },
      ],
    }],
    after: "No rank changes the shop, the auction house, hearts or claims. The Monkey Pass is separate: a free track "
      + "for everyone and a premium track from the store, both filled by playing the season.",
  },
  {
    id: "moderators",
    intro: <>Every punishment names the rule and the length in its reason, and goes in the punishment log. Times
      look like <code>30m</code>, <code>1h</code> or <code>7d</code>.</>,
    groups: [
      {
        heading: "Punishments, in the rules' order",
        cmds: [
          { term: "Warn", does: "A chat message naming the rule, then a line in the punishment log." },
          { code: "/mute <player> <time> <reason>", does: "No chat for a while." },
          { code: "/kick <player> <reason>", does: "Out of the server, free to come back." },
          { code: "/tempban <player> <time> <reason>", does: "A ban for a set time." },
          { code: "/ban <player> <reason>", does: <>For good. Add <code>/banip</code> for ban evasion.</> },
          { code: "/unban <player>", does: "Lifts a ban, for an appeal that's upheld." },
        ],
      },
      {
        heading: "Looking into it",
        note: "For investigations only, never to help yourself or friends.",
        cmds: [
          { code: "/vanish", does: "Hides you from players until you run it again." },
          { code: "/invsee <player>", does: <>Looks into a player&apos;s inventory; <code>/enderchest &lt;player&gt;</code> their ender chest. Look only.</> },
          { code: "/seen <player>", does: <>When they were last on, and other accounts on their address. <code>/whois</code> has more.</> },
          { term: "Grim's alerts", does: "Cheat flags show in your chat by themselves. One alert is not proof: watch first." },
          { code: "/pvpinfo <player>", does: "Whether a player is in combat." },
          { code: "/lifestealz hearts get <player>", does: "How many hearts a player has." },
          { code: "/ignoreclaims", does: "Lets you look inside claims. Run it again when you're done." },
          { code: "/claimslist <player>", does: "A player's claims." },
          { code: "/spark tps", does: <>Server lag; <code>/spark healthreport</code> for more.</> },
        ],
      },
    ],
    after: "Staff play by the same rules on their own accounts: no heart bypass, fly, god mode, items or claim "
      + "blocks. There's no block log yet, so griefing can only be put right by hand.",
  },
  {
    id: "admins",
    intro: <>Every moderator command, plus the server&apos;s own. Admins who play on their own account get no heart,
      combat or anti-cheat exemptions.</>,
    groups: [
      {
        heading: "Hearts and claims",
        cmds: [
          { code: "/lifestealz hearts set <player> <n>", does: <>Fixes hearts (also <code>add</code> and <code>remove</code>). Log why.</> },
          { code: "/revive <player>", does: <>Brings an eliminated player back. <code>/revive *</code> on Revival Night.</> },
          { code: "/deleteclaim", does: "Deletes the claim you stand in." },
          { code: "/spark profiler", does: "Profiles the server, to find what lags it." },
        ],
      },
      {
        heading: "People",
        cmds: [
          {
            code: "/lp user <player> parent add moderator",
            does: <>Makes them a moderator. <code>parent remove moderator</code> takes it back.</>,
          },
          {
            code: "/lp user <player> parent add builder",
            does: "Only while they build spawn, the market or event areas.",
          },
        ],
      },
      {
        heading: "The season",
        note: "Typed once each, in the new world.",
        cmds: [
          { code: "/function monkey:catchup/on", does: "Turns on the late joiners' starter kit, any time before week 4." },
          { code: "/function monkey:rules/launch", does: "At the launch time: PvP and the Nether open." },
          { code: "/function monkey:rules/open_end", does: "On Dragon Night: the End opens." },
        ],
      },
    ],
  },
];
