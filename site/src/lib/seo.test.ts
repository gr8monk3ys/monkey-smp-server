// Run with `bun test`. What search engines and AI answer engines read: robots.txt, llms.txt and the site's JSON-LD.
import assert from "node:assert/strict";
import { test } from "node:test";
import robots from "@/app/robots";
import { GET as llms } from "@/app/llms.txt/route";
import { allPages } from "@/content/guide/pages";
import { SITE_URL } from "./config";
import { siteGraph } from "./seo";

const PERSON = "https://lscaturchio.xyz/#person";

test("robots.txt lets search and AI answer engines in by name, and names the sitemap", () => {
  const { rules, sitemap } = robots();
  const agents = (Array.isArray(rules) ? rules : [rules]).flatMap((rule) => [rule.userAgent].flat());
  for (const bot of ["*", "OAI-SearchBot", "ChatGPT-User", "GPTBot", "Claude-SearchBot", "Claude-User", "ClaudeBot",
    "PerplexityBot", "Perplexity-User", "Google-Extended", "Applebot-Extended", "Bingbot"]) {
    assert.ok(agents.includes(bot), `no group for ${bot}`);
  }
  assert.equal(sitemap, `${SITE_URL}/sitemap.xml`);
});

test("llms.txt names the site and lists every guide page with its description", async () => {
  const text = await llms().text();
  assert.match(text, /^# Monkey SMP\n\n> /);
  for (const page of allPages) assert.ok(text.includes(`[${page.title}](${SITE_URL}${page.href}): ${page.description}`));
});

test("the site's JSON-LD names its maker by the shared Person id", () => {
  const graph = siteGraph()["@graph"] as Record<string, unknown>[];
  const org = graph.find((node) => node["@type"] === "Organization");
  assert.deepEqual((org?.founder as { "@id"?: string }[])[0], { "@id": PERSON });
  const person = graph.find((node) => node["@id"] === PERSON);
  assert.equal(person?.name, "Lorenzo Scaturchio");
});
