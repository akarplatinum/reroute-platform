// The send queue: which messages are leaving now, which are held, and what the
// view says about each.
//
// The split is the whole feature, and it is arithmetic on a timestamp: one list
// came back from the Worker and the difference between "gone in forty seconds"
// and "gone on Monday" was a tag on a row. So the lanes, the buckets and the
// stall warning are driven here against fixtures, the same way the composer's
// briefing is. Functions are lifted from the page by name, never copied.
const fs = require("fs");
const path = require("path");
const html = fs.readFileSync(path.join(__dirname, "..", "public", "index.html"), "utf8");
const src = (html.match(/<script>([\s\S]*?)<\/script>/) || [])[1] || "";

let fails = 0;
const check = (name, ok, detail) => {
  console.log((ok ? "PASS  " : "FAIL  ") + name + (ok ? "" : "\n      " + (detail || "")));
  if (!ok) fails++;
};
const grab = (re, what) => {
  const m = src.match(re);
  if (!m) {
    check(`the page still defines ${what}`, false, "not found in public/index.html");
    process.exit(1);
  }
  return m[0];
};

const preamble = `
const OUTBOX=ENV.OUTBOX;
const vc=id=>ENV.byId[id]||null;
const fullTime=ts=>new Date(ts).toISOString();
const clipLine=()=>"";
`;
const parts = [
  grab(/const esc=[^\n]*/, "esc"),
  grab(/const KINDL=[^\n]*/, "KINDL"),
  grab(/const inFuture=[^\n]*/, "inFuture"),
  grab(/function queueLanes\(\)\{[\s\S]*?\n\}/, "queueLanes"),
  grab(/const STALL_MS=[^\n]*/, "STALL_MS"),
  grab(/const dueAt=[^\n]*/, "dueAt"),
  grab(/function queueHealth\(lanes\)\{[\s\S]*?\n\}/, "queueHealth"),
  grab(/function durWords\(ms\)\{[\s\S]*?\n\}/, "durWords"),
  grab(/function sinceOrUntil\(t\)\{[\s\S]*?\n\}/, "sinceOrUntil"),
  grab(/function whenBucket\(t\)\{[\s\S]*?\n\}/, "whenBucket"),
  grab(/function renderOutbox\(\)\{[\s\S]*?\n\}/, "renderOutbox"),
].join("\n");
const load = (ENV) =>
  new Function("ENV", `${preamble}\n${parts}\nreturn {queueLanes,queueHealth,renderOutbox,whenBucket,sinceOrUntil,dueAt};`)(ENV);

const MIN = 60000, HOUR = 36e5, DAY = 864e5;
const msg = (o) => Object.assign({ dispatch_state: "queued", dispatch_mode: "live", id: 1, to_email: "zak@1517fund.com", to_name: "Zak Slayback", cc: "", bcc: "", subject: "Chelsea, intro to Sean?", body: "Hi Zak,", kind: "intro", deal_id: "equal", send_after: 0, attachments: "", created_at: Date.now() - MIN }, o);
const env = (waiting, done) => ({ OUTBOX: { waiting, done: done || [], drain: 50, every: 60000 }, byId: { equal: { id: "equal", firm: "Equal Ventures" } } });

// ---- the split ----
{
  const wk = load(env([
    msg({ id: 1, send_after: 0 }),
    msg({ id: 2, send_after: Date.now() + 3 * HOUR }),
    msg({ id: 3, send_after: Date.now() - 5 * MIN }),      // a hold that has expired is due
  ]));
  const l = wk.queueLanes();
  check("a message with no hold is going out now", l.now.map((m) => m.id).includes(1), JSON.stringify(l.now.map((m) => m.id)));
  check("a hold in the past is going out now too", l.now.map((m) => m.id).includes(3), JSON.stringify(l.now.map((m) => m.id)));
  check("a hold in the future is scheduled", l.later.map((m) => m.id).join() === "2", JSON.stringify(l.later.map((m) => m.id)));
  check("the two lanes account for everything", l.now.length + l.later.length === 3, "");
}

// ---- ordering: each lane in the order it will actually happen ----
{
  const wk = load(env([
    msg({ id: 9, send_after: Date.now() + 2 * DAY }),
    msg({ id: 4, send_after: Date.now() + HOUR }),
    msg({ id: 7, send_after: 0 }),
    msg({ id: 2, send_after: 0 }),
  ]));
  const l = wk.queueLanes();
  check("the due lane is in the order the mailer takes it", l.now.map((m) => m.id).join() === "2,7", l.now.map((m) => m.id).join());
  check("the scheduled lane is soonest first", l.later.map((m) => m.id).join() === "4,9", l.later.map((m) => m.id).join());
}

// ---- sent and failed are separated: one needs you, the other does not ----
{
  const wk = load(env([], [
    msg({ id: 1, sent_at: Date.now() - HOUR }),
    msg({ id: 2, failed_at: Date.now() - HOUR, error: "mailbox full" }),
    msg({ id: 3, sent_at: Date.now() - 2 * DAY, replied_at: Date.now() - DAY, reply_from: "Zak <zak@1517fund.com>" }),
  ]));
  const l = wk.queueLanes();
  check("a failure is its own lane", l.failed.length === 1 && l.failed[0].id === 2, JSON.stringify(l.failed.map((m) => m.id)));
  check("sent and replied stay together", l.sent.length === 2, JSON.stringify(l.sent.map((m) => m.id)));
  const out = wk.renderOutbox();
  check("a failure is rendered first", out.indexOf("Failed") < out.indexOf("Going out now"), "");
  check("the failure reason is shown", out.includes("mailbox full"), "");
  check("a reply is called out", /replied/.test(out) && out.includes("Zak"), "");
  check("a failure offers a retry", out.includes("data-obretry"), "");
}

// ---- the stall warning ----
{
  const fresh = load(env([msg({ id: 1, created_at: Date.now() - MIN })]));
  check("a message due a minute ago is not a stall", fresh.queueHealth(fresh.queueLanes()) === "", "warned too early");
  const stuck = load(env([msg({ id: 1, created_at: Date.now() - 40 * MIN })]));
  const warn = stuck.queueHealth(stuck.queueLanes());
  check("nothing leaving for half an hour is a stall", /Nothing has left/.test(warn), warn.slice(0, 80));
  check("and it names the thing to check on the box", /reroute-mailer/.test(warn), "");
  check("the stall line reads as a duration, not a timestamp", /left for \d+ minutes</.test(warn), warn.slice(0, 120));
  // The bug this guards: a message written yesterday and held until this morning
  // is not a day overdue the second its hold expires.
  const held = load(env([msg({ id: 1, created_at: Date.now() - 2 * DAY, send_after: Date.now() - MIN })]));
  check("a long-held message is not read as a stall", held.queueHealth(held.queueLanes()) === "", "warned on an expired hold");
  const idle = load(env([], [msg({ id: 1, sent_at: Date.now() })]));
  check("an empty due lane never warns", idle.queueHealth(idle.queueLanes()) === "", "");
}

// ---- how the times read ----
{
  const wk = load(env([]));
  check("a time ahead reads as a wait", /^in /.test(wk.sinceOrUntil(Date.now() + 4 * MIN)), wk.sinceOrUntil(Date.now() + 4 * MIN));
  check("a time behind reads as an age", /ago$/.test(wk.sinceOrUntil(Date.now() - 4 * MIN)), wk.sinceOrUntil(Date.now() - 4 * MIN));
  check("minutes stay minutes", /minutes/.test(wk.sinceOrUntil(Date.now() + 40 * MIN)), wk.sinceOrUntil(Date.now() + 40 * MIN));
  check("hours become hours", /hours/.test(wk.sinceOrUntil(Date.now() + 5 * HOUR)), wk.sinceOrUntil(Date.now() + 5 * HOUR));
  check("a long wait becomes days", /days/.test(wk.sinceOrUntil(Date.now() + 4 * DAY)), wk.sinceOrUntil(Date.now() + 4 * DAY));
  const soon = new Date(Date.now() + 2 * HOUR);
  check("today is called today", wk.whenBucket(soon.getTime()) === (soon.toDateString() === new Date().toDateString() ? "Later today" : "Tomorrow"), wk.whenBucket(soon.getTime()));
  const t = new Date();
  t.setDate(t.getDate() + 1);
  t.setHours(9, 0, 0, 0);
  check("tomorrow is called tomorrow", wk.whenBucket(t.getTime()) === "Tomorrow", wk.whenBucket(t.getTime()));
  check("further out is a date, not a countdown", /\w/.test(wk.whenBucket(Date.now() + 20 * DAY)) && wk.whenBucket(Date.now() + 20 * DAY) !== "Tomorrow", "");
}

// ---- what the view offers on each lane ----
{
  const wk = load(env([
    msg({ id: 1, send_after: 0 }),
    msg({ id: 2, send_after: 0 }),
    msg({ id: 3, send_after: Date.now() + HOUR }),
    msg({ id: 4, send_after: Date.now() + 2 * DAY }),
  ]));
  const out = wk.renderOutbox();
  check("both lanes are drawn", /Going out now/.test(out) && /Scheduled/.test(out), "");
  check("the counts are on the strip", /2<\/div><div class="l">going out now/.test(out) && /2<\/div><div class="l">scheduled/.test(out), "");
  check("a due message can be held", out.includes("data-obhold"), "");
  check("a due message cannot be rescheduled from the row", !/data-obwhen="1"/.test(out), "reschedule offered on a due message");
  check("a scheduled message can be sent now", /data-obnow="3"/.test(out), "");
  check("a scheduled message can be moved", /data-obwhen="3"/.test(out), "");
  check("anything waiting can be cancelled", /data-obdel="1"/.test(out) && /data-obdel="3"/.test(out), "");
  check("both lanes offer their bulk action", out.includes("q-holdall") && out.includes("q-sendall"), "");
  check("the scheduled lane is grouped by day", (out.match(/class="qday"/g) || []).length === 2, String((out.match(/class="qday"/g) || []).length));
  check("what is queued can be read before it goes", /data-obpeek="1"/.test(out), "");
}

// ---- the drain is described in the box's own terms ----
{
  const many = [];
  for (let i = 1; i <= 60; i++) many.push(msg({ id: i, send_after: 0 }));
  const wk = load(env(many));
  const out = wk.renderOutbox();
  check("more than one drain's worth says so", /50 of these leave on the next drain/.test(out), "");
  check("and the overflow is labelled on the row", /drain after/.test(out), "");
  const small = load(env([msg({ id: 1 })]));
  check("one drain's worth says nothing extra", !/leave on the next drain/.test(small.renderOutbox()), "");
}

// ---- a single bulk action only appears when there is a batch ----
{
  const one = load(env([msg({ id: 1, send_after: 0 }), msg({ id: 2, send_after: Date.now() + HOUR })]));
  const out = one.renderOutbox();
  check("no bulk hold for a single message", !out.includes("q-holdall"), "");
  check("no bulk send for a single message", !out.includes("q-sendall"), "");
}

// ---- empty ----
{
  const wk = load(env([], []));
  check("an empty queue renders nothing at all", wk.renderOutbox() === "", "");
  const half = load(env([], [msg({ id: 1, sent_at: Date.now() })]));
  const out = half.renderOutbox();
  check("with only sent mail, both lanes still explain themselves", /Nothing due/.test(out) && /Nothing scheduled/.test(out), "");
}

// ---- a recipient's name is escaped, like everywhere else ----
{
  const wk = load(env([msg({ id: 1, to_name: '<img src=x onerror=1>', subject: "<script>" })]));
  const out = wk.renderOutbox();
  check("a name is escaped", !/<img/.test(out), out.slice(0, 200));
  check("so is a subject", !/<script>/.test(out.replace(/<script[^>]*>/g, "")), "");
}

console.log(fails ? `\n${fails} FAILED` : "\nall green");

// Safe dispatch evidence must not be presented as an imminent live send.
{
  const e=env([msg({dispatch_mode:"simulation",safety_intent_id:"fixture-intent"})]);
  const q=load(e);check("simulation is held outside live drain",q.queueLanes().now.length===0&&q.queueLanes().attention.length===1);
  check("simulation label is explicit",q.renderOutbox().includes("Simulation · queued"));
}
{
  const q=load(env([msg({dispatch_state:undefined,dispatch_mode:undefined})]));
  check("legacy rows require approval rather than pretending to drain",q.queueLanes().now.length===0&&q.renderOutbox().includes("Legacy message · approval required"));
}
{
  const q=load(env([msg({dispatch_state:"delivery_unknown",safety_intent_id:"uncertain-intent"})]));const rendered=q.renderOutbox();
  check("unknown delivery is a reconciliation state",q.queueLanes().attention.length===1&&rendered.includes("Delivery unknown · reconcile before retry"));
  check("unknown delivery has no automatic resend control",!rendered.includes("data-obretry")&&!rendered.includes("data-obnow"));
}
{
  const q=load(env([msg({safety_intent_id:"approved-intent"})]));
  check("approved payload does not offer unsupported hold or cancel buttons",!q.renderOutbox().includes("data-obhold")&&!q.renderOutbox().includes("data-obdel"));
}
{
  const e=env([]);e.OUTBOX.error="Database unavailable";const q=load(e);
  check("queue failure is unavailable rather than an empty queue",q.renderOutbox().includes("Database unavailable"));
}
process.exit(fails ? 1 : 0);
