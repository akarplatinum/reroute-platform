// Which columns the pipeline board draws. With 193 of 195 deals at Submitted,
// ten columns was furniture, so empty stages are hidden — but hiding them has
// edge cases that are easy to get wrong and invisible until a deal moves.
const fs = require("fs");
const path = require("path");

const html = fs.readFileSync(path.join(__dirname, "..", "public", "index.html"), "utf8");
const src = html.match(/const ALLBOARDCOLS=[\s\S]*?\n\}/)[0];
const pre = `const FLOW=["submitted","intro","meeting_accepted","meeting_booked","followup","diligence","termsheet","signed"];
const TERMINAL=["signed","denied","past"];const isTerm=s=>TERMINAL.includes(s);let CRM={deals:{}};`;
const cols = new Function(`${pre}\n${src}\nreturn (stages)=>{CRM={deals:{}};stages.forEach((s,i)=>CRM.deals["d"+i]={stage:s});return boardCols();};`)();

let fails = 0;
const eq = (name, stages, want) => {
  const got = cols(stages);
  const ok = JSON.stringify(got) === JSON.stringify(want);
  console.log((ok ? "PASS  " : "FAIL  ") + name + (ok ? "" : `\n      got  ${got.join(" | ")}\n      want ${want.join(" | ")}`));
  if (!ok) fails++;
};

// The state the CRM is actually in today.
eq("everything at submitted shows two columns", ["submitted"], ["submitted", "intro"]);
// The bug that prompted this file: appending the next stage put "Intro sent"
// after "Denied" the moment a single firm was passed on.
eq("a denial does not push Intro sent to the end", ["submitted", "denied"], ["submitted", "intro", "denied"]);
eq("nor does a pass", ["submitted", "past"], ["submitted", "intro", "past"]);
eq("both terminal stages keep canonical order", ["submitted", "past", "denied"], ["submitted", "intro", "denied", "past"]);
// An empty stage in the middle is exactly what should be hidden.
eq("an empty middle stage stays hidden", ["submitted", "meeting_booked"], ["submitted", "meeting_booked", "followup"]);
// Submitted is where a new deal lands, so the board always has it.
eq("an empty pipeline still has Submitted", [], ["submitted", "intro"]);
eq("a lone signed deal keeps the entry column", ["signed"], ["submitted", "intro", "signed"]);
eq("a lone denied deal keeps the entry column", ["denied"], ["submitted", "intro", "denied"]);
// Nothing is dropped when everything is in play.
eq(
  "a full pipeline shows every stage",
  ["submitted", "intro", "meeting_accepted", "meeting_booked", "followup", "diligence", "termsheet", "signed", "denied", "past"],
  ["submitted", "intro", "meeting_accepted", "meeting_booked", "followup", "diligence", "termsheet", "signed", "denied", "past"]
);
// The last live stage always has somewhere to advance into.
eq("term sheet offers signed as the next step", ["submitted", "termsheet"], ["submitted", "termsheet", "signed"]);

console.log(fails ? `\n${fails} FAILED` : "\nall green");
process.exit(fails ? 1 : 0);
