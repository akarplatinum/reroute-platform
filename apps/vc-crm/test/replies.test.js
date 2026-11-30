// Drive the real sync/replies.js against a fake IMAP server and a fake CRM API.
// The mailbox contains a genuine reply, an unrelated message, a reply to an
// intro we are not watching, and Sean's own follow-up quoting his own id.
const http = require("http");
const tls = require("tls");
const fs = require("fs");
const DIR = __dirname;

const WATCHED = "<aaaa-1111@getreroute.com>";
const OTHER = "<bbbb-2222@getreroute.com>";
const UNWATCHED = "<cccc-3333@getreroute.com>";

const watching = [
  { id: 1, message_id: WATCHED, to_email: "zak@1517fund.com", to_name: "Zak", subject: "Brian — intro to Sean?", sent_at: Date.now() - 3 * 864e5 },
  { id: 2, message_id: OTHER, to_email: "danielle@1517fund.com", to_name: "Danielle", subject: "Mike — intro to Sean?", sent_at: Date.now() - 864e5 },
];

// message number -> raw headers
const MAILBOX = {
  1: `From: Zak Slayback <zak@1517fund.com>\r\nDate: Fri, 14 Aug 2026 09:15:00 -0700\r\nSubject: Re: Brian — intro to Sean?\r\nMessage-ID: <reply-1@1517fund.com>\r\nIn-Reply-To: ${WATCHED}\r\nReferences: ${WATCHED}\r\n`,
  2: `From: Newsletter <news@example.com>\r\nDate: Fri, 14 Aug 2026 08:00:00 -0700\r\nSubject: Weekly digest\r\nMessage-ID: <news-1@example.com>\r\n`,
  3: `From: Someone <who@example.com>\r\nDate: Fri, 14 Aug 2026 10:00:00 -0700\r\nSubject: Re: something else\r\nMessage-ID: <reply-2@example.com>\r\nIn-Reply-To: ${UNWATCHED}\r\n`,
  // Sean's own follow-up in his own thread: must NOT count as a reply.
  4: `From: Sean <sean@getreroute.com>\r\nDate: Fri, 14 Aug 2026 11:00:00 -0700\r\nSubject: Re: Mike — intro to Sean?\r\nMessage-ID: <selfnudge@getreroute.com>\r\nIn-Reply-To: ${OTHER}\r\n`,
  // A folded References header, which is how real servers send long ones.
  5: `From: Late Replier <late@fund.com>\r\nDate: Fri, 14 Aug 2026 12:00:00 -0700\r\nSubject: Re: Mike\r\nMessage-ID: <reply-3@fund.com>\r\nReferences: <unrelated@x.com>\r\n\t${OTHER}\r\n`,
};

let posted = null;
const api = http.createServer((req, res) => {
  res.setHeader("content-type", "application/json");
  if (req.method === "GET") return res.end(JSON.stringify({ watching, now: Date.now() }));
  let b = "";
  req.on("data", (c) => (b += c));
  req.on("end", () => {
    posted = JSON.parse(b);
    res.end(JSON.stringify({ ok: true, marked: posted.replies.length }));
  });
});

const log = [];
const imap = tls.createServer(
  { key: fs.readFileSync(DIR + "/key.pem"), cert: fs.readFileSync(DIR + "/cert.pem") },
  (sock) => {
    sock.setEncoding("utf8");
    sock.write("* OK fake IMAP ready\r\n");
    sock.on("data", (chunk) => {
      for (const line of chunk.split("\r\n").filter(Boolean)) {
        const [tag, cmd, ...rest] = line.split(" ");
        const up = (cmd || "").toUpperCase();
        log.push(up);
        // The refusal case is keyed off the login itself rather than an env var,
        // because this server runs in the parent process and would never see a
        // variable set on the child.
        if (up === "LOGIN") sock.write(line.includes("refused@") ? `${tag} NO [ALERT] You are yet to enable IMAP for your account\r\n` : `${tag} OK logged in\r\n`);
        else if (up === "SELECT") sock.write(`* 5 EXISTS\r\n${tag} OK [READ-WRITE] selected\r\n`);
        else if (up === "SEARCH") {
          log.push("SEARCH_ARGS:" + rest.join(" "));
          sock.write(`* SEARCH 1 2 3 4 5\r\n${tag} OK done\r\n`);
        } else if (up === "FETCH") {
          for (const n of Object.keys(MAILBOX)) {
            const h = MAILBOX[n];
            sock.write(`* ${n} FETCH (BODY[HEADER.FIELDS (MESSAGE-ID IN-REPLY-TO REFERENCES FROM DATE SUBJECT)] {${h.length}}\r\n${h})\r\n`);
          }
          sock.write(`${tag} OK done\r\n`);
        } else if (up === "LOGOUT") {
          sock.write(`* BYE\r\n${tag} OK bye\r\n`);
          sock.end();
        } else sock.write(`${tag} OK\r\n`);
      }
    });
  }
);

api.listen(8098, "127.0.0.1", () =>
  imap.listen(8993, "127.0.0.1", () => {
    const { spawn } = require("child_process");
    const child = spawn(process.execPath, [require("path").join(__dirname, "..", "sync", "replies.js")], {
      env: {
        ...process.env,
        RR_URL: "http://127.0.0.1:8098",
        RR_TOKEN: "test",
        ZOHO_USER: "sean@getreroute.com",
        ZOHO_PASS: "pw",
        IMAP_HOST: "127.0.0.1",
        IMAP_PORT: "8993",
        NODE_TLS_REJECT_UNAUTHORIZED: "0",
      },
      stdio: "inherit",
    });
    child.on("exit", (code) => {
      let fails = 0;
      const check = (name, ok, detail) => {
        console.log((ok ? "PASS  " : "FAIL  ") + name + (ok ? "" : "\n      " + detail));
        if (!ok) fails++;
      };
      console.log("\n--- replies.js exited", code);
      check("it exited cleanly", code === 0, `code ${code}`);
      check("it logged in and selected the inbox", log.includes("LOGIN") && log.includes("SELECT"), log.join(","));
      check("it searched by date, not by fetching everything", log.some((l) => l.startsWith("SEARCH_ARGS:SINCE")), log.join(","));
      check("it reported back", !!posted, "nothing posted");
      if (posted) {
        const ids = posted.replies.map((r) => r.message_id).sort();
        check("the genuine reply was matched", ids.includes(WATCHED), JSON.stringify(ids));
        check("a folded References header still matched", ids.includes(OTHER), JSON.stringify(ids));
        check("an unrelated message was ignored", !posted.replies.find((r) => r.from === "news@example.com"), JSON.stringify(posted.replies));
        check("a reply to an intro we are not watching was ignored", !ids.includes(UNWATCHED), JSON.stringify(ids));
        check("Sean's own follow-up did not count as a reply", !posted.replies.find((r) => String(r.from).includes("sean@getreroute.com")), JSON.stringify(posted.replies));
        check("exactly two replies found", posted.replies.length === 2, JSON.stringify(ids));
        const one = posted.replies.find((r) => r.message_id === WATCHED);
        check("the replier's address is recorded", one && one.from === "zak@1517fund.com", JSON.stringify(one));
        check("the reply time comes from the message, not now", one && Math.abs(one.at - Date.parse("Fri, 14 Aug 2026 09:15:00 -0700")) < 1000, one && new Date(one.at).toISOString());
      }
      // ---- and now the refusal path ----
      // Zoho really does answer "NO [ALERT] You are yet to enable IMAP", and the
      // job must say so and exit non-zero rather than exiting 0 in silence.
      //
      // Spawned asynchronously on purpose: the fake IMAP server lives in this
      // process, and spawnSync would block the event loop so it could never
      // answer, turning every refusal assertion into a socket timeout.
      const child2 = require("child_process").spawn(process.execPath, [require("path").join(__dirname, "..", "sync", "replies.js")], {
        env: { ...process.env, RR_URL: "http://127.0.0.1:8098", RR_TOKEN: "test",
               ZOHO_USER: "refused@getreroute.com", ZOHO_PASS: "pw", IMAP_HOST: "127.0.0.1", IMAP_PORT: "8993",
               NODE_TLS_REJECT_UNAUTHORIZED: "0" },
      });
      let said = "";
      child2.stdout.on("data", (d) => (said += d));
      child2.stderr.on("data", (d) => (said += d));
      child2.on("exit", (code2) => {
        check("a refused login exits non-zero", code2 !== 0, `exit ${code2}`);
        check("a refused login is not silent", said.trim().length > 0, JSON.stringify(said));
        check("it repeats the server's reason", /enable IMAP/i.test(said), said.trim());
        check("it names the command that failed", /LOGIN/.test(said), said.trim());
        console.log(fails ? `\n${fails} FAILED` : "\nall green");
        process.exit(fails ? 1 : 0);
      });
    });
  })
);
