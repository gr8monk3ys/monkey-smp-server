// Run with `bun test`. The status block's cells (src/components/status.tsx) when the site has no live map.
import assert from "node:assert/strict";
import { test } from "node:test";
import { show } from "./status";

const NOW = Date.parse("2027-02-10T12:00:00Z");
const LAUNCH = Date.parse("2027-01-31T01:00:00Z");

test("with no map address, no cell sends players to a live map", () => {
  const report = { checked: new Date(NOW).toISOString(), phase: "live", online: true, players: 4,
    border: { size: 4000 } } as Parameters<typeof show>[0];
  for (const r of [null, report]) {
    const cells = show(r, NOW, LAUNCH, "");
    for (const cell of [cells.server, cells.next, cells.border]) {
      assert.doesNotMatch(`${cell.main} ${cell.sub}`, /live map|Open it/);
    }
  }
  assert.match(show(null, NOW, LAUNCH, "https://map.example").border.sub, /Open it/);
});
