#!/usr/bin/env node
// ReRoute VC CRM — local server.
// Serves the CRM UI, persists pipeline state to data/crm.json, and proxies
// intro generation to the Anthropic API using ANTHROPIC_API_KEY from ~/.env.
// No external dependencies — Node built-ins only.

const http = require("http");
const https = require("https");
const fs = require("fs");
const path = require("path");
const os = require("os");
const kv = require("./kv");

// When a Cloudflare token is configured, KV is the source of truth and the
// local JSON files become a mirror/backup (kept in step on every write) plus
// the offline fallback. Without a token, it's pure local-file mode as before.
const KV_ON = kv.isConfigured();

const ROOT = __dirname;
const DATA = path.join(ROOT, "data");
const PUBLIC = path.join(ROOT, "public");
const CRM_FILE = path.join(DATA, "crm.json");
const VCS_FILE = path.join(DATA, "vcs.json");
const CUSTOM_FILE = path.join(DATA, "custom_investors.json");
const COMPETITORS_FILE = path.join(DATA, "competitors.json");
const COMPANY_FILE = path.join(DATA, "company.md");
const PORT = process.env.PORT || 4317;
const MODEL = "claude-opus-4-8";

// ---- load ANTHROPIC_API_KEY from ~/.env (fallback to process env) ----
function loadEnvKey() {
  if (process.env.ANTHROPIC_API_KEY) return process.env.ANTHROPIC_API_KEY;
  const candidates = [path.join(os.homedir(), ".env"), path.join(ROOT, ".env")];
  for (const f of candidates) {
    try {
      const txt = fs.readFileSync(f, "utf8");
      for (const line of txt.split("\n")) {
        const m = line.match(/^\s*ANTHROPIC_API_KEY\s*=\s*(.+?)\s*$/);
        if (m) return m[1].replace(/^["']|["']$/g, "");
      }
    } catch (_) {}
  }
  return null;
}
const API_KEY = loadEnvKey();

function readJSON(file, fallback) {
  try {
    return JSON.parse(fs.readFileSync(file, "utf8"));
  } catch (_) {
    return fallback;
  }
}
function readText(file, fallback) {
  try {
    return fs.readFileSync(file, "utf8");
  } catch (_) {
    return fallback;
  }
}

// ---- read-write state: KV first (shared with the deployed Worker), file mirror ----
// crm state (KV key "crm")
async function loadCRM() {
  if (KV_ON) {
    try {
      const s = await kv.kvGet("crm");
      if (s != null) return JSON.parse(s);
    } catch (e) {
      console.warn("  [kv] loadCRM fell back to local file:", e.message);
    }
  }
  return readJSON(CRM_FILE, {});
}
async function saveCRM(obj) {
  if (KV_ON) await kv.kvPut("crm", JSON.stringify(obj)); // source of truth first
  fs.writeFileSync(CRM_FILE, JSON.stringify(obj, null, 2)); // local mirror/backup
}
// custom investors (KV key "custom")
async function loadCustom() {
  if (KV_ON) {
    try {
      const s = await kv.kvGet("custom");
      if (s != null) return JSON.parse(s);
    } catch (e) {
      console.warn("  [kv] loadCustom fell back to local file:", e.message);
    }
  }
  return readJSON(CUSTOM_FILE, []);
}
async function saveCustom(list) {
  if (KV_ON) await kv.kvPut("custom", JSON.stringify(list));
  fs.writeFileSync(CUSTOM_FILE, JSON.stringify(list, null, 2));
}

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
};

function send(res, status, body, type = "application/json; charset=utf-8") {
  res.writeHead(status, { "Content-Type": type });
  res.end(typeof body === "string" || Buffer.isBuffer(body) ? body : JSON.stringify(body));
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    let data = "";
    req.on("data", (c) => {
      data += c;
      if (data.length > 5e6) reject(new Error("body too large"));
    });
    req.on("end", () => resolve(data));
    req.on("error", reject);
  });
}

// ---- Anthropic call ----
function callAnthropic({ system, user, maxTokens = 1400 }) {
  return new Promise((resolve, reject) => {
    if (!API_KEY) return reject(new Error("no_api_key"));
    const payload = JSON.stringify({
      model: MODEL,
      max_tokens: maxTokens,
      system,
      messages: [{ role: "user", content: user }],
    });
    const req = https.request(
      {
        method: "POST",
        hostname: "api.anthropic.com",
        path: "/v1/messages",
        headers: {
          "content-type": "application/json",
          "x-api-key": API_KEY,
          "anthropic-version": "2023-06-01",
          "content-length": Buffer.byteLength(payload),
        },
      },
      (r) => {
        let out = "";
        r.on("data", (c) => (out += c));
        r.on("end", () => {
          try {
            const j = JSON.parse(out);
            if (r.statusCode >= 400) {
              return reject(new Error(j?.error?.message || `HTTP ${r.statusCode}`));
            }
            const text = (j.content || [])
              .filter((b) => b.type === "text")
              .map((b) => b.text)
              .join("\n")
              .trim();
            resolve(text);
          } catch (e) {
            reject(new Error("bad_response: " + out.slice(0, 300)));
          }
        });
      }
    );
    req.on("error", reject);
    req.write(payload);
    req.end();
  });
}

const COMPANY = readText(COMPANY_FILE, "ReRoute — marketplace orchestration for consumer brands.");

const norm = (s) => (s || "").toLowerCase().replace(/[^a-z0-9]+/g, "");
// parse free-text check_size -> numeric range (mirrors aggregate.js parseCheck v2)
function parseCheck(cs) {
  if (!cs) return {};
  let t = (" " + cs + " ").toLowerCase();
  t = t.replace(/\([^)]*\)/g, (m) => /fund|valuation|\baum\b|closed|raised|reserve|follow|debut|deploy|companies|portfolio|vintage/.test(m) ? " " : m);
  t = t.replace(/fund[^.;,]*?[€$£]\s?\d+(?:\.\d+)?\s*[mb]/g, " ");
  t = t.replace(/[€$£]\s?\d+(?:\.\d+)?\s*[mb][^.;,]{0,14}?\bfund/g, " ");
  t = t.replace(/\baum[^.;,]*?[€$£]\s?\d+(?:\.\d+)?\s*[mb]/g, " ");
  t = t.replace(/[€$£]\s?\d+(?:\.\d+)?\s*[mb]?\s*(valuation|post-money|pre-money)/g, " ");
  t = t.replace(/series\s[a-d][^.;,]*/g, " ").replace(/rounds?\s+average[^.;,]*/g, " ");
  const re = /([€$£])\s?(\d+(?:\.\d+)?)\s*([kmb])?|(\d+(?:\.\d+)?)\s*([kmb])\b/gi;
  const mult = { k: 1e3, m: 1e6, b: 1e9 }; const vals = []; let m;
  while ((m = re.exec(t))) {
    const hasCur = !!m[1]; const num = parseFloat(hasCur ? m[2] : m[4]);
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
  if (avg == null) { const cap = Math.min(max, 5e6); avg = Math.round((Math.min(min, cap) + cap) / 2); }
  return { check_min: Math.round(min), check_max: Math.round(max), check_avg: Math.round(avg) };
}
function normalizeInvestor(inv) {
  const cs = inv.check_size || "";
  const cat = Array.isArray(inv.category) ? inv.category : (inv.category ? String(inv.category).split(",").map((s) => s.trim()).filter(Boolean) : []);
  return {
    id: "custom-" + norm(inv.firm), firm: inv.firm, type: inv.type || "Angel", tier: "custom",
    website: inv.website || "", hq: inv.hq || "", category: cat,
    stages: Array.isArray(inv.stages) ? inv.stages : ["Pre-seed", "Seed"],
    check_size: cs || "unknown", ...parseCheck(cs),
    leads_rounds: typeof inv.leads_rounds === "boolean" ? inv.leads_rounds : null,
    thesis: inv.thesis || "", relevant_portfolio: inv.relevant_portfolio || [], conflicts: [],
    best_partner: inv.best_partner || (inv.partner ? { name: inv.partner, title: inv.partner_title || "" } : {}),
    other_partners: [], fit_score: Math.max(1, Math.min(99, parseInt(inv.fit_score) || 70)),
    structural_score: null, researcher_score: null, fit_rationale: inv.fit_rationale || "", source: "manually added",
  };
}

function buildIntroPrompts(body) {
  const { firm, partner, type, category, thesis, why, notes } = body;
  const isWarm = type === "warm";
  const system = `You write concise, high-signal fundraising outreach for a founder named Sean, raising a $3M seed for ReRoute. Voice: direct, specific, no hype, no em dashes, no exclamation marks. Never invent facts about the investor beyond what is provided. Keep it tight.

COMPANY BRIEF:
${COMPANY}`;

  const investorContext = `Investor firm: ${firm || "(unknown)"}
Partner / person: ${partner || "(the relevant partner)"}
Their focus / categories: ${category || "n/a"}
Their thesis: ${thesis || "n/a"}
Why they may fit ReRoute: ${why || "n/a"}
Extra notes from Sean: ${notes || "none"}`;

  const user = isWarm
    ? `Write a SHORT warm-intro REQUEST that Sean will send to a MUTUAL CONNECTION, asking that connection to forward him to ${partner || "the partner"} at ${firm || "the firm"}. It should be forwardable: 2-3 sentences the connection can paste, plus one crisp line on why ReRoute fits this specific investor. Under 130 words. Return only the message text.

${investorContext}`
    : `Write a SHORT COLD outreach email from Sean directly to ${partner || "the partner"} at ${firm || "the firm"}. One tight paragraph: the hook (the reseller revenue-gap insight), one proof point, why THIS investor specifically, and a soft ask for 20 minutes. Include a subject line. Under 150 words. Return the subject line then the body.

${investorContext}`;

  return { system, user };
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, `http://localhost:${PORT}`);
  const p = url.pathname;

  try {
    // ---- API ----
    if (p === "/api/data" && req.method === "GET") {
      const base = readJSON(VCS_FILE, []);
      const custom = await loadCustom();
      return send(res, 200, {
        vcs: [...custom, ...base],
        competitors: readJSON(COMPETITORS_FILE, []),
        keyPresent: !!API_KEY,
      });
    }
    if (p === "/api/investor" && req.method === "POST") {
      const body = await readBody(req);
      let inv;
      try { inv = JSON.parse(body); } catch (_) { return send(res, 400, { error: "invalid json" }); }
      if (!inv || !inv.firm || !String(inv.firm).trim()) return send(res, 400, { error: "firm/name required" });
      const rec = normalizeInvestor(inv);
      const list = await loadCustom();
      const i = list.findIndex((x) => x.id === rec.id);
      if (i >= 0) list[i] = rec; else list.push(rec);
      await saveCustom(list);
      return send(res, 200, { ok: true, investor: rec });
    }
    if (p === "/api/investor" && req.method === "DELETE") {
      const id = url.searchParams.get("id");
      const list = (await loadCustom()).filter((x) => x.id !== id);
      await saveCustom(list);
      return send(res, 200, { ok: true });
    }
    if (p === "/api/crm" && req.method === "GET") {
      return send(res, 200, await loadCRM());
    }
    if (p === "/api/crm" && req.method === "POST") {
      const body = await readBody(req);
      let parsed;
      try {
        parsed = JSON.parse(body);
      } catch (_) {
        return send(res, 400, { error: "invalid json" });
      }
      await saveCRM(parsed);
      return send(res, 200, { ok: true });
    }
    if (p === "/api/intro" && req.method === "POST") {
      const body = await readBody(req);
      let parsed;
      try {
        parsed = JSON.parse(body);
      } catch (_) {
        return send(res, 400, { error: "invalid json" });
      }
      const { system, user } = buildIntroPrompts(parsed);
      try {
        const text = await callAnthropic({ system, user });
        return send(res, 200, { text });
      } catch (e) {
        const msg = e.message === "no_api_key"
          ? "No ANTHROPIC_API_KEY found in ~/.env"
          : e.message;
        return send(res, 502, { error: msg });
      }
    }

    // ---- static ----
    let file = p === "/" ? "index.html" : decodeURIComponent(p.replace(/^\/+/, ""));
    const full = path.join(PUBLIC, file);
    if (!full.startsWith(PUBLIC)) return send(res, 403, "forbidden", "text/plain");
    if (fs.existsSync(full) && fs.statSync(full).isFile()) {
      const ext = path.extname(full);
      return send(res, 200, fs.readFileSync(full), MIME[ext] || "application/octet-stream");
    }
    return send(res, 404, "not found", "text/plain");
  } catch (e) {
    return send(res, 500, { error: String(e.message || e) });
  }
});

server.listen(PORT, () => {
  console.log(`\n  ReRoute VC CRM running →  http://localhost:${PORT}\n`);
  console.log(`  Anthropic key: ${API_KEY ? "loaded ✓" : "NOT FOUND ✗ (intro generation disabled)"}`);
  console.log(
    `  Store: ${KV_ON ? "Cloudflare KV ✓ (in sync with the deployed Worker; local files mirror it)" : "local files (no CF_API_TOKEN — offline mode)"}`
  );
  const vcs = readJSON(VCS_FILE, []);
  console.log(`  Investors loaded: ${vcs.length}\n`);
});
