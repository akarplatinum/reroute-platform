#!/usr/bin/env node
// Tidy the hand-typed connection names on every deal, through the Worker.
//
// The rules live server-side (tidyName in src/worker.js) so there is one
// implementation next to the data. This just asks for the diff and, with
// --apply, asks for it to be written.
//
//   node tidy-names.js            show what would change, touch nothing
//   node tidy-names.js --apply    write it

const URL_BASE = (process.env.RR_URL || "https://reroute-vc-crm.pages.dev").replace(/\/$/, "");
const TOKEN = process.env.RR_TOKEN || "";
const APPLY = process.argv.includes("--apply");

async function main() {
  if (!TOKEN) throw new Error("RR_TOKEN is not set");
  const r = await fetch(`${URL_BASE}/api/sync/names`, {
    method: "POST",
    headers: { authorization: `Bearer ${TOKEN}`, "content-type": "application/json" },
    body: JSON.stringify({ apply: APPLY }),
  });
  const j = await r.json().catch(() => ({ error: `HTTP ${r.status}` }));
  if (!r.ok || j.error) throw new Error(j.error || `HTTP ${r.status}`);

  if (!j.changes.length) {
    console.log("every connection name is already clean");
    return;
  }
  const pairs = new Map();
  for (const c of j.changes) {
    const k = JSON.stringify([c.from, c.to]);
    pairs.set(k, (pairs.get(k) || 0) + 1);
  }
  console.log(`${pairs.size} distinct names across ${j.deals} deals:\n`);
  for (const [k, n] of [...pairs].sort((a, b) => b[1] - a[1])) {
    const [from, to] = JSON.parse(k);
    console.log(`  ${String(n).padStart(3)}x  ${JSON.stringify(from)}\n       ->  ${JSON.stringify(to)}`);
  }
  console.log(j.applied ? `\napplied to ${j.deals} deals` : "\ndry run. re-run with --apply to write it.");
}

main().catch((e) => {
  console.error("error:", e.message);
  process.exit(1);
});
