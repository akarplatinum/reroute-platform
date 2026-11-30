// The briefing above the intro composer: who you are writing to, why the firm is
// worth spending their name on, and what not to do.
//
// The card is only as good as the reading behind it, and the reading is where it
// can be quietly wrong: a claim of "I know her" shown as an offer, four open asks
// with the same person counted as none, a firm on the cap table drafted as a
// pitch. So the two functions that do the reading are pulled out of the page and
// driven against fixtures shaped like the real records.
//
// They are lifted from public/index.html by name rather than duplicated here. If
// one is renamed or deleted, this file fails loudly instead of testing a copy.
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

// Everything the two functions touch, and nothing else. The stubs stand in for
// the page's own state so the fixtures are the only input.
const preamble = `
const vc=id=>ENV.byId[id]||null;
const isBacker=id=>ENV.backers.has(id);
const scoreColor=()=>"var(--score-4)";
const CRM=ENV.CRM, PORTALS=ENV.PORTALS, INTROS=ENV.INTROS;
`;
const parts = [
  grab(/const esc=[^\n]*/, "esc"),
  grab(/const personKeyJS=[\s\S]*?trim\(\);/, "personKeyJS"),
  grab(/function parseComp\([\s\S]*?\n\}/, "parseComp"),
  grab(/const PSTAT=[^\n]*/, "PSTAT"),
  grab(/const CSTAT=\{[^\n]*/, "CSTAT"),
  grab(/const fullTime=[^\n]*/, "fullTime"),
  grab(/function clipTxt\([\s\S]*?\n\}/, "clipTxt"),
  grab(/function introFacts\([\s\S]*?\n\}/, "introFacts"),
  grab(/const dsince=[^\n]*/, "dsince"),
  grab(/function introCautions\([\s\S]*?\n\}/, "introCautions"),
  grab(/const INTRO_NOTS=\[[\s\S]*?\];/, "INTRO_NOTS"),
  grab(/function introDossier\([\s\S]*?\n\}/, "introDossier"),
].join("\n");
const load = new Function("ENV", `${preamble}\n${parts}\nreturn {introFacts,introCautions,introDossier,INTRO_NOTS};`);

const DAY = 864e5;
const EQUAL = {
  id: "equal",
  firm: "Equal Ventures",
  hq: "New York, NY",
  fit_score: 96,
  check_size: "~$1.5M initial checks at seed",
  leads_rounds: true,
  stages: ["Pre-seed", "Seed"],
  thesis: "Commerce and supply chain in legacy industries.",
  fit_rationale: "Concentrated seed lead with an explicit retail-commerce thesis.",
  relevant_portfolio: ["Chord Commerce, composable commerce data for consumer brands"],
  conflicts: [],
  best_partner: { name: "Chelsea Zhang", title: "Partner", why_this_partner: "Leads retail and supply chain." },
};
// One person, one firm, one claim, and whatever else the case needs.
const env = (over) => {
  const e = {
    byId: { equal: EQUAL, x1: { id: "x1", firm: "Sugar Capital" }, x2: { id: "x2", firm: "Bling" } },
    backers: new Set(),
    CRM: { deals: { equal: { connections: [{ name: "Zak Slayback", relation: "My investor", strength: "strong" }] } } },
    PORTALS: {
      portals: [{ token: "t1", name: "Zak Slayback", display: "Zak Slayback", org: "1517 Fund", email: "zak@1517fund.com", views: 4, last_seen: Date.now() - 3 * DAY, revoked: 0, expires_at: 0 }],
      claims: [{ token: "t1", deal_id: "equal", status: "can_intro", note: "happy to ping Chelsea", ts: Date.now() - 5 * DAY }],
    },
    INTROS: { _loaded: true, intros: [{ deal_id: "equal", connector: "Zak Slayback", state: "agreed" }] },
  };
  return Object.assign(e, over || {});
};
const CTX = { dealId: "equal", token: "t1", name: "Zak Slayback", email: "zak@1517fund.com", nudge: false, files: [] };
// The cautions as one blob of text, which is how they are read on screen.
const cautions = (ENV, ctx) => {
  const wk = load(ENV);
  const c = Object.assign({}, CTX, ctx || {});
  return wk.introCautions(c, wk.introFacts(c)).map((w) => w.t).join("\n");
};
const hot = (ENV, ctx) => {
  const wk = load(ENV);
  const c = Object.assign({}, CTX, ctx || {});
  return wk.introCautions(c, wk.introFacts(c)).filter((w) => w.hot).length;
};

// ---- the clean case says nothing it does not have to ----
check("a clean ask raises no warning", cautions(env()) === "", cautions(env()));

// ---- what they actually said ----
const knows = env();
knows.PORTALS.claims[0].status = "already_know";
check("'I know them' is not read as an offer", /said they <b>know<\/b>/.test(cautions(knows)), cautions(knows));
check("and it is a hot one", hot(knows) === 1, String(hot(knows)));

const done = env();
done.PORTALS.claims[0].status = "done";
check("an intro they say is already made stops the ask", /Do not ask again/.test(cautions(done)), cautions(done));

// ---- the ask you already sent ----
const sent = env();
sent.INTROS.intros[0] = { deal_id: "equal", connector: "Zak Slayback", state: "sent", mail_sent_at: Date.now() - 9 * DAY };
check("an unanswered send points at a nudge", /sent this same ask 9 days ago/.test(cautions(sent)), cautions(sent));
check("and the nudge itself is not told to re-pitch", /reply in the thread[\s\S]*not re-pitch/.test(cautions(env(), { nudge: true })), cautions(env(), { nudge: true }));
check("the nudge does not also say to send a second email", !/A nudge in that thread/.test(cautions(sent, { nudge: true })), cautions(sent, { nudge: true }));

// ---- how much you already have open with this person ----
const stacked = env();
stacked.INTROS.intros.push(
  { deal_id: "x1", connector: "Zak Slayback", state: "sent", mail_sent_at: Date.now() - 4 * DAY },
  { deal_id: "x2", connector: "Zak Slayback", state: "drafted" },
  { deal_id: "x3", connector: "Zak Slayback", state: "landed" }
);
check("other open asks are counted", /2 other asks already open/.test(cautions(stacked)), cautions(stacked));
check("an intro already made is not counted as open", !/3 other asks/.test(cautions(stacked)), cautions(stacked));
check("the unanswered ones are called out", /1 sent and still unanswered/.test(cautions(stacked)), cautions(stacked));
// Names are matched the way the server matches them, or the count is fiction.
const parens = env();
parens.INTROS.intros.push({ deal_id: "x1", connector: "Zak Slayback (1517 Fund)", state: "sent" });
check("a parenthetical is the same person", /1 other ask already open/.test(cautions(parens)), cautions(parens));

// ---- the firm ----
const backer = env();
backer.backers.add("equal");
check("a firm on the cap table is not a raise ask", /not a raise ask/.test(cautions(backer)), cautions(backer));

const rival = env();
rival.byId.equal = Object.assign({}, EQUAL, { conflicts: ["Backed Threecolts — 2023 Series B"] });
check("a conflict is named", /backed Threecolts/.test(cautions(rival)), cautions(rival));
check("and the note it came from is not pasted raw", !/Series B/.test(cautions(rival)), cautions(rival));

const follower = env();
follower.byId.equal = Object.assign({}, EQUAL, { leads_rounds: false, stages: ["Series A", "Series B"] });
check("a firm that does not lead is not asked to lead", /does not lead/.test(cautions(follower)), cautions(follower));
check("a firm that does not do seed is flagged", /not seed/.test(cautions(follower)), cautions(follower));
check("neither is urgent", hot(follower) === 0, String(hot(follower)));

// ---- what would stop the send ----
check("a missing address is raised before you write", /No address on file/.test(cautions(env(), { email: "" })), "");
const dead = env();
dead.PORTALS.portals[0].revoked = 1;
check("a revoked link is raised", /revoked/.test(cautions(dead)), cautions(dead));

// ---- the standing rules are always there ----
check("there are four of them", load(env()).INTRO_NOTS.length === 4, "");
const nots = load(env()).INTRO_NOTS.join(" ");
check("they carry the word limit", /150 words/.test(nots), "");
check("they say the subject is not yours to write", /subject is set for you/.test(nots), nots);
check("they ban the deck link by default", /No deck link by default/.test(nots), nots);
check("they use no punctuation the emails may not", !/[—–]/.test(nots), nots);

// ---- the card itself ----
const wk = load(env());
const card = wk.introDossier(CTX);
check("the card names the person", card.includes("Zak Slayback"), "");
check("the card names the firm and the partner", card.includes("Equal Ventures") && card.includes("Chelsea Zhang"), "");
check("the card quotes what they said", card.includes("happy to ping Chelsea"), "");
check("the card carries the proof to name", card.includes("Chord Commerce"), "");
check("the card shows the fit score", />96</.test(card), "");
// A name is user input and lands in innerHTML.
const nasty = wk.introDossier(Object.assign({}, CTX, { name: '<img src=x onerror=1>', email: "" }));
check("a name is escaped, not rendered", !/<img/.test(nasty), nasty.slice(0, 200));
// The page renders the composer for a firm with no record at all (a custom add
// that never got researched); it must not throw.
const bare = load(env({ byId: {} }));
let threw = "";
try {
  bare.introDossier(Object.assign({}, CTX, { dealId: "nope", token: "", email: "" }));
} catch (e) {
  threw = e.message;
}
check("an unknown firm does not break the composer", threw === "", threw);

console.log(fails ? `\n${fails} FAILED` : "\nall green");
process.exit(fails ? 1 : 0);
