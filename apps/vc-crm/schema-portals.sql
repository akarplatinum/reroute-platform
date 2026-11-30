-- ReRoute VC CRM — connector portals.
--
-- A portal is one unguessable link handed to one outside person (an investor,
-- an operator, anyone who can open doors). They see the directory and their own
-- intro list; they never see Sean's private deal notes and never sign in.
--
-- Apply:
--   npx wrangler d1 execute reroute-vc-crm-db --remote --file=schema-portals.sql
--   npx wrangler d1 execute reroute-vc-crm-db --local  --file=schema-portals.sql

-- One row per shared link. `name` is what ties the portal back to the CRM: it is
-- matched against connections[].name on each deal, so tagging "Earnest Sweat" as
-- a connection anywhere makes that deal appear on his link with no extra step.
CREATE TABLE IF NOT EXISTS portals (
  token      TEXT PRIMARY KEY,          -- 128-bit hex in the URL
  -- Second factor, six digits, sent separately from the link. A forwarded URL is
  -- useless without it, and it is what makes the link feel like an account.
  pin        TEXT NOT NULL DEFAULT '',
  email      TEXT NOT NULL DEFAULT '',   -- where the ask gets sent; see schema-outbox.sql
  pin_fails  INTEGER NOT NULL DEFAULT 0,
  pin_locked INTEGER NOT NULL DEFAULT 0, -- unix ms; guessing is throttled, not free
  name       TEXT NOT NULL,             -- must match the connection name used on deals
  display    TEXT NOT NULL DEFAULT '',  -- how they are greeted on the page
  org        TEXT NOT NULL DEFAULT '',
  intro      TEXT NOT NULL DEFAULT '',  -- a line from Sean shown at the top
  created_by TEXT NOT NULL DEFAULT '',
  created_at INTEGER NOT NULL DEFAULT 0,
  expires_at INTEGER NOT NULL DEFAULT 0, -- 0 = never
  revoked    INTEGER NOT NULL DEFAULT 0,
  views      INTEGER NOT NULL DEFAULT 0,
  last_seen  INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS portals_name ON portals (name);

-- What the guest said about one firm. Deliberately NOT written into deals.data:
-- the CRM client saves whole-state, so a stale tab could otherwise overwrite a
-- claim made a minute earlier. Claims live beside the pipeline and are overlaid
-- at render time; Sean accepts one to fold it into the deal itself.
CREATE TABLE IF NOT EXISTS portal_claims (
  token    TEXT NOT NULL,
  deal_id  TEXT NOT NULL,               -- investor id from vcs.json
  status   TEXT NOT NULL DEFAULT 'idea',-- can_intro | already_know | pass | done
  note     TEXT NOT NULL DEFAULT '',
  ts       INTEGER NOT NULL DEFAULT 0,
  accepted INTEGER NOT NULL DEFAULT 0,  -- 1 once Sean folds it into the deal
  PRIMARY KEY (token, deal_id)
);
CREATE INDEX IF NOT EXISTS portal_claims_ts ON portal_claims (ts DESC);

-- Append-only, so the guest sees a timestamped record of their own answers and
-- Sean sees an audit trail that no later edit can quietly rewrite.
CREATE TABLE IF NOT EXISTS portal_events (
  seq     INTEGER PRIMARY KEY AUTOINCREMENT,
  token   TEXT NOT NULL,
  deal_id TEXT NOT NULL DEFAULT '',
  kind    TEXT NOT NULL,
  detail  TEXT NOT NULL DEFAULT '',
  ts      INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS portal_events_token ON portal_events (token, seq DESC);
