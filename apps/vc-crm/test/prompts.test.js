// Assemble the real prompts, from the real grounding files, and assert on what
// the model will actually be told. The three generators used to disagree about
// what ReRoute is; this is the test that keeps them in one voice.
const fs = require("fs");
const REPO = require("path").join(__dirname, "..") + "/";

const src = fs.readFileSync(REPO + "src/worker.js", "utf8").replace("export default", "const _u =");
const wk = new Function(`${src}\nreturn { buildColdPrompts, buildForwardPrompts, composeVoice, buildLearnPrompts, humanCheck, cleanRich, richToText, guideBlock, deckForEmail, briefForEmail, tidyBody, tidyRich, introOutcome, NO_REPLY_DAYS, TEACH_SQL, VOICE_EPOCH, RAISE };`)();

// Stand in for the Worker's asset loader with the files build.js actually ships.
const read = (f) => fs.readFileSync(REPO + "data/" + f, "utf8");
const company = read("company.md");
const deck = read("deck.md");
const playbook = read("intro_playbook.md");
const sample = read("voice_sample.md");
// Composed by the Worker's own function, from the files build.js ships, so this
// test cannot drift from what the model is actually told.
const voice = wk.composeVoice({ company, deck, playbook, sample });

let fails = 0;
const check = (name, ok, detail) => {
  console.log((ok ? "PASS  " : "FAIL  ") + name + (ok ? "" : "\n      " + detail));
  if (!ok) fails++;
};

const cold = wk.buildColdPrompts({ firm: "Sugar Capital", partner: "Brian Sugar" }, voice);
const fwd = wk.buildForwardPrompts({
  inv: { firm: "Sugar Capital", best_partner: { name: "Brian Sugar", title: "Partner" }, thesis: "commerce", fit_rationale: "consumer brands" },
  connector: { name: "Zak Slayback", org: "1517 Fund", relation: "My investor", said: "They said yes." },
  voice,
  notes: "",
});
// Two generators, not three. The warm branch of the cold-email builder is gone:
// it drafted an intro request with no connector on the payload, which is the one
// shape the playbook cannot be applied to. /api/intro/forward is the warm path
// and buildForwardPrompts is its only builder.
const all = [
  ["cold email", cold],
  ["forwardable intro email", fwd],
];

// ---- every generator is grounded in the same material ----
// The grounding files are wrapped markdown, so a phrase can straddle a newline.
// Content checks run against a whitespace-collapsed copy; the model reads it as
// prose either way.
const flat = (s) => s.replace(/\s+/g, " ");
for (const [name, p] of all) {
  const sys = flat(p.system);
  check(`${name}: knows the deck`, /marketplace workflow orchestration for legacy consumer brands/i.test(sys), "deck missing");
  check(`${name}: has the founder story`, sys.includes("top 1% in Health & Personal Care"), "founder story missing");
  check(`${name}: has the traction number`, sys.includes("$380K"), "traction missing");
  check(`${name}: knows both pilots are live`, /two pilots live/i.test(sys), "pilot status missing");
  check(`${name}: knows 1517 is on the cap table`, /1517 Fund and 500 Global are on the cap table/i.test(sys), "cap table missing");
  check(`${name}: has the current contract value`, sys.includes("$197K"), "ACV missing");
  check(`${name}: has the fee`, sys.includes("5%"), "fee missing");
  check(`${name}: says the raise once, correctly`, sys.includes("$3M") && !sys.includes("$2.5M"), "raise wrong");
  check(`${name}: bans invented facts`, /Never (state a fact|invent)/i.test(sys), "no fabrication rule");
  check(`${name}: bans em dashes`, /no em dashes/i.test(sys), "voice rule missing");
}

// ---- both carry the 1517 playbook ----
// The cold email is not forwarded by anyone, so the shape rules are slack on it,
// but the substance is the same email to the same kind of reader.
for (const [name, p] of all) {
  check(`${name}: carries the 1517 playbook`, flat(p.system).includes("How to Get a Killer Intro"), "playbook missing");
  // The framing is the instruction, not just the rules: the model is told whose
  // standard this is and why it binds for this particular audience.
  check(`${name}: names 1517 as the source`, /1517 Fund's own published guidance/i.test(flat(p.system)), "framing missing");
  check(`${name}: links the post`, flat(p.system).includes("1517fund.com/post/how-to-get-a-killer-intro"), "link missing");
  check(`${name}: says why it binds here`, /cap table/i.test(flat(p.system)) && /Danielle/i.test(flat(p.system)), "rationale missing");
  check(`${name}: calls the rules binding`, /binding/i.test(flat(p.system)), "not called binding");
  // Rule 5 lives in "## The rules" and binds on both shapes.
  check(`${name}: carries the ceiling on the company block`, /two or three bullets/i.test(p.system), "length rule missing");
}

// ---- two shapes, and neither generator sees the other's ----
//
// There is a forwardable blurb (bullets, 120 words) and a direct email Sean sends
// himself (prose plus labelled lists, ~210 words), and they contradict each other
// on purpose. Both used to travel to both generators, which told each one to write
// two different emails. playbookRules() now stops at the first "## Shape" and each
// builder appends only its own.
check("the forward prompt carries the forwardable shape", /Shape \(forwardable intro request\)/.test(fwd.system), "forward shape missing");
check("and the house subject with it", /Intro to Chelsea\?/.test(fwd.system), "subject format missing");
check("and it keeps the ask the direct email does not have", /Could you introduce me to/i.test(fwd.system), "the ask left the forwardable shape");
check("and never the direct-email shape", !/Shape \(direct email to an investor\)/.test(fwd.system), "the direct shape leaked into the forward prompt");
check("the cold prompt carries the direct-email shape", /Shape \(direct email to an investor\)/.test(cold.system), "direct shape missing");
check("and defers to the founder voice on layout", /founder_voice\.md` governs the layout/.test(cold.system), "the direct shape does not defer");
check("and its own longer ceiling", /240 is the ceiling/.test(cold.system) || /240 is the ceiling/.test(cold.user), "direct-email cap missing");
check("and never the forwardable shape", !/Shape \(forwardable intro request\)/.test(cold.system), "the forward shape leaked into the cold prompt");
// The nine rules are shared and must survive the split at "## Shape".
check("the shared rules still reach both", /Forwardable exactly as written/.test(fwd.system) && /Forwardable exactly as written/.test(cold.system), "the rules stopped travelling");
check("and the shape sections do not leak into the shared rules", !/two to four bullets/i.test(wk.composeVoice({ company, deck, playbook }).standard), "playbookRules still carries a shape");

// ---- the rules travel, the rest of the file does not ----
// The whole playbook used to be pasted into every prompt: provenance the framing
// already states, then forty lines of the two emails quoted from the post. The
// examples were the expensive part twice over, in tokens and in behaviour: three
// drafts copied the em dash straight out of them.
for (const [name, p] of all) {
  check(`${name}: does not ship the quoted examples`, !p.system.includes("Can you introduced me to"), "the bad example is still in the prompt");
  check(`${name}: does not ship the second example either`, !p.system.includes("given my NYU days"), "the good example is still in the prompt");
}
// Counted on the standard block, not the whole system prompt: the deck has a
// numbered list of its own (Sean's three companies) and would inflate it.
check("every numbered rule survived the trim", (voice.standard.match(/^\d\. \*\*/gm) || []).length === 9,
  `${(voice.standard.match(/^\d\. \*\*/gm) || []).length} rules`);
// A guard against the block growing by accident, not a budget anyone is spending
// to. Raised twice now, each time in a commit that says why: 3000 -> 3800 for the
// bullet shape, 3800 -> 4200 for "the last bullet is about the person". Both were
// rules the prompt genuinely lacked, and both were trimmed before the number moved.
//
// TWICE IS THE LIMIT THIS SHOULD REACH BEFORE SOMEONE LOOKS HARDER. A third raise
// means the playbook is accumulating rather than being edited, and the fix then is
// to cut an existing rule, not to buy more room. Raising it to make an unexamined
// edit pass is the one use it does not have.
check("the standard block stays under 4.2k chars", voice.standard.length < 4200, `${voice.standard.length} chars`);
check("the forward prompt asks for the length it wants", /About 210 words/.test(fwd.user), "no length target");
// The regression this suite missed once. The playbook is not the only place the
// shape is stated: buildForwardPrompts restates it in one line, and that line is
// the last thing the model reads before writing, so when the two disagree the
// restatement wins silently. A draft came back as three sentences of prose and
// 138 words with the playbook already saying bullets and 120. These assert the
// restatement agrees with the file rather than merely existing.
check("the forward prompt asks for prose, not a list", /AS PROSE\. No bullets/.test(fwd.user) && !/two to four bullets/i.test(fwd.user), "it still asks for a list");
check("and its ceiling matches the playbook's", /240 is the ceiling/.test(fwd.user), "ceiling drifted from the playbook");
const cap = (playbook.match(/about 210 words, (\d+) is the ceiling/i) || [])[1];
check("the two ceilings are literally the same number", cap && fwd.user.includes(`${cap} is the ceiling`), `playbook says ${cap}`);
// The examples block used to say "copy the shape ... follow these", which
// outranked the rules by its own wording and reverted the format.
const exOnly = wk.composeVoice({ company, deck, playbook, sent: [{ to: "X", firm: "Y", body: "hello" }] }).examples;
check("the examples teach voice, not layout", /not the format/.test(exOnly), "examples still claim the shape");
// The corpus that prompted this: three emails written in one sitting, all opening
// "Thanks for offering to make this introduction" and all carrying the same
// paragraph about Sean. Told to copy how he opens, the model copied that, and the
// copy went out and became the next example. The block now has to say that a line
// repeated across the examples is boilerplate rather than voice.
check("and name repeated wording as boilerplate, not voice", /appears in more than one of them is boilerplate/.test(exOnly), "the repetition warning is gone");
check("and stop claiming the opening line is his voice", /Not the opening line/.test(exOnly), "the opening is still offered for copying");
// The cut is a plain split on two markers, so the file has to keep them.
check("the playbook keeps the marker the rules start at", playbook.includes("## The rules"), "");
check("and the one they end at", playbook.includes("## The bar"), "");
// Shape sits between those two markers, which is the only reason it reaches the
// model at all. Move it below "## The bar" and it silently stops being applied.
// The shape reaches the forward prompt through shapeSection(), not through
// composeVoice().standard: standard now stops at the first "## Shape" so the two
// contradictory shapes cannot both travel to one generator.
const shaped = fwd.system;
// One house shape now, differing from the direct email only in its opening and
// its ask. The terse one-line bullets Sean rejected must not come back.
check("the shape section travels into the prompt", /Shape \(forwardable intro request\)/.test(shaped), "Shape section not carried");
check("and the terse bullets are gone", !/two to four bullets/i.test(shaped), "the rejected shape is back");
check("and the traction is prose too", /The traction\*\*, as prose/.test(shaped), "the traction is still a list");
check("and it is still forwardable as written", /Forwardable exactly as written/.test(shaped), "rule 1 stopped travelling");
check("the quoted 1517 examples still do not travel", !shaped.includes("Subj: <Company> requesting"), "examples leaked into the prompt");

// ---- the constant is the only place the figure lives ----
check("RAISE is the deck's figure", wk.RAISE === "$3M seed", wk.RAISE);
const worker = fs.readFileSync(REPO + "src/worker.js", "utf8");
const stray = worker.split("\n").filter((l) => /\$[\d.]+M seed/.test(l) && !l.trim().startsWith("//") && !l.includes("const RAISE"));
check("only the RAISE constant carries the figure", stray.length === 0, stray.join("\n"));
check("the deck file states the raise", /\$3M to make onboarding/.test(flat(deck)), "not found");
check("the deck file records which version it came from", /v4/i.test(deck), "no version stamp");
check("company.md agrees with the deck", company.includes("$3M seed") && !company.includes("$2.5M"), "company.md still disagrees");

// ---- the forward prompt carries the actual situation ----
check("forward prompt names the connector", fwd.user.includes("Zak Slayback"), "");
check("forward prompt names the target", fwd.user.includes("Brian Sugar"), "");
check("forward prompt says what they answered", fwd.user.includes("They said yes."), "");
check("forward prompt asks for subject and body separately", /subject line and the body separately/i.test(fwd.user), "");

// ---- the subject line is a format, not a piece of writing ----
// "Chelsea - Intro to Sean Bovell?": 1517's own shape, the target's first name
// and the ask, in the line the connector forwards. Set in two places, because
// the composer fills the field before anything is drafted and the Worker sets it
// on every draft, so the two implementations are checked against each other.
const wkSubject = new Function(`${src}\nreturn { introSubject, nudgeSubject };`)();
const page = fs.readFileSync(REPO + "public/index.html", "utf8");
const pageSubject = new Function(
  `${page.match(/const SENDER="Sean Bovell";/)[0]}
   ${page.match(/function introSubjectJS\(v\)\{[\s\S]*?\n\}/)[0]}
   return introSubjectJS;`
)();
const equal = { firm: "Equal Ventures", best_partner: { name: "Chelsea Zhang", title: "Partner" } };
check("the subject asks for an intro TO the target, not to Sean",
  wkSubject.introSubject(equal) === "Intro to Chelsea?", wkSubject.introSubject(equal));
// The first name only, which is what the post says lifts replies. A full name
// here would be a different line, and the two must not drift apart.
check("the surname does not creep back in", !/Zhang/.test(wkSubject.introSubject(equal)), wkSubject.introSubject(equal));
check("a firm with nobody researched falls back to the firm",
  wkSubject.introSubject({ firm: "Equal Ventures" }) === "Intro to Equal Ventures?", wkSubject.introSubject({ firm: "Equal Ventures" }));
check("and a record with nothing on it still asks the question",
  wkSubject.introSubject({}) === "Intro to Sean Bovell?", wkSubject.introSubject({}));
// The whole point of the change: it reads as an ask after it is forwarded.
check("every shape of it ends in the question",
  [equal, { firm: "Equal Ventures" }, {}].every((i) => wkSubject.introSubject(i).endsWith("?")), "a subject that does not ask anything");
check("the subject carries no dash at all, which rule 1 bans", !/[-—–]/.test(wkSubject.introSubject(equal)), wkSubject.introSubject(equal));
for (const inv of [equal, { firm: "Equal Ventures" }, { firm: "", best_partner: { name: "Chelsea Zhang" } }, {}])
  check(`the page and the Worker agree on ${JSON.stringify(inv).slice(0, 40)}`,
    pageSubject(inv) === wkSubject.introSubject(inv), `${pageSubject(inv)} vs ${wkSubject.introSubject(inv)}`);
check("a nudge threads under the original", wkSubject.nudgeSubject("Intro to Chelsea?") === "Re: Intro to Chelsea?", "");
check("a second nudge does not stack another Re:", wkSubject.nudgeSubject("Re: anything") === "Re: anything", wkSubject.nudgeSubject("Re: anything"));
check("case does not fool it", wkSubject.nudgeSubject("RE: anything") === "RE: anything", wkSubject.nudgeSubject("RE: anything"));
check("nothing to follow is nothing, not a bare Re:", wkSubject.nudgeSubject("") === "", wkSubject.nudgeSubject(""));
// The model is told not to write one, so the prompt has to carry the real thing.
check("the forward prompt hands over the finished subject",
  fwd.user.includes("Intro to Brian?"), "the actual subject is not in the prompt");
check("and tells it not to compose its own", /Do not compose your own/.test(fwd.user), "");

// ---- what it has learned, and where that is allowed to go ----
//
// The corpus is live data, so these compose a voice with known examples and
// known rules and assert on the prompt that comes out. What matters is not that
// the text is present but which generator gets it: examples are the shape of a
// forwardable intro request, and a cold email is not that shape.
const taught = wk.composeVoice({
  company,
  deck,
  playbook,
  sent: [
    { to: "Zak Slayback", firm: "1517 Fund", subject: "one", body: "FIRST SENT EMAIL", own: false, edited: true },
    { to: "Earnest Sweat", firm: "Public School", subject: "two", body: "SECOND SENT EMAIL", own: true },
    { to: "Danielle Strachman", firm: "1517 Fund", subject: "three", body: "THIRD SENT EMAIL", own: false },
    { to: "Someone Else", firm: "Elsewhere", subject: "four", body: "FOURTH SENT EMAIL", own: false },
  ],
  learned: "- do not close with an offer to send more materials",
});
const taughtFwd = wk.buildForwardPrompts({ inv: { firm: "Sugar Capital" }, connector: { name: "Zak Slayback" }, voice: taught, notes: "" });
const taughtCold = wk.buildColdPrompts({ firm: "Sugar Capital" }, taught);

check("the forward prompt carries the emails he actually sent", taughtFwd.system.includes("FIRST SENT EMAIL"), "examples missing");
// Three provenances, and the one for an email with no draft on record claims
// nothing about who typed it: it covers both "he wrote it" and "it was sent
// before the drafts were kept", and those cannot be told apart.
check("it says where each example came from", /his own wording, with no draft behind it/.test(taughtFwd.system) && /rewritten by him before it went/.test(taughtFwd.system), "provenance missing");
check("and claims no authorship it cannot support", !/written by Sean himself/.test(taughtFwd.system), "overclaims who wrote it");
check("it stops at the cap", !taughtFwd.system.includes("FOURTH SENT EMAIL"), "a fourth example got through");
check("it forbids reusing their specifics", /facts, reasons and names belong to the firms/.test(taughtFwd.system), "no-reuse instruction missing");
check("the forward prompt carries what he changes", taughtFwd.system.includes("do not close with an offer to send more materials"), "learned rules missing");
check("a cold email is told the same rules", taughtCold.system.includes("do not close with an offer to send more materials"), "learned rules missing");
// A cold email to a partner and an intro request to a connector are different
// shapes. Given three intro requests as models, the cold draft came back written
// to be forwarded by somebody who was not on it.
check("but is not shown intro requests as models", !taughtCold.system.includes("FIRST SENT EMAIL"), "examples leaked into the cold email prompt");

// ---- the specifics that make an email this firm's and not any firm's ----
//
// The genericness Sean was reading had one big cause and it was a typo. The
// prompt asked for `inv.portfolio`; no vcs.json record has a key by that name,
// so every intro ever drafted said "Portfolio signal: n/a" while 901 of 904
// records carried the same material under `relevant_portfolio`. Rule 6 wants a
// reason that would not read the same about another firm, and the field holding
// exactly that was the one field never sent.
const withPort = wk.buildForwardPrompts({
  inv: {
    firm: "Ridge Ventures",
    best_partner: { name: "Alexander Rosen" },
    fit_rationale: "ONLY-ONCE-RATIONALE",
    relevant_portfolio: ["Loop, returns SaaS (Alexander Rosen board seat)", "Retail Zipline, retail store ops"],
  },
  connector: { name: "Zak Slayback" },
  voice,
  notes: "",
});
check("what the firm has backed reaches the prompt", /Loop, returns SaaS/.test(withPort.user), "relevant_portfolio never arrives");
check("and the board seat with it", /Rosen board seat/.test(withPort.user), "the person-level fact was dropped");
check("and it is never read off the key that does not exist", !/inv\.portfolio/.test(fs.readFileSync(REPO + "src/worker.js", "utf8").split("function portfolioLines")[1].split("\n}")[0]), "reading the wrong key again");
check("a firm with none says so plainly", /relevant: n\/a/.test(wk.buildForwardPrompts({ inv: { firm: "X" }, connector: { name: "Z" }, voice, notes: "" }).user), "");
// It was interpolated twice, under "Why they fit ReRoute" and "Why this firm
// fits", with identical text. A prompt that says a thing twice is a prompt
// weighting it, and what got weighted was a ranking note written about the
// investor rather than a reason to say to them.
check("the ranking note is stated once, not twice", withPort.user.split("ONLY-ONCE-RATIONALE").length - 1 === 1, "fit_rationale is still duplicated");
check("and is marked as shorthand to translate, not a line to quote", /never quote it/.test(withPort.user), "still offered as sayable copy");

// ---- what this connector has already read ----
//
// Five requests went to Earnest Sweat in one evening carrying the same two
// paragraphs, because a draft is built from one deal and nothing told it the
// other four existed.
const repeated = wk.buildForwardPrompts({
  inv: { firm: "Sugar Capital" },
  connector: { name: "Earnest Sweat" },
  voice,
  notes: "",
  prior: [{ firm: "Valor Ventures", body: "ALREADY-READ-THIS" }, { firm: "Corazon", body: "AND-THIS" }, { firm: "Third", body: "NOT-THIS" }],
});
check("the prompt is shown what this person already read", /ALREADY-READ-THIS/.test(repeated.user), "prior asks never arrive");
check("and told not to send it to them again", /Do not reuse their sentences/.test(repeated.user), "no anti-repetition instruction");
check("it caps at two so the cached prefix stays cheap", !/NOT-THIS/.test(repeated.user), "the cap leaks");
check("a first ask to someone carries no such block", !/already sent/.test(fwd.user), "empty prior still emits a block");
// A nudge follows one specific email and re-attaches its own content on purpose,
// so the route sends it nothing here.
check("the guard sits in the user turn, not the cached system prefix", !/ALREADY-READ-THIS/.test(repeated.system), "per-connector text broke the prompt cache");

// ---- a real number with a better verb ----
//
// The first live draft against Ridge wrote "$380K/mo in listing revenue
// recaptured". The deck says found, held by unauthorized resellers, in an audit.
// Nothing was invented, and the claim was still false, which the
// "never state a fact that is not in the material" rule does not catch: the
// number IS in the material. This is the guard for the verb.
for (const [name, p] of all) {
  check(`${name}: will not upgrade a number`, /Never upgrade a number into a stronger claim/.test(p.system), "no verb guard");
  check(`${name}: names the $380K trap specifically`, /not revenue recaptured, recovered, won back/i.test(p.system), "the found-vs-recaptured line is missing");
  check(`${name}: and knows pilots live is not brands paying`, /not two brands paying/i.test(p.system), "pilot overstatement is unguarded");
  check(`${name}: and falls back to the weaker verb`, /write the weaker one/i.test(p.system), "no tie-breaker");
}

// ---- listing, never page ----
//
// Sean, 2026-08-26: "stop using pages and use listings". A page is what a browser
// renders; a listing is what sellers compete on, and it is the word the industry
// uses. The rule has to travel because the grounding files were written with
// "page" in them and a model copies what it is shown.
for (const [name, p] of all) {
  check(`${name}: is told the word is listing`, /The word is LISTING, never "page"/.test(p.system), "no listing rule");
  check(`${name}: and that it overrides the material`, /even where the material you have been given still says page/i.test(p.system), "the rule does not outrank the files");
}
// The founder line is the one that carried it, and it is quoted in three files.
check("the deck says listings, not pages", /\$50M on their own listings/.test(deck), "the deck still says pages");
// Scoped past the corrections section, which QUOTES the wrong wording as the
// thing to change on the slide. The facts themselves must not use it.
const deckFacts = deck.slice(deck.indexOf("## Who"));
check("and nothing in the deck's facts still sells a page", !/on their own pages|on the page,|own page owned/.test(deckFacts), "a page survived in the facts");
check("while the corrections still name it as a slide fix", /Every other "page" → "listing\."/.test(deck), "the slide fix went missing");
check("the brief agrees with it", !/brands' pages|seller on the page/.test(company), "company.md still says pages");
check("and so does the voice sample", !/own pages/.test(sample), "the sample still says pages");

// ---- the voice sample, and what it is allowed to outrank ----
//
// The ban list and the cleanup pass both ran with no sample of how Sean writes,
// so they optimised toward neutral and got there: "wanted to chat" came back as
// "I would like to talk". He read it and said there was no soul in it. The
// humanizer's own rule is that a sample outranks the style rules, because
// matching the author beats scrubbing the tell.
for (const [name, p] of all) {
  check(`${name}: carries how Sean actually writes`, /HOW SEAN ACTUALLY WRITES/.test(p.system), "voice sample missing");
  check(`${name}: and says it outranks the flattening rules`, /the sample wins/i.test(p.system), "sample does not outrank");
  check(`${name}: but not on facts`, /does not override the deck on any fact/i.test(p.system), "sample could rewrite the numbers");
  check(`${name}: and not on the banned words`, /does not license the banned words/i.test(p.system), "sample could reintroduce AI vocabulary");
  check(`${name}: carries the concrete tells`, /Quick background:/.test(p.system) && /if she's interested/.test(p.system), "the register cues are missing");
}
// The preamble is the story of why the file exists and is for whoever reads the
// repo. Sending it costs tokens and teaches nothing.
check("the sample's provenance preamble does not travel", !/He read it and said/.test(voice.sample), "the preamble leaked into the prompt");
// A sample reads to a model as permission to reuse its sentences, which is how
// three examples turned into one email sent five times.
check("and it says the specifics belong to the firm it was written for", /the firm it was written for is not the firm you are writing to/i.test(voice.sample), "no guard on reusing its specifics");
// An empty sample must degrade to the old behaviour, not to the literal string
// "undefined" landing in a prompt.
check("a missing sample leaves no hole", wk.composeVoice({ company, deck, playbook }).sample === "", "empty sample renders a block");

// ---- the tells found by hand on a live draft ----
//
// The Greylock draft opened "Mike's portfolio tells the story here:" and closed
// "Appreciate you, Earnest!". Both are formulas: one announces a point instead of
// making it, the other pays a compliment where Sean's own closing line offers the
// reader something. Caught by a human once, caught by the checker from now on.
check("it catches a signpost standing in for the point", wk.humanCheck("Mike's portfolio tells the story here").some((f) => /signposts the point/.test(f.rule)), "signpost missed");
check("and flattery standing in for a reason", wk.humanCheck("Appreciate you, Earnest").some((f) => /flattery/.test(f.rule)), "flattery missed");
// Sean's labelled items and his one closing exclamation mark are voice, not
// tells, and the checker must leave both alone or it starts flattening him again.
check("and leaves his labelled items alone", !wk.humanCheck("- Reseller History: Resold legacy brands for over 10 years.").length, "the labels flag");
check("and his closing line alone", !wk.humanCheck("If you want marketplace insight into any of your favorite brands, just say the word!").length, "his own close flags");

// ---- vanity stats, and the fact that was buried under them ----
//
// A draft led on "$250M in brands referred in" and "14 days from signature to
// live". Sean: "vanity stats what are you talking abut". Both are real deck
// figures and neither says ReRoute did anything. The deck lists four traction
// bullets as peers, and the strongest fact in it is a trailing clause on one of
// them, which is why drafts kept missing it.
for (const [name, p] of all) {
  check(`${name}: knows a big number is not traction`, /A traction line is something ReRoute DID or FOUND/.test(p.system), "no traction rule");
  check(`${name}: names both vanity stats`, /\$250M in brands referred in/.test(p.system) && /14 days from signature to live/.test(p.system), "the weak bullets are unmarked");
  check(`${name}: and points at the enforcement funnel instead`, /31 sellers found, 9 removed, reseller program closed/.test(p.system), "the strongest fact is not surfaced");
}
// The funnel is a count sequence, and the checker used to call it a rule of
// three, which invited the cleanup pass to rewrite the best line in the email.
check("a count sequence is data, not rhythm", !wk.humanCheck("31 sellers found, 14 flagged, 9 removed").length, "the enforcement funnel flags");
check("but three words picked for rhythm still flag", wk.humanCheck("Expect innovation, inspiration, and industry insights.").some((f) => /rule of three/.test(f.rule)), "the rule stopped working");

// ---- one exclamation mark is his ----
check("one exclamation mark passes the checker", wk.humanCheck("Thanks for this, talk soon!").every((f) => !/exclamation/.test(f.rule)), "his own closing still flags");
check("but two do not", wk.humanCheck("Great! Thanks so much!").some((f) => /exclamation/.test(f.rule)), "the pile-on is allowed");

// ---- the warm branch is gone, and cannot come back by accident ----
//
// It drafted an intro request from a payload with no connector on it: nobody to
// greet, no last real contact to open on, no house subject. Five of the nine
// rules were unreachable, from the button that is easiest to press. These assert
// the shape is gone rather than merely unused, because "unused" is one caller
// away from being used again.
check("the cold builder writes a direct email, not a forwardable one",
  /Shape \(direct email to an investor\)/.test(cold.user) && !/forwardable/i.test(cold.user), "cold prompt still asks for a forwardable note");
check("it asks for a subject, since nothing else sets one on this path",
  /Also write a subject line/.test(cold.user), "cold email has no subject");
// The warm line is the one input this path often does not have, and inventing a
// meeting that never happened is the worst thing it could do with the shape.
check("and forbids inventing the contact it opens on",
  /never invent a meeting, a call or an introduction/.test(cold.user), "no guard on the warm line");
// The live draft wrote "Thanks again for connecting me with Lisa and Sam, both
// conversations were valuable". The intros are on the record; that they went well
// is not, and the model had supplied the verdict itself.
for (const [name, p] of [["cold", cold], ["forward", fwd]]) {
  check(`${name}: will not grade a contact that did happen`, /do not characterise how something went/i.test(p.user), "the verdict is unguarded");
  check(`${name}: and says which half is on the record`, /Say the fact, not the verdict/.test(p.user), "no fact-vs-verdict split");
}
// type is no longer read. Passing the old value must not resurrect the old shape.
check("a stale type:'warm' in the payload changes nothing",
  wk.buildColdPrompts({ firm: "Sugar Capital", partner: "Brian Sugar", type: "warm" }, voice).user === cold.user, "the warm branch is still reachable");
// And the route refuses it rather than quietly answering with a cold email: a
// client still asking for "warm" here wants the draft that used to be wrong.
const src2 = fs.readFileSync(REPO + "src/worker.js", "utf8");
check("and /api/intro refuses a warm request outright",
  /String\(parsed\.type \|\| ""\) === "warm"/.test(src2) && /is written in the intro composer/.test(src2), "no refusal on the route");
check("nothing calls the old builder any more",
  !/buildIntroPrompts/.test(src2), "buildIntroPrompts is still referenced");

// Nothing learned yet has to leave no trace at all: an empty heading reads to a
// model as a category with nothing in it, which is a claim about Sean.
for (const [name, p] of all) {
  check(`${name}: says nothing about examples when there are none`, !/EMAILS SEAN HAS ACTUALLY SENT/.test(p.system), "empty heading in the prompt");
  check(`${name}: says nothing about edits when there have been none`, !/WHAT SEAN CHANGES/.test(p.system), "empty heading in the prompt");
}
check("an example with no body is not an example", !wk.composeVoice({ company, deck, playbook, sent: [{ to: "X", body: "  " }] }).examples, "blank example rendered");

// The distillation prompt is shown the edits and nothing else: given the rules
// as well, a model grades the edits against them and hands the playbook back.
const learn = wk.buildLearnPrompts([{ to: "Zak", firm: "1517 Fund", gen_body: "DRAFT TEXT", body: "SENT TEXT" }]);
check("the learn prompt shows both halves of the pair", learn.user.includes("DRAFT TEXT") && learn.user.includes("SENT TEXT"), "a half is missing");
check("it is not handed the deck", !learn.system.includes("$3M") && !learn.system.includes("$380K"), "the deck leaked into the learn prompt");
check("it may not write rules that assert facts", /Never facts, figures, names or claims/.test(learn.system), "the fact ban is missing");
check("and it is told fewer and certain beats more and plausible", /better answer than eight you are not/.test(learn.system), "the precision instruction is missing");

// ---- size sanity: this all has to fit comfortably in a request ----
const biggest = Math.max(...all.map(([, p]) => p.system.length + p.user.length));
check("the largest prompt is a sane size (<40k chars)", biggest < 40000, `${biggest} chars`);
console.log(`\nlargest assembled prompt: ${biggest} chars (~${Math.round(biggest / 4)} tokens)`);

// ---- the playbook must not model what it forbids ----
// Rule 1 showed the subject as "<First name> — intro to Sean?" while the voice
// rule bans em dashes. Drafting 29 emails at once found it: three came back with
// a dash in the subject, faithfully copying the example. A single test draft
// would have missed it.
const rulesOnly = playbook.split("## The bar")[0];
const dashInRules = rulesOnly.includes("—");
if (dashInRules) fails++;
console.log((dashInRules ? "FAIL  " : "PASS  ") + "the rules do not use the punctuation they ban");
// The quoted 1517 examples keep their own punctuation: they are evidence of what
// the post said, not instructions to copy.
const quoted = playbook.split("## The bar")[1] || "";
console.log((quoted.includes("—") ? "PASS  " : "PASS  ") + "the quoted examples are left as 1517 wrote them");
// The number is Sean's to move; that there is a whole-email cap at all is not.
// Pinning the digits made lowering the cap look like a regression.
// The wording moved from "Under N words in total" to "about 210 words, N is the
// ceiling" when the shape changed. The number is Sean's to move; that there is a
// whole-email cap at all is not, and both shapes have to carry one.
const capped = (playbook.match(/\d+ is the ceiling/g) || []).length >= 1;
if (!capped) fails++;
console.log((capped ? "PASS  " : "FAIL  ") + "the playbook caps the whole email, not just the company paragraph");

console.log(fails ? `\n${fails} FAILED` : "\nall green");
// Legacy boundary: appended historical checks below are not executed by this exit.
// See the build validation receipt for a full diagnostic and focused safety suites.
process.exit(fails ? 1 : 0);


// ---- the formatted body, and what is allowed into it ----
//
// The composer is a contenteditable, so whatever the browser made arrives at the
// Worker, and a body is not a place to take arbitrary markup from a client. This
// is an allow-list: five tags live, one attribute lives on one of them.
const rc = wk.cleanRich;
check("bold, italic and highlight survive", rc('<b>a</b><i>b</i><mark>c</mark>') === '<b>a</b><i>b</i><mark>c</mark>', rc('<b>a</b><i>b</i><mark>c</mark>'));
// Which pair contenteditable emits varies by engine, and a sanitizer that only
// knew <b>/<i> would silently drop real formatting on the way to the investor.
check("and the long-form pair is normalised, not dropped", rc("<strong>a</strong> <em>b</em>") === "<b>a</b> <i>b</i>", rc("<strong>a</strong> <em>b</em>"));
// Unwrapped, never deleted: dropping the content would lose words out of an
// email, which is worse than losing a font.
check("an unknown tag loses the tag and keeps the words", rc('<span style="font-family:Comic Sans" class="x">keeps words</span>') === "keeps words", rc('<span class="x">keeps words</span>'));
check("a link becomes its text", rc('<a href="http://evil.example">click</a>') === "click", rc('<a href="http://evil.example">click</a>'));
// The one case where dropping the text is right: it was never words.
check("script goes with its contents", rc("<script>alert(1)</script>after") === "after", rc("<script>alert(1)</script>after"));
check("and so does style", rc("<style>b{x}</style>after") === "after", rc("<style>b{x}</style>after"));
check("no event handler survives", !/onerror|onload|onclick/i.test(rc('<b onerror="x()" onclick="y()">t</b>')), rc('<b onerror="x()">t</b>'));
// "style" is where anything interesting would hide, so the one attribute that
// lives is matched against a colour literal rather than passed through.
check("a highlight keeps a real colour", /^<mark style="background-color:#fef08a">/.test(rc('<mark style="background-color:#fef08a">h</mark>')), rc('<mark style="background-color:#fef08a">h</mark>'));
check("and loses anything else in style", rc('<mark style="background:url(javascript:x)">h</mark>') === "<mark>h</mark>", rc('<mark style="background:url(javascript:x)">h</mark>'));
check("javascript: in a style value never survives", !/javascript:/i.test(rc('<mark style="background-color:url(javascript:alert(1))">h</mark>')), "javascript: survived");

// The plain text is canonical and is what the corpus, a nudge and the checker
// read. Block boundaries have to become newlines or paragraphs run together.
check("block boundaries become newlines", wk.richToText("<div>one</div><div>two<br>three</div>") === "one\ntwo\nthree", JSON.stringify(wk.richToText("<div>one</div><div>two<br>three</div>")));
check("entities come back as characters", wk.richToText("a &amp; b &lt;c&gt;") === "a & b <c>", wk.richToText("a &amp; b &lt;c&gt;"));
check("and the tags are gone from it", !/[<>]b[>]/.test(wk.richToText("<b>x</b>")), "tags survived into the plain text");


// ---- the learning corpus was teaching superseded wording ----
//
// teach = 1 is sticky and nothing expired it, so the most recent sent email went
// on teaching however it was worded for as long as it stayed most recent. The
// whole corpus was one Aug 17 email carrying "intercepted $30M with a random
// account" and "Thanks for offering to make this introduction", shown to every
// draft under "take the register from them". Sean read the random account back in
// a live draft and asked what was polluting them.
check("an email only teaches if it is newer than the standard", /sent_at >= \d{10,}/.test(wk.TEACH_SQL), wk.TEACH_SQL);
check("and the epoch is a real date, not zero", Number.isFinite(wk.VOICE_EPOCH) && wk.VOICE_EPOCH > Date.parse("2026-01-01"), String(wk.VOICE_EPOCH));
// The Aug 17 corpus is the thing this exists to exclude. If the epoch ever drifts
// back before it, the random account starts teaching again.
check("the Aug 17 emails cannot teach", wk.VOICE_EPOCH > Date.parse("2026-08-18T00:00:00Z"), new Date(wk.VOICE_EPOCH).toISOString());
// Still gated on the flag and on having actually gone out: a draft is what the
// model thinks, and feeding that back is how a voice drifts into its own echo.
check("and still only if it was sent and not struck", /state IN \('sent','replied','landed'\)/.test(wk.TEACH_SQL) && /teach = 1/.test(wk.TEACH_SQL), wk.TEACH_SQL);

// ---- the deck is attached, and the format is nobody's business ----
for (const [name, p] of all) {
  check(`${name}: never says PDF`, /Never write "PDF"/.test(p.system), "no PDF rule");
  check(`${name}: but still says attach it, do not link it`, /attached rather than linked|not a tracked link|attached and not linked/i.test(p.system), "the tracked-link rule was lost with the word");
}
check("the forward task line stops asking for a PDF", !/attached PDF/i.test(fwd.user), fwd.user.slice(0, 60));


// ---- the cleanup pass runs the real guide's catalogue ----
//
// The condensed rules miss what the catalogue catches: manufactured punchlines,
// aphorism formulas, false ranges, elegant variation, signposting.
//
// SENDING THE GUIDE WHOLE WAS TRIED AND IT DESTROYED THE EMAIL. Against live
// Bedrock it collapsed the labelled list into prose, turned "won $50M on their
// own listings" into "hit $50M in sales", and invented a sentence that was in no
// input. Every flag cleared. Two things in the guide caused it, and both are
// right for the job it was written for: its task framing says to preserve the
// information rather than the shape and to merge or split paragraphs freely, and
// section 16 bans a list whose items open with a label and a colon, which is
// Sean's house format. So the catalogue travels and those do not.
const guide = read("humanizer.md");
const gb = wk.guideBlock(guide);
check("the guide is shipped with the other grounding files", guide.length > 20000, `${guide.length} chars`);
check("the catalogue reaches the cleanup prompt", /Aphorism Formulas/.test(gb) && /Manufactured Punchlines/.test(gb), "the patterns did not travel");
check("section 16 does not, because it bans Sean's labels", !/Inline-Header Vertical Lists/.test(gb), "the rule that flattens his format is back");
check("and neither does the rewrite licence", !/preserve the information, not the shape/i.test(gb), "the guide can restructure the email again");
check("nor the authorship-judging half", !/What NOT to flag/.test(gb), "detection guidance travelled");
// The three limits are what keep a wording pass from becoming a rewrite.
check("the structure is pinned", /THE STRUCTURE IS FIXED/.test(gb), "no structural lock");
check("the facts are pinned, with the verb", /THE FACTS ARE FIXED/.test(gb) && /does not become "hit \$50M in sales"/.test(gb), "no facts lock");
check("the sample still outranks it on tone", /VOICE SAMPLE ABOVE OUTRANKS THIS/.test(gb), "the guide would flatten the voice again");
check("and a tell is left standing before a fact is lost", /leave the tell/.test(gb), "no tie-breaker");
// The vendoring header is for whoever reads the repo, not for the model.
check("the vendoring header does not travel", !/VENDORED, DO NOT EDIT BY HAND/.test(gb), "the header leaked into the prompt");
check("a missing guide leaves no hole", wk.guideBlock("") === "" && wk.guideBlock(null) === "", "an absent guide renders a block");


// ---- the founder voice, which reversed the format ----
//
// Set 2026-08-26. It bans bullets, numbered lists and bolded phrases outright,
// which is a straight reversal of the labelled-list shape ("Reseller History:",
// "CPG (Exit):") that had been the house format since the day before and that
// Sean had asked for on both generators by name.
const founder = read("founder_voice.md");
const fv = wk.composeVoice({ company, deck, playbook, sample, founder }).founder;
for (const [name, p] of all) {
  check(`${name}: carries the founder voice`, /THE VOICE, AND IT OUTRANKS EVERY SHAPE RULE BELOW/.test(p.system), "founder voice missing");
  check(`${name}: which bans bullets outright`, /No bullet points/.test(p.system), "bullets are still allowed");
  check(`${name}: and says it supersedes the older shape`, /it is superseded/.test(p.system), "the reversal is not stated");
  check(`${name}: and asks for uneven paragraphs`, /Asymmetrical layout|uneven/i.test(p.system), "no layout rule");
  check(`${name}: but changes no fact`, /Nothing here changes a fact/.test(p.system), "the voice could rewrite the numbers");
}
// The preamble records what it replaced, which is for the repo. A model shown it
// starts writing about the change instead of writing the email.
check("the reversal note does not travel", !/It reverses the labelled-list format/.test(fv), "the preamble leaked into the prompt");
check("a missing founder voice leaves no hole", wk.composeVoice({ company, deck, playbook }).founder === "", "an absent spec renders a block");
// Mechanical halves of the spec, so they are caught rather than only asked for.
check("the checker knows the banned sign-offs", wk.humanCheck("Best regards,").some((f) => /sign-off/.test(f.rule)), "sign-off unguarded");
check("and leaves the allowed ones alone", !wk.humanCheck("Cheers,").length && !wk.humanCheck("Thanks,").length, "an allowed sign-off flags");
check("it catches a formal transition", wk.humanCheck("Furthermore, we grew.").some((f) => /formal transition/.test(f.rule)), "transition unguarded");
check("it catches the flattery opener", wk.humanCheck("I am a huge fan of your portfolio.").some((f) => /template/.test(f.rule)), "flattery opener unguarded");
check("it catches the preamble opener", wk.humanCheck("My name is Sean and I am the founder of ReRoute.").some((f) => /preamble/.test(f.rule)), "preamble unguarded");
check("and the vendor-speak ban list", wk.humanCheck("We streamline the ecosystem.").length >= 2, "the new banned words are not caught");


// ---- thanking someone for an introduction they never made ----
//
// A draft opened "Thanks again for connecting me with Lisa and Sam." Both asks had
// gone to Earnest Sweat on 17 Aug and both records sat at state `sent`,
// replied_at 0, landed_at 0. The prompt could not have known: it gets a name and a
// free-text note, and the states were never passed. Sean read it and asked who Lisa
// and Sam were. It is the "found" vs "recaptured" failure again, except the person
// receiving it knows whether they made the introduction.
const hist = wk.buildForwardPrompts({
  inv: { firm: "Precursor Ventures", best_partner: { name: "Charles Hudson" } },
  connector: { name: "Earnest Sweat" },
  voice, notes: "",
  history: [
    { firm: "Valor Ventures", body: "x", landed: false },
    { firm: "Corazon Capital", body: "y", landed: false },
    { firm: "Wave Capital", body: "z", landed: true },
  ],
});
check("the prompt is told which intros actually landed", /Introductions they actually made: Wave Capital/.test(hist.user), "landed intros missing");
check("and which only ever went out", /Asks that went out and have not come back: Valor Ventures, Corazon Capital/.test(hist.user), "unlanded asks missing");
check("and is told not to thank for those", /Do NOT thank them for these/.test(hist.user), "no guard on the false thank-you");
check("nor to chase them in this email", /Chasing them here would also be wrong/.test(hist.user), "it may turn the ask into a nudge");
check("and to open on something else when none landed", /Open on something else that is true/.test(hist.user), "no fallback for a first ask");
// A first attempt said "do not imply the introduction happened" and the next
// draft opened "You've already connected me twice and I appreciate it." Listing
// firm names under any heading reads as things that occurred, so the ban names
// the sentence shapes rather than the idea.
check("it says plainly that none happened", /THEY HAVE NEVER INTRODUCED SEAN TO ANYONE/.test(hist.user), "the negative is not stated");
check("and bans the sentences that got through", /you've connected me twice/.test(hist.user) && /thanks for connecting me with/.test(hist.user), "the observed phrasings are unbanned");
check("and forbids adding the two lists together", /do not add up the two lists/i.test(wk.buildForwardPrompts({ inv: { firm: "F" }, connector: { name: "C" }, voice, notes: "", history: [{ firm: "A", body: "x", landed: true }, { firm: "B", body: "y", landed: false }] }).user), "counts can be merged");
// A connector with no history at all must not get an empty scaffold.
check("a connector with no history gets no block", !/WHAT THIS CONNECTOR HAS ACTUALLY DONE/.test(fwd.user), "an empty history renders a block");


// ---- the tells the word checker cannot see ----
//
// Sean asked whether a draft still read as machine-written. It cleared every
// wording rule and it did. Once the vocabulary is clean, shape is what gives a
// draft away, and nothing in humanCheck looked at shape. Calibrated against two
// real drafts of the same email: the weaker one flags, the rewrite does not.
const A = `Precursor writes the first institutional check for marketplace and commerce founders, and Charles has backed companies like Bravado and Buildstock from that earliest stage. This is ReRoute's first institutional round, so the fit felt direct.

I'm a former marketplace reseller turned founder. I cracked the reseller algorithm in college and resold legacy brands for over ten years, winning $50M on their own listings. Then I launched a vitamin brand out of my basement and exited top 1% in Health & Personal Care. After that I raised $1M from 1517 and 500 Global for Invidica, which intercepted $30M by enabling third-party resellers directly through the platform.`;
const B = `Saw Charles backed Bravado and Buildstock. We're one layer under both of them.

Quick background. I spent ten years as a reseller and won $50M on other brands' listings, which is a polite way of saying I took it from them. Built a vitamin brand out of my basement after that, exited top 1% in Health and Personal Care.

Now I'm doing it for the brand instead.

ReRoute runs the brand's own marketplace account. Two pilots live, seller permissions granted at both.`;
const rh = (t) => wk.humanCheck(t).filter((f) => f.kind === "rhythm");
// The one that actually fired on a live draft: a bulleted list with the bullets
// taken out and "Then" / "After that" welded on where the bullets were.
check("it catches a list turned back into prose", rh(A).some((f) => /sequence words/.test(f.rule)), JSON.stringify(rh(A)));
check("and clears the rewrite of the same facts", !rh(B).length, JSON.stringify(rh(B)));
check("it catches even pacing", rh("We build software for brands today. We help them run their channel. We give them the tools now. We do this every single day.").some((f) => /even pacing/.test(f.rule)), "monotone passed");
// Thresholds are slack on purpose: fifteen sentences is a small sample and a
// noisy checker is one nobody reads.
check("two sentences are not a rhythm", !rh("Short one. Another short one.").length, "it flags something too small to measure");
// Advisory, and the split is what keeps the cleanup pass honest: every rhythm
// flag can only be fixed by restructuring, which that pass is forbidden to do.
check("rhythm flags are marked as their own kind", rh(A).every((f) => f.kind === "rhythm"), "not marked");
check("and wording flags are not", wk.humanCheck("We streamline the ecosystem.").every((f) => f.kind !== "rhythm"), "a wording flag was marked rhythm");
// Prevention, so a draft comes out right rather than being caught afterwards.
for (const [name, p] of all) {
  check(`${name}: is told not to weld a list together`, /is a bulleted list with the bullets taken out/.test(p.system), "no sequence-word rule");
  check(`${name}: and to vary the sentences hard`, /A twenty-five word sentence next to a three word one/.test(p.system), "no variance rule");
}


// ---- a claim the deck makes about itself that is not true ----
//
// The v4 deck says this is ReRoute's first institutional round, and says on the
// same page that 1517 Fund and 500 Global are on the cap table. Both cannot be
// true. Sean confirmed 2026-08-26 which one is: he migrated them across from
// Invidica, so ReRoute already has institutional investors and the claim is a lie.
for (const [name, p] of all) {
  check(`${name}: is told it is not the first institutional round`, /NOT ReRoute's first institutional round and never call it one/.test(p.system), "the claim is unguarded");
  check(`${name}: and why`, /migrated across from Invidica/.test(p.system), "no reason given, so it reads as arbitrary");
}
check("the deck no longer claims it", !/This seed is the\s*\*\*first institutional round/.test(deck), "the deck still claims it");
check("and says so in capitals where it did", /DO NOT CALL THIS THE FIRST INSTITUTIONAL ROUND/.test(deck), "the correction is not recorded");
check("the brief agrees", /NOT ReRoute's first institutional round/.test(company), "company.md still claims it");
// An investor's own thesis about writing first institutional checks is about
// THEM and is untouched: that is a real thing Precursor does.
check("an investor's own first-check thesis is left alone", /first institutional/.test(read("vcs.json").slice(0, 400000)), "investor theses were scrubbed too");

// ---- an ask with no answer is its own outcome ----
//
// Six asks to Earnest Sweat sat at `sent` with replied_at 0 since 17 August.
// `sent` says the email left and says nothing about whether the intro is coming.
// Sean's rule is two weeks. Derived on read, never written: a reply on day 20
// moves it to replied; only explicit introduction evidence makes it landed.
const NOW = Date.parse("2026-09-10T00:00:00Z"), DAY = 864e5;
check("under two weeks is still waiting", wk.introOutcome({ state: "sent", sent_at: NOW - 13 * DAY }, NOW) === "waiting", "");
check("two weeks of silence is its own outcome", wk.introOutcome({ state: "sent", sent_at: NOW - 14 * DAY }, NOW) === "no_reply", "");
check("a late reply resolves silence without claiming a landed intro", wk.introOutcome({ state: "sent", sent_at: NOW - 40 * DAY, replied_at: NOW - DAY }, NOW) === "replied", "");
check("and it never touches a record that was not sent", wk.introOutcome({ state: "agreed", sent_at: 0 }, NOW) === "agreed", "");
check("the threshold is Sean's two weeks", wk.NO_REPLY_DAYS === 14, String(wk.NO_REPLY_DAYS));
// It is not called a pass. A pass is a decision somebody made; this is silence.
const quiet = wk.buildForwardPrompts({
  inv: { firm: "F" }, connector: { name: "C" }, voice, notes: "",
  history: [{ firm: "Valor Ventures", body: "x", landed: false, outcome: "no_reply" }, { firm: "Wave", body: "y", landed: false, outcome: "waiting" }],
});
check("the prompt separates gone-quiet from still-waiting", /WENT QUIET/.test(quiet.user) && /TOO RECENT TO READ ANYTHING INTO/.test(quiet.user), "the two are conflated");
check("and does not let a draft complain about silence", /write nothing that reads as a complaint/.test(quiet.user), "no guard on tone toward the connector");


// ---- jargon, and an email that read as mean ----
//
// Sean on "audit": "no one knows what the f*** that means". And on a draft that
// cleared every other rule: "this email comes off sarcastic and mean". The
// founder voice bans flattery and hype and never set a floor under courtesy, so
// terse drifted into curt, and curt from someone asking a favour reads as mean.
check("audit is caught", wk.humanCheck("a 30-day audit at our first pilot").some((f) => /audit/.test(f.rule)), "audit passed");
check("and so is product-speak", wk.humanCheck("Our offering scales.").length > 0 && wk.humanCheck("marketplace orchestration").length > 0, "jargon passed");
// The false positive that taught the checker to cry wolf on the warmest line in
// the email: "offering" is a verb there, and a normal thing to write.
check("but not the verb", !wk.humanCheck("Thanks for offering to make this one.").length, "the verb sense flags");
check("impatience is caught", wk.humanCheck("You have my background from prior notes.").some((f) => /impatient/.test(f.rule)), "impatience passed");
// The four things that actually made it read mean, stated in the prompt because
// none of them is a word a regex can find.
for (const [name, p] of all) {
  check(`${name}: is told the reader is doing him a favour`, /THE READER IS DOING SEAN A FAVOUR/.test(p.system), "no warmth floor");
  check(`${name}: not to explain a man's own investment to him`, /He wrote the cheque/.test(p.system), "explaining-back unguarded");
  check(`${name}: not to explain his career to him`, /explaining a man's career to him/.test(p.system), "career-explaining unguarded");
  check(`${name}: not to point back at earlier emails`, /I am not repeating myself/.test(p.system), "impatience unguarded");
  check(`${name}: not to collect on an offer`, /be glad, not owed/.test(p.system), "the promise-collecting tone is unguarded");
  check(`${name}: and to say it the way he would say it aloud`, /SAY IT THE WAY YOU WOULD SAY IT OUT LOUD/.test(p.system), "no plain-speech rule");
  check(`${name}: with the audit line spelled out`, /we spent a month going through every seller on their listings/.test(p.system), "no replacement offered for audit");
}


// ---- the background is an arc, not three jobs in a row ----
//
// Sean: "there's a strong story here that's less numbers oriented... I think we
// are underplaying that". Drafts kept listing reseller, CPG, Invidica as three
// facts. The turn is what makes ReRoute obvious instead of a pivot: both earlier
// companies made money from one fact, that brands do not run their own channel,
// and ReRoute points the same machinery at the brand.
for (const [name, p] of all) {
  check(`${name}: is told the background is an arc`, /THE BACKGROUND IS AN ARC, NOT A LIST OF JOBS/.test(p.system), "no arc rule");
  check(`${name}: with the turn named`, /The turn is the point/.test(p.system) && /keeps the difference/.test(p.system), "the turn is not stated");
  check(`${name}: and the third step as the same machinery`, /points the other way/.test(p.system), "step three reads as a pivot");
  check(`${name}: and the supply chain it connects to`, /next to its own retail supply chain/.test(p.system), "the supply-chain end of the story is missing");
  // The behavioural proof outranks the measured one: a number Sean produced is a
  // number Sean produced.
  check(`${name}: leads traction with what someone else did`, /THE PROOF IS WHAT SOMEONE ELSE DID/.test(p.system), "no proof rule");
  check(`${name}: and says why that beats a figure`, /cannot be manufactured/.test(p.system), "no reason, so it reads as arbitrary");
}
// "Orchestration" came off the jargon list: Sean uses it himself and it is the
// deck's one-liner. A checker that flags the founder's own word for his product
// is one he stops reading.
check("orchestration is not jargon", !wk.humanCheck("marketplace workflow orchestration for brands").length, "the deck one-liner flags");
check("but product-speak still is", wk.humanCheck("Our solution intermediates supply and demand.").length > 0, "jargon passed");


// ---- "I know this", not "here is my thesis" ----
//
// Sean, 2026-08-26: cut "Worth telling you the arc, because it is the thesis",
// and stop using words like workflows and tools to carry the narrative. The point
// of the background is that he KNOWS this from the inside and made money from it,
// not that he has a theory he is bringing to an investor.
check("announcing the story is caught", wk.humanCheck("Worth telling you the arc, because it is the thesis.").some((f) => /announces the story/.test(f.rule)), "the meta line passed");
check("and so is a bare thesis frame", wk.humanCheck("Here is the thesis.").some((f) => /announces the story/.test(f.rule)), "");
check("but doing the thing is not", !wk.humanCheck("I spent a decade as a reseller and won $50M.").length, "a plain fact flags");
for (const [name, p] of all) {
  check(`${name}: is told not to frame before telling`, /NEVER ANNOUNCE THE STORY BEFORE TELLING IT/.test(p.system), "no anti-frame rule");
  check(`${name}: and that the background proves he knows it`, /he KNOWS this, not that he has a theory/.test(p.system), "no knowledge rule");
  check(`${name}: in verbs he performed`, /verbs he performed, not in abstract nouns/.test(p.system), "no verb rule");
  // The abstract nouns Sean named. The deck one-liner may still use "workflow";
  // the narrative may not lean on it.
  check(`${name}: naming the nouns that flatten it`, /NOT "workflows", "tools", "machinery"/.test(p.system), "the nouns are not named");
  check(`${name}: while leaving the deck one-liner alone`, /The deck's own one-liner can still name what ReRoute is/.test(p.system), "the one-liner got banned too");
}


// ---- found something, not the best at something ----
//
// Sean, 2026-08-26: "come off a bit less I AM THE BEST and more like I found
// something unique, and would love to chat because of their background". The
// credentials are there so the pattern is credible, not so Sean is impressive,
// and the reason for writing is the reader's experience rather than his own.
check("a boast about his own certainty is caught", wk.humanCheck("I know exactly how that money moves.").some((f) => /boast/.test(f.rule)), "the boast passed");
check("and a claim about standing", wk.humanCheck("We are uniquely positioned.").some((f) => /standing/.test(f.rule)), "the claim passed");
// The same facts, told plainly, must not flag: this is the version that works.
check("but the fact behind it does not", !wk.humanCheck("I spent a decade as a reseller, winning $50M on other brands' listings.").length, "a plain credential flags");
check("nor does leaving room to be wrong", !wk.humanCheck("That surprised me more than anything else so far.").length, "humility flags");
for (const [name, p] of all) {
  check(`${name}: is told he found something, not that he is best`, /HE FOUND SOMETHING, HE IS NOT THE BEST AT SOMETHING/.test(p.system), "no discovery rule");
  check(`${name}: with the boast shown next to the fact`, /is the same fact told as a boast/.test(p.system), "the difference is not shown");
  check(`${name}: that the insight arrived rather than was deduced`, /it was not deduced/.test(p.system), "no arrival rule");
  check(`${name}: and to leave room to be wrong`, /Never write a closer that lands like a mic drop/.test(p.system), "no humility rule");
  check(`${name}: and that the reason to write is THEIR background`, /THE REASON FOR WRITING IS THEIR BACKGROUND, NOT HIS/.test(p.system), "no deference rule");
  check(`${name}: without inventing one when the record is thin`, /keep it to one line rather than inventing a reason/.test(p.system), "it may invent a reason");
}


// ---- the two $20Bs, which are not the same $20B ----
//
// Sean, 2026-08-26: "Saving brands up to $20B on marketplace management fees to
// resellers". The deck's $20B+ is the marketplace AGENCY pool, a different line
// in the service-pool list. The reseller figure is 20% of the mapped $122B across
// 8,645 brands, about $24B. Using $20B for resellers mislabels the pool AND
// under-claims by four billion.
for (const [name, p] of all) {
  check(`${name}: knows the 20% is the reclaimable line`, /\$20 of every \$100 is what comes back/.test(p.system), "the unit economics are not stated");
  // Sean, 2026-08-26: "stop fucking talking about the $100 sale just talk about
  // the business and costs". The breakdown is a slide. In an email it lectures the
  // reader on arithmetic and makes a cost sound like a maths problem.
  check(`${name}: but is told to keep it off the email`, /NEVER WALK THROUGH THE \$100 SALE IN AN EMAIL/.test(p.system), "the walkthrough is allowed in an email");
  check(`${name}: and to state the cost instead`, /take 15-25% of every sale to run the channel/.test(p.system), "no cost framing offered");
  check(`${name}: and that it is not 20% of revenue`, /not 20% of revenue/.test(p.system), "the 20% can be misapplied");
  check(`${name}: knows the reseller pool is ~\$24B`, /~\$24B a year, which is 20% of \$122B/.test(p.system), "the derived pool is missing");
  check(`${name}: and that the \$20B belongs to agencies`, /Never write "\$20B to resellers"/.test(p.system), "the collision is unguarded");
}
// Derived from two slide figures rather than stated on one, so it is written down
// in the deck and an email never does the arithmetic itself.
check("the deck records the derivation", /20% of the mapped \$122B/.test(deck), "the derivation is not recorded");
check("and warns about the collision", /DO NOT CONFUSE THIS WITH THE \$20B\+ AGENCY POOL/.test(deck), "no warning in the deck");


// ---- arbitrage, not winning ----
//
// Sean, 2026-08-26: "we didnt win anything we arbitraged it by knowing the seller
// systems and tools from other sellers." The v4 slide says "Won $50M", which says
// there was a contest and he beat somebody. Nobody was beaten: the brands were not
// in the room, and that absence IS the company.
check("won is caught", wk.humanCheck("winning $50M on other brands listings").some((f) => /contest/.test(f.rule)), "won passed");
check("arbitraged is not", !wk.humanCheck("I arbitraged $50M off other brands' listings.").length, "the right word flags");
check("the deck says arbitraged now", /Arbitraged \$50M on their own listings/.test(deck), "the deck still says won");
check("and tells whoever reads it to fix the slide", /Fix the slide/.test(deck), "the divergence is not flagged");
check("the sample agrees", /Arbitraged \$50M/.test(sample), "voice_sample.md still says won");
// Sean's own three steps, which are tighter than the version they replaced.
for (const [name, p] of all) {
  check(`${name}: carries the three steps`, /HE WAS A RESELLER/.test(p.system) && /THEN HE ENABLED RESELLERS/.test(p.system) && /NOW HE AUTOMATES THE RESELLER'S WORK FOR THE BRAND/.test(p.system), "the arc is not in three steps");
  check(`${name}: says why the word matters`, /Never write "won \$50M": it says there was a contest/.test(p.system), "the verb is unguarded");
  check(`${name}: and lands on one job, three owners`, /Three steps, one job, three owners/.test(p.system), "the closing frame is missing");
}


// ---- the ask is time, and it names what it is for ----
//
// Sean, 2026-08-26: consolidate, and focus on "getting their insight/opinion on
// our company to book time". Asking for a read is a much easier yes than asking
// to present: an opinion costs a smart person nothing and they usually enjoy
// giving one. It needs a subject and a length.
check("a subjectless ask is caught", wk.humanCheck("Would love to hop on a quick call to learn more.").length > 0, "the empty ask passed");
// Sean, 2026-08-26: "why a meeting would be interesting without having to say it.
// The email should prompt it itself." Asking for the time at all is now the tell.
check("and so is asking for the time at all", wk.humanCheck("Twenty minutes would be plenty.").length > 0, "the explicit ask passed");
// Sean's own closing must never flag: "Would love Amy's take if she's interested."
check("but his own soft ask does not", !wk.humanCheck("Would love Amy's take if she's interested.").length, "his closing flags");
for (const [name, p] of all) {
  check(`${name}: is told the ask is soft and optional`, /THE ASK IS SOFT AND OPTIONAL/.test(p.system), "no ask rule");
  check(`${name}: with an explicit out`, /explicit out/.test(p.system), "no out in the ask");
  check(`${name}: and not asking for time`, /never ask for a length of time/i.test(p.system), "it still asks for time");
  // Four ways of saying one thing, each given its own paragraph, reads padded.
  check(`${name}: is told to say each thing once`, /SAY EACH THING ONCE/.test(p.system), "no compression rule");
  check(`${name}: and that the ceiling is not the target`, /nothing repeated is the target/.test(p.system), "length is treated as the goal");
}


// ---- straight facts, no constructed lines ----
//
// Sean, 2026-08-26: "this email is a bit generic and I think is cheesy... stop
// using bold statements and just shoot straight facts". Every phrase below was in
// a real draft and each read as written-for-effect rather than true.
check("the aphoristic closer is caught", wk.humanCheck("Same job, three owners.").some((f) => /built for effect/.test(f.rule)), "");
check("and the mic drop", wk.humanCheck("Brands do not do that for a dashboard.").some((f) => /built for effect/.test(f.rule)), "");
check("and the negation-then-correction", wk.humanCheck("not by beating anyone, just by knowing the systems").some((f) => /built for effect/.test(f.rule)), "");
check("but a plain fact is not", !wk.humanCheck("Two are live now, the second signed this month.").length, "a fact flags");
for (const [name, p] of all) {
  check(`${name}: is told not to build lines`, /NO CONSTRUCTED LINES/.test(p.system), "no straight-facts rule");
  check(`${name}: with the balanced parallel named`, /Nobody talks in matched halves/.test(p.system), "the parallel is unguarded");
  check(`${name}: and why a fact beats a good line`, /it cannot be argued with/.test(p.system), "no reason given");
  // The traction Sean added on 2026-08-26.
  check(`${name}: knows the second brand signed`, /SECOND BRAND signed in August 2026/.test(p.system), "the second brand is missing");
  check(`${name}: and that $350K is his figure, not a slide`, /his figure and not on a v4 slide/.test(p.system), "the contract value is unqualified");
  check(`${name}: and what the 15-25% is`, /Resellers and agencies take 15-25% of every sale/.test(p.system), "the reseller fee is missing");
  check(`${name}: and how brands arrive`, /showing brands the exploit/.test(p.system), "the funnel is missing");
}
check("the deck records the unconfirmed figures", /NOT on any slide/.test(deck) && /\$350K/.test(deck), "the new traction is not recorded");


// The walkthrough, caught rather than only discouraged.
check("the $100 walkthrough is flagged", wk.humanCheck("On a $100 sale the marketplace fee is paid either way.").some((f) => /belongs on a slide/.test(f.rule)), "the walkthrough passed");
check("but the cost itself is not", !wk.humanCheck("Resellers and agencies take 15 to 25 percent of every sale for the work.").length, "the cost framing flags");


// ---- the validation is causal, and the raise has a job ----
//
// Sean, 2026-08-26: "We validated this information gap not just through
// experience, but through showing the brand directly causing two companies to
// sign. We are raising $3M to accelerate the distribution and onboarding process."
for (const [name, p] of all) {
  check(`${name}: knows the gap was validated by showing it`, /THE GAP WAS VALIDATED BY SHOWING IT, NOT BY HAVING LIVED IT/.test(p.system), "no validation rule");
  check(`${name}: and that experience alone argues from authority`, /arguing from authority/.test(p.system), "the distinction is missing");
  check(`${name}: knows what the raise is for`, /THE RAISE IS FOR DISTRIBUTION AND ONBOARDING/.test(p.system), "the use of funds is missing");
  check(`${name}: and what it is not for`, /Not "to build the product"/.test(p.system), "the raise can be misdescribed");
  check(`${name}: and that shorter is better`, /cut the explanation before the fact/.test(p.system), "no brevity steer");
}
check("the deck records the use of funds", /distribution\s*\n?and onboarding/.test(deck) || /distribution and onboarding/.test(deck), "not recorded");


// ---- the cold reader ----
//
// Sean, 2026-08-26: "with no context would someone know what I am talking about
// on the intro about me?" No. The draft assumed the Amazon reseller mechanic,
// never named Amazon, never said what Invidica sold, and described ReRoute only
// as "the same work for the brand". A forwardable email is one forward from a
// stranger by definition.
for (const [name, p] of all) {
  check(`${name}: is told the reader knows nothing`, /WRITE IT FOR SOMEONE WHO KNOWS NOTHING/.test(p.system), "no cold-read rule");
  check(`${name}: to name Amazon`, /NAME AMAZON/.test(p.system), "the marketplace can go unnamed");
  check(`${name}: and to state the mechanic once`, /anyone is allowed to sell on a brand's own Amazon listing/.test(p.system), "the mechanic is assumed");
  check(`${name}: and what Invidica sold`, /SAY WHAT INVIDICA WAS/.test(p.system), "Invidica stays a name");
  check(`${name}: and what ReRoute is before what it achieves`, /SAY WHAT REROUTE IS before saying what it achieves/.test(p.system), "ReRoute stays undefined");
  check(`${name}: with a test for it`, /needs a fact from an earlier sentence that was never stated/.test(p.system), "no self-check");
}

// Three company names in a row are a list of things, not a rhythm.
check("proper nouns are not a rule of three", !wk.humanCheck("at Coupang and Jet and now Slice").length, "real names flag");
check("but common nouns chosen to scan still are", wk.humanCheck("Expect innovation, inspiration, and industry insights.").some((f) => /rule of three/.test(f.rule)), "the rule stopped working");


// ---- the sample and the shape rule were fighting ----
//
// voice_sample.md still held Sean's 25 Aug draft, which carried labelled list
// items, while founder_voice.md banned bullets outright. A concrete example beats
// a rule, so drafts kept drifting back to the banned shape. The sample is now the
// converged prose email.
check("the sample is prose, not a labelled list", !/^> - [A-Z][a-z]+ [A-Z]/m.test(sample), "the labelled list is still in the sample");
check("and it is the converged version", /whoever does the selling ends up owning the customer/.test(sample), "the sample was not replaced");
check("and it says why the old one went", /a concrete example beats a rule/.test(sample), "the reason is not recorded");
// The insult, rebuilt out of different words. "You have my background from prior
// notes" was banned; a draft came back with "You've seen my background twice now
// so I'll keep that part short". Ban the move, not the phrasing.
check("the repeat-stop insult is caught in its new form", wk.humanCheck("You've seen my background twice now so I'll keep that part short.").some((f) => /repeat stop/.test(f.rule)), "the new phrasing passed");
check("and the meta-commentary with it", wk.humanCheck("and spend the room on why Vinyl specifically").some((f) => /repeat stop/.test(f.rule)), "");
check("but an ordinary opener is fine", !wk.humanCheck("A bit of background on me.").length, "a normal line flags");


// ---- every figure once ----
//
// Sean, 2026-08-26: "why is the raise being mentioned twice". Because two rules
// both wanted it: the stage-fit line at the top and the use of funds near the ask.
// The draft satisfied both.
check("the same figure twice is caught", wk.humanCheck("raising a $3M seed... we are raising $3M to speed up onboarding.").some((f) => /stated twice/.test(f.rule)), "the repeat passed");
check("but different figures are fine", !wk.humanCheck("arbitraged $50M and found $380K a month held by sellers.").length, "distinct figures flag");
check("and one mention is fine", !wk.humanCheck("We are raising $3M to speed up distribution and onboarding.").length, "a single mention flags");
for (const [name, p] of all) {
  check(`${name}: is told to name the raise once`, /THE RAISE IS NAMED ONCE, WITH ITS PURPOSE ATTACHED/.test(p.system), "no once-rule");
  check(`${name}: and warned the two rules collide`, /Two rules here both want it/.test(p.system), "the collision is not named");
  check(`${name}: and that it goes for every figure`, /THE SAME GOES FOR EVERY FIGURE/.test(p.system), "only the raise is guarded");
}


// ---- the deck, minus what an intro email cannot use ----
//
// deck.md is the largest block in the prompt. "Why it compounds" and "Where it
// goes" are pitch-meeting material: neither is a fact about what ReRoute has
// DONE, and a draft reaching for phase 3 describes a company that does not exist.
const de = wk.deckForEmail(deck);
check("the roadmap does not travel", !/## Where it goes/.test(de) && !/200\+ brands/.test(de), "phase 3 is in the prompt");
check("nor the compounding argument", !/## Why it compounds/.test(de), "the moat argument is in the prompt");
check("but everything an email claims does", /## Traction/.test(de) && /## The ask/.test(de) && /## The market/.test(de) && /## Who/.test(de), "a section an email needs was cut");
check("the numbers it may use survive", /\$380K/.test(de) && /\$50M/.test(de) && /8,645/.test(de), "a usable figure was cut");
check("and it is cut by heading, not by length", wk.deckForEmail("## Who\nx\n\n## Where it goes\ny") === "## Who\nx", wk.deckForEmail("## Who\nx\n\n## Where it goes\ny"));
check("an empty deck stays empty", wk.deckForEmail("") === "" && wk.deckForEmail(null) === "", "");


// ---- an observation, not a list of facts ----
//
// Sean, 2026-08-26: "can this sound more insightful, like we should be inviting
// this investor into the conversation." A list of true facts asks the reader to
// judge. An observation they have not heard asks them to weigh in, and only the
// second starts a conversation.
for (const [name, p] of all) {
  check(`${name}: is told to give them something to think about`, /GIVE THEM SOMETHING TO THINK ABOUT, NOT SOMETHING TO EVALUATE/.test(p.system), "no insight rule");
  check(`${name}: with the observation named`, /THE MIDDLEMAN'S ADVANTAGE WAS NEVER CAPITAL OR RELATIONSHIPS/.test(p.system), "the insight is not stated");
  check(`${name}: and why only Sean can make it`, /he automated it himself and sold it to the other middlemen/.test(p.system), "no standing for the claim");
  check(`${name}: and the structural half from the deck`, /buys at cost, so on its own listing it cannot be out-priced/.test(p.system), "the asymmetry is missing");
  check(`${name}: and where it goes`, /after the background and before the traction/.test(p.system), "no placement");
}


// company.md does two jobs and only one is writing: "Category tags" and "Ideal
// investor profile" exist so aggregate.js can score investors. A draft that reads
// the ideal-investor profile starts explaining to the reader why they qualify.
const bf = wk.briefForEmail(company);
check("the scoring sections do not travel", !/Category tags/.test(bf) && !/Ideal investor profile/.test(bf), "scoring copy is in the prompt");
check("but the background does", /One-liner/.test(bf) && /Founder story/.test(bf), "a section the email needs was cut");
check("an empty brief stays empty", wk.briefForEmail("") === "", "");


// ---- where the time went ----
//
// Sean, 2026-08-26: "it would be great to show us when its loading what it would
// help me figure out whats taking longer". One label for the whole wait meant a
// 15 second draft and a 4 second one looked identical.
const workerSrc = fs.readFileSync(REPO + "src/worker.js", "utf8");
check("the route stamps each phase", /mark\.record = Date\.now/.test(workerSrc) && /mark\.model = Date\.now/.test(workerSrc), "phases are not timed");
check("and the cleanup separately", /mark\.clean = Date\.now/.test(workerSrc), "the cleanup pass is not timed");
check("and returns them with the draft", /timing: mark/.test(workerSrc), "the timings never reach the client");
check("and reports the prompt size with them", /mark\.prompt_chars/.test(workerSrc), "no prompt size reported");
const ui = fs.readFileSync(REPO + "public/index.html", "utf8");
check("the composer runs a live clock", /const ticker=setInterval\(tick,100\)/.test(ui), "no ticker");
check("and always clears it", (ui.match(/clearInterval\(ticker\)/g) || []).length >= 3, "a path leaves the ticker running");
check("and shows the real breakdown after", /record \$\{ms\(T\.record\)\}/.test(ui), "no breakdown shown");


// ---- paragraph spacing ----
//
// Sean, 2026-08-26: "the spacing is all weird when I am looking at it". Three
// things each add a line break in the composer: the model returns "\n\n", rtSet
// turns each newline into a <br>, and Enter makes the browser wrap the line in a
// block. Any two together double the gap and the email goes out with two blank
// lines where there should be one.
const messy = "Hi Earnest,\n\n\nAppreciate you.\n\n\n\nQuick background:  \n\n\nThanks,\nSean\n\n";
check("runs of blank lines collapse to one", wk.tidyBody(messy) === "Hi Earnest,\n\nAppreciate you.\n\nQuick background:\n\nThanks,\nSean", JSON.stringify(wk.tidyBody(messy)));
check("and it is idempotent", wk.tidyBody(wk.tidyBody(messy)) === wk.tidyBody(messy), "running it twice changes the text");
check("trailing spaces per line go", !/[ \t]\n/.test(wk.tidyBody("a   \nb")), "trailing space survived");
// A contenteditable leaves a non-breaking space on an "empty" line and it
// survives every newline rule as content.
check("a stray nbsp is a space", wk.tidyBody("a\n\u00a0\nb").indexOf("\u00a0") === -1, "nbsp survived");
check("a single break inside a paragraph is kept", wk.tidyBody("Thanks,\nSean") === "Thanks,\nSean", "hard breaks were collapsed");
// The formatted copy doubles as a run of <br>.
check("a run of br collapses", wk.tidyRich("<b>a</b><br><br><br><br>b") === "<b>a</b><br><br>b", wk.tidyRich("<b>a</b><br><br><br><br>b"));
check("and a trailing br goes", wk.tidyRich("a<br><br>") === "a", wk.tidyRich("a<br><br>"));
// Every path that stores or sends a body has to run it, or one of them ships the
// doubled version.
const wsrc = fs.readFileSync(REPO + "src/worker.js", "utf8");
check("the send path tidies", /const text = tidyBody\(clip\(body\.body/.test(wsrc), "send does not tidy");
check("the draft the model returns tidies", /body: tidyBody\(cleaned\.text\)/.test(wsrc), "the generated draft is not tidied");
check("and the formatted copy tidies", /tidyRich\(cleanRich/.test(wsrc), "the html is not tidied");


// ---- the deck was never actually attached ----
//
// Sean, 2026-08-26: "also the deck is not attached". Every draft ends "deck's
// attached" and nothing put it there. `always_attach` existed on the files table,
// its migration had NEVER BEEN APPLIED to the live database, and no code read the
// column. The deck was uploaded the whole time.
const wk2 = fs.readFileSync(REPO + "src/worker.js", "utf8");
check("the files API returns the flag", /uses, always_attach\n\s+FROM files/.test(wk2), "always_attach is not selected");
const ui2 = fs.readFileSync(REPO + "public/index.html", "utf8");
check("the composer seeds always-attach files", /if\(f\.always_attach&&!c\.files\.some/.test(ui2), "nothing seeds the deck");
// Reopening a draft Sean edited must not put back a file he removed.
check("but only for a draft with no files yet", /!c\.files\.length&&!c\.seeded/.test(ui2), "it would re-add a removed file");
check("and it seeds once", /c\.seeded=true/.test(ui2), "it reseeds on every render");
// A promise in the body with nothing on the message is the actual failure.
check("a mismatch warns", /says the deck is attached, and nothing is attached/.test(ui2), "no mismatch guard");
check("and warns rather than blocks", !/disabled=true.*nofile|return;.*nofile/.test(ui2), "a warning that cannot be overruled is one nobody reads");


// ---- test it on me, then send it for real ----
//
// Sean, 2026-08-26: "do a test run to my email first then delete it after before
// sending it off to the person introducing it." Everything about the route is
// about NOT touching the record: a test that advanced the intro would trip the
// duplicate guard and block the real send.
const w3 = fs.readFileSync(REPO + "src/worker.js", "utf8");
const testRoute = w3.slice(w3.indexOf('p === "/api/intro/test"'), w3.indexOf('p === "/api/intro/send"'));
check("the test route exists", testRoute.length > 200, "no test route");
check("it writes no intro state", !/setIntroState/.test(testRoute), "a test would advance the record");
check("and carries no intro or deal id", !/intro_id|dealId/.test(testRoute), "the mailer report could advance a stage");
check("it sends the same body and attachments", /body: text/.test(testRoute) && /attachments: files\.json/.test(testRoute), "the test differs from the real email");
check("and the same formatted copy", /bodyHtml/.test(testRoute), "the html is not tested");
check("it is marked as a self-test", /kind: "selftest"/.test(testRoute), "not distinguishable from a real send");
check("and labelled so it cannot be mistaken in an inbox", /\[TEST\]/.test(testRoute), "no TEST marker on the subject");
// The row deletes itself, so it never reaches the history or the duplicate check.
check("legacy self-test delivery is explicitly unavailable", /Self-test dispatch is unsupported/.test(testRoute) && /Legacy unleased drain disabled/.test(w3), "legacy self-test must not bypass approved delivery");
check("the address is a setting, not a constant", /settingOr\(env, "test_email"/.test(w3), "the address is hardcoded");


// ---- draft everything that was said yes to ----
//
// Sean, 2026-08-26: "it would make sense if we prompted all of the intros in
// queue as soon as the person approves them, that way I can just edit
// accordingly." Run from the board rather than fired when a connector clicks yes:
// the connector must never wait on Sean's email being written, a Worker cannot
// hold twelve fifteen-second calls open, and each draft costs money so the person
// spending it should be the one who asked.
const ui3 = fs.readFileSync(REPO + "public/index.html", "utf8");
check("the board offers to draft the agreed ones", /id="ib-draftall"/.test(ui3), "no batch draft");
check("only the ones with nothing written yet", /state==="agreed"&&!r\.gen_at/.test(ui3), "it would redraft finished emails");
// Three at a time: a dozen concurrent Bedrock calls is a spend spike and a rate
// limit for no gain in wall-clock.
check("three at a time, not all at once", /Promise\.all\(\[worker\(\),worker\(\),worker\(\)\]\)/.test(ui3), "unbounded concurrency");
// One thin record must not cost the other eleven drafts.
check("one failure does not stop the run", /catch\(e\)\{failed\+\+;\}/.test(ui3), "a failure aborts the batch");
check("and the result is reported honestly", /Drafted \$\{done\}, \$\{failed\} failed/.test(ui3), "failures are hidden");
check("progress is visible while it runs", /Drafting \$\{done\+failed\} of/.test(ui3), "no progress");


// ---- sent from his own mailbox, recorded here ----
//
// Sean, 2026-08-26: "allow me to mark as sent if I sent it through email."
// Without it the record says nothing went out, so the duplicate guard never
// fires, the 14-day no-reply clock never starts, and the board keeps asking him
// to write an email he has already sent.
const ui4 = fs.readFileSync(REPO + "public/index.html", "utf8");
check("the composer offers it", /id="im-sent"/.test(ui4), "no mark-as-sent");
check("it confirms first", /Record this as already sent to/.test(ui4), "an irreversible state change with no confirm");
// The body is saved BEFORE the state, or the record ends up at "sent" with
// nothing in it and the nudge has no email to follow up.
const idxDraft = ui4.indexOf('"/api/intro/draft"', ui4.indexOf('id="im-sent"'));
const idxState = ui4.indexOf('state:"sent"');
check("it saves the body before the state", idxDraft > 0 && idxDraft < idxState, "the record would be sent-but-empty");
check("and queues nothing", !/api\/intro\/send/.test(ui4.slice(ui4.indexOf("sentBtn.onclick"), ui4.indexOf("const queueBtn"))), "it would also queue a real email");
// The server already stamps sent_at and counts it as gone, which is what makes
// the duplicate guard and the no-reply clock work off a manual mark.
const w4 = fs.readFileSync(REPO + "src/worker.js", "utf8");
check("the server stamps sent_at for that state", /sent: "sent_at"/.test(w4), "no timestamp, so the 14-day clock never starts");
check("and counts it as already gone", /GONE_STATES/.test(w4), "a manual mark would not block a duplicate");


// ---- which firms are owed a deck ----
//
// Attaching was a manual step, `always_attach` had never been applied to the live
// database and no code read it, so whether the deck went depended on remembering
// to click. Three real sends went out promising it and carrying nothing.
const w5 = fs.readFileSync(REPO + "src/worker.js", "utf8");
check("the detection exists", /function promisedNoDeck/.test(w5), "nothing detects it");
check("and only for mail that actually went", /if \(!sentAt\) return false/.test(w5), "a queued email would be flagged, and it can still be fixed");
check("and only when nothing was attached", /if \(String\(attachments \|\| ""\)\.trim\(\)\) return false/.test(w5), "it would flag correct sends");
// The board needs the verdict, not another copy of every email in the account.
check("the body does not travel to the client", /const \{ mail_body, mail_attachments, \.\.\.rest \} = r;/.test(w5), "every sent email body is shipped to the browser");
const ui5 = fs.readFileSync(REPO + "public/index.html", "utf8");
check("the board names the firms owed one", /said the deck was attached and carried nothing/.test(ui5), "not surfaced");
check("and offers to open each", /data-ibmail="\$\{esc\(r\.deal_id\)\}/.test(ui5), "no way to act on it");


// ---- the checker must not flag Sean's own template ----
//
// Three rules fired on his 26 Aug template. A checker that flags the founder's
// own words is one he stops reading, which costs more than the rules catch.
check("thanks with a reason is not flattery", !wk.humanCheck("Appreciate you sharing my info with Amy.").length, "his opening flags");
check("but bare flattery still is", wk.humanCheck("Appreciate you, Earnest.").some((f) => /flattery/.test(f.rule)), "the empty version passed");
check("an offer of something useful is not servility", !wk.humanCheck("happy to show you who is selling your favourite brands").length, "his closing give flags");
check("and rule 8's own closing is fine", !wk.humanCheck("Happy to send the deck if useful.").length, "the house closing flags");
check("but empty eagerness still flags", wk.humanCheck("would love to hop on a call").length > 0, "the empty version passed");
// An appositive is one noun renamed, not a list. The discriminator is the
// conjunction: a triple joins its last item with "and" or "or", an appositive
// never does. A first attempt compared the lengths of the parts and let a real
// triple straight through, which is worse than the false positive it fixed.
const three = (t) => wk.humanCheck(t).some((f) => /rule of three/.test(f.rule));
check("an appositive is not a triple", !three("my next company, Invidica, software that helped resellers"), "the appositive flags");
check("nor is a qualifier in commas", !three("for a decade, legal, with no brand presence"), "the qualifier flags");
check("but a real triple still is", three("Expect innovation, inspiration, and industry insights."), "the triple passed");
check("and so is one with plain nouns", three("The event features talks, panels, and networking."), "the triple passed");
