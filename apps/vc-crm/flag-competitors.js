#!/usr/bin/env node
// Keeps competitors out of the investor lists.
//
// A fund that backed a direct competitor is a conflict, not a target, and a
// competitor named in `relevant_portfolio` is worse than useless: it reads as a
// reason to like the fund, and that text is shown to the outside people Sean
// asks for introductions. This moves those bullets into `conflicts`, where the
// CRM's Competitors view already surfaces them.
//
// Matching is on the leading name of a portfolio bullet ("Thrasio — first check
// into…"), not a substring search. Substring matching reports every fund whose
// write-up contains the English word "pattern".
//
//   node flag-competitors.js            report only
//   node flag-competitors.js --apply    write the changes

const fs = require("fs");
const path = require("path");

const VCS = path.join(__dirname, "data", "vcs.json");
const COMPS = path.join(__dirname, "data", "competitors.json");
const APPLY = process.argv.includes("--apply");

// Names that collide with an unrelated company or an ordinary word. Left out of
// matching entirely rather than guessed at.
// Sean's read on his own competitive set: Pattern Brands is Pattern, so a
// bullet naming either lands on the same competitor.
const SAME_COMPANY = { "pattern brands": "Pattern" };

const NOT_THE_SAME_COMPANY = {
  "perch interactive": "in-store retail displays, unrelated to Perch the aggregator",
  patterns: "AI/data automation tooling, unrelated to Pattern",
  "pattern recognition": "not a company",
};

const clean = (s) => s.replace(/\((fka|merged with)([^)]*)\)/gi, "$2").trim();
const variants = (name) =>
  clean(name)
    .split(/\s*\/\s*/)
    .map((s) => s.trim())
    .filter((s) => s.length > 3);

// "Thrasio — co-founder / co-CEO" -> "thrasio"
const leadName = (bullet) => bullet.split(/\s+[—–]\s+|\s+-\s+|\s*\(/)[0].trim().toLowerCase();

function main() {
  const vcs = JSON.parse(fs.readFileSync(VCS, "utf8"));
  const comps = JSON.parse(fs.readFileSync(COMPS, "utf8"));

  const index = new Map();
  for (const c of comps) for (const v of variants(c.name)) index.set(v.toLowerCase(), c);

  const changed = [];
  let moved = 0;
  for (const inv of vcs) {
    const keep = [];
    const found = [];
    for (const bullet of inv.relevant_portfolio || []) {
      const lead = leadName(bullet);
      if (NOT_THE_SAME_COMPANY[lead]) {
        keep.push(bullet);
        continue;
      }
      const hit = index.get(SAME_COMPANY[lead] ? SAME_COMPANY[lead].toLowerCase() : lead);
      if (!hit) {
        keep.push(bullet);
        continue;
      }
      found.push({ competitor: hit.name, bullet });
    }
    if (!found.length) continue;

    // Captured before the push below: conflicts may be the same array object,
    // and reading it afterwards would report every investor as already flagged.
    const wasFlagged = !!(inv.conflicts || []).length;
    const conflicts = inv.conflicts || [];
    for (const f of found) {
      const note = `Backed ${f.competitor} — ${f.bullet.split(/\s+[—–]\s+/).slice(1).join(" — ") || f.bullet}`;
      if (!conflicts.some((c) => c.toLowerCase().includes(f.competitor.toLowerCase()))) conflicts.push(note);
      moved++;
    }
    changed.push({ firm: inv.firm, id: inv.id, wasFlagged, found: found.map((f) => f.competitor) });
    if (APPLY) {
      inv.relevant_portfolio = keep;
      inv.conflicts = conflicts;
    }
  }

  console.log(`${changed.length} investors name a competitor in their portfolio (${moved} bullets)\n`);
  for (const c of changed) {
    console.log(`  ${c.firm}${c.wasFlagged ? "" : "   [was NOT flagged]"}`);
    console.log(`      ${c.found.join(", ")}`);
  }
  const newlyFlagged = changed.filter((c) => !c.wasFlagged).length;
  console.log(`\n${newlyFlagged} of them carried no conflict note at all before this.`);

  if (APPLY) {
    fs.writeFileSync(VCS, JSON.stringify(vcs, null, 1));
    console.log("\nWritten. Those bullets now sit in conflicts, so the Competitors view catches them");
    console.log("and no guest board can present a competitor as a reason to like a fund.");
  } else {
    console.log("\nReport only. Re-run with --apply to write it.");
  }
}

main();
