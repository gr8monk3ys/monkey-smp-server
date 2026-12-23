// Season 1 on the front page (#season), a week to a line. Keep it in step with docs/relaunch/season-1.md, the guide's
// week-notes.mdx and tools/season_ics.py.

/** The border's width in blocks: `from` it at the week's event, `border` after it. */
export type Week = { title: string; text: string; border: number; from?: number };

export const weeks: Week[] = [
  { title: "Launch", border: 6000,
    text: "Spawn and the market open at 5 PM. Everyone walks out with 10 hearts and $0." },
  { title: "King of the Hill", border: 6000,
    text: "Hold the hill outside spawn longest over one hour. Hearts are at stake, as everywhere." },
  { title: "The border opens", border: 8000, from: 6000, text: "2,000 more blocks of land nobody has touched." },
  { title: "Dragon Night", border: 8000,
    text: "Everyone who is out of hearts comes back at 6. The End opens at 7." },
  { title: "Base of the Week", border: 8000, text: "Staff tour claimed bases and judge them. No PvP stakes." },
  { title: "The Edgewalker", border: 10000, from: 8000, text: "The border opens again, and a boss rises on the new edge." },
  { title: "King of the Hill II", border: 10000,
    text: "The last Revival Night, then the hill again. Season 2's date is announced." },
  { title: "A guarded chest", border: 10000, text: "An announced spot, a guard, and Crafted Hearts inside." },
  { title: "The closing", border: 3000, from: 10000, text: "All week the border closes in, 7,000 blocks of it." },
  { title: "The finale", border: 256, from: 3000,
    text: "Teams of up to four, one ring 256 blocks wide, two hours. Then the world locks." },
];
