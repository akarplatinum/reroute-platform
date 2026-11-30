-- ReRoute VC CRM — the intro record.
--
-- Apply once per database (each ALTER errors harmlessly if you run it twice,
-- which is the signal it has already been applied):
--   npx wrangler d1 execute reroute-vc-crm-db --remote -c wrangler.toml --file=schema-intros.sql
--
-- WHY THIS TABLE EXISTS
--
-- The same fact — "this person is introducing me to this firm" — was stored in
-- two places with two vocabularies: deals.data.connections[].status
-- (idea/asked/promised/done) on Sean's side, and portal_claims.status
-- (can_intro/already_know/done/pass) on the connector's side. They were joined
-- by a name string and reconciled by a human clicking "Add to deal", and the
-- deal's own stage was never touched by either. The result, measured on the live
-- database before this table existed: 29 offers to introduce, 28 never folded
-- in, and all 29 firms still sitting at "submitted".
--
-- So the intro becomes the record, and the other two become projections of it.
-- One row per (firm, connector). One state. The deal stage and the connection
-- status are written FROM here, so they cannot drift apart again.

CREATE TABLE IF NOT EXISTS intros (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,
  deal_id       TEXT NOT NULL,
  -- The connector's name as written, plus the key it is actually matched on.
  -- "Zak Slayback(1517 Fund)" and "Zak Slayback" are one person; storing the key
  -- explicitly is what stops a parenthetical from splitting them into two.
  connector     TEXT NOT NULL,
  connector_key TEXT NOT NULL,
  token         TEXT NOT NULL DEFAULT '',   -- their portal, once they have one

  -- asked     they can see the firm on their board, no answer yet
  -- agreed    they said yes; their account exists and the deal knows
  -- drafted   an intro email has been written but not queued
  -- scheduled queued in the outbox, held until send_after
  -- sent      the mailer sent it; the deal moved to Intro sent
  -- replied   someone answered in the thread
  -- landed    the introduction was actually made
  -- declined  they passed on this one
  state         TEXT NOT NULL DEFAULT 'asked',

  outbox_id     INTEGER NOT NULL DEFAULT 0, -- the message that carries this intro
  subject       TEXT NOT NULL DEFAULT '',
  body          TEXT NOT NULL DEFAULT '',
  note          TEXT NOT NULL DEFAULT '',   -- what they said when they answered

  agreed_at     INTEGER NOT NULL DEFAULT 0,
  drafted_at    INTEGER NOT NULL DEFAULT 0,
  sent_at       INTEGER NOT NULL DEFAULT 0,
  replied_at    INTEGER NOT NULL DEFAULT 0,
  landed_at     INTEGER NOT NULL DEFAULT 0,
  declined_at   INTEGER NOT NULL DEFAULT 0,

  created_at    INTEGER NOT NULL DEFAULT 0,
  updated_at    INTEGER NOT NULL DEFAULT 0,
  updated_by    TEXT NOT NULL DEFAULT ''
);

-- One intro per person per firm. This is the constraint that makes the record
-- upsertable from three different directions (their board, the drawer, the
-- mailer) without ever creating a duplicate.
CREATE UNIQUE INDEX IF NOT EXISTS intros_pair ON intros (deal_id, connector_key);
CREATE INDEX IF NOT EXISTS intros_state ON intros (state, updated_at DESC);
CREATE INDEX IF NOT EXISTS intros_outbox ON intros (outbox_id);

-- The link back from a queued message to the intro it carries, so the mailer
-- reporting a send can advance the workflow without knowing anything about it.
ALTER TABLE outbox ADD COLUMN intro_id INTEGER NOT NULL DEFAULT 0;
