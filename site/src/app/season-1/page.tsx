import type { Metadata } from "next";
import { Canopy, Footer } from "@/components/chrome";
import { ConfigLink } from "@/components/links";
import { pageMetadata } from "@/lib/seo";

// Until the cutover, the one page on this site about Season 1: people who find the new marketing land here, and
// Season I players learn what happens after their finale. The relaunch site replaces it on 23 Jan.
export const metadata: Metadata = pageMetadata({
  title: "Season 1: a free economy lifesteal SMP for Java and Bedrock · Monkey SMP",
  description: "Monkey SMP's Season 1 opens Saturday 30 January 2027, 5 PM Pacific: a fresh world, free to play, "
    + "Java and Bedrock with no mods. Shop, auction house, steal hearts.",
  path: "/season-1",
});

export default function SeasonOne() {
  return (
    <>
      <Canopy here="season-1" />

      <main id="main">
        <section className="hero">
          <img className="monkey" src="/img/monkey.svg" alt="" width={224} height={224} />
          <h1>Season 1 opens Saturday 30 January.</h1>
          <p className="lede">5 PM Pacific, 8 PM Eastern. Monkey SMP starts over as a free survival economy server
            with lifesteal PvP: a fresh world, Java and Bedrock, and no mods to install. Everyone starts broke.</p>
          <div className="cta">
            <ConfigLink to="DISCORD_INVITE" className="button">Join the Discord</ConfigLink>
          </div>
        </section>

        <section id="changes">
          <h2>What&apos;s changing</h2>
          <ul className="season-list">
            <li><strong>Free to play.</strong> No pass to join. The store sells cosmetics only, never anything that
              wins fights or makes money in game.</li>
            <li><strong>No modpack.</strong> Join from plain Minecraft Java, or from Bedrock on a phone, console or
              PC.</li>
            <li><strong>An economy.</strong> Sell what you gather at the shop and trade at the auction house.</li>
            <li><strong>Lifesteal.</strong> Spawn is a safe zone. Outside the safe zones PvP is on, and a kill
              steals a heart. New players get 3 hours of protection.</li>
            <li><strong>A ten-week season.</strong> Weekly events, the border opening as the weeks go by, and a
              finale on Saturday 3 April when the border closes in. Then the world resets.</li>
          </ul>
        </section>

        <section id="season-one">
          <h2>If you play Season I</h2>
          <p className="note">Season I carries on as it is until its finale on Saturday 23 January. After that, its
            world closes, and Season 1 starts on a new world a week later, where everyone, old players and new,
            starts from nothing.</p>
          <p className="note">The Discord is where the address, the rules and the launch news go first.</p>
        </section>
      </main>

      <Footer />
    </>
  );
}
