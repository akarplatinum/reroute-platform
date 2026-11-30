-- Corporate Hierarchy & Entity Resolution Schema
-- Maps brands → subsidiaries → parent companies → distributors → sellers

-- =================================================================
-- CORPORATE ENTITIES
-- =================================================================

-- Parent Companies (Ultimate Owners)
CREATE TABLE IF NOT EXISTS parent_companies (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  legal_name TEXT,
  normalized_name TEXT,  -- For matching: lowercase, no punctuation
  
  -- Corporate identifiers
  stock_ticker TEXT,
  stock_exchange TEXT,  -- NYSE, NASDAQ, LSE, private, etc
  duns_number TEXT,     -- Dun & Bradstreet
  lei_code TEXT,        -- Legal Entity Identifier
  
  -- Location
  headquarters_country TEXT,
  headquarters_state TEXT,
  headquarters_city TEXT,
  founded_year INTEGER,
  
  -- Scale
  annual_revenue_usd BIGINT,
  employee_count INTEGER,
  brands_owned_count INTEGER,
  
  -- Contact
  website TEXT,
  investor_relations_email TEXT,
  legal_contact_email TEXT,
  
  -- ReRoute relationship
  account_created BOOLEAN DEFAULT 0,
  account_id TEXT,
  contract_tier TEXT CHECK (contract_tier IN ('enterprise', 'mid_market', 'smb')),
  monthly_tracking_revenue_cents BIGINT DEFAULT 0,
  
  -- Discovery & verification
  discovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  discovered_via TEXT,  -- 'brand_registry', 'wikipedia', 'manual', etc
  verified BOOLEAN DEFAULT 0,
  verification_source TEXT,
  last_verified_at TIMESTAMP,
  
  UNIQUE(name),
  UNIQUE(normalized_name)
);

CREATE INDEX idx_parent_ticker ON parent_companies(stock_ticker);
CREATE INDEX idx_parent_account ON parent_companies(account_id);
CREATE INDEX idx_parent_normalized ON parent_companies(normalized_name);
CREATE INDEX idx_parent_verified ON parent_companies(verified, annual_revenue_usd DESC);

-- Subsidiaries (Owned Entities)
CREATE TABLE IF NOT EXISTS subsidiaries (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  parent_company_id INTEGER NOT NULL,
  name TEXT NOT NULL,
  legal_name TEXT,
  normalized_name TEXT,
  
  -- Ownership details
  acquisition_date DATE,
  acquisition_price_usd BIGINT,
  ownership_percentage REAL DEFAULT 100.0,
  operating_independently BOOLEAN DEFAULT 0,
  
  -- Status
  status TEXT CHECK (status IN ('active', 'sold', 'merged', 'closed')) DEFAULT 'active',
  sold_date DATE,
  sold_to_company_id INTEGER,  -- References another parent_company
  
  -- Brands under this subsidiary
  brands_count INTEGER DEFAULT 0,
  
  -- Discovery
  discovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  discovered_via TEXT,
  verified BOOLEAN DEFAULT 0,
  
  FOREIGN KEY (parent_company_id) REFERENCES parent_companies(id) ON DELETE CASCADE,
  FOREIGN KEY (sold_to_company_id) REFERENCES parent_companies(id),
  UNIQUE(parent_company_id, name)
);

CREATE INDEX idx_subsidiary_parent ON subsidiaries(parent_company_id, status);
CREATE INDEX idx_subsidiary_normalized ON subsidiaries(normalized_name);
CREATE INDEX idx_subsidiary_status ON subsidiaries(status);

-- =================================================================
-- BRAND OWNERSHIP (extend existing brands table)
-- =================================================================

-- Add corporate hierarchy to existing brands
ALTER TABLE brands ADD COLUMN IF NOT EXISTS parent_company_id INTEGER 
  REFERENCES parent_companies(id) ON DELETE SET NULL;
  
ALTER TABLE brands ADD COLUMN IF NOT EXISTS subsidiary_id INTEGER 
  REFERENCES subsidiaries(id) ON DELETE SET NULL;

-- Ownership metadata
ALTER TABLE brands ADD COLUMN IF NOT EXISTS ownership_verified BOOLEAN DEFAULT 0;
ALTER TABLE brands ADD COLUMN IF NOT EXISTS ownership_confidence REAL;  -- 0.0-1.0
ALTER TABLE brands ADD COLUMN IF NOT EXISTS ownership_source TEXT;      
  -- 'brand_registry', 'official_website', 'crunchbase', 'wikipedia', 'manual', 'inferred'
ALTER TABLE brands ADD COLUMN IF NOT EXISTS ownership_last_checked TIMESTAMP;

-- Entity resolution
ALTER TABLE brands ADD COLUMN IF NOT EXISTS entity_resolution_status TEXT CHECK (
  entity_resolution_status IN ('pending', 'resolved', 'ambiguous', 'failed', 'manual_review')
) DEFAULT 'pending';

ALTER TABLE brands ADD COLUMN IF NOT EXISTS entity_candidates TEXT;  -- JSON: [{name, confidence, source}, ...]

CREATE INDEX idx_brands_parent ON brands(parent_company_id);
CREATE INDEX idx_brands_subsidiary ON brands(subsidiary_id);
CREATE INDEX idx_brands_ownership ON brands(ownership_verified, ownership_confidence DESC);
CREATE INDEX idx_brands_resolution_status ON brands(entity_resolution_status);

-- =================================================================
-- DISTRIBUTORS & AUTHORIZED RESELLERS
-- =================================================================

CREATE TABLE IF NOT EXISTS distributors (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  legal_name TEXT,
  normalized_name TEXT,
  
  -- Type & tier
  distributor_type TEXT CHECK (distributor_type IN (
    'manufacturer_direct',    -- Direct from manufacturer
    'wholesale_national',     -- National wholesaler
    'wholesale_regional',     -- Regional wholesaler
    'authorized_retail',      -- Authorized retailer
    'online_retailer',        -- Online authorized
    'specialty_distributor'   -- Niche/specialty
  )),
  
  authorization_level TEXT CHECK (authorization_level IN (
    'tier_1_direct',         -- Direct from manufacturer
    'tier_2_wholesale',      -- Through wholesaler
    'tier_3_retail',         -- Retail authorized
    'unauthorized'           -- No authorization
  )),
  
  -- Territory
  territory_country TEXT,
  territory_region TEXT,  -- State, province, or region
  territory_exclusive BOOLEAN DEFAULT 0,
  
  -- Brands/companies served
  parent_companies_authorized TEXT,  -- JSON array of parent_company_ids
  brands_authorized TEXT,            -- JSON array of brand_ids
  
  -- Contact
  website TEXT,
  contact_email TEXT,
  phone TEXT,
  
  -- Discovery
  discovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  discovered_via TEXT,
  verified BOOLEAN DEFAULT 0,
  last_verified_at TIMESTAMP,
  
  UNIQUE(name, territory_country, territory_region)
);

CREATE INDEX idx_distributor_type ON distributors(distributor_type, authorization_level);
CREATE INDEX idx_distributor_territory ON distributors(territory_country, territory_region);
CREATE INDEX idx_distributor_verified ON distributors(verified);

-- =================================================================
-- SELLER RELATIONSHIPS
-- =================================================================

CREATE TABLE IF NOT EXISTS seller_relationships (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  seller_id TEXT NOT NULL,
  seller_name TEXT,
  
  -- Who they're connected to
  distributor_id INTEGER,
  parent_company_id INTEGER,
  brand_id INTEGER,
  
  -- Relationship classification
  relationship_type TEXT CHECK (relationship_type IN (
    'authorized_direct',        -- Authorized by parent company directly
    'authorized_distributor',   -- Authorized through distributor
    'authorized_retail',        -- Authorized retailer
    'unauthorized',             -- No authorization found
    'suspected_counterfeit',    -- Selling fake products
    'suspected_gray_market',    -- Real products, wrong channel
    'unknown'                   -- Not yet classified
  )) DEFAULT 'unknown',
  
  -- Evidence & confidence
  authorization_evidence TEXT,      -- URL or reference to authorization
  relationship_confidence REAL,     -- 0.0-1.0
  detected_via TEXT,                -- How we found this relationship
  detection_signals TEXT,           -- JSON: signals that led to classification
  
  -- Status
  relationship_status TEXT CHECK (relationship_status IN (
    'active',
    'suspended',
    'terminated',
    'under_review'
  )) DEFAULT 'active',
  
  -- Violations
  map_violations_count INTEGER DEFAULT 0,
  counterfeit_reports_count INTEGER DEFAULT 0,
  
  -- Timestamps
  first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  last_verified TIMESTAMP,
  status_changed_at TIMESTAMP,
  
  FOREIGN KEY (distributor_id) REFERENCES distributors(id) ON DELETE SET NULL,
  FOREIGN KEY (parent_company_id) REFERENCES parent_companies(id) ON DELETE CASCADE,
  FOREIGN KEY (brand_id) REFERENCES brands(id) ON DELETE CASCADE,
  
  UNIQUE(seller_id, brand_id)
);

CREATE INDEX idx_seller_rel_seller ON seller_relationships(seller_id);
CREATE INDEX idx_seller_rel_type ON seller_relationships(relationship_type, relationship_status);
CREATE INDEX idx_seller_rel_parent ON seller_relationships(parent_company_id, relationship_type);
CREATE INDEX idx_seller_rel_brand ON seller_relationships(brand_id, relationship_type);
CREATE INDEX idx_seller_rel_violations ON seller_relationships(
  parent_company_id,
  map_violations_count DESC,
  counterfeit_reports_count DESC
);

-- =================================================================
-- ENTITY RESOLUTION CANDIDATES
-- =================================================================

-- Track entity resolution attempts and candidates
CREATE TABLE IF NOT EXISTS entity_resolution_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  brand_id INTEGER NOT NULL,
  brand_name TEXT NOT NULL,
  
  -- Resolution attempt
  attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  resolution_method TEXT,  -- 'brand_registry', 'website_scrape', 'nlp', 'external_db'
  
  -- Candidates found
  candidates_found INTEGER DEFAULT 0,
  candidates_data TEXT,  -- JSON: [{name, confidence, source, evidence}, ...]
  
  -- Result
  selected_parent_id INTEGER,
  selection_confidence REAL,
  selection_method TEXT,  -- 'automatic', 'manual', 'consensus'
  
  -- Status
  resolution_status TEXT CHECK (resolution_status IN (
    'success',
    'ambiguous',      -- Multiple high-confidence candidates
    'no_candidates',  -- No parent found
    'failed',         -- Error during resolution
    'manual_review'   -- Flagged for human review
  )),
  
  FOREIGN KEY (brand_id) REFERENCES brands(id) ON DELETE CASCADE,
  FOREIGN KEY (selected_parent_id) REFERENCES parent_companies(id) ON DELETE SET NULL
);

CREATE INDEX idx_resolution_log_brand ON entity_resolution_log(brand_id, attempted_at DESC);
CREATE INDEX idx_resolution_log_status ON entity_resolution_log(resolution_status, attempted_at DESC);

-- =================================================================
-- VIEWS
-- =================================================================

-- View: Parent companies with brand portfolio
CREATE VIEW IF NOT EXISTS parent_company_portfolio AS
SELECT 
  pc.id,
  pc.name as parent_name,
  pc.stock_ticker,
  pc.verified,
  COUNT(DISTINCT b.id) as brands_count,
  COUNT(DISTINCT s.id) as subsidiaries_count,
  SUM(b.amazon_revenue_monthly_cents) as total_revenue_cents,
  pc.account_created,
  pc.contract_tier
FROM parent_companies pc
LEFT JOIN brands b ON b.parent_company_id = pc.id
LEFT JOIN subsidiaries s ON s.parent_company_id = pc.id
GROUP BY pc.id;

-- View: Brands needing entity resolution
CREATE VIEW IF NOT EXISTS brands_needing_resolution AS
SELECT 
  b.id,
  b.name,
  b.entity_resolution_status,
  b.ownership_confidence,
  b.amazon_revenue_monthly_cents,
  CASE 
    WHEN b.amazon_revenue_monthly_cents > 100000 * 100 THEN 'high_priority'
    WHEN b.amazon_revenue_monthly_cents > 10000 * 100 THEN 'medium_priority'
    ELSE 'low_priority'
  END as resolution_priority,
  b.discovered_at,
  julianday('now') - julianday(b.discovered_at) as days_since_discovery
FROM brands b
WHERE b.parent_company_id IS NULL
   OR b.entity_resolution_status IN ('pending', 'failed', 'ambiguous')
ORDER BY 
  CASE 
    WHEN b.amazon_revenue_monthly_cents > 100000 * 100 THEN 1
    WHEN b.amazon_revenue_monthly_cents > 10000 * 100 THEN 2
    ELSE 3
  END,
  b.amazon_revenue_monthly_cents DESC;

-- View: Unauthorized seller summary by parent company
CREATE VIEW IF NOT EXISTS unauthorized_sellers_by_parent AS
SELECT 
  pc.id as parent_company_id,
  pc.name as parent_name,
  COUNT(DISTINCT sr.seller_id) as unauthorized_seller_count,
  SUM(sr.map_violations_count) as total_map_violations,
  SUM(sr.counterfeit_reports_count) as total_counterfeit_reports,
  GROUP_CONCAT(DISTINCT b.name) as affected_brands
FROM parent_companies pc
JOIN brands b ON b.parent_company_id = pc.id
JOIN seller_relationships sr ON sr.brand_id = b.id
WHERE sr.relationship_type = 'unauthorized'
  AND sr.relationship_status = 'active'
GROUP BY pc.id
ORDER BY unauthorized_seller_count DESC;

-- View: Enterprise account opportunities (high-value unaccounted parents)
CREATE VIEW IF NOT EXISTS enterprise_account_opportunities AS
SELECT 
  pc.id,
  pc.name,
  pc.stock_ticker,
  COUNT(DISTINCT b.id) as brands_count,
  SUM(b.amazon_revenue_monthly_cents) / 100 as total_monthly_revenue_usd,
  COUNT(DISTINCT sr.seller_id) FILTER (
    WHERE sr.relationship_type = 'unauthorized'
  ) as unauthorized_sellers,
  pc.verified,
  pc.website
FROM parent_companies pc
JOIN brands b ON b.parent_company_id = pc.id
LEFT JOIN seller_relationships sr ON sr.brand_id = b.id
WHERE pc.account_created = 0
  AND pc.verified = 1
GROUP BY pc.id
HAVING total_monthly_revenue_usd > 100000  -- $100K+ monthly revenue
ORDER BY total_monthly_revenue_usd DESC;
