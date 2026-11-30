// kv.js — Cloudflare Workers KV REST client for the local server + a small CLI.
//
// Lets `node server.js` read/write the SAME KV namespace the deployed Worker
// uses (reroute-crm-CRM), so local and cloud stay in sync on one store. The
// keys match src/worker.js exactly: "crm" (pipeline state) and "custom"
// (custom investors).
//
// Config (read from ~/.env, repo .env, or the environment):
//   CF_API_TOKEN         API token with "Workers KV Storage: Edit" (recommended)
//                        (CLOUDFLARE_API_TOKEN is also accepted)
//   CF_ACCOUNT_ID        optional — auto-resolved from the token if omitted
//   CF_KV_NAMESPACE_ID   optional — defaults to the reroute-crm-CRM namespace
//
// With no token present, isConfigured() is false and server.js falls back to
// local JSON files (offline mode) — nothing breaks.
//
// CLI:  node kv.js status | seed | pull

const fs = require("fs");
const os = require("os");
const path = require("path");
const https = require("https");
const { execFileSync } = require("child_process");

const DEFAULT_NS = "384a4b906f9447e4ad789c1c59bad870"; // reroute-crm-CRM

// ---- load ~/.env (and repo .env) into process.env for any missing keys ----
function loadDotEnv() {
  const files = [path.join(os.homedir(), ".env"), path.join(__dirname, ".env")];
  for (const f of files) {
    let txt;
    try {
      txt = fs.readFileSync(f, "utf8");
    } catch (_) {
      continue;
    }
    for (const line of txt.split("\n")) {
      if (line.trim().startsWith("#")) continue;
      const m = line.match(/^\s*([A-Z0-9_]+)\s*=\s*(.*?)\s*$/);
      if (!m) continue;
      const k = m[1];
      if (process.env[k] != null) continue;
      process.env[k] = m[2].replace(/^["']|["']$/g, "");
    }
  }
}
loadDotEnv();

// A real Cloudflare API token is 40 chars; anything shorter (e.g. a stray
// 32-char account/zone id) is not a usable token, so ignore it and fall through
// to the next auth method rather than sending a credential Cloudflare rejects.
const rawToken = () => process.env.CF_API_TOKEN || process.env.CLOUDFLARE_API_TOKEN || "";
const token = () => (rawToken().length >= 40 ? rawToken() : "");
const globalKey = () => process.env.CF_GLOBAL_API_KEY || process.env.CLOUDFLARE_GLOBAL_API_KEY || "";
const email = () => process.env.CF_API_EMAIL || process.env.CLOUDFLARE_EMAIL || "";
const ns = () => process.env.CF_KV_NAMESPACE_ID || DEFAULT_NS;

// Auth precedence:
//   1. scoped API token  -> REST Bearer (KV-only, recommended)
//   2. global API key + email -> REST X-Auth headers
//   3. neither -> the wrangler CLI, using its `wrangler login` session
function restConfigured() {
  return !!(token() || (globalKey() && email()));
}
function isConfigured() {
  return restConfigured() || wranglerLoggedIn();
}
function authHeaders() {
  if (token()) return { Authorization: "Bearer " + token() };
  return { "X-Auth-Email": email(), "X-Auth-Key": globalKey() };
}

// ---- wrangler CLI backend (no token needed; uses `wrangler login`) ----
function wrangler(args) {
  return execFileSync("npx", ["--yes", "wrangler", ...args], {
    cwd: __dirname,
    encoding: "utf8",
    timeout: 120000,
    maxBuffer: 64 * 1024 * 1024,
    stdio: ["ignore", "pipe", "pipe"],
  });
}
let _wranglerOk = null;
function wranglerLoggedIn() {
  if (_wranglerOk != null) return _wranglerOk;
  try {
    const out = wrangler(["whoami"]);
    _wranglerOk = /account id|logged in|associated with the email/i.test(out);
  } catch (_) {
    _wranglerOk = false;
  }
  return _wranglerOk;
}
function wranglerGet(key) {
  try {
    return wrangler(["kv", "key", "get", key, "--namespace-id", ns()]);
  } catch (e) {
    const msg = String(e.stderr || "") + String(e.stdout || "");
    if (/not found|does not exist|no value|key .* not/i.test(msg)) return null;
    throw new Error("wrangler kv get failed: " + msg.slice(0, 300));
  }
}
function wranglerPut(key, valueString) {
  const tmp = path.join(os.tmpdir(), `kv-${key}-${process.pid}.tmp`);
  fs.writeFileSync(tmp, String(valueString));
  try {
    wrangler(["kv", "key", "put", key, "--path", tmp, "--namespace-id", ns()]);
  } finally {
    try {
      fs.unlinkSync(tmp);
    } catch (_) {}
  }
  return true;
}

// minimal https helper against api.cloudflare.com/client/v4
function apiRequest(method, urlPath, { body, raw } = {}) {
  return new Promise((resolve, reject) => {
    const data = body == null ? null : typeof body === "string" ? body : JSON.stringify(body);
    const req = https.request(
      {
        method,
        hostname: "api.cloudflare.com",
        path: "/client/v4" + urlPath,
        headers: {
          ...authHeaders(),
          ...(data != null
            ? {
                "Content-Type": raw ? "text/plain" : "application/json",
                "Content-Length": Buffer.byteLength(data),
              }
            : {}),
        },
      },
      (res) => {
        let out = "";
        res.on("data", (c) => (out += c));
        res.on("end", () => resolve({ status: res.statusCode, body: out }));
      }
    );
    req.on("error", reject);
    if (data != null) req.write(data);
    req.end();
  });
}

let _accountId = null;
async function accountId() {
  if (process.env.CF_ACCOUNT_ID) return process.env.CF_ACCOUNT_ID;
  if (_accountId) return _accountId;
  const { status, body } = await apiRequest("GET", "/accounts?per_page=50");
  let j;
  try {
    j = JSON.parse(body);
  } catch (_) {
    throw new Error("account lookup: bad response " + body.slice(0, 160));
  }
  if (status >= 400 || !j.success) {
    throw new Error("account lookup failed: " + (j.errors?.[0]?.message || `HTTP ${status}`));
  }
  if (!j.result || !j.result.length) throw new Error("token is not scoped to any account");
  _accountId = j.result[0].id;
  return _accountId;
}

// GET a KV value -> raw stored string, or null if the key is absent.
async function kvGet(key) {
  if (!restConfigured()) return wranglerGet(key);
  const acct = await accountId();
  const { status, body } = await apiRequest(
    "GET",
    `/accounts/${acct}/storage/kv/namespaces/${ns()}/values/${encodeURIComponent(key)}`
  );
  if (status === 404) return null;
  if (status >= 400) throw new Error(`kvGet(${key}) HTTP ${status}: ${body.slice(0, 200)}`);
  return body;
}

// PUT a KV value (stored verbatim as a string). Returns true on success.
async function kvPut(key, valueString) {
  if (!restConfigured()) return wranglerPut(key, valueString);
  const acct = await accountId();
  const { status, body } = await apiRequest(
    "PUT",
    `/accounts/${acct}/storage/kv/namespaces/${ns()}/values/${encodeURIComponent(key)}`,
    { body: String(valueString), raw: true }
  );
  if (status >= 400) throw new Error(`kvPut(${key}) HTTP ${status}: ${body.slice(0, 200)}`);
  return true;
}

module.exports = { isConfigured, kvGet, kvPut, accountId, namespaceId: ns, DEFAULT_NS };

// ---------------------------------------------------------------------------
// CLI: node kv.js [status|seed|pull]
// ---------------------------------------------------------------------------
if (require.main === module) {
  const DATA = path.join(__dirname, "data");
  const CRM_FILE = path.join(DATA, "crm.json");
  const CUSTOM_FILE = path.join(DATA, "custom_investors.json");
  const cmd = (process.argv[2] || "status").toLowerCase();

  (async () => {
    if (!isConfigured()) {
      console.error("✗ No Cloudflare auth found. Either:");
      console.error("    • run 'wrangler login' (browser, no token needed), or");
      console.error("    • add a scoped token to ~/.env as CF_API_TOKEN=... (Workers KV Storage: Edit)");
      process.exit(1);
    }
    const mode = restConfigured() ? "REST token" : "wrangler login";
    try {
      if (cmd === "status") {
        const crm = await kvGet("crm");
        const custom = await kvGet("custom");
        console.log(`auth:       ${mode}`);
        if (restConfigured()) console.log(`account:    ${await accountId()}`);
        console.log(`namespace:  ${ns()}`);
        console.log(`KV 'crm':    ${crm != null ? crm.length + " bytes" : "(empty)"}`);
        console.log(`KV 'custom': ${custom != null ? custom.length + " bytes" : "(empty)"}`);
        return;
      }
      if (cmd === "seed") {
        const crm = fs.readFileSync(CRM_FILE, "utf8");
        const custom = fs.readFileSync(CUSTOM_FILE, "utf8");
        JSON.parse(crm); // validate before pushing
        JSON.parse(custom);
        await kvPut("crm", crm);
        await kvPut("custom", custom);
        console.log(`✓ Seeded KV (crm ${crm.length}b, custom ${custom.length}b) → namespace ${ns()}`);
        return;
      }
      if (cmd === "pull") {
        const crm = await kvGet("crm");
        const custom = await kvGet("custom");
        if (crm != null) {
          JSON.parse(crm);
          fs.writeFileSync(CRM_FILE, crm);
        }
        if (custom != null) {
          JSON.parse(custom);
          fs.writeFileSync(CUSTOM_FILE, custom);
        }
        console.log(`✓ Pulled KV → local files (crm ${crm != null ? "ok" : "empty"}, custom ${custom != null ? "ok" : "empty"})`);
        return;
      }
      console.log("usage: node kv.js [status|seed|pull]");
    } catch (e) {
      console.error("✗ " + (e.message || e));
      process.exit(1);
    }
  })();
}
