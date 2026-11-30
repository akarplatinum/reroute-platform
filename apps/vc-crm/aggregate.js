#!/usr/bin/env node
// Merge data/raw/*.json (deep, tier "researched") + data/raw2/*.json (broadening,
// tier "sourced") + optional data/mercury.json → data/vcs.json with composite score.
const fs = require("fs");
const path = require("path");
const { fixPartner } = require("./linkedin");

const DIRS = [
  { dir: path.join(__dirname, "data", "raw"), tier: "researched" },
  { dir: path.join(__dirname, "data", "raw2"), tier: "sourced" },
  { dir: path.join(__dirname, "data", "raw3"), tier: "sourced" },
  { dir: path.join(__dirname, "data", "raw4"), tier: "sourced" },
  { dir: path.join(__dirname, "data", "raw5"), tier: "sourced" },
  { dir: path.join(__dirname, "data", "raw6"), tier: "sourced" },
  { dir: path.join(__dirname, "data", "raw7"), tier: "sourced" },
  { dir: path.join(__dirname, "data", "raw8"), tier: "sourced" },
  { dir: path.join(__dirname, "data", "raw9"), tier: "sourced" },
];
const MERCURY = path.join(__dirname, "data", "mercury.json");
const OUT = path.join(__dirname, "data", "vcs.json");

const SECTOR_W = {
  Commerce: 1.0, "E-Commerce": 1.0, ECommerce: 1.0, Marketplace: 0.95, Retail: 0.9,
  "B2B SaaS": 0.85, Consumer: 0.7, AI: 0.72, "Supply Chain": 0.66, Logistics: 0.6,
  Productivity: 0.6, Fintech: 0.5, Generalist: 0.62,
};
const norm = (s) => (s || "").toLowerCase().replace(/[^a-z0-9]+/g, "").replace(/(ventures|venturepartners|capital|partners|vc|fund|funds|thecompany|llc|lp)$/, "");
const stageFit = (st) => { const s = (st || []).map((x) => x.toLowerCase()); const pre = s.some((x) => x.includes("pre")), seed = s.some((x) => x.includes("seed") && !x.includes("pre")); return pre && seed ? 25 : seed ? 22 : pre ? 16 : 12; };
function sectorFit(cats) { if (!cats || !cats.length) return 15; const w = cats.map((c) => SECTOR_W[c] ?? 0.55); return Math.round(30 * (0.78 * Math.max(...w) + 0.22 * Math.min(cats.length / 3, 1))); }
const checkFit = (v) => (v.leads_rounds === true ? 15 : v.leads_rounds === false ? 9 : 11);
const portfolioSignal = (v) => Math.min((v.relevant_portfolio || []).length * 4, 15);
function partnerClarity(v) { const p = v.best_partner || {}; return p.name && (p.focus || p.why_this_partner) ? 10 : p.name ? 6 : 2; }
const conflictPenalty = (v) => -Math.min((v.conflicts || []).length * 6, 15);
function structural(v) { return Math.max(0, Math.min(100, stageFit(v.stages) + sectorFit(v.category) + checkFit(v) + portfolioSignal(v) + partnerClarity(v) + conflictPenalty(v) + 5)); }
// research/score.js reuses the model; requiring this file must not rebuild vcs.json
if (require.main !== module) { module.exports = { structural }; return; }

// Coerce a field that should be an array but may arrive as a comma/slash-joined
// string (some research agents emit "Pre-seed, Seed" or "B2B SaaS"): -> array.
const toArr = (x) => Array.isArray(x) ? x : typeof x === "string" ? x.split(/[,/]/).map((s) => s.trim()).filter(Boolean) : x == null ? [] : [x];

// Parse free-text check_size -> {check_min, check_max, check_avg} in USD.
// Skips amounts whose local context is about fund size / valuation / follow-on / round size.
function parseCheck(cs) {
  if (!cs) return {};
  let t = (" " + cs + " ").toLowerCase();
  // strip clauses that describe fund size / AUM / valuation / round size (not the check)
  t = t.replace(/\([^)]*\)/g, (m) => /fund|valuation|\baum\b|closed|raised|reserve|follow|debut|deploy|companies|portfolio|vintage/.test(m) ? " " : m);
  t = t.replace(/fund[^.;,]*?[€$£]\s?\d+(?:\.\d+)?\s*[mb]/g, " ");
  t = t.replace(/[€$£]\s?\d+(?:\.\d+)?\s*[mb][^.;,]{0,14}?\bfund/g, " ");
  t = t.replace(/\baum[^.;,]*?[€$£]\s?\d+(?:\.\d+)?\s*[mb]/g, " ");
  t = t.replace(/[€$£]\s?\d+(?:\.\d+)?\s*[mb]?\s*(valuation|post-money|pre-money)/g, " ");
  t = t.replace(/series\s[a-d][^.;,]*/g, " ");
  t = t.replace(/rounds?\s+average[^.;,]*/g, " ");
  t = t.replace(/average[^.;,]*rounds?/g, " ");
  const re = /([€$£])\s?(\d+(?:\.\d+)?)\s*([kmb])?|(\d+(?:\.\d+)?)\s*([kmb])\b/gi;
  const mult = { k: 1e3, m: 1e6, b: 1e9 };
  const vals = []; let m;
  while ((m = re.exec(t))) {
    const hasCur = !!m[1];
    const num = parseFloat(hasCur ? m[2] : m[4]);
    const suf = (hasCur ? (m[3] || "") : (m[5] || "")).toLowerCase();
    if (isNaN(num)) continue;
    let v = num * (mult[suf] || 1);
    if (!suf) { if (num < 50) v = num * 1e6; else if (num < 1000) v = num * 1e3; }
    if (v >= 1e3 && v <= 50e6) vals.push(v);
  }
  if (!vals.length) return {};
  const min = Math.min(...vals), max = Math.max(...vals);
  let avg = null;
  const am = t.match(/(?:sweet spot|median|avg\.?|average)[^€$£\d]{0,14}[€$£]?\s?(\d+(?:\.\d+)?)\s*([kmb])?/i);
  if (am) { const n = parseFloat(am[1]); const s = (am[2] || "").toLowerCase(); let v = n * (mult[s] || 1); if (!s && n < 50) v = n * 1e6; if (v >= 1e3 && v <= 50e6) avg = v; }
  // No explicit avg marker: use the SEED portion of the range so wide seed→growth
  // ranges (e.g. $1M–$40M) don't inflate the average. Cap the upper end at a seed ceiling.
  if (avg == null) { const SEED_CEIL = 5e6; const capMax = Math.min(max, SEED_CEIL); avg = Math.round((Math.min(min, capMax) + capMax) / 2); }
  return { check_min: Math.round(min), check_max: Math.round(max), check_avg: Math.round(avg) };
}

// Web-researched check-size overrides: merge every JSON in data/check_overrides/
// (each a { "Firm Name": "$X–$Y (avg ~$Z)" } map). Applied over the raw check_size text.
const CHECK_OVERRIDES = (() => {
  const dir = path.join(__dirname, "data", "check_overrides");
  const out = {};
  try {
    for (const f of fs.readdirSync(dir)) {
      if (!f.endsWith(".json")) continue;
      try { Object.assign(out, JSON.parse(fs.readFileSync(path.join(dir, f), "utf8"))); }
      catch (e) { console.warn("skip override", f, e.message); }
    }
  } catch (_) {}
  return out;
})();

// Verified-partner overrides: { "Firm Name": {name,title,focus,why_this_partner,linkedin,twitter_x} }
// Replaces best_partner when a research pass confirms/corrects who currently works there.
const PARTNER_OVERRIDES = (() => {
  try { return JSON.parse(fs.readFileSync(path.join(__dirname, "data", "partner_overrides.json"), "utf8")); }
  catch (_) { return {}; }
})();

// Second-partner (backup contact) overrides: { "Firm Name": {name,title,focus,linkedin,twitter_x} }
const SECOND_PARTNERS = (() => {
  try { return JSON.parse(fs.readFileSync(path.join(__dirname, "data", "second_partners.json"), "utf8")); }
  catch (_) { return {}; }
})();

// Competitor-conflict overrides: { "Firm Name": ["Backed X — competitor doing Y", ...] }
const CONFLICT_OVERRIDES = (() => {
  try { return JSON.parse(fs.readFileSync(path.join(__dirname, "data", "conflict_overrides.json"), "utf8")); }
  catch (_) { return {}; }
})();

const byKey = {};
let total = 0;
function ingest(v, tier) {
  if (!v || !v.firm) return;
  v.category = toArr(v.category);
  v.stages = toArr(v.stages);
  total++;
  const k = norm(v.firm);
  if (!k) return;
  if (!byKey[k]) { v._tier = tier; byKey[k] = v; return; }
  const a = byKey[k];
  a.category = [...new Set([...(a.category || []), ...(v.category || [])])];
  a.relevant_portfolio = [...new Set([...(a.relevant_portfolio || []), ...(v.relevant_portfolio || [])])];
  a.conflicts = [...new Set([...(a.conflicts || []), ...(v.conflicts || [])])];
  if ((v.best_partner?.why_this_partner || "").length > (a.best_partner?.why_this_partner || "").length) a.best_partner = v.best_partner;
  if ((v.fit_score || 0) > (a.fit_score || 0)) { a.fit_score = v.fit_score; a.fit_rationale = v.fit_rationale; }
  if (!a.thesis && v.thesis) a.thesis = v.thesis;
  if (tier === "researched") a._tier = "researched"; // researched wins
  a._sources = [...new Set([...(a._sources || [a.source]), v.source])].filter(Boolean);
}

for (const { dir, tier } of DIRS) {
  let files = [];
  try { files = fs.readdirSync(dir).filter((f) => f.endsWith(".json")); } catch (_) { continue; }
  for (const f of files) {
    let arr;
    try { arr = JSON.parse(fs.readFileSync(path.join(dir, f), "utf8")); } catch (e) { console.warn("skip", f, e.message); continue; }
    const list = Array.isArray(arr) ? arr : Array.isArray(arr?.investors) ? arr.investors : null;
    if (list) list.forEach((v) => ingest(v, tier));
    else console.warn("skip", f, "no array / .investors");
  }
}
try { const m = JSON.parse(fs.readFileSync(MERCURY, "utf8")); if (Array.isArray(m)) m.forEach((v) => ingest(v, "sourced")); } catch (_) {}

const out = Object.values(byKey).map((v) => {
  const struct = structural(v);
  // Keep `linkedin` strictly LinkedIn — see linkedin.js.
  const best_partner = PARTNER_OVERRIDES[v.firm] ? { ...(v.best_partner || {}), ...PARTNER_OVERRIDES[v.firm] } : (v.best_partner || {});
  const other_partners = SECOND_PARTNERS[v.firm] ? [SECOND_PARTNERS[v.firm], ...(v.other_partners || []).filter((p) => p && p.name && p.name !== SECOND_PARTNERS[v.firm].name)] : (v.other_partners || []);
  [best_partner, ...other_partners].forEach(fixPartner);
  const agent = typeof v.fit_score === "number" ? v.fit_score : struct;
  const fit_score = Math.max(1, Math.min(99, Math.round(0.55 * struct + 0.45 * agent)));
  return {
    id: norm(v.firm), firm: v.firm, type: v.type || "VC", tier: v._tier || "sourced",
    website: v.website || "", hq: v.hq || "", category: v.category || [], stages: v.stages || [],
    check_size: CHECK_OVERRIDES[v.firm] || v.check_size || "unknown", ...parseCheck(CHECK_OVERRIDES[v.firm] || v.check_size), leads_rounds: v.leads_rounds ?? null, thesis: v.thesis || "",
    relevant_portfolio: v.relevant_portfolio || [], conflicts: [...new Set([...(v.conflicts || []), ...(CONFLICT_OVERRIDES[v.firm] || [])])],
    best_partner, other_partners,
    fit_score, structural_score: struct, researcher_score: agent,
    fit_rationale: v.fit_rationale || "", source: (v._sources || [v.source]).filter(Boolean).join("; ") || "research",
  };
}).sort((a, b) => b.fit_score - a.fit_score);

fs.writeFileSync(OUT, JSON.stringify(out, null, 2));
const tiers = out.reduce((m, v) => ((m[v.tier] = (m[v.tier] || 0) + 1), m), {});
console.log(`Merged ${total} raw records → ${out.length} unique investors. Tiers: ${JSON.stringify(tiers)}`);
console.log("Top 8:", out.slice(0, 8).map((v) => `${v.firm} (${v.fit_score})`).join(", "));
