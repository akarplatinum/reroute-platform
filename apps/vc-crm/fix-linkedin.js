#!/usr/bin/env node
// Rewrites every `linkedin` field in data/*.json (and data/raw*/) through the
// normalizer in linkedin.js, so no partner's "LinkedIn" link points at
// Crunchbase / vcsheet / NFX Signal / Wikipedia / a personal site.
//
//   node fix-linkedin.js --dry     report what would change, write nothing
//   node fix-linkedin.js           apply
//
// Edits are made against the file text, not by re-serializing the parsed JSON,
// so each file keeps its existing formatting and the diff stays limited to the
// links that actually moved. Safe to re-run: normalization is idempotent.
//
// data/vcs.json is patched in place rather than rebuilt — `node aggregate.js`
// regenerates it from the raw dirs, which currently hold more investors than
// the live file, so a rebuild would change the dataset as a side effect.
const fs = require("fs");
const path = require("path");
const { normalize, normalizeX } = require("./linkedin");

const DRY = process.argv.includes("--dry");
const DATA = path.join(__dirname, "data");

const TARGETS = [
  path.join(DATA, "vcs.json"),
  path.join(DATA, "custom_investors.json"),
  path.join(DATA, "partner_overrides.json"),
  path.join(DATA, "second_partners.json"),
  ...fs.readdirSync(DATA)
    .filter((d) => /^raw\d*$/.test(d) && fs.statSync(path.join(DATA, d)).isDirectory())
    .flatMap((d) => fs.readdirSync(path.join(DATA, d)).filter((f) => f.endsWith(".json")).map((f) => path.join(DATA, d, f))),
];

// Depth-first walk in key order — the same order the `linkedin` keys appear in
// the file text, which is what lets the textual replacement below line up.
function collect(node, out) {
  if (!node || typeof node !== "object") return;
  // Emit strictly in key order — a nested object listed before this node's own
  // link keys has its links appear first in the text too.
  for (const [k, v] of Object.entries(node)) {
    if ((k === "linkedin" || k === "twitter_x") && typeof v === "string") out.push({ field: k, name: node.name, value: v, hasProfile: typeof node.profile_url === "string" });
    else if (v && typeof v === "object") collect(v, out);
  }
}

// Matches anywhere, not just at line start — some files inline whole partner
// objects on one line, so `"linkedin": ""` can sit mid-line.
const KEY = /"(linkedin|twitter_x)"(\s*:\s*)"((?:[^"\\]|\\.)*)"/g;

let files = 0, total = 0, unresolved = 0;
for (const file of TARGETS) {
  let text, doc;
  try { text = fs.readFileSync(file, "utf8"); doc = JSON.parse(text); } catch (_) { continue; }

  const fields = [];
  collect(doc, fields);

  const changes = [];
  let i = 0;
  const next = text.replace(KEY, (whole, key, sep, raw, offset) => {
    const field = fields[i++];
    // Guard: textual order must match walk order, else leave the file alone.
    if (!field || field.field !== key || field.value !== JSON.parse(`"${raw}"`)) { changes.misaligned = true; return whole; }

    if (key === "twitter_x") {
      const x = normalizeX(field.value);
      if (x === field.value) return whole;
      changes.push({ name: field.name || "?", before: field.value, after: x, moved: "" });
      return `"twitter_x"${sep}${JSON.stringify(x)}`;
    }

    const { linkedin, profile_url } = normalize(field.value, field.name);
    if (linkedin === field.value && !profile_url) return whole;
    changes.push({ name: field.name || "?", before: field.value, after: linkedin, moved: profile_url });
    let out = `"linkedin"${sep}${JSON.stringify(linkedin)}`;
    // Keep the original URL under its own key so the source isn't lost — on its
    // own line when the key sits on one, inline when the object is inline.
    if (profile_url && !field.hasProfile) {
      const line = text.slice(text.lastIndexOf("\n", offset) + 1, offset);
      out += /^[ \t]*$/.test(line) ? `,\n${line}"profile_url"${sep}${JSON.stringify(profile_url)}` : `, "profile_url"${sep}${JSON.stringify(profile_url)}`;
    }
    return out;
  });

  if (changes.misaligned) { console.error(`! ${path.relative(__dirname, file)} — key order mismatch, skipped`); continue; }
  if (!changes.length) continue;

  JSON.parse(next); // never write a file we just broke
  files++; total += changes.length;
  console.log(`\n${path.relative(__dirname, file)} — ${changes.length} fixed`);
  for (const c of changes) {
    if (!c.after) unresolved++;
    console.log(`  ${c.name}: ${c.before} → ${c.after || "(cleared)"}${c.moved ? `  [kept as profile_url: ${c.moved}]` : ""}`);
  }
  if (!DRY) fs.writeFileSync(file, next);
}

console.log(`\n${DRY ? "[dry run] " : ""}${total} link${total === 1 ? "" : "s"} normalized across ${files} file${files === 1 ? "" : "s"}.`);
if (unresolved) console.log(`${unresolved} had no verified LinkedIn profile — add them to data/linkedin_overrides.json and re-run.`);
