// A firm already on the cap table must not appear in the raise. The money is the
// part that matters: 1517 Fund and 500 Global carry average cheques of roughly a
// million each, so counting them would have shown a $3M round as most of the way
// closed before a single new dollar arrived.
//
// The functions are pulled out of the page rather than reimplemented — a copy of
// capitalFlow() here would pass while the real one regressed.
const fs = require("fs");
const html = fs.readFileSync(require("path").join(__dirname, "..", "public", "index.html"), "utf8");

const grab = (re) => {
  const m = html.match(re);
  if (!m) throw new Error("could not find " + re);
  return m[0];
};
const src = [
  grab(/const ALLBOARDCOLS=[^\n]*\n/),
  grab(/const STAGE_PROB=[^\n]*\n/),
  grab(/const counts=\(\)=>[^\n]*\n/),
  grab(/function num\$\([^\n]*\n/),
  grab(/function capitalFlow\(\)\{[\s\S]*?\n\}\n/),
  grab(/function dealCap\(id\)[^\n]*\n/),
  grab(/const isBacker=[^\n]*\n/),
].join("\n");

// The page's own globals, standing in for a loaded CRM.
const scaffold = `
  const CRM={deals:{},log:[],trash:[]};
  const VCS=[
    {id:"1517",firm:"1517 Fund",check_avg:1000000},
    {id:"500global",firm:"500 Global",check_avg:1500000},
    {id:"equal",firm:"Equal Ventures",check_avg:2000000},
    {id:"sugar",firm:"Sugar Capital",check_avg:500000},
  ];
  const vc=id=>VCS.find(v=>v.id===id);
  const deal=id=>CRM.deals[id];
`;
const api = new Function(`${scaffold}\n${src}\nreturn {CRM,capitalFlow,counts,dealCap,isBacker};`)();
const { CRM, capitalFlow, counts, dealCap, isBacker } = api;

let fails = 0;
const eq = (n, got, want) => {
  const ok = JSON.stringify(got) === JSON.stringify(want);
  console.log((ok ? "PASS  " : "FAIL  ") + n + (ok ? "" : `\n      got ${JSON.stringify(got)} want ${JSON.stringify(want)}`));
  if (!ok) fails++;
};

// One live deal in the round, two backers filed as they are on the live CRM.
CRM.deals.equal = { stage: "diligence", notes: "", ts: 1 };
CRM.deals["1517"] = { stage: "signed", notes: "", ts: 1, backer: true, value: "$0" };
CRM.deals["500global"] = { stage: "signed", notes: "", ts: 1, backer: true, value: "$0" };

eq("a backer reads as one", [isBacker("1517"), isBacker("equal")], [true, false]);

let flow = capitalFlow();
eq("nothing is committed by two previous-round backers", flow.g.committed, 0);
eq("and they are not counted as deals either", flow.n.committed, 0);
eq("the live deal still carries its own weight", flow.g.termsheet, 2000000);
eq("the Signed column does not fill up with them", counts().signed, 0);

// The pin is belt and braces: even priced by hand, a backer stays out.
CRM.deals["1517"].value = "$1.2M";
flow = capitalFlow();
eq("pricing a backer by hand still adds nothing to the round", flow.g.committed, 0);

// And an actual close this round does count, which is the whole point of the bar.
CRM.deals.sugar = { stage: "signed", notes: "", ts: 1, value: "$400K" };
flow = capitalFlow();
eq("a real signature this round is committed", flow.g.committed, 400000);
eq("and it shows in the Signed column", counts().signed, 1);
eq("dealCap reads the deal's own value first", dealCap("sugar"), 400000);
eq("and falls back to the average cheque when there is none", dealCap("equal"), 2000000);

console.log(fails ? `\n${fails} FAILED` : "\nall green");
process.exit(fails ? 1 : 0);
