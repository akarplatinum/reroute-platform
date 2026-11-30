-- Fundraising operations live in the existing VC CRM authority.
CREATE TABLE IF NOT EXISTS fundraising_ops_meta(id INTEGER PRIMARY KEY CHECK(id=1),version INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS fundraising_tasks(
 id TEXT PRIMARY KEY,tenant_id TEXT NOT NULL,round_id TEXT NOT NULL,deal_id TEXT NOT NULL,
 title TEXT NOT NULL,owner TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'open' CHECK(status IN('open','in_progress','done','cancelled')),
 due_at INTEGER NOT NULL DEFAULT 0,revision INTEGER NOT NULL DEFAULT 1,created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL,
 request_key TEXT NOT NULL,request_digest TEXT NOT NULL,UNIQUE(tenant_id,request_key)
);
CREATE INDEX IF NOT EXISTS fundraising_tasks_due ON fundraising_tasks(tenant_id,status,due_at);
CREATE TABLE IF NOT EXISTS fundraising_task_events(
 id INTEGER PRIMARY KEY AUTOINCREMENT,task_id TEXT NOT NULL,revision INTEGER NOT NULL,actor TEXT NOT NULL,
 detail TEXT NOT NULL,created_at INTEGER NOT NULL,UNIQUE(task_id,revision)
);
CREATE TABLE IF NOT EXISTS fundraising_meetings(
 id TEXT PRIMARY KEY,tenant_id TEXT NOT NULL,round_id TEXT NOT NULL,deal_id TEXT NOT NULL,
 title TEXT NOT NULL,start_at INTEGER NOT NULL,end_at INTEGER NOT NULL,
 status TEXT NOT NULL CHECK(status IN('scheduled','cancelled')),source TEXT NOT NULL,source_ref TEXT NOT NULL,
 evidence_url TEXT NOT NULL DEFAULT '',verified INTEGER NOT NULL DEFAULT 0,
 revision INTEGER NOT NULL DEFAULT 1,source_updated_at INTEGER NOT NULL,created_at INTEGER NOT NULL,
 request_key TEXT NOT NULL,request_digest TEXT NOT NULL,UNIQUE(tenant_id,request_key),UNIQUE(tenant_id,source,source_ref)
);
CREATE TABLE IF NOT EXISTS fundraising_meeting_events(
 event_key TEXT PRIMARY KEY,meeting_id TEXT NOT NULL,source TEXT NOT NULL,payload_digest TEXT NOT NULL,
 source_updated_at INTEGER NOT NULL,received_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS fundraising_route_events(
 id INTEGER PRIMARY KEY AUTOINCREMENT,tenant_id TEXT NOT NULL,round_id TEXT NOT NULL,firm_id TEXT NOT NULL,
 revision INTEGER NOT NULL,actor TEXT NOT NULL,reason TEXT NOT NULL,created_at INTEGER NOT NULL,
 UNIQUE(tenant_id,round_id,firm_id,revision)
);
CREATE TABLE IF NOT EXISTS fundraising_booking_links(
 token TEXT PRIMARY KEY,tenant_id TEXT NOT NULL,round_id TEXT NOT NULL,deal_id TEXT NOT NULL,
 created_at INTEGER NOT NULL,UNIQUE(tenant_id,round_id,deal_id)
);
CREATE TABLE IF NOT EXISTS fundraising_webhook_inbox(
 id TEXT PRIMARY KEY,provider TEXT NOT NULL,event_type TEXT NOT NULL,source_ref TEXT NOT NULL,
 source_updated_at INTEGER NOT NULL,payload_json TEXT NOT NULL,payload_digest TEXT NOT NULL,
 received_at INTEGER NOT NULL,processed_at INTEGER NOT NULL DEFAULT 0,
 state TEXT NOT NULL DEFAULT 'pending',error TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS fundraising_meeting_refs(
 source_ref TEXT PRIMARY KEY,meeting_id TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fundraising_calendar_decisions(
 id TEXT PRIMARY KEY,event_id TEXT NOT NULL REFERENCES fundraising_webhook_inbox(id),
 actor TEXT NOT NULL,deal_id TEXT NOT NULL DEFAULT '',round_id TEXT NOT NULL DEFAULT '',
 context_digest TEXT NOT NULL,reason TEXT NOT NULL,state TEXT NOT NULL,error TEXT NOT NULL DEFAULT '',
 created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL,UNIQUE(event_id,context_digest)
);
-- Readiness is published only after the complete migration.
INSERT OR IGNORE INTO fundraising_ops_meta VALUES(1,1);
