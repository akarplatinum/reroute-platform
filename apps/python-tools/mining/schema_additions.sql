-- Mining System Schema Additions
-- Adds provenance tracking, API logging, security audit to existing reroute.db

-- ============================================================================
-- PROVENANCE TRACKING
-- ============================================================================

CREATE TABLE IF NOT EXISTS field_provenance (
  provenance_id INTEGER PRIMARY KEY AUTOINCREMENT,
  
  -- ENTITY (what record does this belong to?)
  entity_type TEXT NOT NULL CHECK (entity_type IN ('product', 'listing', 'brand')),
  entity_id TEXT NOT NULL,            -- UPC, ASIN, brand_id
  field_name TEXT NOT NULL,           -- 'name_canonical', 'price_cents', 'brand_name'
  
  -- SOURCE (where did this data come from?)
  source_type TEXT NOT NULL CHECK (source_type IN (
    'sp_api',
    'walmart_api',
    'ebay_api',
    'keepa',
    'bedrock_claude',
    'ml_model',
    'scraper',
    'manual_entry'
  )),
  source_name TEXT,                   -- 'sp_api_catalog', 'walmart_item_api', etc.
  
  -- VALUE (what was observed?)
  value_hash TEXT NOT NULL,           -- SHA-256 hash for deduplication
  
  -- CREDIBILITY (how trustworthy?)
  credibility_score REAL NOT NULL CHECK (credibility_score >= 0.0 AND credibility_score <= 1.0),
  
  -- TIMING
  observed_utc TEXT NOT NULL DEFAULT (datetime('now')),
  
  -- INDEXES
  UNIQUE(entity_type, entity_id, field_name, source_type, value_hash)
);

CREATE INDEX IF NOT EXISTS idx_provenance_entity 
  ON field_provenance(entity_type, entity_id, field_name);

CREATE INDEX IF NOT EXISTS idx_provenance_source 
  ON field_provenance(source_type, observed_utc);

CREATE INDEX IF NOT EXISTS idx_provenance_credibility 
  ON field_provenance(credibility_score);


-- ============================================================================
-- API CALL LOGGING (complements core/api_log.py JSONL)
-- ============================================================================

CREATE TABLE IF NOT EXISTS data_source_log (
  log_id INTEGER PRIMARY KEY AUTOINCREMENT,
  
  -- SOURCE
  source_type TEXT NOT NULL,          -- 'sp_api', 'walmart_api', etc.
  source_name TEXT NOT NULL,          -- 'sp_api_catalog', 'walmart_item_api'
  
  -- REQUEST
  request_url TEXT,
  request_method TEXT,
  
  -- RESPONSE
  response_status INTEGER,
  response_time_ms INTEGER,
  records_returned_count INTEGER,
  
  -- RESULT
  success BOOLEAN NOT NULL,
  error_message TEXT,
  error_code TEXT,
  
  -- COST TRACKING
  cost_usd REAL,                      -- Track spend per API call
  credits_used INTEGER,
  
  -- ENTITY LINK (what was this for?)
  entity_type TEXT,                   -- 'product', 'listing', 'brand'
  entity_id TEXT,                     -- UPC, ASIN, brand_id
  
  -- TIMING
  timestamp_utc TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_log_source 
  ON data_source_log(source_type, timestamp_utc);

CREATE INDEX IF NOT EXISTS idx_log_entity 
  ON data_source_log(entity_type, entity_id);

CREATE INDEX IF NOT EXISTS idx_log_success 
  ON data_source_log(success, timestamp_utc);

CREATE INDEX IF NOT EXISTS idx_log_cost 
  ON data_source_log(cost_usd, timestamp_utc);


-- ============================================================================
-- SECURITY AUDIT LOG (injection attempts, validation failures)
-- ============================================================================

CREATE TABLE IF NOT EXISTS validation_failure_log (
  failure_id INTEGER PRIMARY KEY AUTOINCREMENT,
  
  -- FAILURE TYPE
  failure_type TEXT NOT NULL CHECK (failure_type IN (
    'sql_injection',
    'xss_injection',
    'prompt_injection',
    'invalid_upc',
    'invalid_asin',
    'invalid_price',
    'invalid_url',
    'invalid_email'
  )),
  
  -- INPUT (truncated for safety)
  input_value TEXT NOT NULL,          -- First 200 chars only
  pattern_matched TEXT NOT NULL,      -- Which dangerous pattern triggered
  
  -- SEVERITY
  severity TEXT NOT NULL CHECK (severity IN ('info', 'warning', 'critical')),
  
  -- CONTEXT
  context TEXT,                       -- Where did this input come from?
  stack_trace TEXT,
  
  -- TIMING
  timestamp_utc TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_failure_type 
  ON validation_failure_log(failure_type, timestamp_utc);

CREATE INDEX IF NOT EXISTS idx_failure_severity 
  ON validation_failure_log(severity, timestamp_utc);


-- ============================================================================
-- VIEWS (convenience queries)
-- ============================================================================

-- Source reliability over last 24h
CREATE VIEW IF NOT EXISTS v_source_reliability_24h AS
SELECT 
    source_name,
    COUNT(*) as total_calls,
    SUM(CASE WHEN success THEN 1 ELSE 0 END) as success_count,
    SUM(CASE WHEN NOT success THEN 1 ELSE 0 END) as failure_count,
    ROUND(AVG(CASE WHEN success THEN 100.0 ELSE 0 END), 2) as success_rate_pct,
    ROUND(AVG(response_time_ms), 0) as avg_response_time_ms,
    ROUND(SUM(COALESCE(cost_usd, 0)), 4) as total_cost_usd
FROM data_source_log
WHERE timestamp_utc >= datetime('now', '-24 hours')
GROUP BY source_name
ORDER BY total_calls DESC;


-- Field credibility by entity
CREATE VIEW IF NOT EXISTS v_field_credibility AS
SELECT 
    entity_type,
    entity_id,
    field_name,
    MAX(credibility_score) as max_credibility,
    COUNT(DISTINCT source_type) as source_count,
    GROUP_CONCAT(DISTINCT source_type) as sources,
    MAX(observed_utc) as last_updated
FROM field_provenance
GROUP BY entity_type, entity_id, field_name;


-- Cost per entity
CREATE VIEW IF NOT EXISTS v_cost_per_entity AS
SELECT 
    entity_type,
    entity_id,
    COUNT(*) as api_calls,
    SUM(CASE WHEN success THEN 1 ELSE 0 END) as successful_calls,
    ROUND(SUM(COALESCE(cost_usd, 0)), 6) as total_cost_usd
FROM data_source_log
WHERE entity_id IS NOT NULL
GROUP BY entity_type, entity_id;


-- Security events summary
CREATE VIEW IF NOT EXISTS v_security_events_24h AS
SELECT 
    failure_type,
    severity,
    COUNT(*) as event_count,
    MIN(timestamp_utc) as first_seen,
    MAX(timestamp_utc) as last_seen
FROM validation_failure_log
WHERE timestamp_utc >= datetime('now', '-24 hours')
GROUP BY failure_type, severity
ORDER BY event_count DESC;
