import { type Pack, running } from "@/lib/live";

// The guide's pages, in reading order: the sidebar lists them under these headings, and each page links to the
// one before and after it. A page with a `pack` is about that data pack's feature: while the pack isn't running
// (site/live-packs.json) the page still builds, saying so, but the sidebar and the pager leave it out.

export type GuidePage = { href: string; title: string; description: string; pack?: Pack };

const everySection: { title: string; pages: GuidePage[] }[] = [
  {
    title: "Start here",
    pages: [
      {
        href: "/guide", title: "Your first hour",
        description: "What happens when you join Monkey SMP: 10 hearts and $0, 3 hours of protection, the safe "
          + "zones, your first claim and your first sale.",
      },
      {
        href: "/guide/hearts", title: "Hearts and lifesteal",
        description: "How hearts work on Monkey SMP: a kill steals one, what costs nothing, heart items, combat, "
          + "and getting back in after you run out.",
      },
      {
        href: "/guide/claims", title: "Claims and teams",
        description: "Claiming land with a golden shovel, trusting friends, what a claim protects and what is fair "
          + "game outside one, and teams for the finale.",
      },
      {
        href: "/guide/money", title: "Money, shop and auction house",
        description: "Making money on Monkey SMP: selling to the server shop, the auction house and its fees, "
          + "paying other players, and what money can't buy.",
      },
      {
        href: "/guide/rules", title: "The full rulebook",
        description: "Monkey SMP's Season 1 rulebook: every numbered rule, the punishment ladder, and appeals.",
      },
    ],
  },
  {
    title: "The season",
    pages: [
      {
        href: "/guide/week", title: "The week and the season",
        description: "Monkey SMP's Season 1, week by week: the Saturday events, the border opening, Revival "
          + "Nights, the finale, and what carries over to Season 2.",
      },
    ],
  },
  {
    title: "Commands",
    pages: [
      {
        href: "/guide/commands", title: "Ranks",
        description: "Every rank on Monkey SMP, from player to admin, and what each can do.",
      },
      // One page per rank in commands.tsx's `roles`, by id; the titles live here. commands/[rank]/page.tsx fails
      // the build when the two lists differ.
      ...Object.entries({
        players: "Players", supporters: "Supporters", moderators: "Moderators", admins: "Admins",
      }).map(([id, title]) => ({
        href: `/guide/commands/${id}`, title,
        description: `Every command ${title.toLowerCase()} can use on Monkey SMP, a free economy and lifesteal `
          + "server, and what each one does.",
      })),
    ],
  },
  {
    title: "Discord",
    pages: [
      {
        href: "/guide/discord", title: "Monkey SMP on Discord",
        description: "What the Monkey SMP Discord is for: the week's announcements, tickets for reports and "
          + "appeals, and registering a finale team.",
      },
    ],
  },
];

/** Every page the guide builds, shown or not (the sitemap lists them all). */
export const allPages = everySection.flatMap((section) => section.pages);

/** The sidebar's sections: the pages whose pack runs. */
export const sections = everySection
  .map((section) => ({ ...section, pages: section.pages.filter((p) => !p.pack || running(p.pack)) }))
  .filter((section) => section.pages.length);

/** The pages the sidebar and the pager show, in reading order. */
export const pages = sections.flatMap((section) => section.pages);

/** The ids of the per-rank command pages (/guide/commands/<id>), in reading order. */
export const rankIds = allPages.flatMap((p) => p.href.match(/^\/guide\/commands\/([^/]+)$/)?.[1] ?? []);

export function guidePage(href: string): GuidePage {
  const found = allPages.find((p) => p.href === href);
  if (!found) throw new Error(`No guide page at ${href}`);
  return found;
}
