-- ReRoute VC CRM — files you attach to an email.
--
-- Apply once per database (each ALTER errors harmlessly if you run it twice,
-- which is the signal it has already been applied):
--   npx wrangler d1 execute reroute-vc-crm-db --remote -c wrangler.toml --file=schema-attach.sql
--
-- WHY THE BYTES LIVE IN D1
--
-- R2 is the obvious home for a blob and it is not available: R2 is not enabled
-- on this account, and enabling it is a dashboard/billing step rather than
-- something a deploy can do. D1 is already bound, already backed up with the
-- rest of the CRM, and a deck is single-digit megabytes, so the file is stored
-- here as base64 in fixed slices.
--
-- The slice is 393,216 raw bytes — 384 KiB, and divisible by 3, which is the
-- whole trick: base64 encodes three bytes at a time, so a slice on a multiple of
-- three encodes independently and concatenating the encoded slices IS the
-- encoding of the file. The mailer can therefore stream a 10 MB attachment onto
-- the SMTP socket one row at a time without ever holding it whole, and nothing
-- has to decode to re-encode.

CREATE TABLE IF NOT EXISTS files (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  name       TEXT NOT NULL,                                   -- as the recipient will see it
  mime       TEXT NOT NULL DEFAULT 'application/octet-stream',
  size       INTEGER NOT NULL DEFAULT 0,                      -- raw bytes, before base64
  chunks     INTEGER NOT NULL DEFAULT 0,                      -- how many slices to expect
  -- 0 until every slice has arrived. An upload that dies halfway leaves a row
  -- that is never offered for attaching, rather than an email with half a deck.
  complete   INTEGER NOT NULL DEFAULT 0,
  created_at INTEGER NOT NULL DEFAULT 0,
  created_by TEXT NOT NULL DEFAULT '',
  -- Last time this file went out on a message, and how often. The picker is
  -- sorted by this: the deck you attach to everything sits first without anyone
  -- having to mark it a favourite.
  used_at    INTEGER NOT NULL DEFAULT 0,
  uses       INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS files_recent ON files (complete, used_at DESC, id DESC);

CREATE TABLE IF NOT EXISTS file_chunks (
  file_id INTEGER NOT NULL,
  seq     INTEGER NOT NULL,
  data    TEXT NOT NULL,   -- base64 of one 384 KiB slice
  PRIMARY KEY (file_id, seq)
);

-- What each message carries, denormalised as JSON: [{id,name,size,mime}].
-- Denormalised on purpose — the queue and the Sent list want to show "deck.pdf,
-- 4.2 MB" without a join, and a message already sent should keep saying what it
-- carried even after the file itself is deleted from the library.
ALTER TABLE outbox ADD COLUMN attachments TEXT NOT NULL DEFAULT '';

-- Same list on the intro record, so a draft picked up tomorrow still has its
-- deck attached rather than quietly going out without it.
ALTER TABLE intros ADD COLUMN attachments TEXT NOT NULL DEFAULT '';
