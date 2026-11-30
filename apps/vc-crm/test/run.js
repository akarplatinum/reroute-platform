#!/usr/bin/env node
// Run every test. No framework: each file prints PASS/FAIL lines and exits
// non-zero if anything failed, which is all a suite this size needs.
//
//   npm test
//
// The two that speak a protocol (mailer, replies) stand up a throwaway TLS
// server on localhost and drive the real client against it, so the SMTP and IMAP
// code is exercised rather than mocked. key.pem/cert.pem are self-signed and
// exist only for that; they are not credentials.
const { spawnSync } = require("child_process");
const path = require("path");
const fs = require("fs");

const FILES = [
  ["portal-save", "guest answers survive transport errors and edits during saving"],
  ["nav", "every view still has a home after the restructure"],
  ["pipeline", "which stage columns the board draws, and in what order"],
  ["backers", "a firm already on the cap table stays out of the raise"],
  ["names", "who counts as the same person, on both sides of the wire"],
  ["addresses", "cc/bcc parsing and what a delay resolves to"],
  ["dashes", "the em-dash rule, enforced rather than requested"],
  ["dossier", "what the composer tells you about the person before you write"],
  ["queue", "what is leaving now, what is held, and what stalled"],
  ["schema", "every migration applies, and every query the code runs"],
  ["spend", "the Bedrock signature, what a call costs, and what stops it"],
  ["workflow", "the intro record end to end, against real SQLite"],
  ["fundraising-calendly", "signed booking events and reschedule reconciliation"],
  ["fundraising-ops", "persistent tasks, bookings, route release and scoped desk access"],
  ["fundraising-safety", "exact approvals, firm reservations and fenced dispatch"],
  ["composer-approval", "review, approval and queue interaction in the existing composer"],
  ["dispatch-safety", "simulation and delivery ambiguity without provider calls"],
  ["prompts", "what the model is actually told, from the real files"],
  ["mailer", "the SMTP conversation, against a fake server"],
  ["replies", "the IMAP reply match, against a fake mailbox"],
];

let failed = 0;
for (const [name, what] of FILES) {
  const file = path.join(__dirname, `${name}.test.js`);
  if (!fs.existsSync(file)) continue;
  process.stdout.write(`\n\x1b[1m${name}\x1b[0m — ${what}\n`);
  const r = spawnSync(process.execPath, [file], { encoding: "utf8" });
  const out = (r.stdout || "") + (r.stderr || "");
  const pass = (out.match(/^PASS/gm) || []).length;
  const fail = (out.match(/^FAIL/gm) || []).length;
  if (r.error || r.status !== 0 || fail || !pass) {
    failed++;
    if (r.error) process.stdout.write(`  Could not run test: ${r.error.message}\n`);
    if (!pass && !fail) process.stdout.write("  No assertion results captured; this is not a passing test.\n");
    process.stdout.write(out.split("\n").filter((l) => !l.startsWith("PASS")).join("\n") + "\n");
    process.stdout.write(`  \x1b[31m${fail} failed\x1b[0m, ${pass} passed\n`);
  } else {
    process.stdout.write(`  \x1b[32m${pass} passed\x1b[0m\n`);
  }
}
process.stdout.write(failed ? `\n\x1b[31m${failed} file(s) failed\x1b[0m\n` : `\n\x1b[32mall green\x1b[0m\n`);
process.exit(failed ? 1 : 0);
