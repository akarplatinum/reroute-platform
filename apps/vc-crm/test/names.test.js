// The browser and the Worker must agree on who a person is, or the board shows a
// draft against someone the server thinks is a different human. Both
// implementations are pulled from their real files and compared.
const fs = require("fs");
const REPO = require("path").join(__dirname, "..") + "/";

const src = fs.readFileSync(REPO + "src/worker.js", "utf8").replace("export default", "const _u =");
const { personKey } = new Function(`${src}\nreturn { personKey };`)();

const html = fs.readFileSync(REPO + "public/index.html", "utf8");
const jsSrc = html.match(/const personKeyJS=[\s\S]*?\.trim\(\);/)[0];
const personKeyJS = new Function(`${jsSrc}\nreturn personKeyJS;`)();

const cases = [
  "Zak Slayback(1517 Fund)",
  "Zak Slayback",
  "  danielle   STRACHMAN ",
  "Danielle Strachman (1517 Fund) ",
  "Sean O'Brien",
  "Renée Lam",
  "Earnest Sweat",
  "",
  "  ",
  "J. P. Morgan-Smith",
];
let fails = 0;
for (const c of cases) {
  const a = personKey(c);
  const b = personKeyJS(c);
  const ok = a === b;
  if (!ok) fails++;
  console.log((ok ? "PASS  " : "FAIL  ") + JSON.stringify(c) + " -> " + JSON.stringify(a) + (ok ? "" : " / " + JSON.stringify(b)));
}
// The unification: normName is now the same function, so portal-to-connection
// matching stops splitting a person whose name carries their firm. This is the
// bug that left Zak's and Danielle's firms invisible on their boards.
const { normName } = new Function(`${src}\nreturn { normName };`)();
const pairs = [
  ["Zak Slayback(1517 Fund)", "Zak Slayback"],
  ["Danielle Strachman (1517 Fund) ", "Danielle Strachman"],
  ["Earnest Sweat", "earnest sweat"],
];
for (const [a, b] of pairs) {
  const ok = normName(a) === normName(b);
  if (!ok) fails++;
  console.log((ok ? "PASS  " : "FAIL  ") + `normName unifies ${JSON.stringify(a)} with ${JSON.stringify(b)}`);
}
const diff = normName("Zak Slayback") !== normName("Zak Slater");
console.log((diff ? "PASS  " : "FAIL  ") + "normName still separates different people");
if (!diff) fails++;
// ---- tidyName: the hand-typed mess in the live database ----
// Every one of these was a real connection name in production.
const { tidyName } = new Function(`${src}\nreturn { tidyName };`)();
const tidyCases = [
  ["Zak Slayback(1517 Fund)", "Zak Slayback (1517 Fund)", "missing space before the firm"],
  ["Earnest Sweat ", "Earnest Sweat", "trailing space"],
  ["Stacey  (1517 Fund)", "Stacey (1517 Fund)", "double space"],
  ["Stacy (1517 Fund) ", "Stacy (1517 Fund)", "trailing space after the firm"],
  ["Nick Arnett (1517) ", "Nick Arnett (1517 Fund)", "short firm spelling"],
  ["Jeremy Jonker  (Infinity Ventures)", "Jeremy Jonker (Infinity Ventures)", "double space"],
  ["  Chalisa  ", "Chalisa", "both ends"],
  ["Roy Bahat (Bloomberg Beta)", "Roy Bahat (Bloomberg Beta)", "already clean, untouched"],
  ["Tripp Jones", "Tripp Jones", "no firm, untouched"],
  ["Me", "Me", "not a name it should second-guess"],
];
for (const [from, want, why] of tidyCases) {
  const got = tidyName(from);
  const ok = got === want;
  if (!ok) fails++;
  console.log((ok ? "PASS  " : "FAIL  ") + `${why}: ${JSON.stringify(from)} -> ${JSON.stringify(got)}` + (ok ? "" : ` want ${JSON.stringify(want)}`));
}
// A different spelling of the person's own name is a judgement call, not a typo
// this is allowed to silently "fix".
const jer = tidyName("Jeremey Jonker (Infinity Ventures)");
const ok2 = jer === "Jeremey Jonker (Infinity Ventures)";
if (!ok2) fails++;
console.log((ok2 ? "PASS  " : "FAIL  ") + "a misspelled first name is left for a human to merge");
// Tidying must never change who someone is.
const same = tidyName("Zak Slayback(1517 Fund)");
const ok3 = personKey(same) === personKey("Zak Slayback(1517 Fund)");
if (!ok3) fails++;
console.log((ok3 ? "PASS  " : "FAIL  ") + "tidying does not change the person's identity");

// ---- a confirmed merge corrects the stored spelling ----
// Jeremey Jonker was on seven firms and Jeremy Jonker on one, but the researched
// record and his LinkedIn both say Jeremy. Confirming the merge has to fix the
// name everywhere, not just match around it, or the greeting stays misspelled.
const { canonicalName } = new Function(`${src}\nreturn { canonicalName };`)();
const mg = {
  alias: new Map([["stacy", "stacey"], ["jeremey jonker", "jeremy jonker"]]),
  umbrella: new Map(),
  label: new Map([["stacey", "Stacey"], ["jeremy jonker", "Jeremy Jonker"]]),
};
const canon = [
  ["Jeremey Jonker (Infinity Ventures) ", "Jeremy Jonker (Infinity Ventures)", "the typo takes the researched spelling"],
  ["Stacy (1517 Fund) ", "Stacey (1517 Fund)", "and keeps its firm"],
  ["Jeremy Jonker  (Infinity Ventures)", "Jeremy Jonker (Infinity Ventures)", "the correct one is only tidied"],
  ["Mario Ruiz (Infinity Ventures)", "Mario Ruiz (Infinity Ventures)", "an unmerged colleague is untouched"],
  ["Tripp Jones", "Tripp Jones", "someone with no firm keeps none"],
];
for (const [from, want, why] of canon) {
  const got = canonicalName(from, mg);
  const ok = got === want;
  if (!ok) fails++;
  console.log((ok ? "PASS  " : "FAIL  ") + `${why}: ${JSON.stringify(got)}` + (ok ? "" : ` want ${JSON.stringify(want)}`));
}
const noMerges = canonicalName("Jeremey Jonker (Infinity Ventures)", { alias: new Map(), umbrella: new Map(), label: new Map() });
const okNo = noMerges === "Jeremey Jonker (Infinity Ventures)";
if (!okNo) fails++;
console.log((okNo ? "PASS  " : "FAIL  ") + "without a confirmed merge, a spelling is never changed");

console.log(fails ? `\n${fails} FAILED` : "\nall green");
process.exit(fails ? 1 : 0);
