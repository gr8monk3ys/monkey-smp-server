// A week on the server (/guide/week): one row per day that has something on, Monday to Sunday. Times are
// Pacific. Keep it in step with docs/relaunch/season-1.md ("Running the week") and tools/season_ics.py.
// A line with a `pack` shows only while that data pack runs (site/live-packs.json), and a day with no line left
// isn't shown.
import { type Pack, running } from "@/lib/live";

export type Day = {
  name: string;
  /** "omens" sets the row in the shade (guide.css). */
  place?: "omens";
  lines: { at?: string; text: string; quiet?: boolean; pack?: Pack }[];
};

const days: Day[] = [
  { name: "Monday", lines: [{ text: "This week's event is posted in game and on the Discord." }] },
  {
    name: "Tuesday to Friday",
    lines: [{ text: "Mine, build, trade and raid. The shop and the auction house never close.", quiet: true }],
  },
  {
    name: "Saturday",
    lines: [
      { at: "5:30 PM", text: "A reminder in game.", quiet: true },
      { at: "6 PM", text: "The week's event: King of the Hill, a Revival Night, the border opening, and more." },
    ],
  },
];

export const week: Day[] = days
  .map((day) => ({ ...day, lines: day.lines.filter((line) => !line.pack || running(line.pack)) }))
  .filter((day) => day.lines.length);
