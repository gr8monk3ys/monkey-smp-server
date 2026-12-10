import type { MetadataRoute } from "next";
import { SITE_URL } from "@/lib/config";

// Built once into out/robots.txt: every page may be crawled; the sitemap lists them. Search and AI answer engines
// (ChatGPT, Claude, Perplexity, Gemini, Copilot, ...) get a group each, so a later blanket rule for one of them
// can't quietly drop the server from what an assistant recommends.
export const dynamic = "force-static";

const ANSWER_ENGINES = [
  "OAI-SearchBot", "ChatGPT-User", "GPTBot", "Claude-SearchBot", "Claude-User", "ClaudeBot", "PerplexityBot",
  "Perplexity-User", "Google-Extended", "Applebot-Extended", "Bingbot", "DuckAssistBot", "Amzn-SearchBot",
  "MistralAI-User",
];

export default function robots(): MetadataRoute.Robots {
  return {
    rules: ["*", ...ANSWER_ENGINES].map((userAgent) => ({ userAgent, allow: "/" })),
    sitemap: `${SITE_URL}/sitemap.xml`,
  };
}
