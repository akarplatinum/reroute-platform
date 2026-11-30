#!/usr/bin/env node
// Create or reset a CRM login. Prints SQL — passwords never touch a committed file.
//
//   node seed-users.js <username> "<Display Name>" [password] > /tmp/u.sql
//   npx wrangler d1 execute reroute-vc-crm-db --remote --file=/tmp/u.sql
//
// Omit the password and a strong one is generated and printed to stderr.
// Hash must match worker.js hashPassword(): sha256("salt:password"), hex.

const crypto = require("crypto");

const [, , username, display, given] = process.argv;
if (!username || !display) {
  console.error('usage: node seed-users.js <username> "<Display Name>" [password]');
  process.exit(1);
}

// Ambiguity-free alphabet (no O/0, l/1) — these get typed by hand and read aloud.
function generate(len = 20) {
  const alpha = "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789";
  const bytes = crypto.randomBytes(len);
  return [...bytes].map((b) => alpha[b % alpha.length]).join("");
}

const password = given || generate();
const salt = crypto.randomBytes(16).toString("hex");
const hash = crypto.createHash("sha256").update(`${salt}:${password}`).digest("hex");
const u = username.trim().toLowerCase();
const q = (s) => "'" + String(s).replace(/'/g, "''") + "'";

console.log(
  `INSERT INTO users (username, display, salt, pw_hash, created, last_seen)
VALUES (${q(u)}, ${q(display)}, ${q(salt)}, ${q(hash)}, ${Date.now()}, 0)
ON CONFLICT(username) DO UPDATE SET display=excluded.display, salt=excluded.salt, pw_hash=excluded.pw_hash;`
);

console.error(`\n  user:     ${u}\n  password: ${password}\n`);
