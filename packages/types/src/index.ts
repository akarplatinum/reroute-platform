// Cerebro OS Type Definitions

export interface Env {
  DB: D1Database;
  DISCOVERY_QUEUE: Queue;
  SELLER_QUEUE: Queue;
  ANALYSIS_QUEUE: Queue;
  OPENAI_API_KEY: string;
  TELEGRAM_BOT_TOKEN?: string;
  ENVIRONMENT: string;
  BSR_EXPONENT: string;
  BSR_BASE_COEFFICIENT: string;
  
  // Security
  JWT_PUBLIC_KEY: string; // RSA public key for JWT verification (PEM format)
  JWT_PRIVATE_KEY?: string; // Only needed if this worker issues JWTs
  CREDENTIALS_ENCRYPTION_KEY: string; // Master encryption key for SP-API credentials
  RATE_LIMIT_KV?: KVNamespace; // KV namespace for rate limiting
  AUDIT_LOGGING_ENABLED?: string; // "true" to enable audit logging in non-prod
  
  // CORS
  ALLOWED_ORIGINS?: string; // Comma-separated list of allowed origins
}

export interface Brand {
  brand_id: string;
  brand_name: string;
  domain: string;
  discovered_at: string;
  discovery_source: string;
  discovery_confidence: number;
  tracking_enabled: number;
  last_scan_at: string | null;
  scan_frequency_hours: number;
  total_asins: number;
  active_asins: number;
  dormant_asins: number;
  estimated_revenue_cents: number;
  reseller_count: number;
  authorized_seller_count: number;
  jihad_risk_score: number;
  category: string | null;
  website: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface ASIN {
  asin: string;
  brand_id: string;
  domain: string;
  title: string | null;
  category: string | null;
  parent_asin: string | null;
  variation_count: number;
  current_price_cents: number | null;
  current_bsr: number | null;
  current_bsr_category: string | null;
  review_count: number;
  rating: number | null;
  estimated_monthly_sales: number | null;
  estimated_monthly_revenue_cents: number | null;
  estimation_confidence: number | null;
  estimation_method: string | null;
  in_stock: number;
  buybox_available: number;
  discovered_at: string;
  discovery_method: string | null;
  last_scraped_at: string | null;
  scrape_count: number;
  created_at: string;
  updated_at: string;
}

export interface Seller {
  seller_id: string;
  seller_name: string | null;
  domain: string;
  seller_type: string | null;
  storefront_url: string | null;
  positive_feedback_pct: number | null;
  rating_count: number | null;
  discovered_at: string;
  discovery_source: string | null;
  total_offers: number;
  brands_carried: string | null; // JSON array
  unique_brands_count: number;
  is_authorized: number;
  is_suspect_reseller: number;
  jihad_participant: number;
  last_seen_at: string | null;
  first_seen_at: string;
  days_active: number;
  created_at: string;
  updated_at: string;
}

export interface Offer {
  offer_id: string;
  asin: string;
  seller_id: string;
  price_cents: number;
  shipping_cents: number;
  condition: string;
  fulfillment_method: string | null;
  is_buybox_winner: number;
  offer_rank: number | null;
  observed_at: string;
  created_at: string;
}

export interface BuyBoxHistory {
  id: number;
  asin: string;
  seller_id: string;
  price_cents: number;
  fulfillment_method: string | null;
  captured_at: string;
  changed_from_seller_id: string | null;
  changed_from_price_cents: number | null;
  created_at: string;
}

export interface ResellerFootprint {
  id: number;
  seller_id: string;
  brand_id: string;
  asin: string;
  first_seen_at: string;
  last_seen_at: string;
  total_observations: number;
  avg_price_cents: number | null;
  min_price_cents: number | null;
  max_price_cents: number | null;
  undercut_count: number;
  is_authorized_for_brand: number;
  created_at: string;
  updated_at: string;
}

export interface BSRCoefficient {
  category_id: string;
  category_name: string;
  domain: string;
  coefficient: number;
  exponent: number;
  total_products: number | null;
  avg_sales_top_100: number | null;
  calibration_date: string | null;
  calibration_confidence: number;
  created_at: string;
  updated_at: string;
}

export interface DiscoveryJob {
  job_id: string;
  job_type: string;
  target_id: string;
  target_type: string;
  status: 'pending' | 'running' | 'completed' | 'failed' | 'retry';
  priority: number;
  items_total: number;
  items_processed: number;
  items_discovered: number;
  started_at: string | null;
  completed_at: string | null;
  worker_id: string | null;
  error_message: string | null;
  retry_count: number;
  results_summary: string | null;
  created_at: string;
  updated_at: string;
}

// Queue message types
export interface BrandScanMessage {
  type: 'brand_scan';
  brand_id: string;
  brand_name: string;
  force_refresh?: boolean;
}

export interface SellerScanMessage {
  type: 'seller_scan';
  seller_id: string;
  depth?: number; // How deep to crawl seller network
}

export interface ASINAnalysisMessage {
  type: 'asin_analysis';
  asin: string;
  brand_id: string;
  priority?: number;
}

export interface BestSellerScrapeMessage {
  type: 'best_seller_scrape';
  category_id: string;
  domain?: string;
}

export type QueueMessage = BrandScanMessage | SellerScanMessage | ASINAnalysisMessage | BestSellerScrapeMessage;

// BSR Estimation
export interface BSREstimation {
  estimated_monthly_sales: number;
  estimated_monthly_revenue_cents: number;
  confidence: number;
  method: string;
  details: {
    bsr: number;
    category: string;
    coefficient: number;
    exponent: number;
    price_cents?: number;
  };
}

// API Response types
export interface ApiResponse<T = any> {
  success: boolean;
  data?: T;
  error?: string;
  timestamp: string;
}

export interface BrandDiscoveryResult {
  brand_id: string;
  asins_found: number;
  asins_new: number;
  asins_updated: number;
  sellers_found: number;
  estimated_revenue_cents: number;
  scan_duration_ms: number;
}

export interface SellerIntelligenceResult {
  seller_id: string;
  brands_carried: string[];
  total_offers: number;
  jihad_risk_score: number;
  is_suspect: boolean;
  reasons: string[];
}

export interface JihadDetectionResult {
  brand_id: string;
  suspect_sellers: Array<{
    seller_id: string;
    seller_name: string;
    risk_score: number;
    indicators: string[];
    offer_count: number;
    undercut_count: number;
  }>;
  total_risk_score: number;
  recommendation: 'monitor' | 'investigate' | 'urgent';
}
