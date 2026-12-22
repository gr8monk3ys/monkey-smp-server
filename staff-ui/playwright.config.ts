// The staff page's browser checks (`bun run test:a11y`): the built page (deploy/staff) in a real Chrome at phone and
// desktop width, against a made-up server (tools/staff_preview.py: the real panel, invented players). Run
// `bun run build` first. They use the Chrome already on the machine, as the site's do; PW_CHANNEL picks another
// (msedge, or "" for Playwright's own) and PW_CHROME a browser by its path.
import { defineConfig, devices } from "@playwright/test";

const PORT = Number(process.env.PW_PORT ?? 4318);
const channel = process.env.PW_CHANNEL ?? "chrome";
const executablePath = process.env.PW_CHROME;
const browser = executablePath ? { launchOptions: { executablePath } } : channel ? { channel } : {};

export default defineConfig({
  testDir: "./e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? "line" : "list",
  use: { baseURL: `http://127.0.0.1:${PORT}`, contextOptions: { reducedMotion: "reduce" }, ...browser },
  projects: [
    { name: "phone", use: { ...devices["Pixel 7"], ...browser } },
    { name: "desktop", use: { ...devices["Desktop Chrome"], ...browser } },
  ],
  webServer: {
    command: `${process.env.PYTHON ?? "python3"} -X utf8 ../tools/staff_preview.py --port ${PORT}`,
    url: `http://127.0.0.1:${PORT}/login`,
    env: { PYTHONPATH: ".." },
    reuseExistingServer: !process.env.CI,
    timeout: 30_000,
  },
});
