#!/usr/bin/env node
// Direct delivery is intentionally disabled. Fundraising messages must pass the
// approved, leased CRM outbox contract; this entry point must not bypass it.
// --dry-run validates and previews only. --check is an explicitly enabled SMTP
// authentication probe and never sends DATA or an email.
const fs = require("fs");
const { smtpSend, validateHeaders } = require("./mailer.js");
function option(argv, name) {
  const i = argv.indexOf(`--${name}`);
  return i >= 0 ? argv[i + 1] || "" : "";
}
async function main({ argv = process.argv.slice(2), env = process.env, send = smtpSend, log = console.log } = {}) {
  if (argv.includes("--check")) {
    if (env.RR_ENABLE_LIVE_DELIVERY !== "1") throw new Error("live SMTP authentication check is disabled");
    if (!env.ZOHO_USER || !env.ZOHO_PASS) throw new Error("SMTP credentials are unavailable");
    await send({ verifyOnly: true, allowLive: true });
    log("SMTP authentication checked; no message sent");
    return { outcome: "authentication_checked", sent: false };
  }
  if (!argv.includes("--dry-run")) throw new Error("direct sending is disabled; use the approved CRM outbox");
  const to = option(argv, "to"), subject = option(argv, "subject");
  validateHeaders({ to, subject });
  const bodyFile = option(argv, "body-file");
  const body = bodyFile ? fs.readFileSync(bodyFile, "utf8") : option(argv, "body");
  if (!body) throw new Error("message body required for preview");
  log(`PREVIEW ONLY: ${to}; subject: ${subject}; ${Buffer.byteLength(body)} body bytes; no files uploaded or message sent`);
  return { outcome: "preview", sent: false };
}
if (require.main === module) main().catch((error) => { console.error(error.message); process.exitCode = 1; });
module.exports = { main };
