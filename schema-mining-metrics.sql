-- Mining Comparison Metrics Table
-- Tracks performance metrics for Workers vs EC2 comparison

CREATE TABLE IF NOT EXISTS mining_metrics (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  test_phase TEXT NOT NULL,           -- 'phase1', 'phase2', 'phase3'
  platform TEXT NOT NULL,              -- 'workers', 'ec2'
  event_type TEXT NOT NULL,            -- 'mining_started', 'mining_completed', 'mining_failed'
  brand_name TEXT,
  asins_found INTEGER,
  sellers_found INTEGER,
  duration_ms INTEGER,
  cost_estimate_cents INTEGER,
  error_message TEXT,
  memory_mb INTEGER,
  cpu_ms INTEGER,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_metrics_platform ON mining_metrics(platform, test_phase, created_at);
CREATE INDEX IF NOT EXISTS idx_metrics_brand ON mining_metrics(brand_name, platform);
CREATE INDEX IF NOT EXISTS idx_metrics_event ON mining_metrics(event_type, created_at);
