#!/usr/bin/env node
// ReRoute CRM — machine client. Runs anywhere with outbound HTTPS: your laptop,
// the EC2 box, a Lambda, CI.
//
// There is deliberately no local database here. Cloudflare D1 stays the single
// source of truth and this only talks to it over the API, so nothing can drift
// out of sync with what the CRM and the guest boards are showing.
//
//   RR_URL    https://reroute-vc-crm.pages.dev   (default)
//   RR_TOKEN  the SYNC_TOKEN secret set on the Worker
//
// Usage:
//   node rr.js state [--secrets]           print the whole CRM as JSON
//   node rr.js backup [dir]                write a timestamped snapshot to disk
//   node rr.js assign "Earnest Sweat" a,b  put firms on someone's board
//   node rr.js unassign "Earnest Sweat" a  take firms off it
//   node rr.js portal "Name" [email]       get (or mint) their link and PIN
//   node rr.js pending                     what is waiting on Sean
//   node rr.js email "Name" [address]      queue their intro ask (the box sends it)
//        --cc a@b.com,c@d.com               copy someone; --bcc does the same, unseen
//        --at "2026-08-20 08:00"            hold it in the queue until then
//   node rr.js note <deal_id> "text"       append a line to the activity log

const fs = require("fs");
const path = require("path");

const URL_BASE = (process.env.RR_URL || "https://reroute-vc-crm.pages.dev").replace(/\/$/, "");
const TOKEN = process.env.RR_TOKEN || "";

if (!TOKEN) {
  console.error("RR_TOKEN is not set. Put it in the environment (see sync/README.md).");
  process.exit(2);
}

async function api(route, { method = "GET", body } = {}) {
  const r = await fetch(`${URL_BASE}${route}`, {
    method,
    headers: {
      authorization: `Bearer ${TOKEN}`,
      ...(body ? { "content-type": "application/json" } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  const text = await r.text();
  let j;
  try {
    j = JSON.parse(text);
  } catch (_) {
    throw new Error(`${r.status} ${text.slice(0, 200)}`);
  }
  if (!r.ok || j.error) throw new Error(j.error || `HTTP ${r.status}`);
  return j;
}

const ids = (s) => String(s || "").split(",").map((x) => x.trim()).filter(Boolean);

async function main() {
  const [cmd, ...rest] = process.argv.slice(2);
  // Flags that take a separate value, so the value is not mistaken for a
  // positional argument. `--cc a@b.com` would otherwise put the cc address in
  // the slot meant for the recipient, which is the wrong person entirely.
  const VALUED = new Set(["--cc", "--bcc", "--at"]);
  // Positional arguments only. Without this a trailing --preview lands in the
  // slot meant for an email address.
  const args = rest.filter((a, i) => !a.startsWith("--") && !(i > 0 && VALUED.has(rest[i - 1])));

  switch (cmd) {
    case "state": {
      const secrets = rest.includes("--secrets") ? "?secrets=1" : "";
      console.log(JSON.stringify(await api(`/api/sync/state${secrets}`), null, 2));
      break;
    }

    case "backup": {
      // PINs are left out on purpose: a nightly snapshot sitting in S3 should
      // not carry live credentials. Pass --secrets when restoring is the point.
      const dir = rest.find((a) => !a.startsWith("--")) || ".";
      const secrets = rest.includes("--secrets") ? "?secrets=1" : "";
      const state = await api(`/api/sync/state${secrets}`);
      fs.mkdirSync(dir, { recursive: true });
      const stamp = new Date().toISOString().replace(/[:.]/g, "-");
      const file = path.join(dir, `crm-${stamp}.json`);
      fs.writeFileSync(file, JSON.stringify(state));
      const deals = Object.keys(state.deals || {}).length;
      console.log(`${file}  ${deals} deals, ${(state.log || []).length} log rows, ${(state.portals || []).length} share links`);
      break;
    }

    case "assign":
    case "unassign": {
      const [name, list] = args;
      if (!name || !list) throw new Error(`usage: rr.js ${cmd} "Full Name" id1,id2`);
      const key = cmd === "assign" ? "add" : "remove";
      const out = await api("/api/sync/assign", { method: "POST", body: { name, [key]: ids(list) } });
      console.log(`${name}: +${out.assigned.length} / -${out.unassigned.length}`);
      break;
    }

    case "portal": {
      const [name, email] = args;
      if (!name) throw new Error('usage: rr.js portal "Full Name" [email]');
      const out = await api("/api/sync/portal", { method: "POST", body: { name, email } });
      console.log(`${out.existing ? "existing" : "created"}\n${out.url}\nPIN: ${out.pin}`);
      break;
    }

    case "pending": {
      const state = await api("/api/sync/state");
      const byToken = Object.fromEntries((state.portals || []).map((p) => [p.token, p]));
      const open = (state.claims || []).filter((c) => !c.accepted && c.status !== "idea");
      if (!open.length) return console.log("Nothing waiting on you.");
      for (const c of open) {
        const who = byToken[c.token] ? byToken[c.token].display || byToken[c.token].name : "someone";
        console.log(`${new Date(c.ts).toISOString().slice(0, 10)}  ${who} → ${c.deal_id}  ${c.status}${c.note ? `  "${c.note}"` : ""}`);
      }
      break;
    }

    case "email": {
      const [name, to] = args;
      if (!name) throw new Error('usage: rr.js email "Full Name" [address] [--cc a@b.com,c@d.com] [--bcc …] [--at "2026-08-20 08:00"]');
      const dry = rest.includes("--preview");
      const flag = (n) => {
        const hit = rest.find((a) => a.startsWith(`--${n}=`));
        if (hit) return hit.slice(n.length + 3);
        const i = rest.indexOf(`--${n}`);
        return i >= 0 ? rest[i + 1] : "";
      };
      // A local time, turned into the instant the Worker holds the message until.
      let send_after = 0;
      const at = flag("at");
      if (at) {
        send_after = new Date(at.replace(" ", "T")).getTime();
        if (!send_after) throw new Error(`could not read --at "${at}" as a date`);
      }
      const out = await api("/api/sync/email", {
        method: "POST",
        body: { name, to, preview: dry, cc: flag("cc"), bcc: flag("bcc"), send_after },
      });
      const copies = [out.cc && out.cc.length ? `cc ${out.cc.join(", ")}` : "", out.bcc && out.bcc.length ? `bcc ${out.bcc.join(", ")}` : ""]
        .filter(Boolean)
        .join(", ");
      if (dry) return console.log(`To: ${out.to}${copies ? `\n${copies}` : ""}\nSubject: ${out.subject}\n\n${out.body}`);
      console.log(
        `queued to ${out.to}${copies ? ` (${copies})` : ""} (${out.firms} firms) — ` +
          (out.send_after ? `held until ${new Date(out.send_after).toLocaleString()}` : "run mailer.js to send")
      );
      break;
    }

    case "note": {
      const [id, ...words] = args;
      if (!id || !words.length) throw new Error('usage: rr.js note <deal_id> "text"');
      await api("/api/sync/log", { method: "POST", body: { id, type: "note", detail: words.join(" ") } });
      console.log("logged");
      break;
    }

    default:
      console.log(fs.readFileSync(__filename, "utf8").split("\n").slice(1, 23).join("\n").replace(/^\/\/ ?/gm, ""));
      process.exit(cmd ? 1 : 0);
  }
}

main().catch((e) => {
  console.error("error:", e.message);
  process.exit(1);
});
