// Exercise the Worker's address/schedule helpers and the UI's schedule maths,
// both evaluated from the real source rather than copies.
const fs = require("fs");

const src = fs.readFileSync(require("path").join(__dirname, "..", "src", "worker.js"), "utf8").replace("export default", "const _unused =");
const wk = new Function(`${src}\nreturn { parseAddrs, parseSendAfter, oneAddr, EMAIL_RE };`)();

// schedAt straight out of index.html, so the test cannot drift from the page.
const html = fs.readFileSync(require("path").join(__dirname, "..", "public", "index.html"), "utf8");
const schedSrc = html.match(/function schedAt\(v\)\{[\s\S]*?\n\}/)[0];
const schedAt = new Function(`${schedSrc}\nreturn schedAt;`)();

let fails = 0;
const eq = (name, got, want) => {
  const ok = JSON.stringify(got) === JSON.stringify(want);
  console.log((ok ? "PASS  " : "FAIL  ") + name + (ok ? "" : `\n      got  ${JSON.stringify(got)}\n      want ${JSON.stringify(want)}`));
  if (!ok) fails++;
};

// ---- parseAddrs ----
eq("plain comma list", wk.parseAddrs("a@b.com, c@d.com").list, ["a@b.com", "c@d.com"]);
eq("semicolons and spaces", wk.parseAddrs("a@b.com; c@d.com  e@f.com").list, ["a@b.com", "c@d.com", "e@f.com"]);
eq("pasted display names are unwrapped", wk.parseAddrs('Zak Slayback <zak@1517fund.com>, danielle@1517fund.com').list, ["zak@1517fund.com", "danielle@1517fund.com"]);
eq("case folded", wk.parseAddrs("  Zak@1517Fund.COM ").list, ["zak@1517fund.com"]);
eq("duplicates collapse", wk.parseAddrs("a@b.com, A@B.com").list, ["a@b.com"]);
eq("empty is empty", wk.parseAddrs("").list, []);
eq("undefined is empty", wk.parseAddrs(undefined).list, []);
eq("junk is reported, not dropped", wk.parseAddrs("a@b.com, notanemail").bad, ["notanemail"]);
eq("junk keeps the good one out of .list? no, it is still parsed", wk.parseAddrs("a@b.com, notanemail").list, ["a@b.com"]);
eq("no-tld address is junk", wk.parseAddrs("a@localhost").bad, ["a@localhost"]);
// The paste-from-a-mail-client case: a display name is not a broken address.
eq("display name yields one address", wk.parseAddrs("Zak Slayback <zak@1517fund.com>").list, ["zak@1517fund.com"]);
eq("display name reports nothing bad", wk.parseAddrs("Zak Slayback <zak@1517fund.com>").bad, []);
eq("two display names", wk.parseAddrs("Zak Slayback <zak@1517fund.com>, Danielle Strachman <d@1517fund.com>").list, ["zak@1517fund.com", "d@1517fund.com"]);
eq("two display names report nothing bad", wk.parseAddrs("Zak Slayback <zak@1517fund.com>; Danielle <d@1517fund.com>").bad, []);
eq("quoted display name", wk.parseAddrs('"Slayback, Zak" <zak@1517fund.com>').list, ["zak@1517fund.com"]);
eq("mixed bare and bracketed", wk.parseAddrs("a@b.com, Zak <zak@c.com>").list, ["a@b.com", "zak@c.com"]);
eq("a broken bracketed address is still caught", wk.parseAddrs("Zak <zak@localhost>").bad, ["zak@localhost"]);
eq("cap holds at 10", wk.parseAddrs(Array.from({ length: 14 }, (_, i) => `a${i}@b.com`).join(",")).list.length, 10);

// ---- parseSendAfter ----
eq("0 means send now", wk.parseSendAfter(0), { at: 0 });
eq("undefined means send now", wk.parseSendAfter(undefined), { at: 0 });
eq("a past time collapses to now", wk.parseSendAfter(Date.now() - 6e5), { at: 0 });
const soon = Date.now() + 36e5;
eq("an hour out is kept exactly", wk.parseSendAfter(soon), { at: soon });
eq("beyond 60 days is refused", !!wk.parseSendAfter(Date.now() + 61 * 864e5).error, true);
eq("garbage is refused or treated as now", wk.parseSendAfter("not a date"), { at: 0 });

// ---- schedAt (browser side) ----
const now = Date.now();
eq("Send now is 0", schedAt("0"), 0);
const h = schedAt("1h");
eq("in an hour lands within a second of +1h", Math.abs(h - (now + 36e5)) < 1000, true);
eq("in three hours lands within a second of +3h", Math.abs(schedAt("3h") - (now + 108e5)) < 1000, true);
const t8 = new Date(schedAt("tm8"));
eq("tomorrow 8am is 08:00 local", [t8.getHours(), t8.getMinutes()], [8, 0]);
eq("tomorrow 8am is tomorrow", t8.getDate(), new Date(now + 864e5).getDate());
const t17 = new Date(schedAt("tm17"));
eq("tomorrow 5pm is 17:00 local", [t17.getHours(), t17.getMinutes()], [17, 0]);
const mo = new Date(schedAt("mo8"));
eq("Monday 8am is a Monday", mo.getDay(), 1);
eq("Monday 8am is 08:00 local", [mo.getHours(), mo.getMinutes()], [8, 0]);
eq("Monday 8am is in the future", schedAt("mo8") > now, true);
eq("Monday 8am is inside a week", schedAt("mo8") - now < 8 * 864e5, true);
// The one that would bite on a Monday: it must mean *next* Monday, never today.
eq("Monday never resolves to today", mo.getDate() !== new Date(now).getDate() || mo.getMonth() !== new Date(now).getMonth(), true);

// ---- both sides agree ----
const round = schedAt("tm8");
eq("a browser-picked time survives the Worker unchanged", wk.parseSendAfter(round), { at: round });

console.log(fails ? `\n${fails} FAILED` : "\nall green");
process.exit(fails ? 1 : 0);
