-- Smart Mining Priority Queue Schema
-- Focus on NEW discovery, not re-mining known brands

-- Priority queue for all mining tasks
CREATE TABLE IF NOT EXISTS discovery_queue (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  task_type TEXT NOT NULL,           -- 'new_brand', 'seller_change', 'buybox_flip', 'new_asin', 'quality_check'
  priority INTEGER NOT NULL DEFAULT 5, -- 1=highest (new brand), 10=lowest (re-evaluation)
  
  -- Task details
  brand_id INTEGER,
  brand_name TEXT,
  asin TEXT,
  seller_id TEXT,
  
  -- Why this task exists
  signals TEXT,                      -- JSON: Change signals that triggered this task
  discovered_via TEXT,               -- 'category_scrape', 'seller_storefront', 'brand_registry', etc
  
  -- Metadata
  estimated_cpu_ms INTEGER,
  expected_findings TEXT,            -- What we expect to find
  
  -- State tracking
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  claimed_at TIMESTAMP,
  claimed_by TEXT,                   -- Worker ID
  completed_at TIMESTAMP,
  failed_at TIMESTAMP,
  error_message TEXT,
  
  -- Results
  findings_count INTEGER,
  findings_summary TEXT              -- JSON: What we actually found
);

CREATE INDEX idx_queue_priority ON discovery_queue(priority ASC, created_at ASC)
  WHERE completed_at IS NULL AND failed_at IS NULL;
  
CREATE INDEX idx_queue_type ON discovery_queue(task_type, created_at);
CREATE INDEX idx_queue_brand ON discovery_queue(brand_id);

-- Track evaluation history for smart scheduling
ALTER TABLE brands ADD COLUMN IF NOT EXISTS last_evaluated_at TIMESTAMP;
ALTER TABLE brands ADD COLUMN IF NOT EXISTS last_seller_count INTEGER DEFAULT 0;
ALTER TABLE brands ADD COLUMN IF NOT EXISTS last_asin_count INTEGER DEFAULT 0;
ALTER TABLE brands ADD COLUMN IF NOT EXISTS last_bsr INTEGER;
ALTER TABLE brands ADD COLUMN IF NOT EXISTS last_buybox_seller_id TEXT;
ALTER TABLE brands ADD COLUMN IF NOT EXISTS evaluation_priority INTEGER DEFAULT 5;

-- Never-evaluated brands get highest priority
CREATE INDEX idx_brands_never_evaluated ON brands(evaluation_priority, last_evaluated_at)
  WHERE last_evaluated_at IS NULL;

-- Recently evaluated brands (last 7 days) = lowest priority
CREATE INDEX idx_brands_recently_evaluated ON brands(last_evaluated_at DESC)
  WHERE last_evaluated_at > datetime('now', '-7 days');

-- Change detection log
CREATE TABLE IF NOT EXISTS brand_changes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  brand_id INTEGER NOT NULL,
  change_type TEXT NOT NULL,         -- 'new_seller', 'buybox_flip', 'revenue_spike', 'new_asin'
  
  -- What changed
  field_name TEXT,
  old_value TEXT,
  new_value TEXT,
  change_magnitude REAL,             -- How big was the change?
  
  -- Context
  detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  detected_by TEXT,                  -- Which worker detected this
  investigated_at TIMESTAMP,
  
  -- Action taken
  queue_task_id INTEGER,             -- ID in discovery_queue if we queued a task
  action_taken TEXT
);

CREATE INDEX idx_changes_brand ON brand_changes(brand_id, detected_at DESC);
CREATE INDEX idx_changes_type ON brand_changes(change_type, detected_at DESC);
CREATE INDEX idx_changes_uninvestigated ON brand_changes(investigated_at)
  WHERE investigated_at IS NULL;

-- Discovery performance metrics
CREATE TABLE IF NOT EXISTS discovery_metrics (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  metric_date DATE NOT NULL,
  
  -- NEW discoveries (what matters!)
  new_brands_found INTEGER DEFAULT 0,
  new_sellers_found INTEGER DEFAULT 0,
  new_asins_found INTEGER DEFAULT 0,
  
  -- Change detections
  seller_changes_detected INTEGER DEFAULT 0,
  buybox_flips_detected INTEGER DEFAULT 0,
  revenue_spikes_detected INTEGER DEFAULT 0,
  
  -- Efficiency
  tasks_completed INTEGER DEFAULT 0,
  cpu_seconds_used INTEGER DEFAULT 0,
  brands_checked INTEGER DEFAULT 0,
  brands_deep_mined INTEGER DEFAULT 0,
  
  -- Resource allocation
  cpu_pct_new_discovery REAL,
  cpu_pct_change_tracking REAL,
  cpu_pct_re_evaluation REAL,
  
  -- Coverage
  total_brands_known INTEGER,
  brands_evaluated_today INTEGER,
  brands_checked_last_24h INTEGER,
  
  UNIQUE(metric_date)
);

CREATE INDEX idx_metrics_date ON discovery_metrics(metric_date DESC);

-- Quick views for workers

-- View: Brands that NEED evaluation (never evaluated or stale)
CREATE VIEW IF NOT EXISTS brands_needing_evaluation AS
SELECT 
  id,
  name,
  evaluation_priority,
  last_evaluated_at,
  CASE 
    WHEN last_evaluated_at IS NULL THEN 'never_evaluated'
    WHEN last_evaluated_at < datetime('now', '-180 days') THEN 'very_stale'
    WHEN last_evaluated_at < datetime('now', '-90 days') THEN 'stale'
    WHEN last_evaluated_at < datetime('now', '-30 days') THEN 'aging'
    ELSE 'recent'
  END as freshness,
  julianday('now') - julianday(last_evaluated_at) as days_since_eval
FROM brands
WHERE last_evaluated_at IS NULL 
   OR last_evaluated_at < datetime('now', '-30 days')
ORDER BY evaluation_priority ASC, last_evaluated_at ASC NULLS FIRST;

-- View: High-priority tasks in queue
CREATE VIEW IF NOT EXISTS priority_queue AS
SELECT 
  id,
  task_type,
  priority,
  brand_name,
  signals,
  created_at,
  CASE priority
    WHEN 1 THEN 'CRITICAL (new brand)'
    WHEN 2 THEN 'HIGH (seller change)'
    WHEN 3 THEN 'MEDIUM (buy box flip)'
    WHEN 4 THEN 'LOW (new ASIN)'
    ELSE 'VERY LOW (re-eval)'
  END as priority_label,
  round((julianday('now') - julianday(created_at)) * 24, 1) as age_hours
FROM discovery_queue
WHERE completed_at IS NULL 
  AND failed_at IS NULL
ORDER BY priority ASC, created_at ASC
LIMIT 100;

-- View: Today's discoveries (the wins!)
CREATE VIEW IF NOT EXISTS todays_discoveries AS
SELECT 
  COUNT(*) FILTER (WHERE task_type = 'new_brand') as new_brands,
  COUNT(*) FILTER (WHERE task_type = 'seller_change') as seller_changes,
  COUNT(*) FILTER (WHERE task_type = 'new_asin') as new_asins,
  COUNT(*) FILTER (WHERE task_type = 'buybox_flip') as buybox_flips,
  SUM(findings_count) as total_findings,
  COUNT(*) as tasks_completed,
  AVG(julianday(completed_at) - julianday(created_at)) * 24 * 60 as avg_completion_minutes
FROM discovery_queue
WHERE completed_at > datetime('now', 'start of day');
