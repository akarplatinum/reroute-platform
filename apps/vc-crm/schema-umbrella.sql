-- ReRoute VC CRM — umbrellas: several people at one firm, one intro sheet.
--
-- Apply once per database (each ALTER errors harmlessly if you run it twice,
-- which is the signal it has already been applied):
--   npx wrangler d1 execute reroute-vc-crm-db --remote -c wrangler.toml --file=schema-umbrella.sql
--
-- WHY
--
-- 1517 appeared in the live CRM as five connector entries that are four people at
-- one firm: "Zak Slayback(1517 Fund)", "Danielle Strachman (1517 Fund)" (twice,
-- one with a trailing space), "Nick Arnett (1517)", and "Stacey  (1517 Fund)" /
-- "Stacy (1517 Fund) ". Seventeen firms spread across five rows, four links to
-- mint, four boards to chase, and no way to see that 1517 as a firm can open
-- seventeen doors.
--
-- An umbrella is the firm. A portal can be scoped to one, in which case its board
-- pools every firm connected to anyone under it, and answers record which member
-- gave them.

-- A portal scoped to a firm rather than a person. Empty = the old per-person
-- behaviour, which is still the common case.
ALTER TABLE portals ADD COLUMN umbrella TEXT NOT NULL DEFAULT '';

-- Who actually answered. On a per-person board this is that person; on an
-- umbrella board it is whichever member opened it, which is the whole reason an
-- umbrella board is usable at all.
ALTER TABLE portal_claims ADD COLUMN by_name TEXT NOT NULL DEFAULT '';

-- Manual merges, for what the naming convention cannot carry:
--   kind='alias'    from_key = personKey("Stacy"), to_key = personKey("Stacey")
--   kind='umbrella' from_key = personKey("Tripp Jones"), to_key = orgKey("1517 Fund")
-- Auto-derivation from "Person (Firm)" handles the rest; this table is only for
-- the stragglers, and it is deliberately small and hand-maintained.
CREATE TABLE IF NOT EXISTS merges (
  kind       TEXT NOT NULL,
  from_key   TEXT NOT NULL,
  to_key     TEXT NOT NULL,
  to_label   TEXT NOT NULL DEFAULT '',  -- how to display the target
  created_by TEXT NOT NULL DEFAULT '',
  created_at INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (kind, from_key)
);

-- Seeded because Sean confirmed it: "Stacey  (1517 Fund)" and "Stacy (1517 Fund)"
-- are one person. Two spellings, one human, two rows on the intro sheet until now.
INSERT OR IGNORE INTO merges (kind, from_key, to_key, to_label, created_by, created_at)
VALUES ('alias', 'stacy', 'stacey', 'Stacey', 'seed', 0);
