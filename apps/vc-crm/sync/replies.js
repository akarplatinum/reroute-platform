#!/usr/bin/env node
// ReRoute CRM — reply watcher. Reads your Zoho mailbox over IMAP, works out
// which intro emails have been answered, and tells the CRM.
//
// Why this and not an open-tracking pixel: an open tells you a mail client
// loaded an image, a reply tells you a person answered. 1517's own advice about
// tracked deck links is that people dislike knowing they are watched, and the
// objection is the same either way. Nothing here touches the recipient; it reads
// Sean's own inbox.
//
// How it matches: every message the mailer sends carries a Message-ID we minted
// and stored. A reply names that id in In-Reply-To, and usually in References
// too. So this fetches the headers of recent inbound mail and looks for our ids
// in those two fields. No parsing of bodies, no guessing by subject line.
//
// Environment (shares the mailer's, plus the IMAP host):
//   RR_URL     https://reroute-vc-crm.pages.dev   (default)
//   RR_TOKEN   the SYNC_TOKEN secret set on the Worker
//   ZOHO_USER  the mailbox to read
//   ZOHO_PASS  the same app-specific password the mailer uses
//   IMAP_HOST  imap.zoho.com (default) — imap.zoho.eu / .in for those regions
//   IMAP_PORT  993 (default, implicit TLS)
//   IMAP_DAYS  how far back to look, default 30
//
// Usage:
//   node replies.js            check the mailbox and report what came back
//   node replies.js --dry-run  show the matches, tell the CRM nothing
//   node replies.js --check    log in to IMAP and hang up

const tls = require("tls");

const URL_BASE = (process.env.RR_URL || "https://reroute-vc-crm.pages.dev").replace(/\/$/, "");
const TOKEN = process.env.RR_TOKEN || "";
const USER = process.env.ZOHO_USER || "";
const PASS = process.env.ZOHO_PASS || "";
const HOST = process.env.IMAP_HOST || "imap.zoho.com";
const PORT = Number(process.env.IMAP_PORT || 993);
const DAYS = Number(process.env.IMAP_DAYS || 30);

const DRY = process.argv.includes("--dry-run");
const CHECK = process.argv.includes("--check");

async function api(route, opts = {}) {
  const r = await fetch(`${URL_BASE}${route}`, {
    method: opts.method || "GET",
    headers: { authorization: `Bearer ${TOKEN}`, ...(opts.body ? { "content-type": "application/json" } : {}) },
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  const j = await r.json().catch(() => ({ error: `HTTP ${r.status}` }));
  if (!r.ok || j.error) throw new Error(j.error || `HTTP ${r.status}`);
  return j;
}

// ---- a very small IMAP client (implicit TLS, LOGIN) ------------------------
// Four commands: LOGIN, SELECT, SEARCH, FETCH. Dependency-free for the same
// reason the mailer is: this box should not need an npm install to read mail.
function imap() {
  return new Promise((resolve, reject) => {
    const socket = tls.connect({ host: HOST, port: PORT, servername: HOST }, () => {});
    socket.setEncoding("utf8");
    socket.setTimeout(60000);

    let buffer = "";
    let waiting = null;
    let tag = 0;
    let connected = false;
    // A failure has to be reported to whoever is actually waiting. Once the
    // connection promise has resolved, rejecting it again is a no-op, so an
    // error after that point (a NO to LOGIN, say) would settle nothing at all:
    // the command's promise would hang, the socket would close, the event loop
    // would drain, and node would exit 0 having printed nothing. So errors go to
    // the in-flight command first, and only fall back to the connection.
    const fail = (e) => {
      const err = e instanceof Error ? e : new Error(String(e));
      socket.destroy();
      if (waiting) {
        const w = waiting;
        waiting = null;
        return w.reject(err);
      }
      if (!connected) return reject(err);
      // Nothing is waiting and the caller already has the client: the only way
      // this is visible is to make the next command fail immediately.
      dead = err;
    };
    let dead = null;
    socket.on("timeout", () => fail(new Error("IMAP timed out")));
    socket.on("error", fail);
    socket.on("data", (chunk) => {
      buffer += chunk;
      if (!waiting) return;
      // A tagged response ends the command: "a3 OK ...". Untagged lines (* ...)
      // are the payload and keep arriving until then.
      const done = new RegExp(`^${waiting.tag} (OK|NO|BAD)([^\r\n]*)`, "m").exec(buffer);
      if (!done) return;
      const payload = buffer;
      buffer = "";
      const w = waiting;
      waiting = null;
      // The server's own words, trimmed: "NO [ALERT] You are yet to enable IMAP
      // for your account" is the whole diagnosis, and swallowing it would leave
      // a silent no-op job.
      if (done[1] !== "OK") return w.reject(new Error(`IMAP ${w.cmd.split(" ")[0]}: ${done[1]}${done[2].trim()}`));
      w.resolve(payload);
    });

    const send = (cmd, label) => {
      if (dead) return Promise.reject(dead);
      const t = `a${++tag}`;
      return new Promise((res, rej) => {
        waiting = { tag: t, resolve: res, reject: rej, cmd: label || cmd };
        socket.write(`${t} ${cmd}\r\n`);
      });
    };

    // The greeting arrives untagged before anything is sent.
    const greeted = new Promise((res) => {
      const onGreet = () => {
        if (!/^\* (OK|PREAUTH)/m.test(buffer)) return;
        buffer = "";
        socket.off("data", onGreet);
        res();
      };
      socket.on("data", onGreet);
    });

    greeted.then(() => {
      connected = true;
      resolve({
        send,
        // The password is never put in an error message: LOGIN is labelled.
        login: () => send(`LOGIN "${USER.replace(/"/g, '\\"')}" "${PASS.replace(/"/g, '\\"')}"`, "LOGIN"),
        close: () => {
          socket.write("aZ LOGOUT\r\n");
          socket.end();
        },
      });
    });
  });
}

const IMAP_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const imapDate = (d) => `${d.getDate()}-${IMAP_MONTHS[d.getMonth()]}-${d.getFullYear()}`;

// Headers arrive folded across lines; unfold before reading a field.
function headerField(block, name) {
  const unfolded = block.replace(/\r?\n[ \t]+/g, " ");
  const m = new RegExp(`^${name}:\\s*(.+)$`, "im").exec(unfolded);
  return m ? m[1].trim() : "";
}

async function main() {
  if (!USER || !PASS) throw new Error("ZOHO_USER and ZOHO_PASS must both be set");
  const client = await imap();
  await client.login();
  if (CHECK) {
    client.close();
    console.log(`auth ok: ${USER} on ${HOST}:${PORT}`);
    return;
  }
  if (!TOKEN) throw new Error("RR_TOKEN is not set");

  const { watching } = await api("/api/sync/replies");
  if (!watching.length) {
    client.close();
    console.log("nothing is waiting on a reply");
    return;
  }
  // Index by id so matching a header is a lookup rather than a scan.
  const byId = new Map(watching.map((w) => [w.message_id, w]));

  await client.send('SELECT "INBOX"');
  const since = new Date(Date.now() - DAYS * 864e5);
  const searchRes = await client.send(`SEARCH SINCE ${imapDate(since)}`);
  const nums = (/^\* SEARCH([^\r\n]*)/m.exec(searchRes)?.[1] || "").trim().split(/\s+/).filter(Boolean);
  if (!nums.length) {
    client.close();
    console.log(`no mail since ${imapDate(since)}`);
    return;
  }

  // Fetch in blocks: one round trip per 200 messages rather than per message.
  const hits = [];
  for (let i = 0; i < nums.length; i += 200) {
    const set = nums.slice(i, i + 200).join(",");
    const res = await client.send(`FETCH ${set} (BODY.PEEK[HEADER.FIELDS (MESSAGE-ID IN-REPLY-TO REFERENCES FROM DATE SUBJECT)])`);
    // Each message's headers come as their own untagged FETCH block.
    for (const block of res.split(/^\* \d+ FETCH /m).slice(1)) {
      const inReplyTo = headerField(block, "In-Reply-To");
      const references = headerField(block, "References");
      if (!inReplyTo && !references) continue;
      const ids = `${inReplyTo} ${references}`.match(/<[^>]+>/g) || [];
      const hit = ids.map((id) => byId.get(id)).find(Boolean);
      if (!hit) continue;
      const from = (headerField(block, "From").match(/<([^>]+)>/) || [null, headerField(block, "From")])[1];
      const dateHeader = headerField(block, "Date");
      const at = Date.parse(dateHeader) || Date.now();
      // Our own message quoted back (a bounce, or Sean's own follow-up) is not a
      // reply from the other person.
      if (String(from).toLowerCase() === USER.toLowerCase()) continue;
      hits.push({ message_id: hit.message_id, at, from, to: hit.to_email, subject: headerField(block, "Subject") });
      byId.delete(hit.message_id);
    }
  }
  client.close();

  if (!hits.length) {
    console.log(`${watching.length} waiting, none answered yet`);
    return;
  }
  for (const h of hits) console.log(`reply from ${h.from} to "${h.subject}" at ${new Date(h.at).toISOString()}`);
  if (DRY) return;
  const out = await api("/api/sync/replies", { method: "POST", body: { replies: hits } });
  console.log(`marked ${out.marked} of ${hits.length}`);
}

main().catch((e) => {
  console.error("error:", e.message);
  process.exit(1);
});
