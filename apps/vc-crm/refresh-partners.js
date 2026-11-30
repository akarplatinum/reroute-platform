#!/usr/bin/env node
// Re-checks partner records against their LinkedIn profile.
//
// Research passes captured a partner's firm and title on the day they ran.
// People move. A profile's public metadata (the <title> and og:description,
// which LinkedIn serves without a login) carries their current headline, so a
// cheap fetch tells us whether the record still holds.
//
// It does NOT overwrite the researched title. A LinkedIn headline is marketing
// copy ("Building the future of commerce"), not a job title, and clobbering
// good research with it would lose more than it gains. Instead each partner
// gains an `li` block with what the profile says and whether it still mentions
// the firm, and the UI flags the ones that look stale.
//
//   node refresh-partners.js --ids equal,vinyl      only these funds
//   node refresh-partners.js --board <portal-token> everyone on that board
//   node refresh-partners.js --all --limit 100      work through the book
//   node refresh-partners.js --stale 30             only rows unchecked for 30 days
//   node refresh-partners.js --all --forever        trickle through the book, riding out blocks
//
// Throttled on purpose. LinkedIn tolerates a slow trickle from a residential
// address and starts returning 999s to anything faster.

const fs = require("fs");
const path = require("path");

const VCS = path.join(__dirname, "data", "vcs.json");
const UA =
  "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36";

const arg = (name, fallback = null) => {
  const i = process.argv.indexOf(`--${name}`);
  return i > -1 ? process.argv[i + 1] ?? true : fallback;
};
const has = (name) => process.argv.includes(`--${name}`);

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const jitter = (base) => base + Math.floor(Math.random() * base * 0.6);
// Measured: a 2.5s gap gets ~14 profiles before the 999s start. Slower is the
// only lever that matters here, so the default gap is wide and every block
// widens it further.
const BASE_GAP = Number(arg("gap", 9000));

// "Vincent Diallo - Progression | LinkedIn" -> "Progression"
function parseProfile(html) {
  const pick = (re) => (html.match(re) || [])[1] || "";
  const title = pick(/<title[^>]*>([^<]{0,300})<\/title>/i)
    .replace(/&amp;/g, "&")
    .replace(/&#x27;|&#39;/g, "'")
    .trim();
  const desc = pick(/<meta[^>]+property="og:description"[^>]+content="([^"]{0,400})"/i)
    .replace(/&amp;/g, "&")
    .trim();
  if (!title) return null;
  let headline = title.replace(/\s*\|\s*(LinkedIn|Professional Profile)\s*$/i, "").split(/\s+-\s+/).slice(1).join(" - ").trim();
  // "Ben Sun - New York City Metropolitan Area" is LinkedIn's fallback for a
  // profile with no headline set. Treating that as a new employer would report
  // half the book as having moved to a city.
  if (/^(greater\s+)?[A-Z][a-z]+.*\b(area|region|metropolitan)\b/i.test(headline)) headline = "";
  const experience = (desc.match(/Experience:\s*([^·]+)/i) || [])[1]?.trim() || "";
  const location = (desc.match(/Location:\s*([^·]+)/i) || [])[1]?.trim() || "";
  return { headline, experience, location };
}

// Does what the profile says still point at the firm we have on file? Compared
// on the distinctive word rather than the whole name, so "Equal Ventures" still
// matches a headline that just says "Equal".
const NOISE = new Set(["ventures", "capital", "partners", "vc", "fund", "group", "the", "and", "co", "llc", "lp", "management"]);
function stillThere(firm, li) {
  const hay = `${li.headline} ${li.experience}`.toLowerCase();
  if (!hay.trim()) return null;
  const words = firm.toLowerCase().split(/[^a-z0-9]+/).filter((w) => w.length > 2 && !NOISE.has(w));
  if (!words.length) return null;
  return words.some((w) => hay.includes(w));
}

async function fetchProfile(url) {
  const r = await fetch(url, {
    headers: {
      "user-agent": UA,
      accept: "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
      "accept-language": "en-US,en;q=0.9",
    },
    redirect: "follow",
  });
  if (r.status === 999 || r.status === 429) throw new Error(`blocked (${r.status})`);
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  const html = await r.text();
  if (/authwall|\/uas\/login/i.test(html.slice(0, 4000))) throw new Error("auth wall");
  const parsed = parseProfile(html);
  if (!parsed) throw new Error("no metadata");
  return parsed;
}

async function main() {
  const vcs = JSON.parse(fs.readFileSync(VCS, "utf8"));
  const byId = new Map(vcs.map((v) => [v.id, v]));

  let targets = [];
  if (arg("ids")) targets = String(arg("ids")).split(",").map((s) => byId.get(s.trim())).filter(Boolean);
  else if (arg("board")) {
    const token = String(arg("board"));
    const base = process.env.RR_URL || "https://reroute-vc-crm.pages.dev";
    const r = await fetch(`${base}/api/sync/state?x=${Date.now()}`, {
      headers: { authorization: `Bearer ${process.env.RR_TOKEN || ""}` },
    });
    const state = await r.json();
    const portal = (state.portals || []).find((p) => p.token === token);
    if (!portal) throw new Error("no portal with that token");
    const me = portal.name.trim().toLowerCase();
    targets = Object.entries(state.deals)
      .filter(([, d]) => (d.connections || []).some((c) => c && String(c.name || "").trim().toLowerCase() === me))
      .map(([id]) => byId.get(id))
      .filter(Boolean);
  } else targets = vcs.slice();

  const staleDays = Number(arg("stale", 0));
  targets = targets.filter((v) => {
    const p = v.best_partner || {};
    if (!p.linkedin) return false;
    if (!staleDays) return true;
    const when = p.li && p.li.checked_at ? Date.parse(p.li.checked_at) : 0;
    return !when || Date.now() - when > staleDays * 864e5;
  });
  const limit = Number(arg("limit", 0));
  if (limit) targets = targets.slice(0, limit);

  console.log(`checking ${targets.length} partner profiles\n`);
  const moved = [], same = [], failed = [];
  let consecutiveBlocks = 0;

  for (const [i, v] of targets.entries()) {
    const p = v.best_partner;
    process.stdout.write(`${String(i + 1).padStart(3)}/${targets.length}  ${v.firm} · ${p.name} … `);
    try {
      const li = await fetchProfile(p.linkedin);
      consecutiveBlocks = 0;
      const here = li.headline || li.experience ? stillThere(v.firm, li) : null;
      p.li = { headline: li.headline, experience: li.experience, location: li.location, checked_at: new Date().toISOString(), at_firm: here };
      if (here === false) {
        moved.push({ firm: v.firm, name: p.name, stored: p.title, now: li.headline || li.experience });
        console.log(`MOVED? now: ${li.headline || li.experience}`);
      } else {
        same.push(v.firm);
        console.log("ok");
      }
    } catch (e) {
      failed.push({ firm: v.firm, name: p.name, why: e.message });
      console.log(e.message);
      if (/blocked|auth wall/.test(e.message) && ++consecutiveBlocks >= 3) {
        if (!has("forever")) {
          console.log("\nthree blocks in a row. Stopping rather than burning the address.");
          break;
        }
        // LinkedIn's cooldown is measured in tens of minutes, not seconds.
        // Sitting it out beats hammering through it and earning a longer one.
        const wait = Math.min(60, 15 * consecutiveBlocks);
        console.log(`\n  rate limited. Waiting ${wait} minutes before trying again.`);
        await sleep(wait * 60000);
        consecutiveBlocks = 0;
      }
    }
    if ((i + 1) % 5 === 0) fs.writeFileSync(VCS, JSON.stringify(vcs, null, 1));
    await sleep(jitter(BASE_GAP * (1 + consecutiveBlocks)));
  }

  fs.writeFileSync(VCS, JSON.stringify(vcs, null, 1));
  console.log(`\nstill at the firm: ${same.length}   possibly moved: ${moved.length}   unreadable: ${failed.length}`);
  if (moved.length) {
    console.log("\nWorth a look:");
    for (const m of moved) console.log(`  ${m.firm}: ${m.name} was "${m.stored}", profile now says "${m.now}"`);
  }
  fs.writeFileSync(
    path.join(__dirname, "data", "partner_refresh.json"),
    JSON.stringify({ ran_at: new Date().toISOString(), moved, failed }, null, 1)
  );
}

main().catch((e) => {
  console.error("error:", e.message);
  process.exit(1);
});
