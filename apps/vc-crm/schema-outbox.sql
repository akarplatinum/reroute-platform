-- ReRoute VC CRM — email addresses on share links, plus the send queue.
--
-- Apply once per database (the ALTER errors harmlessly if you run it twice,
-- which is the signal it has already been applied):
--   npx wrangler d1 execute reroute-vc-crm-db --remote -c wrangler.toml --file=schema-outbox.sql

ALTER TABLE portals ADD COLUMN email TEXT NOT NULL DEFAULT '';

-- Messages the CRM has composed and a job on the box will send through Zoho.
-- The Worker never speaks SMTP: Workers cannot, and queueing means a send that
-- fails while the box is down waits rather than disappearing.
CREATE TABLE IF NOT EXISTS outbox (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  token      TEXT NOT NULL DEFAULT '',   -- the share link this ask is about
  to_email   TEXT NOT NULL,
  to_name    TEXT NOT NULL DEFAULT '',
  subject    TEXT NOT NULL,
  body       TEXT NOT NULL,
  created_at INTEGER NOT NULL DEFAULT 0,
  created_by TEXT NOT NULL DEFAULT '',
  sent_at    INTEGER NOT NULL DEFAULT 0,
  failed_at  INTEGER NOT NULL DEFAULT 0, -- set on a hard failure; clear it to retry
  error      TEXT NOT NULL DEFAULT ''
);
-- The mailer's only query: what is still waiting to go out.
CREATE INDEX IF NOT EXISTS outbox_pending ON outbox (sent_at, failed_at, id);
