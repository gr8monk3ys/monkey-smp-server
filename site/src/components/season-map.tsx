"use client";

import { type CSSProperties, useState } from "react";
import { weeks } from "@/content/season";

const WIDEST = 10000;

/** Season 1 as the world border sees it: pick a week and the map shows how much world there is. The dates come from
 * the launch, a week apart, and are worked out when the page is built (`dates`). */
export function SeasonMap({ dates }: { dates: string[] }) {
  const [at, setAt] = useState(0);
  const now = weeks[at];
  if (!now) return null;
  const side = (blocks: number) => ({ "--side": `${(Math.max(blocks, 320) / WIDEST) * 100}%` }) as CSSProperties;
  return (
    <div className="season-map">
      <div className="map" aria-hidden="true">
        <div className="land">
          {[8000, 6000, 3000].map((size) => <span key={size} className="line" style={side(size)} />)}
          <span className="border" style={side(now.border)} />
          <span className="spawn" />
        </div>
        <p><b>{now.border.toLocaleString("en-US")}</b> blocks wide
          {now.from && <>, from {now.from.toLocaleString("en-US")}</>}</p>
      </div>
      <ol className="weeks">
        {weeks.map((week, i) => (
          <li key={week.title}>
            <button type="button" aria-expanded={i === at} aria-controls={`week-${i + 1}`} onClick={() => setAt(i)}
              onMouseEnter={() => setAt(i)}>
              <span className="n">{i + 1}</span><b>{week.title}</b><span className="date">{dates[i]}</span>
            </button>
            <p id={`week-${i + 1}`} hidden={i !== at}>{week.text}</p>
          </li>
        ))}
      </ol>
    </div>
  );
}
