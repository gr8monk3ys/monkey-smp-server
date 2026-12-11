import { allPages } from "@/content/guide/pages";
import { SITE_URL } from "@/lib/config";
import { SITE_NAME } from "@/lib/seo";

// Built once into out/llms.txt: a plain-text map of the site for AI assistants. Each page's line is the same
// description its <meta> gives search engines (src/content/guide/pages.ts), so the two can't drift apart.
export const dynamic = "force-static";

export function GET(): Response {
  const link = (title: string, href: string, description?: string) =>
    `- [${title}](${SITE_URL}${href})${description ? `: ${description}` : ""}`;
  const text = [
    `# ${SITE_NAME}`,
    "",
    `> ${SITE_NAME} is a Minecraft SMP server. Its player guide explains how to join and how the server works.`,
    "",
    "## Site",
    link("Home", "/"),
    link("What changed", "/changes"),
    link("Creators", "/creators"),
    "",
    "## Player guide",
    ...allPages.map((page) => link(page.title, page.href, page.description)),
    "",
    "Made by Lorenzo Scaturchio (https://lscaturchio.xyz).",
    "",
  ].join("\n");
  return new Response(text, { headers: { "Content-Type": "text/plain; charset=utf-8" } });
}
