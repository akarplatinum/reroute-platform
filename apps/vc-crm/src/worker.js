// ReRoute VC CRM — Cloudflare Worker.
// Serves the CRM UI (static assets) and the API. Pipeline state, activity log,
// trash and custom investors persist to D1 (binding DB); the base investor
// list, competitors, and company brief ship as static assets. Intro generation
// proxies to Claude on Amazon Bedrock, signing each request with SigV4 from
// the AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY secrets.
//
// Auth: per-user accounts in the D1 `users` table, exchanged at /api/login for
// an HMAC-signed session cookie. Replaced HTTP Basic Auth, which had no notion
// of *who* was acting — needed once the CRM went multi-user.
//
// Storage note: this used to be a single KV blob rewritten whole on every save,
// which meant the second person to save silently erased the first's edits.
// Deals are now per-row in D1 and merged by timestamp. See saveCrm().

// Bedrock exposes Claude over two transports, and which one an account can use
// is not a matter of taste — it is what AWS has granted it:
//
//   bedrock-mantle   the Messages API. Takes a bare id ("anthropic.claude-opus-5")
//                    and the first-party request body verbatim. The nicer path.
//   bedrock-runtime  the older InvokeModel path. Takes a cross-region inference
//                    profile id ("us.anthropic.claude-opus-4-6-v1") and a body
//                    carrying `anthropic_version` in place of `model`.
//
// On this account (895576357705) every model mantle serves answers 403 "not
// available for this account" — opus-5, opus-4-8, opus-4-7, sonnet-5, haiku-4-5,
// fable-5, all of them — while the runtime path invokes Opus 4.6, Opus 4.5,
// Sonnet 4.5 and Haiku 4.5 fine. So the default is a runtime profile id, and
// callModel picks the transport from the id's shape rather than from a flag:
// a region-prefixed id is an inference profile, which only runtime accepts.
//
// Override per-deploy with BEDROCK_MODEL_ID. Set it to a bare "anthropic.*" id
// once mantle is opened up for the account and the transport follows along.
const MODEL = "us.anthropic.claude-opus-4-6-v1";

const JSON_TYPE = "application/json; charset=utf-8";
const SESSION_DAYS = 30;

// no-store matters here: these responses are per-user and the edge was observed
// caching them. A cached authenticated payload could otherwise be replayed to
// the other user, or a stale 401 served after a successful sign-in.
const NO_STORE = "no-store, no-cache, must-revalidate";

function json(body, status = 200) {
  return new Response(typeof body === "string" ? body : JSON.stringify(body), {
    status,
    headers: { "content-type": JSON_TYPE, "cache-control": NO_STORE },
  });
}

// Fetch a bundled static asset by absolute path (e.g. "/data/vcs.json").
async function asset(env, request, pathname) {
  const u = new URL(request.url);
  u.pathname = pathname;
  u.search = "";
  return env.ASSETS.fetch(new Request(u.toString(), { method: "GET" }));
}
// EVERY DRAFT WAS RE-READING 1.7MB. The forward route fetches /data/vcs.json to
// find one investor and to map deal ids to firm names, and houseVoice() reads four
// more grounding files, none of which had a cache. On a composer that already
// waits on a model call, that is dead time in front of a spinner.
//
// Safe for the isolate's lifetime because everything under /data/ is a build
// artefact: build.js writes it into .assets/ and a deploy starts a new isolate, so
// a cached copy cannot outlive the file it came from. Nothing here is per-user.
//
// The promise is cached, not the value, so ten concurrent drafts share one read
// instead of racing to do the same work. A failed read is evicted rather than
// kept: caching a fallback would poison every later request in the isolate with a
// blank deck, which reads as the model ignoring the grounding rather than as an
// outage.
const DATA_MEMO = new Map();
function memoAsset(pathname, run) {
  if (!pathname.startsWith("/data/")) return run();
  const hit = DATA_MEMO.get(pathname);
  if (hit) return hit;
  const p = run().catch((e) => {
    DATA_MEMO.delete(pathname);
    throw e;
  });
  DATA_MEMO.set(pathname, p);
  return p;
}

async function assetJSON(env, request, pathname, fallback) {
  try {
    return await memoAsset(pathname, async () => {
      const r = await asset(env, request, pathname);
      if (!r.ok) throw new Error(`asset ${pathname} ${r.status}`);
      return await r.json();
    });
  } catch (_) {
    return fallback;
  }
}
async function assetText(env, request, pathname, fallback) {
  try {
    return await memoAsset(pathname, async () => {
      const r = await asset(env, request, pathname);
      if (!r.ok) throw new Error(`asset ${pathname} ${r.status}`);
      return await r.text();
    });
  } catch (_) {
    return fallback;
  }
}

// P0 fundraising safeguards. This deployment is one workspace; only its configured
// owner may select routes/approve. No client field can enable live dispatch.
const fundraisingMode = (env) => env.FUNDRAISING_MODE === "live" && env.FUNDRAISING_LIVE_ENABLED === "true" ? "live" : "simulation";
const safetyError = (status, message) => Object.assign(new Error(message), { status });
const safetyTenant = (env) => String(env.FUNDRAISING_WORKSPACE || "reroute");
async function requireFundraisingSafety(env) {
  try {
    const row = await env.DB.prepare("SELECT version FROM fundraising_safety_meta WHERE id=1").first();
    if (!row || row.version !== 1) throw new Error("wrong safety migration");
    await env.DB.prepare("SELECT safety_intent_id,safety_approval_id,approved_digest,dispatch_state,dispatch_mode,lease_token,lease_expires_at,transmission_started_at,message_id FROM outbox LIMIT 0").all();
    const guards=await env.DB.prepare("SELECT COUNT(*) n FROM sqlite_master WHERE type='trigger' AND name IN ('file_chunks_complete_no_insert','file_chunks_complete_no_update','files_complete_no_mutation','file_chunks_approved_no_delete','outbox_approved_payload_immutable')").first();
    if(!guards || guards.n!==5) throw new Error("Safety migration guards incomplete");
  } catch (_) { throw safetyError(503, "Fundraising safety migration required; intro sending is disabled."); }
}
async function requireFundraisingOwner(env, me) {
  if (me !== (env.FUNDRAISING_OWNER || "sean") || !(await findUser(env, me)))
    throw safetyError(403, "Only the configured fundraising owner may review, approve or queue an intro.");
}
async function safetyDigest(value) { return hex(await crypto.subtle.digest("SHA-256", enc.encode(JSON.stringify(value)))); }
async function safetyFileManifest(env, ids) {
  const files = await filesFor(env, ids);
  if (files.error) throw safetyError(400, files.error);
  const manifest = [];
  for (const file of files.list) {
    const meta = await env.DB.prepare("SELECT chunks,complete FROM files WHERE id=?1").bind(file.id).first();
    const { results } = await env.DB.prepare("SELECT seq,data FROM file_chunks WHERE file_id=?1 ORDER BY seq").bind(file.id).all();
    if (!meta || !meta.complete || results.length !== meta.chunks || results.some((r, i) => r.seq !== i))
      throw safetyError(409, "Attachment is incomplete; review a complete version.");
    let bytes;
    try { bytes = Uint8Array.from(atob(results.map((r) => r.data).join("")), (c) => c.charCodeAt(0)); }
    catch (_) { throw safetyError(409, "Attachment bytes are invalid."); }
    if (bytes.byteLength !== file.size) throw safetyError(409, "Attachment size changed; review again.");
    manifest.push({ id: file.id, name: file.name, mime: file.mime, size: file.size,
      sha256: hex(await crypto.subtle.digest("SHA-256", bytes)) });
  }
  return manifest;
}
async function canonicalFundraisingPayload(env, request, body) {
  if (body.nudge || body.force) throw safetyError(409, "Nudges and forced alternate sends are not supported by the approved-intro slice; nothing queued.");
  const dealId = String(body.deal_id || "");
  const [base, custom, merges] = await Promise.all([assetJSON(env, request, "/data/vcs.json", []), loadCustom(env), loadMerges(env)]);
  const inv = [...custom, ...base].find((v) => v.id === dealId);
  if (!inv || !inv.firm) throw safetyError(404, "Investor record unavailable; cannot resolve canonical firm.");
  const firmId = String(inv.canonical_firm_id || inv.firm_id || `firm-${await safetyDigest(orgKey(inv.firm))}`);
  const round = String(body.round_id || await settingOr(env, "current_round_id", "raise-2026-12"));
  if (!(await env.DB.prepare("SELECT id FROM fundraising_rounds WHERE id=?1 AND state='active'").bind(round).first()))
    throw safetyError(409, "Round is not registered and active.");
  const to = oneAddr(clip(body.to, 200)).toLowerCase(), toName = clip(body.to_name, 120);
  if (!EMAIL_RE.test(to) || !toName) throw safetyError(400, "Valid recipient and connector name required.");
  const cc = parseAddrs(body.cc), bcc = parseAddrs(body.bcc);
  if (cc.bad.length || bcc.bad.length) throw safetyError(400, "Invalid cc/bcc address.");
  const bodyHtml = tidyRich(cleanRich(clip(body.body_html, 24000)));
  const text = tidyBody(clip(body.body, 8000)) || tidyBody(richToText(bodyHtml));
  const subject = clip(body.subject, 200).trim();
  if (!text || !subject) throw safetyError(400, "Subject and body required.");
  const when = parseSendAfter(body.send_after);
  if (when.error) throw safetyError(400, when.error);
  const zone = String(body.schedule_timezone || "UTC");
  try { new Intl.DateTimeFormat("en-US", { timeZone: zone }).format(); } catch (_) { throw safetyError(400, "Invalid schedule timezone."); }
  if (body.schedule_local) {
    const local = String(body.schedule_local);
    const parts = (at) => {
      const p = Object.fromEntries(new Intl.DateTimeFormat("en-CA", { timeZone: zone, year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",hourCycle:"h23" }).formatToParts(new Date(at)).map((v)=>[v.type,v.value]));
      return `${p.year}-${p.month}-${p.day}T${p.hour}:${p.minute}`;
    };
    if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(local) || !when.at || parts(when.at)!==local)
      throw safetyError(400,"Selected local time does not exist or disagrees with its approved UTC instant.");
    if (parts(when.at-3600000)===local || parts(when.at+3600000)===local)
      throw safetyError(400,"Repeated daylight-saving time needs explicit disambiguation; choose an unambiguous time.");
  }
  const sender = String(env.FUNDRAISING_SENDER || "sean@getreroute.com").toLowerCase();
  const replyTo = String(env.FUNDRAISING_REPLY_TO || sender).toLowerCase();
  const files = await safetyFileManifest(env, body.attachments);
  const deal = await env.DB.prepare("SELECT data FROM deals WHERE id=?1").bind(dealId).first();
  let data = {}; try { data = JSON.parse(deal && deal.data || "{}"); } catch (_) { /* empty */ }
  const mode = fundraisingMode(env);
  const demoUrl = String(body.demo_url || data.brief_url || (mode === "simulation" ? `https://demo.invalid/fixture/${encodeURIComponent(dealId)}` : ""));
  let artifacts = {}; try { artifacts = JSON.parse(await settingOr(env, "fundraising_demo_artifacts", "{}")); } catch (_) { /* invalid config blocks */ }
  const demo = artifacts[demoUrl] || (demoUrl === `https://demo.invalid/fixture/${encodeURIComponent(dealId)}` && mode === "simulation"
    ? { content_revision: "simulation-fixture-v1", capability_revision: "fixture-private-v1" } : {});
  const blockers = [];
  const historical = await env.DB.prepare("SELECT id FROM intros WHERE deal_id=?1 AND (sent_at>0 OR landed_at>0 OR state IN ('sent','replied','landed','passed')) LIMIT 1").bind(dealId).first();
  if (historical) blockers.push("Historical intro activity requires explicit route reconciliation; no automatic resend.");
  if (!demoUrl || !/^https:\/\//.test(demoUrl)) blockers.push("A scoped HTTPS demo URL is required.");
  if (!demo.content_revision || !demo.capability_revision) blockers.push("Demo content/access revisions are unpinned; configure the server artifact registry.");
  if (demo.revoked || (demo.expires_at && demo.expires_at <= Date.now())) blockers.push("Demo link is revoked or expired.");
  if (!files.length) blockers.push("Select the pitch deck attachment before approval.");
  if (!EMAIL_RE.test(sender) || !EMAIL_RE.test(replyTo)) blockers.push("Configured sender/reply-to is invalid.");
  if (mode === "live" && !env.FUNDRAISING_SENDER) blockers.push("Live sender must be explicitly configured.");
  const token = String(body.token || "");
  if (token) {
    const portal = await env.DB.prepare("SELECT revoked,expires_at FROM portals WHERE token=?1").bind(token).first();
    if (!portal || portal.revoked || (portal.expires_at && portal.expires_at <= Date.now())) blockers.push("Connector portal is expired or revoked.");
  }
  const canonical = { tenant_id: safetyTenant(env), round_id: round, firm_id: firmId, deal_id: dealId,
    partner: String((inv.best_partner || {}).name || ""), connector_key: mergedKey(toName, merges), to_name: toName, token,
    sender, reply_to: replyTo, to, cc: cc.list.map((x) => x.toLowerCase()), bcc: bcc.list.map((x) => x.toLowerCase()),
    subject, body: text, body_html: bodyHtml, attachments: files, demo_url: demoUrl,
    demo_content_revision: String(demo.content_revision || ""), demo_capability_revision: String(demo.capability_revision || ""),
    demo_expires_at: Number(demo.expires_at) || 0, send_after: when.at, schedule_timezone: zone, schedule_local: String(body.schedule_local || ""), mode };
  return { canonical, blockers };
}
async function reserveFundraisingRoute(env, canonical, me, expectedRevision) {
  const c = canonical;
  await env.DB.prepare(`INSERT OR IGNORE INTO fundraising_reservations
    (tenant_id,round_id,firm_id,connector_key,created_by,created_at) VALUES(?1,?2,?3,?4,?5,?6)`)
    .bind(c.tenant_id, c.round_id, c.firm_id, c.connector_key, me, Date.now()).run();
  await env.DB.prepare(`UPDATE fundraising_reservations SET state='reserved',connector_key=?1,
    generation=generation+1,revision=revision+1,created_by=?2,created_at=?3
    WHERE tenant_id=?4 AND round_id=?5 AND firm_id=?6 AND state='released'`)
    .bind(c.connector_key,me,Date.now(),c.tenant_id,c.round_id,c.firm_id).run();
  const r = await env.DB.prepare("SELECT * FROM fundraising_reservations WHERE tenant_id=?1 AND round_id=?2 AND firm_id=?3")
    .bind(c.tenant_id, c.round_id, c.firm_id).first();
  if (!r || r.connector_key !== c.connector_key || r.state !== "reserved")
    throw safetyError(409, "This firm already has a selected intro route in this round; alternatives are not sendable.");
  if (expectedRevision !== undefined && Number(expectedRevision) !== r.revision)
    throw safetyError(409, "Intro reservation changed; refresh the opportunity.");
  return r;
}
async function reviewFundraising(env, request, body, me) {
  await requireFundraisingSafety(env); await requireFundraisingOwner(env, me);
  const { canonical, blockers } = await canonicalFundraisingPayload(env, request, body);
  const reservation = await reserveFundraisingRoute(env, canonical, me, body.expected_revision);
  canonical.generation = reservation.generation;
  const digest = await safetyDigest(canonical), id = crypto.randomUUID();
  await env.DB.prepare(`INSERT INTO fundraising_reviews
    (id,tenant_id,round_id,firm_id,connector_key,generation,reservation_revision,digest,payload_json,blockers_json,created_by,created_at)
    VALUES(?1,?2,?3,?4,?5,?6,?7,?8,?9,?10,?11,?12)`)
    .bind(id, canonical.tenant_id, canonical.round_id, canonical.firm_id, canonical.connector_key, canonical.generation,
      reservation.revision, digest, JSON.stringify(canonical), JSON.stringify(blockers), me, Date.now()).run();
  return { review_id: id, digest, canonical, blockers, mode: canonical.mode, reservation_revision: reservation.revision };
}
async function recheckFundraisingReview(env, request, review) {
  const c = JSON.parse(review.payload_json);
  const input = { ...c, attachments: c.attachments.map((f) => f.id) };
  const fresh = await canonicalFundraisingPayload(env, request, input); fresh.canonical.generation = c.generation;
  if (fresh.blockers.length || await safetyDigest(fresh.canonical) !== review.digest)
    throw safetyError(409, "Approved content, artifact, demo access or sender changed; review again.");
  return c;
}
async function approveFundraising(env, request, body, me) {
  await requireFundraisingSafety(env); await requireFundraisingOwner(env, me);
  const review = await env.DB.prepare("SELECT * FROM fundraising_reviews WHERE id=?1 AND tenant_id=?2")
    .bind(String(body.review_id || ""), safetyTenant(env)).first();
  if (!review || review.digest !== body.digest) throw safetyError(409, "Review version unavailable or changed.");
  await recheckFundraisingReview(env, request, review);
  const id = crypto.randomUUID();
  await env.DB.prepare(`INSERT OR IGNORE INTO fundraising_approvals(id,review_id,digest,approved_by,approved_at)
    SELECT ?1,v.id,v.digest,?2,?3 FROM fundraising_reviews v JOIN fundraising_reservations r
    ON r.tenant_id=v.tenant_id AND r.round_id=v.round_id AND r.firm_id=v.firm_id
    WHERE v.id=?4 AND r.connector_key=v.connector_key AND r.generation=v.generation
      AND r.revision=v.reservation_revision AND r.state='reserved'`)
    .bind(id, me, Date.now(), review.id).run();
  const approval = await env.DB.prepare("SELECT * FROM fundraising_approvals WHERE review_id=?1").bind(review.id).first();
  if (!approval) throw safetyError(409, "Reservation changed; approval was not recorded.");
  return { approval_id: approval.id, digest: approval.digest, mode: JSON.parse(review.payload_json).mode };
}
async function queueApprovedFundraising(env, request, body, me) {
  await requireFundraisingSafety(env); await requireFundraisingOwner(env, me);
  if (!body.approval_id || !body.idempotency_key || !body.digest) throw safetyError(409, "Review and approve this version before queueing; legacy/forced sends are blocked.");
  const key = String(body.idempotency_key);
  if (key.length > 160) throw safetyError(400, "Idempotency key too long.");
  const review = await env.DB.prepare(`SELECT v.*,a.id AS approval_id FROM fundraising_approvals a
    JOIN fundraising_reviews v ON v.id=a.review_id WHERE a.id=?1 AND v.tenant_id=?2`)
    .bind(String(body.approval_id), safetyTenant(env)).first();
  if (!review || review.digest !== body.digest) throw safetyError(409, "Approval unavailable or changed.");
  const c = await recheckFundraisingReview(env, request, review);
  const supplied = await canonicalFundraisingPayload(env, request, body); supplied.canonical.generation = c.generation;
  if (await safetyDigest(supplied.canonical) !== review.digest) throw safetyError(409, "Queue payload differs from the approved version.");
  let prior = await env.DB.prepare("SELECT * FROM fundraising_intents WHERE tenant_id=?1 AND idempotency_key=?2").bind(c.tenant_id, key).first();
  if (prior) {
    if (prior.digest !== review.digest || prior.approval_id !== review.approval_id) throw safetyError(409, "Idempotency key already belongs to different approved content.");
    const disposition=await env.DB.prepare('SELECT dispatch_state FROM outbox WHERE id=?1').bind(prior.outbox_id).first();
    if(disposition?.dispatch_state==='cancelled')throw safetyError(409,'This intent was cancelled. Review and approve a new version before queueing.');
    return { ok: true, queued: true, id: prior.outbox_id, replay: true, mode: c.mode };
  }
  const intent = crypto.randomUUID(), messageId = `<${intent}@fundraising.reroute.invalid>`, now = Date.now();
  await env.DB.batch([
    env.DB.prepare(`INSERT OR IGNORE INTO fundraising_intents(id,tenant_id,round_id,firm_id,generation,approval_id,digest,idempotency_key,created_at)
      SELECT ?1,v.tenant_id,v.round_id,v.firm_id,v.generation,a.id,v.digest,?2,?3 FROM fundraising_approvals a
      JOIN fundraising_reviews v ON v.id=a.review_id JOIN fundraising_reservations r
      ON r.tenant_id=v.tenant_id AND r.round_id=v.round_id AND r.firm_id=v.firm_id
      WHERE a.id=?4 AND r.connector_key=v.connector_key AND r.generation=v.generation
      AND r.revision=v.reservation_revision AND r.state='reserved'`)
      .bind(intent, key, now, review.approval_id),
    env.DB.prepare(`INSERT INTO intros(deal_id,connector,connector_key,token,state,subject,body,body_html,attachments,created_at,updated_at,updated_by)
      SELECT ?1,?2,?3,?4,'scheduled',?5,?6,?7,?8,?9,?9,?10 FROM fundraising_intents WHERE id=?11
      ON CONFLICT(deal_id,connector_key) DO UPDATE SET state='scheduled',subject=excluded.subject,body=excluded.body,
      body_html=excluded.body_html,attachments=excluded.attachments,updated_at=excluded.updated_at,updated_by=excluded.updated_by`)
      .bind(c.deal_id,c.to_name,c.connector_key,c.token,c.subject,c.body,c.body_html,JSON.stringify(c.attachments),now,me,intent),
    env.DB.prepare(`INSERT OR IGNORE INTO outbox(token,to_email,to_name,cc,bcc,subject,body,body_html,kind,deal_id,intro_id,send_after,attachments,created_at,created_by,
      safety_intent_id,safety_approval_id,approved_digest,dispatch_state,dispatch_mode,message_id)
      SELECT ?1,?2,?3,?4,?5,?6,?7,?8,'intro',?9,COALESCE((SELECT id FROM intros WHERE deal_id=?9 AND connector_key=?10),0),?11,?12,?13,?14,id,?15,?16,'queued',?17,?18
      FROM fundraising_intents WHERE id=?19`)
      .bind(c.token, c.to, c.to_name, c.cc.join(", "), c.bcc.join(", "), c.subject, c.body, c.body_html, c.deal_id,
        c.connector_key, c.send_after, JSON.stringify(c.attachments), now, me, review.approval_id, review.digest, c.mode, messageId, intent),
    env.DB.prepare("UPDATE fundraising_intents SET outbox_id=(SELECT id FROM outbox WHERE safety_intent_id=?1) WHERE id=?1").bind(intent),
    env.DB.prepare(`UPDATE intros SET outbox_id=(SELECT id FROM outbox WHERE safety_intent_id=?1)
      WHERE deal_id=?2 AND connector_key=?3 AND EXISTS(SELECT 1 FROM fundraising_intents WHERE id=?1 AND outbox_id>0)`)
      .bind(intent,c.deal_id,c.connector_key),
    env.DB.prepare(`UPDATE fundraising_reservations SET state='queued',revision=revision+1
      WHERE tenant_id=?1 AND round_id=?2 AND firm_id=?3 AND state='reserved'
      AND EXISTS(SELECT 1 FROM fundraising_intents WHERE id=?4 AND outbox_id>0)`)
      .bind(c.tenant_id, c.round_id, c.firm_id, intent),
  ]);
  prior = await env.DB.prepare("SELECT * FROM fundraising_intents WHERE tenant_id=?1 AND idempotency_key=?2").bind(c.tenant_id, key).first();
  if (!prior || !prior.outbox_id || prior.digest !== review.digest || prior.approval_id !== review.approval_id)
    throw safetyError(409, "Another intro route already queued for this firm and round; nothing duplicated.");
  return { ok: true, queued: true, id: prior.outbox_id, mode: c.mode, to: c.to, attachments: c.attachments, send_after: c.send_after };
}
async function claimFundraisingOutbox(env) {
  await requireFundraisingSafety(env);
  const now = Date.now();
  // A transmitting lease is NEVER re-queued. Its provider outcome is unknown.
  await env.DB.prepare("UPDATE outbox SET dispatch_state='delivery_unknown',error='Dispatch lease expired after transmission boundary' WHERE dispatch_state='transmitting' AND lease_expires_at<?1").bind(now).run();
  const { results } = await env.DB.prepare(`SELECT id FROM outbox WHERE safety_intent_id<>'' AND sent_at=0 AND failed_at=0 AND send_after<=?1
    AND (dispatch_state IN ('queued','retryable_pre_accept_failure') OR (dispatch_state='leased' AND lease_expires_at<?1)) ORDER BY id LIMIT 20`).bind(now).all();
  const pending = [];
  for (const candidate of results) {
    const lease = crypto.randomUUID();
    const row = await env.DB.prepare(`UPDATE outbox SET dispatch_state='leased',lease_token=?1,lease_expires_at=?2
      WHERE id=?3 AND sent_at=0 AND failed_at=0 AND (dispatch_state IN ('queued','retryable_pre_accept_failure')
      OR (dispatch_state='leased' AND lease_expires_at<?4)) RETURNING *`).bind(lease, now+300000, candidate.id, now).first();
    if (!row) continue;
    if (row.dispatch_mode !== fundraisingMode(env)) {
      await env.DB.prepare("UPDATE outbox SET dispatch_state='blocked',error='Dispatch mode changed; new approval required' WHERE id=?1 AND lease_token=?2").bind(row.id, lease).run(); continue;
    }
    const review = await env.DB.prepare("SELECT v.payload_json FROM fundraising_approvals a JOIN fundraising_reviews v ON v.id=a.review_id WHERE a.id=?1").bind(row.safety_approval_id).first();
    const approved = review ? JSON.parse(review.payload_json) : {};
    pending.push({ ...row, token: undefined, mode: row.dispatch_mode, sender:approved.sender, reply_to:approved.reply_to });
  }
  return { pending, mode: fundraisingMode(env) };
}
async function attemptFundraisingOutbox(env, request, body) {
  await requireFundraisingSafety(env);
  const row = await env.DB.prepare(`SELECT o.*,v.payload_json,v.digest AS review_digest FROM outbox o
    JOIN fundraising_approvals a ON a.id=o.safety_approval_id JOIN fundraising_reviews v ON v.id=a.review_id WHERE o.id=?1`)
    .bind(Number(body.id)||0).first();
  if (!row || row.lease_token !== body.lease_token || row.message_id !== body.message_id || row.dispatch_state !== "leased" || row.lease_expires_at <= Date.now())
    throw safetyError(409, "Dispatch lease is stale or invalid.");
  const due = row.send_after || row.created_at;
  const lateLimit = Math.max(60000,Math.min(Number(env.FUNDRAISING_LATE_SEND_MAX_MS)||900000,86400000));
  if (Date.now()-due > lateLimit) throw safetyError(409,"Approved send is overdue; review a new schedule instead of silently draining backlog.");
  const approvedPayload = JSON.parse(row.payload_json);
  const transport = [row.to_email,row.to_name,row.cc,row.bcc,row.subject,row.body,row.body_html,row.attachments,row.send_after,row.dispatch_mode];
  const expected = [approvedPayload.to,approvedPayload.to_name,approvedPayload.cc.join(", "),approvedPayload.bcc.join(", "),approvedPayload.subject,approvedPayload.body,approvedPayload.body_html,JSON.stringify(approvedPayload.attachments),approvedPayload.send_after,approvedPayload.mode];
  if (JSON.stringify(transport)!==JSON.stringify(expected)) throw safetyError(409,"Outbox transport differs from its approved payload; dispatch blocked.");
  await recheckFundraisingReview(env, request, { payload_json: row.payload_json, digest: row.review_digest });
  if (row.dispatch_mode !== fundraisingMode(env)) throw safetyError(409, "Dispatch mode changed.");
  const now = Date.now();
  const changed = await env.DB.prepare(`UPDATE outbox SET dispatch_state='transmitting',transmission_started_at=?1
    WHERE id=?2 AND lease_token=?3 AND dispatch_state='leased' AND lease_expires_at>?1 RETURNING id`)
    .bind(now, row.id, row.lease_token).first();
  if (!changed) throw safetyError(409, "Dispatch authority changed.");
  await env.DB.prepare("INSERT INTO fundraising_dispatch_events(outbox_id,lease_token,kind,source,created_at) VALUES(?1,?2,'attempt_started',?3,?4)")
    .bind(row.id,row.lease_token,row.dispatch_mode,now).run();
  return { ok: true, mode: row.dispatch_mode, message_id: row.message_id };
}
async function acknowledgeFundraisingOutbox(env, body) {
  await requireFundraisingSafety(env);
  const row = await env.DB.prepare("SELECT * FROM outbox WHERE id=?1 AND safety_intent_id<>''").bind(Number(body.id)||0).first();
  if (!row || row.lease_token !== body.lease_token || row.message_id !== body.message_id) throw safetyError(409, "Dispatch acknowledgement has stale authority.");
  if (["provider_accepted","simulation_accepted"].includes(row.dispatch_state)) return { ok: true, already_recorded: true, mode: row.dispatch_mode };
  if (!["leased","transmitting","delivery_unknown"].includes(row.dispatch_state)) throw safetyError(409, "Dispatch attempt is not acknowledgeable.");
  const mode = row.dispatch_mode;
  if (body.outcome === "provider_accepted" && (mode === "simulation" ? !(body.simulated && body.source === "fixture") : body.simulated || body.source === "fixture"))
    throw safetyError(409, "Simulation and live acceptance evidence cannot be interchanged.");
  let state;
  if (body.outcome === "provider_accepted") state = mode === "simulation" ? "simulation_accepted" : "provider_accepted";
  else if (body.outcome === "delivery_unknown") state = "delivery_unknown";
  else if (body.outcome === "retryable_pre_accept_failure") state = body.retryable === false ? "failed_before_accept" : "retryable_pre_accept_failure";
  else throw safetyError(400, "Unknown dispatch outcome.");
  if (row.dispatch_state === "delivery_unknown" && state === "retryable_pre_accept_failure") throw safetyError(409, "Ambiguous delivery cannot be retried automatically.");
  if (state === "provider_accepted" || state === "simulation_accepted") {
    if (!row.transmission_started_at) throw safetyError(409,"Acceptance requires the recorded transmission boundary.");
  }
  const now = Date.now(), accepted = state === "provider_accepted";
  await env.DB.batch([
    env.DB.prepare(`UPDATE outbox SET dispatch_state=?1,error=?2,sent_at=CASE WHEN ?3=1 THEN ?4 ELSE sent_at END,
      failed_at=CASE WHEN ?1='failed_before_accept' THEN ?4 ELSE failed_at END WHERE id=?5 AND lease_token=?6 AND dispatch_state NOT IN ('provider_accepted','simulation_accepted')`)
      .bind(state, clip(body.error, 500), accepted?1:0,now,row.id,row.lease_token),
    env.DB.prepare("INSERT INTO fundraising_dispatch_events(outbox_id,lease_token,kind,source,detail,created_at) SELECT ?1,?2,?3,?4,?5,?6 FROM outbox WHERE id=?1 AND lease_token=?2 AND dispatch_state=?3")
      .bind(row.id,row.lease_token,state,mode === "simulation" ? "fixture" : "provider",JSON.stringify({ observed_outcome: body.observed_outcome || body.outcome, acknowledgement_unknown: !!body.acknowledgement_unknown }),now),
  ]);
  if (accepted && row.intro_id) {
    const intro = await env.DB.prepare("SELECT deal_id,connector FROM intros WHERE id=?1").bind(row.intro_id).first();
    if (intro) await setIntroState(env, { dealId:intro.deal_id,connector:intro.connector,state:"sent",outboxId:row.id,actor:"mailer" });
  }
  const recorded = await env.DB.prepare("SELECT dispatch_state FROM outbox WHERE id=?1").bind(row.id).first();
  return { ok:true,mode,state:recorded.dispatch_state };
}

// ---- crypto helpers (Web Crypto only — no deps) ----
const enc = new TextEncoder();
const hex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");

async function sha256Hex(s) {
  return hex(await crypto.subtle.digest("SHA-256", enc.encode(s)));
}
// Password hash: SHA-256 over "salt:password". Adequate for a 2-person internal
// tool behind a login; not a public signup surface.
const hashPassword = (salt, password) => sha256Hex(`${salt}:${password}`);

async function hmac(secret, msg) {
  const key = await crypto.subtle.importKey("raw", enc.encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return hex(await crypto.subtle.sign("HMAC", key, enc.encode(msg)));
}
// Constant-time compare so a wrong signature can't be probed byte by byte.
function timingSafeEqual(a, b) {
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

// ---- sessions (stateless signed cookie: "<b64 payload>.<hmac>") ----
const b64url = (s) => btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const unb64url = (s) => atob(s.replace(/-/g, "+").replace(/_/g, "/"));

function sessionSecret(env) {
  // Falls back to SITE_PASSWORD so sessions still work if SESSION_SECRET was
  // never set — sign-in degrades rather than breaking outright.
  return env.SESSION_SECRET || env.SITE_PASSWORD || "";
}

async function makeSession(env, username) {
  const payload = b64url(JSON.stringify({ u: username, exp: Date.now() + SESSION_DAYS * 864e5 }));
  return `${payload}.${await hmac(sessionSecret(env), payload)}`;
}

async function readSession(env, request) {
  const secret = sessionSecret(env);
  if (!secret) return null;
  const cookie = request.headers.get("Cookie") || "";
  const m = cookie.match(/(?:^|;\s*)rr_session=([^;]+)/);
  if (!m) return null;
  const [payload, sig] = decodeURIComponent(m[1]).split(".");
  if (!payload || !sig) return null;
  if (!timingSafeEqual(sig, await hmac(secret, payload))) return null;
  try {
    const data = JSON.parse(unb64url(payload));
    if (!data.exp || data.exp < Date.now()) return null;
    return data.u;
  } catch (_) {
    return null;
  }
}

function sessionCookie(value, maxAge) {
  return `rr_session=${encodeURIComponent(value)}; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=${maxAge}`;
}

async function findUser(env, username) {
  return env.DB.prepare("SELECT username, display, salt, pw_hash FROM users WHERE username = ?")
    .bind(String(username || "").trim().toLowerCase())
    .first();
}

// ---- The VC's own brief ----
// Once a connector agrees to make an intro, the partner gets a private link to the ReRoute brief
// (~/reroute-vcdemo/aws), and it goes inside the custom intro Sean approves, next to the deck (or the
// CSV a connector like 1517 sends from). The link is 128 bits and says nothing about the fund, and the
// brief's job is to get the meeting booked: it asks on every screen unless the deal says they have.
// Nothing here scans the deals table: D1's free daily read limit is per ACCOUNT and this account has
// hit it before. The brief derives the invite from the deal id, so asking twice returns the same link.
const BRIEF_BOOKED = new Set(["meeting_booked", "followup", "diligence", "termsheet", "signed"]);
// Two greetings. A fund: "Prepared for <partner> · <firm>". An angel: just their name, because for 193
// of 241 angels the "firm" is their own name and the brief would say it twice. `brief_firm` on the deal
// overrides: "firm" always shows it, "none" never does; unset is the rule below.
const briefLine = (url) => `A short brief I put together for them: ${url}`;

function briefLabel(inv, mode) {
  const firm = String(inv.firm || "").trim();
  if (mode === "none") return "";
  if (mode === "firm") return firm;
  const person = String((inv.best_partner || {}).name || "").trim().toLowerCase();
  return inv.type === "Angel" || (person && person === firm.toLowerCase()) ? "" : firm;
}
async function vcById(env, dealId) {
  const vcs = await memoAsset("/data/vcs.json", async () =>
    (await env.ASSETS.fetch(new Request("https://assets.local/data/vcs.json"))).json()).catch(() => []);
  return vcs.find((v) => v.id === dealId) || {};
}

// The brief link for one deal, created on first need. Called when an intro reaches "agreed" (the
// connector said yes, so a custom intro is about to be written) and again when the draft is written,
// so the link is in the email Sean approves and on the record the 1517 CSV export reads.
// One row read; the investor comes from the bundled vcs.json, not D1.
async function ensureBrief(env, dealId, inv) {
  if (!env.BRIEF_URL || !env.BRIEF_MINT_KEY || !dealId) return "";
  const row = await env.DB.prepare(
    "SELECT stage, json_extract(data, '$.brief_url') url, json_extract(data, '$.brief_firm') firm FROM deals WHERE id = ?1")
    .bind(dealId).first();
  if (row && row.url) return row.url;
  if (!inv) inv = await vcById(env, dealId);
  const booked = BRIEF_BOOKED.has(row ? row.stage : "");
  const r = await fetch(env.BRIEF_URL.replace(/\/$/, "") + "/api/invite", {
    method: "POST",
    headers: { "content-type": "application/json", "x-mint-key": env.BRIEF_MINT_KEY },
    body: JSON.stringify({ deal: dealId, viewer: (inv.best_partner || {}).name || "",
                           label: briefLabel(inv, row && row.firm) || ((inv.best_partner || {}).name ? "" : inv.firm || dealId), booked }),
  });
  if (!r.ok) { console.log("brief mint", dealId, r.status); return ""; }
  const { url } = await r.json();
  // A deal with no row yet (an intro can be agreed before the board ever saved it) keeps the link on
  // the intro path only; the next draft call writes it once the row exists.
  await env.DB.prepare(
    "UPDATE deals SET data = json_set(data, '$.brief_url', ?1, '$.brief_booked', json(?2)) WHERE id = ?3"
  ).bind(url, booked ? "true" : "false", dealId).run();
  return url;
}

// On every board save: a deal that has a brief and has just reached (or left) a booked meeting tells
// the brief, which then stops asking them to book. Never creates a link; that is ensureBrief's job.
async function syncBriefBooked(env, deals) {
  if (!env.BRIEF_URL || !env.BRIEF_MINT_KEY || !deals || typeof deals !== "object") return;
  const want = Object.entries(deals)
    .filter(([, d]) => d && d.brief_url && !!d.brief_booked !== BRIEF_BOOKED.has(d.stage))
    .map(([id]) => id);
  for (const group of chunkFor(want, 1)) {
    const { results } = await env.DB.prepare(
      `SELECT id, json_extract(data, '$.brief_booked') booked FROM deals
        WHERE id IN (${group.map(() => "?").join(",")}) AND json_extract(data, '$.brief_url') IS NOT NULL`
    ).bind(...group).all();
    for (const r of results) {
      const booked = BRIEF_BOOKED.has(deals[r.id].stage);
      if (!!r.booked === booked) continue;
      const res = await fetch(env.BRIEF_URL.replace(/\/$/, "") + "/api/invite", {
        method: "POST",
        headers: { "content-type": "application/json", "x-mint-key": env.BRIEF_MINT_KEY },
        body: JSON.stringify({ deal: r.id, booked, update_only: true }),
      });
      if (!res.ok) { console.log("brief booked sync", r.id, res.status); continue; }
      await env.DB.prepare("UPDATE deals SET data = json_set(data, '$.brief_booked', json(?1)) WHERE id = ?2")
        .bind(booked ? "true" : "false", r.id).run();
    }
  }
}

// ---- CRM state (D1) ----
// The wire shape {deals, log, trash} is unchanged from the KV version so the
// existing UI needs no rewrite — only the storage underneath differs.
const DEAL_OWN = new Set(["stage", "notes", "ts", "by"]);

async function loadCrm(env) {
  const [dealRows, logRows, trashRows] = await env.DB.batch([
    env.DB.prepare("SELECT id, stage, notes, data, ts, updated_by FROM deals"),
    env.DB.prepare("SELECT id, firm, type, detail, ts, actor FROM log ORDER BY seq ASC"),
    env.DB.prepare("SELECT id FROM trash"),
  ]);
  const deals = {};
  for (const r of dealRows.results) {
    let extra = {};
    try {
      extra = JSON.parse(r.data) || {};
    } catch (_) {}
    deals[r.id] = { ...extra, stage: r.stage, notes: r.notes, ts: r.ts, by: r.updated_by };
  }
  return {
    deals,
    log: logRows.results.map((r) => ({ id: r.id, firm: r.firm, type: r.type, detail: r.detail, ts: r.ts, by: r.actor })),
    trash: trashRows.results.map((r) => r.id),
  };
}

// D1 rejects any single statement carrying more than 100 bound parameters, and a
// rejected statement fails the whole batch — so an over-wide query does not lose
// one row, it silently loses the entire save. Every statement built below is
// therefore chunked to stay under the ceiling, with the row count derived from
// the parameters per row rather than hardcoded.
const D1_MAX_PARAMS = 100;
function chunkFor(rows, paramsPerRow, reserved = 0) {
  const size = Math.max(1, Math.floor((D1_MAX_PARAMS - reserved) / paramsPerRow));
  const out = [];
  for (let i = 0; i < rows.length; i += size) out.push(rows.slice(i, i + size));
  return out;
}

// Merge, never clobber. Each deal is written on its own row, and only if the
// incoming edit is at least as new as what's stored — so two people editing
// different deals both keep their work.
//
// Deletions are the subtle case: a deal missing from the payload usually means
// "removed", but it also means "the other person added it after I loaded". We
// only delete rows the client demonstrably knew about (updated_at <= _base, the
// time that client last read state). Anything newer is someone else's work and
// is left alone.
//
// The removed set is worked out here in JS rather than with `id NOT IN (…every
// id the client kept…)`. That query grew one parameter per deal, so it crossed
// D1's 100-parameter limit the moment the pipeline reached 100 deals and every
// save from then on failed whole. Deleting by explicit id keeps the statement a
// fixed, small width no matter how big the book gets.
async function saveCrm(env, body, actor) {
  const base = Number(body._base) || 0;
  const now = Date.now();
  const deals = body.deals && typeof body.deals === "object" ? body.deals : {};
  const log = Array.isArray(body.log) ? body.log : [];
  const trash = Array.isArray(body.trash) ? body.trash : [];
  const stmts = [];

  const dealRows = [];
  for (const [id, d] of Object.entries(deals)) {
    if (!d || typeof d !== "object") continue;
    const extra = {};
    for (const [k, v] of Object.entries(d)) if (!DEAL_OWN.has(k)) extra[k] = v;
    dealRows.push([id, d.stage || "submitted", d.notes || "", JSON.stringify(extra), Number(d.ts) || now, actor, now]);
  }
  for (const group of chunkFor(dealRows, 7)) {
    stmts.push(
      env.DB.prepare(
        `INSERT INTO deals (id, stage, notes, data, ts, updated_by, updated_at)
         VALUES ${group.map(() => "(?,?,?,?,?,?,?)").join(",")}
         ON CONFLICT(id) DO UPDATE SET
           stage=excluded.stage, notes=excluded.notes,
           -- a brief link minted server-side survives a save from a browser that has not reloaded
           data=CASE WHEN json_extract(excluded.data, '$.brief_url') IS NULL
                      AND json_extract(deals.data, '$.brief_url') IS NOT NULL
                     THEN json_set(excluded.data, '$.brief_url', json_extract(deals.data, '$.brief_url'),
                                   '$.brief_booked', json_extract(deals.data, '$.brief_booked'))
                     ELSE excluded.data END,
           ts=excluded.ts, updated_by=excluded.updated_by, updated_at=excluded.updated_at
         WHERE excluded.ts >= deals.ts`
      ).bind(...group.flat())
    );
  }

  const keep = new Set(Object.keys(deals));
  const known = await env.DB.prepare("SELECT id FROM deals WHERE updated_at <= ?1").bind(base).all();
  const goneDeals = known.results.map((r) => r.id).filter((id) => !keep.has(id));

  // A SAVE MAY NOT EMPTY THE BOARD. This has already happened once: a failed read on /api/crm
  // produced a blank board in the browser, and the next save computed every deal as "gone" and
  // deleted all of them. It nearly happened again on 2026-09-01, when D1's free tier daily read
  // limit -- which is per ACCOUNT, not per database -- was exhausted by an unrelated queue on the
  // same account and every CRM read began failing.
  //
  // Deletion here is INFERRED from absence, and absence is exactly what a broken read produces.
  // So absence alone is never enough: a payload holding no deals at all, or one that would remove
  // most of the board in a single write, is refused. A real bulk delete can pass ?confirm_bulk=1;
  // a browser that failed to load cannot. Flag is `confirm_bulk: true` in the POST body.
  // From the BODY, not the URL: saveCrm receives (env, body, actor) and has no request in scope.
  const bulkOk = body && body.confirm_bulk === true;
  if (!bulkOk && known.results.length > 0 && keep.size === 0) {
    return { error: "refused: a save with zero deals would delete all " + known.results.length +
                    " rows. This is what a failed read looks like, not an edit. Reload and check " +
                    "the board is populated before saving.", refused: true, would_delete: known.results.length };
  }
  if (!bulkOk && known.results.length >= 20 && goneDeals.length > known.results.length / 2) {
    return { error: "refused: this save would delete " + goneDeals.length + " of " +
                    known.results.length + " deals. Pass confirm_bulk=1 if that is genuinely " +
                    "intended.", refused: true, would_delete: goneDeals.length };
  }
  // The updated_at guard is repeated in the DELETE, not just in the SELECT above:
  // a save landing in between must not have its row deleted by this one.
  for (const group of chunkFor(goneDeals, 1, 1)) {
    stmts.push(
      env.DB.prepare(
        `DELETE FROM deals WHERE updated_at <= ? AND id IN (${group.map(() => "?").join(",")})`
      ).bind(base, ...group)
    );
  }

  const logRows = log
    .filter((e) => e && typeof e === "object")
    .map((e) => [e.id || "", e.firm || "", e.type || "", e.detail || "", Number(e.ts) || now, e.by || actor]);
  for (const group of chunkFor(logRows, 6)) {
    stmts.push(
      env.DB.prepare(
        `INSERT OR IGNORE INTO log (id, firm, type, detail, ts, actor) VALUES ${group.map(() => "(?,?,?,?,?,?)").join(",")}`
      ).bind(...group.flat())
    );
  }

  const trashRows = trash.map((id) => [id, now, actor]);
  for (const group of chunkFor(trashRows, 3)) {
    stmts.push(
      env.DB.prepare(
        `INSERT OR IGNORE INTO trash (id, ts, actor) VALUES ${group.map(() => "(?,?,?)").join(",")}`
      ).bind(...group.flat())
    );
  }
  const keptTrash = new Set(trash);
  const knownTrash = await env.DB.prepare("SELECT id FROM trash WHERE ts <= ?1").bind(base).all();
  const goneTrash = knownTrash.results.map((r) => r.id).filter((id) => !keptTrash.has(id));
  for (const group of chunkFor(goneTrash, 1, 1)) {
    stmts.push(
      env.DB.prepare(
        `DELETE FROM trash WHERE ts <= ? AND id IN (${group.map(() => "?").join(",")})`
      ).bind(base, ...group)
    );
  }

  await env.DB.batch(stmts);
  await absorbPromises(env, deals, actor);
}

// A connection marked "Owes you" in the drawer is somebody agreeing to make an
// introduction, which is the same event as tapping yes on a board. It has to
// mean the same thing: an intro record, and an account they can answer on.
//
// Minting the link here is the point. Authorising used to be a separate button
// Sean had to remember, so people who had already said yes had nowhere to say it
// again and no list to work from.
const PROMISE_STATES = { promised: "agreed", done: "landed", asked: "asked" };

async function absorbPromises(env, deals, actor) {
  const work = [];
  for (const [id, d] of Object.entries(deals)) {
    if (!d || !Array.isArray(d.connections)) continue;
    for (const c of d.connections) {
      const state = c && c.name && PROMISE_STATES[c.status];
      if (state && state !== "asked") work.push({ id, name: String(c.name).trim(), state, note: c.note || "" });
    }
  }
  if (!work.length) return;
  // Only the ones that are new or behind, so an ordinary save of an unrelated
  // field does not rewrite every intro on the board.
  const mg = await loadMerges(env);
  const { results } = await env.DB.prepare("SELECT deal_id, connector_key, state FROM intros").all();
  const seen = new Map(results.map((r) => [`${r.deal_id}|${r.connector_key}`, r.state]));
  for (const w of work.slice(0, 60)) {
    const key = `${w.id}|${mergedKey(w.name, mg)}`;
    const at = seen.get(key);
    if (at && introRank(at) >= introRank(w.state)) continue;
    const portal = await ensurePortal(env, w.name, { actor, merges: mg });
    await setIntroState(env, {
      dealId: w.id,
      connector: w.name,
      token: portal ? portal.token : "",
      state: w.state,
      note: w.note,
      actor,
      merges: mg,
    });
  }
}

async function loadCustom(env) {
  const { results } = await env.DB.prepare("SELECT data FROM custom_investors").all();
  return results
    .map((r) => {
      try {
        return JSON.parse(r.data);
      } catch (_) {
        return null;
      }
    })
    .filter(Boolean);
}

// ---- SigV4 ----
// Bedrock authenticates with a signed request rather than a bearer key, and the
// one alternative it offers (a Bedrock API key) expires after 12 hours, which a
// Worker has no way to refresh. So the signing happens here, in about forty
// lines of WebCrypto, rather than by pulling in the AWS SDK: this Worker ships
// with no dependencies and Workers have no node_modules at the edge.
// `hex` and `sha256Hex` are the ones already defined up in the crypto helpers —
// redeclaring them here is not shadowing, it is a module-scope SyntaxError that
// takes the whole Worker down at load, so this block only adds what is missing.
//
// What is missing is a raw-key HMAC. The session signer's hmac() takes a string
// secret and returns hex; SigV4's key derivation chains binary keys through four
// rounds, so it needs bytes in and bytes out. Same primitive, different ends.
async function hmacRaw(key, msg) {
  const k = await crypto.subtle.importKey("raw", key, { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return new Uint8Array(await crypto.subtle.sign("HMAC", k, enc.encode(msg)));
}

// Returns the headers a signed POST needs, Authorization included. Only the
// headers named here are covered by the signature, so the caller has to send
// exactly this set: adding a header AWS expects to have been signed, or
// dropping one that was, invalidates the request.
async function signV4({ keyId, secret, token, region, service, host, path, body }) {
  // 20260821T170000Z — the basic-format stamp SigV4 wants, not the ISO string.
  const amzDate = new Date().toISOString().replace(/[:-]|\.\d{3}/g, "");
  const dateStamp = amzDate.slice(0, 8);

  const headers = { "content-type": "application/json", host, "x-amz-date": amzDate };
  // Present only when signing with temporary credentials (SSO, assumed roles).
  if (token) headers["x-amz-security-token"] = token;

  const names = Object.keys(headers).sort();
  const signedHeaders = names.join(";");
  const canonicalHeaders = names.map((n) => `${n}:${String(headers[n]).trim()}\n`).join("");
  const canonicalRequest = ["POST", path, "", canonicalHeaders, signedHeaders, await sha256Hex(body)].join("\n");

  const scope = `${dateStamp}/${region}/${service}/aws4_request`;
  const toSign = ["AWS4-HMAC-SHA256", amzDate, scope, await sha256Hex(canonicalRequest)].join("\n");

  let k = enc.encode("AWS4" + secret);
  for (const part of [dateStamp, region, service, "aws4_request"]) k = await hmacRaw(k, part);
  const signature = hex(await hmacRaw(k, toSign));

  headers.authorization =
    `AWS4-HMAC-SHA256 Credential=${keyId}/${scope}, SignedHeaders=${signedHeaders}, Signature=${signature}`;
  return headers;
}

// ---- spend ledger ----
// The cap that actually holds. AWS Budgets (aws/bedrock-budget.sh) is a lagging
// control: Bedrock usage can take hours to reach Cost Explorer, so a budget
// action fires well after the money is gone. This runs before the call.
//
// Prices are $/MTok at Anthropic list. AWS rates Bedrock independently, so this
// is a governor rather than an invoice: if the two drift, the AWS budget is the
// number of record and this one only has to be close enough to stop a runaway.
const RATES = {
  "claude-opus-5": { in: 5, cacheW: 6.25, cacheR: 0.5, out: 25 },
  "claude-opus-4-8": { in: 5, cacheW: 6.25, cacheR: 0.5, out: 25 },
  "claude-opus-4-7": { in: 5, cacheW: 6.25, cacheR: 0.5, out: 25 },
  "claude-opus-4-6": { in: 5, cacheW: 6.25, cacheR: 0.5, out: 25 },
  "claude-opus-4-5": { in: 5, cacheW: 6.25, cacheR: 0.5, out: 25 },
  "claude-sonnet-5": { in: 2, cacheW: 2.5, cacheR: 0.2, out: 10 },
  "claude-sonnet-4-5": { in: 3, cacheW: 3.75, cacheR: 0.3, out: 15 },
  "claude-haiku-4-5": { in: 1, cacheW: 1.25, cacheR: 0.1, out: 5 },
};

// Thinking is configured differently either side of the 4.6 line, and getting it
// wrong is silent rather than loud: on a 4.6-generation model, omitting
// `thinking` does not mean "default" — it means reasoning is off, and every
// draft comes back thinner with nothing in the response to say why. These take
// `{type: "adaptive"}`. Older models (Sonnet 4.5, Haiku 4.5, Opus 4.5) reject it
// and want the deprecated budget_tokens form, so they are left alone: this CRM
// runs on an Opus, and a half-supported thinking config on a model nobody uses
// is worse than none.
// Families that reject output_config outright. See the note in callModel.
const NO_EFFORT = new Set(["claude-haiku-4-5"]);

const ADAPTIVE_THINKING = new Set([
  "claude-fable-5",
  "claude-opus-5",
  "claude-opus-4-8",
  "claude-opus-4-7",
  "claude-opus-4-6",
  "claude-sonnet-5",
  "claude-sonnet-4-6",
]);

function modelId(env) {
  return env.BEDROCK_MODEL_ID || MODEL;
}

// The same model wears three different ids depending on the transport —
// "anthropic.claude-opus-4-6", "us.anthropic.claude-opus-4-6-v1",
// "us.anthropic.claude-sonnet-4-5-20250929-v1:0" — so strip the routing prefix
// and the version tail down to the family name everything else keys off.
function familyOf(id) {
  return String(id)
    .replace(/^(us|eu|apac|global)\./, "")
    .replace(/^anthropic\./, "")
    .replace(/-\d{8}(-v\d+)?(:\d+)?$/, "")
    .replace(/-v\d+(:\d+)?$/, "");
}

// A region prefix marks a cross-region inference profile, and only the older
// bedrock-runtime path accepts one. Everything else is a mantle short id.
function isProfileId(id) {
  return /^(us|eu|apac|global)\./.test(String(id));
}

function priceOf(id) {
  return RATES[familyOf(id)] || RATES["claude-opus-5"];
}

// UTC, to match the calendar month AWS bills on. A local-time month would drift
// from the budget by up to a day at each boundary.
function spendMonth() {
  return new Date().toISOString().slice(0, 7);
}

function usdOf(id, u) {
  const r = priceOf(id);
  const n = (v) => Number(v || 0);
  return (
    (n(u.input_tokens) * r.in +
      n(u.cache_creation_input_tokens) * r.cacheW +
      n(u.cache_read_input_tokens) * r.cacheR +
      n(u.output_tokens) * r.out) /
    1e6
  );
}

async function spentThisMonth(env) {
  if (!env.DB) return 0;
  const row = await env.DB.prepare("SELECT COALESCE(SUM(usd), 0) AS usd FROM model_spend WHERE month = ?1")
    .bind(spendMonth())
    .first();
  return Number(row?.usd || 0);
}

// ---- model call ----
// Bedrock's Messages API takes the same body as the first-party API, so this is
// the same request it always was with a different signature on the front.
//
// One thing does not survive the move: Bedrock has no structured outputs, so
// `schema` can no longer go to output_config.format. Callers that pass one get
// the schema stated in the system prompt instead and the reply parsed here,
// which is why stripFence exists and why every schema caller still needs its
// unparseable-JSON error path.
//
// Note on max_tokens: on this model it caps thinking *and* answer together, so
// callers that want a short reply still need headroom rather than a tight cap.
// SMALL_MODEL is for work that is editing rather than thinking. Rewriting one paragraph against a
// fixed rule list does not need an Opus: measured on the real ledger, a cleanup pass costs $0.0031
// here against $0.0153 on the default model, which is $2.77 versus $13.83 across 904 drafts.
//
// It is a runtime-path profile id like the default, so callModel routes it the same way. It is NOT
// in ADAPTIVE_THINKING, deliberately: Haiku rejects {type:"adaptive"} with a 400.
const SMALL_MODEL = "us.anthropic.claude-haiku-4-5-20251001-v1:0";

async function callModel(env, { system, user, maxTokens = 4000, effort = "medium", schema = null, route = "", model = null }) {
  const keyId = env.AWS_ACCESS_KEY_ID;
  const secret = env.AWS_SECRET_ACCESS_KEY;
  if (!keyId || !secret) throw new Error("no_creds");

  const cap = Number(env.BEDROCK_MONTHLY_USD_CAP || 100);
  const spent = await spentThisMonth(env);
  if (spent >= cap) throw new Error(`budget_exceeded:${spent.toFixed(2)}:${cap.toFixed(2)}`);

  // A caller may name a cheaper model for work that does not need the default one. Everything
  // downstream keys off `id`, so pricing, the transport choice and the thinking config all follow.
  const id = model || modelId(env);
  const region = env.AWS_REGION || "us-east-1";
  // See the note on MODEL: an inference-profile id has to go to bedrock-runtime,
  // a bare id to bedrock-mantle. The two differ in host, signing service, path
  // and in how the body names the model, so they are decided together here.
  const legacy = isProfileId(id);
  const service = legacy ? "bedrock" : "bedrock-mantle";
  const host = legacy ? `bedrock-runtime.${region}.amazonaws.com` : `bedrock-mantle.${region}.api.aws`;
  const path = legacy ? `/model/${encodeURIComponent(id)}/invoke` : "/anthropic/v1/messages";

  // The system prompt is byte-identical across every call in a run and is ~93%
  // of the input, so one cache breakpoint on it is the difference between about
  // $0.046 and $0.024 per intro. Below the ~1024-token minimum a breakpoint
  // silently does nothing, so it is only set on prompts big enough to cache.
  const sysText = schema ? system + schemaInstruction(schema) : system;
  const sysBlock = { type: "text", text: sysText };
  if (sysText.length > 4000) sysBlock.cache_control = { type: "ephemeral" };

  const payload = {
    max_tokens: maxTokens,
    system: [sysBlock],
    messages: [{ role: "user", content: user }],
  };
  // NOT EVERY MODEL TAKES AN EFFORT. Haiku 4.5 rejects the whole request with
  // "output_config.effort: Extra inputs are not permitted", and it was being sent
  // unconditionally, so every SMALL_MODEL call failed: /api/humanize had been
  // answering 502 on the one button whose job is to clean a draft up. Verified
  // against live Bedrock on 2026-08-25, where the default Opus 4.6 accepts it and
  // Haiku 4.5 does not.
  //
  // Named as the exception rather than keeping an allow-list of models that do
  // take it: a new model added to MODEL should get effort by default, and the
  // failure mode of guessing wrong here is one bad request, not a silent
  // downgrade.
  if (!NO_EFFORT.has(familyOf(id))) payload.output_config = { effort };
  // InvokeModel identifies the model in the URL, and wants anthropic_version in
  // the body where mantle wants `model`. Sending both is not harmless: the
  // runtime path rejects an unknown `model` field.
  if (legacy) payload.anthropic_version = "bedrock-2023-05-31";
  else payload.model = id;
  if (ADAPTIVE_THINKING.has(familyOf(id))) payload.thinking = { type: "adaptive" };

  const body = JSON.stringify(payload);

  const headers = await signV4({
    keyId,
    secret,
    token: env.AWS_SESSION_TOKEN,
    region,
    service,
    host,
    path,
    body,
  });
  // Only mantle speaks the first-party header; on InvokeModel the version rides
  // in the body, and an unsigned extra header is one more thing to get wrong.
  if (!legacy) headers["anthropic-version"] = "2023-06-01";

  const r = await fetch(`https://${host}${path}`, { method: "POST", headers, body });
  const out = await r.text();
  let j;
  try {
    j = JSON.parse(out);
  } catch (_) {
    throw new Error("bad_response: " + out.slice(0, 300));
  }
  // Worth separating from the generic 4xx: on Bedrock these almost always mean
  // the model is not enabled for the account rather than that the call is wrong.
  if (r.status === 403 || r.status === 404) {
    throw new Error(
      `Bedrock refused ${id} (HTTP ${r.status}). Serverless models self-enable on first invoke, so a ` +
        `403 here usually means this account is not offered the model at all — set BEDROCK_MODEL_ID to ` +
        `one it can invoke (~/check-bedrock-access.sh lists them). ${j?.message || j?.error?.message || ""}`.trim()
    );
  }
  if (r.status >= 400) throw new Error(j?.error?.message || j?.message || `HTTP ${r.status}`);
  // Safety classifiers can decline a request with a 200 and an empty body, so
  // check why generation stopped before reading content.
  if (j.stop_reason === "refusal") throw new Error("The model declined this request.");

  // Written after the call, because usage is only known once it returns. A
  // failed call costs nothing and is deliberately not recorded.
  if (env.DB && j.usage) {
    const u = j.usage;
    await env.DB.prepare(
      "INSERT INTO model_spend (at, month, route, model, in_tok, cache_w_tok, cache_r_tok, out_tok, usd) " +
        "VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9)"
    )
      .bind(
        Date.now(),
        spendMonth(),
        route,
        id,
        Number(u.input_tokens || 0),
        Number(u.cache_creation_input_tokens || 0),
        Number(u.cache_read_input_tokens || 0),
        Number(u.output_tokens || 0),
        usdOf(id, u)
      )
      .run();
  }

  const text = (j.content || [])
    .filter((b) => b.type === "text")
    .map((b) => b.text)
    .join("\n")
    .trim();
  if (!schema) return text;
  try {
    return JSON.parse(stripFence(text));
  } catch (_) {
    throw new Error("model returned unparseable JSON");
  }
}

// Structured outputs are not available on Bedrock, so the schema has to travel
// in the prompt. Stated flatly rather than as a request: "please try to return
// JSON" is what produces a preamble sentence in front of it.
function schemaInstruction(schema) {
  return `\n\nReturn your entire reply as a single JSON value valid against this JSON Schema. No prose, no explanation, no markdown fence, nothing before or after the JSON.\n\n${JSON.stringify(schema)}`;
}

// One place to turn a callModel failure into something the CRM can show. The
// budget case carries its numbers in the text because it is the one failure an
// operator can act on without opening the logs.
function modelError(e) {
  const m = String(e?.message || e);
  if (m === "no_creds") {
    return "No AWS credentials configured on the Worker (AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY)";
  }
  if (m.startsWith("budget_exceeded:")) {
    const [, spent, cap] = m.split(":");
    return `Monthly Bedrock budget reached: $${spent} of $${cap} spent. Raise BEDROCK_MONTHLY_USD_CAP or wait for the month to roll over.`;
  }
  return m;
}

// Models fence JSON even when told not to. Cheaper to strip it than to retry.
function stripFence(t) {
  const m = String(t).match(/^\s*```(?:json)?\s*\r?\n([\s\S]*?)\r?\n\s*```\s*$/);
  return m ? m[1] : t;
}

// ---- investor normalization (ported verbatim from server.js) ----
const norm = (s) => (s || "").toLowerCase().replace(/[^a-z0-9]+/g, "");
function parseCheck(cs) {
  if (!cs) return {};
  let t = (" " + cs + " ").toLowerCase();
  t = t.replace(/\([^)]*\)/g, (m) => (/fund|valuation|\baum\b|closed|raised|reserve|follow|debut|deploy|companies|portfolio|vintage/.test(m) ? " " : m));
  t = t.replace(/fund[^.;,]*?[€$£]\s?\d+(?:\.\d+)?\s*[mb]/g, " ");
  t = t.replace(/[€$£]\s?\d+(?:\.\d+)?\s*[mb][^.;,]{0,14}?\bfund/g, " ");
  t = t.replace(/\baum[^.;,]*?[€$£]\s?\d+(?:\.\d+)?\s*[mb]/g, " ");
  t = t.replace(/[€$£]\s?\d+(?:\.\d+)?\s*[mb]?\s*(valuation|post-money|pre-money)/g, " ");
  t = t.replace(/series\s[a-d][^.;,]*/g, " ").replace(/rounds?\s+average[^.;,]*/g, " ");
  const re = /([€$£])\s?(\d+(?:\.\d+)?)\s*([kmb])?|(\d+(?:\.\d+)?)\s*([kmb])\b/gi;
  const mult = { k: 1e3, m: 1e6, b: 1e9 };
  const vals = [];
  let m;
  while ((m = re.exec(t))) {
    const hasCur = !!m[1];
    const num = parseFloat(hasCur ? m[2] : m[4]);
    const suf = (hasCur ? m[3] || "" : m[5] || "").toLowerCase();
    if (isNaN(num)) continue;
    let v = num * (mult[suf] || 1);
    if (!suf) {
      if (num < 50) v = num * 1e6;
      else if (num < 1000) v = num * 1e3;
    }
    if (v >= 1e3 && v <= 50e6) vals.push(v);
  }
  if (!vals.length) return {};
  const min = Math.min(...vals), max = Math.max(...vals);
  let avg = null;
  const am = t.match(/(?:sweet spot|median|avg\.?|average)[^€$£\d]{0,14}[€$£]?\s?(\d+(?:\.\d+)?)\s*([kmb])?/i);
  if (am) {
    const n = parseFloat(am[1]);
    const s = (am[2] || "").toLowerCase();
    let v = n * (mult[s] || 1);
    if (!s && n < 50) v = n * 1e6;
    if (v >= 1e3 && v <= 50e6) avg = v;
  }
  if (avg == null) {
    const cap = Math.min(max, 5e6);
    avg = Math.round((Math.min(min, cap) + cap) / 2);
  }
  return { check_min: Math.round(min), check_max: Math.round(max), check_avg: Math.round(avg) };
}
function normalizeInvestor(inv) {
  const cs = inv.check_size || "";
  const cat = Array.isArray(inv.category)
    ? inv.category
    : inv.category
    ? String(inv.category).split(",").map((s) => s.trim()).filter(Boolean)
    : [];
  return {
    id: "custom-" + norm(inv.firm),
    firm: inv.firm,
    type: inv.type || "Angel",
    tier: "custom",
    website: inv.website || "",
    hq: inv.hq || "",
    category: cat,
    stages: Array.isArray(inv.stages) ? inv.stages : ["Pre-seed", "Seed"],
    check_size: cs || "unknown",
    ...parseCheck(cs),
    leads_rounds: typeof inv.leads_rounds === "boolean" ? inv.leads_rounds : null,
    thesis: inv.thesis || "",
    relevant_portfolio: inv.relevant_portfolio || [],
    conflicts: [],
    best_partner: inv.best_partner || (inv.partner ? { name: inv.partner, title: inv.partner_title || "" } : {}),
    other_partners: [],
    fit_score: Math.max(1, Math.min(99, parseInt(inv.fit_score) || 70)),
    structural_score: null,
    researcher_score: null,
    fit_rationale: inv.fit_rationale || "",
    source: "manually added",
  };
}

// ---- machine API (jobs on EC2, backups, bulk assignment) ----
// Session cookies are for humans in a browser. A cron job on a box needs a
// credential it can carry in a header, so these routes take a bearer token
// (Worker secret SYNC_TOKEN) instead. D1 stays the single source of truth:
// nothing here keeps its own copy, so there is no second writer to reconcile.
const portalURL = (request, token) => new URL(request.url).origin + "/p/" + token;

function bearerToken(request) {
  const m = (request.headers.get("Authorization") || "").match(/^Bearer\s+(.+)$/i);
  return m ? m[1].trim() : "";
}
async function syncAuth(env, request) {
  const want = env.SYNC_TOKEN || "";
  const given = bearerToken(request);
  if (!want || !given) return false;
  // Compare digests, not the raw values: equal-length inputs mean the compare
  // can't leak the token's length by returning early.
  return timingSafeEqual(await sha256Hex(given), await sha256Hex(want));
}

// Add or remove one person as a connection across many deals at once — the
// operation behind "assign these firms to Earnest" from a script. A deal that
// isn't in the pipeline yet is created note-only, exactly as the UI does it.
async function syncAssign(env, body) {
  const name = String(body.name || "").trim();
  if (!name) return { error: "name required" };
  const add = (Array.isArray(body.add) ? body.add : []).slice(0, 200).map(String);
  const remove = (Array.isArray(body.remove) ? body.remove : []).slice(0, 200).map(String);
  if (!add.length && !remove.length) return { error: "nothing to add or remove" };
  const relation = clip(body.relation, 80) || "";
  const strength = ["strong", "medium", "weak"].includes(body.strength) ? body.strength : "medium";
  const now = Date.now();
  const touched = [...new Set([...add, ...remove])];
  const rows = [];
  for (const group of chunkFor(touched, 1)) {
    const { results } = await env.DB.prepare(
      `SELECT id, stage, notes, data FROM deals WHERE id IN (${group.map(() => "?").join(",")})`
    ).bind(...group).all();
    rows.push(...results);
  }
  const byId = new Map(rows.map((r) => [r.id, r]));
  const stmts = [];
  const added = [];
  const removed = [];
  const key = (s) => String(s || "").trim().toLowerCase();
  for (const id of touched) {
    const row = byId.get(id);
    let extra = {};
    try {
      extra = row ? JSON.parse(row.data) || {} : {};
    } catch (_) {}
    const conns = Array.isArray(extra.connections) ? extra.connections : [];
    const at = conns.findIndex((c) => c && key(c.name) === key(name));
    if (add.includes(id)) {
      if (at < 0) conns.push({ name, relation, strength, note: "" });
      added.push(id);
    } else {
      if (at < 0) continue; // nothing to remove
      conns.splice(at, 1);
      removed.push(id);
    }
    extra.connections = conns;
    if (!row) extra._noteonly = true;
    stmts.push(
      env.DB.prepare(
        `INSERT INTO deals (id, stage, notes, data, ts, updated_by, updated_at)
         VALUES (?1,?2,?3,?4,?5,'sync',?5)
         ON CONFLICT(id) DO UPDATE SET data=excluded.data, ts=excluded.ts,
           updated_by=excluded.updated_by, updated_at=excluded.updated_at`
      ).bind(id, row ? row.stage : "submitted", row ? row.notes : "", JSON.stringify(extra), now)
    );
  }
  if (!stmts.length) return { assigned: [], unassigned: [], ts: now };
  // One log line for the batch rather than one per firm, so a bulk assign does
  // not bury the Activity view.
  stmts.push(
    env.DB.prepare("INSERT OR IGNORE INTO log (id, firm, type, detail, ts, actor) VALUES (?1,?2,?3,?4,?5,?6)").bind(
      added[0] || removed[0] || "",
      `${added.length} firm${added.length === 1 ? "" : "s"}`,
      "sync_assign",
      `${name}: +${added.length} / -${removed.length}`,
      now,
      "sync"
    )
  );
  await env.DB.batch(stmts);
  return { assigned: added, unassigned: removed, ts: now };
}

// ---- connector portals ----
// One unguessable link per outside person. No password: the token IS the
// credential, so it is 128 bits, revocable, and optionally dated. Everything a
// portal returns is filtered through publicInvestor/publicDeal below — Sean's
// private deal notes never cross that line, and neither do the names of the
// other people who can introduce him.
// Every place that asks "are these the same person" now asks it the same way.
// This used to only lowercase and collapse spaces, so a connection written
// "Zak Slayback(1517 Fund)" never matched the portal named "Zak Slayback": his
// board came up empty and his firms looked like they had no warm path. Two
// answers to one question is the bug this whole workflow was built to remove, so
// there is one normaliser and personKey is it.
const normName = (s) => personKey(s);
// `will_ask` only happens on a shared firm board: the person reading it is not
// the path on that fund, a colleague is, and what they can offer is to go and
// ask them. It stays a claim and nothing more — see ANSWER_TO_INTRO.
const CLAIM_STATUS = new Set(["can_intro", "already_know", "pass", "done", "will_ask", "idea"]);
const clip = (s, n) => {
  s = String(s || "");
  return s.length > n ? s.slice(0, n - 1).trimEnd() + "…" : s;
};

function newToken() {
  const b = new Uint8Array(16);
  crypto.getRandomValues(b);
  return hex(b.buffer);
}
// Six digits, rejection-sampled so every PIN is equally likely (a plain modulo
// would quietly favour the low end of the range).
function newPin() {
  const b = new Uint32Array(1);
  do {
    crypto.getRandomValues(b);
  } while (b[0] >= 4294000000);
  return String(b[0] % 1e6).padStart(6, "0");
}

// The unlock cookie is an HMAC over token *and* PIN, so changing the PIN signs
// every device out. Scoped per portal so one browser can hold several.
const portalCookieName = (t) => "rr_p_" + t.slice(0, 8);
const portalTicket = (env, portal) => hmac(sessionSecret(env), `portal:${portal.token}:${portal.pin}`);

async function portalUnlocked(env, request, portal) {
  if (!portal.pin) return true; // links minted before PINs existed stay usable
  const cookie = request.headers.get("Cookie") || "";
  const m = cookie.match(new RegExp("(?:^|;\\s*)" + portalCookieName(portal.token) + "=([^;]+)"));
  if (!m) return false;
  return timingSafeEqual(decodeURIComponent(m[1]), await portalTicket(env, portal));
}

// Every column the guest side reads, and `umbrella` is not optional: a firm
// board is scoped by it, so omitting it here silently demoted the 1517 portal to
// a personal board for a connector literally named "1517 Fund" — nobody is — and
// the guest opened a working, unlocked, entirely empty sheet. `email` is read on
// the send paths that go through this loader for the same reason.
async function getPortal(env, token) {
  if (!token || !/^[0-9a-f]{24,64}$/.test(String(token))) return null;
  const p = await env.DB.prepare(
    "SELECT token, pin, pin_fails, pin_locked, name, display, org, intro, umbrella, email, expires_at, revoked FROM portals WHERE token = ?1"
  ).bind(String(token)).first();
  if (!p || p.revoked) return null;
  if (p.expires_at && p.expires_at < Date.now()) return null;
  return p;
}

// The guest's view of an investor: the research, none of the workings.
function publicInvestor(v) {
  const p = v.best_partner || {};
  return {
    id: v.id,
    firm: v.firm,
    type: v.type,
    tier: v.tier,
    website: v.website || "",
    hq: v.hq || "",
    category: v.category || [],
    stages: v.stages || [],
    check_size: clip(v.check_size, 160),
    check_avg: v.check_avg ?? null,
    check_min: v.check_min ?? null,
    check_max: v.check_max ?? null,
    leads_rounds: v.leads_rounds,
    fit_score: v.fit_score,
    thesis: clip(v.thesis, 600),
    why: clip(v.fit_rationale, 420),
    portfolio: (v.relevant_portfolio || []).slice(0, 3).map((x) => clip(x, 180)),
    // profile_url is the fallback: the research pass filled one or the other.
    partner: {
      name: p.name || "",
      title: p.title || "",
      why: clip(p.why_this_partner, 240),
      linkedin: p.linkedin || p.profile_url || "",
      // Set when a LinkedIn check found the profile no longer mentioning this
      // firm. Worth telling a guest: pointing them at someone who has left is
      // a wasted ask, and they may know where the person went.
      moved: p.li && p.li.at_firm === false ? clip(p.li.headline || p.li.experience, 80) : "",
    },
    // The other partners were in the data all along and never shown. Someone
    // deciding whether they can open a door may know a different partner than
    // the one Sean is aiming at. Entries are sometimes plain strings and
    // sometimes objects, so both shapes are normalised here.
    others: (Array.isArray(v.other_partners) ? v.other_partners : [])
      .map((o) => (typeof o === "string" ? { name: o } : o))
      .filter((o) => o && o.name)
      .slice(0, 5)
      .map((o) => ({ name: clip(o.name, 80), title: clip(o.title, 80), linkedin: o.linkedin || o.profile_url || "" })),
  };
}

// The guest's view of a deal. `notes` is Sean's private column and is dropped
// here; so are the other connectors' names — only a count of rival paths
// survives, which is enough for the guest to see a firm is already covered.
// `isMine` decides which connections belong to this board: one person, or
// anyone under an umbrella. On a shared firm board `who` names the colleagues
// tied to each firm, so four people opening one sheet can still see which of
// them knows this one.
function publicDeal(d, isMine, label) {
  const conns = Array.isArray(d.connections) ? d.connections : [];
  const mine = conns.filter((c) => onBoard(c) && isMine(c.name));
  return {
    stage: d._noteonly ? "" : d.stage || "",
    planning: !!d._noteonly,
    value: d.value || "",
    needIntro: !!d.needIntro,
    tagged: mine.length > 0,
    tie: (mine[0] && mine[0].strength) || "",
    relation: (mine[0] && mine[0].relation) || "",
    crmStatus: (mine[0] && mine[0].status) || "",
    who: [...new Set(mine.map((c) => (label ? label(c.name) : bareName(c.name))))],
    paths: conns.filter((c) => c && c.name).length,
  };
}

async function portalPayload(env, request, portal) {
  const mg = await loadMerges(env);
  const umb = portal.umbrella ? orgKey(portal.umbrella) : "";
  const mineKey = mergedKey(portal.name, mg);
  const isMine = umb ? (n) => umbrellaFor(n, mg) === umb : (n) => mergedKey(n, mg) === mineKey;
  const label = (n) => mg.label.get(mergedKey(n, mg)) || bareName(n);
  const custom = await loadCustom(env);
  const base = await assetJSON(env, request, "/data/vcs.json", []);
  const vcs = [...custom, ...base];
  const routeAccess = await fundraisingPortalRoutes(env,vcs,isMine);
  const [dealRows, trashRows, claimRows, eventRows] = await env.DB.batch([
    env.DB.prepare("SELECT id, stage, notes, data, ts FROM deals"),
    env.DB.prepare("SELECT id FROM trash"),
    env.DB.prepare("SELECT deal_id, status, note, ts, accepted, by_name FROM portal_claims WHERE token = ?1").bind(portal.token),
    env.DB.prepare("SELECT deal_id, kind, detail, ts FROM portal_events WHERE token = ?1 ORDER BY seq DESC LIMIT 120").bind(portal.token),
  ]);
  const trashed = new Set(trashRows.results.map((r) => r.id));
  // Firms already on the cap table never reach a guest board. Asking a connector
  // for a warm intro to your own investor is not a small embarrassment: it says
  // you do not know who is on your own cap table.
  const backers = new Set();
  const claims = {};
  for (const c of claimRows.results) claims[c.deal_id] = c;

  // A guest sees the firms Sean assigned to them and nothing else. Scoping here
  // rather than in the page matters: the payload is what actually leaves the
  // server, so a hidden-in-the-UI directory would still be one devtools tab
  // away. It also drops the response from ~1.1MB to a few KB.
  const deals = {};
  for (const r of dealRows.results) {
    let extra = {};
    try {
      extra = JSON.parse(r.data) || {};
    } catch (_) {}
    if (extra.backer) {
      backers.add(r.id);
      continue;
    }
    const d = publicDeal({ ...extra, stage: r.stage }, isMine, label);
    if (d.tagged || claims[r.id]) deals[r.id] = d;
  }
  const mine = new Set(Object.keys(deals));
  return {
    guest: {
      display: portal.display || portal.name,
      name: portal.name,
      org: portal.org || "",
      intro: portal.intro || "",
      umbrella: portal.umbrella || "",
      members: portal.umbrella ? await umbrellaMembers(env, portal.umbrella, mg) : [],
      // Who the link was actually sent to. A firm board pools everyone under the
      // umbrella on purpose, but the link still went to one named person, and
      // making them pick their own name out of a row of five colleagues before
      // anything is addressed to them reads like a form rather than like a note
      // from Sean. `display` carries that name when it differs from the firm;
      // the picker stays, so whoever is actually holding the laptop can switch.
      you: portal.umbrella && portal.display && portal.display !== portal.umbrella
        ? portal.display : "",
    },
    investors: vcs.filter((v) => mine.has(v.id) && !trashed.has(v.id) && !backers.has(v.id) && routeAccess[v.id]?.actionable!==false).map(publicInvestor),
    intro_routes: Object.fromEntries(Object.entries(routeAccess).filter(([id])=>mine.has(id))),
    deals,
    claims,
    events: eventRows.results,
    now: Date.now(),
  };
}

// The set of investor ids a guest is allowed to answer on: what Sean assigned
// them, plus anything they have already answered. Saves are checked against
// this so a guessed id can neither be answered nor probed for existence.
// Which firms belong on a board.
//
// For a person, the firms they are a connection on. For an umbrella, every firm
// anyone under that umbrella is a connection on, pooled — which is the point:
// 1517 as a firm can open seventeen doors, spread across four people who each
// saw one or six of them.
// Paths written by tools/crm_import_intro_map.py are Sean's research, not something
// the connector offered. They stay off connector boards until Sean asks them.
const RESEARCH_RELATIONS = new Set(["intro path", "backup intro path"]);
const onBoard = (c) => !!(c && c.name && !RESEARCH_RELATIONS.has(c.relation));

async function portalBoardIds(env, portal, merges) {
  const mg = merges || (await loadMerges(env));
  const mine = portal.umbrella ? null : mergedKey(portal.name, mg);
  const umb = portal.umbrella ? orgKey(portal.umbrella) : null;
  const [dealRows, claimRows] = await env.DB.batch([
    env.DB.prepare("SELECT id, data FROM deals"),
    env.DB.prepare("SELECT deal_id FROM portal_claims WHERE token = ?1").bind(portal.token),
  ]);
  const ids = new Set(claimRows.results.map((r) => r.deal_id));
  for (const r of dealRows.results) {
    let extra = {};
    try {
      extra = JSON.parse(r.data) || {};
    } catch (_) {}
    // A backer is off every board, including the answerable set — so it cannot be
    // claimed, and cannot be probed for by guessing its id.
    if (extra.backer) {
      ids.delete(r.id);
      continue;
    }
    const conns = Array.isArray(extra.connections) ? extra.connections : [];
    const hit = conns.some(
      (c) => onBoard(c) && (umb ? umbrellaFor(c.name, mg) === umb : mergedKey(c.name, mg) === mine)
    );
    if (hit) ids.add(r.id);
  }
  const base=await memoAsset('/data/vcs.json',async()=>
    (await env.ASSETS.fetch(new Request('https://assets.local/data/vcs.json'))).json()).catch(()=>[]);
  const custom=await loadCustom(env);
  const isMine=portal.umbrella?(name)=>umbrellaFor(name,mg)===umb:(name)=>mergedKey(name,mg)===mine;
  const access=await fundraisingPortalRoutes(env,[...custom,...base],isMine);
  return new Set([...ids].filter(id=>access[id]?.actionable!==false));
}

async function fundraisingPortalRoutes(env,vcs,isMine) {
  let rows;
  try {
    const round=await settingOr(env,'current_round_id','raise-2026-12');
    rows=(await env.DB.prepare("SELECT firm_id,connector_key,state FROM fundraising_reservations WHERE tenant_id=?1 AND round_id=?2 AND state<>'released'").bind(safetyTenant(env),round).all()).results;
  } catch (_) { return {}; } // Legacy read projections still work before migration; all sends remain gated.
  const reserved=new Map(rows.map(row=>[row.firm_id,row])),access={};
  for(const inv of vcs) {
    const key=String(inv.canonical_firm_id||inv.firm_id||`firm-${await safetyDigest(orgKey(inv.firm))}`);
    const row=reserved.get(key);
    // connector_key is already normalized, and no other connector's identity
    // is returned to this scoped portal.
    if(row)access[inv.id]={actionable:isMine(row.connector_key)&&row.state==='reserved',state:isMine(row.connector_key)?row.state:'another_route_selected'};
  }
  return access;
}

// The people under an umbrella, as they appear on deals: who the shared board
// offers as "which of you is this?", with how many firms each is tied to.
async function umbrellaMembers(env, umbrella, merges) {
  const mg = merges || (await loadMerges(env));
  const umb = orgKey(umbrella);
  const { results } = await env.DB.prepare("SELECT data FROM deals").all();
  const byKey = new Map();
  for (const r of results) {
    let extra = {};
    try {
      extra = JSON.parse(r.data) || {};
    } catch (_) {}
    for (const c of Array.isArray(extra.connections) ? extra.connections : []) {
      if (!onBoard(c) || umbrellaFor(c.name, mg) !== umb) continue;
      const key = mergedKey(c.name, mg);
      const label = mg.label.get(key) || bareName(c.name);
      const at = byKey.get(key) || { key, name: label, firms: 0 };
      at.firms++;
      byKey.set(key, at);
    }
  }
  return [...byKey.values()].sort((a, b) => b.firms - a.firms || a.name.localeCompare(b.name));
}

// ---- the intro record ----
//
// One row per (firm, connector), and the only place the state of an introduction
// lives. Everything else about an intro is written from here: the connection on
// the deal, the deal's own stage, and the queued email. See schema-intros.sql for
// why, and for what the two-places-one-fact arrangement cost in practice.

// Firm spellings that mean one umbrella; the fuller form wins.
const FIRM_ALIASES = [["1517", "1517 Fund"]];

// A hand-typed name, tidied. Whitespace and the missing space before a firm
// only. A different spelling of the person's own name is a judgement call and is
// left alone: the Firms panel offers those as a one-click merge instead.
// Rewrite a name to its canonical spelling once a merge has confirmed who it is.
// The firm in parentheses is kept: the alias names a person, not a whole entry,
// so "Stacy (1517 Fund)" becomes "Stacey (1517 Fund)" rather than losing the firm.
function canonicalName(name, merges) {
  const n = tidyName(name);
  if (!merges) return n;
  const to = merges.alias.get(personKey(n));
  const label = to && merges.label.get(to);
  if (!label) return n;
  const firm = orgFromName(n);
  return firm ? `${label} (${firm})` : label;
}

function tidyName(name) {
  let n = String(name || "")
    .replace(/\s+/g, " ")
    .trim()
    .replace(/(\S)\(/g, "$1 (")
    .replace(/\(\s+/g, "(")
    .replace(/\s+\)/g, ")");
  for (const [from, to] of FIRM_ALIASES) n = n.replace(new RegExp(`\\((${from})\\)$`, "i"), `(${to})`);
  return n;
}

// The join key for a person. Names arrive from three places that write them
// differently — a portal record, a connection typed into the drawer, a claim —
// and "Zak Slayback(1517 Fund)" must be the same person as "Zak Slayback".
// Parentheticals are where the firm gets appended, so they come off; accents and
// punctuation are normalised so "O'Brien" and "OBrien" meet.
function personKey(s) {
  return String(s || "")
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/\([^)]*\)/g, " ")
    .toLowerCase()
    .replace(/[^a-z0-9 ]+/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

// ---- umbrellas: several people at one firm ----
//
// Sean writes connections as "Person (Firm)", so the firm is already in the data
// and only needs reading. What the convention cannot carry — one person spelled
// two ways, or someone whose name has no firm on it — lives in the `merges`
// table as a small hand-maintained list.

// A firm's identity. "1517" and "1517 Fund" are the same umbrella, so the words
// that decorate a fund name come off before comparing. Kept deliberately short:
// over-stripping would merge genuinely different firms.
const ORG_NOISE = /\b(fund|funds|ventures|venture|capital|partners|holdings|group|labs|management|vc|llc|lp|inc|co|the)\b/g;
function orgKey(s) {
  const base = personKey(String(s || "").replace(/[()]/g, " "));
  const stripped = base.replace(ORG_NOISE, " ").replace(/\s+/g, " ").trim();
  // If a name is nothing but noise words ("The Fund"), keep the original rather
  // than collapsing it to nothing and merging it with every other empty key.
  return stripped || base;
}

// The firm written inside the parentheses, if there is one.
const orgFromName = (s) => {
  const m = String(s || "").match(/\(([^)]*)\)/);
  return m ? m[1].trim() : "";
};
// The person, with any parenthetical firm removed. personKey already drops it;
// this is the display form.
const bareName = (s) => String(s || "").replace(/\([^)]*\)/g, " ").replace(/\s+/g, " ").trim();

async function loadMerges(env) {
  try {
    const { results } = await env.DB.prepare("SELECT kind, from_key, to_key, to_label FROM merges").all();
    const alias = new Map();
    const umbrella = new Map();
    const label = new Map();
    const notsame = new Set();
    for (const r of results) {
      // A rejection is a pair, held both ways so the order it was answered in
      // does not matter.
      if (r.kind === "notsame") {
        notsame.add(`${r.from_key}|${r.to_key}`);
        notsame.add(`${r.to_key}|${r.from_key}`);
        continue;
      }
      (r.kind === "alias" ? alias : umbrella).set(r.from_key, r.to_key);
      if (r.to_label) label.set(r.to_key, r.to_label);
    }
    return { alias, umbrella, label, notsame };
  } catch (_) {
    // The table may not exist yet on a database that has not been migrated.
    return { alias: new Map(), umbrella: new Map(), label: new Map(), notsame: new Set() };
  }
}

// One person's canonical key, after any manual merge. Applied once, not
// followed transitively: an alias chain is a mistake worth seeing rather than
// silently resolving.
const mergedKey = (name, merges) => {
  const k = personKey(name);
  return (merges && merges.alias.get(k)) || k;
};

// Which umbrella a connection belongs to: the manual assignment if there is one,
// otherwise the firm in its parentheses. Empty means the person stands alone.
function umbrellaFor(name, merges) {
  const manual = merges && merges.umbrella.get(personKey(name));
  if (manual) return manual;
  const org = orgFromName(name);
  return org ? orgKey(org) : "";
}

// The states, in the order they happen. Kept as an ordered list because the only
// rule the machine enforces is that an intro does not go backwards on its own:
// an automatic step never undoes a later one a human already recorded.
// AN ASK WITH NO ANSWER IS ITS OWN OUTCOME.
//
// Six asks went to Earnest Sweat on 17 August and every one still reads `sent`
// with replied_at 0 and landed_at 0. `sent` is true and useless: it says the
// email left, and says nothing about whether the introduction is coming. Sean's
// rule is two weeks.
//
// Derived, never written. A stored transition would need a cron, would need
// undoing when a reply arrives late, and would let one wrong clock call an intro
// dead. Computed on read it is always current, a reply on day 20 silently makes
// it "landed" again, and there is no state to repair.
//
// It is deliberately NOT called a pass. A pass is a decision somebody made. This
// is silence, which is usually somebody being busy, and the difference matters
// when the next email to that person is being written.
const NO_REPLY_DAYS = 14;
const NO_REPLY_MS = NO_REPLY_DAYS * 864e5;

// AN EMAIL THAT PROMISED THE DECK AND CARRIED NOTHING.
//
// Attaching was a manual step, `always_attach` was never applied to the live
// database and no code read it, so whether the deck went depended on remembering
// to click. Three real sends went out saying it was attached with an empty
// attachments column: Wave Capital and Ridge Ventures on 17 August, and one on
// the 26th.
//
// Surfaced rather than left in the table, because the useful thing is not that it
// happened, it is which firms are owed a deck. Only ever true for a message that
// actually went: a queued one can still be fixed.
//
// The body is not returned to the client with it. The board needs the verdict,
// not another copy of every email in the account.
function promisedNoDeck(body, attachments, sentAt) {
  if (!sentAt) return false;
  if (String(attachments || "").trim()) return false;
  return /\b(deck|deck's|pitch deck)\b[^.!?\n]{0,40}\b(attached|attaching|enclosed)\b|\battached\b[^.!?\n]{0,20}\bdeck\b/i.test(String(body || ""));
}

function introOutcome(row, now) {
  const r = row || {};
  // The firm answered and said no. That is an outcome, not a stage, and it is
  // read before the landed test because a passed intro WAS made: the connector
  // forwarded it and the answer came back. It is the opposite of `declined`,
  // which is the connector saying they will not ask.
  if (r.state === "passed") return "passed";
  if (r.landed_at) return "landed";
  if (r.replied_at) return "replied";
  if (r.state === "declined") return "declined";
  if (r.state !== "sent") return r.state || "";
  const sent = Number(r.sent_at) || 0;
  if (!sent) return "sent";
  return (now || Date.now()) - sent >= NO_REPLY_MS ? "no_reply" : "waiting";
}

// `passed` sits above `landed` on purpose. It is terminal, and ranking it last is
// what stops a re-read of the connector's board, or a mailer retry, from pulling a
// finished intro back down to `sent`.
const INTRO_FLOW = ["asked", "agreed", "drafted", "scheduled", "sent", "replied", "landed", "passed"];
const introRank = (s) => {
  const i = INTRO_FLOW.indexOf(s);
  return i < 0 ? -1 : i;
};
// The record states that mean an email actually left the building. "scheduled"
// is deliberately not one of them: a scheduled message that failed to send is
// still sitting at "scheduled", and that is a case for writing it again, not for
// refusing to. Whether one is waiting in the queue is a question for the outbox.
const GONE_STATES = new Set(["sent", "replied", "landed", "passed"]);
const INTRO_STAMP = {
  agreed: "agreed_at",
  drafted: "drafted_at",
  sent: "sent_at",
  replied: "replied_at",
  landed: "landed_at",
  declined: "declined_at",
};

// Has an intro email for this pair already gone, or is one in the queue?
//
// The guard on the send route, kept out of it so the rule can be read and tested
// on its own. Two ways an email can already exist, and both have to count: the
// record says so, or an outbox row is still sitting there unsent with this
// intro's id on it. The second is what a double-click produces, a second or two
// before anything has had a chance to write "sent" anywhere.
//
// Returns null when it is safe to send. Anything else is the email that already
// exists, which the caller reports rather than guessing at.
async function priorIntroSend(env, dealId, key) {
  if (!dealId || !key) return null;
  const prior = await env.DB.prepare(
    `SELECT i.state, i.subject, i.sent_at, i.outbox_id, o.sent_at AS mail_sent_at, o.send_after, o.failed_at
     FROM intros i LEFT JOIN outbox o ON o.id = i.outbox_id
     WHERE i.deal_id = ?1 AND i.connector_key = ?2`
  )
    .bind(dealId, key)
    .first();
  if (!prior) return null;
  // A failed send is not a send, and a record left at "scheduled" by one is not
  // an email anybody received. Writing it again is exactly what should happen
  // there, so neither counts as prior.
  const gone = !!prior.mail_sent_at || GONE_STATES.has(prior.state);
  const queued = !!(prior.outbox_id && !prior.mail_sent_at && !prior.failed_at);
  if (!gone && !queued) return null;
  return {
    state: prior.state,
    subject: prior.subject || "",
    sent_at: prior.mail_sent_at || prior.sent_at || 0,
    send_after: prior.send_after || 0,
    queued,
  };
}

// Move an intro to a state, creating the row if this is the first thing that has
// ever happened between this person and this firm.
//
// `force` is for a human saying so directly. Without it the move is advisory:
// a late-arriving automatic signal cannot drag an intro back down the flow, which
// is what stops the mailer's "sent" from overwriting a "landed" you recorded
// yesterday, or a re-read of their board from resetting a live conversation.
// Every intro state change goes through here. Reaching "agreed" or beyond (not declined) makes sure the
// firm has its brief link; a failure to mint never blocks the intro itself.
async function setIntroState(env, args) {
  const r = await setIntroStateRaw(env, args);
  if (r && !r.kept && args.state !== "declined" && introRank(args.state) >= introRank("agreed"))
    await ensureBrief(env, args.dealId).catch((e) => console.log("brief on agreed failed:", String(e)));
  return r;
}
async function setIntroStateRaw(env, { dealId, connector, token, state, note, subject, body, attachments, outboxId, actor, force, merges }) {
  // Through the merge table, not raw. Confirming that "Stacy" and "Stacey" are
  // one person has to reach the intro board too, or she stays two rows there
  // while the Firms panel shows her as one.
  const key = mergedKey(connector, merges || (await loadMerges(env)));
  if (!dealId || !key) return null;
  const now = Date.now();
  const row = await env.DB.prepare("SELECT * FROM intros WHERE deal_id = ?1 AND connector_key = ?2").bind(dealId, key).first();

  if (!row) {
    await env.DB.prepare(
      `INSERT INTO intros (deal_id, connector, connector_key, token, state, note, subject, body, outbox_id,
                           ${INTRO_STAMP[state] ? INTRO_STAMP[state] + ", " : ""}created_at, updated_at, updated_by)
       VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?9,${INTRO_STAMP[state] ? "?10,?11,?12,?13" : "?10,?11,?12"})`
    )
      .bind(
        dealId,
        String(connector).trim(),
        key,
        token || "",
        state,
        clip(note, 2000) || "",
        clip(subject, 200) || "",
        clip(body, 8000) || "",
        outboxId || 0,
        ...(INTRO_STAMP[state] ? [now, now, now, actor || ""] : [now, now, actor || ""])
      )
      .run();
    // Written second rather than threaded through the insert above, whose column
    // list is already conditional on the stamp column. A draft with no files is
    // the common case and touches nothing.
    if (attachments)
      await env.DB.prepare("UPDATE intros SET attachments = ?1 WHERE deal_id = ?2 AND connector_key = ?3")
        .bind(attachments, dealId, key)
        .run();
    return { created: true, state };
  }

  // declined is off to the side rather than further along: passing is not
  // progress, and re-offering later has to be able to undo it.
  const forward = state === "declined" || row.state === "declined" || introRank(state) >= introRank(row.state);
  if (!force && !forward) return { state: row.state, kept: true };

  const sets = ["state = ?1", "updated_at = ?2", "updated_by = ?3"];
  const binds = [state, now, actor || ""];
  const add = (col, val) => {
    sets.push(`${col} = ?${binds.length + 1}`);
    binds.push(val);
  };
  if (INTRO_STAMP[state] && !row[INTRO_STAMP[state]]) add(INTRO_STAMP[state], now);
  if (token && !row.token) add("token", token);
  if (note !== undefined && note !== null && note !== "") add("note", clip(note, 2000));
  if (subject !== undefined) add("subject", clip(subject, 200));
  if (body !== undefined) add("body", clip(body, 8000));
  if (attachments !== undefined) add("attachments", attachments || "");
  if (outboxId) add("outbox_id", outboxId);
  binds.push(row.id);
  await env.DB.prepare(`UPDATE intros SET ${sets.join(", ")} WHERE id = ?${binds.length}`).bind(...binds).run();
  return { state, from: row.state };
}

// Keep the draft the model returned, in columns the composer never writes to.
//
// setIntroState puts it in subject/body as well, because that is what the
// composer loads and what a closed tab has to come back to. The difference is
// that subject/body are then Sean's to overwrite, and these are not: this is the
// half of the pair that used to be destroyed the moment he edited a word.
//
// Rewritten by each regeneration while the intro is still unsent, and frozen the
// moment it is queued. The draft that a sent email came from is a fact about
// something that happened, and a later "draft it again" must not replace it.
async function recordGeneration(env, dealId, connector, { subject, body }, merges) {
  const key = mergedKey(connector, merges || (await loadMerges(env)));
  if (!dealId || !key) return;
  try {
    await env.DB.prepare(
      `UPDATE intros SET gen_subject = ?1, gen_body = ?2, gen_at = ?3
       WHERE deal_id = ?4 AND connector_key = ?5 AND sent_at = 0 AND outbox_id = 0`
    )
      .bind(clip(subject, 200) || "", clip(body, 8000) || "", Date.now(), dealId, key)
      .run();
  } catch (_) {
    // schema-learning.sql has not been applied. Drafting still works; this
    // particular email just will not teach anything later.
  }
}

// Stamp the moment the email stopped being the one the model wrote.
//
// Run after the body has been written, so the comparison is made in SQL against
// what is now on the record and nothing has to be threaded through the call.
// Only the first divergence is recorded: edited_at answers "did he change it",
// and a second edit is not a second answer.
async function markEdited(env, dealId, connector, merges) {
  const key = mergedKey(connector, merges || (await loadMerges(env)));
  if (!dealId || !key) return;
  try {
    await env.DB.prepare(
      `UPDATE intros SET edited_at = ?1
       WHERE deal_id = ?2 AND connector_key = ?3 AND edited_at = 0 AND gen_at > 0
         AND trim(body) <> trim(gen_body)`
    )
      .bind(Date.now(), dealId, key)
      .run();
  } catch (_) {}
}

// Write the connection onto the deal from the intro record.
//
// This is the step that used to be a button. A person answering "yes" on their
// board is Sean's own data arriving, not a suggestion for him to retype, so it
// lands on the deal directly. The read-modify-write is safe enough here because
// it touches one deal's connections and never the fields the CRM tab owns.
async function projectConnection(env, dealId, { name, status, note, relation }) {
  const row = await env.DB.prepare("SELECT data FROM deals WHERE id = ?1").bind(dealId).first();
  if (!row) return false;
  let extra = {};
  try {
    extra = JSON.parse(row.data) || {};
  } catch (_) {}
  const conns = Array.isArray(extra.connections) ? extra.connections : [];
  const key = personKey(name);
  let hit = conns.find((c) => c && personKey(c.name) === key);
  if (!hit) {
    hit = { name: String(name).trim(), relation: relation || "via share link", strength: "medium", note: "" };
    conns.push(hit);
  }
  hit.status = status;
  if (note) hit.note = clip(note, 400);
  extra.connections = conns;
  // `ts` moves too, not just updated_at. The save merge keeps a row only when the
  // incoming ts is at least the stored one, so leaving ts alone would let a CRM
  // tab that loaded before this write save over it and lose the connection.
  const now = Date.now();
  await env.DB.prepare("UPDATE deals SET data = ?1, ts = ?2, updated_by = 'workflow', updated_at = ?2 WHERE id = ?3")
    .bind(JSON.stringify(extra), now, dealId)
    .run();
  return true;
}

// Advance the deal itself when an intro is actually sent.
//
// Only from `submitted`, and only forwards. A firm already in conversation is
// never pulled backwards because a second connector's intro went out late.
async function projectDealStage(env, dealId, firm, actor) {
  const row = await env.DB.prepare("SELECT stage FROM deals WHERE id = ?1").bind(dealId).first();
  if (!row || row.stage !== "submitted") return false;
  const now = Date.now();
  await env.DB.batch([
    env.DB.prepare("UPDATE deals SET stage = 'intro', ts = ?1, updated_by = 'workflow', updated_at = ?1 WHERE id = ?2").bind(now, dealId),
    env.DB.prepare("INSERT OR IGNORE INTO log (id, firm, type, detail, ts, actor) VALUES (?1,?2,'advance',?3,?4,?5)").bind(
      dealId,
      firm || dealId,
      "intro sent",
      now,
      actor || "workflow"
    ),
  ]);
  return true;
}

// Everyone who can open a door needs a board to answer on, and the moment they
// agree is the moment they need it. Minting it here means "authorize" is not a
// step Sean has to remember; it is what agreeing means.
async function ensurePortal(env, name, opts = {}) {
  const key = personKey(name);
  if (!key) return null;
  const mg = opts.merges || (await loadMerges(env));
  const mkey = mergedKey(name, mg);
  const { results } = await env.DB.prepare("SELECT token, pin, name, email, revoked, umbrella FROM portals").all();
  const byPerson = results.find((r) => !r.revoked && !r.umbrella && mergedKey(r.name, mg) === mkey);
  if (byPerson) return { ...byPerson, existing: true };
  // A firm board already covering this person is their account. Minting a second
  // personal link beside it would split the firm back into the four scattered
  // boards the umbrella exists to replace.
  const umb = umbrellaFor(name, mg);
  if (umb) {
    const byFirm = results.find((r) => !r.revoked && r.umbrella && orgKey(r.umbrella) === umb);
    if (byFirm) return { ...byFirm, existing: true, viaUmbrella: true };
  }
  const token = newToken();
  const pin = newPin();
  await env.DB.prepare(
    `INSERT INTO portals (token, pin, email, name, display, org, intro, created_by, created_at, expires_at)
     VALUES (?1,?2,?3,?4,?5,?6,'',?7,?8,0)`
  )
    .bind(token, pin, oneAddr(opts.email), String(name).trim(), String(name).trim(), String(opts.org || "").trim(), opts.actor || "workflow", Date.now())
    .run();
  return { token, pin, name: String(name).trim(), email: oneAddr(opts.email), existing: false };
}

// ---- outgoing mail: addresses, scheduling, the queue ----

const EMAIL_RE = /^[^@\s]+@[^@\s.]+\.[^@\s]+$/;
const oneAddr = (s) => String(s || "").trim().toLowerCase();

// Parse a cc/bcc field the way a person actually fills one: comma or semicolon
// separated, sometimes only spaces, and often pasted straight out of a mail
// client as `Zak Slayback <zak@1517fund.com>`. Display names are not addresses
// and must not be reported as broken ones, so an entry is read as its bracketed
// address if it has one, otherwise as whatever tokens carry an @.
//
// What is returned as `bad` is only an entry that was meant to be an address and
// is not, so the caller can refuse the send instead of silently dropping someone
// off the copy list.
function parseAddrs(input, cap = 10) {
  const entries = String(input || "")
    .split(/[,;]+/)
    .map((s) => s.trim())
    .filter(Boolean);
  const good = [];
  const bad = [];
  for (const entry of entries) {
    // An entry with brackets carries its address inside them; the rest is a name.
    const bracketed = entry.match(/<([^>]*)>/g);
    const candidates = bracketed
      ? bracketed.map((b) => b.slice(1, -1))
      : entry.split(/\s+/).filter((t) => t.includes("@"));
    if (!candidates.length) {
      bad.push(oneAddr(entry));
      continue;
    }
    for (const c of candidates) {
      const a = oneAddr(c);
      if (!EMAIL_RE.test(a)) bad.push(a);
      else if (!good.includes(a)) good.push(a);
    }
  }
  return { list: good.slice(0, cap), bad, dropped: Math.max(0, good.length - cap) };
}

// A delay is a wall-clock instant, not a duration: the client sends the epoch ms
// it wants the message to leave at, computed in the user's own timezone. Reject
// anything more than 60 days out, which is always a bad date rather than a plan.
function parseSendAfter(v) {
  const t = Number(v) || 0;
  if (!t) return { at: 0 };
  if (!Number.isFinite(t) || t > Date.now() + 60 * 864e5) return { error: "that send time is not a real date" };
  // A time already past means "now", which is what the queue does with 0.
  return { at: t <= Date.now() ? 0 : Math.round(t) };
}

// ---- attachments -----------------------------------------------------------
// Bytes live in D1 as base64 slices; schema-attach.sql explains why, and why the
// slice is a multiple of three. These four numbers are the whole policy:
//
//   CHUNK   what one row holds. 384 KiB raw is 512 KiB of base64, well inside
//           D1's row limit and inside a request body the browser can retry.
//   FILE    Zoho refuses a message over 20 MB and base64 inflates by 37%, so a
//           10 MB file is the largest that can actually leave the building.
//   MESSAGE the same arithmetic applied to the whole message: 14 MB of files is
//           19.2 MB on the wire, which lands.
//   LIBRARY a ceiling on the stored total, so a runaway upload loop cannot fill
//           the database the rest of the CRM lives in.
const CHUNK_BYTES = 393216;
const MAX_FILE_BYTES = 10 * 1024 * 1024;
const MAX_MESSAGE_BYTES = 14 * 1024 * 1024;
const MAX_LIBRARY_BYTES = 300 * 1024 * 1024;
const MAX_PER_MESSAGE = 10;
// How many messages one drain takes. The timer on the box fires every minute and
// the mailer sends what this route hands it, so the queue view can say honestly
// which messages leave on the next drain and which wait a minute longer. One
// constant, used by the route the mailer calls and reported to the UI.
const DRAIN_BATCH = 50;
const DRAIN_EVERY_MS = 60000;
const b64Len = (n) => 4 * Math.ceil(n / 3);
const humanBytes = (n) =>
  n >= 1048576 ? (n / 1048576).toFixed(n >= 10485760 ? 0 : 1) + " MB" : Math.max(1, Math.round(n / 1024)) + " KB";
// A filename goes into a mail header and into a browser's Save dialog, so it is
// stripped of anything that steers either: no path separators, no control
// characters, no quotes.
const safeName = (s) =>
  clip(String(s || "file").replace(/[^ -~\u00a0-\uffff]|[\\/"']/g, " ").replace(/\s+/g, " ").trim() || "file", 120);

// Resolve the ids a composer sent into the list that gets stored on the message.
// Stored denormalised (name and size travel with the message) so the queue can
// say what it is carrying without a join, and so a sent message still says what
// went out after the file leaves the library.
async function filesFor(env, ids) {
  const want = [...new Set((Array.isArray(ids) ? ids : []).map((n) => Number(n) || 0).filter(Boolean))];
  if (!want.length) return { list: [], json: "" };
  if (want.length > MAX_PER_MESSAGE) return { error: `that is more than ${MAX_PER_MESSAGE} files on one email` };
  const { results } = await env.DB.prepare(
    `SELECT id, name, mime, size FROM files WHERE complete = 1 AND id IN (${want.map((_, i) => `?${i + 1}`).join(",")})`
  )
    .bind(...want)
    .all();
  if (results.length !== want.length) return { error: "one of those files is no longer in the library" };
  // Kept in the order they were picked, which is the order they will appear in
  // the mail; the IN clause has no order of its own.
  const list = want.map((id) => results.find((r) => r.id === id));
  const total = list.reduce((n, f) => n + f.size, 0);
  if (total > MAX_MESSAGE_BYTES)
    return { error: `those files come to ${humanBytes(total)} — one email can carry ${humanBytes(MAX_MESSAGE_BYTES)}` };
  return { list, json: JSON.stringify(list) };
}

// An upload that dies halfway leaves a row nobody can see: it is not complete, so
// it is never listed and never attachable, but its slices still count against the
// library ceiling. Cleared here rather than on a schedule — the moment somebody
// starts a new upload is exactly when the space is wanted, and six hours is long
// enough that no upload still in flight is ever caught by it.
async function reapStaleUploads(env) {
  const cutoff = Date.now() - 6 * 3600e3;
  const { results } = await env.DB.prepare("SELECT id FROM files WHERE complete = 0 AND created_at < ?1 LIMIT 20")
    .bind(cutoff)
    .all();
  if (!results.length) return 0;
  const ids = results.map((r) => r.id);
  const list = ids.map((_, i) => `?${i + 1}`).join(",");
  await env.DB.batch([
    env.DB.prepare(`DELETE FROM file_chunks WHERE file_id IN (${list})`).bind(...ids),
    env.DB.prepare(`DELETE FROM files WHERE id IN (${list})`).bind(...ids),
  ]);
  return ids.length;
}

// Attaching is what makes a file "recently used", which is how the picker sorts.
async function markFilesUsed(env, list) {
  if (!list || !list.length) return;
  await env.DB.prepare(
    `UPDATE files SET used_at = ?1, uses = uses + 1 WHERE id IN (${list.map((_, i) => `?${i + 2}`).join(",")})`
  )
    .bind(Date.now(), ...list.map((f) => f.id))
    .run();
}

// Insert one message into the send queue. Everything the CRM mails goes through
// here so cc, bcc, attachments and the hold-until time behave identically
// whoever composed it.
// One setting, read with a fallback. The settings table already exists for
// exactly this kind of thing.
async function settingOr(env, key, fallback) {
  try {
    const r = await env.DB.prepare("SELECT value FROM settings WHERE key = ?1").bind(key).first();
    return (r && r.value) || fallback;
  } catch (_) {
    return fallback;
  }
}

async function queueOutbox(env, msg, actor) {
  if (msg.kind === "intro") throw safetyError(409, "Intro queue requires exact owner approval; use /api/intro/review and /approve.");
  const now = Date.now();
  const r = await env.DB.prepare(
    `INSERT INTO outbox (token, to_email, to_name, cc, bcc, subject, body, body_html, kind, deal_id, intro_id, send_after, attachments, created_at, created_by)
     VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?9,?10,?11,?12,?13,?14,?15)`
  )
    .bind(
      msg.token || "",
      msg.to,
      msg.toName || "",
      (msg.cc || []).join(", "),
      (msg.bcc || []).join(", "),
      msg.subject,
      msg.body,
      msg.bodyHtml || "",
      msg.kind || "ask",
      msg.deal_id || "",
      msg.introId || 0,
      msg.sendAfter || 0,
      msg.attachments || "",
      now,
      actor
    )
    .run();
  return { at: now, id: (r.meta && r.meta.last_row_id) || 0 };
}

// The email Sean sends to ask someone for introductions.
//
// Written as a note to a person, not a form letter: what he is raising, why
// this landed with them, and what the page is. The funds are not listed here
// on purpose. The page is the living version of the list, and naming firms in
// an email both bloats it and scatters the list into inboxes.
// ---- house style: no em dashes in anything a recipient reads ----------------
// The prompt says "no em dashes" and the playbook devotes a rule to it, and a
// model still lands one every so often — an instruction is a preference, not a
// guarantee. This is the guarantee. Applied to generated copy only: what Sean
// types himself is his own.
//
// The replacement is chosen by what sits around the dash, because "no em dashes"
// is a punctuation rule, not a delete key:
//   "Sean — the founder"  ->  "Sean, the founder"     a parenthetical becomes a comma
//   "one thing—another"   ->  "one thing, another"    same, unspaced
//   "2019—2024"           ->  "2019-2024"             a range keeps its range
// En dashes get the same treatment: between digits they are a range, elsewhere
// they are somebody's em dash typed differently.
/* ═══════════ HUMAN CHECK ═══════════
   The humanizer's rules, as a function instead of a model call.

   WHY NOT A SECOND CALL. Running a rewrite pass on every draft doubles the bill — roughly $0.04
   to $0.08 an intro — to fix things that are almost all literal string matches. The patterns the
   humanizer catalogues are overwhelmingly deterministic: a fixed vocabulary, a handful of
   constructions, and some punctuation. Those need arithmetic, not inference.

   SO THE SPEND GOES WHERE INFERENCE IS ACTUALLY NEEDED. This runs free on every draft and names
   what it found. Prevention lives in the system prompt, which is cached and therefore also free.
   A paid rewrite stays available for the residue, opt-in, one click, and only when something was
   actually flagged — instead of on all 904.

   FLAGS, NEVER EDITS. It does not silently rewrite Sean's email. A checker that quietly changes
   the words is one nobody can trust with a sentence they wrote deliberately. */

// Rule 7. The vocabulary is the highest-signal test in the whole set: these words are rare in
// ordinary writing and cluster heavily in generated text.
const AI_WORDS = [
  "delve", "crucial", "pivotal", "testament", "underscore", "underscores", "showcase",
  "showcases", "tapestry", "intricate", "intricacies", "interplay", "landscape", "vibrant",
  "foster", "fostering", "garner", "garnered", "enduring", "align with", "aligns with",
  "emphasizing", "highlighting", "enhance", "enhancing", "leverage", "leveraging",
  "robust", "seamless", "seamlessly", "holistic", "myriad", "plethora", "navigate",
  "navigating", "realm", "resonate", "resonates", "unlock", "unlocking", "empower",
  "empowering", "transformative", "cutting-edge", "game-changer", "best-in-class",
  // Added 2026-08-26 from the founder voice's own ban list. Some of these are not
  // AI tells so much as vendor-speak, which is the thing that makes an email read
  // as someone selling rather than a peer sharing numbers.
  "transform", "revolutionize", "dynamic", "ecosystem", "alignment", "paradigm",
  "synergy", "bespoke", "mission-driven", "streamline", "optimize", "tailored",
  "passion", "excited to", "thrilled to",
];

// Rule 8. Elaborate substitutes for "is".
const COPULA_DODGE = [
  "serves as", "stands as", "represents a", "boasts", "features a", "offers a",
  "positions itself as", "emerges as",
];

// Rules 9, 22, 23 and the filler section: constructions rather than words.
const SHAPES = [
  [/\bnot (only|just|merely)\b[^.!?]*\b(but|it'?s|it is|they'?re|they are)\b/i,
   "negative parallelism (\"not just X, but Y\")"],
  [/[,;]\s*no\s+(guessing|wasted|fuss|nonsense|surprises|hassle)\b/i,
   "tailing negation tacked on the end"],
  [/\b(I hope this (email |message )?finds you well|I wanted to reach out|I hope you'?re doing well)\b/i,
   "opening pleasantry with no content"],
  // "Happy to send the deck if useful" is rule 8 of the playbook, not servility, and flagging the
  // house's own approved closing is how a checker teaches people to ignore it. Only the versions
  // that are pure eagerness are caught.
  // An offer of something useful is not servility. "Happy to send the deck" is
  // rule 8 and "happy to show you who's selling your favourite brands" is Sean's
  // own closing give; both are the house style. Only the empty eagerness flags.
  [/\b(happy to (?!send|show|run|pull)|delighted to|excited to|thrilled to|would love to (?!hear))\b/i,
   "servile or over-eager tone"],
  [/\b(it'?s worth noting|it should be noted|needless to say|as you may know|at the end of the day)\b/i,
   "filler that says nothing"],
  // Caught by hand on a live draft: "Mike's portfolio tells the story here:" and
  // then the portfolio, which was the point, stated afterwards. The formula
  // announces that a point is coming instead of making it.
  [/\b(tells (the story|me|us|you)|here'?s the thing|the real question is|at its core|what really matters|the heart of the (matter|problem))\b/i,
   "signposts the point instead of making it"],
  // Same draft closed "Appreciate you, Earnest!". Sean's own closing line offers
  // the reader something; this offers them a compliment, which is what an email
  // says when it has run out of reasons.
  // "Appreciate you sharing my info with Amy" is thanks WITH a reason and is
  // Sean's own opening. "Appreciate you, Earnest" is the empty version. The
  // difference is whether a reason follows, so only the bare form flags.
  [/\bappreciate you\b(?!\s+\w+ing\b)|\b(you'?re the best|thanks a million|means the world)\b/i,
   "flattery standing in for a reason"],
  // Sean, 2026-08-26: "no one knows what the f*** that means". An audit is a
  // thing accountants do to companies in trouble. Say what was actually done:
  // thirty days looking at every seller on the listings.
  [/\baudits?\b/i, "jargon: say what was actually done, not \"audit\""],
  // "solution" and "offering" only in the product sense. "Thanks for offering to
  // make this one" is a verb and a perfectly normal thing to write, and flagging
  // it taught the checker to cry wolf on the warmest line in the email.
  // "orchestration" came off this list on 2026-08-26: Sean uses it himself
  // ("orchestration infrastructure"), it is the deck's own one-liner, and a
  // checker that flags the founder's own word for his product is a checker he
  // stops reading. The test is whether HE would say it, not whether it is a long
  // word.
  [/\b(intermediat\w+|vertical marketplace layer|leverage synergies)\b|\b(our|the|a|an|this|their)\s+(solution|offering)s?\b/i,
   "jargon a person would not say out loud"],
  // The line that made an email read as impatient: "You have my background from
  // prior notes." It means "I am not repeating myself".
  // Every one of these tells the reader they are a repeat stop on a route. The
  // first two were banned and a draft came back with "You've seen my background
  // twice now so I'll keep that part short", which is the same insult rebuilt out
  // of different words. Ban the move, not the phrasing.
  [/\b(you have my background|from prior notes|as I (mentioned|said|noted)|per my (last|previous)|like I said|you'?ve seen (my|this|that)|you already (know|have|saw)|(I'?ll|I will) keep (that|this|it) (part )?short|spend the room on|third time|again this week)\b/i,
   "tells the reader they are a repeat stop on a route"],
  // Announcing the story instead of telling it. A man who has done the thing does
  // not frame it first.
  [/\b(worth telling you|here is the (arc|thesis|story)|the short version is|let me give you (some|a little) background|to give you (some|a little) context)\b/i,
   "announces the story instead of telling it"],
  // Sean, 2026-08-26: less "I AM THE BEST", more "I found something". A claim
  // about his own standing invites an argument; a fact invites a reply.
  // The ask that asks for nothing. "A quick call to learn more" gives a busy
  // person no reason and no end time.
  // Constructed lines. Each of these was in a real draft and each read as cheesy.
  // The unit-economics walkthrough is a slide, not an email. It makes a cost
  // sound like a maths problem.
  [/\bon a \$100 (retail )?sale\b|\b\$20 of every \$100\b|\bpaid either way\b/i,
   "the $100 walkthrough belongs on a slide, not in an email"],
  [/\b(same job, three owners|for a dashboard|not by beating anyone|got hard to ignore|more than anything else so far)\b/i,
   "a line built for effect where a fact would do"],
  [/\b(a quick call|hop on a call|learn more about|explore (synergies|a partnership)|pick your brain|jump on a quick|would be great to (chat|connect)|twenty minutes would be plenty)\b/i,
   "asks for the meeting instead of making it worth having"],
  [/\b(nobody else can|no one else can|the only (company|team|one) (that|who)|we are the best|uniquely positioned|first to market|second to none)\b/i,
   "a claim about standing where a fact would do"],
  [/\bI know exactly (how|what|why)\b/i, "certainty about himself, stated as a boast"],
  // Sean: "we didnt win anything we arbitraged it". "Won" says there was a
  // contest and that he beat somebody. The brands were not in the room.
  [/\b(won|winning|win) \$?\d+[MBK]?\b/i, "\"won\" says there was a contest: it was arbitrage"],
  // The founder voice, section 2: never these three. "Thanks" and "Cheers" and a
  // bare name are all fine and are not caught.
  [/\b(best regards|sincerely|warmly),?\s*$/im, "a sign-off nobody writes"],
  // Section 2 again: a logical signpost is how a machine joins two thoughts. A
  // person writes "so", or starts the next sentence.
  [/\b(furthermore|moreover|in addition,|consequently|additionally,)\b/i,
   "a formal transition where a person would just carry on"],
  // Section 4: the templated opener, in the two shapes it actually arrives in.
  [/\b(I read your (fascinating|excellent|great)|(I am|I'?m) a (huge|big) fan of)\b/i,
   "flattery opener that reads as a template"],
  [/\b(my name is .{0,40}and (I am|I'?m) the founder|I am reaching out because)\b/i,
   "preamble instead of the point"],
  [/\b(very|really|quite|extremely|incredibly|truly)\s+\w+/i, "intensifier doing the work of a fact"],
  [/[—–]/, "em or en dash"],
  [/[‘’“”]/, "curly quotation mark"],
  [/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]/u, "emoji"],
  // ONE IS HIS. His own sample closes on an exclamation mark, and stripping it was
  // part of what he read as having no soul. Two is a different thing, and one in
  // the middle of an email is eagerness rather than warmth, so both still flag.
  [/!(?=[\s\S]*!)/, "more than one exclamation mark"],
];

/* Rule 10. Three comma-separated items in one clause, which reads as cadence rather than content.
   Deliberately narrow: it wants three SHORT items, because a genuine list of three long clauses is
   usually a real list. A looser test fires on every honest enumeration and gets switched off. */
// A count, whether it arrives as a digit or as a word. The first version of this
// only looked for digits, and the very next draft wrote "Thirty-one sellers found,
// nine removed, reseller program closed" and flagged as a rule of three, which is
// how a checker starts arguing with the strongest line in the email.
const COUNTY = /\d|\b(one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred)\b|\b\w+-(one|two|three|four|five|six|seven|eight|nine)\b/i;

function ruleOfThree(text) {
  const re = /\b([\w'-]+(?:\s[\w'-]+){0,2}),\s([\w'-]+(?:\s[\w'-]+){0,2}),\s(?:and\s)?([\w'-]+(?:\s[\w'-]+){0,2})\b/g;
  const hits = [];
  let m;
  while ((m = re.exec(text))) {
    // A COUNT SEQUENCE IS DATA, NOT RHYTHM. "31 sellers found, 14 flagged, 9
    // removed" is the enforcement funnel off the deck and the strongest line
    // ReRoute has; the rule of three is about three items chosen so a sentence
    // scans, which is a different thing that never carries its own numbers.
    // Flagging it invited the cleanup pass to rewrite the best fact in the email.
    // Two of the three, not all three: the funnel's last step is often the
    // outcome and carries no count of its own ("31 sellers found, 9 removed,
    // reseller program closed"). Rhetorical triples carry no numbers at all.
    const parts = [m[1], m[2], m[3]];
    if (parts.filter((x) => COUNTY.test(x)).length >= 2) continue;
    // Proper nouns are a list of things, not a rhythm. "Coupang, Jet and now
    // Slice" and "Postscript, Highstock and Bravado" are the names of real
    // companies; a rhetorical triple is made of common nouns chosen to scan.
    if (parts.filter((x) => /(^|\s)[A-Z][a-z]/.test(x)).length >= 2) continue;
    // AN APPOSITIVE IS NOT A TRIPLE. "my next company, Invidica, software that
    // helped other resellers" is one noun renamed twice, and "for a decade, legal,
    // with no brand presence" is a qualifier in commas. Neither is a list.
    //
    // The discriminator is the conjunction, not the shape: a rhetorical triple
    // joins its last item with "and" or "or" ("innovation, inspiration, and
    // industry insights"), and an appositive never does. A first attempt used the
    // relative lengths of the parts instead and let a real triple straight
    // through, which is worse than the false positive it was fixing.
    if (!/,\s*(and|or)\s/i.test(m[0])) continue;
    hits.push(m[0]);
    if (hits.length >= 3) break;
  }
  return hits;
}

// THE TELLS THE WORD CHECKER CANNOT SEE.
//
// Sean asked whether a draft still read as machine-written. It cleared every rule
// above and it did: the vocabulary was clean and the rhythm was not. Once the
// banned words are gone, what gives a draft away is shape, and none of the rules
// above look at shape.
//
// Four measures, calibrated against two real drafts of the same email so that the
// weaker one flags and the rewrite does not. Thresholds are deliberately slack:
// an email is fifteen sentences, which is a small sample, and a noisy checker is
// one nobody reads.
//
// These are ADVISORY. They are returned for Sean to look at and are NOT sent to
// the cleanup pass, because every one of them can only be fixed by restructuring
// and the cleanup pass is under a hard instruction not to restructure. Fixing
// rhythm is a rewrite, and a rewrite is his call.
const SEQ_WORD = /^(then|after that|next|finally|following that|subsequently|from there)\b/i;

function rhythmBody(text) {
  return String(text || "")
    .trim()
    .split(/\n\s*\n/)
    .map((p) => p.trim())
    // The greeting and the sign-off are fixed forms and would drag every average
    // toward "short", which is the opposite of the thing being measured.
    .filter((p) => p && !/^(hi |hey |dear |thanks,|cheers,|best,|let me know|sean$)/i.test(p) && !/^[A-Z][a-z]+,$/.test(p));
}
const rhythmSents = (p) => p.replace(/\n/g, " ").split(/(?<=[.?!])\s+/).map((x) => x.trim()).filter((x) => /\w/.test(x));

function rhythmCheck(text) {
  const paras = rhythmBody(text);
  const sents = paras.flatMap(rhythmSents);
  const lens = sents.map((x) => x.split(/\s+/).length);
  const out = [];
  // Under four sentences there is no rhythm to measure, only noise.
  if (lens.length < 4) return out;
  const add = (rule, found) => out.push({ rule, found, kind: "rhythm" });

  const mean = lens.reduce((a, b) => a + b, 0) / lens.length;
  const sd = Math.sqrt(lens.reduce((a, b) => a + (b - mean) ** 2, 0) / lens.length);
  const cv = sd / mean;
  if (cv < 0.45) add("even pacing, every sentence about the same length", `variation ${Math.round(cv * 100)}%`);
  if (Math.min(...lens) >= 8) add("no short sentence to break the rhythm", `shortest is ${Math.min(...lens)} words`);
  if (paras.length >= 3 && !paras.some((p) => rhythmSents(p).length === 1))
    add("every paragraph the same size", `${paras.map((p) => rhythmSents(p).length).join(", ")} sentences`);
  // THE ONE THAT ACTUALLY FIRED. A bulleted list with the bullets removed and
  // "Then" and "After that" welded on where the bullets were. It reads as
  // converted because it was, and it is what the prose shape does to a draft that
  // used to be three labelled items.
  for (const p of paras) {
    const hits = rhythmSents(p).filter((x) => SEQ_WORD.test(x));
    if (hits.length >= 2) {
      add("a list turned into prose, joined by sequence words", hits.map((h) => h.split(/\s+/).slice(0, 2).join(" ")).join(" / "));
      break;
    }
  }
  return out;
}

/* Returns [{rule, found, where}]. Empty means nothing mechanical to fix — which is not the same as
   the email being good, and the UI says so rather than printing a tick. */
function humanCheck(text) {
  const t = String(text || "");
  if (!t.trim()) return [];
  const out = [];
  const seen = new Set();
  const add = (rule, found) => {
    const k = rule + "|" + found.toLowerCase();
    if (seen.has(k)) return;
    seen.add(k);
    out.push({ rule, found });
  };

  for (const w of AI_WORDS) {
    const re = new RegExp("\\b" + w.replace(/[-\s]/g, "[-\\s]") + "\\b", "i");
    const m = t.match(re);
    if (m) add("AI vocabulary", m[0]);
  }
  for (const w of COPULA_DODGE) {
    const m = t.match(new RegExp("\\b" + w.replace(/\s/g, "\\s") + "\\b", "i"));
    if (m) add("says it the long way round, just use \"is\"", m[0]);
  }
  for (const [re, label] of SHAPES) {
    const m = t.match(re);
    if (m) add(label, m[0].slice(0, 40));
  }
  for (const h of ruleOfThree(t)) add("rule of three", h.slice(0, 48));
  // THE SAME FIGURE TWICE. Sean spotted the raise stated in the second sentence
  // and again in the second to last, because two rules both wanted it and the
  // draft satisfied both. A repeated number reads as padding and makes the reader
  // check whether the second one is different.
  const figures = new Map();
  for (const m of String(t).match(/\$\s?\d[\d,.]*\s?[MBK]?\b/gi) || []) {
    const k = m.replace(/[\s,]/g, "").toUpperCase();
    figures.set(k, (figures.get(k) || 0) + 1);
  }
  for (const [k, n] of figures) if (n > 1) add("the same figure stated twice", `${k} appears ${n} times`);
  // Shape last, and carrying kind:"rhythm" so the cleanup pass can leave it alone.
  return out.concat(rhythmCheck(t));
}

// The register, for the cleanup pass. Only the "what to actually copy" list: the
// cleanup model is changing words, not composing, so the governance preamble is
// weight it does not need.
function sampleBlock(sample) {
  const text = String(sample || "");
  const start = text.indexOf("## What to actually copy");
  if (start === -1) return "";
  const body = text.slice(start).trim();
  return body ? `\n\nHOW HE WRITES, WHICH OUTRANKS EVERY RULE ABOVE ON TONE:\n\n${body}` : "";
}

// The humanizer guide's PATTERN CATALOGUE. Not the whole file, and the cut is
// the point.
//
// Sending it whole was tried against live Bedrock and it destroyed the email. It
// collapsed the labelled list into prose, turned "won $50M on their own listings"
// into "hit $50M in sales", and invented a sentence that was in no input: "That
// got me thinking about the reseller's real bottleneck." Every flag cleared. The
// email was ruined.
//
// Two things in the guide caused it, and both are correct for the job the guide
// was written for, which is rewriting prose:
//
//   - Its task framing says "preserve the information, not the shape... merge or
//     split paragraphs freely", and "when keeping the information and mirroring
//     the original's structure pull in different directions, the information
//     wins". A cleanup pass on a finished email needs the opposite.
//   - Section 16, "Inline-Header Vertical Lists", bans a list whose items open
//     with a label and a colon. That WAS Sean's house format, so 16 was cut.
//     On 2026-08-26 the founder voice banned bullets outright and 16 agrees with
//     it, so it travels again. Nothing here is cut on format any more.
//
// So what travels is sections 1 to 33, the detection catalogue, with the task
// framing left behind. The catalogue is the half that knows about
// manufactured punchlines, aphorism formulas, false ranges, elegant variation and
// signposting, none of which the condensed rules catch.
//
// It goes LAST, after the voice sample: the guide is long, and whatever follows
// it reads as the more recent instruction.
function guideBlock(guide) {
  const text = String(guide || "").replace(/^<!--[\s\S]*?-->\s*/, "");
  const from = text.indexOf("## CONTENT PATTERNS");
  if (from === -1) return "";
  // Stops before "## DETECTION GUIDANCE", which is about judging whether a human
  // wrote something. Nothing here is judging authorship: the checker already
  // decided, and the job is the edit.
  const to = text.indexOf("## DETECTION GUIDANCE");
  const body = (to === -1 ? text.slice(from) : text.slice(from, to))
    .trim();
  if (!body) return "";
  return `

---

THE PATTERN CATALOGUE YOU ARE EDITING AGAINST:

Every pattern below is a thing to remove from the email. Use it to SPOT them, then change the wording that carries them. It is a list of tells, not a licence to rewrite.

Three limits, because the guide was written for rewriting prose and this is not that:

1. THE STRUCTURE IS FIXED. Same greeting, the same points in the same order, the same closing. Do not add a heading, a bullet or a numbered list, and do not even out the paragraph lengths: uneven paragraphs are deliberate here. The guide's advice to preserve the information rather than the shape does not apply: this is a wording pass on a finished email.
2. THE FACTS ARE FIXED. Every number, name, date and claim survives with the same meaning and the same verb. "Arbitraged $50M on their own listings" does not become "won $50M" or "hit $50M in sales".
3. THE VOICE SAMPLE ABOVE OUTRANKS THIS on tone, which is what the guide's own Voice Calibration section instructs: a writing sample beats its style rules. One exclamation mark in the closing line is Sean's and stays.

If clearing a tell would cost a fact, a list item or the voice, leave the tell.

${body}`;
}

// The cleanup pass, as a function so generation can run it too.
//
// It used to be reachable only from /api/humanize, on the reasoning that most
// drafts come back clean and paying to rewrite all of them to fix the quarter
// that need it is the expensive way round. That reasoning survives intact,
// because the early return below IS the saving: a clean draft costs nothing and
// never reaches the model. Only a flagged one is paid for, at $0.0031 on the
// small model against $0.0153 on the default.
//
// So "humanize every draft" and "do not pay to rewrite every draft" are the same
// code path, and generation now calls it. Sean asked for the first; the ledger
// asked for the second.
//
// It rewrites, it does not re-argue. The model is told to change wording only,
// because a cleanup pass free to restructure will quietly drop a fact and nobody
// notices until an investor asks about a number that is no longer there. If the
// call fails the original draft is returned untouched: a cleanup that cannot run
// must never cost Sean the email.
async function humanizePass(env, text, sample, guide) {
  const original = String(text || "");
  const before = humanCheck(original);
  // Wording only. A rhythm flag is fixable solely by restructuring, and the
  // instructions below forbid restructuring, so sending one asks the model to
  // break a rule or ignore an instruction. Both are worse than leaving it for
  // Sean, and a draft whose ONLY flags are rhythm never pays for a call at all.
  const fixable = before.filter((f) => f.kind !== "rhythm");
  if (!original.trim() || !fixable.length) return { text: original, flags: before, changed: false, fixed: 0 };

  const system = `You edit one short email so it does not read as machine-written. You change WORDING ONLY.

Rules, in order:
- Never remove or alter a fact, a number, a name or the ask. If a sentence carries information, it survives with the same meaning.
- Keep the structure exactly: the same greeting, the same list items in the same order, the same closing line. If an item carries a short label before a colon, keep the label.
- Replace the flagged words and constructions with what a person would actually write.
- Say "is" instead of "serves as", "stands as", "represents a", "boasts".
- No em dashes, no "not just X but Y", no three-item lists for rhythm. One exclamation mark in the closing line is fine and is his.
- Fix the flagged words. Do not tidy anything else.

You are matching a person, not cleaning toward neutral. Keep his contractions, keep a sentence that starts with the verb, keep a short line next to a long one, keep the casual ask. A draft that comes back smoother, flatter or more formal than it went in is a worse draft, even with every flag gone. If the only way to clear a flag is to make a sentence sound like nobody, leave the flag.${sampleBlock(sample)}

Return ONLY the edited email. No preamble, no explanation, no markdown fence.${guideBlock(guide)}`;

  const user = `A checker flagged these in the email below:
${fixable.map((f) => `- ${f.rule}: "${f.found}"`).join("\n")}

THE EMAIL:
${original}`;

  try {
    const out = plainDashes(await callModel(env, { system, user, model: SMALL_MODEL, maxTokens: 1200, effort: "low", route: "humanize" }));
    const after = humanCheck(out);
    return { text: out, flags: after, changed: out.trim() !== original.trim(), fixed: fixable.length - after.filter((f) => f.kind !== "rhythm").length };
  } catch (_) {
    return { text: original, flags: before, changed: false, fixed: 0, failed: true };
  }
}

// The formatted copy of an email, cleaned before it is stored.
//
// The composer is a contenteditable, so whatever the browser produced arrives
// here, and a browser produces a lot: nested spans with font-family on them,
// stray class attributes, sometimes a whole pasted document. None of that should
// reach an investor's mail client, and a body is not a place to accept arbitrary
// markup from a client either.
//
// So this is an allow-list and not a filter: five tags survive, one attribute
// survives on one of them, and everything else is dropped to its text. Tags are
// unwrapped rather than deleted, so a stray <span> loses the tag and keeps the
// sentence: dropping the content would silently lose words out of an email.
//
// <b>, <i> and <mark> are the three the toolbar makes. <br> and <div> carry the
// line breaks. The one attribute is background-color on a mark, and it is matched
// against a colour literal rather than passed through, because "style" is where
// anything interesting would hide.
// <strong> and <em> are here because a browser emits them: which of the two
// pairs contenteditable produces varies by engine and by whether styleWithCSS is
// on, and a sanitizer that only knew <b>/<i> would silently unwrap real
// formatting and hand back an email with the bold missing. Normalised to the
// short pair on the way through, so what is stored is one shape.
const RT_TAGS = new Set(["b", "i", "mark", "br", "div", "strong", "em"]);
const RT_SAME = { strong: "b", em: "i" };
const RT_BG = /^background-color:\s*(#[0-9a-f]{3,8}|rgb\([\d\s,.%]+\)|rgba\([\d\s,.%]+\)|[a-z]{3,20})\s*;?$/i;

function cleanRich(html) {
  let out = String(html == null ? "" : html);
  // Anything that carries script or style CONTENT goes with its content, which is
  // the one case where dropping the text is right: it was never words.
  out = out.replace(/<(script|style|head|title)[\s\S]*?<\/\1>/gi, "");
  out = out.replace(/<!--[\s\S]*?-->/g, "");
  out = out.replace(/<\/?([a-z0-9-]+)((?:[^<>"']|"[^"]*"|'[^']*')*)>/gi, (tag, name, attrs) => {
    const raw = String(name).toLowerCase();
    if (!RT_TAGS.has(raw)) return "";
    const t = RT_SAME[raw] || raw;
    if (tag[1] === "/") return `</${t}>`;
    if (t === "br") return "<br>";
    if (t === "mark") {
      const m = /style\s*=\s*"([^"]*)"|style\s*=\s*'([^']*)'/i.exec(attrs || "");
      const style = (m && (m[1] || m[2]) || "").trim();
      return RT_BG.test(style) ? `<mark style="${style.replace(/"/g, "")}">` : "<mark>";
    }
    return `<${t}>`;
  });
  return out.trim();
}

// The plain text of a formatted body, for the text/plain alternative and for
// anything that has only the HTML to work from. Block boundaries become newlines
// before the tags are stripped, or every paragraph runs into the next one.
function richToText(html) {
  return String(html == null ? "" : html)
    .replace(/<br\s*\/?>/gi, "\n")
    .replace(/<\/div>/gi, "\n")
    .replace(/<[^>]+>/g, "")
    .replace(/&nbsp;/gi, " ")
    .replace(/&lt;/gi, "<")
    .replace(/&gt;/gi, ">")
    .replace(/&quot;/gi, '"')
    .replace(/&#39;/g, "'")
    .replace(/&amp;/gi, "&")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

// PARAGRAPH SPACING, NORMALISED BEFORE ANYTHING IS STORED OR SENT.
//
// Sean: "the spacing is all weird when I am looking at it". The composer is a
// contenteditable with white-space: pre-wrap, and three things each add a line
// break: the model returns "\n\n" between paragraphs, rtSet turns each newline
// into a <br>, and pressing Enter makes the browser wrap a line in its own block
// element. Any two of those together double the gap, and the email goes out with
// a blank line where there should be none and two where there should be one.
//
// Fixed here rather than only in the editor because this is the last point before
// the body reaches the record and the mailer, and because a body can also arrive
// from the API. Idempotent: running it on already-tidy text changes nothing.
function tidyBody(text) {
  return String(text == null ? "" : text)
    .replace(/\r\n?/g, "\n")
    // A non-breaking space is what a contenteditable leaves behind on an
    // "empty" line, and it survives every newline rule below as content.
    .replace(/ /g, " ")
    .split("\n")
    .map((line) => line.replace(/[ \t]+$/, ""))
    .join("\n")
    // One blank line between paragraphs, never two.
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

// The same, for the formatted copy. A run of <br> is how the doubling shows up in
// HTML, and a trailing one before a closing block adds a gap no one typed.
function tidyRich(html) {
  return String(html == null ? "" : html)
    .replace(/(?:\s*<br\s*\/?>\s*){3,}/gi, "<br><br>")
    .replace(/(?:\s*<br\s*\/?>\s*)+$/i, "")
    .replace(/&nbsp;/gi, " ")
    .trim();
}

function plainDashes(text) {
  return (
    String(text == null ? "" : text)
      // A range keeps its range, spaced or not.
      .replace(/(\d)[ \t]*[\u2014\u2013][ \t]*(\d)/g, "$1-$2")
      // One that opens or closes a line is dropped rather than turned into a
      // comma against nothing.
      .replace(/^[ \t]*[\u2014\u2013][ \t]*/gm, "")
      .replace(/[ \t]*[\u2014\u2013][ \t]*$/gm, "")
      // One already leaning on other punctuation is dropped for the same reason.
      .replace(/[ \t]*[\u2014\u2013][ \t]*(?=[.,;:!?])/g, "")
      // The ordinary case: an aside or a parenthetical becomes a comma.
      .replace(/[ \t]*[\u2014\u2013][ \t]*/g, ", ")
  );
}

function composeAsk(portal, firms, origin) {
  const first = String(portal.display || portal.name).trim().split(/\s+/)[0];
  // No count anywhere. A number in the subject sets an expectation of work
  // before they have seen anything, and it is wrong the moment Sean tags one
  // more firm. The page carries the list; the email carries the way in.
  const subject = "My intro list, if you can help";
  // The three words here are the three buttons on the page, deliberately. If
  // the email says "no" and the page says "not a good fit", the reader has to
  // work out that they are the same thing.
  const body = `Hi ${first},

We're raising a ${RAISE} for ReRoute. A good number of the funds I'm going after are ones where you're my best shot, so I put them on a page just for you.

${origin}/p/${portal.token}
PIN: ${portal.pin}

Mark each one yes or not a good fit. Add a note if there's something I should know, then hit Update and it comes straight to me.

Not a good fit helps as much as a yes does. It tells me to stop waiting on that one and find another way in.

Thanks,
Sean`;
  return { subject, body };
}

// Feed a guest's answers back into the pipeline.
//
// When someone passes on a firm and nobody else is left who could introduce
// Sean to it, the firm has no warm path any more, so it moves to Need intros
// rather than sitting in the pipeline looking covered. An offer to introduce
// does the reverse and clears the flag. Everyone linked to a deal counts as a
// path until they have passed themselves.
//
// Deals that have already moved past Submitted are left alone: a firm that is
// mid-conversation should not be yanked out of the board because one connector
// bowed out.
async function routeAfterAnswers(env, portal, rows, investors, now, answeredBy) {
  const decisive = rows.filter((r) => ["pass", "can_intro", "done"].includes(r.status));
  if (!decisive.length) return [];

  const ids = [...new Set(decisive.map((r) => String(r.id)))];
  const [dealRows, claimRows] = await env.DB.batch([
    env.DB.prepare(`SELECT id, stage, notes, data FROM deals WHERE id IN (${ids.map(() => "?").join(",")})`).bind(...ids),
    env.DB.prepare(
      `SELECT c.deal_id, c.status, COALESCE(NULLIF(c.by_name, ''), p.name) AS name
       FROM portal_claims c JOIN portals p ON p.token = c.token
       WHERE c.deal_id IN (${ids.map(() => "?").join(",")})`
    ).bind(...ids),
  ]);
  const deals = new Map(dealRows.results.map((r) => [r.id, r]));
  const passedOn = new Map(); // deal id -> set of normalised names that passed
  for (const c of claimRows.results) {
    if (c.status !== "pass") continue;
    if (!passedOn.has(c.deal_id)) passedOn.set(c.deal_id, new Set());
    passedOn.get(c.deal_id).add(normName(c.name));
  }

  const me = normName(answeredBy || portal.name);
  const stmts = [];
  const routed = [];
  for (const r of decisive) {
    const id = String(r.id);
    const row = deals.get(id);
    if (!row) continue;
    let extra = {};
    try {
      extra = JSON.parse(row.data) || {};
    } catch (_) {}
    const active = row.stage && row.stage !== "submitted" && !extra._noteonly;
    if (active) continue;

    if (r.status === "pass") {
      const passed = passedOn.get(id) || new Set();
      passed.add(me);
      const stillLinked = (Array.isArray(extra.connections) ? extra.connections : [])
        .filter((c) => c && c.name && !passed.has(normName(c.name)));
      if (stillLinked.length || extra.needIntro) continue;
      extra.needIntro = true;
      extra._noteonly = true;
      routed.push({ id, to: "needintro" });
    } else {
      if (!extra.needIntro) continue;
      extra.needIntro = false;
      routed.push({ id, to: "has_path" });
    }
    const firm = (investors.find((v) => v.id === id) || {}).firm || id;
    stmts.push(
      env.DB.prepare(
        `UPDATE deals SET data = ?1, ts = ?2, updated_by = 'portal', updated_at = ?2 WHERE id = ?3`
      ).bind(JSON.stringify(extra), now, id),
      env.DB.prepare("INSERT OR IGNORE INTO log (id, firm, type, detail, ts, actor) VALUES (?1,?2,?3,?4,?5,?6)").bind(
        id,
        firm,
        extra.needIntro ? "needintro" : "needintro_clear",
        extra.needIntro ? "no warm path left" : "warm path offered",
        now,
        answeredBy || portal.display || portal.name
      )
    );
  }
  if (stmts.length) await env.DB.batch(stmts);
  return routed;
}

// Turn a guest's answers into intro records and connections on the deals.
//
// The mapping is the whole point of the exercise: their vocabulary and Sean's
// were different words for the same fact, and a person was doing the translation
// by hand. It happens here now, once, on the way in.
// `will_ask` is deliberately absent from both. Zak saying he will ask Danielle
// is a fact about Zak, not about Danielle: writing "asked" onto her intro record
// would mean Sean had asked her, and her board would then read as answered when
// nobody has said anything. It lives on the claim, shows in Waiting on you, and
// becomes a real intro state only when the colleague themselves answers.
const ANSWER_TO_INTRO = { can_intro: "agreed", done: "landed", pass: "declined", already_know: "asked" };
const ANSWER_TO_CONN = { can_intro: "promised", done: "done", already_know: "asked" };

async function absorbAnswers(env, portal, rows, investors, now, answeredBy, merges) {
  // On an umbrella board this is the member who answered, not the firm: an intro
  // is made by a person, and "1517 Fund" cannot be emailed.
  const who = answeredBy || portal.display || portal.name;
  for (const r of rows) {
    const id = String((r && r.id) || "");
    const state = ANSWER_TO_INTRO[r && r.status];
    if (!id || !state) continue;
    const inv = investors.find((v) => v.id === id);
    if (!inv) continue;
    await setIntroState(env, {
      dealId: id,
      connector: who,
      token: portal.token,
      state,
      note: clip(r.note, 2000),
      actor: who,
      merges,
    });
    // A pass leaves the connection alone: routeAfterAnswers already decides
    // whether the firm has a warm path left, and writing "declined" onto the
    // connection would lose the fact that they were ever a candidate.
    const connStatus = ANSWER_TO_CONN[r.status];
    if (connStatus) await projectConnection(env, id, { name: who, status: connStatus, note: clip(r.note, 400) });
  }
}

// Compose and queue the intro ask for one person. Shared by the button in the
// CRM and the machine route, so both send exactly the same message.
async function queueAsk(env, request, portal, to, actor, opts = {}) {
  const board = await portalBoardIds(env, portal);
  const custom = await loadCustom(env);
  const base = await assetJSON(env, request, "/data/vcs.json", []);
  const all = [...custom, ...base];
  const tier = (v) => { const p = v.best_partner || {}; return !(p.name || "").trim() ? 0 : p.email || p.linkedin ? 2 : 1; };
  const firms = [...board]
    .map((id) => all.find((v) => v.id === id))
    .filter(Boolean)
    // found partner first (reachable > named > none), then fit -- same order as the CRM's intro lists
    .sort((a, b) => tier(b) - tier(a) || (b.fit_score || 0) - (a.fit_score || 0))
    .map((v) => v.firm);
  if (!firms.length) return { error: "nothing is assigned to them yet" };
  const { subject, body: text } = composeAsk(portal, firms, new URL(request.url).origin);
  return {
    subject: clip(opts.subject, 200) || subject,
    body: opts.body || text,
    firms,
    to,
    portal,
    cc: opts.cc || [],
    bcc: opts.bcc || [],
    sendAfter: opts.sendAfter || 0,
    files: opts.files || { list: [], json: "" },
  };
}

async function insertAsk(env, queued, actor) {
  const files = queued.files || { list: [], json: "" };
  const { at: now } = await queueOutbox(
    env,
    {
      token: queued.portal.token,
      to: queued.to,
      toName: queued.portal.display || queued.portal.name,
      cc: queued.cc,
      bcc: queued.bcc,
      subject: queued.subject,
      body: queued.body,
      kind: "ask",
      sendAfter: queued.sendAfter,
      attachments: files.json,
    },
    actor
  );
  await markFilesUsed(env, files.list);
  await env.DB.prepare("UPDATE portals SET email = ?1 WHERE token = ?2").bind(queued.to, queued.portal.token).run();
  return now;
}

// The raise, in one place.
//
// It was written out four times: three prompts and the body of the email that
// actually goes to connectors. Now it is here, and data/deck.md is where the
// rest of the figures live. Check the deck version at the top of that file
// before changing this: it was briefly set to $2.5M from a superseded July deck,
// while the live v4 deck asks for $3M.
const RAISE = "$3M seed";

// The subject line of an intro email, in one place.
//
//   Chelsea - Intro to Sean Bovell?
//
// 1517's own recommendation, and the one rule in the post with a stated reason
// under it: "putting a person's first name in the subject line does wonders for
// replies." It is a format, not a piece of writing, so the CRM sets it and the
// model is told to return it verbatim: asked to write one, a model produced a
// different shape every time and the thread was harder to find later. The
// composer fills the field with it before anything is drafted, and it stays
// editable there.
//
// It replaced a house format, `Sean Bovell <ReRoute> Chelsea Zhang <Equal
// Ventures>`, which named both sides and both houses and was easier to find a
// thread by. What it was not was an ask. Once forwarded it read as an
// introduction that had already happened, and it declined the post's advice in
// front of the firm that published it. A question survives the forward: the
// connector is asked something, and the person it reaches sees their own name
// and who wants to meet them.
const SENDER = "Sean Bovell";
function introSubject(inv) {
  const partner = (inv && inv.best_partner) || {};
  // THE DIRECTION WAS BACKWARDS. "Chelsea - Intro to Sean Bovell?" reads, to the connector holding
  // it, as a request to introduce Chelsea to Sean. The ask is the reverse: Sean wants to reach
  // Chelsea. It also carried a hyphen, which rule 1 bans in the same breath.
  //
  // This is the post's own good example verbatim -- "Subj: Intro to <Person>?" -- so it keeps
  // every property the old line was built for: the first name, which is what 1517 says lifts
  // replies; the question mark, so it still reads as an ask once forwarded; and the firm as a
  // fallback when nobody is researched yet.
  const who = String(partner.name || "").trim().split(/\s+/)[0] || String((inv && inv.firm) || "").trim();
  return who ? `Intro to ${who}?` : `Intro to ${SENDER}?`;
}

// A nudge threads under the mail it follows, so it reuses that subject with one
// "Re: " in front. One: a second nudge on the same thread would otherwise read
// "Re: Re: ", which is what a mail client does, not what a person writes.
function nudgeSubject(prev) {
  const s = String(prev || "").trim();
  if (!s) return "";
  return /^re:\s/i.test(s) ? s : `Re: ${s}`;
}

// ---- the house voice ----
//
// Everything the CRM writes on Sean's behalf is grounded in the same three files,
// loaded here once and shared. Before this existed there were three prompts with
// three different ideas of what ReRoute is, none of which had read the deck, and
// the raise figure in them did not match the deck's.
//
// The order matters: the deck is the document investors are actually given, so it
// outranks the brief when they disagree.
async function houseVoice(env, request, firmFor) {
  const [company, deck, playbook, sample, humanizer, founder, learning] = await Promise.all([
    assetText(env, request, "/data/company.md", "ReRoute — marketplace orchestration for consumer brands."),
    assetText(env, request, "/data/deck.md", ""),
    assetText(env, request, "/data/intro_playbook.md", "Keep it short, specific, and forwardable without editing."),
    assetText(env, request, "/data/voice_sample.md", ""),
    assetText(env, request, "/data/humanizer.md", ""),
    assetText(env, request, "/data/founder_voice.md", ""),
    loadLearning(env, firmFor),
  ]);
  return composeVoice({ company, deck, playbook, sample, humanizer, founder, sent: learning.examples, learned: learning.rules });
}

// ---- what the CRM has learned from being edited ----
//
// Three files say how Sean wants these emails written. This says how he actually
// writes them, which is not always the same thing, and it is the only part of the
// prompt that nobody had to author.
//
// Two signals, from one query:
//
//   the examples   emails that were really sent, in his words, shown whole
//   the rules      the corrections he makes, distilled from draft-vs-sent pairs
//                  by /api/voice/learn and stored in voice_rules
//
// Examples are capped hard and taken newest-first. The cap is not about tokens:
// a model shown five emails starts producing the average of them, and the point
// of an example is the standard, not the mean. Three is enough to fix length,
// shape and register, and few enough that Sean can read every one of them in the
// Learning panel and strike the one he does not stand behind.
const EXAMPLE_CAP = 3;

// An email teaches once it has actually gone out. Nothing in "drafted" counts:
// a draft is what the model thinks, and feeding that back is how a voice drifts
// into its own echo.
// AN EMAIL ONLY TEACHES IF IT WAS WRITTEN TO THE CURRENT STANDARD.
//
// teach = 1 is sticky and nothing expired it, so an email sent before a wording
// change went on teaching the superseded wording for as long as it stayed the
// most recent one. It did: the whole corpus was a single Aug 17 email carrying
// "intercepted $30M with a random account", "Thanks for offering to make this
// introduction" and three prose paragraphs, and it was being shown to every draft
// under "take the register from them". Sean read a draft back with the random
// account in it and asked what was polluting them. This was.
//
// The examples block says "do not copy their facts", and that is not enough: a
// phrase that appears in a real sent email does not read to a model as a fact, it
// reads as how Sean says that thing. So the guard has to be that the email is not
// shown at all.
//
// The date is when the shape and the facts last changed together: the labelled
// list replaced the terse bullets, "pages" became "listings", and the Invidica
// line stopped saying "a random account". Everything stored predates it, so the
// corpus is empty today, which is correct. It refills on its own as Sean sends
// emails in the current shape, and nothing needs deleting.
//
// MOVE THIS whenever a wording or facts change lands that older emails would now
// teach wrongly. That is the whole maintenance burden.
const VOICE_EPOCH = Date.parse("2026-08-26T00:00:00Z");
const TEACH_SQL = `state IN ('sent','replied','landed','passed') AND trim(body) <> '' AND teach = 1 AND sent_at >= ${VOICE_EPOCH}`;

async function loadLearning(env, firmFor) {
  const empty = { examples: [], rules: "" };
  if (!env.DB) return empty;
  try {
    const [sent, rules] = await Promise.all([
      // ONE PER CONNECTOR, AND HIS WORDS BEFORE THE MODEL'S.
      //
      // Plain "most recent three" returned three emails to Earnest Sweat that
      // shared two paragraphs word for word -- the same dead opening and the same
      // track record -- because that is what writing five intros in one evening
      // produces. Shown three clones under "copy the way he opens", the model
      // copied them, and the copy went out and became the next example. The
      // repetition Sean is reading as "generic" was being taught.
      //
      // GROUP BY connector_key takes the newest per person (SQLite's bare-column
      // rule pairs the row with MAX(sent_at)), so the corpus spans people instead
      // of stacking one evening.
      //
      // Then the ordering: an email Sean rewrote, or wrote with no draft behind
      // it, is Sean's voice. One sent exactly as drafted is the model's own
      // output, and feeding that back as a sample of how he writes is a closed
      // loop that drifts further from him with every send. His first.
      env.DB.prepare(
        `SELECT id, deal_id, connector, subject, body, gen_at, edited_at, MAX(sent_at) AS s
         FROM intros WHERE ${TEACH_SQL}
         GROUP BY connector_key
         ORDER BY (edited_at > 0 OR gen_at = 0) DESC, s DESC, updated_at DESC LIMIT ?1`
      )
        .bind(EXAMPLE_CAP)
        .all(),
      env.DB.prepare("SELECT rules FROM voice_rules WHERE active = 1 ORDER BY built_at DESC LIMIT 1").first(),
    ]);
    const rows = (sent && sent.results) || [];
    return {
      examples: rows.map((r) => ({
        to: r.connector,
        firm: firmFor ? firmFor(r.deal_id) : "",
        subject: r.subject,
        body: r.body,
        // How this email came to exist, which changes how much weight it carries.
        // No draft on record covers two cases that cannot be told apart: he wrote
        // it himself, or it was sent before the drafts were being kept. The
        // wording shown to the model claims neither.
        own: !r.gen_at,
        edited: !!r.edited_at,
      })),
      rules: (rules && rules.rules) || "",
    };
  } catch (_) {
    // The migration has not been applied yet, or D1 is unreachable. The house
    // voice is three files and has always worked without this; a missing column
    // must not take the composer down with it.
    return empty;
  }
}

// Only the rules travel.
//
// The whole playbook file used to go into every prompt: a paragraph of
// provenance the framing already states, the nine rules, and then forty lines of
// the two emails quoted from the 1517 post. The examples were actively harmful
// (three drafts copied the em dash straight out of them, which is why
// plainDashes exists) and the file is now written so the cut is a single split:
// everything before the first "##" is for a human reading the repo, everything
// from "## The bar" down is the quoted examples, and what is left is the rules.
function playbookRules(playbook) {
  const text = String(playbook || "");
  const start = text.indexOf("## The rules");
  // Stop at the first shape section, not at "## The bar". There are two shapes
  // now and they contradict each other on purpose: the forwardable blurb is
  // bullets under 120 words, the direct email is prose plus labelled lists at
  // ~210. Sending both to one generator told it to write two different emails,
  // so what is shared -- the nine rules -- travels here, and each builder adds
  // its own shape with shapeSection().
  return (start === -1 ? text : text.slice(start)).split("## Shape")[0].split("## The bar")[0].trim();
}

// One shape section, by its heading. Split on "\n## " so a heading inside a
// section's prose cannot end it early, and return "" rather than throwing when a
// heading is renamed: a missing shape is a worse email, not a 500. The tests
// assert each generator gets its own and neither gets the other's, which is the
// thing renaming a heading would silently break.
function shapeSection(playbook, heading) {
  const text = String(playbook || "");
  const start = text.indexOf(`## ${heading}`);
  if (start === -1) return "";
  const rest = text.slice(start);
  const end = rest.indexOf("\n## ", 1);
  return (end === -1 ? rest : rest.slice(0, end)).trim();
}

const FORWARD_SHAPE = "Shape (forwardable intro request)";
const DIRECT_SHAPE = "Shape (direct email to an investor)";

// The composition, with no I/O, so a test can assemble exactly what the model
// will be told from exactly the files that ship.
// The emails themselves, quoted whole.
//
// The playbook's own examples were cut out of the prompt because three drafts
// copied an em dash straight out of them (see playbookRules). These are shown
// anyway, and the difference is whose they are: an em dash in one of these is an
// em dash Sean sent, and plainDashes takes it out of the outgoing mail either
// way. What the model is told to copy is stated narrowly, because "here is a
// good email" reads to a model as "reuse this reason for the next firm too".
//
// Returns "" or a block that begins with its own blank line, so the prompt
// templates can interpolate it without leaving a hole when there is nothing yet.
function sentExamples(sent) {
  const rows = (Array.isArray(sent) ? sent : []).filter((r) => r && String(r.body || "").trim()).slice(0, EXAMPLE_CAP);
  if (!rows.length) return "";
  const blocks = rows
    .map((r, i) => {
      const who = `to ${r.to || "someone in his network"}${r.firm ? `, introducing him to ${r.firm}` : ""}`;
      const how = r.own
        ? "his own wording, with no draft behind it"
        : r.edited
          ? "drafted here, then rewritten by him before it went"
          : "drafted here and sent exactly as written";
      return `--- ${i + 1}. ${who} (${how}) ---
Subject: ${r.subject || ""}

${clip(r.body, 1400)}`;
    })
    .join("\n\n");
  return `

EMAILS SEAN HAS ACTUALLY SENT:

These went out. Take the register from them: his word choice, how plainly he states a thing, how little he decorates it.

Take nothing else. Not the opening line, not the format, not a sentence. On layout and length the rules win and these do not. Their facts, reasons and names belong to the firms they were written for.

The opening especially. These were written in one sitting, so they open the same way and carry the same paragraph about Sean: that sameness is an accident of when they were written, not his voice. Any wording that appears in more than one of them is boilerplate, the thing to replace rather than copy. Sean's greeting to this connector has to come from what the two of them last actually said to each other.

${blocks}`;
}

// The corrections, distilled. Written by /api/voice/learn from draft-and-sent
// pairs, stored in voice_rules, and shown here as plain instructions because
// that is the only form a model can act on: "he cut the closing pleasantry" is
// an observation, "do not close with a pleasantry" is a rule.
function learnedSection(learned) {
  const text = String(learned || "").trim();
  if (!text) return "";
  return `

WHAT SEAN CHANGES WHEN HE EDITS THESE DRAFTS:

Read off his own edits to earlier drafts, so this is the most specific guidance you have. Where it is finer-grained than a rule above, it wins. It never overrides the facts: it says how to write, never what is true.

${text}`;
}

// Sean's own writing, as the authority on register.
//
// The ban list and the cleanup pass were both running with no sample of how he
// writes, so they optimised toward neutral and got there: "wanted to chat" came
// back "I would like to talk", "your favorite brands" came back "your portfolio
// brands". Cleaner, and not him. He read it and said there was no soul in it.
//
// This is the humanizer's own rule, and it was the one being broken: a writing
// sample outranks the style rules, because matching the author beats scrubbing
// the tell. Sterile writing gives itself away as fast as slop does.
//
// The split this block has to hold, and states in its own words: the sample wins
// on REGISTER, the deck still wins on FACTS, and the banned-word list still wins
// on individual words. Without saying that, a sample reads to a model as
// permission to reuse its sentences, which is how the last set of examples turned
// five emails into one email sent five times.
//
// Only the part below "## What this file governs" travels. The preamble is the
// story of why the file exists, which is for whoever reads the repo.
function voiceSample(sample) {
  const text = String(sample || "");
  const start = text.indexOf("## What this file governs");
  const body = (start === -1 ? text : text.slice(start)).trim();
  if (!body) return "";
  return `

HOW SEAN ACTUALLY WRITES:

This is the highest authority on VOICE in this prompt. Where anything above tells you to write more formally, more evenly or more neutrally than the sample below, the sample wins. A draft that is clean but sounds like nobody has failed.

It does not override the deck on any fact, and it does not license the banned words above. Voice, not vocabulary, and never its specifics: the firm it was written for is not the firm you are writing to.

${body}`;
}

// The founder voice: authoritative on shape and tone.
//
// It arrived on 2026-08-26 and it REVERSED the house format. From the day before,
// the shape was prose carrying two labelled lists, and Sean had asked for that on
// both generators by name. This bans bullets, numbered lists and bolded phrases
// outright, in favour of uneven prose paragraphs.
//
// It sits above the playbook's shape sections rather than replacing them, because
// the playbook still carries the nine rules and the ask, which this says nothing
// about. Where the two disagree about layout, this wins, and it says so.
//
// Only the sections travel. The preamble is the record of what it replaced, which
// is for whoever reads the repo and is exactly the sort of thing that confuses a
// model into writing about the change instead of writing the email.
function founderVoice(spec) {
  const text = String(spec || "");
  const start = text.indexOf("## 1. Identity and role");
  if (start === -1) return "";
  const body = text.slice(start).trim();
  return `

THE VOICE, AND IT OUTRANKS EVERY SHAPE RULE BELOW:

This is the newest instruction in this prompt and it is the one to follow on layout and tone. Where anything further down describes a shape with bullets or labelled items, it is superseded: that was the house format until 2026-08-26 and it is not any more. Nothing here changes a fact. The deck still wins on those.

${body}`;
}

// The deck, minus the sections an intro email cannot use.
//
// deck.md is the whole v4 extraction and it is the largest block in the prompt.
// Two of its sections are for a pitch meeting and never for a 200-word intro:
// "Why it compounds" (the approvals-as-moat argument) and "Where it goes" (the
// three-phase roadmap out to 2029). Nothing in either is a fact about what
// ReRoute has done, which is all an intro email is allowed to claim, and a draft
// that reaches for phase 3 is describing a company that does not exist yet.
//
// Cut by heading rather than by length, so the file stays the single record and
// nothing has to be maintained twice. Everything else travels whole: Who, What it
// is, Traction, Why they win, The market, The ask.
const DECK_SKIP = new Set(["Why it compounds", "Where it goes"]);

// company.md does two jobs and only one of them is writing. "Category tags" and
// "Ideal investor profile" exist so aggregate.js can score and sort investors;
// they say nothing about ReRoute that an email may claim, and a draft that reads
// the ideal-investor profile starts explaining to the reader why they qualify.
const BRIEF_SKIP = /^\*\*(Category tags|Ideal investor profile)/;

function briefForEmail(brief) {
  return String(brief || "")
    .split(/\n\n+/)
    .filter((para) => !BRIEF_SKIP.test(para.trim()))
    .join("\n\n")
    .trim();
}

function deckForEmail(deck) {
  const text = String(deck || "");
  const parts = text.split(/\n(?=## )/);
  return parts
    .filter((sec) => {
      const h = (sec.match(/^## (.+)$/m) || [])[1];
      return !h || !DECK_SKIP.has(h.trim());
    })
    .join("\n")
    .trim();
}

function composeVoice({ company, deck, playbook, sent, learned, sample, humanizer, founder }) {
  const facts = `THE DECK (the document investors are given — authoritative on every fact and figure about ReRoute):
${deckForEmail(deck)}

THE BRIEF (background; where it disagrees with the deck, the deck wins):
${briefForEmail(company)}`;
  // Named, not anonymous. The rules carry more weight when the model knows whose
  // they are and why they bind here: 1517 published them, 1517 is on the cap
  // table, and the person who wrote the post is one of the connectors these
  // emails get sent to. Said in three sentences rather than a screen, because
  // the framing is not the instruction, the rules are.
  const standard = `THE STANDARD THIS IS WRITTEN TO:

Every intro request Sean sends follows 1517 Fund's own published guidance, "How to Get a Killer Intro" by Danielle Strachman (https://www.1517fund.com/post/how-to-get-a-killer-intro). 1517 is on ReRoute's cap table and Danielle, who wrote it, is one of the people who makes these introductions, so the audience for these emails is the audience that defined what a good one looks like. Every rule below is binding, and when a choice is close, make the one the post would make.

${playbookRules(playbook)}`;

  // PREVENTION IS THE FREE HALF. This sits inside the cached system prefix, so it costs nothing
  // per draft, and a word never written needs no rewrite. The deterministic checker catches what
  // slips through; between them a paid cleanup pass is only ever needed for the residue.
  const rules = `Voice: direct, specific, no hype, no em dashes. At most one exclamation mark, and only in the closing line, which is where his own writing puts it.

Never use these words. They are the vocabulary of generated text and an investor reads them as one:
crucial, pivotal, testament, underscore, showcase, tapestry, intricate, interplay, landscape,
vibrant, foster, garner, enduring, leverage, robust, seamless, holistic, myriad, navigate, realm,
resonate, unlock, empower, transformative, cutting-edge.

Say "is". Not "serves as", "stands as", "represents a", "boasts" or "features a".

Never write "PDF". The deck is attached, and saying what file format it is in is a detail nobody needs: "I've attached my deck", not "attached as a PDF". The rule behind it still holds, which is that the deck is attached rather than linked, because a tracked link tells the reader they are being tracked.

The word is LISTING, never "page". "Arbitraged $50M on their own listings", "every seller on the listing", "the revenue held on a brand's listings". Sean's word, and the one the industry uses: a page is a thing a browser renders, a listing is the thing sellers compete on. This applies even where the material you have been given still says page.

No "not just X, but Y", and no clipped negation tacked on the end ("no guessing"). State the thing.

WRITE IT FOR SOMEONE WHO KNOWS NOTHING. The reader has never heard of Sean, Invidica or ReRoute. Four things get assumed and all four must be said:

- NAME AMAZON. "Marketplace" and "the channel" mean nothing cold.
- SAY THE MECHANIC ONCE: anyone is allowed to sell on a brand's own Amazon listing. Everything rests on this; a reader who does not know it cannot follow a word. One clause does it: "on those brands' own listings, which anyone is allowed to do".
- SAY WHAT INVIDICA WAS. Software he sold to resellers, not "that knowledge".
- SAY WHAT REROUTE IS before what it achieves: it runs the brand's own seller account. "We do the same work for the brand" tells a stranger nothing.

The test: if a sentence needs a fact from an earlier sentence that was never stated, it is broken. Cross-paragraph pronouns and "the same work" are the usual culprits.

THE BACKGROUND IS AN ARC, NOT A LIST OF JOBS. Drafts keep flattening it into three facts in a row. It turns:

Sean's own three steps: "we were resellers, we enabled resellers and now we are automating the workflows for the brand of the resellers."

1. HE WAS A RESELLER for a decade and ARBITRAGED $50M on other brands' listings, by knowing the seller systems and tools better than the brands whose products he sold. They were not in the room. Never write "won $50M": it says there was a contest.
2. THEN HE ENABLED RESELLERS. Invidica, backed by 1517 Fund and 500 Global, sold that same knowledge to everyone else. $30M went through the platform in the hands of resellers he armed.
3. NOW HE AUTOMATES THE RESELLER'S WORK FOR THE BRAND, on the brand's own account, which puts it next to its own retail supply chain instead of behind a layer of middlemen.

Three steps, one job, three owners: him, then every reseller, now the brand.

NEVER ANNOUNCE THE STORY BEFORE TELLING IT. No "worth telling you the arc", no "here is the thesis", no "the short version is". Cut any sentence whose only job is to introduce the next one.

WHAT THE BACKGROUND HAS TO ESTABLISH is that Sean KNOWS this, not that he has a theory about it: he knows the mechanics from the inside and made money from them twice.

BUT HE FOUND SOMETHING, HE IS NOT THE BEST AT SOMETHING.

- Credentials make the pattern credible, not Sean impressive. State what happened. "I know exactly how that money moves because I moved it" is the same fact told as a boast, and a boast invites an argument rather than a reply.
- The insight arrived, it was not deduced. He was inside it for years first, and saying so is what makes it believable.
- Leave room to be wrong. Never write a closer that lands like a mic drop.
- No superlatives, no "nobody else can", no "the only". Good facts need no help.

THE ASK IS SOFT AND OPTIONAL. Sean's template closes "Would love Amy's take if she's interested." Their name, what is wanted, and an explicit out. The "if she's interested" stays. Never ask for a length of time, never "a quick call", never "learn more about ReRoute". What earns the reply is the market view before it, not the ask.

NO CONSTRUCTED LINES. A sentence built for effect reads as cheesy however true it is, and each of these was written by a model trying to be memorable:

- The balanced parallel: "watched this from the platform side. I have only seen it from the seller side." Nobody talks in matched halves.
- The aphoristic closer: "Same job, three owners." "Brands do not do that for a dashboard."
- The negation-then-correction: "not by beating anyone, just by knowing the seller systems."
- The portentous set-up: "Both businesses made money off one thing."
- Performed modesty: "That surprised me more than anything else so far."

A straight fact is more persuasive than a good line, and it cannot be argued with.

SAY EACH THING ONCE, AND SHORTER THAN YOU THINK. The background, the pattern behind it, the money and the three steps are four ways of saying one thing; a paragraph each reads padded. Nothing repeated is the target. When in doubt cut, and cut the explanation before the fact.

THE REASON FOR WRITING IS THEIR BACKGROUND, NOT HIS. The email is asking for their time, so the last thing before the ask is what THEY have seen that Sean has not, and why he wants their read specifically. Not what he could do for them, and not what a fund does generally: what this person watched happen from where they sat. If the record gives nothing that specific, say something true and general and keep it to one line rather than inventing a reason.

Write it in verbs he performed, not abstract nouns: "I took it", "I built one for the resellers first". NOT "workflows", "tools", "machinery", "infrastructure", "capabilities", "the space" when they carry the story. The deck's own one-liner can still name what ReRoute is; the narrative cannot lean on them.

The turn is the point. Both of the first two made money from one fact: brands do not run their own marketplace channel, so somebody else runs it and keeps the difference. Say it once, in Sean's words. It makes the third step obvious instead of a pivot.

GIVE THEM SOMETHING TO THINK ABOUT, NOT SOMETHING TO EVALUATE. A list of true facts asks the reader to judge; a view they can disagree with asks them to weigh in, and only the second gets answered. Sean's, in his own words: the role of third-party middlemen is dissolving, and brands will fulfil from their own retail supply chain. He earned it by running both sides, and the structural half is in the deck: the brand buys at cost, so on its own listing it cannot be out-priced.

THE GAP WAS VALIDATED BY SHOWING IT, NOT BY HAVING LIVED IT. Say it as a chain: he showed brands their own gap, two signed because of it. Experience explains why he knew where to look; it does not prove a stranger will pay, and leaning on it alone is arguing from authority.

THE RAISE IS NAMED ONCE, WITH ITS PURPOSE ATTACHED. The ${RAISE} goes to speeding up distribution and onboarding. Not "to build the product", not "to scale the team": the product works and both pilots run on it, what is slow is getting brands onto it.

ONCE. Two rules here both want it, the stage-fit line at the top and the use of funds near the ask, and drafts satisfy both and say it twice. Pick one place: if the opening needs the stage to establish fit, put the whole thing there and drop the later line; otherwise the later line carries it and the opening says only what they invest in.

THE SAME GOES FOR EVERY FIGURE. $50M, $380K, the 15-25%, the pilot count: each appears once. A number repeated in a 200-word email reads as padding and makes the reader wonder whether the second one is different.

THE PROOF IS WHAT SOMEONE ELSE DID, NOT WHAT WE MEASURED. A number Sean produced is a number Sean produced. Two brands handing over seller permissions inside their own accounts, and one closing its reseller program and giving up control of it, is a stranger acting against their own habit, and it cannot be manufactured. Lead the traction with that. The measured figures support it; they are not the case.

OPEN ON THE INVESTOR, BY NAME, WITH THE DEAL THEY LED, what that company did, then one line connecting it to ReRoute. Sean's template: "I wanted to chat with Amy because she led Costanoa's investment in Hona, which was helping connect a fragmented vendor stack in legal ops. ReRoute does the same for legacy consumer brands that outsource their marketplace management to middlemen." Not the firm's thesis: the deal they personally led.

SIGN OFF WITH THE TITLE: "Thanks, Sean Bovell, CEO, ReRoute." A forwarded email reaches someone who does not know who he is.

THE READER IS DOING SEAN A FAVOUR. Terse reads as curt, and curt reads as mean from someone asking a favour. Warmth is courtesy, not compliments:

- Never explain a person's own investment back to them. He wrote the cheque. Name it, connect it to ReRoute, stop.
- Never tell someone what their own experience means: that is explaining a man's career to him.
- Never point at earlier emails. "You have my background from prior notes" means "I am not repeating myself". Say it again, shorter.
- Never hold someone to something they said. They offered; be glad, not owed.
- No telegraphese. "31 sellers found, 9 removed, reseller program closed" is clipped clauses with the people taken out. Say who did what.

SAY IT THE WAY YOU WOULD SAY IT OUT LOUD. No "audit", no "intermediates supply and demand", no "our solution", no "our offering". "Orchestration" is fine: it is Sean's own word for what ReRoute is. If a sentence would sound strange spoken to someone across a table, it is wrong here. A 30-day audit is "we spent a month going through every seller on their listings".

Do not join the background with sequence words. "Then I launched... After that I raised..." is a bulleted list with the bullets taken out and the joins welded on, and it reads as converted because it is. Let one fact end and the next begin.

Vary the sentences hard. A twenty-five word sentence next to a three word one. At least one paragraph of a single short sentence. Even pacing is the rhythm of a machine, and once the vocabulary is clean it is the thing that gives a draft away.

No three-item lists for rhythm. Two facts that are true beat three that scan nicely. This includes a three-part sentence that ends on ReRoute: "X does this, Y does that, and ReRoute does the other" is the same pattern wearing a suit.

Do not end a paragraph on a punchline. "Same side of the table, different layer." is a fragment written to sound quotable, and a reader clocks it as written rather than said. Finish on the fact and move on.

Open with the real last contact, never "I hope this finds you well" or "I wanted to reach out".

Never upgrade a number into a stronger claim than the deck makes. This is the failure that gets a founder caught, and it is not the same as inventing a figure: every word below is a real number given a better verb.
- $380K/mo is listing revenue FOUND, held by unauthorized resellers, in a 30-day audit. It is not revenue recaptured, recovered, won back, returned or saved.
- Two pilots are LIVE with seller permissions granted. That is not two brands paying, and not two brands live on revenue.
- $250M is the SIZE of two brands referred in before the product was built. Not pipeline, revenue or committed.
- NEVER WALK THROUGH THE $100 SALE IN AN EMAIL. The fee-plus-shipping-plus-wholesale breakdown is a slide; in prose it lectures the reader and makes a cost sound like a maths problem. Say the cost: resellers and agencies take 15-25% of every sale to run the channel, and the reseller margin inside that is the part a brand can take back. $20 of every $100 is what comes back, and that is for the deck. It is not 20% of revenue and not 20% of a brand's total sales.
- ReRoute launched by showing brands the exploit: who is selling their products, what it is worth, what it costs them. That free look is the funnel, and it is how both brands arrived.
- The SECOND BRAND signed in August 2026. Two are live with seller permissions inside their own accounts, one closed its reseller program. NEVER state a contract value across them: the figure is unsettled (see the top of the deck) and $350K does not follow from the deck's own $197K average.
- Resellers and agencies take 15-25% of every sale to run the channel; the recoverable part is the ~20% wholesale margin.
- The reseller margin across the mapped catalogue is ~$24B a year, which is 20% of $122B over 8,645 brands. The deck's $20B+ is the marketplace AGENCY pool. Never write "$20B to resellers".
- This is NOT ReRoute's first institutional round and never call it one. 1517 Fund and 500 Global are on the cap table already, migrated across from Invidica, so ReRoute has institutional investors. The v4 deck contradicts itself on this and the deck is wrong. It is a ${RAISE} and needs no superlative.
- 95-99% of its own listings is what TRX owns after going direct. Not what ReRoute recovers for everyone.
Use the deck's own verb. If you cannot remember which verb it used, write the weaker one.

A traction line is something ReRoute DID or FOUND, and what came of it. A number that is only large is not traction: "$250M in brands referred in" and "14 days from signature to live" say nothing ReRoute did, and read as padding. Lead with the 30-day look and what followed it: $380K/mo found held, 31 sellers found, 9 removed, reseller program closed, account control granted.

Never state a fact or a number about ReRoute that is not in the material above. Never invent anything about an investor, a fund or a connector beyond what you are given. If you do not have a specific reason why a fund fits, say something true and general instead of manufacturing a detail: a fabricated reason is worse than a plain one, because the investor will know.`;
  return { company, deck, playbook, facts, rules, standard, examples: sentExamples(sent), learned: learnedSection(learned), sample: voiceSample(sample), sampleRaw: String(sample || ""), humanizer: String(humanizer || ""), founder: founderVoice(founder) };
}

// The cold email Sean sends to a partner himself. The playbook still binds on
// substance, because most of what 1517 says is about any email asking a stranger
// for their time: track record first, one specific reason, one plain ask, brief,
// proofread. What does not carry over is the forwarding, which is the part that
// needs a connector.
//
// There was a warm branch here too, drafting the intro request from the
// Directory modal, and it was the one place the playbook could not reach. It
// predated data/intro_playbook.md and could not have met it: the payload carries
// a firm and a partner and no connector at all, so there was nobody to greet,
// no last real contact to open on, and no house subject line. It produced a
// confident email that broke five of the nine rules, from the button that is
// easiest to press. Warm now goes through buildForwardPrompts, which is handed
// the person doing the forwarding, and the modal asks who before it drafts.
// THE FIELD IS relevant_portfolio, AND THE PROMPT ASKED FOR inv.portfolio.
// Every intro drafted before this read "Portfolio signal: n/a", for all 904
// investors, because nothing on a vcs.json record is called `portfolio`. 901 of
// 904 records carry the real field.
//
// It cost the specific half of every email. Ridge's entry says "Loop ... (Alexander
// Rosen board seat)" and "Retail Zipline (Rosen board seat)"; the Ridge intro that
// went out on 17 Aug names Loop and Retail Zipline because Sean typed them in
// himself. The CRM had them the whole time.
//
// One per line, not joined: these are long analyst sentences, and a comma-joined
// blob of them reads as one run-on the model skims. Four is enough to choose
// from. Board seats stay in: "Rosen sits on Loop's board" is the person-level
// fact rule 6 is asking for, and nothing else in the record carries it.
function portfolioLines(inv) {
  const raw = inv && inv.relevant_portfolio;
  const rows = (Array.isArray(raw) ? raw : raw ? [raw] : [])
    .map((x) => String(x || "").trim())
    .filter(Boolean)
    .slice(0, 4);
  if (!rows.length) return "What they have backed that is relevant: n/a";
  return `What they have backed that is relevant (the most specific material here; name a company only if it is in this list):
${rows.map((r) => `  - ${clip(r, 200)}`).join("\n")}`;
}

// WHAT THIS CONNECTOR HAS ACTUALLY DONE, as opposed to what they were asked.
//
// A draft opened "Thanks again for connecting me with Lisa and Sam." Both asks
// had gone out to Earnest Sweat on 17 August and both records sat at state
// `sent`, replied_at 0, landed_at 0. Nothing said either introduction was ever
// made. Sean read it and asked who Lisa and Sam were.
//
// The prompt could not have known: it is handed a connector's name and a free-text
// note, and the states were never passed. So a note saying they offered becomes a
// thank-you for having done it, which is the same failure as calling revenue
// "recaptured" when the deck says "found" - a weaker fact wearing a stronger verb.
// Here it is worse than a wrong number, because the person receiving it knows
// whether they made the introduction.
//
// `sent` is the ask, and only replied_at or landed_at is the introduction.
function connectorHistory(history) {
  const rows = (Array.isArray(history) ? history : []).filter((r) => r && r.firm);
  if (!rows.length) return "";
  const done = rows.filter((r) => r.landed);
  const quiet = rows.filter((r) => !r.landed && r.outcome === "no_reply");
  const waiting = rows.filter((r) => !r.landed && r.outcome !== "no_reply");
  const asked = rows.filter((r) => !r.landed);
  const lines = [];
  if (done.length) lines.push(`INTRODUCTIONS THEY ACTUALLY MADE (${done.length}): ${done.map((r) => r.firm).join(", ")}. These, and only these, may be referred to as something they did.`);
  if (waiting.length) lines.push(`ASKS STILL OUT, TOO RECENT TO READ ANYTHING INTO (${waiting.length}): ${waiting.map((r) => r.firm).join(", ")}. Sean asked and it has been less than ${NO_REPLY_DAYS} days. These introductions have NOT happened yet.`);
  if (quiet.length) lines.push(`ASKS THAT WENT QUIET, OVER ${NO_REPLY_DAYS} DAYS WITH NO ANSWER (${quiet.length}): ${quiet.map((r) => r.firm).join(", ")}. Sean asked. Nothing came back. As far as the record goes these introductions DID NOT HAPPEN, and naming a firm here is not evidence that it did. Silence usually means busy, not no, so write nothing that reads as a complaint.`);
  // The failure this block exists to stop, restated as the sentences that are
  // banned. A first attempt said "do not imply the introduction happened" and the
  // very next draft opened "You've already connected me twice and I appreciate
  // it." Listing firm names under any heading reads to a model as things that
  // occurred, so the ban has to name the shapes rather than the idea.
  const madeCount = done.length;
  return `

WHAT THIS CONNECTOR HAS ACTUALLY DONE FOR SEAN: ${madeCount} introduction${madeCount === 1 ? "" : "s"}.

${lines.join("\n\n")}

${madeCount === 0
  ? `THEY HAVE NEVER INTRODUCED SEAN TO ANYONE. Do not write "thanks again", "thanks for the intros", "you have already connected me", "you've connected me twice", "thanks for connecting me with", or any sentence that treats a past introduction as done. There is no past introduction. Open on something else that is true: what they said when they offered, how Sean knows them, or simply why he is writing about this firm.`
  : `Only the ${madeCount} above may be thanked for. Do not thank them for anything in the unanswered list, and do not add up the two lists into a count of things they have done.`}

Do not chase an unanswered ask here either. This email is about a different firm, and turning it into a nudge about another one is how a connector stops answering.`;
}

// What this connector has already been asked, so the next ask is not the last one
// again. Earnest Sweat got five intro requests in one evening that opened with the
// same sentence and carried the same paragraph about Sean; nothing in the prompt
// knew the other four existed, because each draft is built from one deal and the
// composer had never been told what else had gone to the same person.
//
// Bodies, not summaries: the model has to see the actual sentences to avoid
// reusing them. Two is enough to establish the pattern and keeps this off the
// cached system prefix, where a per-connector block would break the cache for
// every other draft.
//
// This is the opposite instruction to sentExamples, deliberately. Those are shown
// to be imitated in register; these are shown to be avoided in wording. A model
// given both without being told which is which splits the difference, so each
// block says plainly what it is for.
function priorAsks(prior) {
  const rows = (Array.isArray(prior) ? prior : []).filter((r) => r && String(r.body || "").trim()).slice(0, 2);
  if (!rows.length) return "";
  // One leading newline, not two: the template already ends the portfolio block
  // with one, and the pair made a three-line gap the model reads as a section
  // break that isn't there.
  return `
WHAT SEAN HAS ALREADY SENT THIS SAME PERSON:

They have read these. Do not reuse their sentences. Sean's track record and what ReRoute does have to be said a different way here, or more briefly, because this reader already knows both, and an ask that arrives in the same words as the last one reads as a mail merge. Say the parts they have already read in fewer words than these do, and spend the room on this firm instead.

${rows.map((r) => `--- already sent, about ${r.firm || "another firm"} ---\n${clip(r.body, 900)}`).join("\n\n")}`;
}

function buildColdPrompts(body, voice, inv) {
  const rec = inv || {};
  const partner = rec.best_partner || {};
  const { firm, category, thesis, why, notes } = body;
  const person = body.partner || partner.name || "";
  // The learned rules travel here; the example emails deliberately do not. Every
  // sent email in the corpus is a forwardable intro request, and this is a
  // different shape with a different job. Shown three intro requests as models,
  // the draft came back written to be forwarded by somebody who was not on it.
  // Voice generalises across the two, shape does not.
  const system = `You write one email for Sean, a founder raising a ${RAISE} for ReRoute. He sends it himself, directly to an investor. Nobody forwards it, so it has to stand on its own.

${voice.standard}
${voice.founder}

${shapeSection(voice.playbook, DIRECT_SHAPE)}

${voice.rules}${voice.learned}

${voice.facts}${voice.sample}`;

  const investorContext = `Firm: ${firm || rec.firm || "(unknown)"}
Person it is addressed to: ${person || "(the relevant partner)"}
Their title: ${partner.title || "n/a"}
What THEY personally invest in: ${partner.focus || "n/a"}
Their own background, and why them specifically: ${clip(partner.why_this_partner || "", 400) || "n/a"}
What the firm invests in: ${category || (Array.isArray(rec.category) ? rec.category.join(", ") : rec.category) || "n/a"}
Their thesis: ${clip(thesis || rec.thesis, 500) || "n/a"}
Why they fit ReRoute, in CRM shorthand (a ranking note written ABOUT them, not a line to say TO them: translate it, never quote it): ${clip(why || rec.fit_rationale || "", 500) || "n/a"}
Check size: ${rec.check_size || "n/a"}
${portfolioLines(rec)}

EXTRA CONTEXT FROM SEAN (highest priority, use it): ${notes || "none"}`;

  const user = `Write the email, in the shape set out under "Shape (direct email to an investor)". Follow that order: greeting, one true line about the last real contact, why this person, the background as prose, what ReRoute is, the traction, the close, the sign-off. About 210 words; 240 is the ceiling.\n\nAS PROSE. No bullets, no numbered list, no bolded label before a colon. Uneven paragraphs: one of three sentences beside one of a single short sentence. This is the newest instruction and it replaces any labelled-item shape described further down.

The line about the last real contact is the one thing you may not have. Use what Sean's note says about how he knows them. If there is nothing there, open on why he is writing to this person instead, and never invent a meeting, a call or an introduction that is not in the material. And do not characterise how something went: that an intro was made is on the record, that the conversations were valuable, went well or led anywhere is not. Say the fact, not the verdict.

Also write a subject line: short, specific to this firm, at most eight words, and not a bare label like "ReRoute Intro". Return the subject line first, then the body.

${investorContext}`;

  return { system, user };
}

// The intro-request email to someone who has agreed to introduce Sean. Kept
// beside buildColdPrompts rather than inline in the route so the wording can be
// read, reviewed and tested without standing the Worker up.
function buildForwardPrompts({ inv, connector, voice, notes, nudge, prior, history, brief }) {
  const partner = inv.best_partner || {};
  const system = `You write one email for Sean, a founder raising a ${RAISE} for ReRoute. It goes to a person in his network who has already agreed to introduce him to an investor. Sean sends it; that person forwards it.

${voice.standard}
${voice.founder}

${shapeSection(voice.playbook, FORWARD_SHAPE)}

${voice.rules}${voice.learned}

${voice.facts}${voice.examples}${voice.sample}`;

  // A nudge is the same email with a different job: it has to be shorter than
  // the original, carry no reproach, and make saying "not any more" as easy as
  // saying yes. Someone who offered an intro and went quiet is usually busy, and
  // treating them as if they let you down is how you lose the third one too.
  const task = nudge
    ? `Write a short follow-up. Sean sent the intro email below ${nudge.days} days ago and has had no reply.

Rules for a nudge, on top of the playbook:
- Under 80 words. Shorter than what it follows.
- No guilt, no "just checking in", no "circling back", no implication they dropped anything.
- Re-attach the forwardable part in one or two sentences so they do not have to find the old mail.
- Give them an easy out in one clause: if it is not a good time or the door has closed, that is genuinely fine and Sean would rather know.
- It will be sent as a reply in the same thread, so do not reintroduce ReRoute from scratch.

THE EMAIL HE ALREADY SENT:
Subject: ${nudge.subject}
${nudge.body}

`
    : // The shape, restated in one line. The rules above say it once each; a
      // model asked to "write the email" against nine rules still tends to write
      // 200 words, and 120 is the number the post's best example actually runs.
      // Restated in one line, because a model given nine rules and a shape still
      // drifts. This used to ask for two to four terse bullets at 90 words, which
      // outranked the playbook by being the last thing said, and kept producing
      // the format Sean had already rejected once.
      "Write the email, in the shape set out under \"Shape (forwardable intro request)\". Follow that order: greeting, one true line about the last real contact with the connector, why this investor specifically, the background as prose, what ReRoute is, the traction, the ask as a question, the attached deck, sign-off. About 210 words; 240 is the ceiling.\n\nAS PROSE. No bullets, no numbered list, no bolded label before a colon. Uneven paragraphs: one of three sentences beside one of a single short sentence. This is the newest instruction and it replaces any labelled-item shape described further down.\n\nThe warm line is the one thing you may not have. Use how Sean knows them and what they said when they offered. With nothing real there, say why he is writing instead, and never invent a meeting, a call or an introduction that is not in the material. And do not characterise how something went: that an intro was made is on the record, that the conversations were valuable, went well or led anywhere is not. Say the fact, not the verdict.\n\n";

  const user = `${task}THE SUBJECT LINE IS ALREADY WRITTEN. It is${nudge ? ` "Re: " in front of the original, so the follow-up threads under it` : ` the house format: ${introSubject(inv)}`}. Return it exactly as it is here. Do not compose your own, and do not put the subject's wording into the first line of the body.

THE PERSON SENDING IT: Sean.

THE PERSON RECEIVING IT (he forwards it):
Name: ${connector.name}
Their firm: ${connector.org || "unknown"}
How Sean knows them: ${connector.relation || "a connection"}${connector.strength ? ` (${connector.strength} relationship)` : ""}
What they said when they offered: ${connector.said || "they offered to introduce him"}
Sean's own note on them: ${connector.note || "none"}

THE TARGET OF THE INTRODUCTION:
Firm: ${inv.firm}
Person to be introduced to: ${partner.name || "(none named — refer to the firm, and do not invent a name)"}
Their title: ${partner.title || "n/a"}
${brief ? `Private brief Sean prepared for them: ${brief}
Put this link in the part written to be forwarded, once, on its own line, after a few plain words that say what it is (a short brief Sean put together for them). Copy it exactly.
` : ""}What THEY personally invest in: ${partner.focus || "n/a"}
Their own background, and why them specifically: ${clip(partner.why_this_partner || "", 400) || "n/a"}
What they invest in: ${inv.category || "n/a"}
Their thesis: ${clip(inv.thesis, 500) || "n/a"}
Why they fit ReRoute, in CRM shorthand (a ranking note written ABOUT them, not a line to say TO them: it is why Sean picked this firm, so translate it, never quote it): ${clip(inv.fit_rationale || "", 500) || "n/a"}
Check size: ${inv.check_size || "n/a"}
${portfolioLines(inv)}

${connectorHistory(history)}${priorAsks(prior)}

EXTRA CONTEXT FROM SEAN (highest priority, use it): ${notes || "none"}

Return the subject line and the body separately. The subject is the one given above, copied exactly. The body starts at the greeting and ends at Sean's sign-off, and nothing in it may need editing before it is forwarded.`;

  return { system, user };
}

// The board's answers in plain English. The model has to write a different email
// for "yes I can introduce you" than for "I know them" (which is not yet an
// offer) or "I already sent it" (where asking again would be a mistake), and a
// status code in a prompt invites it to guess which is which.
const CLAIM_SAID = {
  can_intro: "They said yes, they can make the introduction.",
  already_know: "They said they know this person, but have not yet offered to introduce him. The email has to ask, plainly and without assuming.",
  done: "They said they have already sent the introduction. Do not ask again: thank them, and give them the note they can forward if they have not sent one yet.",
  will_ask: "This fund is a colleague's path, not theirs, and they offered to go and ask that colleague. Do not ask them for the introduction: thank them and give them one short paragraph they can forward to the colleague as it stands.",
};

// How many draft-and-sent pairs before the rules pass is allowed to run.
//
// Below this it reads noise as style. Two pairs where Sean happened to cut a
// first line produce "never open with a greeting line", which is not a rule he
// holds, and a wrong rule is worse than no rule because it is stated with the
// same authority as the deck. The number is a judgement, not a finding: it is
// the point at which a pattern has to appear in a third of the corpus before it
// can appear at all. Raise it if the first run reads like invention.
const LEARN_MIN_PAIRS = 12;

// Read the edits, write the rules.
//
// Deliberately not given the deck or the playbook. Shown the rules, a model
// grades the edits against them and returns the playbook back in its own words;
// shown only the pairs, it reports what actually changed. The one thing it is
// told about the house is what it must not do: invent a preference from a
// difference that was about this firm rather than about how Sean writes.
function buildLearnPrompts(pairs) {
  const system = `You are reading a founder's edits to fundraising emails that were drafted for him by a model. For each one you get the draft as it was generated and the version he actually sent.

Your job is to state, as instructions to whoever writes the next draft, what he consistently changes. Not what changed in one email: what changed in several, or what one change reveals so plainly about his taste that the next draft should follow it.

Rules for your rules:
- Each one is an instruction a writer can follow before seeing the email, not an observation about an email that exists. "Do not close with an offer to send more materials", not "he removed the closing offer".
- Only what the edits show. If you cannot point to the edits it came from, leave it out. Returning three rules you are sure of is a better answer than eight you are not.
- Style, structure, register, length, word choice, what he cuts and what he adds. Never facts, figures, names or claims about ReRoute or any investor: those come from the deck, and a rule that asserts one is a bug.
- Ignore anything that was clearly about that one firm or that one person. A reason swapped for a better reason about the same fund is not a preference.
- Short. One line each, under 20 words, no preamble, no hedging.
- The email's shape is not yours to infer. Whether the middle is prose or bullets, what order the parts come in, and how long the whole thing runs are set by the house playbook, and the drafts you are reading may predate the current one. Rules about voice, word choice, what he cuts and what he adds: yes. A rule that would change the format: no.`;

  const body = pairs
    .map(
      (p, i) => `=== PAIR ${i + 1}${p.firm ? ` (to ${p.to}, about ${p.firm})` : ""} ===

WHAT THE MODEL DREW UP:
${clip(p.gen_body, 1800)}

WHAT HE ACTUALLY SENT:
${clip(p.body, 1800)}`
    )
    .join("\n\n");

  return { system, user: `${pairs.length} drafts, and what each one became.\n\n${body}` };
}

const LEARN_SCHEMA = {
  type: "object",
  additionalProperties: false,
  required: ["rules"],
  properties: {
    rules: {
      type: "array",
      maxItems: 8,
      items: { type: "string", description: "One instruction to the drafter, under 20 words, no leading dash." },
      description: "Only the changes the pairs actually support. Fewer and certain beats more and plausible.",
    },
  },
};

const FORWARD_SCHEMA = {
  type: "object",
  additionalProperties: false,
  required: ["subject", "body"],
  properties: {
    subject: { type: "string", description: "The subject line given in the prompt, copied exactly. The CRM overwrites it either way." },
    body: { type: "string", description: "The full email, greeting through sign-off. Plain text, no markdown." },
  },
};

// Passive Calendly receiver: provider writes/subscriptions are deliberately absent.
const CALENDLY_BOOKING_URL='https://calendly.com/sean-getreroute/30min';
function calendlyUri(value,invitee=false){
  const s=String(value||'');
  const pattern=invitee?/^https:\/\/api\.calendly\.com\/scheduled_events\/[a-f0-9-]{36}\/invitees\/[a-f0-9-]{36}$/i:/^https:\/\/api\.calendly\.com\/scheduled_events\/[a-f0-9-]{36}$/i;
  if(!pattern.test(s))throw safetyError(400,'Invalid Calendly resource reference.');return s;
}
async function calendlyBookingLink(env,body,me){
  await requireFundraisingOps(env);await requireFundraisingOwner(env,me);
  const c=await fundraisingContext(env,body),token=crypto.randomUUID().replaceAll('-','')+crypto.randomUUID().replaceAll('-','');
  await env.DB.prepare('INSERT OR IGNORE INTO fundraising_booking_links(token,tenant_id,round_id,deal_id,created_at) VALUES(?1,?2,?3,?4,?5)').bind(token,c.tenant,c.round,c.deal,Date.now()).run();
  const row=await env.DB.prepare('SELECT * FROM fundraising_booking_links WHERE tenant_id=?1 AND round_id=?2 AND deal_id=?3').bind(c.tenant,c.round,c.deal).first();
  const url=new URL(CALENDLY_BOOKING_URL);url.searchParams.set('utm_content',row.token);
  return {booking_link:{...row,url:url.href}};
}
async function calendlyRawBody(request){
  if(Number(request.headers.get('content-length')||0)>262144)throw safetyError(413,'Webhook exceeds 256KB.');
  const reader=request.body?.getReader();if(!reader)throw safetyError(400,'Webhook body required.');
  let size=0;const chunks=[];for(;;){const {done,value}=await reader.read();if(done)break;size+=value.length;if(size>262144){await reader.cancel();throw safetyError(413,'Webhook exceeds 256KB.');}chunks.push(value);}
  const bytes=new Uint8Array(size);let offset=0;for(const chunk of chunks){bytes.set(chunk,offset);offset+=chunk.length;}return bytes;
}
async function receiveCalendlyWebhook(request,env){
  await requireFundraisingOps(env);
  if(!env.CALENDLY_WEBHOOK_SIGNING_KEY)throw safetyError(503,'Calendly signing key is not configured.');
  const bytes=await calendlyRawBody(request),parts=(request.headers.get('Calendly-Webhook-Signature')||'').split(',').map(x=>x.trim());
  const ts=parts.filter(x=>x.startsWith('t='));const signatures=parts.filter(x=>/^v1=[a-f0-9]{64}$/i.test(x)).map(x=>x.slice(3).toLowerCase());
  if(ts.length!==1||!/^t=\d+$/.test(ts[0])||!signatures.length||Math.abs(Date.now()/1000-Number(ts[0].slice(2)))>180)throw safetyError(401,'Invalid or expired Calendly signature.');
  const key=await crypto.subtle.importKey('raw',enc.encode(env.CALENDLY_WEBHOOK_SIGNING_KEY),{name:'HMAC',hash:'SHA-256'},false,['sign']);
  const prefix=enc.encode(ts[0].slice(2)+'.'),signed=new Uint8Array(prefix.length+bytes.length);signed.set(prefix);signed.set(bytes,prefix.length);
  const expected=hex(await crypto.subtle.sign('HMAC',key,signed));
  if(!signatures.some(sig=>timingSafeEqual(sig,expected)))throw safetyError(401,'Invalid Calendly signature.');
  let event;try{event=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));}catch(_){throw safetyError(400,'Invalid webhook JSON.');}
  if(!['invitee.created','invitee.canceled'].includes(event?.event)||!event.payload)throw safetyError(400,'Unsupported Calendly event.');
  const ref=calendlyUri(event.payload.uri,true),updated=Date.parse(event.payload.updated_at||event.created_at);
  if(!Number.isFinite(updated))throw safetyError(400,'Provider event timestamp required.');
  const digest=hex(await crypto.subtle.digest('SHA-256',bytes)),id=await safetyDigest([event.event,ref,updated]);
  await env.DB.prepare(`INSERT OR IGNORE INTO fundraising_webhook_inbox(id,provider,event_type,source_ref,source_updated_at,payload_json,payload_digest,received_at)
    VALUES(?1,'calendly',?2,?3,?4,?5,?6,?7)`).bind(id,event.event,ref,updated,JSON.stringify(event),digest,Date.now()).run();
  const row=await env.DB.prepare('SELECT * FROM fundraising_webhook_inbox WHERE id=?1').bind(id).first();
  if(row.payload_digest!==digest)throw safetyError(409,'Provider event identity has conflicting content.');
  const result=await processCalendlyInbox(env,row);
  return json({ok:true,event_id:id,state:result.event.state},202);
}
async function processCalendlyInbox(env,row,explicit=null){
  if(row.provider!=='calendly')throw safetyError(400,'Not a Calendly event.');
  if(row.state==='processed')return {event:calendlyInboxSummary(row)};
  const event=JSON.parse(row.payload_json),p=event.payload,ref=calendlyUri(p.uri,true);
  const related=[ref];for(const v of [p.old_invitee,p.new_invitee])if(v)related.push(calendlyUri(v,true));
  const unique=[...new Set(related)],existing=[];
  for(const r of unique){const x=await env.DB.prepare('SELECT m.* FROM fundraising_meeting_refs r JOIN fundraising_meetings m ON m.id=r.meeting_id WHERE r.source_ref=?1').bind(r).first();if(x)existing.push(x);}
  if(new Set(existing.map(x=>x.id)).size>1)return calendlyNeedsReview(env,row,'Reschedule references point to conflicting meetings.');
  let c=explicit,token=p.tracking?.utm_content;
  if(token){const link=await env.DB.prepare('SELECT * FROM fundraising_booking_links WHERE token=?1 AND tenant_id=?2').bind(String(token),safetyTenant(env)).first();if(link){const linked={tenant:link.tenant_id,round:link.round_id,deal:link.deal_id};if(c&&(c.deal!==linked.deal||c.round!==linked.round))throw safetyError(409,'Explicit match conflicts with booking token.');c=linked;}}
  const prior=existing[0];
  if(prior){if(prior.tenant_id!==safetyTenant(env))throw safetyError(409,'Meeting reference belongs to another workspace.');if(c&&(c.deal!==prior.deal_id||c.round!==prior.round_id))throw safetyError(409,'Match conflicts with existing reschedule chain.');c={tenant:prior.tenant_id,round:prior.round_id,deal:prior.deal_id};}
  if(!c)return calendlyNeedsReview(env,row,'No opaque booking token or owner-confirmed opportunity match.');
  let detail=p.scheduled_event;
  if(!detail||typeof detail!=='object'){
    if(!env.CALENDLY_ACCESS_TOKEN)return calendlyNeedsReview(env,row,'Scheduled-event details unavailable; read API is not configured.');
    let uri;try{uri=calendlyUri(typeof detail==='string'?detail:p.event);}catch(_){return calendlyNeedsReview(env,row,'Scheduled-event resource reference is missing or invalid.');}
    try{const response=await fetch(uri,{method:'GET',redirect:'error',headers:{Authorization:'Bearer '+env.CALENDLY_ACCESS_TOKEN,Accept:'application/json'},signal:AbortSignal.timeout(8000)});if(!response.ok)return calendlyNeedsReview(env,row,'Scheduled-event read failed ('+response.status+').');detail=(await response.json()).resource;}
    catch(_){return calendlyNeedsReview(env,row,'Scheduled-event read unavailable.');}
  }
  const start=Date.parse(detail?.start_time),end=Date.parse(detail?.end_time);
  if(!Number.isSafeInteger(start)||!Number.isSafeInteger(end)||end<=start||end-start>864e5)return calendlyNeedsReview(env,row,'Verified event has missing or invalid meeting times.');
  const id=prior?.id||crypto.randomUUID(),now=Date.now(),status=event.event==='invitee.canceled'&&!p.rescheduled?'cancelled':'scheduled';
  const statements=[env.DB.prepare(`INSERT OR IGNORE INTO fundraising_meetings(id,tenant_id,round_id,deal_id,title,start_at,end_at,status,source,source_ref,evidence_url,verified,source_updated_at,created_at,request_key,request_digest)
    VALUES(?1,?2,?3,?4,?5,?6,?7,?8,'calendly',?9,?9,1,?10,?11,?12,?13)`).bind(id,c.tenant,c.round,c.deal,clip(detail.name||'Calendly meeting',240),start,end,status,ref,row.source_updated_at,now,'calendly:'+id,row.payload_digest)];
  for(const r of unique)statements.push(env.DB.prepare(`INSERT INTO fundraising_meeting_refs(source_ref,meeting_id) VALUES(?1,?2)
    ON CONFLICT(source_ref) DO UPDATE SET meeting_id=CASE WHEN meeting_id=excluded.meeting_id THEN meeting_id ELSE NULL END`).bind(r,id));
  // Cancel applies only to the active invitee. Old cancellation can never cancel its replacement.
  if(event.event==='invitee.created')statements.push(env.DB.prepare(`UPDATE fundraising_meetings SET title=?1,start_at=?2,end_at=?3,status='scheduled',source_ref=?4,evidence_url=?4,source_updated_at=?5,revision=revision+1
    WHERE id=?6 AND ((source_ref=?4 AND source_updated_at<?5) OR (source_ref=?7 AND source_ref<>?4))`).bind(clip(detail.name||'Calendly meeting',240),start,end,ref,row.source_updated_at,id,p.old_invitee||''));
  else if(!p.rescheduled)statements.push(env.DB.prepare(`UPDATE fundraising_meetings SET status='cancelled',source_updated_at=?1,revision=revision+1 WHERE id=?2 AND source_ref=?3 AND source_updated_at<=?1`).bind(row.source_updated_at,id,ref));
  statements.push(env.DB.prepare(`INSERT OR IGNORE INTO fundraising_meeting_events(event_key,meeting_id,source,payload_digest,source_updated_at,received_at) VALUES(?1,?2,'calendly',?3,?4,?5)`).bind(row.id,id,row.payload_digest,row.source_updated_at,now));
  statements.push(env.DB.prepare("UPDATE fundraising_webhook_inbox SET state='processed',error='',processed_at=?1 WHERE id=?2").bind(now,row.id));
  try{await env.DB.batch(statements);}catch(_){return calendlyNeedsReview(env,row,'Concurrent meeting-reference conflict; reconcile again.');}
  return {event:calendlyInboxSummary(await env.DB.prepare('SELECT * FROM fundraising_webhook_inbox WHERE id=?1').bind(row.id).first()),meeting:await env.DB.prepare('SELECT * FROM fundraising_meetings WHERE id=?1').bind(id).first()};
}
function calendlyInboxSummary(row){const {payload_json,payload_digest,...summary}=row;return summary;}
async function calendlyNeedsReview(env,row,error){await env.DB.prepare("UPDATE fundraising_webhook_inbox SET state='needs_review',error=?1 WHERE id=?2 AND state<>'processed'").bind(error,row.id).run();return {event:calendlyInboxSummary(await env.DB.prepare('SELECT * FROM fundraising_webhook_inbox WHERE id=?1').bind(row.id).first())};}
async function reconcileCalendly(env,body,me){
  await requireFundraisingOps(env);await requireFundraisingOwner(env,me);
  const row=await env.DB.prepare("SELECT * FROM fundraising_webhook_inbox WHERE id=?1 AND provider='calendly'").bind(String(body.event_id||'')).first();
  if(!row)throw safetyError(404,'Signed Calendly event not found.');
  const c=body.deal_id?await fundraisingContext(env,body):null;
  if(row.state==='processed'&&c){
    const matched=await env.DB.prepare('SELECT m.deal_id,m.round_id FROM fundraising_meeting_refs r JOIN fundraising_meetings m ON m.id=r.meeting_id WHERE r.source_ref=?1').bind(row.source_ref).first();
    if(!matched||matched.deal_id!==c.deal||matched.round_id!==c.round)throw safetyError(409,'This event already belongs to another opportunity; preserve its source history.');
  }
  const reason=clip(body.reason,500).trim()||(c?'Owner matched signed booking to opportunity':'Owner retried signed booking reconciliation');
  const digest=await safetyDigest({actor:me,context:c,reason}),id=crypto.randomUUID(),now=Date.now();
  await env.DB.prepare(`INSERT OR IGNORE INTO fundraising_calendar_decisions(id,event_id,actor,deal_id,round_id,context_digest,reason,state,created_at,updated_at)
    VALUES(?1,?2,?3,?4,?5,?6,?7,'attempted',?8,?8)`).bind(id,row.id,me,c?.deal||'',c?.round||'',digest,reason,now).run();
  try {
    const result=await processCalendlyInbox(env,row,c);
    await env.DB.prepare('UPDATE fundraising_calendar_decisions SET state=?1,error=?2,updated_at=?3 WHERE event_id=?4 AND context_digest=?5')
      .bind(result.event.state,result.event.error||'',Date.now(),row.id,digest).run();
    return result;
  }catch(e){
    await env.DB.prepare("UPDATE fundraising_calendar_decisions SET state='failed',error=?1,updated_at=?2 WHERE event_id=?3 AND context_digest=?4")
      .bind(clip(e.message,500),Date.now(),row.id,digest).run();
    throw e;
  }
}

// Fundraising tasks, meeting evidence and route lifecycle extend this CRM's
// authority. Manual evidence never acquires a provider-verified label.
async function requireFundraisingOps(env) {
  await requireFundraisingSafety(env);
  try {
    const meta = await env.DB.prepare("SELECT version FROM fundraising_ops_meta WHERE id=1").first();
    if (!meta || meta.version !== 1) throw new Error("missing ops migration");
  } catch (_) { throw safetyError(503, "Fundraising operations migration required."); }
}
async function fundraisingContext(env, body) {
  const round = String(body.round_id || await settingOr(env,"current_round_id","raise-2026-12"));
  const deal = String(body.deal_id || "");
  if (!(await env.DB.prepare("SELECT id FROM fundraising_rounds WHERE id=?1 AND state='active'").bind(round).first()))
    throw safetyError(400,"Select an active fundraising round.");
  if (!(await env.DB.prepare("SELECT id FROM deals WHERE id=?1").bind(deal).first()))
    throw safetyError(404,"Investor opportunity not found.");
  return {round,deal,tenant:safetyTenant(env)};
}
function fundraisingInstant(value, field, optional=false) {
  const n=Number(value || 0);
  if (!Number.isSafeInteger(n) || n<0 || n>253402300799999 || (!optional && !n)) throw safetyError(400,`${field} must be an epoch-millisecond instant.`);
  return n;
}
async function createFundraisingTask(env,body,me) {
  await requireFundraisingOps(env); await requireFundraisingOwner(env,me);
  const c=await fundraisingContext(env,body),title=clip(body.title,240).trim(),owner=String(body.owner||me);
  if (!title || !(await findUser(env,owner))) throw safetyError(400,"A title and existing task owner are required.");
  const due=fundraisingInstant(body.due_at,"due_at",true),key=clip(body.idempotency_key,160);
  if(!key)throw safetyError(400,"idempotency_key required.");
  const digest=await safetyDigest({round:c.round,deal:c.deal,title,owner,due}),id=crypto.randomUUID(),now=Date.now();
  await env.DB.batch([
    env.DB.prepare(`INSERT OR IGNORE INTO fundraising_tasks(id,tenant_id,round_id,deal_id,title,owner,due_at,created_at,updated_at,request_key,request_digest)
      VALUES(?1,?2,?3,?4,?5,?6,?7,?8,?8,?9,?10)`).bind(id,c.tenant,c.round,c.deal,title,owner,due,now,key,digest),
    env.DB.prepare(`INSERT OR IGNORE INTO fundraising_task_events(task_id,revision,actor,detail,created_at)
      SELECT id,1,?1,'created',?2 FROM fundraising_tasks WHERE id=?3`).bind(me,now,id),
  ]);
  const row=await env.DB.prepare("SELECT * FROM fundraising_tasks WHERE tenant_id=?1 AND request_key=?2").bind(c.tenant,key).first();
  if(row.request_digest!==digest)throw safetyError(409,"Request key already belongs to a different task.");
  return {task:row};
}
async function updateFundraisingTask(env,body,me) {
  await requireFundraisingOps(env);await requireFundraisingOwner(env,me);
  const row=await env.DB.prepare("SELECT * FROM fundraising_tasks WHERE id=?1 AND tenant_id=?2").bind(String(body.id||""),safetyTenant(env)).first();
  if(!row)throw safetyError(404,"Task not found.");
  const status=String(body.status||row.status),title=body.title===undefined?row.title:clip(body.title,240).trim();
  const owner=String(body.owner||row.owner),due=body.due_at===undefined?row.due_at:fundraisingInstant(body.due_at,"due_at",true);
  if(!['open','in_progress','done','cancelled'].includes(status)||!title||!(await findUser(env,owner)))throw safetyError(400,"Invalid task changes.");
  const revision=Number(body.expected_revision),now=Date.now();
  if(revision!==row.revision)throw safetyError(409,"Task changed. Reload before updating.");
  const event=JSON.stringify({status,title,owner,due_at:due});
  const result=await env.DB.batch([
    env.DB.prepare(`UPDATE fundraising_tasks SET title=?1,owner=?2,status=?3,due_at=?4,revision=revision+1,updated_at=?5
      WHERE id=?6 AND tenant_id=?7 AND revision=?8 RETURNING id`).bind(title,owner,status,due,now,row.id,safetyTenant(env),revision),
    env.DB.prepare(`INSERT OR IGNORE INTO fundraising_task_events(task_id,revision,actor,detail,created_at)
      SELECT id,revision,?1,?2,?3 FROM fundraising_tasks WHERE id=?4 AND revision=?5 AND updated_at=?3`)
      .bind(me,event,now,row.id,revision+1),
  ]);
  if(!result[0].results?.length)throw safetyError(409,"Task changed. Reload before updating.");
  return {task:await env.DB.prepare("SELECT * FROM fundraising_tasks WHERE id=?1").bind(row.id).first()};
}
async function recordFundraisingMeeting(env,body,me) {
  await requireFundraisingOps(env);await requireFundraisingOwner(env,me);
  const c=await fundraisingContext(env,body),title=clip(body.title,240).trim();
  const start=fundraisingInstant(body.start_at,"start_at"),end=fundraisingInstant(body.end_at,"end_at");
  if(!title||end<=start||end-start>864e5)throw safetyError(400,"A meeting title and valid duration up to 24 hours are required.");
  if(body.source && body.source!=="manual")throw safetyError(400,"Provider-verified events must arrive through their authenticated adapter.");
  const key=clip(body.idempotency_key,160),evidence=clip(body.evidence_url,1000);
  if(!key)throw safetyError(400,"idempotency_key required.");
  if(evidence&&!/^https:\/\//i.test(evidence))throw safetyError(400,"Evidence URL must use HTTPS.");
  const digest=await safetyDigest({round:c.round,deal:c.deal,title,start,end,evidence}),id=crypto.randomUUID(),now=Date.now();
  await env.DB.batch([
    env.DB.prepare(`INSERT OR IGNORE INTO fundraising_meetings(id,tenant_id,round_id,deal_id,title,start_at,end_at,status,source,source_ref,evidence_url,source_updated_at,created_at,request_key,request_digest)
      VALUES(?1,?2,?3,?4,?5,?6,?7,'scheduled','manual',?1,?8,?9,?9,?10,?11)`)
      .bind(id,c.tenant,c.round,c.deal,title,start,end,evidence,now,key,digest),
    env.DB.prepare(`INSERT OR IGNORE INTO fundraising_meeting_events(event_key,meeting_id,source,payload_digest,source_updated_at,received_at)
      SELECT ?1,id,'manual',request_digest,?2,?2 FROM fundraising_meetings WHERE id=?1`).bind(id,now),
  ]);
  const row=await env.DB.prepare("SELECT * FROM fundraising_meetings WHERE tenant_id=?1 AND request_key=?2").bind(c.tenant,key).first();
  if(row.request_digest!==digest)throw safetyError(409,"Request key already belongs to a different booking.");
  return {meeting:row};
}
async function cancelFundraisingMeeting(env,body,me) {
  await requireFundraisingOps(env);await requireFundraisingOwner(env,me);
  const row=await env.DB.prepare("SELECT * FROM fundraising_meetings WHERE id=?1 AND tenant_id=?2").bind(String(body.id||""),safetyTenant(env)).first();
  if(!row)throw safetyError(404,"Meeting not found.");
  if(row.source!=="manual")throw safetyError(409,"Provider bookings retain their provider's cancellation authority.");
  const revision=Number(body.expected_revision),now=Date.now();
  const result=await env.DB.batch([
    env.DB.prepare(`UPDATE fundraising_meetings SET status='cancelled',revision=revision+1,source_updated_at=?1
      WHERE id=?2 AND revision=?3 AND status='scheduled' RETURNING *`).bind(now,row.id,revision),
    env.DB.prepare(`INSERT INTO fundraising_meeting_events SELECT ?1,id,'manual',?2,?3,?3
      FROM fundraising_meetings WHERE id=?4 AND revision=?5 AND changes()=1`)
      .bind(crypto.randomUUID(),await safetyDigest({cancelled_by:me,revision:revision+1}),now,row.id,revision+1),
  ]);
  const changed=result[0].results?.[0];
  if(!changed)throw safetyError(409,"Meeting changed. Reload before cancelling.");
  return {meeting:changed};
}
async function releaseFundraisingRoute(env,body,me) {
  await requireFundraisingOps(env);await requireFundraisingOwner(env,me);
  const tenant=safetyTenant(env),round=String(body.round_id||""),firm=String(body.firm_id||""),revision=Number(body.expected_revision);
  const reason=clip(body.reason,500).trim(),now=Date.now();
  if(!round||!firm||!Number.isSafeInteger(revision)||!reason)throw safetyError(400,"Round, firm, expected revision and reason required.");
  await env.DB.batch([
    env.DB.prepare(`UPDATE fundraising_reservations SET state='released',revision=revision+1
      WHERE tenant_id=?1 AND round_id=?2 AND firm_id=?3 AND revision=?4 AND state IN('reserved','queued')
      AND NOT EXISTS(SELECT 1 FROM fundraising_intents i JOIN outbox o ON o.safety_intent_id=i.id
        WHERE i.tenant_id=?1 AND i.round_id=?2 AND i.firm_id=?3 AND i.generation=fundraising_reservations.generation
        AND (o.dispatch_state NOT IN('queued','leased','blocked','retryable_pre_accept_failure','failed_before_accept','cancelled','simulation_accepted')
          OR (o.transmission_started_at>0 AND o.dispatch_mode<>'simulation')))`)
      .bind(tenant,round,firm,revision),
    env.DB.prepare(`UPDATE outbox SET dispatch_state='cancelled',lease_token='',lease_expires_at=0,error='Owner released route before external transmission'
      WHERE safety_intent_id IN(SELECT i.id FROM fundraising_intents i JOIN fundraising_reservations r
        ON r.tenant_id=i.tenant_id AND r.round_id=i.round_id AND r.firm_id=i.firm_id AND r.generation=i.generation
        WHERE r.tenant_id=?1 AND r.round_id=?2 AND r.firm_id=?3 AND r.revision=?4 AND r.state='released')`)
      .bind(tenant,round,firm,revision+1),
    env.DB.prepare(`INSERT OR IGNORE INTO fundraising_route_events(tenant_id,round_id,firm_id,revision,actor,reason,created_at)
      SELECT tenant_id,round_id,firm_id,revision,?1,?2,?3 FROM fundraising_reservations
      WHERE tenant_id=?4 AND round_id=?5 AND firm_id=?6 AND revision=?7 AND state='released'`)
      .bind(me,reason,now,tenant,round,firm,revision+1),
  ]);
  const row=await env.DB.prepare("SELECT * FROM fundraising_reservations WHERE tenant_id=?1 AND round_id=?2 AND firm_id=?3").bind(tenant,round,firm).first();
  if(!row||row.state!=="released"||row.revision!==revision+1)throw safetyError(409,"Route changed or external delivery may have occurred; reconcile before releasing.");
  return {reservation:row};
}
function fundraisingCalendar(meetings) {
  const escaped=s=>String(s||"").replace(/\\/g,"\\\\").replace(/\r\n|\r|\n/g,"\\n").replace(/,/g,"\\,").replace(/;/g,"\\;");
  const stamp=n=>new Date(n).toISOString().replace(/[-:]/g,"").replace(/\.\d{3}/,"");
  const lines=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//ReRoute//Fundraising//EN','CALSCALE:GREGORIAN'];
  for(const m of meetings)lines.push('BEGIN:VEVENT',`UID:${escaped(m.id)}@reroute`,`DTSTAMP:${stamp(m.created_at)}`,
    `DTSTART:${stamp(m.start_at)}`,`DTEND:${stamp(m.end_at)}`,`SUMMARY:${escaped(m.title)}`,
    `DESCRIPTION:${escaped('Source: '+m.source+'; evidence: '+(m.evidence_url||'manually recorded'))}`,
    `STATUS:${m.status==='cancelled'?'CANCELLED':'CONFIRMED'}`,`SEQUENCE:${m.revision}`,'END:VEVENT');
  lines.push('END:VCALENDAR');
  // iCalendar folds at 75 octets; use UTF-8-aware folding for non-ASCII names.
  return lines.flatMap(line=>{const out=[];let part='',bytes=0;for(const char of line){const n=enc.encode(char).length;if(bytes+n>74){out.push(part);part=' ';bytes=1;}part+=char;bytes+=n;}out.push(part);return out;}).join('\r\n')+'\r\n';
}
async function routeFundraisingOps(request,env,path,method,me) {
  await requireFundraisingOps(env);await requireFundraisingOwner(env,me);
  if(method==='GET'&&['/api/fundraising/workspace','/api/fundraising/tasks','/api/fundraising/meetings','/api/fundraising/calendar.ics'].includes(path)) {
    const data=await fundraisingWorkspace(env,me);
    if(path.endsWith('calendar.ics'))return new Response(fundraisingCalendar(data.meetings),{headers:{'content-type':'text/calendar; charset=utf-8','content-disposition':'attachment; filename="ReRoute-fundraising.ics"','cache-control':NO_STORE}});
    if(path.endsWith('/tasks'))return json({tasks:data.tasks,limit:data.limits.tasks});
    if(path.endsWith('/meetings'))return json({meetings:data.meetings,limit:data.limits.meetings});
    return json(data);
  }
  if(!['POST','PATCH'].includes(method))return json({error:'Unsupported fundraising operation'},405);
  let body;try{body=await request.json();}catch(_){return json({error:'Invalid JSON'},400);}
  if(path==='/api/fundraising/booking-link'&&method==='POST')return json(await calendlyBookingLink(env,body,me));
  if(path==='/api/fundraising/calendly/reconcile'&&method==='POST')return json(await reconcileCalendly(env,body,me));
  if(path==='/api/fundraising/tasks'&&method==='POST')return json(await createFundraisingTask(env,body,me));
  if(path==='/api/fundraising/tasks'&&method==='PATCH')return json(await updateFundraisingTask(env,body,me));
  if(path==='/api/fundraising/meetings'&&method==='POST')return json(await recordFundraisingMeeting(env,body,me));
  if(path==='/api/fundraising/meetings'&&method==='PATCH')return json(await cancelFundraisingMeeting(env,body,me));
  if(path==='/api/fundraising/routes/release'&&method==='POST')return json(await releaseFundraisingRoute(env,body,me));
  return json({error:'Unsupported fundraising operation'},405);
}
async function fundraisingWorkspace(env,me) {
  await requireFundraisingOps(env);await requireFundraisingOwner(env,me);
  const tenant=safetyTenant(env);
  const [rounds,routes,tasks,meetings,dispatch,opportunities,webhooks,verified]=await Promise.all([
    env.DB.prepare("SELECT * FROM fundraising_rounds ORDER BY id").all(),
    env.DB.prepare("SELECT * FROM fundraising_reservations WHERE tenant_id=?1 ORDER BY created_at DESC LIMIT 500").bind(tenant).all(),
    env.DB.prepare("SELECT * FROM fundraising_tasks WHERE tenant_id=?1 ORDER BY CASE WHEN due_at=0 THEN 1 ELSE 0 END,due_at,id LIMIT 500").bind(tenant).all(),
    env.DB.prepare("SELECT * FROM fundraising_meetings WHERE tenant_id=?1 ORDER BY start_at DESC LIMIT 500").bind(tenant).all(),
    env.DB.prepare("SELECT id,deal_id,to_name,subject,dispatch_state,dispatch_mode,send_after,sent_at,replied_at,error FROM outbox WHERE safety_intent_id<>'' ORDER BY id DESC LIMIT 100").all(),
    env.DB.prepare("SELECT d.id,d.stage FROM deals d LEFT JOIN trash t ON t.id=d.id WHERE t.id IS NULL ORDER BY d.id LIMIT 1000").all(),
    env.DB.prepare("SELECT id,provider,event_type,source_ref,source_updated_at,received_at,processed_at,state,error FROM fundraising_webhook_inbox ORDER BY received_at DESC LIMIT 100").all(),
    env.DB.prepare("SELECT COUNT(*) AS n FROM fundraising_meeting_events WHERE source='calendly'").first(),
  ]);
  const vcs=await memoAsset('/data/vcs.json',async()=>
    (await env.ASSETS.fetch(new Request('https://assets.local/data/vcs.json'))).json()).catch(()=>[]);
  const names=new Map([...vcs,...await loadCustom(env)].map(v=>[v.id,v.firm]));
  return {rounds:rounds.results,reservations:routes.results,tasks:tasks.results,meetings:meetings.results,dispatch:dispatch.results,
    webhook_inbox:webhooks.results,actor:me,opportunities:opportunities.results.map(o=>({...o,firm:names.get(o.id)||o.id})),
    capabilities:{mode:fundraisingMode(env),booking_url:'https://calendly.com/sean-getreroute/30min',calendar_provider:env.CALENDLY_WEBHOOK_SIGNING_KEY?'calendly_passive_webhook':'unconfigured',calendar_export:true,calendar_sync:false,calendly:{signing_configured:!!env.CALENDLY_WEBHOOK_SIGNING_KEY,read_api_configured:!!env.CALENDLY_ACCESS_TOKEN,verified_events:verified.n,provider_meetings:meetings.results.filter(m=>m.source==='calendly'&&m.verified===1).length}},
    limits:{tasks:500,meetings:500,reservations:500,dispatch:100,opportunities:1000},observed_at:Date.now()};
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const p = url.pathname;
    const method = request.method;

    try {
      if(p==='/api/webhooks/calendly'&&method==='POST')return await receiveCalendlyWebhook(request,env);
      // ---- auth routes (open) ----
      if (p === "/api/login" && method === "POST") {
        let creds;
        try {
          creds = await request.json();
        } catch (_) {
          return json({ error: "invalid json" }, 400);
        }
        const user = await findUser(env, creds.username);
        // Hash even when the user doesn't exist, so response time doesn't leak
        // which usernames are real.
        const candidate = await hashPassword(user ? user.salt : "absent", String(creds.password || ""));
        if (!user || !timingSafeEqual(candidate, user.pw_hash)) {
          return json({ error: "Wrong username or password." }, 401);
        }
        await env.DB.prepare("UPDATE users SET last_seen = ?1 WHERE username = ?2").bind(Date.now(), user.username).run();
        const token = await makeSession(env, user.username);
        return new Response(JSON.stringify({ ok: true, user: { username: user.username, display: user.display } }), {
          headers: {
            "content-type": JSON_TYPE,
            "cache-control": NO_STORE,
            "set-cookie": sessionCookie(token, SESSION_DAYS * 86400),
          },
        });
      }

      if (p === "/api/logout") {
        return new Response(JSON.stringify({ ok: true }), {
          headers: { "content-type": JSON_TYPE, "cache-control": NO_STORE, "set-cookie": sessionCookie("", 0) },
        });
      }

      if (p === "/login" || p === "/login.html") {
        return asset(env, request, "/login.html");
      }

      // The desk has a separate server-only credential and may use only these
      // operations. It cannot approve or send investor email through this proxy.
      if(p.startsWith('/api/internal/fundraising/')) {
        const token=request.headers.get('authorization')||'';
        if(!env.FUNDRAISING_DESK_TOKEN||!timingSafeEqual(token,'Bearer '+env.FUNDRAISING_DESK_TOKEN))return json({error:'Invalid desk credential'},401);
        const actor=request.headers.get('x-reroute-actor')||'';
        await requireFundraisingOwner(env,actor);
        return await routeFundraisingOps(request,env,p.replace('/api/internal/','/api/'),method,actor);
      }
      // ---- machine API (bearer token, no session) ----
      if (p.startsWith("/api/sync/")) {
        if (!(await syncAuth(env, request))) return json({ error: "bad or missing bearer token" }, 401);

        // Everything, for backups and for jobs that need to reason over state.
        if (p === "/api/sync/state" && method === "GET") {
          const secrets = url.searchParams.get("secrets") === "1";
          const crm = await loadCrm(env);
          const custom = await loadCustom(env);
          const [portalRows, claimRows, eventRows] = await env.DB.batch([
            env.DB.prepare(
              `SELECT token, pin, email, name, display, org, intro, created_by, created_at,
                      expires_at, revoked, views, last_seen FROM portals ORDER BY created_at DESC`
            ),
            env.DB.prepare("SELECT token, deal_id, status, note, ts, accepted FROM portal_claims ORDER BY ts DESC"),
            env.DB.prepare("SELECT token, deal_id, kind, detail, ts FROM portal_events ORDER BY seq DESC LIMIT 5000"),
          ]);
          // PINs are live credentials, so a routine nightly backup does not get
          // them unless it explicitly asks.
          const portals = portalRows.results.map((r) => (secrets ? r : { ...r, pin: undefined }));
          return json({
            now: Date.now(),
            deals: crm.deals,
            log: crm.log,
            trash: crm.trash,
            custom_investors: custom,
            portals,
            claims: claimRows.results,
            events: eventRows.results,
          });
        }

        if (p === "/api/sync/assign" && method === "POST") {
          let body;
          try {
            body = await request.json();
          } catch (_) {
            return json({ error: "invalid json" }, 400);
          }
          const out = await syncAssign(env, body);
          return json(out, out.error ? 400 : 200);
        }

        if (p === "/api/sync/portal" && method === "POST") {
          let body;
          try {
            body = await request.json();
          } catch (_) {
            return json({ error: "invalid json" }, 400);
          }
          const name = String(body.name || "").trim();
          if (!name) return json({ error: "name required" }, 400);
          const { results } = await env.DB.prepare("SELECT token, pin, name FROM portals WHERE revoked = 0").all();
          const hit = results.find((r) => normName(r.name) === normName(name));
          if (hit) return json({ ok: true, token: hit.token, pin: hit.pin, url: portalURL(request, hit.token), existing: true });
          const token = newToken();
          const pin = newPin();
          const days = Number(body.days) || 0;
          await env.DB.prepare(
            `INSERT INTO portals (token, pin, email, name, display, org, intro, created_by, created_at, expires_at)
             VALUES (?1,?2,?3,?4,?5,?6,?7,'sync',?8,?9)`
          ).bind(
            token,
            pin,
            clip(body.email, 200).trim().toLowerCase(),
            name,
            String(body.display || name).trim(),
            String(body.org || "").trim(),
            clip(body.intro, 600),
            Date.now(),
            days > 0 ? Date.now() + days * 864e5 : 0
          ).run();
          return json({ ok: true, token, pin, url: portalURL(request, token) });
        }

        if (p === "/api/sync/outbox/claim" && method === "POST") return json(await claimFundraisingOutbox(env));
        if (p === "/api/sync/outbox/attempt" && method === "POST") return json(await attemptFundraisingOutbox(env, request, await request.json()));
        if (p === "/api/sync/outbox" && method === "POST") {
          const report = await request.json();
          if (!report.lease_token || !report.outcome) return json({error:"Unfenced dispatch acknowledgements disabled; use claim/attempt/outcome."},409);
          return json(await acknowledgeFundraisingOutbox(env, report));
        }
        // Outbox: the CRM queues messages, a job on the box sends them through
        // Zoho and reports back. Keeps SMTP out of the Worker, and a send that
        // fails stays queued rather than vanishing.
        if (p === "/api/sync/outbox" && method === "GET") {
          return json({ pending: [], mode: "simulation", blocked: "Legacy unleased drain disabled; use POST /api/sync/outbox/claim." });
        }

        // One slice of one attachment. The mailer asks for these in order and
        // writes them straight onto the SMTP socket, so neither side ever holds
        // a whole file: the slices are base64 of raw offsets that are multiples
        // of three, which makes concatenating them the encoding of the file.
        if (p === "/api/sync/file" && method === "GET") {
          const id = Number(url.searchParams.get("id")) || 0;
          const seq = Number(url.searchParams.get("seq")) || 0;
          const file = await env.DB.prepare("SELECT id, name, mime, size, chunks FROM files WHERE id = ?1 AND complete = 1")
            .bind(id)
            .first();
          if (!file) return json({ error: "no such file" }, 404);
          const row = await env.DB.prepare("SELECT data FROM file_chunks WHERE file_id = ?1 AND seq = ?2")
            .bind(id, seq)
            .first();
          if (!row) return json({ error: `slice ${seq} of ${file.chunks} is missing` }, 404);
          return json({ id: file.id, name: file.name, mime: file.mime, size: file.size, chunks: file.chunks, seq, data: row.data });
        }


        if (p === "/api/sync/email" && method === "POST") {
          let body;
          try {
            body = await request.json();
          } catch (_) {
            return json({ error: "invalid json" }, 400);
          }
          const who = String(body.name || "").trim();
          const { results } = await env.DB.prepare(
            "SELECT token, pin, email, name, display, org FROM portals WHERE revoked = 0"
          ).all();
          const portal = body.token
            ? results.find((r) => r.token === body.token)
            : results.find((r) => normName(r.name) === normName(who));
          if (!portal) return json({ error: "no live link for that person" }, 404);
          const to = oneAddr(clip(body.to || portal.email, 200));
          if (!EMAIL_RE.test(to)) return json({ error: "needs a valid email address" }, 400);
          const cc = parseAddrs(body.cc);
          const bcc = parseAddrs(body.bcc);
          if (cc.bad.length || bcc.bad.length)
            return json({ error: `not a valid address: ${[...cc.bad, ...bcc.bad].slice(0, 3).join(", ")}` }, 400);
          const when = parseSendAfter(body.send_after);
          if (when.error) return json({ error: when.error }, 400);
          const files = await filesFor(env, body.attachments);
          if (files.error) return json({ error: files.error }, 400);
          const queued = await queueAsk(env, request, portal, to, "sync", {
            cc: cc.list,
            bcc: bcc.list,
            sendAfter: when.at,
            files,
          });
          if (queued.error) return json({ error: queued.error }, 400);
          if (body.preview)
            return json({ preview: true, to, subject: queued.subject, body: queued.body, cc: cc.list, bcc: bcc.list });
          await insertAsk(env, queued, "sync");
          return json({
            ok: true,
            queued: true,
            to,
            subject: queued.subject,
            firms: queued.firms.length,
            cc: cc.list,
            bcc: bcc.list,
            send_after: when.at,
            attachments: files.list,
          });
        }

        // Reply tracking. The box reads the mailbox over IMAP and tells the CRM
        // which of its own Message-IDs have been answered; the CRM never sees
        // the mail itself, only that a thread came back to life.
        if (p === "/api/sync/replies" && method === "GET") {
          const { results } = await env.DB.prepare(
            `SELECT id, message_id, to_email, to_name, subject, sent_at
             FROM outbox
             WHERE sent_at > 0 AND replied_at = 0 AND message_id != '' AND sent_at > ?1
             ORDER BY sent_at DESC LIMIT 200`
          ).bind(Date.now() - 60 * 864e5).all();
          return json({ watching: results, now: Date.now() });
        }

        if (p === "/api/sync/replies" && method === "POST") {
          let body;
          try {
            body = await request.json();
          } catch (_) {
            return json({ error: "invalid json" }, 400);
          }
          const hits = Array.isArray(body.replies) ? body.replies.slice(0, 200) : [];
          let marked = 0;
          for (const h of hits) {
            const mid = clip(h && h.message_id, 300);
            if (!mid) continue;
            const row = await env.DB.prepare(
              "SELECT id, intro_id, replied_at FROM outbox WHERE message_id = ?1"
            ).bind(mid).first();
            if (!row || row.replied_at) continue;
            const at = Number(h.at) || Date.now();
            await env.DB.prepare("UPDATE outbox SET replied_at = ?1, reply_from = ?2 WHERE id = ?3")
              .bind(at, oneAddr(clip(h.from, 200)), row.id)
              .run();
            marked++;
            if (row.intro_id) {
              const intro = await env.DB.prepare("SELECT deal_id, connector FROM intros WHERE id = ?1").bind(row.intro_id).first();
              if (intro)
                await setIntroState(env, {
                  dealId: intro.deal_id,
                  connector: intro.connector,
                  state: "replied",
                  actor: "mailbox",
                });
            }
          }
          return json({ ok: true, marked });
        }

        // Tidy the connection names in place.
        //
        // Names are typed by hand, so they collect trailing spaces, double
        // spaces and a missing space before the firm. personKey already matches
        // through all of it, so nothing is broken — but the raw value is what
        // reaches prompts, exports and every screen that prints a name.
        //
        // Deliberately narrow: this route rewrites names and nothing else. The
        // alternative, a general "write the whole CRM" bearer endpoint, is one
        // bad payload away from flattening the pipeline.
        if (p === "/api/sync/names" && method === "POST") {
          let body;
          try {
            body = await request.json();
          } catch (_) {
            body = {};
          }
          const mg = await loadMerges(env);
          const { results } = await env.DB.prepare("SELECT id, data FROM deals").all();
          const changes = [];
          const stmts = [];
          const now = Date.now();
          for (const r of results) {
            let extra = {};
            try {
              extra = JSON.parse(r.data) || {};
            } catch (_) {
              continue;
            }
            const conns = Array.isArray(extra.connections) ? extra.connections : null;
            if (!conns) continue;
            const seen = new Map();
            let touched = false;
            for (const c of conns) {
              if (!c || !c.name) continue;
              const to = canonicalName(c.name, mg);
              if (to !== c.name) {
                changes.push({ id: r.id, from: c.name, to });
                touched = true;
              }
              // Tidying can collide two entries on one deal. Keep the one
              // carrying more, rather than listing the same person twice.
              const key = personKey(to);
              const prev = seen.get(key);
              const worth = (x) => (x.status ? 2 : 0) + (x.note ? 1 : 0) + (x.relation ? 1 : 0);
              if (prev) {
                touched = true;
                if (worth(c) > worth(prev)) seen.set(key, { ...c, name: to });
              } else seen.set(key, { ...c, name: to });
            }
            if (!touched) continue;
            extra.connections = [...seen.values()];
            stmts.push(
              env.DB.prepare("UPDATE deals SET data = ?1, ts = ?2, updated_by = 'tidy', updated_at = ?2 WHERE id = ?3")
                .bind(JSON.stringify(extra), now, r.id)
            );
          }
          if (body.apply && stmts.length) {
            for (let i = 0; i < stmts.length; i += 20) await env.DB.batch(stmts.slice(i, i + 20));
          }
          return json({ ok: true, applied: !!body.apply, deals: stmts.length, changes });
        }

        // What this deployment actually has. Added because "the draft doesn't
        // work" has at least five causes that look identical from the browser:
        // no credentials bound, dead credentials, a model the account cannot call,
        // the monthly budget already spent, or a stale page still holding
        // keyPresent:false from before the secrets were set.
        if (p === "/api/sync/health" && method === "GET") {
          const cap = Number(env.BEDROCK_MONTHLY_USD_CAP || 100);
          const spent = await spentThisMonth(env);
          const out = {
            deployment: {
              model: modelId(env),
              region: env.AWS_REGION || "us-east-1",
              raise: RAISE,
            },
            // Month-to-date against the cap, so the same page that answers "is
            // the key bound" also answers "have we hit the ceiling" — the other
            // reason drafting stops working with no visible cause.
            spend: { month: spendMonth(), usd: Number(spent.toFixed(4)), cap, blocked: spent >= cap },
            bindings: {
              AWS_ACCESS_KEY_ID: !!env.AWS_ACCESS_KEY_ID,
              AWS_SECRET_ACCESS_KEY: !!env.AWS_SECRET_ACCESS_KEY,
              SESSION_SECRET: !!env.SESSION_SECRET,
              SYNC_TOKEN: !!env.SYNC_TOKEN,
              DB: !!env.DB,
              ASSETS: !!env.ASSETS,
            },
            assets: {},
          };
          // The grounding files have to be readable, or every draft is written
          // from the fallback one-liner without saying so.
          for (const f of ["/data/deck.md", "/data/company.md", "/data/intro_playbook.md"]) {
            const t = await assetText(env, request, f, "");
            out.assets[f] = t ? t.length : 0;
          }
          if (url.searchParams.get("model") === "1") {
            try {
              const t0 = Date.now();
              // The cap is deliberately generous for a one-word answer. On this model
              // thinking is ON unless disabled, and max_tokens bounds thinking AND the
              // answer together (see callModel) — so a tight cap doesn't measure the
              // key, it measures the ceiling. At 64 the reasoning could consume the whole
              // budget and return empty text, making a healthy key read as a dead one from
              // the exact endpoint you'd check to rule that out.
              const text = await callModel(env, { system: "Reply with the single word: ok", user: "ok", maxTokens: 1024, effort: "low", route: "health" });
              const said = String(text).trim();
              // Empty text is a failure, not a pass. The call can return 200 with nothing
              // usable (truncation, a stop the caller didn't branch on), and reporting
              // ok:true with said:"" is the false green this probe exists to prevent.
              out.model = said
                ? { ok: true, ms: Date.now() - t0, said: said.slice(0, 40) }
                : { ok: false, ms: Date.now() - t0, error: "model returned empty text" };
            } catch (e) {
              out.model = { ok: false, error: String(e.message || e).slice(0, 300) };
            }
          }
          return json(out);
        }

        if (p === "/api/sync/log" && method === "POST") {
          let body;
          try {
            body = await request.json();
          } catch (_) {
            return json({ error: "invalid json" }, 400);
          }
          await env.DB.prepare("INSERT OR IGNORE INTO log (id, firm, type, detail, ts, actor) VALUES (?1,?2,?3,?4,?5,?6)")
            .bind(String(body.id || ""), clip(body.firm, 120), clip(body.type, 40) || "note", clip(body.detail, 300), Date.now(), clip(body.actor, 40) || "sync")
            .run();
          return json({ ok: true });
        }

        return json({ error: "unknown sync route" }, 404);
      }

      // ---- connector portal (open: the token in the URL is the credential) ----
      if (p === "/p" || p.startsWith("/p/")) {
        return asset(env, request, "/portal.html");
      }

      if (p === "/api/p/unlock" && method === "POST") {
        let body;
        try {
          body = await request.json();
        } catch (_) {
          return json({ error: "invalid json" }, 400);
        }
        const portal = await getPortal(env, body.t);
        if (!portal) return json({ error: "This link is no longer active." }, 404);
        const now = Date.now();
        if (portal.pin_locked && portal.pin_locked > now) {
          return json({ error: "Too many tries. Try again in a few minutes." }, 429);
        }
        const given = String(body.pin || "").replace(/\D/g, "");
        if (!portal.pin || !timingSafeEqual(given.padEnd(portal.pin.length, " ").slice(0, portal.pin.length), portal.pin)) {
          // Six digits is a small space, so wrong tries cost something: five
          // strikes buys a ten-minute lockout on this link.
          const fails = (portal.pin_fails || 0) + 1;
          await env.DB.prepare("UPDATE portals SET pin_fails = ?1, pin_locked = ?2 WHERE token = ?3")
            .bind(fails, fails >= 5 ? now + 6e5 : 0, portal.token).run();
          return json({ error: "That PIN doesn't match." }, 401);
        }
        await env.DB.prepare("UPDATE portals SET pin_fails = 0, pin_locked = 0 WHERE token = ?1").bind(portal.token).run();
        return new Response(JSON.stringify({ ok: true }), {
          headers: {
            "content-type": JSON_TYPE,
            "cache-control": NO_STORE,
            "set-cookie": `${portalCookieName(portal.token)}=${await portalTicket(env, portal)}; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=${90 * 86400}`,
          },
        });
      }

      if (p === "/api/p/data" && method === "GET") {
        const portal = await getPortal(env, url.searchParams.get("t"));
        if (!portal) return json({ error: "This link is no longer active." }, 404);
        if (!(await portalUnlocked(env, request, portal))) return json({ locked: true }, 200);
        const payload = await portalPayload(env, request, portal);
        // Fire-and-forget would be nicer, but D1 writes need the request alive.
        await env.DB.prepare("UPDATE portals SET views = views + 1, last_seen = ?1 WHERE token = ?2")
          .bind(Date.now(), portal.token).run();
        return json(payload);
      }

      // Rows are saved in one shot: the guest edits a table and presses Update,
      // so a per-cell round trip would be both chattier and less honest about
      // when their work is actually safe.
      if (p === "/api/p/claims" && method === "POST") {
        let body;
        try {
          body = await request.json();
        } catch (_) {
          return json({ error: "invalid json" }, 400);
        }
        const portal = await getPortal(env, body.t);
        if (!portal) return json({ error: "This link is no longer active." }, 404);
        if (!(await portalUnlocked(env, request, portal))) return json({ error: "locked" }, 401);
        const rows = Array.isArray(body.rows) ? body.rows.slice(0, 100) : [];
        if (!rows.length) return json({ error: "nothing to save" }, 400);
        // Firm names are resolved here rather than trusted from the payload, so
        // nothing a link holder types can land in Sean's activity log dressed up
        // as a firm.
        const custom = await loadCustom(env);
        const base = await assetJSON(env, request, "/data/vcs.json", []);
        const all = [...custom, ...base];
        const mg = await loadMerges(env);
        const board = await portalBoardIds(env, portal, mg);
        const now = Date.now();
        // On an umbrella board the answer comes from whichever member is at the
        // keyboard, and it has to be recorded as theirs: "1517 said yes" is not
        // something Sean can act on, "Zak said yes" is.
        const members = portal.umbrella ? await umbrellaMembers(env, portal.umbrella, mg) : [];
        const claimed = clip(body.by, 120).trim();
        const member = members.find((m) => personKey(m.name) === personKey(claimed));
        const who = portal.umbrella
          ? (member && member.name) || (claimed ? claimed : portal.display || portal.name)
          : portal.display || portal.name;
        const stmts = [];
        const saved = [];
        const acceptedRows = [];
        for (const r of rows) {
          const id = String((r && r.id) || "");
          if (!board.has(id)) continue; // not assigned to them
          const inv = all.find((v) => v.id === id);
          if (!inv) continue;
          const status = CLAIM_STATUS.has(r.status) ? r.status : "idea";
          const note = clip(r.note, 2000);
          stmts.push(
            env.DB.prepare(
              `INSERT INTO portal_claims (token, deal_id, status, note, ts, accepted, by_name)
               VALUES (?1, ?2, ?3, ?4, ?5, 0, ?6)
               ON CONFLICT(token, deal_id) DO UPDATE SET
                 status = excluded.status, note = excluded.note, ts = excluded.ts, by_name = excluded.by_name,
                 -- a changed answer needs Sean's eyes again
                 accepted = CASE WHEN portal_claims.status = excluded.status THEN portal_claims.accepted ELSE 0 END`
            ).bind(portal.token, id, status, note, now, who),
            env.DB.prepare("INSERT INTO portal_events (token, deal_id, kind, detail, ts) VALUES (?1,?2,?3,?4,?5)")
              .bind(portal.token, id, status, note, now),
            env.DB.prepare("INSERT OR IGNORE INTO log (id, firm, type, detail, ts, actor) VALUES (?1,?2,?3,?4,?5,?6)")
              .bind(id, inv.firm || id, "portal_" + status, note ? clip(note, 180) : "", now, who)
          );
          saved.push(id);
          acceptedRows.push({ id, status, note });
        }
        if (!stmts.length) return json({ error: "those firms are not on your list" }, 404);
        await env.DB.batch(stmts);
        const routed = await routeAfterAnswers(env, portal, acceptedRows, all, now, who);
        // Their answer is Sean's data arriving, so it lands on the intro record
        // and on the deal here rather than waiting behind a button he has to
        // remember to press. This is the step whose absence left 28 offers
        // sitting unfolded while every one of those firms read "submitted".
        await absorbAnswers(env, portal, acceptedRows, all, now, who, mg);
        return json({ ok: true, ts: now, saved, routed });
      }

      // ---- everything below requires a session ----
      const me = await readSession(env, request);
      if (!me) {
        if (p.startsWith("/api/")) return json({ error: "not signed in" }, 401);
        const to = new URL(request.url);
        to.pathname = "/login";
        to.search = p === "/" ? "" : `?next=${encodeURIComponent(p)}`;
        // Built by hand rather than Response.redirect() so the no-store header
        // sticks — a cached redirect would bounce signed-in users to /login.
        return new Response(null, {
          status: 302,
          headers: { location: to.toString(), "cache-control": NO_STORE },
        });
      }

      if (p === "/api/me" && method === "GET") {
        const u = await findUser(env, me);
        return json({ username: me, display: u ? u.display : me });
      }

      if (p === "/api/intro/review" && method === "POST") return json(await reviewFundraising(env, request, await request.json(), me));
      if (p === "/api/intro/approve" && method === "POST") return json(await approveFundraising(env, request, await request.json(), me));
      if(p.startsWith('/api/fundraising/'))return await routeFundraisingOps(request,env,p,method,me);
      // ---- API ----
      if (p === "/api/data" && method === "GET") {
        const custom = await loadCustom(env);
        const base = await assetJSON(env, request, "/data/vcs.json", []);
        const competitors = await assetJSON(env, request, "/data/competitors.json", []);
        return json({ vcs: [...custom, ...base], competitors, keyPresent: !!env.AWS_ACCESS_KEY_ID });
      }

      if (p === "/api/investor" && method === "POST") {
        let inv;
        try {
          inv = await request.json();
        } catch (_) {
          return json({ error: "invalid json" }, 400);
        }
        if (!inv || !inv.firm || !String(inv.firm).trim()) return json({ error: "firm/name required" }, 400);
        const rec = normalizeInvestor(inv);
        await env.DB.prepare(
          `INSERT INTO custom_investors (id, data, updated_by, updated_at) VALUES (?1, ?2, ?3, ?4)
           ON CONFLICT(id) DO UPDATE SET data=excluded.data, updated_by=excluded.updated_by, updated_at=excluded.updated_at`
        ).bind(rec.id, JSON.stringify(rec), me, Date.now()).run();
        return json({ ok: true, investor: rec });
      }

      if (p === "/api/investor" && method === "DELETE") {
        const id = url.searchParams.get("id");
        await env.DB.prepare("DELETE FROM custom_investors WHERE id = ?1").bind(id).run();
        return json({ ok: true });
      }

      if (p === "/api/crm" && method === "GET") {
        const crm = await loadCrm(env);
        // Clients echo `_base` back on save so we can tell a real deletion from
        // "this client simply hadn't seen that deal yet".
        return json({ ...crm, _base: Date.now() });
      }

      /* "Firm on the brief": firm, none (an angel), or back to the rule. Stored on the deal so a link
         minted later uses it, and pushed to the brief now if the link already exists. Same link. */
      /* One-off: intros drafted before briefs existed get their link and the brief line, so Sean sees
         it when he reviews them. ?dry=1 lists what would change and writes nothing (it does not mint). */
      if (p === "/api/brief/backfill" && method === "POST") {
        const dry = url.searchParams.get("dry") === "1";
        const { results } = await env.DB.prepare(
          "SELECT deal_id, connector_key, connector, body, body_html FROM intros WHERE state = 'drafted'").all();
        const done = [];
        for (const r of results) {
          const brief = dry ? "(link)" : await ensureBrief(env, r.deal_id).catch(() => "");
          if (!brief) { done.push({ deal: r.deal_id, connector: r.connector, result: "no link (mint failed)" }); continue; }
          if (!dry && (r.body || "").includes(brief)) { done.push({ deal: r.deal_id, connector: r.connector, result: "already in draft" }); continue; }
          if (!dry) {
            const body = tidyBody(`${r.body || ""}\n\n${briefLine(brief)}`);
            const html = r.body_html ? `${r.body_html}<p>A short brief I put together for them: <a href="${brief}">${brief}</a></p>` : "";
            await env.DB.prepare("UPDATE intros SET body = ?1, body_html = ?2 WHERE deal_id = ?3 AND connector_key = ?4")
              .bind(body, html, r.deal_id, r.connector_key).run();
          }
          done.push({ deal: r.deal_id, connector: r.connector, result: dry ? "would add link" : "added " + brief });
        }
        return json({ dry, drafted: results.length, done });
      }

      if (p === "/api/brief/firm" && method === "POST") {
        let b;
        try { b = await request.json(); } catch (_) { return json({ error: "invalid json" }, 400); }
        const dealId = String(b.deal_id || ""), mode = ["firm", "none"].includes(b.mode) ? b.mode : null;
        if (!dealId) return json({ error: "deal_id required" }, 400);
        await env.DB.prepare("UPDATE deals SET data = json_set(data, '$.brief_firm', ?1) WHERE id = ?2").bind(mode, dealId).run();
        const inv = await vcById(env, dealId);
        const label = briefLabel(inv, mode);
        const row = await env.DB.prepare("SELECT json_extract(data, '$.brief_url') url FROM deals WHERE id = ?1").bind(dealId).first();
        if (row && row.url && env.BRIEF_URL && env.BRIEF_MINT_KEY) {
          const r = await fetch(env.BRIEF_URL.replace(/\/$/, "") + "/api/invite", {
            method: "POST",
            headers: { "content-type": "application/json", "x-mint-key": env.BRIEF_MINT_KEY },
            body: JSON.stringify({ deal: dealId, label, update_only: true }),
          });
          if (!r.ok) return json({ error: "the brief did not take the change (" + r.status + ")" }, 502);
        }
        return json({ ok: true, label, live: !!(row && row.url) });
      }

      if (p === "/api/crm" && method === "POST") {
        let parsed;
        try {
          parsed = await request.json();
        } catch (_) {
          return json({ error: "invalid json" }, 400);
        }
        await saveCrm(env, parsed, me);
        await syncBriefBooked(env, parsed.deals).catch((e) => console.log("brief booked sync failed:", String(e)));
        return json({ ok: true, _base: Date.now() });
      }

      /* Clean up a draft that humanCheck flagged. Deliberately NOT part of generation:
         most drafts come back clean, and paying for a rewrite on all 904 to fix the quarter that
         need it is the expensive way round. On the real ledger this is $0.0031 a call against
         $0.0153 on the default model, so the whole flagged set costs well under a dollar.

         It rewrites, it does not re-argue. The model is told to change wording only, because a
         cleanup pass that is free to restructure will quietly drop a fact and nobody will notice
         until an investor asks about a number that is no longer there. */
      if (p === "/api/humanize" && method === "POST") {
        let body;
        try { body = await request.json(); } catch (_) { return json({ error: "invalid json" }, 400); }
        const text = String(body.text || "").trim();
        if (!text) return json({ error: "nothing to clean" }, 400);
        // The standalone button. Loads the sample too: a cleanup that neutralises
        // the voice is the failure this whole change is about, and it does not
        // stop being one because Sean pressed the button himself.
        const hv = await houseVoice(env, request);
        const r = await humanizePass(env, text, hv.sampleRaw, hv.humanizer);
        if (r.failed) return json({ error: "the cleanup pass could not run" }, 502);
        if (!r.changed && !r.flags.length) return json({ ...r, note: "already clean" });
        return json(r);
      }

      if (p === "/api/intro" && method === "POST") {
        let parsed;
        try {
          parsed = await request.json();
        } catch (_) {
          return json({ error: "invalid json" }, 400);
        }
        // A warm intro request is not draftable from here and never was: this
        // route is handed a firm and a partner, and the person who would forward
        // the email is not among them. Refused rather than quietly answered with
        // a cold email, because a client still asking for "warm" is asking for
        // the draft that used to be wrong.
        if (String(parsed.type || "") === "warm")
          return json({ error: "a warm intro request is written in the intro composer, which knows who is forwarding it" }, 400);
        const voice = await houseVoice(env, request);
        // The record, not just the four fields the client sends. This email now
        // carries a line about what they have actually backed, and that lives on
        // relevant_portfolio, which never crossed the wire. Looked up server-side
        // rather than trusted from the payload, the same way the forward route
        // does it. A miss is not fatal: buildColdPrompts falls back to the fields
        // on the request.
        let coldInv = null;
        if (parsed.id) {
          const custom = await loadCustom(env);
          const base = await assetJSON(env, request, "/data/vcs.json", []);
          coldInv = [...custom, ...base].find((v) => v.id === parsed.id) || null;
        }
        const { system, user } = buildColdPrompts(parsed, voice, coldInv);
        try {
          const text = await callModel(env, { system, user, route: "intro" });
          // Deterministic check first, then a cleanup pass only if it found
          // something. A clean draft never reaches the second model.
          const r = await humanizePass(env, tidyBody(plainDashes(text)), voice.sampleRaw, voice.humanizer);
          return json({ text: tidyBody(r.text), flags: r.flags, humanized: r.changed });
        } catch (e) {
          const msg = modelError(e);
          return json({ error: msg }, 502);
        }
      }

      // ---- portal admin (Sean's side) ----
      if (p === "/api/portals" && method === "GET") {
        const [portals, claims] = await env.DB.batch([
          env.DB.prepare(
            `SELECT token, pin, email, name, display, org, intro, umbrella, created_by, created_at, expires_at, revoked, views, last_seen
             FROM portals ORDER BY created_at DESC`
          ),
          env.DB.prepare(
            `SELECT c.token, c.deal_id, c.status, c.note, c.ts, c.accepted, c.by_name, p.name, p.display, p.umbrella
             FROM portal_claims c JOIN portals p ON p.token = c.token ORDER BY c.ts DESC`
          ),
        ]);
        return json({ portals: portals.results, claims: claims.results });
      }

      if (p === "/api/portals" && method === "POST") {
        let body;
        try {
          body = await request.json();
        } catch (_) {
          return json({ error: "invalid json" }, 400);
        }
        // An umbrella link belongs to a firm, not a person: its name IS the firm.
        const umbrella = String(body.umbrella || "").trim();
        const name = String(body.name || umbrella).trim();
        if (!name) return json({ error: "name required" }, 400);
        const mg = await loadMerges(env);
        // Reuse the live link rather than minting a second that leaves the first
        // circulating with no one watching it. For an umbrella that means the
        // firm's board; for a person, theirs, or the firm board already covering
        // them.
        if (!body.force) {
          const { results } = await env.DB.prepare("SELECT token, pin, name, umbrella FROM portals WHERE revoked = 0").all();
          const hit = umbrella
            ? results.find((r) => r.umbrella && orgKey(r.umbrella) === orgKey(umbrella))
            : results.find((r) => (!r.umbrella && mergedKey(r.name, mg) === mergedKey(name, mg)) ||
                                  (r.umbrella && umbrellaFor(name, mg) && orgKey(r.umbrella) === umbrellaFor(name, mg)));
          if (hit) return json({ ok: true, token: hit.token, pin: hit.pin, existing: true, umbrella: hit.umbrella || "" });
        }
        const token = newToken();
        const pin = newPin();
        const days = Number(body.days) || 0;
        await env.DB.prepare(
          `INSERT INTO portals (token, pin, email, name, display, org, intro, umbrella, created_by, created_at, expires_at)
           VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?9,?10,?11)`
        ).bind(
          token,
          pin,
          clip(body.email, 200).trim().toLowerCase(),
          name,
          String(body.display || name).trim(),
          String(body.org || umbrella).trim(),
          clip(body.intro, 600),
          umbrella,
          me,
          Date.now(),
          days > 0 ? Date.now() + days * 864e5 : 0
        ).run();
        const members = umbrella ? await umbrellaMembers(env, umbrella, mg) : [];
        return json({ ok: true, token, pin, umbrella, members });
      }

      if (p === "/api/portals" && method === "PATCH") {
        let body;
        try {
          body = await request.json();
        } catch (_) {
          return json({ error: "invalid json" }, 400);
        }
        const token = String(body.token || "");
        if (!token) return json({ error: "token required" }, 400);
        if (typeof body.revoked === "boolean") {
          await env.DB.prepare("UPDATE portals SET revoked = ?1 WHERE token = ?2").bind(body.revoked ? 1 : 0, token).run();
        }
        if (typeof body.email === "string") {
          await env.DB.prepare("UPDATE portals SET email = ?1 WHERE token = ?2")
            .bind(clip(body.email, 200).trim().toLowerCase(), token).run();
        }
        if (typeof body.intro === "string") {
          await env.DB.prepare("UPDATE portals SET intro = ?1 WHERE token = ?2").bind(clip(body.intro, 600), token).run();
        }
        if (body.newPin) {
          const pin = newPin();
          // Clearing the lockout too: a reset is the way out of a locked link.
          await env.DB.prepare("UPDATE portals SET pin = ?1, pin_fails = 0, pin_locked = 0 WHERE token = ?2").bind(pin, token).run();
          return json({ ok: true, pin });
        }
        if (body.accept && body.deal_id) {
          await env.DB.prepare("UPDATE portal_claims SET accepted = 1 WHERE token = ?1 AND deal_id = ?2")
            .bind(token, String(body.deal_id)).run();
        }
        return json({ ok: true });
      }

      // Queue the intro ask to a connector, from the button in the CRM.
      if (p === "/api/portals/email" && method === "POST") {
        let body;
        try {
          body = await request.json();
        } catch (_) {
          return json({ error: "invalid json" }, 400);
        }
        const portal = await env.DB.prepare(
          "SELECT token, pin, email, name, display, org FROM portals WHERE token = ?1 AND revoked = 0"
        ).bind(String(body.token || "")).first();
        if (!portal) return json({ error: "no live link for that person" }, 404);
        const to = oneAddr(clip(body.to || portal.email, 200));
        if (!EMAIL_RE.test(to)) return json({ error: "needs a valid email address" }, 400);
        const cc = parseAddrs(body.cc);
        const bcc = parseAddrs(body.bcc);
        if (cc.bad.length || bcc.bad.length)
          return json({ error: `not a valid address: ${[...cc.bad, ...bcc.bad].slice(0, 3).join(", ")}` }, 400);
        const when = parseSendAfter(body.send_after);
        if (when.error) return json({ error: when.error }, 400);
        const files = await filesFor(env, body.attachments);
        if (files.error) return json({ error: files.error }, 400);

        const queued = await queueAsk(env, request, portal, to, me, {
          body: clip(body.body, 8000),
          subject: body.subject,
          cc: cc.list,
          bcc: bcc.list,
          sendAfter: when.at,
          files,
        });
        if (queued.error) return json({ error: queued.error }, 400);
        if (body.preview)
          return json({ preview: true, to, subject: queued.subject, body: queued.body, cc: cc.list, bcc: bcc.list, attachments: files.list });
        await insertAsk(env, queued, me);
        return json({ ok: true, queued: true, to, subject: queued.subject, cc: cc.list, bcc: bcc.list, send_after: when.at, attachments: files.list });
      }

      // ---- umbrellas and merges ----
      // Who belongs with whom. Auto-derived from "Person (Firm)"; this route is
      // where the exceptions live and where the roll-up is read.
      if (p === "/api/umbrellas" && method === "GET") {
        const mg = await loadMerges(env);
        const [dealRows, portalRows] = await env.DB.batch([
          env.DB.prepare("SELECT id, data FROM deals"),
          env.DB.prepare("SELECT token, name, umbrella, revoked FROM portals"),
        ]);
        // Roll every connection up: umbrella -> members -> the firms each is on.
        const groups = new Map();
        const solo = new Map();
        for (const r of dealRows.results) {
          let extra = {};
          try {
            extra = JSON.parse(r.data) || {};
          } catch (_) {}
          for (const c of Array.isArray(extra.connections) ? extra.connections : []) {
            if (!c || !c.name) continue;
            const key = mergedKey(c.name, mg);
            const label = mg.label.get(key) || bareName(c.name);
            const umb = umbrellaFor(c.name, mg);
            const bucket = umb ? groups : solo;
            const id = umb || key;
            const g = bucket.get(id) || { key: id, label: umb ? orgFromName(c.name) || umb : label, members: new Map(), deals: new Set() };
            if (umb && orgFromName(c.name)) g.label = orgFromName(c.name);
            const m = g.members.get(key) || { key, name: label, deals: new Set(), variants: new Set() };
            m.deals.add(r.id);
            m.variants.add(c.name);
            g.members.set(key, m);
            g.deals.add(r.id);
            bucket.set(id, g);
          }
        }
        const shape = (g) => ({
          key: g.key,
          label: g.label,
          deals: g.deals.size,
          portal: (portalRows.results.find((p2) => !p2.revoked && p2.umbrella && orgKey(p2.umbrella) === g.key) || {}).token || "",
          members: [...g.members.values()]
            .map((m) => ({ key: m.key, name: m.name, deals: m.deals.size, variants: [...m.variants] }))
            .sort((a, b) => b.deals - a.deals || a.name.localeCompare(b.name)),
        });
        return json({
          umbrellas: [...groups.values()].map(shape).sort((a, b) => b.deals - a.deals),
          solo: [...solo.values()].map(shape).sort((a, b) => b.deals - a.deals),
          merges: {
            alias: [...mg.alias].map(([from, to]) => ({ from, to, label: mg.label.get(to) || to })),
            umbrella: [...mg.umbrella].map(([from, to]) => ({ from, to, label: mg.label.get(to) || to })),
            notsame: [...mg.notsame],
          },
        });
      }

      // Correct who a person is.
      //
      // Names are typed into a deal in a hurry, so the CRM carries "Miguel",
      // "Me", and people whose surname never got added. A merge says two names
      // are one person; this says the name itself is wrong, and rewrites it
      // wherever it is stored: the connections on every deal, the intro records
      // keyed by it, their share link, and the answers they have signed.
      if (p === "/api/people/rename" && method === "POST") {
        let body;
        try {
          body = await request.json();
        } catch (_) {
          return json({ error: "invalid json" }, 400);
        }
        const from = String(body.from || "").trim();
        const toName = String(body.to || "").trim();
        const org = String(body.org || "").trim();
        if (!from || !toName) return json({ error: "both the current and the corrected name are required" }, 400);
        const to = tidyName(org ? `${bareName(toName)} (${org})` : toName);
        if (!bareName(to)) return json({ error: "that leaves them with no name" }, 400);

        const fromKey = personKey(from);
        const toKey = personKey(to);
        const now = Date.now();
        const touched = { deals: 0, intros: 0, portals: 0, claims: 0 };

        // Connections on deals.
        const { results } = await env.DB.prepare("SELECT id, data FROM deals").all();
        const stmts = [];
        for (const r of results) {
          let extra = {};
          try {
            extra = JSON.parse(r.data) || {};
          } catch (_) {
            continue;
          }
          const conns = Array.isArray(extra.connections) ? extra.connections : null;
          if (!conns || !conns.some((c) => c && c.name && personKey(c.name) === fromKey)) continue;
          const seen = new Map();
          for (const c of conns) {
            if (!c || !c.name) continue;
            const name = personKey(c.name) === fromKey ? to : c.name;
            const key = personKey(name);
            // Renaming onto someone already on this deal merges the two rather
            // than listing them twice.
            const worth = (x) => (x.status ? 2 : 0) + (x.note ? 1 : 0) + (x.relation ? 1 : 0);
            const prev = seen.get(key);
            if (!prev || worth(c) > worth(prev)) seen.set(key, { ...c, name });
          }
          extra.connections = [...seen.values()];
          touched.deals++;
          stmts.push(
            env.DB.prepare("UPDATE deals SET data = ?1, ts = ?2, updated_by = 'rename', updated_at = ?2 WHERE id = ?3")
              .bind(JSON.stringify(extra), now, r.id)
          );
        }
        for (let i = 0; i < stmts.length; i += 20) await env.DB.batch(stmts.slice(i, i + 20));

        // The intro records keyed by the old name. Done one at a time so a
        // collision with an existing record is a merge rather than a crash.
        const introRows = await env.DB.prepare("SELECT id, deal_id FROM intros WHERE connector_key = ?1").bind(fromKey).all();
        for (const row of introRows.results) {
          const clash = await env.DB.prepare("SELECT id FROM intros WHERE deal_id = ?1 AND connector_key = ?2").bind(row.deal_id, toKey).first();
          if (clash && clash.id !== row.id) {
            await env.DB.prepare("DELETE FROM intros WHERE id = ?1").bind(row.id).run();
          } else {
            await env.DB.prepare("UPDATE intros SET connector = ?1, connector_key = ?2, updated_at = ?3, updated_by = ?4 WHERE id = ?5")
              .bind(to, toKey, now, me, row.id).run();
          }
          touched.intros++;
        }

        // Their share link, and anything they have signed.
        const portalRows = await env.DB.prepare("SELECT token, name, display, umbrella FROM portals").all();
        for (const pr of portalRows.results) {
          if (pr.umbrella || personKey(pr.name) !== fromKey) continue;
          await env.DB.prepare("UPDATE portals SET name = ?1, display = ?2 WHERE token = ?3")
            .bind(to, bareName(to), pr.token).run();
          touched.portals++;
        }
        const claimRes = await env.DB.prepare("UPDATE portal_claims SET by_name = ?1 WHERE by_name != '' AND lower(by_name) = lower(?2)")
          .bind(bareName(to), from).run();
        touched.claims = (claimRes.meta && claimRes.meta.changes) || 0;

        // A merge pointing at the old name would undo this on the next tidy.
        await env.DB.prepare("DELETE FROM merges WHERE kind = 'alias' AND to_key = ?1").bind(fromKey).run();
        await env.DB.prepare("INSERT OR IGNORE INTO log (id, firm, type, detail, ts, actor) VALUES ('', ?1, 'rename', ?2, ?3, ?4)")
          .bind(bareName(to), `${from} -> ${to}`, now, me).run();

        return json({ ok: true, from, to, ...touched });
      }

      if (p === "/api/merges" && method === "POST") {
        let body;
        try {
          body = await request.json();
        } catch (_) {
          return json({ error: "invalid json" }, 400);
        }
        const kind = ["umbrella", "notsame"].includes(body.kind) ? body.kind : "alias";
        const from = personKey(body.from);
        const to = kind === "umbrella" ? orgKey(body.to) : personKey(body.to);
        if (!from || !to) return json({ error: "both sides are required" }, 400);
        if (from === to) return json({ error: "that is already the same one" }, 400);
        // One hop only. A chain (a -> b -> c) resolves differently depending on
        // which end you start from, so it is refused rather than followed.
        const mg = await loadMerges(env);
        if (kind === "alias" && mg.alias.has(to))
          return json({ error: `${body.to} is itself merged into someone else; point at the final name instead` }, 400);
        await env.DB.prepare(
          `INSERT INTO merges (kind, from_key, to_key, to_label, created_by, created_at)
           VALUES (?1,?2,?3,?4,?5,?6)
           ON CONFLICT(kind, from_key) DO UPDATE SET to_key=excluded.to_key, to_label=excluded.to_label,
             created_by=excluded.created_by, created_at=excluded.created_at`
        ).bind(kind, from, to, clip(body.label, 120) || String(body.to || "").trim(), me, Date.now()).run();
        return json({ ok: true, kind, from, to });
      }

      if (p === "/api/merges" && method === "DELETE") {
        const kind = url.searchParams.get("kind") === "umbrella" ? "umbrella" : "alias";
        const from = personKey(url.searchParams.get("from") || "");
        if (!from) return json({ error: "from required" }, 400);
        await env.DB.prepare("DELETE FROM merges WHERE kind = ?1 AND from_key = ?2").bind(kind, from).run();
        return json({ ok: true });
      }

      // ---- the intro board ----
      // One row per (firm, connector), which is what the workflow is actually
      // made of. The client joins it to the investor list itself; everything
      // here is state the browser cannot know.
      if (p === "/api/intros" && method === "GET") {
        const [intros, portals] = await env.DB.batch([
          env.DB.prepare(
            `SELECT i.*, o.sent_at AS mail_sent_at, o.failed_at AS mail_failed_at, o.error AS mail_error,
                    o.send_after AS mail_send_after, o.to_email AS mail_to,
                    o.replied_at AS mail_replied_at, o.reply_from AS mail_reply_from, o.nudged_at AS mail_nudged_at,
                    o.body AS mail_body, o.attachments AS mail_attachments
             FROM intros i LEFT JOIN outbox o ON o.id = i.outbox_id
             ORDER BY i.updated_at DESC LIMIT 400`
          ),
          env.DB.prepare("SELECT token, name, display, email, pin, revoked FROM portals"),
        ]);
        // The outcome travels with the row so the board and the composer agree on
        // what "no reply" means without each re-deriving the rule.
        const nowMs = Date.now();
        const rows = (intros.results || []).map((r) => {
          const { mail_body, mail_attachments, ...rest } = r;
          return { ...rest, outcome: introOutcome(r, nowMs), no_deck: promisedNoDeck(mail_body, mail_attachments, r.mail_sent_at) };
        });
        return json({ intros: rows, portals: portals.results, now: nowMs, no_reply_days: NO_REPLY_DAYS });
      }

      if (p === "/api/intros" && method === "POST") {
        let body;
        try {
          body = await request.json();
        } catch (_) {
          return json({ error: "invalid json" }, 400);
        }
        const dealId = String(body.deal_id || "");
        const connector = String(body.connector || "").trim();
        const state = String(body.state || "");
        if (!dealId || !connector) return json({ error: "deal_id and connector are both required" }, 400);
        if (!INTRO_FLOW.includes(state) && state !== "declined") return json({ error: "not a state an intro can be in" }, 400);

        // Agreeing is what mints the account, from whichever direction it came.
        const portal = introRank(state) >= introRank("agreed") ? await ensurePortal(env, connector, { email: body.email, actor: me }) : null;
        // force: a person setting the state by hand outranks the flow guard,
        // because correcting a wrong state is exactly what this route is for.
        const res = await setIntroState(env, {
          dealId,
          connector,
          token: portal ? portal.token : "",
          state,
          note: clip(body.note, 2000),
          actor: me,
          force: true,
        });
        // `passed` projects as done for the same reason it counts as landed: the
        // connector made the introduction. What the firm said back is our news, not
        // a mark against them.
        const conn = { agreed: "promised", landed: "done", passed: "done", asked: "asked" }[state];
        if (conn) await projectConnection(env, dealId, { name: connector, status: conn, relation: body.relation });
        if (state === "landed" || state === "sent") {
          const custom = await loadCustom(env);
          const base = await assetJSON(env, request, "/data/vcs.json", []);
          const inv = [...custom, ...base].find((v) => v.id === dealId);
          await projectDealStage(env, dealId, inv ? inv.firm : dealId, me);
        }
        return json({ ok: true, ...res, portal: portal ? { token: portal.token, pin: portal.pin, existing: portal.existing } : null });
      }

      // Backfill: build intro records from answers that arrived before this
      // table existed. Idempotent, so running it twice changes nothing.
      if (p === "/api/intros/backfill" && method === "POST") {
        const { results } = await env.DB.prepare(
          `SELECT c.token, c.deal_id, c.status, c.note, c.ts, p.name, p.display
           FROM portal_claims c JOIN portals p ON p.token = c.token
           WHERE c.status IN ('can_intro','done','pass','already_know')`
        ).all();
        const custom = await loadCustom(env);
        const base = await assetJSON(env, request, "/data/vcs.json", []);
        const all = [...custom, ...base];
        let made = 0;
        for (const c of results) {
          const state = ANSWER_TO_INTRO[c.status];
          if (!state || !all.find((v) => v.id === c.deal_id)) continue;
          const who = c.display || c.name;
          const r = await setIntroState(env, {
            dealId: c.deal_id,
            connector: who,
            token: c.token,
            state,
            note: clip(c.note, 2000),
            actor: "backfill",
          });
          if (r && r.created) made++;
          const conn = ANSWER_TO_CONN[c.status];
          if (conn) await projectConnection(env, c.deal_id, { name: who, status: conn, note: clip(c.note, 400) });
        }
        return json({ ok: true, created: made, seen: results.length });
      }

      // ---- files you can attach ----
      // The library, newest-used first. Metadata only: the bytes are never sent
      // back to the browser, which only ever needs to name what it is attaching.
      if (p === "/api/files" && method === "GET") {
        // Everything, not a page of it: the browser reconciles a draft's own
        // attachments against this list, so a file missing from it is taken to
        // mean deleted. A library this size is a few dozen rows of metadata.
        const { results } = await env.DB.prepare(
          `SELECT id, name, mime, size, created_at, created_by, used_at, uses, always_attach
           FROM files WHERE complete = 1 ORDER BY used_at DESC, id DESC LIMIT 200`
        ).all();
        const room = await env.DB.prepare("SELECT COALESCE(SUM(size),0) AS n FROM files WHERE complete = 1").first();
        return json({
          files: results,
          limits: { file: MAX_FILE_BYTES, message: MAX_MESSAGE_BYTES, chunk: CHUNK_BYTES, count: MAX_PER_MESSAGE },
          stored: (room && room.n) || 0,
        });
      }

      // Start an upload. The browser then PUTs the slices and calls done; a file
      // is invisible to every other route until that last step lands, so a
      // half-uploaded deck can never be attached to anything.
      if (p === "/api/files" && method === "POST") {
        let body;
        try {
          body = await request.json();
        } catch (_) {
          return json({ error: "invalid json" }, 400);
        }
        const size = Math.round(Number(body.size) || 0);
        if (size <= 0) return json({ error: "that file is empty" }, 400);
        if (size > MAX_FILE_BYTES)
          return json({ error: `${humanBytes(size)} is over the ${humanBytes(MAX_FILE_BYTES)} limit for one file` }, 400);
        await reapStaleUploads(env);
        const room = await env.DB.prepare("SELECT COALESCE(SUM(size),0) AS n FROM files").first();
        if (((room && room.n) || 0) + size > MAX_LIBRARY_BYTES)
          return json({ error: "the file library is full — delete something first" }, 507);
        const r = await env.DB.prepare(
          `INSERT INTO files (name, mime, size, chunks, complete, created_at, created_by)
           VALUES (?1,?2,?3,?4,0,?5,?6)`
        )
          .bind(
            safeName(body.name),
            clip(String(body.mime || "application/octet-stream").replace(/[^\w.+/-]/g, ""), 100) ||
              "application/octet-stream",
            size,
            Math.ceil(size / CHUNK_BYTES),
            Date.now(),
            me
          )
          .run();
        return json({ ok: true, id: (r.meta && r.meta.last_row_id) || 0, chunk: CHUNK_BYTES });
      }

      // One slice. Idempotent on (file_id, seq), so a retry after a dropped
      // connection replaces the slice rather than doubling the file.
      if (p === "/api/files/chunk" && method === "POST") {
        let body;
        try {
          body = await request.json();
        } catch (_) {
          return json({ error: "invalid json" }, 400);
        }
        const id = Number(body.id) || 0;
        const seq = Number(body.seq);
        const data = String(body.data || "");
        const file = await env.DB.prepare("SELECT id, size, chunks, complete FROM files WHERE id = ?1").bind(id).first();
        if (!file) return json({ error: "no such upload" }, 404);
        if (file.complete) return json({ error: "that upload is already finished" }, 409);
        if (!Number.isInteger(seq) || seq < 0 || seq >= file.chunks) return json({ error: "slice out of range" }, 400);
        if (!/^[A-Za-z0-9+/]+={0,2}$/.test(data)) return json({ error: "that slice is not base64" }, 400);
        const want = b64Len(Math.min(CHUNK_BYTES, file.size - seq * CHUNK_BYTES));
        if (data.length !== want) return json({ error: "that slice is the wrong length" }, 400);
        await env.DB.prepare("INSERT OR REPLACE INTO file_chunks (file_id, seq, data) VALUES (?1,?2,?3)")
          .bind(id, seq, data)
          .run();
        return json({ ok: true, seq });
      }

      // Finish. Every slice has to be present and the encoded length has to be
      // exactly what the declared size implies, so a truncated upload fails here
      // rather than arriving as a corrupt attachment in someone's inbox.
      if (p === "/api/files/done" && method === "POST") {
        let body;
        try {
          body = await request.json();
        } catch (_) {
          return json({ error: "invalid json" }, 400);
        }
        const id = Number(body.id) || 0;
        const file = await env.DB.prepare("SELECT id, name, mime, size, chunks FROM files WHERE id = ?1").bind(id).first();
        if (!file) return json({ error: "no such upload" }, 404);
        const got = await env.DB.prepare(
          "SELECT COUNT(*) AS n, COALESCE(SUM(LENGTH(data)),0) AS len FROM file_chunks WHERE file_id = ?1"
        )
          .bind(id)
          .first();
        let want = 0;
        for (let i = 0; i < file.chunks; i++) want += b64Len(Math.min(CHUNK_BYTES, file.size - i * CHUNK_BYTES));
        if (got.n !== file.chunks || got.len !== want)
          return json({ error: `the upload arrived incomplete (${got.n} of ${file.chunks} slices)` }, 400);
        await env.DB.prepare("UPDATE files SET complete = 1 WHERE id = ?1").bind(id).run();
        return json({ ok: true, file: { id: file.id, name: file.name, mime: file.mime, size: file.size } });
      }

      if (p === "/api/files" && method === "DELETE") {
        const id = Number(url.searchParams.get("id")) || 0;
        // Refused while something unsent is carrying it: the mailer reads the
        // bytes at send time, so deleting now is how a queued email goes out
        // with an attachment the recipient cannot open.
        const { results } = await env.DB.prepare(
          "SELECT id, subject, attachments FROM outbox WHERE sent_at = 0 AND failed_at = 0 AND attachments != ''"
        ).all();
        const held = results.find((r) => {
          try {
            return (JSON.parse(r.attachments) || []).some((f) => f.id === id);
          } catch (_) {
            return false;
          }
        });
        if (held) return json({ error: `still queued on "${clip(held.subject, 60)}" — cancel or send that first` }, 409);
        await env.DB.batch([
          env.DB.prepare("DELETE FROM file_chunks WHERE file_id = ?1").bind(id),
          env.DB.prepare("DELETE FROM files WHERE id = ?1").bind(id),
        ]);
        return json({ ok: true });
      }

      // ---- the send queue (scheduled, sent, failed) ----
      // Anything held back for later has to be visible and cancellable, or a
      // delayed send is just a message you have lost track of.
      if (p === "/api/outbox" && method === "GET") {
        await requireFundraisingSafety(env);
        const [waiting, done] = await env.DB.batch([
          env.DB.prepare(
            `SELECT id, token, to_email, to_name, cc, bcc, subject, body, kind, deal_id, send_after, attachments, created_at, created_by,
                    dispatch_state,dispatch_mode,safety_intent_id,error
             FROM outbox WHERE sent_at = 0 AND failed_at = 0 ORDER BY send_after ASC, id ASC LIMIT 100`
          ),
          // replied_at and reply_from come along so the queue can say which of
          // the messages it sent were answered. Without them the Sent lane
          // showed a wall of identical green rows: the one fact that separates
          // them was already in the table and simply was not selected.
          env.DB.prepare(
            `SELECT id, token, to_email, to_name, cc, bcc, subject, kind, deal_id, send_after, attachments, created_at,
                    sent_at, failed_at, error, replied_at, reply_from, nudged_at,dispatch_state,dispatch_mode,safety_intent_id
             FROM outbox WHERE sent_at > 0 OR failed_at > 0 ORDER BY id DESC LIMIT 40`
          ),
        ]);
        // The drain shape travels with the queue so the view can say what happens
        // next in the box's terms rather than guessing: how many leave on one
        // pass, and how often a pass happens.
        return json({ waiting: waiting.results, done: done.results, now: Date.now(), drain: DRAIN_BATCH, every: DRAIN_EVERY_MS });
      }

      if (p === "/api/outbox" && method === "PATCH") {
        let body;
        try {
          body = await request.json();
        } catch (_) {
          return json({ error: "invalid json" }, 400);
        }
        const id = Number(body.id) || 0;
        if (!id) return json({ error: "id required" }, 400);
        await requireFundraisingSafety(env);
        const protectedRow = await env.DB.prepare("SELECT safety_intent_id FROM outbox WHERE id=?1").bind(id).first();
        if (protectedRow && protectedRow.safety_intent_id) return json({error:"Approved queue entries are immutable; reassignment/cancel requires a separately reviewed safety transition."},409);
        const row = await env.DB.prepare("SELECT id, sent_at FROM outbox WHERE id = ?1").bind(id).first();
        if (!row) return json({ error: "no such message" }, 404);
        // Once it is out of the building none of this means anything.
        if (row.sent_at) return json({ error: "that one has already gone out" }, 409);

        if (body.retry) {
          await env.DB.prepare("UPDATE outbox SET failed_at = 0, error = '', send_after = 0 WHERE id = ?1").bind(id).run();
          return json({ ok: true, retried: true });
        }
        if (body.send_now) {
          await env.DB.prepare("UPDATE outbox SET send_after = 0 WHERE id = ?1").bind(id).run();
          return json({ ok: true, send_after: 0 });
        }
        if (body.send_after !== undefined) {
          const when = parseSendAfter(body.send_after);
          if (when.error) return json({ error: when.error }, 400);
          await env.DB.prepare("UPDATE outbox SET send_after = ?1 WHERE id = ?2").bind(when.at, id).run();
          return json({ ok: true, send_after: when.at });
        }
        return json({ error: "nothing to change" }, 400);
      }

      if (p === "/api/outbox" && method === "DELETE") {
        const id = Number(url.searchParams.get("id")) || 0;
        // The sent_at guard is the whole point: an unsend is only an unsend
        // while the message is still in the queue.
        await requireFundraisingSafety(env);
        const protectedRow = await env.DB.prepare("SELECT safety_intent_id FROM outbox WHERE id=?1").bind(id).first();
        if (protectedRow && protectedRow.safety_intent_id) return json({error:"Safe cancellation/release is not yet supported; approved intents cannot be deleted."},409);
        const r = await env.DB.prepare("DELETE FROM outbox WHERE id = ?1 AND sent_at = 0").bind(id).run();
        const gone = (r.meta && r.meta.changes) || 0;
        if (!gone) return json({ error: "already sent, or no such message" }, 409);
        return json({ ok: true });
      }

      // Draft the intro-request email to a connector who has offered to
      // introduce Sean, written to the 1517 standard in data/intro_playbook.md.
      // It is one email the connector can forward without editing a word.
      if (p === "/api/intro/forward" && method === "POST") {
        let body;
        try {
          body = await request.json();
        } catch (_) {
          return json({ error: "invalid json" }, 400);
        }
        const dealId = String(body.deal_id || "");
        if (!dealId) return json({ error: "deal_id required" }, 400);

        // FOUR ROUND TRIPS THAT NEVER DEPENDED ON EACH OTHER. This route used to
        // await the custom list, the investor list, the portal row and the CRM one
        // after another, then houseVoice, then two more queries, before the model
        // call had even started. None of the first four needs any of the others.
        // WHERE THE TIME WENT, measured rather than guessed.
        //
        // The composer used to show one label for the whole wait, so a 15 second
        // draft and a 4 second one looked identical and there was no way to tell a
        // slow model call from a slow read. Each phase is stamped and the numbers
        // come back with the draft.
        const t0 = Date.now();
        const mark = {};
        const [custom, base, portal, crm] = await Promise.all([
          loadCustom(env),
          assetJSON(env, request, "/data/vcs.json", []),
          body.token
            ? env.DB.prepare("SELECT token, name, display, org, email FROM portals WHERE token = ?1").bind(String(body.token)).first()
            : Promise.resolve(null),
          loadCrm(env),
        ]);
        const inv = [...custom, ...base].find((v) => v.id === dealId);
        if (!inv) return json({ error: "no investor with that id" }, 404);

        // The connector: their portal record for name and org, their claim for
        // what they actually said, and the deal for how Sean knows them.
        const who = String(body.connector || "").trim();
        // The person, not the board. A firm board is named after the firm, so
        // taking the name from the portal would address the email to "1517 Fund"
        // and file it against a connector by that name. An explicit connector
        // always wins; the portal is only the fallback.
        const name = who || (portal ? portal.display || portal.name : "");
        if (!name) return json({ error: "connector required" }, 400);

        const deal = crm.deals[dealId] || {};
        const conn = (deal.connections || []).find((c) => c && personKey(c.name) === personKey(portal ? portal.name : who)) || {};

        const partner = inv.best_partner || {};
        // The example emails are stored against a deal id; the prompt wants the
        // firm's name. The investor list is already loaded here, so the lookup
        // costs nothing and the examples read as "introducing him to Equal
        // Ventures" rather than "introducing him to equal-ventures-1".
        const byId = new Map([...custom, ...base].map((v) => [v.id, v.firm]));
        // The claim, the house voice and what this connector has already been sent
        // are independent of one another, so they go together. Everything they need
        // (the portal row, byId, the connector's name) is already resolved above.
        mark.record = Date.now() - t0;
        const tVoice = Date.now();
        const [claim, voice, priorRows] = await Promise.all([
          portal
            ? env.DB.prepare("SELECT status, note, ts FROM portal_claims WHERE token = ?1 AND deal_id = ?2").bind(portal.token, dealId).first()
            : Promise.resolve(null),
          houseVoice(env, request, (id) => byId.get(id) || ""),
          body.nudge
            ? Promise.resolve({ results: [] })
            : env.DB.prepare(
                `SELECT deal_id, body, state, replied_at, landed_at FROM intros
                 WHERE connector_key = ?1 AND deal_id <> ?2 AND state IN ('sent','replied','landed','passed') AND trim(body) <> ''
                 ORDER BY sent_at DESC, updated_at DESC LIMIT 6`
              ).bind(personKey(name), dealId).all(),
        ]);

        // A nudge needs the email it is following up, which is on the record.
        let nudge = null;
        if (body.nudge) {
          const prev = await env.DB.prepare(
            `SELECT i.subject, i.body, o.sent_at FROM intros i LEFT JOIN outbox o ON o.id = i.outbox_id
             WHERE i.deal_id = ?1 AND i.connector_key = ?2`
          ).bind(dealId, personKey(name)).first();
          if (!prev || !prev.sent_at) return json({ error: "nothing has been sent to them about this firm yet" }, 400);
          nudge = {
            subject: prev.subject || "",
            body: prev.body || "",
            days: Math.max(1, Math.round((Date.now() - prev.sent_at) / 864e5)),
          };
        }

        // Everything else Sean has already asked this same person for. Scoped to
        // the connector and excluding this deal, newest first: what they have read
        // is what the next email must not repeat.
        const priorAll = nudge ? [] : ((priorRows && priorRows.results) || []).map((r) => ({
          firm: byId.get(r.deal_id) || "",
          body: r.body,
          // "sent" means the ask went out. It does NOT mean the introduction was
          // made: only replied_at or landed_at says that. After two weeks of
          // silence it stops being "waiting" and becomes its own answer.
          // A passed intro was made: it reached the firm and the firm answered. Without
          // this the drafting prompt is told this connector has never introduced Sean to
          // anyone, which is false and changes every line it writes to them.
          landed: !!(r.landed_at || r.state === "passed"),
          outcome: introOutcome(r, Date.now()),
        }));
        const prior = priorAll.slice(0, 2);

        const brief = await ensureBrief(env, dealId, inv).catch(() => "");
        const { system, user } = buildForwardPrompts({
          inv,
          voice,
          brief,
          nudge,
          prior,
          history: priorAll,
          notes: clip(body.notes, 600),
          connector: {
            name,
            org: portal ? portal.org : conn.org,
            relation: conn.relation,
            strength: conn.strength,
            said: claim ? `${CLAIM_SAID[claim.status] || claim.status}${claim.note ? ` They added: "${clip(claim.note, 400)}"` : ""}` : "",
            note: clip(conn.note, 300),
          },
        });

        mark.voice = Date.now() - tVoice;
        try {
          const tModel = Date.now();
          const raw = await callModel(env, { system, user, schema: FORWARD_SCHEMA, maxTokens: 8000, effort: "medium", route: "forward" });
          mark.model = Date.now() - tModel;
          // The subject is set here, not taken from the model. It is the house
          // format for a new intro, and the original with "Re: " for a nudge, so
          // the follow-up threads under the mail it follows. plainDashes still
          // runs over both: the body comes from the model, and a firm name can
          // carry a dash the house style does not want in outgoing mail.
          const subject = nudge ? nudgeSubject(nudge.subject) : introSubject(inv);
          // Humanized before it is stored, not after. The record is what Sean
          // opens and what the next nudge follows up, so the cleaned text has to
          // be the one on the record or he edits a draft the CRM has already
          // replaced.
          const tClean = Date.now();
          const cleaned = await humanizePass(env, tidyBody(plainDashes(raw.body)), voice.sampleRaw, voice.humanizer);
          // 0 when nothing was flagged and the pass returned without a call, which
          // is the difference worth seeing: a clean draft never pays for it.
          mark.clean = Date.now() - tClean;
          const out = { ...raw, subject: plainDashes(subject), body: tidyBody(cleaned.text) };
          // The model is told where the link goes; this is the floor if it drops it anyway.
          if (brief && !out.body.includes(brief)) out.body = tidyBody(`${out.body}\n\n${briefLine(brief)}`);
          out.brief = brief;
          out.flags = cleaned.flags;
          out.humanized = cleaned.changed;
          // Holding the draft on the record means closing the tab does not lose
          // it, and the board can show which intros are written but unsent. A
          // nudge is deliberately not stored: the record keeps the email that was
          // actually sent, which is what the next nudge has to follow up.
          if (!nudge) {
            await setIntroState(env, {
              dealId,
              connector: name,
              token: portal ? portal.token : "",
              state: "drafted",
              subject: out.subject,
              body: out.body,
              actor: me,
            });
            // The same text again, in the columns Sean's edits cannot reach.
            // Second write rather than more arguments to setIntroState, which is
            // called from six places that have no generated draft to record.
            await recordGeneration(env, dealId, name, out);
          }
          mark.save = Date.now() - t0 - (mark.record + mark.voice + mark.model + mark.clean);
          mark.total = Date.now() - t0;
          mark.prompt_chars = system.length + user.length;
          mark.cleaned = cleaned.changed;
          return json({ ...out, timing: mark, to: portal ? portal.email || "" : "", firm: inv.firm, partner: partner.name || "" });
        } catch (e) {
          const msg = modelError(e);
          return json({ error: msg }, 502);
        }
      }

      // Keep a half-written intro email without sending it. The composer calls
      // this when it closes, which is the difference between "I will finish this
      // tonight" and retyping it: before this route, anything not queued died
      // with the modal, and the only way to keep a draft was to send it.
      //
      // The flow guard in setIntroState does the thinking: a record at "agreed"
      // advances to "drafted", one already drafted keeps its place, and one
      // already sent is left alone — a nudge is not a draft of the email it
      // follows and must not overwrite it.
      if (p === "/api/intro/draft" && method === "POST") {
        let body;
        try {
          body = await request.json();
        } catch (_) {
          return json({ error: "invalid json" }, 400);
        }
        // Kept beside the plain text so a half-written email reopens with its
        // bold still on. Cleaned here like every other path: this route is
        // reachable with a body of the client's choosing.
        const draftHtml = tidyRich(cleanRich(clip(body.body_html, 24000)));
        const dealId = String(body.deal_id || "");
        const toName = clip(body.to_name, 120);
        if (!dealId || !toName) return json({ error: "deal_id and to_name are both required" }, 400);
        const files = await filesFor(env, body.attachments);
        if (files.error) return json({ error: files.error }, 400);
        const token = String(body.token || "");
        const to = oneAddr(clip(body.to, 200));
        if (token && EMAIL_RE.test(to))
          await env.DB.prepare("UPDATE portals SET email = ?1 WHERE token = ?2 AND email = ''").bind(to, token).run();
        const res = await setIntroState(env, {
          dealId,
          connector: toName,
          token,
          state: "drafted",
          subject: clip(body.subject, 200).trim(),
          body: clip(body.body, 8000).trim(),
          attachments: files.json,
          actor: me,
        });
        await markEdited(env, dealId, toName);
        // Second write, like the send path: setIntroState is called from six places
        // that have no formatted body, so it does not grow a parameter for one.
        if (draftHtml && res && !res.kept) {
          await env.DB.prepare(
            "UPDATE intros SET body_html = ?1 WHERE deal_id = ?2 AND connector_key = ?3"
          ).bind(draftHtml, String(body.deal_id || ""), personKey(clip(body.to_name, 120))).run();
        }
        return json({ ok: true, saved: !!(res && !res.kept), state: res ? res.state : "" });
      }

      // Queue a drafted intro email. Separate from /api/portals/email because
      // this one is about a single firm and carries no link or PIN.
      /* Send the email to Sean first, then send it for real.
         Sean, 2026-08-26: "do a test run to my email first then delete it after
         before sending it off to the person introducing it."

         Everything about this route is about NOT touching the record. It writes no
         intro state, so the duplicate guard on the real send still fires exactly
         once; it carries no intro_id or deal_id, so the mailer's report cannot
         advance a pipeline stage; and it goes out as kind 'selftest', which is what
         the report handler deletes on rather than stamps. The row exists just long
         enough to be sent.

         Same subject, same body, same formatted copy, same attachments. A test
         that differs from the thing being tested is worth nothing. */
      if (p === "/api/intro/test" && method === "POST") {
        return json({error:"Self-test dispatch is unsupported in the safety slice; no test message queued."},409);
        /* preserved legacy implementation, unreachable */
        let body;
        try { body = await request.json(); } catch (_) { return json({ error: "invalid json" }, 400); }
        const subject = clip(body.subject, 200).trim();
        const bodyHtml = tidyRich(cleanRich(clip(body.body_html, 24000)));
        const text = tidyBody(clip(body.body, 8000)) || tidyBody(richToText(bodyHtml));
        if (!subject || !text) return json({ error: "subject and body are both required" }, 400);
        const to = oneAddr(await settingOr(env, "test_email", ""));
        if (!EMAIL_RE.test(to)) return json({ error: "no test address set" }, 400);
        const files = await filesFor(env, body.attachments);
        if (files.error) return json({ error: files.error }, 400);
        const queued = await queueOutbox(
          env,
          { to, toName: "Test", subject: `[TEST] ${subject}`, body: text, bodyHtml, kind: "selftest", attachments: files.json },
          me
        );
        return json({ ok: true, to, id: queued.id, files: files.list.length });
      }

      if (p === "/api/intro/send" && method === "POST") {
        return json(await queueApprovedFundraising(env, request, await request.json(), me));
      }

      // ---- the Learning panel ----
      //
      // What the model is being shown, said out loud. The examples reach the
      // prompt automatically the moment an email is sent, which is the only way
      // this stays current without being a chore, and the price of that is that
      // it must be readable: an invisible corpus teaching an invisible rule is
      // not something anyone can disagree with.
      if (p === "/api/voice" && method === "GET") {
        const [custom, base] = await Promise.all([loadCustom(env), assetJSON(env, request, "/data/vcs.json", [])]);
        const byId = new Map([...custom, ...base].map((v) => [v.id, v.firm]));
        let rows = [];
        let rules = null;
        try {
          const q = await env.DB.prepare(
            `SELECT id, deal_id, connector, subject, body, gen_body, gen_at, edited_at, sent_at, teach
             FROM intros WHERE state IN ('sent','replied','landed','passed') AND trim(body) <> ''
             ORDER BY sent_at DESC, updated_at DESC LIMIT 40`
          ).all();
          rows = (q && q.results) || [];
          rules = await env.DB.prepare(
            "SELECT rules, pairs, built_at, built_by FROM voice_rules WHERE active = 1 ORDER BY built_at DESC LIMIT 1"
          ).first();
        } catch (_) {
          return json({ error: "schema-learning.sql has not been applied to this database yet", corpus: [], live: [], pairs: 0, min_pairs: LEARN_MIN_PAIRS });
        }
        const corpus = rows.map((r) => ({
          id: r.id,
          to: r.connector,
          firm: byId.get(r.deal_id) || r.deal_id,
          subject: r.subject,
          body: r.body,
          sent_at: r.sent_at || 0,
          own: !r.gen_at, // he wrote it; there is no draft behind it
          edited: !!r.edited_at,
          teach: r.teach !== 0,
        }));
        // A pair is a sent email that has a draft behind it. An email Sean wrote
        // himself teaches by example but has nothing to compare, so it does not
        // count toward the threshold the rules pass waits for.
        const pairs = rows.filter((r) => r.gen_at && r.teach !== 0 && String(r.gen_body || "").trim()).length;
        return json({
          live: corpus.filter((c) => c.teach).slice(0, EXAMPLE_CAP),
          corpus,
          pairs,
          min_pairs: LEARN_MIN_PAIRS,
          rules: rules
            ? {
                text: rules.rules || "",
                pairs: rules.pairs || 0,
                built_at: rules.built_at || 0,
                built_by: rules.built_by || "",
                // Written before emails that have been sent since. Not wrong,
                // just behind, and the difference is worth showing rather than
                // rebuilding on its own: a rules pass costs a model call.
                behind: Math.max(0, pairs - (rules.pairs || 0)),
              }
            : null,
        });
      }

      // Strike an email out of the examples, or put it back. The corpus teaches
      // by imitation, so one email sent in a hurry can do more damage than three
      // good ones repair, and there has to be a way to say so that is quicker
      // than deleting the record.
      if (p === "/api/voice/teach" && method === "POST") {
        let b;
        try {
          b = await request.json();
        } catch (_) {
          return json({ error: "invalid json" }, 400);
        }
        const id = Number(b.id || 0);
        if (!id) return json({ error: "id required" }, 400);
        const on = b.teach ? 1 : 0;
        await env.DB.prepare("UPDATE intros SET teach = ?1, updated_at = ?2, updated_by = ?3 WHERE id = ?4")
          .bind(on, Date.now(), me, id)
          .run();
        return json({ ok: true, id, teach: !!on });
      }

      // Read the pairs and write the rules. Not run on a send: it is a model call
      // over the whole corpus, and the corpus changes by one email at a time.
      if (p === "/api/voice/learn" && method === "POST") {
        let b = {};
        try {
          b = await request.json();
        } catch (_) {}
        let rows = [];
        try {
          const q = await env.DB.prepare(
            `SELECT deal_id, connector, body, gen_body FROM intros
             WHERE ${TEACH_SQL} AND gen_at > 0 AND trim(gen_body) <> ''
             ORDER BY sent_at DESC, updated_at DESC LIMIT 40`
          ).all();
          rows = (q && q.results) || [];
        } catch (_) {
          return json({ error: "schema-learning.sql has not been applied to this database yet" }, 400);
        }
        // Pairs where he changed nothing say nothing about what he changes. They
        // are still good news, and still good examples, but a corpus of them
        // would have the model reporting rules it read off its own drafts.
        const pairs = rows.filter((r) => String(r.body).trim() !== String(r.gen_body).trim());
        if (pairs.length < LEARN_MIN_PAIRS && !b.force)
          return json(
            {
              error: `Only ${pairs.length} edited draft${pairs.length === 1 ? "" : "s"} to read. Below ${LEARN_MIN_PAIRS} this reads coincidence as style. Send a few more, or pass force to run it anyway.`,
              pairs: pairs.length,
              min_pairs: LEARN_MIN_PAIRS,
            },
            400
          );
        if (!pairs.length) return json({ error: "nothing to read: every sent email went out exactly as drafted" }, 400);

        const [custom, base] = await Promise.all([loadCustom(env), assetJSON(env, request, "/data/vcs.json", [])]);
        const byId = new Map([...custom, ...base].map((v) => [v.id, v.firm]));
        const { system, user } = buildLearnPrompts(
          pairs.map((r) => ({ to: r.connector, firm: byId.get(r.deal_id) || "", body: r.body, gen_body: r.gen_body }))
        );
        try {
          const out = await callModel(env, { system, user, schema: LEARN_SCHEMA, maxTokens: 4000, effort: "high", route: "learn" });
          const list = (out.rules || []).map((s) => String(s).replace(/^[-•\s]+/, "").trim()).filter(Boolean);
          if (!list.length) return json({ error: "it read the edits and found no rule it could stand behind" }, 200);
          const text = plainDashes(list.map((s) => `- ${s}`).join("\n"));
          const now = Date.now();
          // The previous run is retired rather than deleted, so a bad pass can be
          // undone by turning it off and the one before it comes back live.
          await env.DB.prepare("UPDATE voice_rules SET active = 0 WHERE active = 1").run();
          await env.DB.prepare("INSERT INTO voice_rules (rules, pairs, built_at, built_by, active) VALUES (?1,?2,?3,?4,1)")
            .bind(text, pairs.length, now, me)
            .run();
          return json({ ok: true, rules: text, pairs: pairs.length, built_at: now });
        } catch (e) {
          const msg = modelError(e);
          return json({ error: msg }, 502);
        }
      }

      // Triage the Waiting-on-you queue: rank the offers and draft the blurb
      // Sean sends back to each connector so the intro is one paste for them.
      if (p === "/api/portals/triage" && method === "POST") {
        const { results } = await env.DB.prepare(
          `SELECT c.token, c.deal_id, c.status, c.note, c.ts, p.name, p.display, p.org
           FROM portal_claims c JOIN portals p ON p.token = c.token
           WHERE c.accepted = 0 AND c.status IN ('can_intro','already_know','done','will_ask')
           ORDER BY c.ts DESC LIMIT 25`
        ).all();
        if (!results.length) return json({ ranked: [], summary: "Nothing waiting on you." });

        const custom = await loadCustom(env);
        const base = await assetJSON(env, request, "/data/vcs.json", []);
        const all = [...custom, ...base];
        const crm = await loadCrm(env);
        const rows = results
          .map((c) => {
            const v = all.find((x) => x.id === c.deal_id);
            if (!v) return null;
            const d = crm.deals[c.deal_id] || {};
            const partner = v.best_partner || {};
            return {
              deal_id: c.deal_id,
              connector: c.display || c.name,
              connector_org: c.org || "",
              answer: c.status,
              their_note: clip(c.note, 400),
              answered: new Date(c.ts).toISOString().slice(0, 10),
              firm: v.firm,
              partner: partner.name || "",
              partner_title: partner.title || "",
              fit_score: v.fit_score,
              check: v.check_size || "",
              why_fit: clip(v.fit_rationale || v.thesis, 300),
              stage: d._noteonly ? "not in pipeline yet" : d.stage || "not in pipeline yet",
            };
          })
          .filter(Boolean);
        if (!rows.length) return json({ ranked: [], summary: "Nothing waiting on you." });

        const voice = await houseVoice(env, request);
        const system = `You triage inbound intro offers for Sean, a founder raising a ${RAISE} for ReRoute. People in his network have each answered on his shared board; you decide which offers to act on first and write the message he sends back to each of them.

${voice.rules}

Every draft you write is an intro request, so it follows the same standard the full intro emails do.

${voice.standard}

${voice.facts}`;
        const user = `Here are the answers waiting on Sean, newest first. Rank them by which to act on today, highest priority first.

For each one write "draft": a short message Sean sends BACK TO THE CONNECTOR, ready to paste. It should thank them in one line, then give them two or three bullets about ReRoute they can forward to the investor without editing. Under 90 words. If their answer was "already_know" rather than an offer, the draft should ask plainly whether they are willing to make the introduction. If it was "will_ask", the bullets are for them to forward to their colleague rather than to the investor, and the draft must not ask them for the introduction themselves.

"why" is one sentence for Sean only, on why this ranks where it does.
"priority": 1 is act today, 5 is no rush.

${JSON.stringify(rows, null, 1)}`;

        const schema = {
          type: "object",
          additionalProperties: false,
          required: ["ranked", "summary"],
          properties: {
            summary: { type: "string", description: "One or two sentences to Sean on what the queue adds up to." },
            ranked: {
              type: "array",
              items: {
                type: "object",
                additionalProperties: false,
                required: ["deal_id", "priority", "why", "draft"],
                properties: {
                  deal_id: { type: "string", description: "The deal_id exactly as given." },
                  priority: { type: "integer", enum: [1, 2, 3, 4, 5] },
                  why: { type: "string" },
                  draft: { type: "string" },
                },
              },
            },
          },
        };

        try {
          const out = await callModel(env, { system, user, schema, maxTokens: 16000, effort: "medium", route: "triage" });
          // The drafts are what a connector reads, so they get the same dash rule
          // as the intro email. `why` and the summary are Sean's own notes and are
          // left as written.
          if (Array.isArray(out.ranked))
            out.ranked = out.ranked.map((r) => (r && r.draft ? { ...r, draft: plainDashes(r.draft) } : r));
          return json(out);
        } catch (e) {
          const msg = modelError(e);
          return json({ error: msg }, 502);
        }
      }

      if (p === "/api/portals" && method === "DELETE") {
        const token = url.searchParams.get("token") || "";
        await env.DB.batch([
          env.DB.prepare("DELETE FROM portals WHERE token = ?1").bind(token),
          env.DB.prepare("DELETE FROM portal_claims WHERE token = ?1").bind(token),
          env.DB.prepare("DELETE FROM portal_events WHERE token = ?1").bind(token),
        ]);
        return json({ ok: true });
      }

      // ---- static assets (index.html + everything under the assets dir) ----
      return env.ASSETS.fetch(request);
    } catch (e) {
      return json({ error: String(e.message || e) }, e.status || 500);
    }
  },
};
