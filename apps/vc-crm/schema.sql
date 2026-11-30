-- ReRoute VC CRM — D1 schema.
--
-- Replaces the single KV blob at key "crm". The blob was read-modify-written
-- whole on every save, so with two people editing, whoever saved second wiped
-- the other's changes. Here each deal is its own row: Sean editing deal A and
-- Benji editing deal B touch different rows and both survive.
--
-- Apply:  npx wrangler d1 execute reroute-vc-crm-db --remote --file=schema.sql

CREATE TABLE IF NOT EXISTS deals (
  id         TEXT PRIMARY KEY,
  stage      TEXT NOT NULL DEFAULT 'submitted',
  notes      TEXT NOT NULL DEFAULT '',
  -- Everything else the UI hangs off a deal (connections, value, needIntro,
  -- prev, _noteonly) rides along as JSON so the /api/crm shape is preserved
  -- without a migration every time the UI grows a field.
  data       TEXT NOT NULL DEFAULT '{}',
  ts         INTEGER NOT NULL DEFAULT 0,   -- client edit time; drives merge
  updated_by TEXT NOT NULL DEFAULT '',
  updated_at INTEGER NOT NULL DEFAULT 0    -- server write time
);

-- Append-only activity log. seq gives a stable order even when two writes
-- land in the same millisecond.
CREATE TABLE IF NOT EXISTS log (
  seq    INTEGER PRIMARY KEY AUTOINCREMENT,
  id     TEXT NOT NULL DEFAULT '',
  firm   TEXT NOT NULL DEFAULT '',
  type   TEXT NOT NULL DEFAULT '',
  detail TEXT NOT NULL DEFAULT '',
  ts     INTEGER NOT NULL DEFAULT 0,
  actor  TEXT NOT NULL DEFAULT ''
);
-- Dedupe key: the client resends the whole log on every save, so the same
-- entry arrives repeatedly. This makes re-inserts no-ops.
CREATE UNIQUE INDEX IF NOT EXISTS log_dedupe ON log (id, type, ts);
CREATE INDEX IF NOT EXISTS log_ts ON log (ts DESC);

CREATE TABLE IF NOT EXISTS trash (
  id    TEXT PRIMARY KEY,
  ts    INTEGER NOT NULL DEFAULT 0,
  actor TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS custom_investors (
  id         TEXT PRIMARY KEY,
  data       TEXT NOT NULL,
  updated_by TEXT NOT NULL DEFAULT '',
  updated_at INTEGER NOT NULL DEFAULT 0
);

-- Per-user accounts. pw_hash = SHA-256 over (salt + ":" + password), hex.
-- Salt is per-user so identical passwords hash differently.
CREATE TABLE IF NOT EXISTS users (
  username  TEXT PRIMARY KEY,
  display   TEXT NOT NULL,
  salt      TEXT NOT NULL,
  pw_hash   TEXT NOT NULL,
  created   INTEGER NOT NULL DEFAULT 0,
  last_seen INTEGER NOT NULL DEFAULT 0
);
