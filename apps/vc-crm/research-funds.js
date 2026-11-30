#!/usr/bin/env node
// Researches fund size, notable partners, and notable portfolio companies for every
// investor in data/vcs.json, using Claude with the server-side web search tool.
//
//   node research-funds.js --limit 5            a pilot run, cheapest way to sanity-check
//   node research-funds.js                      work through everything not yet done
//   node research-funds.js --ids equal,vinyl    only these firms
//   node research-funds.js --recheck            redo firms already in the ledger
//
// Results land in data/fund_profiles.jsonl, one JSON object per line, appended as each
// firm completes. That is the resume mechanism: a re-run skips every id already in the
// file, so a killed run costs nothing but the firm it was mid-way through.
//
// It never writes vcs.json. That file carries partner links the raw/ research dirs do
// not, and a job that rewrites it from a stale in-memory copy loses them — so the fund
// data lands beside it and is joined at read time instead.

const fs = require("fs");
const os = require("os");
const path = require("path");
const Anthropic = require("@anthropic-ai/sdk");

const ROOT = __dirname;
const arg = (name, fallback = null) => {
  const i = process.argv.indexOf(`--${name}`);
  return i > -1 ? process.argv[i + 1] ?? true : fallback;
};

// --input/--ledger let the sourced imports (D1 custom_investors dumped to a file) run
// through the same pipeline without touching vcs.json's ledger.
const VCS = path.resolve(arg("input", path.join(ROOT, "data", "vcs.json")));
const LEDGER = path.resolve(arg("ledger", path.join(ROOT, "data", "fund_profiles.jsonl")));
const has = (name) => process.argv.includes(`--${name}`);

const MODEL = arg("model", "claude-opus-5");
const EFFORT = arg("effort", "medium");
const CONCURRENCY = Number(arg("concurrency", 4));
const LIMIT = Number(arg("limit", 0));

// Same loader server.js uses — the key lives in ~/.env, never in the repo.
function loadEnvKey() {
  if (process.env.ANTHROPIC_API_KEY) return process.env.ANTHROPIC_API_KEY;
  for (const f of [path.join(os.homedir(), ".env"), path.join(ROOT, ".env")]) {
    try {
      for (const line of fs.readFileSync(f, "utf8").split("\n")) {
        const m = line.match(/^\s*ANTHROPIC_API_KEY\s*=\s*(.+?)\s*$/);
        if (m) return m[1].replace(/^["']|["']$/g, "");
      }
    } catch (_) {}
  }
  return null;
}

const apiKey = loadEnvKey();
if (!apiKey) {
  console.error("No ANTHROPIC_API_KEY in the environment or ~/.env");
  process.exit(1);
}
const client = new Anthropic({ apiKey, maxRetries: 4, timeout: 600000 });

// Strict tool use rather than a JSON-in-prose instruction: the schema is enforced at the
// tool-call layer, so a malformed shape is the model's problem to retry, not this script's
// problem to parse. Amounts are USD numbers so they can be sorted and banded; the verbatim
// wording lives alongside them because "$175M Fund II" and "$175M AUM" are different facts.
const nullableNumber = { anyOf: [{ type: "number" }, { type: "null" }] };
const SAVE_TOOL = {
  name: "save_fund_profile",
  description:
    "Record the researched profile for this firm. Call this exactly once, after searching. " +
    "Leave a field empty or null when the research did not establish it — never estimate.",
  strict: true,
  input_schema: {
    type: "object",
    properties: {
      firm: { type: "string", description: "The firm's name as its own site writes it." },
      latest_fund_usd: { ...nullableNumber, description: "Size of the most recent fund in USD, e.g. 175000000." },
      latest_fund_name: { type: "string", description: 'e.g. "Fund III", "Opportunity Fund I". Empty if unnamed.' },
      latest_fund_year: { ...nullableNumber, description: "Year the most recent fund closed." },
      aum_usd: { ...nullableNumber, description: "Total assets under management in USD, if stated separately." },
      fund_size_evidence: {
        type: "string",
        description: "One sentence quoting or citing what the source actually said about size.",
      },
      notable_partners: {
        type: "array",
        description: "Up to 5 investors at the firm with a name in the market. Empty if none are notable.",
        items: {
          type: "object",
          properties: {
            name: { type: "string" },
            title: { type: "string" },
            note: { type: "string", description: "Why they are known — a board seat, a prior company, a thesis." },
          },
          required: ["name", "title", "note"],
          additionalProperties: false,
        },
      },
      notable_companies: {
        type: "array",
        description: "Up to 8 recognizable portfolio companies. Headline names, not the ReRoute-relevant ones.",
        items: {
          type: "object",
          properties: {
            name: { type: "string" },
            note: { type: "string", description: "What the company is, and the stage they came in at if stated." },
          },
          required: ["name", "note"],
          additionalProperties: false,
        },
      },
      check_min_usd: { ...nullableNumber, description: "Smallest typical first check in USD, as stated." },
      check_max_usd: { ...nullableNumber, description: "Largest typical first check in USD, as stated." },
      check_avg_usd: { ...nullableNumber, description: "Average or typical first check in USD. If only a range is stated, its midpoint." },
      check_evidence: { type: "string", description: "One sentence citing what the source said about check size. Empty if nothing found." },
      leads_rounds: { anyOf: [{ type: "boolean" }, { type: "null" }], description: "true if they lead/price rounds, false if they only follow, null if unknown." },
      ideal_partner: {
        type: "object",
        description: "The one current investing partner best matched to ReRoute (see prompt). Empty strings if no current partner could be identified.",
        properties: {
          name: { type: "string" },
          title: { type: "string" },
          why: { type: "string", description: "One sentence: their focus, deals or board seats that match ReRoute." },
          linkedin: { type: "string", description: "LinkedIn profile URL if found, else empty." },
        },
        required: ["name", "title", "why", "linkedin"],
        additionalProperties: false,
      },
      confidence: {
        type: "string",
        enum: ["high", "medium", "low"],
        description: "high = the firm's own site or a named publication; low = inference from thin sourcing.",
      },
      sources: { type: "array", items: { type: "string" }, description: "URLs actually read." },
      notes: { type: "string", description: "Anything a reader would want flagged — a wind-down, a rebrand, a merger." },
    },
    required: [
      "firm", "latest_fund_usd", "latest_fund_name", "latest_fund_year", "aum_usd",
      "fund_size_evidence", "notable_partners", "notable_companies", "check_min_usd", "check_max_usd",
      "check_avg_usd", "check_evidence", "leads_rounds", "ideal_partner", "confidence", "sources", "notes",
    ],
    additionalProperties: false,
  },
};

const SYSTEM =
  "You research venture capital firms and report only what sources actually say. " +
  "Search the web before answering — the firm's own site first, then SEC Form D filings, then " +
  "reputable trade press. Never estimate a fund size, invent a partner, or attribute a portfolio " +
  "company you did not see named. A firm with nothing published is a legitimate result: return " +
  "nulls and empty arrays with confidence 'low' rather than filling the shape. " +
  "Firms share names — confirm you are on the venture firm the prompt describes before reporting, " +
  "and say so in `notes` if you could not.";

const REROUTE =
  "ReRoute is marketplace workflow software for consumer brands: it recaptures the margin that " +
  "third-party resellers take on a brand's Amazon, Walmart and eBay sales. It is raising a $3M seed.";

function prompt(v) {
  const bits = [`Firm: ${v.firm}`];
  if (v.website) bits.push(`Website: ${v.website}`);
  if (v.hq) bits.push(`HQ: ${v.hq}`);
  if (Array.isArray(v.stages) && v.stages.length) bits.push(`Stages: ${v.stages.join(", ")}`);
  if (v.type) bits.push(`Type: ${v.type}`);
  return (
    bits.join("\n") +
    "\n\nResearch this firm and record: the size of its most recent fund (and total AUM if " +
    "separately stated), its typical first check size (min, max, average) and whether it leads, " +
    "its notable partners, and its notable portfolio companies.\n\n" +
    "Also pick the single current investing partner best matched to ReRoute: " + REROUTE +
    " Prefer a partner who covers commerce, retail, marketplaces, consumer brands or B2B SaaS, " +
    "or sits on boards of such companies. They must still be at the firm. " +
    "Then call save_fund_profile once."
  );
}

// One firm, one conversation. Server tools can stop a turn with `pause_turn` when the
// search loop hits its iteration cap; resuming is just re-sending what we have.
async function research(v) {
  const messages = [{ role: "user", content: prompt(v) }];
  let usage = { input: 0, output: 0, searches: 0 };

  for (let turn = 0; turn < 6; turn++) {
    const res = await client.messages.create({
      model: MODEL,
      max_tokens: 8000,
      system: SYSTEM,
      output_config: { effort: EFFORT },
      tools: [{ type: "web_search_20260209", name: "web_search" }, SAVE_TOOL],
      messages,
    });

    usage.input += res.usage.input_tokens || 0;
    usage.output += res.usage.output_tokens || 0;
    usage.searches += res.usage.server_tool_use?.web_search_requests || 0;

    if (res.stop_reason === "refusal") throw new Error("refused: " + (res.stop_details?.category || "unknown"));

    const call = res.content.find((b) => b.type === "tool_use" && b.name === "save_fund_profile");
    if (call) return { profile: call.input, usage, model: res.model };

    if (res.stop_reason === "pause_turn") {
      messages.push({ role: "assistant", content: res.content });
      continue;
    }
    // Ended its turn with prose instead of the tool call. Ask once, plainly.
    messages.push({ role: "assistant", content: res.content });
    messages.push({ role: "user", content: "Call save_fund_profile now with what you found. Use nulls and empty arrays for anything you could not establish." });
  }
  throw new Error("no save_fund_profile call after 6 turns");
}

// A tiny worker pool. Concurrency is capped because the whole job is one API key's rate
// limit, and a wide fan-out just converts throughput into 429s the SDK then has to sleep off.
async function pool(items, n, fn) {
  let next = 0;
  const workers = Array.from({ length: Math.min(n, items.length) }, async () => {
    while (next < items.length) {
      const i = next++;
      await fn(items[i], i);
    }
  });
  await Promise.all(workers);
}

function doneIds() {
  const ids = new Set();
  try {
    for (const line of fs.readFileSync(LEDGER, "utf8").split("\n")) {
      if (!line.trim()) continue;
      try {
        const row = JSON.parse(line);
        if (row.id && !row.error) ids.add(row.id);
      } catch (_) {}
    }
  } catch (_) {}
  return ids;
}

(async () => {
  const all = JSON.parse(fs.readFileSync(VCS, "utf8"));
  const only = arg("ids") ? new Set(String(arg("ids")).split(",").map((s) => s.trim())) : null;
  const skip = has("recheck") ? new Set() : doneIds();

  let queue = all.filter((v) => (only ? only.has(v.id) : true) && !skip.has(v.id));
  if (LIMIT > 0) queue = queue.slice(0, LIMIT);

  console.error(
    `${all.length} investors · ${skip.size} already done · ${queue.length} to research` +
      `\nmodel ${MODEL} · effort ${EFFORT} · concurrency ${CONCURRENCY}\n`
  );
  if (!queue.length) return;

  const out = fs.createWriteStream(LEDGER, { flags: "a" });
  const started = Date.now();
  let ok = 0, failed = 0, tokIn = 0, tokOut = 0, searches = 0;

  await pool(queue, CONCURRENCY, async (v) => {
    const t0 = Date.now();
    try {
      const { profile, usage, model } = await research(v);
      tokIn += usage.input; tokOut += usage.output; searches += usage.searches;
      out.write(JSON.stringify({ id: v.id, firm: v.firm, ...profile, _model: model, _usage: usage, _at: Date.now() }) + "\n");
      ok++;
      const size = profile.latest_fund_usd ? `$${(profile.latest_fund_usd / 1e6).toFixed(0)}M` : "—";
      console.error(
        `[${ok + failed}/${queue.length}] ${v.firm}: ${size} · ${profile.notable_partners.length}p · ` +
          `${profile.notable_companies.length}c · ${profile.confidence} · ${((Date.now() - t0) / 1000).toFixed(0)}s`
      );
    } catch (e) {
      failed++;
      out.write(JSON.stringify({ id: v.id, firm: v.firm, error: String(e.message || e), _at: Date.now() }) + "\n");
      console.error(`[${ok + failed}/${queue.length}] ${v.firm}: FAILED — ${e.message || e}`);
    }
  });

  out.end();
  // Priced off the model's list rates so a pilot run tells you what the full sweep costs.
  const rate = MODEL.startsWith("claude-opus") ? [5, 25] : MODEL.startsWith("claude-sonnet") ? [3, 15] : [1, 5];
  const cost = (tokIn / 1e6) * rate[0] + (tokOut / 1e6) * rate[1] + (searches / 1000) * 10;
  console.error(
    `\ndone: ${ok} ok, ${failed} failed in ${((Date.now() - started) / 60000).toFixed(1)} min` +
      `\n${tokIn.toLocaleString()} in · ${tokOut.toLocaleString()} out · ${searches} searches` +
      `\n~$${cost.toFixed(2)} (~$${(cost / Math.max(1, ok)).toFixed(3)} per firm)`
  );
})();
