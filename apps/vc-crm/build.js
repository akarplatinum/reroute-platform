#!/usr/bin/env node
// Assemble the .assets/ directory that Cloudflare Pages serves.
// Copies the UI and the read-only data out of the repo so wrangler can bundle
// them as static assets, and drops src/worker.js in as _worker.js so Pages runs
// it in "advanced mode" (the Worker gates every request before assets are served).
// CRM state is no longer seeded from disk — it lives in D1 (see schema.sql and
// migrate-to-d1.js). data/crm.json remains only as a local/offline mirror.
const fs = require("fs");
const path = require("path");

const ROOT = __dirname;
const OUT = path.join(ROOT, ".assets");

function cp(src, dest) {
  fs.mkdirSync(path.dirname(dest), { recursive: true });
  fs.copyFileSync(src, dest);
  console.log("  +", path.relative(ROOT, dest));
}

fs.rmSync(OUT, { recursive: true, force: true });
fs.mkdirSync(OUT, { recursive: true });

cp(path.join(ROOT, "public/index.html"), path.join(OUT, "index.html"));
cp(path.join(ROOT, "public/login.html"), path.join(OUT, "login.html"));
// The guest-facing portal. Served by the Worker at /p/<token>; the file itself
// is inert without a valid token.
cp(path.join(ROOT, "public/portal.html"), path.join(OUT, "portal.html"));

// read-only data served to the app
cp(path.join(ROOT, "data/vcs.json"), path.join(OUT, "data/vcs.json"));
cp(path.join(ROOT, "data/competitors.json"), path.join(OUT, "data/competitors.json"));
cp(path.join(ROOT, "data/company.md"), path.join(OUT, "data/company.md"));
// The house voice: what ReRoute is (deck), the background (company.md, above)
// and how an intro request is written (playbook). Every generator loads all
// three, so editing these files and redeploying changes how the CRM writes
// without touching any code.
cp(path.join(ROOT, "data/intro_playbook.md"), path.join(OUT, "data/intro_playbook.md"));
cp(path.join(ROOT, "data/deck.md"), path.join(OUT, "data/deck.md"));
// Sean's own writing, the authority on register. Ships with the other grounding
// files: houseVoice() reads it as an asset, and a missing one loads as "" and
// silently reverts every draft to the flat house voice with nothing to show for it.
cp(path.join(ROOT, "data/voice_sample.md"), path.join(OUT, "data/voice_sample.md"));
// The humanizer guide, vendored from the skill because the Worker has no
// filesystem and cannot read ~/.claude/skills. Missing, the cleanup pass falls
// back to the condensed rules rather than failing.
cp(path.join(ROOT, "data/humanizer.md"), path.join(OUT, "data/humanizer.md"));
// The founder voice: authoritative on shape and tone, and it reverses the
// labelled-list format the playbook shapes used to describe.
cp(path.join(ROOT, "data/founder_voice.md"), path.join(OUT, "data/founder_voice.md"));

// Pages advanced mode: the Worker runs first for every request.
cp(path.join(ROOT, "src/worker.js"), path.join(OUT, "_worker.js"));

console.log("Built .assets/ (Pages)");
