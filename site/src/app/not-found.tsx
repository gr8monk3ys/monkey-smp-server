import type { Metadata } from "next";
import { Canopy, Footer } from "@/components/chrome";
import { ConfigLink } from "@/components/links";

// Every address the site doesn't have (out/404.html): the site's own page, with the ways back, rather than
// Next's default, which is drawn for a white page and can't be read on this one. Next marks it noindex itself.
export const metadata: Metadata = {
  title: { absolute: "Page not found · Monkey SMP" },
};

export default function NotFound() {
  return (
    <>
      <Canopy />

      <main id="main">
        <section className="hero lost">
          <div>
            <h1>Somebody stole this page.</h1>
            <p className="lede">Or it moved. If you followed a link from us,{" "}
              <ConfigLink to="CONTACT_URL">tell us which one</ConfigLink>.</p>
            <div className="cta">
              <a className="button" href="/">Go to the front page</a>
              <a className="button ghost" href="/guide">Read the guide</a>
            </div>
          </div>
          <img className="thief" src="/img/thief-shrug.webp" alt="" width={480} height={515} />
        </section>
      </main>

      <Footer />
    </>
  );
}
