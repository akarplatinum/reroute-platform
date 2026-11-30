#!/usr/bin/env node
// Score the researched fund-list investors with aggregate.js's structural model -> research/score.sql
// Input: live_sourced.json (wrangler d1 execute ... --json snapshot of custom_investors sourced-*).
const fs = require("fs");
const { structural } = require("../aggregate");

// SECTOR. The fund list tags a fund with up to 25 sectors, so the model's "best tag wins" gives nearly
// every fund full commerce credit. Here it is the AVERAGE weight over the fund's tags instead.
const W = {
  "E-Commerce": 1, Marketplace: 0.95, RetailTech: 0.9, D2C: 0.9, CPG: 0.85, "Consumer Goods": 0.75,
  "Supply Chain Tech": 0.8, Logistics: 0.75, SaaS: 0.75, B2B: 0.75, Enterprise: 0.7, Consumer: 0.65,
  "Marketing (MarTech)": 0.7, "Artificial Intelligence & Machine Learning (AI/ML)": 0.65,
  "Big Data & Analytics": 0.6, Software: 0.5, "Information Technology": 0.5, CloudTech: 0.5, Mobile: 0.45,
  FinTech: 0.45, "Consumer Internet": 0.55,
};
// 219 rows carry this exact filler focus from the list, which is not real data: treat as unknown.
const FILLER = "Consumer,FinTech,Mobile,SaaS,Software";
function sector30(cats) {
  cats = [...new Set(cats || [])];
  if (!cats.length || [...cats].sort().join(",") === FILLER) return 15;
  return Math.round(30 * cats.reduce((a, c) => a + (W[c] ?? 0.25), 0) / cats.length);
}
// The round is $3M: a check between $100K and $2M fits it, one above $3M is bigger than the round.
function checkAdj(avg) {
  if (!avg) return 0;
  if (avg > 3e6) return -12;
  if (avg >= 1e5 && avg <= 2e6) return 6;
  return avg < 1e5 ? -3 : 0;
}

const rows = JSON.parse(fs.readFileSync(__dirname + "/live_sourced.json"))[0].results;
const q = (s) => "'" + s.replace(/'/g, "''") + "'";
const now = Date.now(), out = [], dist = {};
for (const r of rows) {
  const v = JSON.parse(r.data);
  if (!v.research_confidence) continue; // the 101 never researched keep the placeholder
  // category [] scores a flat 15 in the model, swapped for sector30. relevant_portfolio is the list's WHOLE
  // portfolio, not the relevant part, so it earns no portfolio points here.
  const struct = Math.max(0, Math.min(100, structural({ ...v, category: [], relevant_portfolio: [] }) - 15 + sector30(v.category)));
  const adj = checkAdj(v.check_avg);
  v.structural_score = struct;
  v.fit_score = Math.max(1, Math.min(99, struct + adj));
  v.researcher_score = null;
  const why = adj > 0 ? "check size fits a $3M seed" : adj < -5 ? "checks run bigger than the whole $3M round" : "";
  v.fit_rationale = `Scored 2026-09-30 on stage, sector, lead/follow, partner and conflicts${why ? "; " + why : ""}` +
    ` (${v.research_confidence} confidence research). ` + (v.research_notes || "").slice(0, 500);
  dist[Math.floor(v.fit_score / 10) * 10] = (dist[Math.floor(v.fit_score / 10) * 10] || 0) + 1;
  out.push(`UPDATE custom_investors SET data=${q(JSON.stringify(v))}, updated_by='score', updated_at=${now} WHERE id=${q(v.id)};`);
}
fs.writeFileSync(__dirname + "/score.sql", out.join("\n") + "\n");
console.error(out.length, "scored; by band:", JSON.stringify(dist));
