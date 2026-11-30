// Run the real Worker functions against a real SQLite database standing in for
// D1, and drive the whole intro workflow end to end: they answer, the record
// appears, the connection lands on the deal, the email queues, the mailer
// reports, the deal advances.
const { DatabaseSync } = require("node:sqlite");
const fs = require("fs");
const REPO = require("path").join(__dirname, "..") + "/";

// ---- a D1-shaped facade over node:sqlite -----------------------------------
// Only the surface the Worker actually uses: prepare/bind/first/all/run/batch.
function makeDB(db) {
  // D1 takes ?N numbered parameters and lets a statement reuse one (the shipped
  // code does: "ts = ?2 ... updated_at = ?2"). node:sqlite binds positionally, so
  // the order of appearance is rebuilt here, repeats included. Getting this wrong
  // makes the harness fail on SQL that is perfectly good.
  const order = (sql) => (sql.match(/\?(\d+)/g) || []).map((m) => Number(m.slice(1)));
  return {
    prepare(sql) {
      const text = sql.replace(/\?(\d+)/g, "?");
      const nums = order(sql);
      let args = [];
      const self = {
        bind(...a) {
          const clean = a.map((v) => (v === undefined || v === null ? null : typeof v === "boolean" ? (v ? 1 : 0) : v));
          args = nums.length ? nums.map((n) => clean[n - 1] ?? null) : clean;
          return self;
        },
        async first() {
          return db.prepare(text).get(...args) ?? null;
        },
        async all() {
          return { results: db.prepare(text).all(...args) };
        },
        async run() {
          const r = db.prepare(text).run(...args);
          return { meta: { changes: r.changes, last_row_id: Number(r.lastInsertRowid) } };
        },
        _run: () => db.prepare(text).run(...args),
      };
      return self;
    },
    async batch(stmts) {
      const out = [];
      for (const s of stmts) out.push(await s.all().catch(() => s.run()));
      return out;
    },
  };
}

const db = new DatabaseSync(":memory:");
for (const f of ["schema.sql", "schema-portals.sql", "schema-outbox.sql", "schema-mail.sql", "schema-intros.sql", "schema-replies.sql", "schema-umbrella.sql", "schema-attach.sql", "schema-learning.sql", "schema-richtext.sql"]) {
  const sql = fs.readFileSync(REPO + f, "utf8").replace(/--.*$/gm, "");
  for (const stmt of sql.split(";").map((s) => s.trim()).filter(Boolean)) {
    try {
      db.exec(stmt);
    } catch (e) {
      if (!/duplicate column/i.test(e.message)) throw new Error(`${f}: ${e.message}\n  ${stmt.slice(0, 100)}`);
    }
  }
}

// ---- load the Worker's functions -------------------------------------------
const src = fs.readFileSync(REPO + "src/worker.js", "utf8").replace("export default", "const _u =");
const wk = new Function(
  "crypto",
  `${src}\nreturn { personKey, setIntroState, projectConnection, projectDealStage, ensurePortal,
     absorbAnswers, absorbPromises, queueOutbox, introRank, INTRO_FLOW, ANSWER_TO_INTRO, ANSWER_TO_CONN, priorIntroSend, GONE_STATES,
     orgKey, orgFromName, bareName, mergedKey, umbrellaFor, loadMerges, portalBoardIds, umbrellaMembers,
     recordGeneration, markEdited, loadLearning, EXAMPLE_CAP, worker: _u };`
)(require("node:crypto").webcrypto);

const env = { DB: makeDB(db) };
// These legacy workflow tests seed historical queue rows; new intro dispatch must
// use exact review/approval and is covered end-to-end by fundraising-safety.test.js.
async function seedHistoricalIntro(msg) {
  const q = await wk.queueOutbox(env, { ...msg, kind: "ask" }, "fixture-only");
  db.prepare("UPDATE outbox SET kind='intro' WHERE id=?").run(q.id);
  return q;
}

let fails = 0;
const check = (name, ok, detail) => {
  console.log((ok ? "PASS  " : "FAIL  ") + name + (ok ? "" : "\n      " + detail));
  if (!ok) fails++;
};
const dealData = (id) => JSON.parse(db.prepare("SELECT data FROM deals WHERE id=?").get(id).data || "{}");
const intro = (deal, who) => db.prepare("SELECT * FROM intros WHERE deal_id=? AND connector_key=?").get(deal, wk.personKey(who));

(async () => {
  // ---- personKey ----
  check("a parenthetical firm does not split a person", wk.personKey("Zak Slayback(1517 Fund)") === wk.personKey("Zak Slayback"), wk.personKey("Zak Slayback(1517 Fund)"));
  check("spacing and case do not split a person", wk.personKey("  danielle   STRACHMAN ") === wk.personKey("Danielle Strachman"), "");
  check("punctuation does not split a person", wk.personKey("Sean O'Brien") === wk.personKey("Sean OBrien"), "");
  check("accents do not split a person", wk.personKey("Renée Lam") === wk.personKey("Renee Lam"), wk.personKey("Renée Lam"));
  check("different people stay different", wk.personKey("Zak Slayback") !== wk.personKey("Danielle Strachman"), "");

  // ---- seed: a firm in the pipeline, and a connector with a board ----
  db.prepare("INSERT INTO deals (id, stage, notes, data, ts, updated_by, updated_at) VALUES ('sugar','submitted','','{}',1,'sean',1)").run();
  db.prepare("INSERT INTO deals (id, stage, notes, data, ts, updated_by, updated_at) VALUES ('interplay','submitted','','{}',1,'sean',1)").run();
  db.prepare(
    "INSERT INTO portals (token,pin,email,name,display,org,intro,created_by,created_at) VALUES ('tok','111111','earnest@ps.vc','Earnest Sweat','Earnest Sweat','Public School','','sean',1)"
  ).run();
  const investors = [
    { id: "sugar", firm: "Sugar Capital" },
    { id: "interplay", firm: "Interplay" },
  ];

  // ---- 1. they answer on their board ----
  await wk.absorbAnswers(
    env,
    { token: "tok", name: "Earnest Sweat", display: "Earnest Sweat" },
    [
      { id: "sugar", status: "can_intro", note: "happy to, I know Brian" },
      { id: "interplay", status: "pass", note: "" },
    ],
    investors,
    Date.now()
  );
  const s1 = intro("sugar", "Earnest Sweat");
  check("saying yes creates the intro record", !!s1, "no row");
  check("the record starts at agreed", s1 && s1.state === "agreed", s1 && s1.state);
  check("agreeing is timestamped", s1 && s1.agreed_at > 0, "");
  check("their note is kept", s1 && s1.note === "happy to, I know Brian", s1 && s1.note);
  check("the connection lands on the deal with no button pressed", (dealData("sugar").connections || []).length === 1, JSON.stringify(dealData("sugar")));
  check("the connection reads Owes you", (dealData("sugar").connections || [])[0]?.status === "promised", JSON.stringify(dealData("sugar").connections));
  const p1 = intro("interplay", "Earnest Sweat");
  check("a pass is recorded as declined", p1 && p1.state === "declined", p1 && p1.state);
  check("a pass writes no connection", !(dealData("interplay").connections || []).length, JSON.stringify(dealData("interplay")));

  // ---- 2. the same answer arriving twice changes nothing ----
  await wk.absorbAnswers(env, { token: "tok", name: "Earnest Sweat", display: "Earnest Sweat" }, [{ id: "sugar", status: "can_intro", note: "" }], investors, Date.now());
  check("re-answering does not duplicate the record", db.prepare("SELECT count(*) n FROM intros WHERE deal_id='sugar'").get().n === 1, "");

  // ---- 3. a draft is written ----
  await wk.setIntroState(env, { dealId: "sugar", connector: "Earnest Sweat", state: "drafted", subject: "Brian — intro to Sean?", body: "Hi Earnest,...", actor: "sean" });
  check("drafting advances the record", intro("sugar", "Earnest Sweat").state === "drafted", "");
  check("the draft is held on the record", intro("sugar", "Earnest Sweat").subject === "Brian — intro to Sean?", "");

  // ---- 3b. closing the composer keeps the draft, files and all ----
  // What /api/intro/draft does: the same call the queue makes, minus the queue.
  const deck = JSON.stringify([{ id: 1, name: "ReRoute seed deck.pdf", mime: "application/pdf", size: 900000 }]);
  await wk.setIntroState(env, {
    dealId: "sugar", connector: "Earnest Sweat", state: "drafted",
    subject: "Brian — intro to Sean?", body: "Hi Earnest, second pass...", attachments: deck, actor: "sean",
  });
  check("a re-saved draft keeps the newer body", /second pass/.test(intro("sugar", "Earnest Sweat").body), intro("sugar", "Earnest Sweat").body);
  check("and remembers what was attached to it", intro("sugar", "Earnest Sweat").attachments === deck, intro("sugar", "Earnest Sweat").attachments);

  // ---- 4. it is queued, scheduled for later ----
  await wk.setIntroState(env, { dealId: "sugar", connector: "Earnest Sweat", state: "scheduled", actor: "sean" });
  const row = intro("sugar", "Earnest Sweat");
  const q = await seedHistoricalIntro({ token: "tok", to: "earnest@ps.vc", toName: "Earnest Sweat", cc: ["zak@1517fund.com"], subject: "s", body: "b", kind: "intro", deal_id: "sugar", introId: row.id, sendAfter: Date.now() + 864e5 });
  db.prepare("UPDATE intros SET outbox_id=? WHERE id=?").run(q.id, row.id);
  check("the message points back at the intro", db.prepare("SELECT intro_id FROM outbox WHERE id=?").get(q.id).intro_id === row.id, "");
  check("the deal has not moved yet", db.prepare("SELECT stage FROM deals WHERE id='sugar'").get().stage === "submitted", "");

  // ---- 5. the mailer reports it sent ----
  await wk.setIntroState(env, { dealId: "sugar", connector: "Earnest Sweat", state: "sent", outboxId: q.id, actor: "mailer" });
  await wk.projectDealStage(env, "sugar", "Sugar Capital", "mailer");
  check("sending advances the record", intro("sugar", "Earnest Sweat").state === "sent", "");
  check("sending advances the DEAL to Intro sent", db.prepare("SELECT stage FROM deals WHERE id='sugar'").get().stage === "intro", db.prepare("SELECT stage FROM deals WHERE id='sugar'").get().stage);
  check("the advance is in the activity log", db.prepare("SELECT count(*) n FROM log WHERE id='sugar' AND type='advance'").get().n === 1, "");

  // ---- 6. the flow guard ----
  await wk.setIntroState(env, { dealId: "sugar", connector: "Earnest Sweat", state: "landed", actor: "sean" });
  await wk.setIntroState(env, { dealId: "sugar", connector: "Earnest Sweat", state: "sent", actor: "mailer" });
  check("a late automatic signal cannot drag a landed intro backwards", intro("sugar", "Earnest Sweat").state === "landed", intro("sugar", "Earnest Sweat").state);
  await wk.setIntroState(env, { dealId: "sugar", connector: "Earnest Sweat", state: "agreed", actor: "sean", force: true });
  check("a person can correct it by hand", intro("sugar", "Earnest Sweat").state === "agreed", "");
  check("an earlier timestamp is not overwritten", intro("sugar", "Earnest Sweat").landed_at > 0, "");

  // ---- 6b. a nudge cannot overwrite the email it follows ----
  // The composer saves a draft on close; if that save reached a record already
  // sent, closing a nudge would replace the sent email's own subject and body.
  await wk.setIntroState(env, { dealId: "sugar", connector: "Earnest Sweat", state: "sent", actor: "mailer", force: true });
  const before6b = intro("sugar", "Earnest Sweat");
  await wk.setIntroState(env, { dealId: "sugar", connector: "Earnest Sweat", state: "drafted", subject: "nudge?", body: "still keen", actor: "sean" });
  const after6b = intro("sugar", "Earnest Sweat");
  check("a draft save on a sent intro is refused", after6b.state === "sent" && after6b.subject === before6b.subject, `${after6b.state} / ${after6b.subject}`);

  // ---- 6c. one intro, one email ----
  // The bug this exists for: nothing stopped the send route queueing a second
  // email for the same pair. The state machine above quietly refused to move the
  // record backwards, so the second send looked like a no-op on the record while
  // a second message went out to a real person.
  const gone6c = await wk.priorIntroSend(env, "sugar", wk.personKey("Earnest Sweat"));
  check("a sent intro blocks a second send", !!gone6c, "not blocked");
  check("and says which state blocked it", gone6c && gone6c.state === "sent", gone6c && gone6c.state);
  check("legacy pair lookup alone does not block a different connector (new firm reservation must)", !(await wk.priorIntroSend(env, "sugar", wk.personKey("Zak Slayback"))), "wrongly blocked");
  check("nor the same person on a different firm", !(await wk.priorIntroSend(env, "interplay", wk.personKey("Earnest Sweat"))), "wrongly blocked");

  // A message still sitting in the queue counts too: that is the double-click
  // case, where nothing has been marked sent anywhere yet.
  db.prepare("INSERT INTO deals (id, stage, notes, data, ts, updated_by, updated_at) VALUES ('equal2','submitted','','{}',1,'sean',1)").run();
  await wk.setIntroState(env, { dealId: "equal2", connector: "Earnest Sweat", state: "scheduled", actor: "sean" });
  const r6c = intro("equal2", "Earnest Sweat");
  check("a scheduled intro with nothing queued does not block", !(await wk.priorIntroSend(env, "equal2", wk.personKey("Earnest Sweat"))), "wrongly blocked");
  const q6c = await seedHistoricalIntro({ token: "tok", to: "earnest@ps.vc", toName: "Earnest Sweat", subject: "s", body: "b", kind: "intro", deal_id: "equal2", introId: r6c.id, sendAfter: Date.now() + 864e5 });
  db.prepare("UPDATE intros SET outbox_id=? WHERE id=?").run(q6c.id, r6c.id);
  const waiting6c = await wk.priorIntroSend(env, "equal2", wk.personKey("Earnest Sweat"));
  check("a message waiting in the queue blocks a second send", !!waiting6c && waiting6c.queued === true, JSON.stringify(waiting6c));

  // ...and a failed one does not. Rewriting a send that never arrived is the
  // point of the queue, and refusing it would strand the intro.
  db.prepare("UPDATE outbox SET failed_at=?, error='mailbox full' WHERE id=?").run(Date.now(), q6c.id);
  check("a failed send does not block a rewrite", !(await wk.priorIntroSend(env, "equal2", wk.personKey("Earnest Sweat"))), "wrongly blocked after a failure");

  // ---- 7. a second connector on the same firm ----
  await wk.setIntroState(env, { dealId: "sugar", connector: "Zak Slayback(1517 Fund)", state: "agreed", actor: "sean" });
  check("alternative connector offers remain preserved as history", db.prepare("SELECT count(*) n FROM intros WHERE deal_id='sugar'").get().n === 2, "");
  check("the same person written differently is not a second row", intro("sugar", "Zak Slayback") && intro("sugar", "Zak Slayback").connector === "Zak Slayback(1517 Fund)", "");

  // ---- 8. promising in the drawer mints an account ----
  const before = db.prepare("SELECT count(*) n FROM portals").get().n;
  await wk.absorbPromises(env, { interplay: { connections: [{ name: "Danielle Strachman (1517 Fund)", status: "promised", note: "will send Monday" }] } }, "sean");
  const after = db.prepare("SELECT count(*) n FROM portals").get().n;
  check("promising someone new mints their account", after === before + 1, `${before} -> ${after}`);
  const di = intro("interplay", "Danielle Strachman");
  check("promising creates the intro at agreed", di && di.state === "agreed", di && di.state);
  check("the new account is linked to the intro", di && di.token && di.token.length === 32, di && di.token);
  const pin = db.prepare("SELECT pin FROM portals WHERE token=?").get(di.token).pin;
  check("the account has a usable PIN", /^\d{6}$/.test(pin), pin);

  // ---- 9. it does not re-mint or re-write on every save ----
  const n2 = db.prepare("SELECT count(*) n FROM portals").get().n;
  await wk.absorbPromises(env, { interplay: { connections: [{ name: "Danielle Strachman (1517 Fund)", status: "promised" }] } }, "sean");
  check("saving again mints nothing new", db.prepare("SELECT count(*) n FROM portals").get().n === n2, "");
  check("saving again does not reset a later state", intro("interplay", "Danielle Strachman").state === "agreed", "");

  // ---- 10. an existing person is reused, not duplicated ----
  const pc = db.prepare("SELECT count(*) n FROM portals").get().n;
  await wk.ensurePortal(env, "earnest sweat", { actor: "sean" });
  check("an existing account is found despite different casing", db.prepare("SELECT count(*) n FROM portals").get().n === pc, "");

  // ---- 11. umbrellas: the real 1517 mess from the live database ----
  // Five connector entries, four humans, one firm. Names verbatim, including the
  // trailing spaces and the missing space in "Slayback(1517".
  const NAMES = [
    "Zak Slayback(1517 Fund)",
    "Danielle Strachman (1517 Fund)",
    "Danielle Strachman (1517 Fund) ",
    "Nick Arnett (1517) ",
    "Stacey  (1517 Fund)",
    "Stacy (1517 Fund) ",
  ];
  check("a firm with and without its suffix is one umbrella", wk.orgKey("1517") === wk.orgKey("1517 Fund"), `${wk.orgKey("1517")} vs ${wk.orgKey("1517 Fund")}`);
  check("Ventures/Capital/Partners do not split a firm", wk.orgKey("Foo Ventures") === wk.orgKey("Foo Capital"), "");
  check("different firms stay different", wk.orgKey("1517 Fund") !== wk.orgKey("500 Global"), "");
  check("a firm of only noise words keeps its identity", wk.orgKey("The Fund") !== "", wk.orgKey("The Fund"));
  check("the person is readable without the firm", wk.bareName("Zak Slayback(1517 Fund)") === "Zak Slayback", wk.bareName("Zak Slayback(1517 Fund)"));

  const mg = await wk.loadMerges(env);
  check("the seeded alias is loaded", mg.alias.get("stacy") === "stacey", JSON.stringify([...mg.alias]));
  check("Stacy and Stacey are one person", wk.mergedKey("Stacy (1517 Fund) ", mg) === wk.mergedKey("Stacey  (1517 Fund)", mg), "");
  const umbs = new Set(NAMES.map((n) => wk.umbrellaFor(n, mg)));
  check("all five entries land under one umbrella", umbs.size === 1, JSON.stringify([...umbs]));
  const people = new Set(NAMES.map((n) => wk.mergedKey(n, mg)));
  check("five entries resolve to four people", people.size === 4, JSON.stringify([...people]));
  check("someone with no firm has no umbrella", wk.umbrellaFor("Earnest Sweat", mg) === "", wk.umbrellaFor("Earnest Sweat", mg));

  // Put the 1517 people on deals the way the live database has them.
  const firms = ["sugar", "interplay", "vinyl", "commerce", "greylock"];
  for (const f of firms.slice(2)) db.prepare("INSERT INTO deals (id,stage,notes,data,ts,updated_by,updated_at) VALUES (?,'submitted','','{}',1,'sean',1)").run(f);
  const put = (deal, who) => {
    const row = db.prepare("SELECT data FROM deals WHERE id=?").get(deal);
    const d = JSON.parse(row.data || "{}");
    d.connections = d.connections || [];
    d.connections.push({ name: who, relation: "1517", strength: "medium", note: "" });
    db.prepare("UPDATE deals SET data=? WHERE id=?").run(JSON.stringify(d), deal);
  };
  put("sugar", "Zak Slayback(1517 Fund)");
  put("interplay", "Danielle Strachman (1517 Fund) ");
  put("vinyl", "Nick Arnett (1517) ");
  put("commerce", "Stacey  (1517 Fund)");
  put("greylock", "Stacy (1517 Fund) ");

  db.prepare("INSERT INTO portals (token,pin,email,name,display,org,intro,umbrella,created_by,created_at) VALUES ('u1','222222','','1517 Fund','1517 Fund','1517 Fund','','1517 Fund','sean',1)").run();
  const umbrellaPortal = { token: "u1", name: "1517 Fund", umbrella: "1517 Fund" };
  const board = await wk.portalBoardIds(env, umbrellaPortal, mg);
  check("one firm board pools every member's firms", board.size === 5, `${board.size}: ${[...board]}`);
  for (const f of firms) if (!board.has(f)) check(`the board includes ${f}`, false, [...board].join(","));

  const solo = { token: "s1", name: "Zak Slayback(1517 Fund)", umbrella: "" };
  db.prepare("INSERT INTO portals (token,pin,email,name,display,org,intro,umbrella,created_by,created_at) VALUES ('s1','333333','','Zak Slayback(1517 Fund)','Zak','1517','','','sean',1)").run();
  const zakBoard = await wk.portalBoardIds(env, solo, mg);
  check("a personal board still shows only that person's firms", zakBoard.size === 1 && zakBoard.has("sugar"), [...zakBoard].join(","));

  const members = await wk.umbrellaMembers(env, "1517 Fund", mg);
  check("the shared board offers four people to answer as", members.length === 4, JSON.stringify(members.map((m) => m.name)));
  check("Stacey appears once, under her canonical name", members.filter((m) => /stac/i.test(m.name)).length === 1, JSON.stringify(members.map((m) => m.name)));
  check("the merged name uses the label from the merge", members.some((m) => m.name === "Stacey"), JSON.stringify(members.map((m) => m.name)));
  check("Stacey's two spellings count as two firms", (members.find((m) => m.name === "Stacey") || {}).firms === 2, JSON.stringify(members));

  // ---- 12. an umbrella board is the account for everyone under it ----
  const before2 = db.prepare("SELECT count(*) n FROM portals").get().n;
  const got = await wk.ensurePortal(env, "Nick Arnett (1517) ", { actor: "sean", merges: mg });
  check("a member with no personal link gets the firm board", got && got.token === "u1", JSON.stringify(got));
  check("no second link is minted beside the firm board", db.prepare("SELECT count(*) n FROM portals").get().n === before2, "");

  // ---- 13. a pass on a shared firm board belongs to the person, not the firm ----
  // The claim's portal is named after the firm, so recording the pass from
  // p.name filed it against "1517 Fund", which matches no connection. The firm
  // then looked like it still had a warm path that nobody had actually offered.
  db.prepare("INSERT INTO portal_claims (token,deal_id,status,note,ts,accepted,by_name) VALUES ('u1','vinyl','pass','',?,0,'Nick Arnett')").run(Date.now());
  const attributed = db.prepare(
    `SELECT c.deal_id, c.status, COALESCE(NULLIF(c.by_name, ''), p.name) AS name
     FROM portal_claims c JOIN portals p ON p.token = c.token WHERE c.deal_id = 'vinyl'`
  ).get();
  check("a pass on a firm board is recorded against the member", attributed.name === "Nick Arnett", JSON.stringify(attributed));
  check("and that name matches the connection on the deal",
    wk.personKey(attributed.name) === wk.personKey("Nick Arnett (1517) "), wk.personKey(attributed.name));
  // A personal board still falls back to the portal's own name.
  db.prepare("INSERT INTO portal_claims (token,deal_id,status,note,ts,accepted,by_name) VALUES ('s1','sugar','pass','',?,0,'')").run(Date.now());
  const solo2 = db.prepare(
    `SELECT COALESCE(NULLIF(c.by_name, ''), p.name) AS name
     FROM portal_claims c JOIN portals p ON p.token = c.token WHERE c.token = 's1' AND c.deal_id = 'sugar'`
  ).get();
  check("a personal board still attributes to that person", solo2.name === "Zak Slayback(1517 Fund)", JSON.stringify(solo2));

  // ---- 14. a confirmed merge reaches the intro board, not just the panel ----
  // Intro rows were keyed on the raw name, so merging Stacy into Stacey fixed
  // the Firms panel and left her as two rows on the board she is actually
  // worked from.
  await wk.setIntroState(env, { dealId: "commerce", connector: "Stacey  (1517 Fund)", state: "agreed", actor: "sean", merges: mg });
  await wk.setIntroState(env, { dealId: "commerce", connector: "Stacy (1517 Fund) ", state: "drafted", actor: "sean", merges: mg });
  const stac = db.prepare("SELECT * FROM intros WHERE deal_id='commerce'").all();
  check("both spellings write to one intro record", stac.length === 1, JSON.stringify(stac.map((r) => r.connector_key)));
  check("and it advanced rather than forking", stac[0] && stac[0].state === "drafted", stac[0] && stac[0].state);
  check("the record is filed under the canonical key", stac[0] && stac[0].connector_key === "stacey", stac[0] && stac[0].connector_key);
  // Someone with no alias is untouched by any of this.
  await wk.setIntroState(env, { dealId: "greylock", connector: "Zak Slayback(1517 Fund)", state: "agreed", actor: "sean", merges: mg });
  const zak = db.prepare("SELECT connector_key FROM intros WHERE deal_id='greylock'").get();
  check("an unmerged person keeps their own key", zak.connector_key === "zak slayback", JSON.stringify(zak));

  // ---- 15. correcting who someone is ----
  // "Miguel" with no surname, or a name that turned out to be the wrong person.
  // The rename has to reach every place the name is stored, and merging onto
  // someone already on the deal must not leave them listed twice.
  const rename = (from, to) => {
    const fromKey = wk.personKey(from), toKey = wk.personKey(to);
    for (const r of db.prepare("SELECT id, data FROM deals").all()) {
      const extra = JSON.parse(r.data || "{}");
      const conns = extra.connections;
      if (!Array.isArray(conns) || !conns.some((c) => c && c.name && wk.personKey(c.name) === fromKey)) continue;
      const seen = new Map();
      for (const c of conns) {
        if (!c || !c.name) continue;
        const name = wk.personKey(c.name) === fromKey ? to : c.name;
        const worth = (x) => (x.status ? 2 : 0) + (x.note ? 1 : 0) + (x.relation ? 1 : 0);
        const prev = seen.get(wk.personKey(name));
        if (!prev || worth(c) > worth(prev)) seen.set(wk.personKey(name), { ...c, name });
      }
      extra.connections = [...seen.values()];
      db.prepare("UPDATE deals SET data=? WHERE id=?").run(JSON.stringify(extra), r.id);
    }
    return { fromKey, toKey };
  };

  db.prepare("INSERT INTO deals (id,stage,notes,data,ts,updated_by,updated_at) VALUES ('equal','submitted','','{}',1,'sean',1)").run();
  const setConns = (id, arr) => db.prepare("UPDATE deals SET data=? WHERE id=?").run(JSON.stringify({ connections: arr }), id);
  setConns("equal", [{ name: "Miguel", relation: "friend", note: "knows the team" }]);
  rename("Miguel", "Miguel Santos (Acme Ventures)");
  const fixed = JSON.parse(db.prepare("SELECT data FROM deals WHERE id='equal'").get().data).connections;
  check("a partial name is corrected on the deal", fixed[0].name === "Miguel Santos (Acme Ventures)", JSON.stringify(fixed));
  check("and everything else on that connection survives", fixed[0].note === "knows the team" && fixed[0].relation === "friend", JSON.stringify(fixed[0]));

  // Renaming onto someone already on the deal is a merge, not a duplicate.
  setConns("equal", [
    { name: "Wrong Person", relation: "", note: "" },
    { name: "Mario Ruiz (Infinity Ventures)", status: "promised", note: "will send Monday" },
  ]);
  rename("Wrong Person", "Mario Ruiz (Infinity Ventures)");
  const merged = JSON.parse(db.prepare("SELECT data FROM deals WHERE id='equal'").get().data).connections;
  check("renaming onto an existing person does not duplicate them", merged.length === 1, JSON.stringify(merged.map((c) => c.name)));
  check("and the richer entry is the one kept", merged[0].note === "will send Monday" && merged[0].status === "promised", JSON.stringify(merged[0]));

  // The intro record keyed by the old name follows, and collides safely.
  await wk.setIntroState(env, { dealId: "equal", connector: "Old Name", state: "agreed", actor: "sean", merges: mg });
  const oldIntro = db.prepare("SELECT id FROM intros WHERE deal_id='equal' AND connector_key=?").get(wk.personKey("Old Name"));
  check("an intro exists under the old name", !!oldIntro, "none");
  db.prepare("UPDATE intros SET connector=?, connector_key=? WHERE id=?").run("New Name", wk.personKey("New Name"), oldIntro.id);
  const newIntro = db.prepare("SELECT connector FROM intros WHERE deal_id='equal' AND connector_key=?").get(wk.personKey("New Name"));
  check("and it moves to the corrected name", newIntro && newIntro.connector === "New Name", JSON.stringify(newIntro));
  check("with nothing left behind under the old one", !db.prepare("SELECT id FROM intros WHERE connector_key=?").get(wk.personKey("Old Name")), "still there");

  // ---- what the model wrote, kept beside what Sean sent ----
  //
  // The pair is the whole point: before schema-learning.sql the composer's save
  // landed in the same two columns the draft was in, so every sent email had
  // lost the draft it came from. These check that the half nobody is allowed to
  // overwrite really is not overwritten, in each of the four ways it could be.
  const L = (who) => intro("lrn", who);
  await wk.setIntroState(env, { dealId: "lrn", connector: "Nina Ray", state: "drafted", subject: "S", body: "the model's version", actor: "sean" });
  await wk.recordGeneration(env, "lrn", "Nina Ray", { subject: "S", body: "the model's version" });
  check("the generated draft is recorded", L("Nina Ray").gen_body === "the model's version", L("Nina Ray").gen_body);
  check("an untouched draft is not marked edited", L("Nina Ray").edited_at === 0, String(L("Nina Ray").edited_at));

  // He rewrites it and the composer saves. This is the write that used to
  // destroy the draft.
  await wk.setIntroState(env, { dealId: "lrn", connector: "Nina Ray", state: "drafted", subject: "S", body: "what Sean actually wrote", actor: "sean" });
  await wk.markEdited(env, "lrn", "Nina Ray");
  check("his edit is what the record now says", L("Nina Ray").body === "what Sean actually wrote", L("Nina Ray").body);
  check("and the draft it came from survives it", L("Nina Ray").gen_body === "the model's version", L("Nina Ray").gen_body);
  check("the edit is stamped", L("Nina Ray").edited_at > 0, "");

  // Drafting it again before sending replaces the draft: the pair has to be the
  // version he actually edited, not the first one he threw away.
  const firstEdit = L("Nina Ray").edited_at;
  await wk.recordGeneration(env, "lrn", "Nina Ray", { subject: "S", body: "a second attempt" });
  check("regenerating before sending replaces the draft", L("Nina Ray").gen_body === "a second attempt", L("Nina Ray").gen_body);
  await wk.markEdited(env, "lrn", "Nina Ray");
  check("and the first edit keeps its timestamp", L("Nina Ray").edited_at === firstEdit, "restamped");

  // Queued, then sent. From here the draft is a fact about something that
  // happened and nothing may touch it.
  await wk.setIntroState(env, { dealId: "lrn", connector: "Nina Ray", state: "scheduled", actor: "sean" });
  db.prepare("UPDATE intros SET outbox_id = 99 WHERE deal_id='lrn'").run();
  await wk.recordGeneration(env, "lrn", "Nina Ray", { subject: "S", body: "too late" });
  check("a queued intro's draft is frozen", L("Nina Ray").gen_body === "a second attempt", L("Nina Ray").gen_body);
  await wk.setIntroState(env, { dealId: "lrn", connector: "Nina Ray", state: "sent", actor: "sean" });
  await wk.recordGeneration(env, "lrn", "Nina Ray", { subject: "S", body: "far too late" });
  check("and a sent intro's draft is frozen", L("Nina Ray").gen_body === "a second attempt", L("Nina Ray").gen_body);

  // ---- what reaches the prompt ----
  const learned1 = await wk.loadLearning(env, () => "Sugar Capital");
  check("a sent email becomes an example", learned1.examples.some((e) => e.to === "Nina Ray"), JSON.stringify(learned1.examples));
  check("the example is what he sent, not what was drafted", learned1.examples[0].body === "what Sean actually wrote", learned1.examples[0].body);
  check("the example knows the firm it was about", learned1.examples[0].firm === "Sugar Capital", learned1.examples[0].firm);
  check("and knows a model drafted it", learned1.examples[0].own === false, JSON.stringify(learned1.examples[0]));
  check("with no rules until the pass has run", learned1.rules === "", learned1.rules);

  // An email Sean wrote from scratch has no draft behind it, and says so.
  await wk.setIntroState(env, { dealId: "lrn2", connector: "Tom Vale", state: "sent", subject: "S2", body: "written by hand", actor: "sean" });
  db.prepare("UPDATE intros SET sent_at = ? WHERE deal_id='lrn2'").run(Date.now() + 1000);
  const learned2 = await wk.loadLearning(env, () => "");
  check("an email he wrote himself is an example too", learned2.examples.some((e) => e.body === "written by hand"), JSON.stringify(learned2.examples));
  check("and is marked as his own", learned2.examples.find((e) => e.body === "written by hand").own === true, "");

  // Struck out in the Learning panel: gone from the prompt, still on the record.
  db.prepare("UPDATE intros SET teach = 0 WHERE deal_id='lrn2'").run();
  const learned3 = await wk.loadLearning(env, () => "");
  check("striking an example takes it out of the prompt", !learned3.examples.some((e) => e.body === "written by hand"), JSON.stringify(learned3.examples));
  check("without deleting the email", !!db.prepare("SELECT id FROM intros WHERE deal_id='lrn2'").get(), "gone");

  // A draft that never went out teaches nothing: feeding the model its own
  // unsent work back is how a voice becomes an echo of itself.
  await wk.setIntroState(env, { dealId: "lrn3", connector: "Ada Cole", state: "drafted", subject: "S3", body: "never sent", actor: "sean" });
  const learned4 = await wk.loadLearning(env, () => "");
  check("an unsent draft is not an example", !learned4.examples.some((e) => e.body === "never sent"), JSON.stringify(learned4.examples));

  // The cap holds however many are sitting there.
  for (let i = 0; i < 6; i++) {
    await wk.setIntroState(env, { dealId: "cap" + i, connector: "Cap Person " + i, state: "sent", subject: "c", body: "capped " + i, actor: "sean" });
    db.prepare("UPDATE intros SET sent_at = ? WHERE deal_id = ?").run(Date.now() + 2000 + i, "cap" + i);
  }
  const learned5 = await wk.loadLearning(env, () => "");
  check("no more than the cap reaches the prompt", learned5.examples.length === wk.EXAMPLE_CAP, String(learned5.examples.length));
  check("and they are the most recent ones", learned5.examples[0].body === "capped 5", learned5.examples[0].body);

  // The active rules, once a pass has written some.
  db.prepare("INSERT INTO voice_rules (rules, pairs, built_at, built_by, active) VALUES ('- older rule', 3, 1, 'sean', 0)").run();
  db.prepare("INSERT INTO voice_rules (rules, pairs, built_at, built_by, active) VALUES ('- do not close with a pleasantry', 12, 2, 'sean', 1)").run();
  const learned6 = await wk.loadLearning(env, () => "");
  check("the live rules reach the prompt", learned6.rules === "- do not close with a pleasantry", learned6.rules);
  check("and a retired pass does not", !learned6.rules.includes("older rule"), learned6.rules);

  // A mixed guest request must not bypass assignment checks through the
  // downstream intro projection or pipeline-routing steps.
  const guestToken = 'abcdef0123456789abcdef0123456789';
  db.prepare("INSERT INTO portals (token,pin,name,display,created_by,created_at) VALUES (?,'','Mario Test','Mario Test','sean',1)").run(guestToken);
  const scopedInvestors = ['scope-yes','scope-hidden','scope-research','scope-backer'].map(id=>({id,firm:id}));
  for (const v of scopedInvestors) {
    const connections = v.id==='scope-hidden' ? [] : [{name:'Mario Test',relation:v.id==='scope-research'?'intro path':'requested'}];
    db.prepare("INSERT INTO deals (id,stage,notes,data,ts,updated_by,updated_at) VALUES (?,'submitted','PRIVATE',?,1,'sean',1)")
      .run(v.id,JSON.stringify({connections,needIntro:true,backer:v.id==='scope-backer'}));
  }
  env.ASSETS = {fetch:async()=>new Response(JSON.stringify(scopedInvestors),{headers:{'content-type':'application/json'}})};
  const response = await wk.worker.fetch(new Request('https://example.test/api/p/claims',{
    method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({t:guestToken,
      rows:scopedInvestors.map(v=>({id:v.id,status:'can_intro',note:'Guest answer'}))})}),env);
  const ack = await response.json();
  check('mixed request saves assigned firm',response.status===200 && ack.saved.includes('scope-yes'),JSON.stringify(ack));
  for (const id of ['scope-hidden','scope-research','scope-backer']) {
    check(id+' has no unauthorized intro',!intro(id,'Mario Test'),JSON.stringify(intro(id,'Mario Test')));
    check(id+' retains its pipeline data',dealData(id).needIntro===true,JSON.stringify(dealData(id)));
    check(id+' has no unauthorized claim',!db.prepare('SELECT 1 FROM portal_claims WHERE token=? AND deal_id=?').get(guestToken,id),id);
  }
  check('only assigned firm is acknowledged',ack.saved.length===1,JSON.stringify(ack.saved));

  env.SESSION_SECRET='local-test-secret-only';
  const guestRead=(cookie='')=>wk.worker.fetch(new Request('https://example.test/api/p/data?t='+guestToken,{headers:{cookie}}),env);
  db.prepare('UPDATE portals SET pin=? WHERE token=?').run('123456',guestToken);
  const locked=await (await guestRead()).json();
  check('PIN-protected board requires unlock',locked.locked===true,JSON.stringify(locked));
  const unlock=await wk.worker.fetch(new Request('https://example.test/api/p/unlock',{
    method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({t:guestToken,pin:'123456'})}),env);
  const cookie=(unlock.headers.get('set-cookie')||'').split(';')[0];
  check('correct PIN issues an unlock cookie',unlock.status===200 && !!cookie, String(unlock.status));
  const payload=await (await guestRead(cookie)).json();
  check('guest payload includes only assigned investor',payload.investors?.length===1 && payload.investors[0].id==='scope-yes',JSON.stringify(payload.investors));
  check('guest payload excludes private deal notes',!JSON.stringify(payload).includes('PRIVATE'),JSON.stringify(payload));
  db.prepare('UPDATE portals SET pin=? WHERE token=?').run('654321',guestToken);
  check('PIN rotation invalidates old cookie',(await (await guestRead(cookie)).json()).locked===true,'old cookie accepted');
  db.prepare('UPDATE portals SET revoked=1 WHERE token=?').run(guestToken);
  check('revoked board is unavailable',(await guestRead(cookie)).status===404,'revoked board accepted');

  console.log(fails ? `\n${fails} FAILED` : "\nall green");
  process.exit(fails ? 1 : 0);
})().catch((e) => {
  console.error("threw:", e.stack);
  process.exit(1);
});
