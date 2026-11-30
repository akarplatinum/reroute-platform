-- Additive P0 migration. Apply after existing CRM schemas. No historical row is approved.
CREATE TABLE IF NOT EXISTS fundraising_safety_meta (id INTEGER PRIMARY KEY CHECK(id=1),version INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS fundraising_rounds (id TEXT PRIMARY KEY,state TEXT NOT NULL DEFAULT 'active');
INSERT OR IGNORE INTO fundraising_rounds(id) VALUES('raise-2026-12');
CREATE TABLE IF NOT EXISTS fundraising_reservations (
 tenant_id TEXT NOT NULL,round_id TEXT NOT NULL,firm_id TEXT NOT NULL,
 connector_key TEXT NOT NULL,generation INTEGER NOT NULL DEFAULT 1,revision INTEGER NOT NULL DEFAULT 1,
 state TEXT NOT NULL DEFAULT 'reserved',created_by TEXT NOT NULL,created_at INTEGER NOT NULL,
 PRIMARY KEY(tenant_id,round_id,firm_id)
);
CREATE TABLE IF NOT EXISTS fundraising_reviews (
 id TEXT PRIMARY KEY,tenant_id TEXT NOT NULL,round_id TEXT NOT NULL,firm_id TEXT NOT NULL,
 connector_key TEXT NOT NULL,generation INTEGER NOT NULL,reservation_revision INTEGER NOT NULL,
 digest TEXT NOT NULL,payload_json TEXT NOT NULL,blockers_json TEXT NOT NULL,
 created_by TEXT NOT NULL,created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS fundraising_approvals (
 id TEXT PRIMARY KEY,review_id TEXT NOT NULL UNIQUE,digest TEXT NOT NULL,
 approved_by TEXT NOT NULL,approved_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS fundraising_intents (
 id TEXT PRIMARY KEY,tenant_id TEXT NOT NULL,round_id TEXT NOT NULL,firm_id TEXT NOT NULL,
 generation INTEGER NOT NULL,approval_id TEXT NOT NULL UNIQUE,digest TEXT NOT NULL,
 idempotency_key TEXT NOT NULL,outbox_id INTEGER NOT NULL DEFAULT 0,created_at INTEGER NOT NULL,
 UNIQUE(tenant_id,idempotency_key),UNIQUE(tenant_id,round_id,firm_id,generation)
);
CREATE TABLE IF NOT EXISTS fundraising_dispatch_events (
 id INTEGER PRIMARY KEY AUTOINCREMENT,outbox_id INTEGER NOT NULL,lease_token TEXT NOT NULL DEFAULT '',
 kind TEXT NOT NULL,source TEXT NOT NULL,detail TEXT NOT NULL DEFAULT '',created_at INTEGER NOT NULL
);
ALTER TABLE outbox ADD COLUMN safety_intent_id TEXT NOT NULL DEFAULT '';
ALTER TABLE outbox ADD COLUMN safety_approval_id TEXT NOT NULL DEFAULT '';
ALTER TABLE outbox ADD COLUMN approved_digest TEXT NOT NULL DEFAULT '';
ALTER TABLE outbox ADD COLUMN dispatch_state TEXT NOT NULL DEFAULT 'legacy_unapproved';
ALTER TABLE outbox ADD COLUMN dispatch_mode TEXT NOT NULL DEFAULT 'legacy';
ALTER TABLE outbox ADD COLUMN lease_token TEXT NOT NULL DEFAULT '';
ALTER TABLE outbox ADD COLUMN lease_expires_at INTEGER NOT NULL DEFAULT 0;
ALTER TABLE outbox ADD COLUMN transmission_started_at INTEGER NOT NULL DEFAULT 0;
CREATE UNIQUE INDEX IF NOT EXISTS outbox_safety_intent ON outbox(safety_intent_id) WHERE safety_intent_id<>'';
CREATE INDEX IF NOT EXISTS outbox_safe_pending ON outbox(dispatch_state,send_after,id);
-- Complete artifact bytes and identifying metadata are immutable. Deletion remains
-- a separately authorized operation; queued-reference guards prevent removal.
CREATE TRIGGER IF NOT EXISTS file_chunks_complete_no_insert BEFORE INSERT ON file_chunks
WHEN EXISTS(SELECT 1 FROM files WHERE id=NEW.file_id AND complete=1)
BEGIN SELECT RAISE(ABORT,'completed attachment is immutable'); END;
CREATE TRIGGER IF NOT EXISTS file_chunks_complete_no_update BEFORE UPDATE ON file_chunks
WHEN EXISTS(SELECT 1 FROM files WHERE id IN (OLD.file_id,NEW.file_id) AND complete=1)
BEGIN SELECT RAISE(ABORT,'completed attachment is immutable'); END;
CREATE TRIGGER IF NOT EXISTS files_complete_no_mutation BEFORE UPDATE OF name,mime,size,chunks,complete ON files
WHEN OLD.complete=1 AND (NEW.name<>OLD.name OR NEW.mime<>OLD.mime OR NEW.size<>OLD.size OR NEW.chunks<>OLD.chunks OR NEW.complete<>1)
BEGIN SELECT RAISE(ABORT,'completed attachment metadata is immutable'); END;
CREATE TRIGGER IF NOT EXISTS file_chunks_approved_no_delete BEFORE DELETE ON file_chunks
WHEN EXISTS(SELECT 1 FROM outbox o,json_each(CASE WHEN json_valid(o.attachments) THEN o.attachments ELSE '[]' END) j
 WHERE o.safety_intent_id<>'' AND json_extract(j.value,'$.id')=OLD.file_id)
BEGIN SELECT RAISE(ABORT,'approved attachment is referenced by an intent'); END;
CREATE TRIGGER IF NOT EXISTS outbox_approved_payload_immutable BEFORE UPDATE OF token,to_email,to_name,cc,bcc,subject,body,body_html,attachments,send_after,message_id,dispatch_mode,safety_intent_id,safety_approval_id,approved_digest ON outbox
WHEN OLD.safety_intent_id<>'' AND (NEW.token<>OLD.token OR NEW.to_email<>OLD.to_email OR NEW.to_name<>OLD.to_name
 OR NEW.cc<>OLD.cc OR NEW.bcc<>OLD.bcc OR NEW.subject<>OLD.subject OR NEW.body<>OLD.body OR NEW.body_html<>OLD.body_html
 OR NEW.attachments<>OLD.attachments OR NEW.send_after<>OLD.send_after OR NEW.message_id<>OLD.message_id
 OR NEW.dispatch_mode<>OLD.dispatch_mode OR NEW.safety_intent_id<>OLD.safety_intent_id
 OR NEW.safety_approval_id<>OLD.safety_approval_id OR NEW.approved_digest<>OLD.approved_digest)
BEGIN SELECT RAISE(ABORT,'approved outbox payload is immutable'); END;

-- Readiness is published only after the complete migration.
INSERT OR IGNORE INTO fundraising_safety_meta VALUES(1,1);
