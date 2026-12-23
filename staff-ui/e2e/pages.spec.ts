// Every tab and every login page, at phone and desktop width: no serious or critical WCAG A/AA problem that axe-core
// can see, one visible h1 in the site's face, every picture there, nothing wider than the screen, and nothing the
// security policy had to stop.
import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";

// Each page and its headline, so a tab that didn't open (the shell falls back to Status) fails.
const PAGES: Record<string, string> = {
  "/#status": "Healthy", "/#players": "Players", "/#console": "Console", "/#reports": "Reports", "/#server": "Server",
  "/#settings": "Settings", "/#mods": "Plugins", "/#modcfg": "Plugin settings", "/#files": "Files", "/#users": "Users",
  "/login": "Log in", "/reset": "Choose a password", "/verify": "Confirm your email",
};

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

for (const [path, headline] of Object.entries(PAGES)) {
  test(`${path} reads well`, async ({ page }) => {
    const stopped = await open(page, path);
    await expect(page.locator("h1:visible")).toHaveText(headline);

    const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
    const blocking = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
    expect(blocking.map((v) => ({ id: v.id, nodes: v.nodes.map((n) => n.target.join(" ")) }))).toEqual([]);

    const look = await page.evaluate(async () => {
      await document.fonts.ready;
      return {
        face: getComputedStyle(document.querySelector("h1")!).fontFamily.split(",")[0]?.replace(/"/g, ""),
        faces: [...document.fonts].filter((f) => f.status === "error").map((f) => f.family),
        broken: [...document.images].filter((i) => i.complete && !i.naturalWidth).map((i) => i.src),
        over: document.documentElement.scrollWidth - document.documentElement.clientWidth,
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

test("a plugin's settings are a form, and its secrets are not in it", async ({ page }) => {
  await open(page, "/#modcfg");
  await page.locator("summary", { hasText: "LifeStealZ" }).click();
  const hearts = page.getByRole("spinbutton", { name: "startHearts" });
  await expect(hearts).toHaveValue("10");
  await hearts.fill("12");
  await expect(page.getByText("1 unsaved change.")).toBeVisible();
  await page.locator("summary", { hasText: "Tebex" }).click();
  await expect(page.getByText("A secret: change it in Files.")).toBeVisible();
  await expect(page.getByText("made-up-for-the-preview")).toHaveCount(0);
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
  expect(results.violations.filter((v) => v.impact === "serious" || v.impact === "critical").map((v) => v.id)).toEqual([]);
});

test("the open tab is on the screen, however short", async ({ page }) => {
  await page.setViewportSize({ width: 1024, height: 600 });
  await open(page, "/#users");
  await expect(page.getByRole("link", { name: "Users" }).locator("visible=true")).toBeInViewport({ ratio: 1 });
});

test("the smallest phone gets the whole status word", async ({ page }) => {
  await page.route("**/staff.json*", async (route) => {
    const r = await (await route.fetch()).json();
    await route.fulfill({ json: { ...r, online: false } });
  });
  await page.setViewportSize({ width: 320, height: 640 });
  await open(page, "/");
  const word = page.getByRole("heading", { level: 1, name: "Not answering" });
  await expect(word).toBeVisible();
  expect(await word.evaluate((h) => h.scrollWidth - h.clientWidth)).toBeLessThanOrEqual(0);
});
