-- ReRoute VC CRM — what the model wrote, kept beside what Sean sent.
--
-- Apply once per database (each ALTER errors harmlessly if you run it twice,
-- which is the signal it has already been applied):
--   npx wrangler d1 execute reroute-vc-crm-db --remote -c wrangler.toml --file=schema-learning.sql
--
-- WHY THIS EXISTS
--
-- /api/intro/forward wrote the model's draft into intros.subject/body, and then
-- the composer wrote Sean's edit over the top of it in the same two columns. The
-- record therefore held exactly one email: the last version of it. Measured on
-- the live database before this migration, seven emails had been sent and not
-- one of them could be compared with the draft it came from, because the draft
-- no longer existed anywhere.
--
-- So the generated version gets columns of its own that the composer never
-- writes to. gen_* is the model's; subject/body stay Sean's. The pair is the
-- training signal, and it only exists if nothing overwrites half of it.

-- The draft exactly as the model returned it, before anyone touched it.
-- Rewritten by each regeneration while the intro is unsent, then frozen: once an
-- email has gone out, the draft it came from is a fact about a thing that
-- happened and must not be replaced by a later generation.
ALTER TABLE intros ADD COLUMN gen_subject TEXT NOT NULL DEFAULT '';
ALTER TABLE intros ADD COLUMN gen_body    TEXT NOT NULL DEFAULT '';
ALTER TABLE intros ADD COLUMN gen_at      INTEGER NOT NULL DEFAULT 0;

-- When the body first stopped matching gen_body. Zero means one of two very
-- different things, so read it with gen_at: gen_at = 0 is an email Sean wrote
-- himself (the strongest example there is), gen_at > 0 with edited_at = 0 is a
-- draft he sent as written (the model got it right).
ALTER TABLE intros ADD COLUMN edited_at   INTEGER NOT NULL DEFAULT 0;

-- 1 by default, so a sent email teaches without anyone having to say so, and
-- 0 when Sean strikes it in the composer's Learning panel. One bad example is
-- worth more damage than one good one is worth improvement: the model copies
-- what it is shown, which is why the 1517 post's own examples were cut out of
-- the prompt (see playbookRules in the Worker).
ALTER TABLE intros ADD COLUMN teach       INTEGER NOT NULL DEFAULT 1;

-- The distilled version of those pairs: a short list of the corrections Sean
-- makes, written by the model reading draft-and-sent side by side.
--
-- A table rather than a file in data/ because it is generated and regenerated,
-- and the file it would live in is shipped by build.js at deploy time: a rule
-- learned on Tuesday would not reach the prompt until the next deploy. Every
-- run is kept rather than updated in place, so a bad one can be turned off and
-- the one before it comes back.
CREATE TABLE IF NOT EXISTS voice_rules (
  id       INTEGER PRIMARY KEY AUTOINCREMENT,
  rules    TEXT    NOT NULL DEFAULT '',   -- one "- " line per rule, prompt-ready
  pairs    INTEGER NOT NULL DEFAULT 0,    -- how many draft/sent pairs it read
  built_at INTEGER NOT NULL DEFAULT 0,
  built_by TEXT    NOT NULL DEFAULT '',
  active   INTEGER NOT NULL DEFAULT 1
);

-- The prompt reads the newest active row and nothing else.
CREATE INDEX IF NOT EXISTS voice_rules_live ON voice_rules (active, built_at DESC);
