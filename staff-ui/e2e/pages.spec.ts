// Every tab and every login page, at phone and desktop width: no serious or critical WCAG A/AA problem that axe-core
// can see, one visible h1 in the site's face, every picture there, nothing wider than the screen, and nothing the
// security policy had to stop.
import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";

const TABS = ["status", "players", "console", "reports", "server", "settings", "mods", "modcfg", "files", "users"];
const PAGES = [...TABS.map((t) => `/#${t}`), "/login", "/reset", "/verify"];

async function open(page: Page, path: string) {
  const stopped: string[] = [];
  page.on("console", (m) => {
    if (/Content Security Policy/i.test(m.text())) stopped.push(m.text());
  });
  await page.goto(path);
  await expect(page.locator("h1:visible")).toHaveCount(1);
  await page.waitForLoadState("networkidle");
  return stopped;
}

for (const path of PAGES) {
  test(`${path} reads well`, async ({ page }) => {
    const stopped = await open(page, path);

    const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
    const blocking = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
    expect(blocking.map((v) => ({ id: v.id, nodes: v.nodes.map((n) => n.target.join(" ")) }))).toEqual([]);

    const look = await page.evaluate(async () => {
      await document.fonts.ready;
      return {
        face: getComputedStyle(document.querySelector("h1")!).fontFamily.split(",")[0]?.replace(/"/g, ""),
        faces: [...document.fonts].filter((f) => f.status === "error").map((f) => f.family),
        broken: [...document.images].filter((i) => i.complete && !i.naturalWidth).map((i) => i.src),
        over: document.documentElement.scrollWidth - window.innerWidth,
      };
    });
    expect(look).toEqual({ face: "Bungee", faces: [], broken: [], over: expect.any(Number) });
    expect(look.over, "the page is wider than the screen").toBeLessThanOrEqual(0);
    expect(stopped).toEqual([]);
  });
}

test("the menu and the tabs work from the keyboard", async ({ page }) => {
  await open(page, "/");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "Skip to content" })).toBeFocused();
  await page.getByRole("navigation", { name: "Sections" }).locator("visible=true").getByRole("link", { name: "Players" }).focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { level: 1, name: "Players" })).toBeVisible();
});

test("a step that takes something away asks first", async ({ page }) => {
  await open(page, "/#players");
  await page.getByRole("button", { name: "Kick" }).first().click();
  const ask = page.getByRole("group", { name: "Confirm" });
  await expect(ask).toBeVisible();
  await ask.getByRole("button", { name: "Cancel" }).click();
  await expect(ask).toHaveCount(0);
});
