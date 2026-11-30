# ReRoute Investor CRM

A local, self-hosted CRM that matches ReRoute against pre-seed / seed investors
(VCs + angels), scores fit, surfaces the best partner at each firm, and generates
warm-intro requests or cold emails with Claude on Amazon Bedrock.

## Run it

```bash
cd ~/reroute-vc-crm
node server.js
```

Then open **http://localhost:4317**.

- The intro generator runs on Claude in Amazon Bedrock. See **Bedrock and the spend cap** below.
- Pipeline state (status + notes per investor) saves to `data/crm.json` on disk.
- The scored investor list lives in `data/vcs.json`.

## Layout

A left **sidebar** (nav + contextual filters + live stats), a **main work area**, and a right **detail drawer** that slides in when you click any investor.

## Five places, not ten

The app had ten nav items for one job, four of them about intros, and no screen
that answered "what should I do now". It is five groups now, and every previous
view survives as a section inside one:

| | what it answers | sections |
|---|---|---|
| **Today** | what is waiting on me | the ranked action list |
| **Investors** | who might I raise from | Directory · Pipeline · Round · Backers · Competitors |
| **Intros** | who can open a door | Board · Need a path · People · Map |
| **Sent** | what went out, what came back | Queue · Activity |
| **Trash** | | |

**Today** is the landing screen and the point of the restructure: every offer to
introduce you, every draft written but unsent, every send gone quiet for five
days, every reply, and every firm with no warm path — ranked, each with the one
button that finishes it. All of that existed before, scattered across four views,
so finding the next thing to do meant visiting all of them.

A group opens on its first section that has anything in it, so it never lands you
in an empty room with a busy one next door. The Pipeline hides stages nothing has
reached yet: with 193 of 195 deals at Submitted, ten columns was furniture.

## Backers: already on the cap table

A firm that has already invested is not a prospect and not rubbish, and until
**Backers** existed the only way to stop pitching one was the trash, which filed
1517 Fund alongside 190 firms that had been rejected.

Open any such firm and press **★ Already a backer**. It then:

- leaves the Directory, the fit filters and the triage queue, so it is never a row to work through;
- leaves the pipeline board and the funnel counts, because it is not a deal in this raise;
- disappears from every connector's share board and cannot be claimed there, so nobody is ever asked for a warm intro to your own investor;
- counts nothing toward the round. Not through a zero value that one edit could undo — `capitalFlow()` skips backers outright, so a previous round's cheque can never appear on the $3M bar.

It keeps its record: notes, connections, deal value, and its place at Signed. The
**Backers** section lists them with one action, *Back to prospects*, for the day
one was filed by mistake. 1517 Fund and 500 Global are the two that are filed
this way now.

## Three views (inside Investors)

- **Directory** — a sortable table of ~285 scored investors, split into two tiers: **deep-researched** (104, full portfolio + best-partner analysis) and **sourced** (~181, from the broadening wave). Filter by tier / category / type / pipeline state in the sidebar, sort any column, click a row to open the detail drawer, and **Submit** into the pipeline.
- **Pipeline** — the deal-flow board. A flowchart at the top shows the cycle with live counts (Submitted → Intro sent → Meeting → Diligence → **YES** Committed / **NO** Passed). Below it, each deal is a card with **Advance →** (yes) and **Pass** (no) buttons; Diligence advances to **Commit**; terminal cards can **Reopen**.
- **Activity** — a timestamped log of every submission, stage change, intro, and decision, newest first, filterable by event type.

## Share links (per-person portals)

**Share links** in the sidebar mints one private board per outside person who can
open doors: a URL (`https://reroute-vc-crm.pages.dev/p/<token>`) plus a
**six-digit PIN**. **Copy link + PIN** puts both in your clipboard as a message
you can paste straight into a text or an email. The URL alone opens nothing, so
a forwarded link is harmless; five wrong PINs lock that link for ten minutes, and
**New PIN** both rotates the code and signs out every device.

What binds a link to the CRM is the person's **name**. It is matched against the
`connections[].name` on every deal, so tagging "Earnest Sweat" as a connection on
a firm is the only step needed to put that firm on his link. Add three more firms
next week and his page shows them the next time he opens it.

Their page shows **only the firms you have assigned to them** — the deals where
you added them as a connection — and nothing else about the raise. Assign one
more and it appears on their board the next time they open it; the scoping is
done server-side, so the rest of the pipeline never crosses the wire.

That board is a table they answer in place: one row per firm, with the partner,
the fit score, one question (*Can you intro?*) and three buttons — **Yes, I can
intro · No · Already sent it** — plus an optional note and when they last touched
it. Tapping the answer already given takes it back. Answering marks rows unsaved;
one **Update** button commits them all at once. Saves are checked against the
same assignment list, so a guessed investor id can be neither answered nor
probed for existence.

**Answers route the pipeline.** A **No** on a firm nobody else is linked to moves
it to **Need intros**, out of the pipeline, logged under that person's name. If
another connector is still linked, nothing moves; when the last of them passes,
it moves then. A **Yes** clears the flag again. Firms already past Submitted are
left alone, so a live conversation is never disturbed by someone else's answer.

Every update is timestamped and appears in your **Activity** log under their name.
An offer to introduce is folded into the deal's connections as *Promised — owes
you* the moment it arrives, and opens an intro record on the **Intros** board;
there is no button to press. **Waiting on you** on the Share links view is what is
left to acknowledge, not a queue of work the CRM is holding back.

**Rank & draft replies** sends that queue to Claude (`/api/portals/triage`, on
Bedrock) and gets back a ranked list plus, for each offer, the message you send
*back to the connector*: one line of thanks and the two or three sentences about
ReRoute they can forward without editing. Bedrock has no structured outputs, so
the schema travels in the prompt and the reply is parsed on the way back; the
ranking still arrives as data rather than prose. Nothing is sent anywhere — the
drafts are editable text with a Copy button.

What a guest never sees: the rest of your investor list, your private deal notes,
and who else can introduce you (they see a count of other paths, not the names).
Claims are stored beside the pipeline rather than inside it, so a stale CRM tab
can never overwrite an answer that came in while it was open.

**The person dashboard.** In **Intro manager**, every contact carries an
*Authorize as intro source* button; once authorized it becomes *🔗 Dashboard*.
Either way it opens the same panel: their link and PIN in copyable fields, when
they last opened it and how much they have answered, the full list of what you
have assigned them with each answer, and the access controls (new PIN, revoke,
delete). Authorizing mints the link and copies the ready-to-send message in one
click. The same panel opens from a name on the Share links view.

**Emailing the ask.** Put their address on the dashboard and press *Preview the
ask*: the Worker composes the request, you edit the subject and the body if you
want, and *Send this* queues it. **Cc** and **Bcc** take as many addresses as you
like, separated however you type them, including pasted `Name <a@b.com>` pairs.
**When it goes out** holds the message back: in an hour, tomorrow morning,
Monday, or an exact time you pick. Times are your own, not UTC. The email deliberately names no funds — it carries the link, the PIN
and three instructions, so it reads the same whether someone has three firms or
forty, and the list stays in one place rather than scattered across inboxes. Sending happens on the box, not in the Worker (Workers cannot open an
SMTP connection), so the mail goes out from your own Zoho mailbox and replies
land in your inbox. A send that fails is recorded against the row with its
reason rather than dropped. See `sync/README.md`.

**The send queue** is under **Sent → Queue**, and it is split by what is about to
happen to each message. See below.

**People** is the roster, and it is one line per person. It replaced two screens
that showed the same thing: a list that rendered every person-to-firm connection
as its own row (1517 alone was seventeen), and a card per share link repeating
its URL, PIN, view count and every answer given. All of that already lives in the
person dashboard, one click away, so a row now carries only what helps you choose
who to open: their firm, how many doors they can open, what is outstanding, and
whether they have a link. Merging and firm assignment moved onto the person too,
rather than sitting as a button on every row.

## Umbrellas: several people at one firm

1517 lived in the CRM as five connector entries that are four people: two
spellings of Danielle, `Zak Slayback(1517 Fund)`, `Nick Arnett (1517)`, and
Stacey twice as "Stacey" and "Stacy". Seventeen firms across five rows, four
links to mint, and no way to see that 1517 as a firm can open seventeen doors.

The **Firms** panel on Share links rolls them up. Grouping is derived from the
`Person (Firm)` you already type, so `(1517)` and `(1517 Fund)` are one umbrella,
and Ventures / Capital / Partners / Fund never split a firm. Two things fix what
the convention cannot carry:

- **Merge into…** — one person spelled two ways. Names one keystroke apart inside
  the same firm are flagged for you (`Jeremey`/`Jeremy Jonker` at Infinity
  Ventures, `Stacey`/`Stacy`). Deliberately one keystroke, not two: at two,
  "Sean Bovell" and "Sean Powell" get flagged, and one wrong suggestion costs
  more than the extra catch is worth.
- **Put under a firm…** — someone whose name carries no firm.

**Create one shared board** mints a single link and PIN for the firm. It pools
every firm anyone under the umbrella is connected to, so 1517 answers seventeen
in one place instead of four boards with six, eight, two and one. Whoever opens
it picks their name, and every answer is recorded under that person — "1517 said
yes" is not something you can act on, "Zak said yes" is. Each row shows which
colleagues are tied to that firm, so they can see who is best placed to take it.

A member who has no personal link and later agrees is given the firm's board
rather than a new one of their own; minting a second would split the firm back
into the scattered boards the umbrella exists to replace.

## The intro workflow

An introduction is one record, `intros`, one row per (firm, connector). It runs:

```
ASK → AGREED → DRAFTED → SCHEDULED → SENT → REPLIED → LANDED
```

The deal's stage and the connection's status are written **from** that record, so
they can no longer disagree with it. What used to be manual is now the mechanism:

- **They say yes and the account appears.** An answer on someone's board writes
  the intro record and the connection on the deal in the same request. No *Add to
  deal*. Marking a connection **Owes you** in the drawer does the same from the
  other direction, and mints their share link if they do not have one, because
  agreeing to introduce you is what having an account means.
- **Sending moves the deal.** When the mailer reports an intro email went out,
  the record goes to `sent` and the firm moves from Submitted to Intro sent. The
  mailer knows nothing about either; it reports a send, and the record advances
  itself.
- **The board is the work.** **Intros** shows every record in flight by stage,
  with the one button that stage deserves: draft it, review and send, nudge,
  intro made. The contact list sits underneath it.
- **Names stop splitting people.** `Zak Slayback(1517 Fund)` and `Zak Slayback`
  are one person now, matched on a normalised key rather than the raw string.

Answers that arrived before this existed are imported with **Import answers
already given** on the board.

### Drafting them all at once

With 29 offers agreed, writing each one is 29 rounds of click, wait, read. The
**Agreed** lane carries a **Draft all** button: it writes every one, three at a
time, showing progress and stopping when you ask. Each uses the same endpoint the
single Draft button does, so a batch and a one-off produce identical drafts and
land the same way, in **Drafted**, for you to read. Nothing is sent.

Measured on the real 29: 76 seconds, no failures, median 145 words, about 197K
input and 15K output tokens for the run.

## Knowing whether anyone replied

Every message carries a `Message-ID` the mailer mints and the CRM stores. A reply
names it in `In-Reply-To`, so `sync/replies.js` reads your own mailbox over IMAP
every 20 minutes, matches those ids, and marks the intro **replied**. Nothing
touches the recipient: no tracking pixel, no tracked link. An open would tell you
a mail client loaded an image; a reply tells you a person answered.

An intro with no reply after five days offers a **Nudge**: a separate draft, under
80 words, that re-attaches the forwardable part and gives them an easy way to say
the door has closed. It threads as a reply and does not overwrite the original on
the record.

## The intro email

When someone answers **Yes, I can intro**, *✍️ Intro email* (on their dashboard,
on the Waiting-on-you row, or beside a triage draft) opens the composer. *Draft
it* sends Claude the investor record, the partner, what the connector said, how
you know them and anything you add, and gets back a subject and a body you can
edit, cc, schedule and queue like any other message.

The composer asks four questions in the order you actually answer them — who it
goes to, what it says, what it carries, when it leaves — one card each, with the
buttons in a bar that stays put while a long draft scrolls. Cc and Bcc are behind
*Add cc or bcc*, because most emails have neither.

### Who you are writing to

Above the fields, a briefing read off the record. It exists because every fact
worth having before writing the ask lived somewhere else: their dashboard, the
firm's drawer, the intro board. Nobody opens three panels first, so the email got
written without them.

| card | what it answers |
|---|---|
| the person | their firm, how you know them, the address on file, whether they have ever opened their board, how many of your firms they have answered, how many intros they have actually made for you, and your own note on them |
| what they said | the answer they gave on *this* firm, in their words and dated, or the status on the deal if the answer never came through their board |
| why this one | the fit score, the partner and their title, check size and whether they lead, the one-line reason this firm fits, and the portfolio company worth naming as the specific reason |
| what not to do | the part that changes what you write |

The last card is computed, not remembered. It says when they told you they *know*
the partner rather than offering to introduce you (an ask written as though it is
settled is the way to lose that), when they say the introduction is already made,
when this same ask went out days ago and is still unanswered (a nudge in that
thread beats a second email), how many other asks are already open with the same
person and how many of those are unanswered, when the firm is on your cap table
and this is not a raise ask at all, when it has backed a rival, when there is no
address on file yet, and when their link is revoked. Under those sit the four
standing prohibitions from the playbook, which are there every time because they
are the ones a good draft still breaks: nothing they have to edit, one ask made
once under 150 words, no deck link, nothing specific that is not on the record
above.

**Closing keeps the draft.** Close, Escape, or a stray click on the backdrop
saves the subject, the body and the attachments onto the intro record and says
so; it comes back next time you open it. Before this, half an intro email died
with the modal and the only way to keep one was to send it. Two exceptions, both
deliberate: nothing is kept for a nudge, and a record that has already been sent
is never overwritten by a later draft save.

### The subject line

Every intro email uses one format, and the CRM writes it:

```
Chelsea - Intro to Sean Bovell?
```

1517's own shape, and the one rule in their post with a stated reason under it:
"putting a person's first name in the subject line does wonders for replies." It
fills the field the moment the composer opens, so an email you write by hand
without asking Claude for anything still goes out with the right subject, and it
is an ordinary text field: type over it whenever a particular intro wants a
different line.

This replaced a house format, `Sean Bovell <ReRoute> Chelsea Zhang <Equal
Ventures>`, which named both sides and both houses and was easier to find a
thread by. What it was not was an ask: forwarded, it read as an introduction that
had already happened, and it declined the post's advice in front of the firm that
published it. A question survives the forward. The connector is asked something,
and the person it reaches sees their own name and who wants to meet them.

The model is handed the finished subject and told to return it verbatim, and the
Worker overwrites it regardless. Asked to compose one, it produced a different
shape every time, which made a thread hard to find later. A nudge takes the
original with one `Re: ` in front, so it threads under the mail it follows and a
second nudge does not stack another.

Where the parts come from: `SENDER` in `src/worker.js`, and the first name of
`best_partner.name` on the investor record. A firm with nobody researched yet
falls back to the firm, `Equal Ventures - Intro to Sean Bovell?`, rather than
leaving a hole where the name goes. `introSubject()` in the Worker and
`introSubjectJS()` in the page are the two implementations, and a test asserts
they agree on every shape.

The **ask** email, the one that carries a connector's board link and PIN, keeps its
own subject (*My intro list, if you can help*) — it introduces nobody to anybody,
so the format would not mean anything on it.

### The send queue

**Sent → Queue.** Everything the CRM has composed, in two lanes, because "gone in
forty seconds" and "gone on Monday" are different situations and one list made
them differ only by a tag.

| lane | what it is | what you can do |
|---|---|---|
| **Going out now** | due, waiting for the box's next pass | **Hold an hour** to pull one back out of this drain, **Cancel**, or **Hold all an hour** |
| **Scheduled** | held until their time, grouped under the day they leave | **Send now**, **Reschedule** to any time the composers offer, **Cancel**, or **Send all now** |
| **Failed** | never left, with the reason | **Retry** puts it back in the queue as it was, or **Discard** |
| **Sent** | the last forty, and which of them were answered | — |

Clicking the subject of anything still waiting opens the email itself, which is
the last chance to read what is about to reach someone.

The counts at the top are the summary: going out now, scheduled, sent recently,
failed. The view re-reads itself every twenty seconds while it is open, because
it is the one screen that changes on its own: a scheduled message becomes a due
one, and a due one disappears when the box takes it. It holds still while you
have an email open or a reschedule half chosen.

**When the queue stops moving.** The mailer runs on the box, on a systemd timer,
every minute; nothing in the browser sends anything. So if messages sit due for
more than five minutes the queue says so, with the two commands that answer why:

```
systemctl status reroute-mailer.timer
journalctl -u reroute-mailer -n 50
```

One drain takes 50 messages. Queue more than that and the view says which ones
leave on this pass and which wait a minute longer, rather than implying they all
go at once. The number lives once, in `DRAIN_BATCH` in the Worker, and travels to
the UI with the queue.

### One intro, one email

The send route refuses a second intro email for the same firm and the same
person. It did not, and that is not a hypothetical: two intro emails reached the
same connector. Two things made it easy. The composer, reopened on an intro that
had already been sent, looked exactly like an unsent draft holding the same text,
and *Queue it* sent it again without a word. And *Queue it* was not disabled while
its own request was in flight, so a double-click was two POSTs and two emails
before anything could notice.

Now:

- `priorIntroSend()` in the Worker is the guard. A record whose email has gone, or
  which still has a message sitting in the queue, is refused with **409** and what
  went out, so a second tab cannot get around the UI.
- A failed send is not a send. A record left at `scheduled` by a failure is
  rewritable, because refusing it would strand the intro.
- A nudge is exempt: it is a second message on purpose, in the same thread.
- Reopening the composer on a sent intro opens it **locked**: the email that went
  out, with *Write a nudge instead* and *Send another anyway* (which confirms, then
  sends with `force`).
- Every button that queues mail is held down for the length of its request.

The sent email is also reachable again. **View email** on any intro past the
Agreed lane opens that composer, which is the other half of why one got written
twice: once an intro left the lane, there was no way back to what it said.

### Attaching the deck

Drop a file on the **Attachments** card, click it and browse, or paste one into
the composer. Anything you have sent before is a chip under *Sent before*, one
click to attach again — the deck goes out with almost everything, and
re-uploading it every time was the part nobody would keep doing. The × on one of
those chips deletes it from the library, and is refused while a queued message is
still waiting to carry it. A file deleted while a draft still lists it is dropped
from that draft when you reopen it, with a line saying which.

| | |
|---|---|
| one file | up to 10 MB |
| one email | up to 14 MB across at most 10 files |
| where the bytes live | D1, in 384 KiB base64 slices (`schema-attach.sql`) |

R2 would be the obvious home and is not enabled on this account; enabling it is a
dashboard step, not something a deploy can do. So a file is stored as slices on
raw offsets that are multiples of three, which means concatenating the encoded
slices *is* the encoding of the file: the browser uploads them one at a time and
can retry any one of them, and the mailer streams them straight onto the SMTP
socket without either end holding a whole deck in memory. The 10 MB ceiling is
Zoho's: it refuses a message over 20 MB and base64 costs 37% on the way out.

An upload that dies halfway leaves a row nobody can see — not complete, so never
listed and never attachable, but still taking up room. Starting a new upload
clears any that are more than six hours old, which is both the moment the space
is wanted and long enough that nothing still in flight is caught by it.

The queue and the Sent list show what each message is carrying, from a copy
stored on the message itself — so a sent email still says it went with
`ReRoute seed deck.pdf` after that file leaves the library. A draft keeps its
attachments too: come back tomorrow and the deck is still on it.

The ask email (from a person's dashboard) can carry files the same way — the
control appears on the preview, next to *Send this*.

### How the CRM writes

Everything the CRM writes on your behalf is grounded in the same three files,
loaded together as one house voice. Before this, three prompts had three
different ideas of what ReRoute is, none of them had read the deck, and all three
claimed a raise figure the deck disagreed with.

| file | what it is |
|---|---|
| `data/deck.md` | the seed deck as facts. Authoritative on every number. Stamped with which deck version it came from — check that before trusting it. |
| `data/company.md` | background. Where it disagrees with the deck, the deck wins. |
| `data/intro_playbook.md` | how an intro request is written (below). |

The model is told it may not state a fact or a figure about ReRoute that is not
in that material, and that a fabricated reason for why a fund fits is worse than
a plain one. Edit those files and redeploy to change how it writes; there is no
prompt to go and find. The raise itself is the `RAISE` constant in
`src/worker.js`, in one place, and nothing else carries it.

The playbook is 1517 Fund's
[How to Get a Killer Intro](https://www.1517fund.com/post/how-to-get-a-killer-intro)
turned into rules: the target's first name in the subject, one true line to the
connector, your track record before the company, the company in three sentences
at most, a specific reason for this firm rather than anything that would read the
same about another one, one plain ask, no deck link, and nothing left in square
brackets. The point is that the person introducing you can forward it without
editing a word, because the alternative is asking them to write it for you.

Edit that file and redeploy to change the house style. Nothing in it is code, and
the triage drafts follow it too.

**Only the rules travel.** The whole file used to be pasted into every prompt:
a paragraph of provenance the framing already states, the nine rules, then forty
lines of the two emails quoted from the post. The examples were the expensive part
twice over — in tokens, and in behaviour, because drafts copied the em dash
straight out of them. So the file is written to be cut on two markers: everything
above `## The rules` is for a human reading the repo, everything from `## The bar`
down is the quoted examples, and what is left is what the model gets. The
intro-email prompt went from about 4,300 tokens to about 3,600, and the binding
part is no longer four screens in.

The one rule that is not left to the prompt is the em dash. The playbook spends a
rule on it and the system prompt repeats it, and a model still lands one every so
often, so `plainDashes()` in the Worker rewrites every generated subject and body
on the way out: a range keeps its range (`2019-2024`), a dash that opens or closes
a line is dropped, and the ordinary aside becomes a comma. It runs on generated
copy only. What you type yourself is yours, and a null still renders as an em dash
in the UI, which is a different job for the same character.

### What it learns from you

The three files say how these emails should be written. They cannot say how you
actually write them, and the difference showed up in every draft you rewrote
before sending.

That difference is now kept. `/api/intro/forward` writes the model's draft into
`intros.gen_subject` / `gen_body`, which the composer never touches, and your
version goes on living in `subject` / `body` as before. One record, two halves,
and `edited_at` stamped the moment they stopped matching. Before this the save
landed in the same two columns the draft was in: seven emails had been sent and
not one of them could be compared with the draft it came from, because the draft
no longer existed anywhere.

Two things are made of those pairs, and both reach the prompt on their own:

**The last three emails you sent**, quoted whole, as the standard the next draft
is written to. It says which ones you wrote yourself and which were drafted here,
because an email you wrote from scratch is the stronger example. Three, not five:
shown more, a model starts writing the average of them. They go to the intro-email
prompt only. A cold email to a partner is a different shape, and given intro
requests as models the cold draft came back written to be forwarded by somebody
who was not on it.

**What you change**, distilled. `POST /api/voice/learn` reads the draft-and-sent
pairs and writes a short list of instructions into `voice_rules` — "do not close
with an offer to send more materials" rather than "he removed the closing offer",
because only the first is something the next draft can follow. It is deliberately
not shown the deck or the playbook: given those as well, it grades the edits
against them and hands the playbook back in its own words. It refuses to run below
12 edited drafts (`LEARN_MIN_PAIRS`), where it reads coincidence as style. Each run
retires the last rather than replacing it, so a bad pass can be turned off and the
one before it comes back.

The panel is in the composer, under **What it has learned**: the emails currently
being shown to the model, a tick to strike one out of them, the live rules and how
many edits they were read from. It is not optional decoration. The corpus updates
itself the moment you send something, which is the only version of this that stays
current, and the price of that is being able to see what it has become.

Nothing in "drafted" ever teaches. A draft is what the model thinks, and feeding
that back is how a voice becomes an echo of itself.

Setup, once per database:

```bash
npx wrangler d1 execute reroute-vc-crm-db --remote -c wrangler.toml --file=schema-portals.sql
npx wrangler d1 execute reroute-vc-crm-db --remote -c wrangler.toml --file=schema-outbox.sql
npx wrangler d1 execute reroute-vc-crm-db --remote -c wrangler.toml --file=schema-mail.sql
npx wrangler d1 execute reroute-vc-crm-db --remote -c wrangler.toml --file=schema-intros.sql
npx wrangler d1 execute reroute-vc-crm-db --remote -c wrangler.toml --file=schema-replies.sql
npx wrangler d1 execute reroute-vc-crm-db --remote -c wrangler.toml --file=schema-umbrella.sql
npx wrangler d1 execute reroute-vc-crm-db --remote -c wrangler.toml --file=schema-attach.sql
npx wrangler d1 execute reroute-vc-crm-db --remote -c wrangler.toml --file=schema-learning.sql
npx wrangler d1 execute reroute-vc-crm-db --remote -c wrangler.toml --file=schema-spend.sql
```

Share links only work on the deployed CRM — `node server.js` has no portal
storage, and a guest has to be able to reach the URL.

## Bedrock and the spend cap

Every model call — intro drafts, forward emails, voice learning, queue triage —
goes to Claude on Amazon Bedrock. There is no Anthropic API key any more.

Bedrock authenticates by signing the request rather than by bearer key, and the
one bearer option it offers (a Bedrock API key) expires after twelve hours,
which a Worker has no way to refresh. So `signV4()` in `src/worker.js` signs
each request with WebCrypto against a long-lived IAM user scoped to inference
and nothing else.

**There are two Bedrock transports, and this account can only use the older
one.** `bedrock-mantle.{region}.api.aws` is the Messages API: it takes a bare id
like `anthropic.claude-opus-5` and the first-party request body verbatim. It is
the one to want, and on account 895576357705 every model it serves answers 403
*"not available for this account"* — opus-5, opus-4-8, opus-4-7, sonnet-5,
haiku-4-5, fable-5, all of them. The older `bedrock-runtime` InvokeModel path
invokes Opus 4.6, Opus 4.5, Sonnet 4.5 and Haiku 4.5 without complaint, so that
is what the default `MODEL` points at: `us.anthropic.claude-opus-4-6-v1`.

`callModel` picks the transport from the shape of the model id rather than from a
flag — a region-prefixed id is a cross-region inference profile, which only the
runtime path accepts. The two differ in host, signing service, URL path, and in
whether the body names the model (`model`) or the API version
(`anthropic_version`), so they are decided in one place. Point
`BEDROCK_MODEL_ID` at a bare `anthropic.*` id once mantle is opened up for the
account and the transport follows along on its own.

**Two things did not survive the move.** Bedrock has no structured outputs, so
the three routes that passed a JSON Schema now state the schema in the system
prompt and parse the reply on the way back (`schemaInstruction`, `stripFence`).
And model access is per-model per-account. The Bedrock **Model access** console
page has been retired — serverless models now enable themselves on first invoke
— so a 403 is not something you go and click: it means the account is not
offered that model at all, and only AWS Sales can change it. If drafting starts
failing with "Bedrock refused", run `~/check-bedrock-access.sh` for the live
per-model verdict and set `BEDROCK_MODEL_ID` to something on the list.

Thinking config is the other thing that varies by model, and it fails quietly.
On a 4.6-generation model, omitting `thinking` does not mean "use the default" —
it means reasoning is off, and every draft comes back thinner with nothing in the
response to say why. `ADAPTIVE_THINKING` names the models that take
`{type: "adaptive"}`; older ones (Sonnet 4.5, Haiku 4.5, Opus 4.5) reject it and
are left alone.

### One-time setup

```bash
# This box is a Chromebook Linux container with no browser to open, so the
# same-device sign-in sits there until it expires. --remote gives you a URL and
# a code to finish on another device. (There is no `reroute` SSO profile here;
# the default profile signs in with `aws login`.)
aws login --remote

./aws/bedrock-budget.sh you@example.com          # IAM user, $100 budget, alerts
aws iam create-access-key --user-name reroute-vc-crm-bedrock \
  --query 'AccessKey.[AccessKeyId,SecretAccessKey]' --output text

# Pages ignores a --config path, and a ~/wrangler.jsonc in the home directory
# hijacks this project's wrangler.toml — so name the directory positionally.
wrangler pages secret put AWS_ACCESS_KEY_ID --project-name reroute-vc-crm
wrangler pages secret put AWS_SECRET_ACCESS_KEY --project-name reroute-vc-crm
wrangler pages secret delete ANTHROPIC_API_KEY --project-name reroute-vc-crm  # last, once drafting works

npx wrangler d1 execute reroute-vc-crm-db --remote --file=schema-spend.sql
node build.js && npx wrangler pages deploy .assets --project-name reroute-vc-crm \
  --branch main --commit-dirty=true
```

Secrets bind to **new deployments only** — after `secret put`, redeploy or the
live site keeps running without them. `AWS_REGION` is optional and defaults to
`us-east-1`.

Optional: `BEDROCK_MODEL_ID` to pin a model, `BEDROCK_MONTHLY_USD_CAP` to move
the ceiling off its $100 default.

### Why there are two caps

`aws/bedrock-budget.sh` sets a $100 monthly AWS budget filtered to Bedrock, with
email alerts at 50%, 80% and 100% of actual spend plus a forecast alarm, and an
action that attaches a deny policy to the IAM user at 100%. That is the
backstop, not the cap: Bedrock usage can take hours to reach Cost Explorer, so
the deny fires well after the money is gone. What it does catch is anything that
bypasses the Worker — a local script, the console.

The cap that actually holds is the `model_spend` ledger (`schema-spend.sql`).
Every call writes its token counts and estimated cost, and every call reads the
month's total first and refuses if it is at the ceiling. Prices in the `RATES`
table are Anthropic list; AWS rates Bedrock independently, so treat the ledger
as a governor and the AWS budget as the number of record.

`GET /api/sync/health` reports both: which model and region the deployment is
using, and month-to-date spend against the cap.

### What a run costs

The system prompt (deck, brief, playbook, learned rules) is about 4,900 tokens
and byte-identical on every call, which is roughly 93% of the input. One
`cache_control` breakpoint on it takes an intro from about $0.046 to about
$0.024. Drafting all 904 funds in `data/vcs.json` is therefore about **$22**,
or about $44 if thinking runs long. The $100 cap is deliberately several times
the largest run the CRM can currently produce.

## Jobs on AWS

D1 is the single source of truth and stays that way. `sync/` holds two
dependency-free Node clients that talk to it over HTTPS with a bearer token
(`SYNC_TOKEN` on the Worker), so anything on EC2 works against the same data the
CRM and the guest boards use. No second copy, nothing to reconcile.

- `sync/rr.js` — read state, nightly backup, bulk-assign firms to a person, mint
  share links, append to the activity log
- `sync/mailer.js` — drain the outbox through Zoho SMTP

systemd units for both are in `sync/`, with install steps in `sync/README.md`.

## On a phone

Below 700px the seven-column Directory table stops behaving like a table and
each row becomes a card, so nothing runs off the edge and there is no pinching.
The five nav items fit one row, action buttons go full width, the stage
flowchart scrolls on its own, and every tap target clears 34px. Checked by
rendering each screen at 390px and asserting that nothing is wider than the
screen.

## Fixing who someone is

Three things can be wrong about a person, and each has a control:

- **The name is wrong or unfinished.** "Miguel", "Me", a surname never added.
  The roster flags any single-word name with **needs a full name**; clicking it,
  or **Fix their name…** on their dashboard, rewrites them everywhere they are
  stored: the connections on every deal, their intro records, their share link
  and anything they have already answered. Renaming onto someone who is already
  on that deal merges the two rather than listing them twice.
- **Two names are one person.** **Merge into…**, or the **same person?**
  suggestion. A confirmed merge also corrects the stored spelling, so the
  greeting on the next email is right rather than merely matched around.
- **They only look like the same person.** **Different people** records the
  rejection, and that pair is never suggested again.

The suggestion picks the surviving spelling from your research, not from the
count. `Jeremey Jonker` was on seven firms and `Jeremy Jonker` on one, but the
partner record and his LinkedIn both say Jeremy: folding into the majority would
have put a misspelling in every intro email. Where neither spelling matches a
known partner, the count decides and it is worth a second look.

## Tidying the data

Connection names are typed by hand, so they collect trailing spaces, double
spaces and a missing space before the firm. `personKey` already matches through
all of it, but the raw value is what reaches prompts, exports and every screen
that prints a name.

```bash
node sync/tidy-names.js            # show what would change
node sync/tidy-names.js --apply    # write it
```

The rules live in `tidyName` in the Worker, so there is one implementation next
to the data, and the route only ever rewrites names. A different spelling of a
person's own name is a judgement call and is left alone: the Firms panel offers
those as a one-click merge instead.

## Tests

```bash
npm test
```

430 assertions, no framework and no network. The two that speak a protocol stand
up a throwaway TLS server on localhost and drive the real client against it, so
the SMTP and IMAP code is exercised rather than mocked; the schema and workflow
tests apply the real migration files to an in-memory SQLite database and run the
queries the Worker runs. `test/key.pem` and `test/cert.pem` are self-signed and
exist only for that, they are not credentials.

`test/dossier.test.js` lifts the composer's briefing functions out of
`public/index.html` by name and drives them against fixtures shaped like real
records, so the reading behind the card is checked rather than the markup: an
"I know them" is not shown as an offer, an intro already made is not counted as an
open ask, a parenthetical is the same person, and a name still lands escaped.
`test/queue.test.js` does the same for the send queue: what lands in which lane,
in what order, when the stall warning fires (and when it must not, on a message
held since yesterday), and which actions each lane offers. The duplicate-send
guard is in `test/workflow.test.js`, against real SQLite, including the two cases
that must still be allowed: a different person on the same firm, and a rewrite
after a failed send.

## What's inside

- `server.js` — zero-dependency Node server (static UI + CRM persistence + `/api/intro` proxy to Claude).
- `public/index.html` — the three-view app (Directory / Pipeline / Activity). Per-partner **Create intro** has two tabs. **Cold email** drafts in place and "Copy & mark intro sent" advances the deal. **Warm intro request** does not draft anything: it asks who is forwarding it, then hands that person and the firm to the intro composer, which is the only warm generator. The modal used to draft warm mail itself from a payload with no connector on it, so five of the playbook's nine rules were unreachable there.
- `aggregate.js` — merges the researched data in `data/raw/*.json` into `data/vcs.json` with a transparent composite fit score.
- `data/company.md` — the ReRoute brief that grounds every generated intro.
- `data/crm.json` — your pipeline: `{ deals: {…}, log: [ptr…] }`, saved on every change.

## Scoring

`fit_score` = 55% deterministic structural model + 45% the researcher's judgment.
The structural model rewards: pre-seed/seed stage match, sector overlap with ReRoute
(commerce / marketplace / retail / B2B SaaS / AI / logistics), ability to lead a $3M
round, relevant portfolio signal, and partner clarity; it penalizes portfolio conflicts.
Each firm also carries `structural_score` and `researcher_score` for transparency.

## Refresh the data

`aggregate.js` merges two folders and tiers them:
- `data/raw/*.json` — the deep-researched wave → tier **researched**
- `data/raw2/*.json` — the broadening wave → tier **sourced**
- `data/mercury.json` (optional) — anything rendered from a JS database

Drop new research JSON into either folder (same record schema), then:

```bash
node aggregate.js   # rebuilds data/vcs.json, deduped + scored + tiered
```

### On coverage (be honest with yourself)
The big investor databases (OpenVC, NFX Signal, Dealroom, Mercury) are login-gated or
JS-only and don't scrape cleanly, so this list is not the entire universe. To go further,
export a CSV from one of those tools while logged in and drop it in `data/raw2/` (mapped to
the record schema) — the aggregator will ingest and score every row.
