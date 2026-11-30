-- ReRoute VC CRM — knowing whether anyone answered.
--
-- Apply once per database (each ALTER errors harmlessly if you run it twice,
-- which is the signal it has already been applied):
--   npx wrangler d1 execute reroute-vc-crm-db --remote -c wrangler.toml --file=schema-replies.sql
--
-- The outbox knew "sent" and "failed" and nothing after that, so an intro that
-- went out and was ignored looked exactly like one that worked. Threading is how
-- you tell them apart: every message already carries a Message-ID, and a reply
-- names it in In-Reply-To or References. Keeping the id we generated is the
-- entire mechanism.
--
-- Deliberately not an open-tracking pixel. 1517's own guidance is that people
-- dislike knowing they are tracked, which is the same objection as the tracked
-- deck link, and an open tells you far less than a reply does.

ALTER TABLE outbox ADD COLUMN message_id TEXT NOT NULL DEFAULT '';
ALTER TABLE outbox ADD COLUMN replied_at INTEGER NOT NULL DEFAULT 0;
ALTER TABLE outbox ADD COLUMN reply_from TEXT NOT NULL DEFAULT '';
ALTER TABLE outbox ADD COLUMN nudged_at  INTEGER NOT NULL DEFAULT 0;

-- Matching an inbound reply is a lookup by the id we minted.
CREATE INDEX IF NOT EXISTS outbox_msgid ON outbox (message_id);
-- "What is still unanswered" is the tracker's only other question.
CREATE INDEX IF NOT EXISTS outbox_waiting ON outbox (sent_at, replied_at);
