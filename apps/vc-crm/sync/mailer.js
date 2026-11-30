#!/usr/bin/env node
// ReRoute CRM — outbox mailer. Sends the intro asks the CRM has queued, through
// Zoho, from your own mailbox so replies land in your inbox and thread normally.
//
// Why this runs here and not in the Worker: Workers cannot open an SMTP
// connection. Queueing in D1 and draining from a box also means a send attempted
// while the box is down waits in the queue instead of disappearing.
//
// A message that carries files goes out as multipart/mixed. The bytes are not in
// the row: the row names them, and this job pulls them a slice at a time from
// /api/sync/file and writes each slice onto the socket as it arrives, so sending
// a 10 MB deck costs this box a few hundred KB of memory rather than 10 MB.
//
// Scheduling is not implemented here on purpose. A message with a send_after in
// the future is simply absent from /api/sync/outbox until it is due, so this job
// keeps no clock and a delayed send cannot go out early because the box's time
// drifted.
//
// Environment:
//   RR_URL     https://reroute-vc-crm.pages.dev   (default)
//   RR_TOKEN   the SYNC_TOKEN secret set on the Worker
//   ZOHO_USER  the full Zoho address you send from, e.g. sean@getreroute.com
//   ZOHO_PASS  an app-specific password from Zoho Mail (not your login password)
//   ZOHO_HOST  smtp.zoho.com (default) — use smtp.zoho.eu / .in for those regions
//   ZOHO_PORT  465 (default, implicit TLS)
//   MAIL_NAME  the display name on the From header (default "Sean")
//
// Usage:
//   node mailer.js            drain leased intents; deterministic simulation by default
// Live SMTP additionally requires server mode=live and RR_ENABLE_LIVE_DELIVERY=1.
//   node mailer.js --dry-run  show what would be sent, touch nothing
//   node mailer.js --once     send at most one message (useful for a first test)
//   node mailer.js --check    log in to Zoho and hang up, sending nothing

const tls = require("tls");
const crypto = require("crypto");

const URL_BASE = (process.env.RR_URL || "https://reroute-vc-crm.pages.dev").replace(/\/$/, "");
const TOKEN = process.env.RR_TOKEN || "";
const USER = process.env.ZOHO_USER || "";
const PASS = process.env.ZOHO_PASS || "";
const HOST = process.env.ZOHO_HOST || "smtp.zoho.com";
const PORT = Number(process.env.ZOHO_PORT || 465);
const FROM_NAME = process.env.MAIL_NAME || "Sean";

const DRY = process.argv.includes("--dry-run");
const ONCE = process.argv.includes("--once");
const CHECK = process.argv.includes("--check");

async function api(route, opts = {}) {
  const r = await fetch(`${URL_BASE}${route}`, {
    method: opts.method || "GET",
    headers: { authorization: `Bearer ${TOKEN}`, ...(opts.body ? { "content-type": "application/json" } : {}) },
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  const j = await r.json().catch(() => ({ error: `HTTP ${r.status}` }));
  if (!r.ok || j.error) throw new Error(j.error || `HTTP ${r.status}`);
  return j;
}

// What a message says it is carrying. Stored on the row as JSON so this job
// needs no second query to know whether the mail is a simple text part or a
// multipart, and a malformed value sends the mail without files rather than
// failing the send.
function attachmentsOf(msg) {
  if (!msg.attachments) return [];
  let list;
  try { list = typeof msg.attachments === "string" ? JSON.parse(msg.attachments) : msg.attachments; }
  catch (_) { throw new Error("invalid attachment metadata"); }
  if (!Array.isArray(list) || list.some((f) => !f || (!Number.isInteger(f.id) && typeof f.data !== "string") || (f.id !== undefined && f.id <= 0)))
    throw new Error("invalid attachment metadata");
  return list;
}
function validMessageId(value) {
  return typeof value === "string" && /^<[^<>\s\r\n]+@[^<>\s\r\n]+>$/.test(value);
}
function validateHeaders({ to, toName, cc, bcc, subject, from, replyTo, attachments = [] }) {
  for (const value of [to, toName, cc, bcc, subject, from, replyTo])
    if (/[\r\n]/.test(String(value || ""))) throw new Error("newline in mail header");
  if (!to || !subject) throw new Error("recipient and subject required");
  for (const recipient of [to, ...addrList(cc), ...addrList(bcc), ...(from ? [from] : []), ...(replyTo ? [replyTo] : [])])
    if (!/^[^<>\s@]+@[^<>\s@]+$/.test(recipient)) throw new Error("invalid envelope recipient");
  for (const f of attachments)
    if (/[\r\n]/.test(String(f.mime || ""))) throw new Error("newline in attachment media type");
}

// One base64 slice of one attachment. The CRM holds files as slices on raw
// offsets that are multiples of three, so these concatenate into the encoding of
// the whole file and neither end has to hold it in memory.
const fileChunk = (id, seq) => api(`/api/sync/file?id=${encodeURIComponent(id)}&seq=${seq}`);

// A filename in a header, under whichever parameter the header wants: Content-
// Type says `name`, Content-Disposition says `filename`. Both get an ASCII
// fallback and, when the real name needs it, the RFC 2231 encoded form — a deck
// called "ReRoute — seed.pdf" is the normal case and a raw em dash is not legal
// in a header.
function nameParams(key, name) {
  const plain = String(name || "file");
  const ascii = plain.replace(/[^\x20-\x7e]/g, "_").replace(/["\\]/g, "_");
  const enc = encodeURIComponent(plain).replace(/'/g, "%27");
  return `${key}="${ascii}"${ascii === plain ? "" : `; ${key}*=UTF-8''${enc}`}`;
}

// ---- a very small SMTP client (implicit TLS, AUTH LOGIN) --------------------
// Deliberately dependency-free: this box should not need an npm install to send
// mail, and the protocol surface we use is four commands wide.
const addrList = (s) =>
  String(s || "")
    .split(/[,;\s]+/)
    .map((x) => x.trim())
    .filter(Boolean);

function smtpSend({ to, toName, cc, bcc, subject, body, bodyHtml = "", attachments = [], verifyOnly,
  messageId: stableMessageId, beforeTransmit, from, replyTo = "", allowLive = false }, dependencies = {}) {
  if (!allowLive) return Promise.reject(Object.assign(new Error("live SMTP delivery is disabled"), { deliveryOutcome: "retryable_pre_accept_failure", retryable: false }));
  if (!USER || !PASS) return Promise.reject(Object.assign(new Error("SMTP credentials are unavailable"), { deliveryOutcome: "retryable_pre_accept_failure", retryable: false }));
  if (!USER || !PASS) return Promise.reject(Object.assign(new Error("SMTP credentials are unavailable"), { deliveryOutcome: "retryable_pre_accept_failure", retryable: false }));
  if (!verifyOnly) {
    if (!from || from.toLowerCase() !== USER.toLowerCase()) return Promise.reject(Object.assign(new Error("approved sender does not match configured mailbox"), { deliveryOutcome: "retryable_pre_accept_failure", retryable: false }));
    if (!validMessageId(stableMessageId)) return Promise.reject(new Error("durable preassigned Message-ID required"));
    try { validateHeaders({ to, toName, cc, bcc, subject, from, replyTo, attachments }); }
    catch (e) { e.deliveryOutcome = "retryable_pre_accept_failure"; e.retryable = false; return Promise.reject(e); }
  }
  return new Promise((resolve, reject) => {
    // Set when the message is written, handed back so the CRM can watch for a
    // reply to it.
    let messageId = stableMessageId || "";
    let transmissionStarted = false, accepted = false, settled = false;
    const socket = (dependencies.connect || tls.connect)({ host: HOST, port: PORT, servername: HOST }, () => {});
    socket.setEncoding("utf8");
    // 60s rather than 30: with an attachment the gaps between writes are slice
    // fetches from the CRM, and the idle clock counts them.
    socket.setTimeout(60000);

    let buffer = "";
    let waiting = null;
    // What we last asked the server, so a refusal says which step it refused.
    // With cc and bcc there can be several RCPT TO commands, and "550 user
    // unknown" is only useful if it comes with the address that was unknown.
    // Never set from a line carrying the password.
    let stage = "connect";
    const fail = (e) => {
      if (settled) return;
      settled = true;
      const error = e instanceof Error ? e : new Error(String(e));
      error.deliveryOutcome = accepted ? "provider_accepted" : transmissionStarted ? "delivery_unknown" : "retryable_pre_accept_failure";
      error.retryable = !transmissionStarted && !error.smtpPermanent && error.retryable !== false;
      error.messageId = messageId;
      socket.destroy();
      reject(error);
    };
    socket.on("timeout", () => fail(new Error("SMTP timed out")));
    socket.on("error", fail);
    socket.on("close", () => { if (!settled) fail(new Error("SMTP closed before a known outcome")); });
    socket.on("data", (chunk) => {
      buffer += chunk;
      // A reply ends on a line whose 4th character is a space ("250 OK"),
      // as opposed to the "250-" continuation form.
      const lines = buffer.split("\r\n").filter(Boolean);
      const last = lines[lines.length - 1] || "";
      if (!/^\d{3} /.test(last)) return;
      const reply = buffer;
      buffer = "";
      if (waiting) {
        const { expect, resolve: go } = waiting;
        waiting = null;
        if (!reply.startsWith(String(expect))) {
          const error = new Error(`SMTP at ${stage}: expected ${expect}, got ${reply.trim().slice(0, 200)}`);
          error.smtpPermanent = /^[5]/.test(reply);
          // An explicit final rejection proves no acceptance, unlike a lost response.
          if (expect === 250 && transmissionStarted && /^[45]\d{2} /.test(reply)) transmissionStarted = false;
          return fail(error);
        }
        go(reply);
      }
    });

    const expect = (code) => new Promise((go) => (waiting = { expect: code, resolve: go }));
    // `label` exists so the two base64 credential lines can be described without
    // being quoted into an error message that gets stored in the database.
    const send = (line, code, label) => {
      stage = label || line;
      const p = expect(code);
      socket.write(line + "\r\n");
      return p;
    };

    const b64 = (s) => Buffer.from(s, "utf8").toString("base64");
    const addr = (name, email) => (name ? `"${name.replace(/"/g, "")}" <${email}>` : `<${email}>`);

    (async () => {
      await expect(220);
      await send(`EHLO ${HOST}`, 250);
      await send("AUTH LOGIN", 334);
      await send(b64(USER), 334, "AUTH (username)");
      await send(b64(PASS), 235, "AUTH (password)");
      if (verifyOnly) {
        await send("QUIT", 221);
        settled = true;
        socket.end();
        return resolve();
      }
      await send(`MAIL FROM:<${USER}>`, 250);
      // Every recipient needs its own RCPT TO. The Cc header below is only what
      // the reader sees: it is this envelope that decides who actually gets it,
      // which is also why Bcc appears here and in no header.
      const ccList = addrList(cc);
      const bccList = addrList(bcc);
      for (const rcpt of [to, ...ccList, ...bccList]) await send(`RCPT TO:<${rcpt}>`, 250);
      // Persist/fence the dispatch boundary before DATA; a stale lease aborts here.
      if (typeof beforeTransmit !== "function") throw new Error("dispatch attempt guard required");
      try { await beforeTransmit(); }
      catch (error) { error.retryable = false; throw error; }
      await send("DATA", 354);

      // Body goes out base64-encoded: it keeps UTF-8 intact and sidesteps both
      // line-length limits and SMTP's leading-dot escaping.
      const encoded = Buffer.from(body, "utf8").toString("base64").replace(/(.{76})/g, "$1\r\n");
      // Kept, not discarded: a reply names this id in In-Reply-To, which is how
      // replies.js later works out that someone answered.
      // The durable intent supplies this ID; retries never mint a replacement.
      messageId = stableMessageId;
      // A boundary must not occur in any part. Random, and the parts are base64,
      // whose alphabet excludes the underscores.
      const bound = `__rr_${crypto.randomUUID().replace(/-/g, "")}__`;
      const html = String(bodyHtml || "").trim();
      // FOUR SHAPES, AND THE NESTING MATTERS.
      //
      // A formatted email is multipart/alternative: the same message twice, plain
      // first and HTML second, and the client shows the last part it understands.
      // Plain has to come first or a text-only reader gets the markup.
      //
      // With attachments as well, alternative nests INSIDE mixed. The other way
      // round tells the client that the files are an alternative rendering of the
      // message, and it will show one and hide the rest.
      const alt = html ? `__rr_alt_${crypto.randomUUID().replace(/-/g, "")}__` : "";
      const multipart = attachments.length > 0;
      const htmlEncoded = html ? Buffer.from(html, "utf8").toString("base64").replace(/(.{76})/g, "$1\r\n") : "";
      // The two bodies, as their own block, so it can go at the top level or
      // inside the mixed envelope without the parts being written twice.
      const bodyBlock = () =>
        html
          ? `--${alt}\r\n` +
            'Content-Type: text/plain; charset="utf-8"\r\n' +
            "Content-Transfer-Encoding: base64\r\n\r\n" +
            `${encoded}\r\n` +
            `--${alt}\r\n` +
            'Content-Type: text/html; charset="utf-8"\r\n' +
            "Content-Transfer-Encoding: base64\r\n\r\n" +
            `${htmlEncoded}\r\n` +
            `--${alt}--\r\n`
          : 'Content-Type: text/plain; charset="utf-8"\r\n' +
            "Content-Transfer-Encoding: base64\r\n\r\n" +
            `${encoded}\r\n`;
      const headers = [
        `From: <${from}>`,
        ...(replyTo ? [`Reply-To: <${replyTo}>`] : []),
        `To: ${addr(toName, to)}`,
        ...(ccList.length ? [`Cc: ${ccList.map((a) => `<${a}>`).join(", ")}`] : []),
        `Subject: ${subject}`,
        `Date: ${new Date().toUTCString()}`,
        `Message-ID: ${messageId}`,
        "MIME-Version: 1.0",
        ...(multipart
          ? [`Content-Type: multipart/mixed; boundary="${bound}"`]
          : html
            ? [`Content-Type: multipart/alternative; boundary="${alt}"`]
            : ['Content-Type: text/plain; charset="utf-8"', "Content-Transfer-Encoding: base64"]),
      ].join("\r\n");

      // Respecting backpressure, because an attachment is written in dozens of
      // pieces and ignoring the return of write() would buffer the whole file in
      // this process — the one thing the slicing exists to avoid.
      const put = (s) =>
        new Promise((go) => {
          if (socket.write(s)) go();
          else socket.once("drain", go);
        });

      // Install the final reply listener before writes: a fast fixture/provider may
      // respond before the final put promise continuation runs.
      const acceptance = expect(250);
      transmissionStarted = true;
      await put(`${headers}\r\n\r\n`);
      if (!multipart) {
        // The header already declared which of the two this is, so the body is
        // either the alternative block or the bare base64 that used to be here.
        await put(html ? `${bodyBlock()}.\r\n` : `${encoded}\r\n.\r\n`);
      } else {
        await put(
          `--${bound}\r\n` +
            (html ? `Content-Type: multipart/alternative; boundary="${alt}"\r\n\r\n` : "") +
            bodyBlock()
        );
        for (const f of attachments) {
          await put(
            `--${bound}\r\n` +
              `Content-Type: ${f.mime || "application/octet-stream"}; ${nameParams("name", f.name)}\r\n` +
              `Content-Disposition: attachment; ${nameParams("filename", f.name)}\r\n` +
              "Content-Transfer-Encoding: base64\r\n\r\n"
          );
          // Wrapped at 76 characters across slice boundaries: a slice is a
          // multiple of four base64 characters but not of 76, so whatever is
          // left over starts the next line rather than ending this one short.
          let rest = "";
          // A caller outside the CRM (send_one.js) hands the base64 over
          // directly; a queued message names a file the CRM holds in slices.
          if (f.data) {
            rest = f.data;
          } else {
            let seq = 0;
            let chunks = 1;
            while (seq < chunks) {
              const part = await fileChunk(f.id, seq);
              chunks = Number(part.chunks) || 1;
              rest += part.data;
              const cut = Math.floor(rest.length / 76) * 76;
              if (cut) await put(rest.slice(0, cut).replace(/(.{76})/g, "$1\r\n"));
              rest = rest.slice(cut);
              seq++;
            }
          }
          if (f.data) {
            const cut = Math.floor(rest.length / 76) * 76;
            if (cut) await put(rest.slice(0, cut).replace(/(.{76})/g, "$1\r\n"));
            rest = rest.slice(cut);
          }
          await put(rest ? `${rest}\r\n` : "");
        }
        await put(`--${bound}--\r\n.\r\n`);
      }
      await acceptance;
      accepted = true;
      settled = true;
      // QUIT failure cannot undo provider acceptance or turn it into retryable mail.
      resolve({ messageId, outcome: "provider_accepted", source: "smtp" });
      try { socket.write("QUIT\r\n"); socket.end(); } catch (_) { socket.destroy(); }
    })().catch(fail);
  });
}

async function fixtureProvider(message) {
  await message.beforeTransmit();
  return { messageId: message.messageId, outcome: "provider_accepted", source: "fixture", simulated: true };
}

// One already-leased intent. Errors are returned with truthful delivery states;
// acknowledgement ambiguity is never routed through the retryable-send branch.
async function dispatchClaimedMessage(msg, { mode, apiClient = api, send = smtpSend, fixtureSend = fixtureProvider,
  liveEnabled = false, now = Date.now } = {}) {
  if (!["simulation", "live"].includes(mode)) throw new Error("dispatch mode required");
  if (!msg || !Number.isInteger(msg.id) || !msg.lease_token || !Number.isFinite(msg.lease_expires_at) || msg.lease_expires_at <= now() || !validMessageId(msg.message_id))
    throw new Error("valid current lease and durable Message-ID required");
  const identity = { id: msg.id, lease_token: msg.lease_token, message_id: msg.message_id };
  const evidence = { source: mode === "simulation" ? "fixture" : "smtp", simulated: mode === "simulation" };
  let boundaryStarted = false, transportResult;
  const acknowledge = (outcome, extra = {}) => apiClient("/api/sync/outbox", {
    method: "POST", body: { ...identity, ...evidence, outcome, ...extra },
  });
  const beforeTransmit = async () => {
    const result = await apiClient("/api/sync/outbox/attempt", { method: "POST", body: identity });
    if (!result || !result.ok || result.mode !== mode) throw new Error("dispatch attempt authority rejected or mode changed");
    boundaryStarted = true;
  };
  try {
    const attachments = attachmentsOf(msg);
    validateHeaders({ to: msg.to_email, toName: msg.to_name, cc: msg.cc, bcc: msg.bcc, subject: msg.subject, from: msg.sender, replyTo: msg.reply_to, attachments });
    if (mode === "live" && (!msg.sender || msg.sender.toLowerCase() !== USER.toLowerCase())) throw Object.assign(new Error("approved sender does not match configured mailbox"), { retryable: false });
    if (mode === "live" && !liveEnabled) throw Object.assign(new Error("live delivery is disabled locally"), { retryable: false });
    transportResult = await (mode === "simulation" ? fixtureSend : send)({
      to: msg.to_email, toName: msg.to_name, cc: msg.cc, bcc: msg.bcc, subject: msg.subject,
      body: msg.body, bodyHtml: msg.body_html || "", attachments, messageId: msg.message_id, from: msg.sender, replyTo: msg.reply_to || "",
      beforeTransmit, allowLive: mode === "live" && liveEnabled,
    });
    if (!boundaryStarted || !transportResult || transportResult.messageId !== msg.message_id || transportResult.outcome !== "provider_accepted")
      throw Object.assign(new Error("transport did not return bound acceptance evidence"), { deliveryOutcome: boundaryStarted ? "delivery_unknown" : "retryable_pre_accept_failure" });
  } catch (error) {
    const outcome = error.deliveryOutcome || (boundaryStarted ? "delivery_unknown" : "retryable_pre_accept_failure");
    const detail = { error: String(error.message || error).slice(0, 300), retryable: outcome === "retryable_pre_accept_failure" && error.retryable === true };
    try { await acknowledge(outcome, detail); }
    catch (_) { return { ...identity, ...evidence, outcome: "delivery_unknown", observed_outcome: outcome, acknowledgement_unknown: true, error: detail.error }; }
    return { ...identity, ...evidence, outcome, ...detail };
  }
  try {
    await acknowledge("provider_accepted");
    return { ...identity, ...evidence, outcome: "provider_accepted" };
  } catch (_) {
    // A successful provider handoff followed by a failed/uncertain CRM ack is
    // not a failed message. Reconciliation must preserve acceptance evidence.
    const detail = { observed_outcome: "provider_accepted", acknowledgement_unknown: true, error: "acceptance acknowledgement unavailable" };
    try { await acknowledge("delivery_unknown", detail); } catch (_) { /* durable lease remains quarantined/reconcilable */ }
    return { ...identity, ...evidence, outcome: "delivery_unknown", ...detail };
  }
}

async function drainOnce({ apiClient = api, liveEnabled = false, send = smtpSend, fixtureSend = fixtureProvider, limit = 50 } = {}) {
  const claimed = await apiClient("/api/sync/outbox/claim", { method: "POST", body: { limit, worker_id: `mailer-${process.pid}` } });
  if (!claimed || !["simulation", "live"].includes(claimed.mode) || !Array.isArray(claimed.pending)) throw new Error("invalid leased dispatch response");
  const outcomes = [];
  for (const msg of claimed.pending) outcomes.push(await dispatchClaimedMessage(msg, { mode: claimed.mode, apiClient, liveEnabled, send, fixtureSend }));
  return outcomes;
}

async function main() {
  const liveEnabled = process.env.RR_ENABLE_LIVE_DELIVERY === "1";
  if (CHECK) {
    if (!liveEnabled) throw new Error("live SMTP authentication check is disabled");
    if (!USER || !PASS) throw new Error("ZOHO_USER and ZOHO_PASS must both be set");
    await smtpSend({ verifyOnly: true, allowLive: true });
    console.log("SMTP authentication checked; no message sent");
    return;
  }
  if (!TOKEN) throw new Error("RR_TOKEN is not set");
  if (DRY) {
    const { pending = [] } = await api("/api/sync/outbox");
    console.log(`dry run: ${pending.length} preview rows; no lease acquired and no delivery attempted`);
    return;
  }
  const outcomes = await drainOnce({ liveEnabled, limit: ONCE ? 1 : 50 });
  for (const result of outcomes) console.log(`${result.simulated ? "SIMULATION" : "DELIVERY"} #${result.id}: ${result.outcome}${result.acknowledgement_unknown ? " (reconciliation required)" : ""}`);
  if (outcomes.some((r) => r.outcome !== "provider_accepted")) process.exitCode = 2;
}

// Only drain the CRM outbox when this file is run directly. Required as a module it exposes
// smtpSend and nothing else, so a one-off send can reuse the Zoho path without touching the queue.
if (require.main === module) {
  main().catch((e) => {
    console.error("error:", e.message);
    process.exit(1);
  });
}

module.exports = { smtpSend, attachmentsOf, validMessageId, validateHeaders, fixtureProvider, dispatchClaimedMessage, drainOnce };
