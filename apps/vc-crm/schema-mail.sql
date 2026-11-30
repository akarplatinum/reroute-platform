-- ReRoute VC CRM — cc/bcc, scheduled sending, and what a queued message is about.
--
-- Apply once per database (each ALTER errors harmlessly if you run it twice,
-- which is the signal it has already been applied):
--   npx wrangler d1 execute reroute-vc-crm-db --remote -c wrangler.toml --file=schema-mail.sql

-- Comma-separated address lists. Kept as text rather than a join table: they are
-- a property of one message, never queried across messages, and the mailer wants
-- them in exactly this form.
ALTER TABLE outbox ADD COLUMN cc  TEXT NOT NULL DEFAULT '';
ALTER TABLE outbox ADD COLUMN bcc TEXT NOT NULL DEFAULT '';

-- Epoch ms before which the mailer must leave this message alone. 0 = send on
-- the next drain. The delay lives here rather than in a scheduler because the
-- mailer already wakes every minute: holding a row back is the whole mechanism.
ALTER TABLE outbox ADD COLUMN send_after INTEGER NOT NULL DEFAULT 0;

-- What this message is, so the queue reads as something other than a list of
-- subject lines: 'ask' = the share-link request, 'intro' = the forwardable
-- intro email to a connector who said yes.
ALTER TABLE outbox ADD COLUMN kind    TEXT NOT NULL DEFAULT 'ask';
ALTER TABLE outbox ADD COLUMN deal_id TEXT NOT NULL DEFAULT '';

-- The mailer's query is now "unsent, unfailed, and due", so send_after belongs
-- in the index beside the two flags.
CREATE INDEX IF NOT EXISTS outbox_due ON outbox (sent_at, failed_at, send_after);
