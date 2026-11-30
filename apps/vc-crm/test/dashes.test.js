// The em-dash rule, enforced rather than requested.
//
// data/intro_playbook.md spends a rule on it and the system prompt repeats it, and
// a model still lands one occasionally. plainDashes() is what makes it true, so it
// is worth a test: the rule is a punctuation substitution, and a substitution that
// mangles a date range or leaves a comma against a full stop is worse than the dash
// it replaced.
const fs = require("fs");
const src = fs.readFileSync(require("path").join(__dirname, "..", "src", "worker.js"), "utf8");
const block = src.match(/function plainDashes\(text\) \{[\s\S]*?\n\}/);
if (!block) {
  console.log("FAIL  plainDashes is no longer in the Worker");
  process.exit(1);
}
const plainDashes = new Function(`${block[0]}\nreturn plainDashes;`)();

let fails = 0;
const eq = (name, got, want) => {
  const ok = got === want;
  console.log((ok ? "PASS  " : "FAIL  ") + name + (ok ? "" : `\n      got ${JSON.stringify(got)}\n     want ${JSON.stringify(want)}`));
  if (!ok) fails++;
};

eq("a spaced em dash becomes a comma", plainDashes("Sean — the founder"), "Sean, the founder");
eq("an unspaced one does too", plainDashes("one thing—another"), "one thing, another");
eq("an en dash used as punctuation is the same case", plainDashes("Zak – intro to Sean?"), "Zak, intro to Sean?");
eq("a number range stays a range", plainDashes("2019—2024"), "2019-2024");
eq("a spaced number range too", plainDashes("$2M — $3M"), "$2M, $3M");
eq("a range between digits with an en dash", plainDashes("2–3 sentences"), "2-3 sentences");
eq("a dash opening a line leaves no comma behind", plainDashes("— and then this"), "and then this");
eq("nor one at the end", plainDashes("that is the ask —"), "that is the ask");
eq("two in a row collapse to one comma", plainDashes("a — b — c"), "a, b, c");
eq("a comma is not left standing before a full stop", plainDashes("the whole raise —."), "the whole raise.");
eq("a hyphen is left alone", plainDashes("first-touch email"), "first-touch email");
eq("text with no dashes is untouched", plainDashes("Hi Zak,\n\nOne ask.\n\nSean"), "Hi Zak,\n\nOne ask.\n\nSean");
eq("null is empty, not the string null", plainDashes(null), "");

// The subject line the composer suggests has to obey the playbook's first rule.
const html = fs.readFileSync(require("path").join(__dirname, "..", "public", "index.html"), "utf8");
// The placeholder's own value contains quotes (it is a template expression), so
// the whole line is the unit to look at, not an attribute matched on quotes.
const ph = (html.split("\n").find((l) => l.includes('id="im-subject"')) || "");
eq("the suggested subject carries no dash", /[—–]/.test(ph), false);
// The subject is a fixed format now rather than a sentence the model writes, so
// what this line has to prove is that the field is seeded with that format.
eq("and it offers the house format", /introSubjectJS\(v\)/.test(ph), true);

console.log(fails ? `\n${fails} FAILED` : "\nall green");
process.exit(fails ? 1 : 0);
