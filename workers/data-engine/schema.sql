-- ========================================
-- PRODUCTION ReRoute Data Engine Schema
-- UPC-first architecture with fee breakdowns, discovery logs, and activity tracking
-- ========================================

-- ========================================
-- BRANDS TABLE (Core entity)
-- ========================================
CREATE TABLE IF NOT EXISTS brands (
    brand_id TEXT PRIMARY KEY,
    brand_name TEXT NOT NULL,
    canonical_name TEXT NOT NULL,
    
    -- Hierarchy
    parent_company_id TEXT,
    parent_company_name TEXT,
    
    -- Revenue tracking (per marketplace)
    amazon_revenue_monthly_cents INTEGER DEFAULT 0,
    walmart_revenue_monthly_cents INTEGER DEFAULT 0,
    ebay_revenue_monthly_cents INTEGER DEFAULT 0,
    shopify_revenue_monthly_cents INTEGER DEFAULT 0,
    total_marketplace_gmv_monthly_cents INTEGER DEFAULT 0,
    
    -- Product catalog coverage
    total_products_upc INTEGER DEFAULT 0,
    amazon_product_count INTEGER DEFAULT 0,
    walmart_product_count INTEGER DEFAULT 0,
    ebay_product_count INTEGER DEFAULT 0,
    
    -- ReRoute opportunity calculation
    estimated_margin_loss_20pct_monthly_cents INTEGER DEFAULT 0,
    reroute_opportunity_5pct_gmv_monthly_cents INTEGER DEFAULT 0,
    
    -- Discovery metadata
    discovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    discovery_source TEXT, -- 'sp_api', 'manual', 'brand_website', 'upc_database'
    discovery_confidence REAL DEFAULT 0.0,
    
    -- Tracking
    tracking_enabled INTEGER DEFAULT 1,
    last_scan_at TIMESTAMP,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_brands_revenue ON brands(total_marketplace_gmv_monthly_cents DESC);
CREATE INDEX idx_brands_discovered ON brands(discovered_at DESC);
CREATE INDEX idx_brands_parent ON brands(parent_company_id);

-- ========================================
-- PRODUCTS TABLE (UPC as PRIMARY KEY)
-- ========================================
CREATE TABLE IF NOT EXISTS products (
    upc TEXT PRIMARY KEY,
    brand_id TEXT NOT NULL REFERENCES brands(brand_id),
    
    -- Product identity
    product_name_canonical TEXT NOT NULL,
    product_name_manufacturer TEXT,
    seo_optimized_name TEXT,
    
    -- Additional identifiers
    ean TEXT,
    manufacturer_sku TEXT,
    
    -- Product links
    manufacturer_url TEXT,
    amazon_url TEXT,
    walmart_url TEXT,
    ebay_url TEXT,
    
    -- Shipping (case pack)
    master_case_quantity INTEGER,
    minimum_case_quantity INTEGER,
    inner_pack_quantity INTEGER,
    
    -- Shipping (unit dimensions)
    unit_length_inches REAL,
    unit_width_inches REAL,
    unit_height_inches REAL,
    unit_weight_lbs REAL,
    
    -- Shipping (case dimensions)
    case_length_inches REAL,
    case_width_inches REAL,
    case_height_inches REAL,
    case_weight_lbs REAL,
    
    -- Shipping constraints
    hazmat INTEGER DEFAULT 0,
    fragile INTEGER DEFAULT 0,
    oversized INTEGER DEFAULT 0,
    refrigeration_required INTEGER DEFAULT 0,
    
    -- AI validation
    dimensions_validated INTEGER DEFAULT 0,
    dimensions_confidence REAL DEFAULT 0.0,
    dimensions_validation_notes TEXT,
    
    -- Marketplaces found
    found_on_amazon INTEGER DEFAULT 0,
    found_on_walmart INTEGER DEFAULT 0,
    found_on_ebay INTEGER DEFAULT 0,
    
    -- Listing counts per marketplace
    amazon_listing_count INTEGER DEFAULT 0,
    walmart_listing_count INTEGER DEFAULT 0,
    ebay_listing_count INTEGER DEFAULT 0,
    
    -- Validation
    validation_status TEXT DEFAULT 'unvalidated', -- 'unvalidated', 'validated', 'disputed'
    source_count INTEGER DEFAULT 1, -- 2+ = validated
    
    -- Revenue aggregation (sum of all listings for this UPC)
    total_revenue_monthly_cents INTEGER DEFAULT 0,
    
    -- Discovery
    discovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    discovery_source TEXT,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_products_brand ON products(brand_id);
CREATE INDEX idx_products_revenue ON products(total_revenue_monthly_cents DESC);
CREATE INDEX idx_products_discovered ON products(discovered_at DESC);
CREATE INDEX idx_products_validation ON products(validation_status, source_count DESC);

-- ========================================
-- MARKETPLACE LISTINGS (Marketplace-specific IDs)
-- ========================================
CREATE TABLE IF NOT EXISTS marketplace_listings (
    listing_id TEXT PRIMARY KEY,
    upc TEXT NOT NULL REFERENCES products(upc),
    brand_id TEXT NOT NULL REFERENCES brands(brand_id),
    
    -- Marketplace identification
    marketplace TEXT NOT NULL, -- 'amazon', 'walmart', 'ebay', 'shopify'
    marketplace_product_id TEXT NOT NULL, -- ASIN, Walmart Item ID, eBay Item Number
    marketplace_url TEXT,
    
    -- Listing classification
    listing_type TEXT DEFAULT 'main', -- 'main', 'duplicate', 'bundle'
    is_primary INTEGER DEFAULT 0, -- Best performer for this UPC
    bundle_quantity INTEGER DEFAULT 1,
    bundle_of_upc TEXT, -- For simple multi-packs
    
    -- Listing details
    title TEXT NOT NULL,
    description TEXT,
    
    -- Pricing
    current_price_cents INTEGER,
    msrp_cents INTEGER,
    
    -- Performance metrics
    sales_rank INTEGER,
    monthly_units INTEGER DEFAULT 0,
    revenue_monthly_cents INTEGER DEFAULT 0,
    
    -- Stock status
    in_stock INTEGER DEFAULT 1,
    stock_level TEXT, -- 'in_stock', 'low_stock', 'out_of_stock'
    
    -- Reseller tracking
    total_seller_count INTEGER DEFAULT 0,
    authorized_seller_count INTEGER DEFAULT 0,
    unauthorized_seller_count INTEGER DEFAULT 0,
    
    -- Discovery
    discovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    discovery_source TEXT,
    
    -- Monitoring
    last_scraped_at TIMESTAMP,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(marketplace, marketplace_product_id)
);

CREATE INDEX idx_listings_upc ON marketplace_listings(upc);
CREATE INDEX idx_listings_brand ON marketplace_listings(brand_id);
CREATE INDEX idx_listings_marketplace ON marketplace_listings(marketplace, marketplace_product_id);
CREATE INDEX idx_listings_revenue ON marketplace_listings(revenue_monthly_cents DESC);
CREATE INDEX idx_listings_discovered ON marketplace_listings(discovered_at DESC);
CREATE INDEX idx_listings_primary ON marketplace_listings(upc, is_primary DESC);

-- ========================================
-- RESELLERS (Sellers across marketplaces)
-- ========================================
CREATE TABLE IF NOT EXISTS resellers (
    reseller_id TEXT PRIMARY KEY,
    
    -- Seller identity
    marketplace TEXT NOT NULL, -- 'amazon', 'walmart', 'ebay'
    marketplace_seller_id TEXT NOT NULL, -- Platform-specific ID
    seller_name TEXT NOT NULL,
    
    -- Classification
    is_authorized INTEGER DEFAULT 0,
    is_suspect_reseller INTEGER DEFAULT 0,
    
    -- Performance
    total_brands_count INTEGER DEFAULT 0,
    total_listings_count INTEGER DEFAULT 0,
    estimated_monthly_revenue_cents INTEGER DEFAULT 0,
    
    -- Discovery
    discovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    discovery_source TEXT,
    
    -- Monitoring
    last_seen_at TIMESTAMP,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(marketplace, marketplace_seller_id)
);

CREATE INDEX idx_resellers_marketplace ON resellers(marketplace);
CREATE INDEX idx_resellers_revenue ON resellers(estimated_monthly_revenue_cents DESC);
CREATE INDEX idx_resellers_discovered ON resellers(discovered_at DESC);
CREATE INDEX idx_resellers_suspect ON resellers(is_suspect_reseller, is_authorized);

-- ========================================
-- LISTING FEES (Fee breakdown per listing)
-- ========================================
CREATE TABLE IF NOT EXISTS listing_fees (
    fee_id TEXT PRIMARY KEY,
    listing_id TEXT NOT NULL REFERENCES marketplace_listings(listing_id),
    brand_id TEXT NOT NULL REFERENCES brands(brand_id),
    
    -- Fee breakdown (all in cents)
    item_price_cents INTEGER NOT NULL,
    
    -- Amazon FBA fees
    fba_fulfillment_fee_cents INTEGER DEFAULT 0,
    fba_storage_fee_cents INTEGER DEFAULT 0,
    referral_fee_cents INTEGER DEFAULT 0,
    
    -- Walmart fees
    walmart_commission_cents INTEGER DEFAULT 0,
    walmart_fulfillment_cents INTEGER DEFAULT 0,
    
    -- eBay fees
    ebay_final_value_fee_cents INTEGER DEFAULT 0,
    ebay_insertion_fee_cents INTEGER DEFAULT 0,
    
    -- Total marketplace fees
    total_marketplace_fees_cents INTEGER NOT NULL,
    
    -- Net calculation
    net_to_seller_cents INTEGER NOT NULL, -- price - fees
    
    -- Margin analysis
    estimated_cogs_cents INTEGER, -- Cost of goods sold
    gross_margin_cents INTEGER, -- net - cogs
    gross_margin_pct REAL,
    
    -- ReRoute opportunity
    reroute_fee_5pct_cents INTEGER, -- 5% of item price
    savings_vs_marketplace_cents INTEGER, -- marketplace fees - reroute fee
    
    -- Calculation metadata
    calculation_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    fee_structure_version TEXT, -- '2024-11' (marketplace fee schedules change)
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_fees_listing ON listing_fees(listing_id);
CREATE INDEX idx_fees_brand ON listing_fees(brand_id);
CREATE INDEX idx_fees_savings ON listing_fees(savings_vs_marketplace_cents DESC);

-- ========================================
-- RESELLER ESTIMATES (Revenue per reseller per brand)
-- ========================================
CREATE TABLE IF NOT EXISTS reseller_estimates (
    estimate_id TEXT PRIMARY KEY,
    brand_id TEXT NOT NULL REFERENCES brands(brand_id),
    reseller_id TEXT NOT NULL REFERENCES resellers(reseller_id),
    
    -- Revenue estimate
    estimated_monthly_revenue_cents INTEGER NOT NULL,
    listing_count INTEGER NOT NULL,
    
    -- Calculation method
    estimation_method TEXT, -- 'bsr_based', 'sales_rank', 'manual'
    estimation_confidence REAL DEFAULT 0.0,
    
    -- Sample listings used for estimation
    sample_listing_ids TEXT, -- JSON array
    
    -- Tracking
    calculated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(brand_id, reseller_id)
);

CREATE INDEX idx_reseller_estimates_brand ON reseller_estimates(brand_id);
CREATE INDEX idx_reseller_estimates_reseller ON reseller_estimates(reseller_id);
CREATE INDEX idx_reseller_estimates_revenue ON reseller_estimates(estimated_monthly_revenue_cents DESC);

-- ========================================
-- DISCOVERY LOG (Tracks new discoveries)
-- ========================================
CREATE TABLE IF NOT EXISTS discovery_log (
    log_id TEXT PRIMARY KEY,
    
    -- What was discovered
    entity_type TEXT NOT NULL, -- 'brand', 'product', 'listing', 'reseller'
    entity_id TEXT NOT NULL,
    entity_name TEXT,
    
    -- Discovery context
    discovered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    discovery_source TEXT NOT NULL, -- 'sp_api', 'brand_website', 'upc_database', 'manual'
    discovery_method TEXT, -- 'catalog_search', 'brand_scrape', 'upc_lookup'
    
    -- Parent context (what led to this discovery)
    parent_entity_type TEXT, -- 'brand' if discovered via brand scan
    parent_entity_id TEXT,
    
    -- Discovery metadata (JSON)
    discovery_metadata TEXT, -- {"search_term": "nike", "confidence": 0.95}
    
    -- Related data at discovery
    related_brand_id TEXT,
    related_upc TEXT,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_discovery_entity ON discovery_log(entity_type, entity_id);
CREATE INDEX idx_discovery_time ON discovery_log(discovered_at DESC);
CREATE INDEX idx_discovery_source ON discovery_log(discovery_source, discovered_at DESC);
CREATE INDEX idx_discovery_parent ON discovery_log(parent_entity_type, parent_entity_id);

-- ========================================
-- ACTIVITY LOG (ALL updates and changes)
-- ========================================
CREATE TABLE IF NOT EXISTS activity_log (
    activity_id TEXT PRIMARY KEY,
    
    -- Activity classification
    activity_type TEXT NOT NULL, -- 'revenue_detected', 'seller_found', 'asin_discovered', 'catalog_change', 'listing_update', 'user_request'
    activity_category TEXT, -- 'discovery', 'revenue', 'catalog', 'monitoring', 'user_action'
    
    -- What changed
    entity_type TEXT NOT NULL, -- 'brand', 'product', 'listing', 'reseller'
    entity_id TEXT NOT NULL,
    entity_name TEXT,
    
    -- Change details
    change_description TEXT NOT NULL,
    
    -- Before/After (JSON for complex changes)
    value_before TEXT,
    value_after TEXT,
    change_delta TEXT, -- Calculated difference (e.g., "+$1,234 revenue")
    
    -- Related entities
    related_brand_id TEXT,
    related_upc TEXT,
    related_listing_id TEXT,
    related_reseller_id TEXT,
    
    -- Context
    triggered_by TEXT, -- 'scan_job', 'api_request', 'scheduled_task', 'user_id'
    source_job_id TEXT,
    
    -- Metadata (JSON)
    metadata TEXT,
    
    -- Timestamp
    occurred_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_activity_type ON activity_log(activity_type, occurred_at DESC);
CREATE INDEX idx_activity_category ON activity_log(activity_category, occurred_at DESC);
CREATE INDEX idx_activity_entity ON activity_log(entity_type, entity_id, occurred_at DESC);
CREATE INDEX idx_activity_time ON activity_log(occurred_at DESC);
CREATE INDEX idx_activity_brand ON activity_log(related_brand_id, occurred_at DESC);

-- ========================================
-- CATALOG CHANGES (Track all catalog updates)
-- ========================================
CREATE TABLE IF NOT EXISTS catalog_changes (
    change_id TEXT PRIMARY KEY,
    
    -- What changed
    entity_type TEXT NOT NULL, -- 'product', 'listing'
    entity_id TEXT NOT NULL, -- UPC or listing_id
    
    -- Field that changed
    field_name TEXT NOT NULL, -- 'title', 'price_cents', 'stock_level', 'seller_count'
    
    -- Before/After
    old_value TEXT,
    new_value TEXT,
    
    -- Change metadata
    change_type TEXT, -- 'created', 'updated', 'deleted'
    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    detection_method TEXT, -- 'scrape', 'api_sync', 'manual'
    
    -- Context
    related_brand_id TEXT,
    related_upc TEXT,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_catalog_changes_entity ON catalog_changes(entity_type, entity_id, detected_at DESC);
CREATE INDEX idx_catalog_changes_field ON catalog_changes(field_name, detected_at DESC);
CREATE INDEX idx_catalog_changes_time ON catalog_changes(detected_at DESC);
CREATE INDEX idx_catalog_changes_brand ON catalog_changes(related_brand_id, detected_at DESC);

-- ========================================
-- SCAN JOBS (Track discovery/sync jobs)
-- ========================================
CREATE TABLE IF NOT EXISTS scan_jobs (
    job_id TEXT PRIMARY KEY,
    
    -- Job details
    job_type TEXT NOT NULL, -- 'brand_scan', 'catalog_sync', 'reseller_scan', 'fee_calculation'
    job_status TEXT DEFAULT 'pending', -- 'pending', 'running', 'completed', 'failed'
    
    -- Target
    target_entity_type TEXT, -- 'brand', 'marketplace', 'all'
    target_entity_id TEXT,
    
    -- Progress
    items_total INTEGER DEFAULT 0,
    items_processed INTEGER DEFAULT 0,
    items_discovered INTEGER DEFAULT 0,
    items_updated INTEGER DEFAULT 0,
    items_failed INTEGER DEFAULT 0,
    
    -- Results
    discoveries_summary TEXT, -- JSON: {"brands": 5, "products": 234, "listings": 1024}
    error_summary TEXT, -- JSON: {"rate_limit": 12, "not_found": 3}
    
    -- Timing
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    duration_seconds INTEGER,
    
    -- Trigger
    triggered_by TEXT, -- 'manual', 'scheduled', 'api_request', 'user_id'
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_scan_jobs_status ON scan_jobs(job_status, created_at DESC);
CREATE INDEX idx_scan_jobs_type ON scan_jobs(job_type, created_at DESC);
CREATE INDEX idx_scan_jobs_target ON scan_jobs(target_entity_type, target_entity_id);
CREATE INDEX idx_scan_jobs_time ON scan_jobs(created_at DESC);
