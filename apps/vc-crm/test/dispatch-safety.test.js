// No provider calls, credentials, subprocesses or sockets. Exercise the actual
// dispatcher with a deterministic fake backend that fences leases and attempts.
const assert = require("assert");
process.env.ZOHO_USER = "sender@example.invalid";
process.env.ZOHO_PASS = "fixture-password";
const { dispatchClaimedMessage, drainOnce, smtpSend } = require("../sync/mailer.js");
const { main: oneOff } = require("../sync/send_one.js");
const msg = (over = {}) => ({ id: 41, lease_token: "fixture-lease", lease_expires_at: 2000,
  message_id: "<durable-intent-41@fixture.invalid>", sender: "sender@example.invalid", reply_to: "reply@example.invalid", to_email: "investor@example.invalid", subject: "Fixture introduction", body: "Fixture only", ...over });
const accepted = async (message) => { await message.beforeTransmit(); return { messageId: message.messageId, outcome: "provider_accepted", source: "smtp" }; };
function backend(over = {}) {
  const calls = []; let begun = false, done = false;
  const api = async (path, options) => {
    const body = options && options.body; calls.push({ path, body });
    if (path.endsWith("/claim")) return { mode: over.mode || "simulation", pending: done ? [] : [msg()] };
    assert.equal(body.lease_token, "fixture-lease"); assert.equal(body.message_id, msg().message_id);
    if (path.endsWith("/attempt")) { if (over.rejectAttempt) throw Error("lease expired"); begun = true; return { ok: true, mode: over.mode || "simulation" }; }
    assert.equal(path, "/api/sync/outbox");
    if (over.rejectAck) throw Error("CRM connection lost");
    if (body.outcome === "provider_accepted") assert(begun);
    done = true; return { ok: true };
  };
  return { api, calls };
}
const tests = [];
const test = (name, fn) => tests.push({ name, fn });
test("simulation never invokes SMTP and reports fixture evidence", async () => {
  const b = backend(); let smtp = 0;
  const r = await dispatchClaimedMessage(msg(), { mode: "simulation", apiClient: b.api, now: () => 1000, liveEnabled: true, send: async () => { smtp++; } });
  assert.equal(smtp, 0); assert.equal(r.outcome, "provider_accepted"); assert.equal(r.simulated, true);
  assert.equal(b.calls[1].body.source, "fixture"); assert.equal(b.calls[1].body.simulated, true);
});
test("live mode remains locally disabled even if server supplies live", async () => {
  const b = backend({ mode: "live" }); let sends = 0;
  const r = await dispatchClaimedMessage(msg(), { mode: "live", apiClient: b.api, now: () => 1000, send: async () => { sends++; } });
  assert.equal(sends, 0); assert.equal(r.outcome, "retryable_pre_accept_failure"); assert.equal(r.retryable, false); assert(!b.calls.some(c => c.path.endsWith("/attempt")));
});
test("expired lease and missing durable identity reject before transport", async () => {
  const b = backend();
  for (const bad of [{ lease_expires_at: 999 }, { message_id: "" }, { lease_token: "" }, { message_id: "<x@a>\r\nBcc: evil" }])
    await assert.rejects(dispatchClaimedMessage(msg(bad), { mode: "simulation", apiClient: b.api, now: () => 1000 }));
  assert.equal(b.calls.length, 0);
});
test("the attempt guard runs before the transport payload boundary", async () => {
  const b = backend({ mode: "live" }); let sends = 0;
  const r = await dispatchClaimedMessage(msg(), { mode: "live", apiClient: b.api, liveEnabled: true, now: () => 1000, send: async m => { assert.equal(b.calls.length, 0); await m.beforeTransmit(); assert(b.calls[0].path.endsWith("/attempt")); sends++; return { messageId: m.messageId, outcome: "provider_accepted" }; } });
  assert.equal(r.outcome, "provider_accepted"); assert.equal(sends, 1);
});
test("rejected stale attempt cannot cross payload boundary", async () => {
  const b = backend({ mode: "live", rejectAttempt: true }); let payload = false;
  const r = await dispatchClaimedMessage(msg(), { mode: "live", apiClient: b.api, liveEnabled: true, now: () => 1000, send: async m => { await m.beforeTransmit(); payload = true; } });
  assert.equal(payload, false); assert.equal(r.outcome, "retryable_pre_accept_failure"); assert.equal(r.retryable, false);
});
test("a lost acceptance response after transmission is unknown, never retryable", async () => {
  const b = backend({ mode: "live" });
  const r = await dispatchClaimedMessage(msg(), { mode: "live", apiClient: b.api, liveEnabled: true, now: () => 1000, send: async m => { await m.beforeTransmit(); throw Error("provider response lost"); } });
  assert.equal(r.outcome, "delivery_unknown"); assert.equal(r.retryable, false); assert.equal(b.calls[1].body.outcome, "delivery_unknown");
});
test("acceptance acknowledgement loss preserves accepted observation without resending", async () => {
  const b = backend({ mode: "live", rejectAck: true }); let sends = 0;
  const r = await dispatchClaimedMessage(msg(), { mode: "live", apiClient: b.api, liveEnabled: true, now: () => 1000, send: async m => { sends++; return accepted(m); } });
  assert.equal(sends, 1); assert.equal(r.outcome, "delivery_unknown"); assert.equal(r.observed_outcome, "provider_accepted"); assert.equal(r.acknowledgement_unknown, true);
  assert.deepEqual(b.calls.slice(1).map(c => c.body.outcome), ["provider_accepted", "delivery_unknown"]); assert(b.calls.every(c => !c.body || c.body.message_id === msg().message_id));
});
test("a stable-id mismatch from transport is quarantined", async () => {
  const b = backend({ mode: "live" });
  const r = await dispatchClaimedMessage(msg(), { mode: "live", apiClient: b.api, liveEnabled: true, now: () => 1000, send: async m => { await m.beforeTransmit(); return { messageId: "<different@fixture.invalid>", outcome: "provider_accepted" }; } });
  assert.equal(r.outcome, "delivery_unknown");
});
test("malformed attachments fail closed instead of silently omitting deck", async () => {
  const b = backend(); let smtp = 0;
  const r = await dispatchClaimedMessage(msg({ attachments: "not-json" }), { mode: "simulation", apiClient: b.api, now: () => 1000, send: async () => smtp++ });
  assert.equal(r.outcome, "retryable_pre_accept_failure"); assert.equal(smtp, 0); assert.equal(r.retryable, false); assert(!b.calls.some(c => c.path.endsWith("/attempt")));
});
test("header injection does not reach attempt or transport", async () => {
  const b = backend();
  const r = await dispatchClaimedMessage(msg({ subject: "hi\r\nBcc: evil@example.invalid" }), { mode: "simulation", apiClient: b.api, now: () => 1000 });
  assert.equal(r.outcome, "retryable_pre_accept_failure"); assert(!b.calls.some(c => c.path.endsWith("/attempt")));
});
test("drain uses POST lease claim, not the old preview GET", async () => {
  const b = backend(); const now = Date.now();
  const api = (path, options) => path.endsWith("/claim") ? (b.calls.push({ path, method: options.method }), Promise.resolve({ mode: "simulation", pending: [msg({ lease_expires_at: now + 100000 })] })) : b.api(path, options);
  await drainOnce({ apiClient: api }); assert.equal(b.calls[0].method, "POST"); assert(b.calls[0].path.endsWith("/claim"));
});
test("invalid/legacy claim response cannot fall back to raw pending sends", async () => {
  await assert.rejects(drainOnce({ apiClient: async () => ({ pending: [msg()] }) }), /invalid leased/);
});
test("direct send_one path cannot bypass approved outbox, even with live flag", async () => {
  let sends = 0;
  await assert.rejects(oneOff({ argv: ["--to", "person@example.invalid", "--subject", "Hi", "--body", "Body"], env: { RR_ENABLE_LIVE_DELIVERY: "1" }, send: async () => sends++ }), /direct sending is disabled/);
  assert.equal(sends, 0);
});
test("one-off dry preview needs no provider credentials and sends nothing", async () => {
  let sends = 0; const r = await oneOff({ argv: ["--dry-run", "--to", "person@example.invalid", "--subject", "Hi", "--body", "Body"], env: {}, send: async () => sends++, log() {} });
  assert.equal(r.sent, false); assert.equal(sends, 0);
});
test("low-level SMTP export is disabled by default without opening sockets", async () => {
  let sockets = 0; await assert.rejects(smtpSend({}, { connect() { sockets++; } }), /disabled/); assert.equal(sockets, 0);
});
(async () => { let failures = 0; for (const t of tests) { try { await t.fn(); console.log("PASS " + t.name); } catch (error) { failures++; console.error("FAIL " + t.name + ": " + error.stack); } } console.log(`${tests.length - failures}/${tests.length} dispatch safety checks passed (no sockets/provider)`); if (failures) process.exitCode = 1; })();
