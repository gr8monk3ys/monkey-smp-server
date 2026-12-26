import type { Metadata } from "next";
import { Canopy, Footer } from "@/components/chrome";
import { Countdown, LaunchHold } from "@/components/countdown";
import { Depth } from "@/components/depth";
import { Hearts } from "@/components/hearts";
import { Item } from "@/components/item";
import { JsonLd } from "@/components/json-ld";
import { ConfigLink, LaunchTime, Store } from "@/components/links";
import { Place } from "@/components/place";
import { Plaque } from "@/components/plaque";
import { Scene } from "@/components/scene";
import { SeasonMap } from "@/components/season-map";
import { ServerStatus } from "@/components/status";
import { BEDROCK_ADDRESS, BEDROCK_PORT, BEDROCK_READY, cosmetics, faq, features, GAME, SEASON_WEEKS, shots } from "@/content/front";
import prices from "@/content/prices.json";
import { rules } from "@/content/rules";
import { weeks } from "@/content/season";
import { builtPhase, config, launchStage, sayLaunch, weekDay } from "@/lib/config";
import { preloadMono } from "@/lib/fonts";
import { launchEvent, pageMetadata } from "@/lib/seo";

// Written for what people search: a free economy SMP, a lifesteal SMP, a Java and Bedrock server, a season SMP.
export const metadata: Metadata = pageMetadata({
  title: "Monkey SMP: a free economy lifesteal SMP for Java and Bedrock",
  description: sayLaunch("A free survival economy SMP with lifesteal PvP and short seasons. Shop, auction house, "
    + "steal hearts. Java and Bedrock, no mods. "
    + (builtPhase() === "live" ? "Season 1 is live." : "Season 1 opens {date}, {pacific}.")),
  path: "/",
});

/** The front page goes down through the world: the canopy over spawn, the market, the way out, then dirt, stone and
 * deepslate to bedrock in the footer (DESIGN.md, "The front page"). */
export default function Home() {
  preloadMono(); // the addresses on the plaques and in the join steps
  const event = launchEvent();
  return (
    <>
      <Canopy here="home" />

      {event && <JsonLd data={event} />}
      <main id="main" className="front">
        <section className="sky">
          <Scene first name="spawn" widths={[960, 1600, 2400]} size={[2400, 1350]}
            phone={{ name: "spawn-tall", widths: [540, 1080] }} />
          <h1>Survive. Trade. <span className="steal">Steal hearts.</span></h1>
          <img className="thief" src="/img/thief-run.webp" alt="" width={720} height={753} />
        </section>

        <section className="landing">
          <div className="pitch">
            <p className="lede">Monkey SMP is a free lifesteal economy server for Java and Bedrock. Everyone starts
              the season with 10 hearts and no money. What happens to both is up to you.</p>
            <div className="ways">
              <Plaque address={config.ADDRESS} label="Java address" />
              <div className="cta">
                <ConfigLink to="DISCORD_INVITE" className="button">Join the Discord</ConfigLink>
                <a className="button ghost" href="#join">How to join</a>
              </div>
            </div>
          </div>
          <Countdown launchAt={config.LAUNCH_AT} stage={launchStage()}>
            <LaunchTime template="{date}, {pacific} ({eastern})" />
          </Countdown>
          {config.STATUS_URL && <ServerStatus url={config.STATUS_URL} mapUrl={config.MAP_URL}
            launchAt={config.LAUNCH_AT} builtPhase={builtPhase()} />}
          <LaunchHold launchAt={config.LAUNCH_AT} />
        </section>

        <section id="world" className="market">
          <div className="words">
            <h2>Get rich in the market.</h2>
            <p>Dig something up and sell it to the server shop, or put it in the auction house and undercut whoever
              listed first. Money comes from what you do. Nobody is paid for standing still, and nobody can buy it.</p>
            <table className="prices">
              <caption>What the shop pays</caption>
              <tbody>
                {prices.map(([name, , pays]) => (
                  <tr key={name}><th scope="row">{name}</th><td>${pays}</td></tr>
                ))}
              </tbody>
            </table>
            <p className="small">Anything a farm can make pays little on purpose. <a href="/guide/money">More on
              money</a>.</p>
          </div>
          <Scene name="market" widths={[960, 1920]} size={[1920, 1280]} sizes="(max-width: 960px) 100vw, 60vw"
            alt="The auction house at spawn: a red-tiled hall with a stone heart on the roof and market stalls beside it" />
        </section>

        <section id="hearts" className="gate">
          <Scene name="gate" widths={[960, 1920]} size={[1920, 1200]} />
          <div className="words">
            <h2>Then walk out through its mouth.</h2>
            <p>Spawn is safe. Past the monkey&apos;s teeth, players can kill you, and whoever does takes one of your
              hearts for good. Try it here, where it&apos;s free:</p>
            <Hearts />
          </div>
        </section>

        <section className="more">
          <Place className="features">
            {features.map((f) => (
              <article key={f.title}>
                <Item name={f.item} />
                <h3>{f.title}</h3>
                <p>{f.text}</p>
              </article>
            ))}
          </Place>
        </section>

        {shots.length > 0 && (
          <section id="gallery">
            <h2>In game</h2>
            <p className="note">Taken in Minecraft on the Season 1 server build, before launch.</p>
            <Place className="gallery">
              {shots.map((s) => (
                <figure key={s.name}>
                  <div className="shot">
                    <img src={`/img/${s.name}-1600.webp`}
                      srcSet={`/img/${s.name}-800.webp 800w, /img/${s.name}-1600.webp 1600w`}
                      sizes="(max-width: 760px) 100vw, 50vw" width={1600} height={900} loading="lazy"
                      decoding="async" alt={s.alt} />
                  </div>
                  <figcaption>{s.caption}</figcaption>
                </figure>
              ))}
            </Place>
          </section>
        )}

        <section id="season" className="layer dirt">
          <h2>{SEASON_WEEKS} weeks, then the world ends.</h2>
          <p className="note">Everyone starts on the same day, the border moves as the weeks go by, and the last night
            is a fight inside it. Then a new world, and everyone is broke again.</p>
          <SeasonMap dates={weeks.map((_, i) => weekDay(i))} />
          <p><ConfigLink to="CALENDAR_URL">Put the dates in your calendar</ConfigLink>, or read{" "}
            <a href="/guide/week">the whole season</a>.</p>
        </section>

        <section id="join" className="layer stone">
          <h2>How to join</h2>
          <p className="note">No whitelist, no mods, nothing to pay. The server opens on{" "}
            <LaunchTime template="{date} at {pacific}" />.</p>
          <Place className="editions">
            <article>
              <h3>Java</h3>
              <ol>
                <li>Open <b>Multiplayer</b>, then <b>Add Server</b>.</li>
                <li>Type <code>{config.ADDRESS}</code></li>
                <li>Join. The server runs {GAME}, and older versions get in too.</li>
              </ol>
            </article>
            <article>
              <h3>Bedrock</h3>
              <ol>
                <li>Open <b>Play</b>, <b>Servers</b>, then <b>Add Server</b>.</li>
                {BEDROCK_READY
                  ? <li>Type <code>{BEDROCK_ADDRESS}</code> and port <code>{BEDROCK_PORT}</code></li>
                  : <li>The address goes up here before the beta.</li>}
                <li>On Xbox, PlayStation or Switch there&apos;s no Add Server button, so{" "}
                  <ConfigLink to="DISCORD_INVITE">ask in the Discord</ConfigLink> how to get in.</li>
              </ol>
            </article>
          </Place>
        </section>

        <section id="rules" className="layer deep">
          <h2>What gets you banned</h2>
          <Place as="ul" className="rules">
            {rules.map((r) => <li key={r.title}><h3>{r.title}</h3><p>{r.text}</p></li>)}
          </Place>
          <p className="small">Raids, betrayals and bad deals are part of the game: if it isn&apos;t inside a claim, it can
            be taken. <a href="/guide/rules">The full rulebook</a> has every rule and what breaking it costs.</p>
        </section>

        <section id="store" className="deep store">
          <div>
            <h2>The store can&apos;t help you win.</h2>
            <p className="note">It sells cosmetics and nothing else: no money, hearts, gear, keys or queue skips, ever.
              You can look rich. You can&apos;t buy your way to rich.</p>
            <Store when="soon"><p className="small">It opens before Season 1, with its prices.</p></Store>
            <Store when="open"><p><ConfigLink to="STORE_URL" className="button ghost">Visit the store</ConfigLink></p>
            </Store>
            <p className="small">Making videos here? There&apos;s a free Media rank, and codes for regulars:{" "}
              <a href="/creators">the creator terms</a>.</p>
          </div>
          <dl>
            {cosmetics.map((c) => <div key={c.name}><dt>{c.name}</dt><dd>{c.text}</dd></div>)}
          </dl>
        </section>

        <section id="faq" className="deep">
          <h2>Questions</h2>
          <div className="faq">
            {faq.map((item) => (
              <details key={item.q}>
                <summary>{item.q}</summary>
                <p>{item.a}</p>
              </details>
            ))}
          </div>
        </section>

        <section id="kit" className="deep">
          <h2>Logo and banners</h2>
          <p className="note">Free to use when you post about the server.</p>
          <Place className="kit">
            <figure>
              <img src="/kit/discord-banner-960x540.png" width={960} height={540} loading="lazy"
                alt="Monkey SMP Discord banner: the logo over the monkey gate at spawn" />
              <figcaption>Discord banner, 960 &times; 540. <a href="/kit/discord-banner-960x540.png"
                download>Download</a></figcaption>
            </figure>
            <figure>
              <img className="plate" src="/kit/logo-1408w.png" width={352} height={64} loading="lazy"
                alt="The Monkey SMP logo: a pixel-art monkey on a green tile beside the words MONKEY SMP" />
              <figcaption>Logo. <a href="/kit/logo-1408w.png" download>Wide</a> &middot;{" "}
                <a href="/kit/logo-stacked-720w.png" download>Stacked</a> &middot;{" "}
                <a href="/kit/mark-512.png" download>Monkey only</a></figcaption>
            </figure>
            <figure>
              <img className="pixels" src="/kit/server-list-468x60.png" width={468} height={60} loading="lazy"
                alt="Monkey SMP server-list banner" />
              <figcaption>Server-list banner, 468 &times; 60. <a href="/kit/server-list-468x60.png"
                download>Download</a></figcaption>
            </figure>
          </Place>
        </section>
      </main>

      <Footer here="home" />
      <Depth />
    </>
  );
}
