// Native socket suite retained behind RR_NATIVE_SMTP_TEST=1. Default uses an
// injected protocol socket and makes no network/provider/subprocess calls.
if (process.env.RR_NATIVE_SMTP_TEST === "1") {
// Drive the real sync/mailer.js against a fake D1 API and a fake SMTP server,
// and assert on the envelope + headers it produces for a cc/bcc message.
const http = require("http");
const tls = require("tls");
const fs = require("fs");

const DIR = __dirname;

// A file big enough to span three slices, so the wrapping across slice
// boundaries is exercised rather than assumed. Random bytes: base64 of a
// repeating pattern would hide an off-by-one in the line wrapping.
const CHUNK = 393216;
const DECK = require("crypto").randomBytes(900000);
const DECK_B64 = DECK.toString("base64");
const DECK_SLICES = [];
for (let off = 0; off < DECK.length; off += CHUNK)
  DECK_SLICES.push(DECK.subarray(off, Math.min(DECK.length, off + CHUNK)).toString("base64"));

const PENDING = [
  {
    id: 1,
    token: "abc",
    to_email: "zak@1517fund.com",
    to_name: "Zak Slayback",
    cc: "danielle@1517fund.com, mike@1517fund.com",
    bcc: "sean.private@getreroute.com",
    subject: "Rachel — intro to Sean?",
    body: "Hi Zak,\n\nÜnïcode and a line.\n\nThanks,\nSean",
    created_at: Date.now(),
  },
  {
    id: 2,
    token: "def",
    to_email: "solo@example.com",
    to_name: "Solo",
    cc: "",
    bcc: "",
    subject: "No copies on this one",
    body: "plain and bold and highlit",
    // The formatted copy. A message carrying one goes out as
    // multipart/alternative rather than as bare text/plain.
    body_html: "plain and <b>bold</b> and <mark style=\"background-color:#fef08a\">highlit</mark>",
    created_at: Date.now(),
  },
  {
    id: 3,
    token: "ghi",
    to_email: "fine@example.com",
    to_name: "Fine",
    cc: "refuseme@example.com",
    bcc: "",
    subject: "The cc gets refused",
    body: "plain",
    created_at: Date.now(),
  },
  {
    id: 4,
    token: "jkl",
    to_email: "carrying@example.com",
    to_name: "Carrying",
    cc: "",
    bcc: "",
    subject: "Here is the deck",
    body: "Attached.\n\nSean",
    // The name is deliberately non-ASCII: an em dash in a filename is normal and
    // is not legal raw in a header.
    attachments: JSON.stringify([{ id: 7, name: "ReRoute — seed deck.pdf", mime: "application/pdf", size: DECK.length }]),
    created_at: Date.now(),
  },
];

const reported = [];
const api = http.createServer((req, res) => {
  if (req.method === "GET") {
    res.setHeader("content-type", "application/json");
    const u = new URL(req.url, "http://x");
    if (u.pathname === "/api/sync/file") {
      const seq = Number(u.searchParams.get("seq")) || 0;
      return res.end(
        JSON.stringify({ id: 7, name: "ReRoute — seed deck.pdf", mime: "application/pdf", size: DECK.length, chunks: DECK_SLICES.length, seq, data: DECK_SLICES[seq] })
      );
    }
    return res.end(JSON.stringify({ pending: PENDING }));
  }
  let b = "";
  req.on("data", (c) => (b += c));
  req.on("end", () => {
    const body = JSON.parse(b);
    res.setHeader("content-type", "application/json");
    if (req.url === "/api/sync/outbox/claim") return res.end(JSON.stringify({ mode: "live", pending: PENDING.map(m => ({ ...m, sender: "sean@getreroute.com", reply_to: "", lease_token: "native-fixture-lease", lease_expires_at: Date.now() + 60000, message_id: `<native-fixture-${m.id}@example.invalid>` })) }));
    if (req.url === "/api/sync/outbox/attempt") return res.end(JSON.stringify({ ok: true, mode: "live" }));
    reported.push({ ...body, ok: body.outcome === "provider_accepted" });
    res.end(JSON.stringify({ ok: true }));
  });
});

const sessions = [];
const smtp = tls.createServer(
  { key: fs.readFileSync(DIR + "/key.pem"), cert: fs.readFileSync(DIR + "/cert.pem") },
  (sock) => {
    const s = { rcpt: [], data: "", mailFrom: "" };
    sessions.push(s);
    let inData = false;
    sock.setEncoding("utf8");
    sock.write("220 fake ESMTP\r\n");
    sock.on("data", (chunk) => {
      if (inData) {
        s.data += chunk;
        if (s.data.includes("\r\n.\r\n")) {
          inData = false;
          sock.write("250 OK queued\r\n");
        }
        return;
      }
      for (const line of chunk.split("\r\n").filter(Boolean)) {
        const up = line.toUpperCase();
        if (up.startsWith("EHLO")) sock.write("250 hello\r\n");
        else if (up === "AUTH LOGIN") sock.write("334 VXNlcm5hbWU6\r\n");
        else if (up === "DATA") {
          inData = true;
          sock.write("354 go ahead\r\n");
        } else if (up.startsWith("MAIL FROM")) {
          s.mailFrom = line;
          sock.write("250 OK\r\n");
        } else if (up.startsWith("RCPT TO")) {
          const who = line.replace(/^RCPT TO:/i, "").trim();
          s.rcpt.push(who);
          // Stand in for a real server refusing one address on the copy list.
          if (who.includes("refuseme")) sock.write("550 5.1.1 <refuseme@example.com> User unknown\r\n");
          else sock.write("250 OK\r\n");
        } else if (up === "QUIT") {
          sock.write("221 bye\r\n");
          sock.end();
        } else if (/^[A-Za-z0-9+/=]+$/.test(line)) {
          // base64 auth payloads: username then password
          sock.write(s.gotUser ? "235 auth ok\r\n" : "334 UGFzc3dvcmQ6\r\n");
          s.gotUser = true;
        } else sock.write("250 OK\r\n");
      }
    });
  }
);

api.listen(8099, "127.0.0.1", () =>
  smtp.listen(8465, "127.0.0.1", () => {
    const { spawn } = require("child_process");
    const child = spawn(process.execPath, [require("path").join(__dirname, "..", "sync", "mailer.js")], {
      env: {
        ...process.env,
        RR_URL: "http://127.0.0.1:8099",
        RR_TOKEN: "test",
        RR_ENABLE_LIVE_DELIVERY: "1",
        ZOHO_USER: "sean@getreroute.com",
        ZOHO_PASS: "pw",
        ZOHO_HOST: "127.0.0.1",
        ZOHO_PORT: "8465",
        MAIL_NAME: "Sean",
        NODE_TLS_REJECT_UNAUTHORIZED: "0",
      },
      stdio: "inherit",
    });
    child.on("exit", (code) => {
      console.log("\n--- mailer exited", code);
      let fails = 0;
      const check = (name, ok, detail) => {
        console.log((ok ? "PASS  " : "FAIL  ") + name + (ok ? "" : "\n      " + detail));
        if (!ok) fails++;
      };

      const [a, b, , d] = sessions;
      check("four SMTP sessions", sessions.length === 4, `got ${sessions.length}`);
      if (a) {
        const want = ["<zak@1517fund.com>", "<danielle@1517fund.com>", "<mike@1517fund.com>", "<sean.private@getreroute.com>"];
        check("RCPT TO covers to + cc + bcc, in order", JSON.stringify(a.rcpt) === JSON.stringify(want), JSON.stringify(a.rcpt));
        const headers = a.data.split("\r\n\r\n")[0];
        check("Cc header lists both cc addresses", /^Cc: <danielle@1517fund\.com>, <mike@1517fund\.com>$/m.test(headers), headers);
        check("Bcc appears in no header", !/^Bcc:/im.test(headers), headers);
        check("To header unchanged", /^To: "Zak Slayback" <zak@1517fund\.com>$/m.test(headers), headers);
        check("Cc sits above Subject", headers.indexOf("Cc:") < headers.indexOf("Subject:"), headers);
        const b64 = a.data.split("\r\n\r\n")[1].split("\r\n.\r\n")[0].replace(/\r\n/g, "");
        check("body survives base64 round trip", Buffer.from(b64, "base64").toString("utf8") === PENDING[0].body, JSON.stringify(Buffer.from(b64, "base64").toString("utf8")));
      }
      if (b) {
        check("no-copy message sends one RCPT only", JSON.stringify(b.rcpt) === '["<solo@example.com>"]', JSON.stringify(b.rcpt));
        check("no Cc header when there is no cc", !/^Cc:/im.test(b.data.split("\r\n\r\n")[0]), b.data.split("\r\n\r\n")[0]);
        // ---- bold, italic and highlight survive the wire ----
        //
        // A formatted email is the same message twice. Plain has to come FIRST:
        // a client shows the last part it understands, so the order is what makes
        // a text-only reader get sentences instead of markup.
        {
          const bh = b.data.split("\r\n\r\n")[0];
          check("a formatted message is multipart/alternative", /^Content-Type: multipart\/alternative; boundary="/m.test(bh), bh);
          check("and declares no encoding on the envelope", !/^Content-Transfer-Encoding:/m.test(bh), bh);
          const abound = (/boundary="([^"]+)"/.exec(bh) || [])[1];
          const secs = b.data.split(`--${abound}`);
          check("two bodies and a closing boundary", secs.length === 4 && secs[3].startsWith("--"), `${secs.length} sections`);
          check("plain comes first", /Content-Type: text\/plain/.test(secs[1]), secs[1].slice(0, 80));
          check("html comes second", /Content-Type: text\/html/.test(secs[2]), secs[2].slice(0, 80));
          const dec = (sec) => Buffer.from(sec.split("\r\n\r\n").slice(1).join("\r\n\r\n").replace(/\r\n/g, "").trim(), "base64").toString("utf8");
          check("the plain part is the plain text", dec(secs[1]) === PENDING[1].body, JSON.stringify(dec(secs[1])));
          check("the html part keeps the tags", dec(secs[2]) === PENDING[1].body_html, JSON.stringify(dec(secs[2])));
        }
      }
      if (d) {
        const headers = d.data.split("\r\n\r\n")[0];
        const bound = (headers.match(/boundary="([^"]+)"/) || [])[1];
        check("a message with a file is multipart/mixed", /^Content-Type: multipart\/mixed; boundary="/m.test(headers), headers);
        check("no Content-Transfer-Encoding on the envelope itself", !/^Content-Transfer-Encoding:/m.test(headers), headers);
        const body = d.data.slice(d.data.indexOf("\r\n\r\n") + 4);
        const parts = body.split(`--${bound}`);
        check("two parts and a closing boundary", parts.length === 4 && parts[3].startsWith("--"), `${parts.length} sections`);
        if (parts.length >= 3) {
          const text = parts[1].split("\r\n\r\n").slice(1).join("\r\n\r\n").trim();
          check(
            "the text part still round-trips",
            Buffer.from(text.replace(/\r\n/g, ""), "base64").toString("utf8") === PENDING[3].body,
            JSON.stringify(Buffer.from(text.replace(/\r\n/g, ""), "base64").toString("utf8").slice(0, 80))
          );
          const head2 = parts[2].split("\r\n\r\n")[0];
          check("the attachment declares its type, with the name Content-Type asks for", /Content-Type: application\/pdf; name="ReRoute _ seed deck\.pdf"/.test(head2), head2);
          check("it is marked as an attachment, with a name", /Content-Disposition: attachment; filename="ReRoute _ seed deck\.pdf"/.test(head2), head2);
          check("the non-ASCII name survives in the RFC 2231 form", /filename\*=UTF-8''ReRoute%20%E2%80%94%20seed%20deck\.pdf/.test(head2), head2);
          const data = parts[2].split("\r\n\r\n").slice(1).join("\r\n\r\n").replace(/\r\n$/, "");
          const lines = data.split("\r\n").filter(Boolean);
          check("every base64 line but the last is 76 characters", lines.slice(0, -1).every((l) => l.length === 76), `widths ${[...new Set(lines.slice(0, -1).map((l) => l.length))].join(",")}`);
          check("the file arrives byte for byte, across all three slices", data.replace(/\r\n/g, "") === DECK_B64, `${data.replace(/\r\n/g, "").length} chars vs ${DECK_B64.length}`);
        }
      }
      check("the three good ones reported success", reported.filter((r) => r.ok === true).length === 3, JSON.stringify(reported.map((r) => r.ok)));
      const bad = reported.find((r) => r.ok === false);
      check("the refused message reported a failure", !!bad, JSON.stringify(reported));
      if (bad) {
        check("the failure names the address that was refused", /refuseme@example\.com/.test(bad.error), bad.error);
        check("the failure names the step", /RCPT TO/i.test(bad.error), bad.error);
        check("the failure never carries the password", !bad.error.includes(Buffer.from("pw").toString("base64")) && !bad.error.includes("pw\r"), bad.error);
      }
      console.log(fails ? `\n${fails} FAILED` : "\nall green");
      process.exit(fails ? 1 : 0);
    });
  })
);

} else {
const assert = require("assert");
const { EventEmitter } = require("events");
process.env.ZOHO_USER = "sender@example.invalid";
process.env.ZOHO_PASS = "fixture-password";
const { smtpSend } = require("../sync/mailer.js");
class FixtureSocket extends EventEmitter {
  constructor(mode = "accepted") {
    super(); this.mode = mode; this.writes = []; this.auth = 0; this.inData = false;
    queueMicrotask(() => this.emit("data", "220 fixture ESMTP\r\n"));
  }
  setEncoding() {} setTimeout() {}
  destroy() { this.destroyed = true; }
  end() { queueMicrotask(() => this.emit("close")); }
  answer(s) { queueMicrotask(() => this.emit("data", s + "\r\n")); }
  write(s) {
    this.writes.push(s);
    if (this.inData) {
      if (s.includes("\r\n.\r\n")) {
        if (this.mode === "lost_acceptance") queueMicrotask(() => this.emit("error", Error("response lost")));
        else this.answer(this.mode === "final_rejected" ? "550 content rejected" : "250 accepted");
      }
      return true;
    }
    if (s.startsWith("EHLO")) this.answer("250 fixture");
    else if (s === "AUTH LOGIN\r\n") { this.auth = 1; this.answer("334 username"); }
    else if (this.auth === 1) { this.auth = 2; this.answer("334 password"); }
    else if (this.auth === 2) { this.auth = 0; this.answer("235 authenticated"); }
    else if (s.startsWith("MAIL FROM")) this.answer("250 sender");
    else if (s.startsWith("RCPT TO")) this.answer(this.mode === "recipient_rejected" ? "550 unknown recipient" : "250 recipient");
    else if (s === "DATA\r\n") { this.inData = true; this.answer("354 send content"); }
    return true;
  }
}
const stable = "<persisted-fixture-7@example.invalid>";
const args = { allowLive: true, from: "sender@example.invalid", replyTo: "reply@example.invalid", messageId: stable, to: "target@example.invalid", toName: "Target", cc: "copy@example.invalid", bcc: "hidden@example.invalid", subject: "Fixture only", body: "Unicode ü and a body", beforeTransmit: async () => {} };
function run(mode, overrides = {}) {
  let socket; const outcome = smtpSend({ ...args, ...overrides }, { connect() { socket = new FixtureSocket(mode); return socket; } });
  return { outcome, get socket() { return socket; } };
}
(async () => {
  let checks = 0;
  const check = (name, ok) => { assert(ok, name); checks++; console.log("PASS " + name); };
  const first = run("accepted"); const result = await first.outcome; const wire = first.socket.writes.join("");
  check("preassigned Message-ID survives the actual SMTP formatter", wire.includes("Message-ID: " + stable + "\r\n") && result.messageId === stable);
  check("to cc bcc recipients enter the SMTP envelope", ["target", "copy", "hidden"].every(n => wire.includes(`RCPT TO:<${n}@example.invalid>`)));
  const header = wire.slice(wire.indexOf("From:"), wire.indexOf("\r\n\r\n", wire.indexOf("From:")));
  check("Bcc is absent from headers", !/^Bcc:/im.test(header));
  check("reviewed sender and reply-to preserved without configured display override", /^From: <sender@example\.invalid>/m.test(header) && /^Reply-To: <reply@example\.invalid>/m.test(header));
  check("Unicode body survives encoding", wire.includes(Buffer.from(args.body).toString("base64")));
  check("known provider acceptance is returned", result.outcome === "provider_accepted");
  const lost = run("lost_acceptance"); let unknown;
  try { await lost.outcome; } catch (e) { unknown = e; }
  check("lost final reply is delivery_unknown with stable identity", unknown && unknown.deliveryOutcome === "delivery_unknown" && unknown.messageId === stable && !unknown.retryable);
  let guard = false; const refused = run("recipient_rejected", { beforeTransmit: async () => { guard = true; } }); let rejected;
  try { await refused.outcome; } catch (e) { rejected = e; }
  check("recipient refusal is known pre-accept and permanent", rejected && rejected.deliveryOutcome === "retryable_pre_accept_failure" && rejected.retryable === false && !guard);
  const finalReject = run("final_rejected"); let explicit;
  try { await finalReject.outcome; } catch (e) { explicit = e; }
  check("explicit final rejection is not ambiguous or automatically retryable", explicit && explicit.deliveryOutcome === "retryable_pre_accept_failure" && !explicit.retryable);
  const blocked = run("accepted", { beforeTransmit: async () => { throw Error("lease revoked"); } }); let fence;
  try { await blocked.outcome; } catch (e) { fence = e; }
  check("stale guard prevents SMTP DATA and is not auto-retryable", fence && !blocked.socket.writes.some(x => x === "DATA\r\n") && !fence.retryable);
  const deck = Buffer.from("immutable fixture deck bytes").toString("base64");
  const formatted = run("accepted", { bodyHtml: "<b>Fixture</b>", attachments: [{ name: "ReRoute — fixture.pdf", mime: "application/pdf", data: deck }] }); await formatted.outcome;
  const fw = formatted.socket.writes.join("");
  check("HTML alternative nests within mixed attachment envelope", fw.includes("multipart/mixed") && fw.includes("multipart/alternative") && fw.indexOf("text/plain") < fw.indexOf("text/html"));
  check("attachment payload and encoded filename retained", fw.includes(deck) && fw.includes("filename*=UTF-8''ReRoute%20%E2%80%94%20fixture.pdf"));
  let sockets = 0;
  await assert.rejects(smtpSend({ ...args, from: "other@example.invalid" }, { connect() { sockets++; } }), /approved sender/);
  check("sender mismatch blocks before any socket", sockets === 0);
  console.log(`${checks}/${checks} protocol checks passed using injected fixture socket; native TCP/TLS NOT exercised. Set RR_NATIVE_SMTP_TEST=1 for opt-in local integration.`);
})().catch(error => { console.error(error.stack); process.exitCode = 1; });
}
