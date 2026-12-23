"use client";

import { useState } from "react";

// The numbers are docs/relaunch/lifesteal.md's: 10 to start, 20 at most, 3 when you come back.
const START = 10;
const MOST = 20;
const BACK = 3;

function Heart({ full }: { full: boolean }) {
  return (
    <svg className={full ? "heart" : "heart empty"} viewBox="0 0 9 8" aria-hidden="true" shapeRendering="crispEdges">
      <path className="edge" d="M1 0h3v1h1V0h3v1h1v3H8v1H7v1H6v1H5v1H4V7H3V6H2V5H1V4H0V1h1z" />
      {full && <path className="fill" d="M1 1h3v1h1V1h3v3H7v1H6v1H5v1H4V6H3V5H2V4H1z" />}
      {full && <path className="shine" d="M2 2h1v1H2z" />}
    </svg>
  );
}

/** Lifesteal in three buttons: what a kill, a death to a player and a death to anything else do to your hearts. */
export function Hearts() {
  const [hearts, setHearts] = useState(START);
  const [said, setSaid] = useState("Everyone starts the season with 10.");
  const kill = () => {
    if (hearts === MOST) return setSaid("20 is the most you can hold, so this one drops as an item. Give it to a friend.");
    setHearts(hearts + 1);
    setSaid("Their heart is yours now.");
  };
  const killed = () => {
    setHearts(hearts - 1);
    setSaid(hearts === 1 ? "That was your last one. You're out for 24 hours." : "They're walking away with one of yours.");
  };
  const back = () => {
    setHearts(BACK);
    setSaid("Back in with 3. Your base is still yours.");
  };
  return (
    <div className="hearts">
      <p className="row" role="img" aria-label={`${hearts} hearts`}>
        {Array.from({ length: Math.max(START, hearts) }, (_, i) => <Heart key={i} full={i < hearts} />)}
      </p>
      <p className="said" aria-live="polite">{said}</p>
      <p className="moves">
        {hearts > 0 && <button type="button" onClick={kill}>Win a fight</button>}
        {/* One button with two jobs, so whoever pressed it down to zero from a keyboard doesn't lose their place. */}
        <button type="button" className={hearts > 0 ? "ghost" : undefined} onClick={hearts > 0 ? killed : back}>
          {hearts > 0 ? "Lose a fight" : "Come back tomorrow"}</button>
        {hearts > 0 && (
          <button type="button" className="ghost" onClick={() => setSaid("Costs nothing. Only players can take a heart.")}>
            Fall in lava</button>
        )}
      </p>
    </div>
  );
}
