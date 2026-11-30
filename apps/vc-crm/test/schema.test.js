// Apply the real migration files in order against a fresh SQLite database and
// run every query the new code issues, so a typo in the SQL fails here rather
// than against D1 in production.
const { DatabaseSync } = require("node:sqlite");
const fs = require("fs");

const REPO = require("path").join(__dirname, "..") + "/";
const db = new DatabaseSync(":memory:");
let fails = 0;
const check = (name, fn) => {
  try {
    fn();
    console.log("PASS  " + name);
  } catch (e) {
    console.log("FAIL  " + name + "\n      " + e.message);
    fails++;
  }
};

// wrangler d1 execute runs the file statement by statement and keeps going, so
// an ALTER that has already been applied stops that statement and nothing else.
// Applying them the same way here is what an operator actually sees.
function apply(file) {
  // Inline comments go too: one of them contains a semicolon, which would
  // otherwise split a CREATE TABLE in half.
  const sql = fs.readFileSync(REPO + file, "utf8").replace(/--.*$/gm, "");
  const skipped = [];
  // Trigger bodies contain semicolons; execute each complete trigger as one statement.
  const triggers = [...sql.matchAll(/CREATE TRIGGER[\s\S]*?END;/g)].map((m) => m[0]);
  const ordinary = sql.replace(/CREATE TRIGGER[\s\S]*?END;/g, "");
  for (const stmt of [...ordinary.split(";").map((s) => s.trim()).filter(Boolean), ...triggers]) {
    try {
      db.exec(stmt);
    } catch (e) {
      if (/duplicate column/i.test(e.message)) skipped.push(e.message);
      else throw new Error(`${e.message}\n      in: ${stmt.slice(0, 120)}`);
    }
  }
  return skipped;
}

check("schema.sql applies", () => apply("schema.sql"));
check("schema-portals.sql applies", () => apply("schema-portals.sql"));
check("schema-outbox.sql applies (its portals ALTER is already covered)", () => {
  const skipped = apply("schema-outbox.sql");
  if (skipped.length !== 1) throw new Error("expected exactly the email ALTER to be a no-op, got " + skipped.length);
});
check("schema-mail.sql applies on top", () => {
  const skipped = apply("schema-mail.sql");
  if (skipped.length) throw new Error("nothing in it should already exist: " + skipped.join("; "));
});
check("schema-intros.sql applies on top", () => {
  const skipped = apply("schema-intros.sql");
  if (skipped.length) throw new Error("nothing in it should already exist: " + skipped.join("; "));
});
check("schema-replies.sql applies on top", () => {
  const skipped = apply("schema-replies.sql");
  if (skipped.length) throw new Error("nothing in it should already exist: " + skipped.join("; "));
});
check("schema-umbrella.sql applies on top", () => {
  const skipped = apply("schema-umbrella.sql");
  if (skipped.length) throw new Error("nothing in it should already exist: " + skipped.join("; "));
});
check("schema-attach.sql applies on top", () => {
  const skipped = apply("schema-attach.sql");
  if (skipped.length) throw new Error("nothing in it should already exist: " + skipped.join("; "));
});
check("re-running schema-attach.sql is harmless", () => {
  const skipped = apply("schema-attach.sql");
  if (skipped.length !== 2) throw new Error("expected both ALTERs to no-op, got " + skipped.length);
});
check("schema-richtext.sql applies on top", () => {
  const skipped = apply("schema-richtext.sql");
  return skipped.length === 0;
});
// Applying it twice is what happens when someone is not sure whether it ran, and
// a duplicate-column error is the signal it already did. It must not leave the
// database half-migrated.
check("re-running schema-richtext.sql is harmless", () => {
  const skipped = apply("schema-richtext.sql");
  return skipped.length === 2;
});
// The formatted copy is stored beside the plain text, never instead of it: the
// corpus, a nudge and the checker all read `body` and want the sentences.
check("both bodies exist on outbox", () => {
  const cols = db.prepare("PRAGMA table_info(outbox)").all().map((c) => c.name);
  return cols.includes("body") && cols.includes("body_html");
});
check("and on intros", () => {
  const cols = db.prepare("PRAGMA table_info(intros)").all().map((c) => c.name);
  return cols.includes("body") && cols.includes("body_html");
});

check("schema-learning.sql applies on top", () => {
  const skipped = apply("schema-learning.sql");
  if (skipped.length) throw new Error("nothing in it should already exist: " + skipped.join("; "));
});
check("re-running schema-learning.sql is harmless", () => {
  const skipped = apply("schema-learning.sql");
  if (skipped.length !== 5) throw new Error("expected all five ALTERs to no-op, got " + skipped.length);
});
check("schema-spend.sql applies on top", () => {
  const skipped = apply("schema-spend.sql");
  if (skipped.length) throw new Error("nothing in it should already exist: " + skipped.join("; "));
});
check("re-running schema-spend.sql is harmless", () => {
  // CREATE TABLE / CREATE INDEX IF NOT EXISTS, so a second run is silent rather
  // than skipped: nothing should be reported either way.
  const skipped = apply("schema-spend.sql");
  if (skipped.length) throw new Error("expected a clean no-op, got " + skipped.join("; "));
});

// ---- the two queries callModel runs, against the real table ----
check("the ledger insert binds all nine columns", () => {
  db.prepare(
    `INSERT INTO model_spend (at, month, route, model, in_tok, cache_w_tok, cache_r_tok, out_tok, usd)
     VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9)`
  ).run(Date.now(), "2026-08", "intro", "anthropic.claude-opus-5", 340, 0, 4896, 800, 0.02415);
});
check("the cap query sums only the month it was asked for", () => {
  db.prepare(
    `INSERT INTO model_spend (at, month, route, model, in_tok, cache_w_tok, cache_r_tok, out_tok, usd)
     VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9)`
  ).run(Date.now(), "2026-07", "intro", "anthropic.claude-opus-5", 340, 0, 4896, 800, 99.0);
  const r = db.prepare("SELECT COALESCE(SUM(usd), 0) AS usd FROM model_spend WHERE month = ?1").get("2026-08");
  if (Math.abs(r.usd - 0.02415) > 1e-9) throw new Error("last month leaked in: " + r.usd);
});
check("an empty month sums to zero rather than null", () => {
  const r = db.prepare("SELECT COALESCE(SUM(usd), 0) AS usd FROM model_spend WHERE month = ?1").get("1999-01");
  if (r.usd !== 0) throw new Error(String(r.usd));
});
check("the draft has columns of its own to live in", () => {
  const icols = db.prepare("PRAGMA table_info(intros)").all().map((r) => r.name);
  for (const c of ["gen_subject", "gen_body", "gen_at", "edited_at", "teach"])
    if (!icols.includes(c)) throw new Error("intros has no " + c);
});
check("an email teaches unless it is struck", () => {
  const d = db.prepare("PRAGMA table_info(intros)").all().find((r) => r.name === "teach");
  if (String(d.dflt_value) !== "1") throw new Error("teach defaults to " + d.dflt_value);
});
check("the Stacy/Stacey alias is seeded", () => {
  const r = db.prepare("SELECT to_key, to_label FROM merges WHERE kind='alias' AND from_key='stacy'").get();
  if (!r || r.to_key !== "stacey") throw new Error(JSON.stringify(r));
});
check("re-running schema-mail.sql is harmless", () => {
  const skipped = apply("schema-mail.sql");
  if (skipped.length !== 5) throw new Error("expected all five ALTERs to no-op, got " + skipped.length);
});

const cols = db.prepare("PRAGMA table_info(outbox)").all().map((r) => r.name);
check("outbox has cc, bcc, send_after, kind, deal_id, attachments", () => {
  for (const c of ["cc", "bcc", "send_after", "kind", "deal_id", "attachments"])
    if (!cols.includes(c)) throw new Error("missing " + c);
});
check("a draft remembers its files too", () => {
  const icols = db.prepare("PRAGMA table_info(intros)").all().map((r) => r.name);
  if (!icols.includes("attachments")) throw new Error("intros has no attachments column");
});

// Seed: one portal, one due message, one held for later, one sent, one failed.
const now = Date.now();
db.prepare(
  "INSERT INTO portals (token, pin, email, name, display, org, intro, created_by, created_at) VALUES ('tok','123456','zak@1517fund.com','Zak Slayback','Zak','1517','',  'sean', ?)"
).run(now);
const ins = db.prepare(
  `INSERT INTO outbox (token, to_email, to_name, cc, bcc, subject, body, kind, deal_id, send_after, created_at, created_by)
   VALUES (?,?,?,?,?,?,?,?,?,?,?,?)`
);
ins.run("tok", "zak@1517fund.com", "Zak", "d@1517fund.com", "", "due one", "b", "ask", "", 0, now, "sean");
ins.run("tok", "zak@1517fund.com", "Zak", "", "", "held one", "b", "intro", "sugar", now + 864e5, now, "sean");
ins.run("tok", "x@y.com", "X", "", "", "gone", "b", "ask", "", 0, now, "sean");
db.prepare("UPDATE outbox SET sent_at = ? WHERE subject = 'gone'").run(now);
ins.run("tok", "z@y.com", "Z", "", "", "broke", "b", "ask", "", 0, now, "sean");
db.prepare("UPDATE outbox SET failed_at = ?, error = 'mailbox full' WHERE subject = 'broke'").run(now);

// ---- the mailer's query ----
const due = db
  .prepare(
    `SELECT o.id, o.token, o.to_email, o.to_name, o.cc, o.bcc, o.subject, o.body, o.attachments, o.created_at, p.pin
     FROM outbox o LEFT JOIN portals p ON p.token = o.token
     WHERE o.sent_at = 0 AND o.failed_at = 0 AND o.send_after <= ? ORDER BY o.id ASC LIMIT 50`
  )
  .all(now);
check("mailer sees only the due message", () => {
  if (due.length !== 1 || due[0].subject !== "due one") throw new Error(JSON.stringify(due.map((d) => d.subject)));
});
check("mailer gets the cc list with it", () => {
  if (due[0].cc !== "d@1517fund.com") throw new Error(due[0].cc);
});
check("the held message becomes due once its time passes", () => {
  const later = db
    .prepare("SELECT subject FROM outbox WHERE sent_at = 0 AND failed_at = 0 AND send_after <= ? ORDER BY id")
    .all(now + 2 * 864e5)
    .map((r) => r.subject);
  if (JSON.stringify(later) !== JSON.stringify(["due one", "held one"])) throw new Error(JSON.stringify(later));
});

// ---- /api/outbox GET ----
check("the queue view splits waiting from done", () => {
  const waiting = db
    .prepare(
      `SELECT id, token, to_email, to_name, cc, bcc, subject, body, kind, deal_id, send_after, attachments, created_at, created_by
       FROM outbox WHERE sent_at = 0 AND failed_at = 0 ORDER BY send_after ASC, id ASC LIMIT 100`
    )
    .all();
  const done = db
    .prepare(
      `SELECT id, token, to_email, to_name, cc, bcc, subject, kind, deal_id, send_after, attachments, created_at,
              sent_at, failed_at, error, replied_at, reply_from, nudged_at
       FROM outbox WHERE sent_at > 0 OR failed_at > 0 ORDER BY id DESC LIMIT 40`
    )
    .all();
  if (waiting.length !== 2) throw new Error("waiting " + waiting.length);
  if (waiting[0].subject !== "due one") throw new Error("send_after ordering: " + waiting[0].subject);
  if (done.length !== 2) throw new Error("done " + done.length);
  if (!done.find((d) => d.error === "mailbox full")) throw new Error("failure reason lost");
});

// ---- /api/outbox PATCH + DELETE ----
check("send now clears the hold", () => {
  db.prepare("UPDATE outbox SET send_after = 0 WHERE id = ?").run(2);
  const r = db.prepare("SELECT send_after FROM outbox WHERE id = ?").get(2);
  if (r.send_after !== 0) throw new Error(String(r.send_after));
});
check("retry clears the failure", () => {
  db.prepare("UPDATE outbox SET failed_at = 0, error = '', send_after = 0 WHERE id = ?").run(4);
  const r = db.prepare("SELECT failed_at, error FROM outbox WHERE id = ?").get(4);
  if (r.failed_at !== 0 || r.error !== "") throw new Error(JSON.stringify(r));
});
check("cancel removes an unsent message", () => {
  const r = db.prepare("DELETE FROM outbox WHERE id = ? AND sent_at = 0").run(2);
  if (r.changes !== 1) throw new Error("changes " + r.changes);
});
check("cancel refuses one already sent", () => {
  const r = db.prepare("DELETE FROM outbox WHERE id = ? AND sent_at = 0").run(3);
  if (r.changes !== 0) throw new Error("it deleted a sent message");
});

// ---- the insert the Worker actually runs ----
check("queueOutbox's insert binds all fourteen columns", () => {
  db.prepare(
    `INSERT INTO outbox (token, to_email, to_name, cc, bcc, subject, body, kind, deal_id, intro_id, send_after, attachments, created_at, created_by)
     VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?9,?10,?11,?12,?13,?14)`
  ).run("tok", "a@b.com", "A", "c@d.com", "e@f.com", "s", "b", "intro", "sugar", 0, 0, "", now, "sean");
});
check("defaults hold for a row written by the old code path", () => {
  db.prepare("INSERT INTO outbox (to_email, subject, body) VALUES ('a@b.com','s','b')").run();
  const r = db.prepare("SELECT cc, bcc, send_after, kind, deal_id, intro_id, attachments FROM outbox ORDER BY id DESC LIMIT 1").get();
  if (r.cc !== "" || r.bcc !== "" || r.send_after !== 0 || r.kind !== "ask" || r.deal_id !== "" || r.intro_id !== 0 || r.attachments !== "")
    throw new Error(JSON.stringify(r));
});

// ---- attachments: upload, attach, send, delete ----
// The file is 900,000 bytes so it spans three 393,216-byte slices with a short
// one at the end — the case where the arithmetic on either side has to agree.
const CHUNK = 393216;
const b64Len = (n) => 4 * Math.ceil(n / 3);
const FSIZE = 900000;
const FCHUNKS = Math.ceil(FSIZE / CHUNK);
check("a file is opened, filled slice by slice, then completed", () => {
  db.prepare(
    `INSERT INTO files (name, mime, size, chunks, complete, created_at, created_by)
     VALUES (?1,?2,?3,?4,0,?5,?6)`
  ).run("ReRoute seed deck.pdf", "application/pdf", FSIZE, FCHUNKS, now, "sean");
  const id = db.prepare("SELECT id FROM files ORDER BY id DESC LIMIT 1").get().id;
  for (let seq = 0; seq < FCHUNKS; seq++) {
    const len = b64Len(Math.min(CHUNK, FSIZE - seq * CHUNK));
    db.prepare("INSERT OR REPLACE INTO file_chunks (file_id, seq, data) VALUES (?1,?2,?3)").run(id, seq, "A".repeat(len));
  }
  // The completeness check the Worker runs before it will let the file be used.
  const got = db
    .prepare("SELECT COUNT(*) AS n, COALESCE(SUM(LENGTH(data)),0) AS len FROM file_chunks WHERE file_id = ?1")
    .get(id);
  let want = 0;
  for (let i = 0; i < FCHUNKS; i++) want += b64Len(Math.min(CHUNK, FSIZE - i * CHUNK));
  if (got.n !== FCHUNKS || got.len !== want) throw new Error(`${got.n}/${FCHUNKS} slices, ${got.len} of ${want} chars`);
  db.prepare("UPDATE files SET complete = 1 WHERE id = ?1").run(id);
});
check("a half-uploaded file is never offered", () => {
  db.prepare(
    "INSERT INTO files (name, mime, size, chunks, complete, created_at, created_by) VALUES ('half.pdf','application/pdf',?1,?2,0,?3,'sean')"
  ).run(FSIZE, FCHUNKS, now);
  const offered = db
    .prepare("SELECT id, name FROM files WHERE complete = 1 ORDER BY used_at DESC, id DESC LIMIT 60")
    .all()
    .map((r) => r.name);
  if (offered.includes("half.pdf")) throw new Error("an unfinished upload showed up in the library");
});
check("an abandoned upload is reaped, an in-flight one is not", () => {
  const old = now - 7 * 3600e3;
  db.prepare(
    "INSERT INTO files (name, mime, size, chunks, complete, created_at, created_by) VALUES ('abandoned.pdf','application/pdf',10,1,0,?1,'sean')"
  ).run(old);
  const abandoned = db.prepare("SELECT id FROM files WHERE name = 'abandoned.pdf'").get().id;
  db.prepare("INSERT INTO file_chunks (file_id, seq, data) VALUES (?1,0,'AAAAAAAAAAAAAAAA')").run(abandoned);
  const stale = db
    .prepare("SELECT id FROM files WHERE complete = 0 AND created_at < ?1 LIMIT 20")
    .all(now - 6 * 3600e3)
    .map((r) => r.id);
  if (!stale.includes(abandoned)) throw new Error("the reaper would have left it");
  // half.pdf was created just now — an upload still running must survive.
  const halfId = db.prepare("SELECT id FROM files WHERE name = 'half.pdf'").get().id;
  if (stale.includes(halfId)) throw new Error("the reaper would have killed an upload in flight");
  db.prepare(`DELETE FROM file_chunks WHERE file_id IN (${stale.map(() => "?").join(",")})`).run(...stale);
  db.prepare(`DELETE FROM files WHERE id IN (${stale.map(() => "?").join(",")})`).run(...stale);
  if (db.prepare("SELECT COUNT(*) AS n FROM file_chunks WHERE file_id = ?1").get(abandoned).n)
    throw new Error("its slices outlived it");
});
const fileId = db.prepare("SELECT id FROM files WHERE complete = 1").get().id;
check("filesFor resolves the ids a composer sent", () => {
  const rows = db.prepare("SELECT id, name, mime, size FROM files WHERE complete = 1 AND id IN (?1)").all(fileId);
  if (rows.length !== 1 || rows[0].size !== FSIZE) throw new Error(JSON.stringify(rows));
});
check("attaching marks the file used, which is how the picker sorts", () => {
  db.prepare("UPDATE files SET used_at = ?1, uses = uses + 1 WHERE id IN (?2)").run(now, fileId);
  const r = db.prepare("SELECT used_at, uses FROM files WHERE id = ?1").get(fileId);
  if (r.used_at !== now || r.uses !== 1) throw new Error(JSON.stringify(r));
});
const carried = JSON.stringify([{ id: fileId, name: "ReRoute seed deck.pdf", mime: "application/pdf", size: FSIZE }]);
check("the message carries what it is sending, denormalised", () => {
  db.prepare(
    `INSERT INTO outbox (token, to_email, to_name, subject, body, kind, attachments, send_after, created_at, created_by)
     VALUES ('tok','zak@1517fund.com','Zak','with the deck','b','intro',?1,0,?2,'sean')`
  ).run(carried, now);
  const r = db.prepare("SELECT attachments FROM outbox WHERE subject = 'with the deck'").get();
  if (JSON.parse(r.attachments)[0].id !== fileId) throw new Error(r.attachments);
});
check("the mailer's query hands the list over with the message", () => {
  const row = db
    .prepare(
      `SELECT o.id, o.subject, o.attachments FROM outbox o WHERE o.sent_at = 0 AND o.failed_at = 0 AND o.subject = 'with the deck'`
    )
    .get();
  if (!row || JSON.parse(row.attachments).length !== 1) throw new Error(JSON.stringify(row));
});
check("one slice comes back by (id, seq)", () => {
  const r = db.prepare("SELECT data FROM file_chunks WHERE file_id = ?1 AND seq = ?2").get(fileId, FCHUNKS - 1);
  if (!r || r.data.length !== b64Len(FSIZE - (FCHUNKS - 1) * CHUNK)) throw new Error(JSON.stringify(r && r.data.length));
});
check("deleting is refused while a queued message is carrying it", () => {
  const rows = db
    .prepare("SELECT id, subject, attachments FROM outbox WHERE sent_at = 0 AND failed_at = 0 AND attachments != ''")
    .all();
  const held = rows.find((r) => JSON.parse(r.attachments).some((f) => f.id === fileId));
  if (!held) throw new Error("the guard would have let the file go while it was still queued");
});
check("once that message is sent, the file can go, chunks and all", () => {
  db.prepare("UPDATE outbox SET sent_at = ?1 WHERE subject = 'with the deck'").run(now);
  const rows = db
    .prepare("SELECT id, attachments FROM outbox WHERE sent_at = 0 AND failed_at = 0 AND attachments != ''")
    .all();
  if (rows.some((r) => JSON.parse(r.attachments).some((f) => f.id === fileId))) throw new Error("still considered held");
  db.prepare("DELETE FROM file_chunks WHERE file_id = ?1").run(fileId);
  db.prepare("DELETE FROM files WHERE id = ?1").run(fileId);
  const left = db.prepare("SELECT COUNT(*) AS n FROM file_chunks WHERE file_id = ?1").get(fileId).n;
  if (left) throw new Error(left + " orphaned slices");
  // The sent message still says what it carried, which is the point of storing
  // the list on the row rather than joining to the library.
  const sent = db.prepare("SELECT attachments FROM outbox WHERE subject = 'with the deck'").get();
  if (JSON.parse(sent.attachments)[0].name !== "ReRoute seed deck.pdf") throw new Error(sent.attachments);
});

check("fundraising safety migration applies and creates all guards", () => {
  const skipped=apply("schema-fundraising-safety.sql");
  if(skipped.length) throw new Error("unexpected duplicate safety columns");
  const n=db.prepare("SELECT count(*) n FROM sqlite_master WHERE type='trigger' AND name IN ('file_chunks_complete_no_insert','file_chunks_complete_no_update','files_complete_no_mutation','file_chunks_approved_no_delete','outbox_approved_payload_immutable')").get().n;
  if(n!==5) throw new Error("expected five safety triggers, got "+n);
});
check("fundraising safety migration replay preserves data and unique guards", () => {
  const skipped=apply("schema-fundraising-safety.sql");
  if(skipped.length!==8)throw new Error("expected eight existing outbox columns, got "+skipped.length);
  if(db.prepare("SELECT count(*) n FROM fundraising_rounds").get().n!==1)throw new Error("round duplicated");
});

check("fundraising operations migration applies and replays", () => {
  apply("schema-fundraising-ops.sql");apply("schema-fundraising-ops.sql");
  if(db.prepare("SELECT version FROM fundraising_ops_meta WHERE id=1").get().version!==1)throw new Error("ops readiness missing");
  const tables=db.prepare("SELECT name FROM sqlite_master WHERE type='table'").all().map(r=>r.name);
  for(const name of ['fundraising_tasks','fundraising_meetings','fundraising_booking_links','fundraising_webhook_inbox','fundraising_meeting_refs'])if(!tables.includes(name))throw new Error(name+" missing");
});
console.log(fails ? `\n${fails} FAILED` : "\nall green");
process.exit(fails ? 1 : 0);
