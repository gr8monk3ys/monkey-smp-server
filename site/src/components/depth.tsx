"use client";

import { useEffect, useRef } from "react";

const TOP = 94;        // the monkey's brow, over the plaza
const BOTTOM = -64;    // bedrock

/** How deep down the page you are, as a height in the world: the front page goes from the canopy to bedrock. */
export function Depth() {
  const at = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    let frame = 0;
    const show = () => {
      frame = 0;
      const room = document.documentElement.scrollHeight - window.innerHeight;
      const down = room > 0 ? Math.min(1, Math.max(0, window.scrollY / room)) : 0;
      if (!at.current) return;
      at.current.textContent = `Y ${Math.round(TOP + (BOTTOM - TOP) * down)}`;
      at.current.parentElement?.style.setProperty("--down", String(down));
    };
    const move = () => { frame ||= requestAnimationFrame(show); };
    show();
    window.addEventListener("scroll", move, { passive: true });
    window.addEventListener("resize", move);
    return () => {
      cancelAnimationFrame(frame);
      window.removeEventListener("scroll", move);
      window.removeEventListener("resize", move);
    };
  }, []);
  return <p className="depth" aria-hidden="true"><span ref={at}>Y {TOP}</span></p>;
}
