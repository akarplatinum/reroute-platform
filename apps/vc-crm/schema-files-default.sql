-- ReRoute VC CRM — a file that goes on every email, and the message that goes
-- with a referral link.
--
-- Apply once per database (the ALTER errors harmlessly if you run it twice,
-- which is the signal it has already been applied):
--   npx wrangler d1 execute reroute-vc-crm-db --remote -c wrangler.toml --file=schema-files-default.sql

-- The deck is attached to almost every email, so it stops being a decision.
-- Marked once on the file itself rather than remembered per message: a default
-- that lives on the thing being attached cannot go stale against a draft.
ALTER TABLE files ADD COLUMN always_attach INTEGER NOT NULL DEFAULT 0;

-- Small key/value store for the handful of things that are neither a deal, a
-- person nor a message. First tenant: the message that goes out with a referral
-- link, kept editable in the app so the wording is Sean's rather than a string
-- frozen into a deploy.
CREATE TABLE IF NOT EXISTS settings (
  key        TEXT PRIMARY KEY,
  value      TEXT NOT NULL DEFAULT '',
  updated_at INTEGER NOT NULL DEFAULT 0,
  updated_by TEXT NOT NULL DEFAULT ''
);
