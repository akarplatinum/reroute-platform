# Running CRM jobs on AWS

Cloudflare D1 stays the single source of truth. Nothing here keeps its own copy
of the data, so there is no second writer and nothing to reconcile: these are
clients that read and write the same database the CRM and the guest boards use,
over HTTPS with a bearer token.

Two programs, no dependencies beyond Node 18+:

| | |
|---|---|
| `rr.js` | read state, back it up, assign firms to people, mint share links, append to the log |
| `mailer.js` | drain the outbox — send the intro asks the CRM has queued, through Zoho, attachments and all |
| `replies.js` | read the mailbox over IMAP and mark which intro emails have been answered |

## Credentials

| Variable | What |
|---|---|
| `RR_URL` | `https://reroute-vc-crm.pages.dev` (the default) |
| `RR_TOKEN` | the `SYNC_TOKEN` secret set on the Worker |
| `ZOHO_USER` | the Zoho address you send from, e.g. `sean@getreroute.com` |
| `ZOHO_PASS` | an **app-specific password** from Zoho Mail, not your account password |
| `ZOHO_HOST` | `smtp.zoho.com` (use `smtp.zoho.eu` or `smtp.zoho.in` for those regions) |
| `IMAP_HOST` | `imap.zoho.com` (same regional variants), used by `replies.js` |
| `IMAP_DAYS` | how far back the reply watcher looks, default 30 |
| `MAIL_NAME` | display name on the From header, default `Sean` |

Rotate the API token with:

```bash
openssl rand -hex 32 | npx wrangler pages secret put SYNC_TOKEN --project-name reroute-vc-crm
```

The Zoho app password is created in Zoho Mail under Settings → Security →
App Passwords. Zoho rejects your normal password over SMTP when two-factor is
on, which is why the app password exists.

## On the box

```bash
sudo mkdir -p /opt/reroute-crm && sudo chown "$USER" /opt/reroute-crm
scp sync/*.js  ec2:/opt/reroute-crm/
scp sync/*.service sync/*.timer ec2:/etc/systemd/system/

sudo install -m 600 /dev/null /etc/reroute-crm.env   # then fill it in:
#   RR_TOKEN=...
#   ZOHO_USER=sean@getreroute.com
#   ZOHO_PASS=...

sudo systemctl daemon-reload
sudo systemctl enable --now reroute-mailer.timer reroute-backup.timer reroute-replies.timer
```

`reroute-mailer.timer` drains the outbox every minute; `reroute-backup.timer`
writes a nightly snapshot to `/var/backups/reroute-crm` and, if `RR_S3_BUCKET`
is set, copies it to S3. Both are one short HTTPS call when there is nothing to
do, which matters on a t4g.small that is also running the Keepa harvest.

Check on them the usual way:

```bash
systemctl list-timers 'reroute-*'
journalctl -u reroute-mailer -n 50 --no-pager
```

## Day to day

```bash
node rr.js pending                              # what is waiting on you
node rr.js portal "Ada Lovelace" ada@fund.com   # link + PIN, minting if needed
node rr.js assign "Ada Lovelace" equal,vinyl    # put two firms on her board
node rr.js unassign "Ada Lovelace" vinyl
node rr.js email "Ada Lovelace"                 # queue her ask; the mailer sends it
node rr.js email "Ada Lovelace" --preview       # see the wording without queueing
node rr.js email "Ada" --cc zak@1517fund.com    # copy someone (--bcc copies unseen)
node rr.js email "Ada" --at "2026-08-20 08:00"  # hold it in the queue until then
node rr.js backup /var/backups/reroute-crm
node mailer.js --dry-run                        # see the queue without sending
node mailer.js --check                          # log in to Zoho, send nothing
node replies.js --dry-run                       # show replies found, mark nothing
node replies.js --check                         # log in to IMAP, read nothing
```

`assign` is the one worth knowing: it is how you put firms in front of someone
from a script rather than clicking through the CRM, and the board updates the
moment they reload.

## Replies

`replies.js` logs into the same mailbox over IMAP, searches the last 30 days,
fetches only headers, and matches `In-Reply-To` / `References` against the
`Message-ID`s the mailer minted. A match marks the outbox row replied and moves
the intro to **replied**. It ignores mail from your own address, so your own
follow-up in a thread is not mistaken for an answer.

The timer runs every 20 minutes rather than every minute: a reply is not urgent
the way an outgoing send is, and each run is a login plus a header fetch.

## Scheduling

`mailer.js` has no clock. A message held for later simply does not appear in
`/api/sync/outbox` until it is due, so the box cannot send one early because its
time drifted, and the drain stays the same one-line query it always was. Cancel
or release a scheduled message from the send queue in the CRM, or by clearing
`send_after` on the row.

Cc and Bcc are stored on the row as text. The mailer issues one `RCPT TO` per
recipient and writes a `Cc:` header only; Bcc appears in the envelope and in no
header, which is what makes it blind.

## Failure modes worth knowing

- **A queued email that fails** is marked failed with the reason recorded
  against the row, not silently dropped. Clear `failed_at` on that outbox row to
  retry it, or press **Retry** in the send queue.
- **A cc'd address that Zoho rejects fails the whole message**, because the
  recipients share one SMTP transaction. The reason recorded against the row
  names the address that was refused.
- **Backups exclude PINs** unless you pass `--secrets`, so a snapshot sitting in
  S3 is not a pile of live credentials. Restoring access for everyone requires
  the `--secrets` copy or a round of **New PIN**.
- **The token is a full-access credential.** It can read every deal and mint
  share links. Keep it in `/etc/reroute-crm.env` at mode 600 and out of the repo.
