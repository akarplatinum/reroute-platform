/**
 * Data Quality Monitor Worker
 * Tracks data quality metrics and generates alerts
 */

export interface Env {
  DB: D1Database;
}

export interface QualityMetrics {
  metric_date: string;
  total_products: number;
  products_with_upc: number;
  products_with_ean: number;
  upc_coverage_pct: number;
  upc_validation_rate: number;
  total_listings: number;
  listings_with_canonical: number;
  canonical_title_coverage_pct: number;
  avg_manipulation_score: number;
  high_manipulation_count: number;
  total_brands: number;
  brands_with_parent: number;
  parent_coverage_pct: number;
  avg_parent_confidence: number;
  amazon_coverage_pct: number;
  walmart_coverage_pct: number;
  ebay_coverage_pct: number;
  avg_scrape_age_hours: number;
  stale_listings_count: number;
  matched_products_count: number;
  avg_match_confidence: number;
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);
    
    const corsHeaders = {
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type',
    };
    
    if (request.method === 'OPTIONS') {
      return new Response(null, { headers: corsHeaders });
    }
    
    try {
      // GET /metrics/current - Get current quality metrics
      if (request.method === 'GET' && url.pathname === '/metrics/current') {
        const metrics = await calculateQualityMetrics(env.DB);
        
        return new Response(JSON.stringify({
          success: true,
          metrics,
          timestamp: new Date().toISOString(),
        }), {
          status: 200,
          headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        });
      }
      
      // GET /metrics/history - Get historical metrics
      if (request.method === 'GET' && url.pathname === '/metrics/history') {
        const days = parseInt(url.searchParams.get('days') || '30');
        
        const history = await env.DB.prepare(`
          SELECT * FROM data_quality_metrics
          ORDER BY metric_date DESC
          LIMIT ?
        `).bind(days).all();
        
        return new Response(JSON.stringify({
          success: true,
          history: history.results,
        }), {
          status: 200,
          headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        });
      }
      
      // GET /alerts - Get current quality alerts
      if (request.method === 'GET' && url.pathname === '/alerts') {
        const alerts = await generateQualityAlerts(env.DB);
        
        return new Response(JSON.stringify({
          success: true,
          alerts,
          count: alerts.length,
        }), {
          status: 200,
          headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        });
      }
      
      // GET /dashboard - Get complete quality dashboard
      if (request.method === 'GET' && url.pathname === '/dashboard') {
        const [metrics, alerts, summary] = await Promise.all([
          calculateQualityMetrics(env.DB),
          generateQualityAlerts(env.DB),
          env.DB.prepare('SELECT * FROM v_data_quality_summary').first(),
        ]);
        
        return new Response(JSON.stringify({
          success: true,
          metrics,
          alerts,
          summary,
          timestamp: new Date().toISOString(),
        }), {
          status: 200,
          headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        });
      }
      
      // Health check
      if (request.method === 'GET' && url.pathname === '/health') {
        return new Response(JSON.stringify({ 
          status: 'ok',
          service: 'quality-monitor-worker',
          timestamp: new Date().toISOString(),
        }), {
          status: 200,
          headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        });
      }
      
      return new Response(JSON.stringify({ error: 'Not found' }), {
        status: 404,
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
      });
      
    } catch (error: any) {
      console.error('Worker error:', error);
      return new Response(JSON.stringify({ 
        error: 'Internal server error',
        message: error.message,
      }), {
        status: 500,
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
      });
    }
  },
  
  /**
   * Scheduled job: Calculate and store daily metrics
   */
  async scheduled(event: ScheduledEvent, env: Env, ctx: ExecutionContext): Promise<void> {
    console.log('Running scheduled quality monitoring job');
    
    try {
      const metrics = await calculateQualityMetrics(env.DB);
      
      // Store metrics
      await env.DB.prepare(`
        INSERT INTO data_quality_metrics (
          metric_date, total_products, products_with_upc, products_with_ean,
          upc_coverage_pct, upc_validation_rate, total_listings,
          listings_with_canonical, canonical_title_coverage_pct,
          avg_manipulation_score, high_manipulation_count,
          total_brands, brands_with_parent, parent_coverage_pct,
          avg_parent_confidence, amazon_coverage_pct, walmart_coverage_pct,
          ebay_coverage_pct, avg_scrape_age_hours, stale_listings_count,
          matched_products_count, avg_match_confidence
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(metric_date) DO UPDATE SET
          total_products = excluded.total_products,
          products_with_upc = excluded.products_with_upc,
          upc_coverage_pct = excluded.upc_coverage_pct,
          avg_manipulation_score = excluded.avg_manipulation_score,
          high_manipulation_count = excluded.high_manipulation_count,
          stale_listings_count = excluded.stale_listings_count
      `).bind(
        metrics.metric_date,
        metrics.total_products,
        metrics.products_with_upc,
        metrics.products_with_ean,
        metrics.upc_coverage_pct,
        metrics.upc_validation_rate,
        metrics.total_listings,
        metrics.listings_with_canonical,
        metrics.canonical_title_coverage_pct,
        metrics.avg_manipulation_score,
        metrics.high_manipulation_count,
        metrics.total_brands,
        metrics.brands_with_parent,
        metrics.parent_coverage_pct,
        metrics.avg_parent_confidence,
        metrics.amazon_coverage_pct,
        metrics.walmart_coverage_pct,
        metrics.ebay_coverage_pct,
        metrics.avg_scrape_age_hours,
        metrics.stale_listings_count,
        metrics.matched_products_count,
        metrics.avg_match_confidence
      ).run();
      
      // Generate alerts
      const alerts = await generateQualityAlerts(env.DB);
      
      // Log alerts (would send to Slack/email in production)
      if (alerts.length > 0) {
        console.log(`QUALITY ALERTS (${alerts.length}):`, alerts);
      }
      
      console.log('Scheduled job completed:', metrics);
      
    } catch (error) {
      console.error('Scheduled job error:', error);
    }
  },
};

/**
 * Calculate all quality metrics
 */
async function calculateQualityMetrics(db: D1Database): Promise<QualityMetrics> {
  // Product metrics
  const productStats = await db.prepare(`
    SELECT 
      COUNT(*) as total_products,
      COUNT(CASE WHEN upc IS NOT NULL THEN 1 END) as products_with_upc,
      COUNT(CASE WHEN ean IS NOT NULL THEN 1 END) as products_with_ean
    FROM products
  `).first();
  
  // Listing metrics
  const listingStats = await db.prepare(`
    SELECT 
      COUNT(*) as total_listings,
      COUNT(CASE WHEN product_id IN (SELECT product_id FROM products WHERE canonical_title IS NOT NULL) THEN 1 END) as listings_with_canonical,
      AVG(CASE WHEN manipulation_score > 0 THEN manipulation_score END) as avg_manipulation_score,
      COUNT(CASE WHEN manipulation_score > 0.7 THEN 1 END) as high_manipulation_count,
      COUNT(CASE WHEN julianday('now') - julianday(last_scraped_at) > 7 THEN 1 END) as stale_listings_count,
      AVG((julianday('now') - julianday(last_scraped_at)) * 24) as avg_scrape_age_hours
    FROM marketplace_listings
  `).first();
  
  // Brand metrics
  const brandStats = await db.prepare(`
    SELECT 
      COUNT(*) as total_brands,
      COUNT(CASE WHEN brand_id IN (SELECT brand_id FROM brand_parent_relationships) THEN 1 END) as brands_with_parent
    FROM brands
  `).first();
  
  // Parent confidence
  const parentConfidence = await db.prepare(`
    SELECT AVG(discovery_confidence) as avg_parent_confidence
    FROM brand_parent_relationships
  `).first();
  
  // Marketplace coverage
  const marketplaceCoverage = await db.prepare(`
    SELECT 
      COUNT(DISTINCT CASE WHEN marketplace = 'amazon' THEN product_id END) * 100.0 / NULLIF(COUNT(DISTINCT product_id), 0) as amazon_coverage_pct,
      COUNT(DISTINCT CASE WHEN marketplace = 'walmart' THEN product_id END) * 100.0 / NULLIF(COUNT(DISTINCT product_id), 0) as walmart_coverage_pct,
      COUNT(DISTINCT CASE WHEN marketplace = 'ebay' THEN product_id END) * 100.0 / NULLIF(COUNT(DISTINCT product_id), 0) as ebay_coverage_pct
    FROM marketplace_listings
  `).first();
  
  // Product matching metrics
  const matchStats = await db.prepare(`
    SELECT 
      COUNT(DISTINCT product_id) as matched_products_count,
      AVG(match_confidence) as avg_match_confidence
    FROM product_matches
    WHERE verified = 1
  `).first();
  
  const totalProducts = (productStats?.total_products as number) || 0;
  const productsWithUpc = (productStats?.products_with_upc as number) || 0;
  const productsWithEan = (productStats?.products_with_ean as number) || 0;
  const totalListings = (listingStats?.total_listings as number) || 0;
  const listingsWithCanonical = (listingStats?.listings_with_canonical as number) || 0;
  const totalBrands = (brandStats?.total_brands as number) || 0;
  const brandsWithParent = (brandStats?.brands_with_parent as number) || 0;
  
  return {
    metric_date: new Date().toISOString().split('T')[0],
    total_products: totalProducts,
    products_with_upc: productsWithUpc,
    products_with_ean: productsWithEan,
    upc_coverage_pct: totalProducts > 0 ? (productsWithUpc / totalProducts) * 100 : 0,
    upc_validation_rate: 100, // Would validate checksums
    total_listings: totalListings,
    listings_with_canonical: listingsWithCanonical,
    canonical_title_coverage_pct: totalListings > 0 ? (listingsWithCanonical / totalListings) * 100 : 0,
    avg_manipulation_score: (listingStats?.avg_manipulation_score as number) || 0,
    high_manipulation_count: (listingStats?.high_manipulation_count as number) || 0,
    total_brands: totalBrands,
    brands_with_parent: brandsWithParent,
    parent_coverage_pct: totalBrands > 0 ? (brandsWithParent / totalBrands) * 100 : 0,
    avg_parent_confidence: (parentConfidence?.avg_parent_confidence as number) || 0,
    amazon_coverage_pct: (marketplaceCoverage?.amazon_coverage_pct as number) || 0,
    walmart_coverage_pct: (marketplaceCoverage?.walmart_coverage_pct as number) || 0,
    ebay_coverage_pct: (marketplaceCoverage?.ebay_coverage_pct as number) || 0,
    avg_scrape_age_hours: (listingStats?.avg_scrape_age_hours as number) || 0,
    stale_listings_count: (listingStats?.stale_listings_count as number) || 0,
    matched_products_count: (matchStats?.matched_products_count as number) || 0,
    avg_match_confidence: (matchStats?.avg_match_confidence as number) || 0,
  };
}

/**
 * Generate quality alerts based on thresholds
 */
async function generateQualityAlerts(db: D1Database): Promise<any[]> {
  const alerts: any[] = [];
  const metrics = await calculateQualityMetrics(db);
  
  // UPC coverage too low
  if (metrics.upc_coverage_pct < 60) {
    alerts.push({
      severity: 'warning',
      type: 'low_upc_coverage',
      message: `UPC coverage is ${metrics.upc_coverage_pct.toFixed(1)}% (threshold: 60%)`,
      metric: metrics.upc_coverage_pct,
      threshold: 60,
    });
  }
  
  // High title manipulation
  if (metrics.high_manipulation_count > 50) {
    alerts.push({
      severity: 'critical',
      type: 'high_title_manipulation',
      message: `${metrics.high_manipulation_count} listings with high manipulation scores`,
      metric: metrics.high_manipulation_count,
      threshold: 50,
    });
  }
  
  // Low parent coverage
  if (metrics.parent_coverage_pct < 40) {
    alerts.push({
      severity: 'info',
      type: 'low_parent_coverage',
      message: `Only ${metrics.parent_coverage_pct.toFixed(1)}% of brands have parent companies mapped`,
      metric: metrics.parent_coverage_pct,
      threshold: 40,
    });
  }
  
  // Too many stale listings
  if (metrics.stale_listings_count > 100) {
    alerts.push({
      severity: 'warning',
      type: 'stale_listings',
      message: `${metrics.stale_listings_count} listings not scraped in 7+ days`,
      metric: metrics.stale_listings_count,
      threshold: 100,
    });
  }
  
  // Average scrape age too high
  if (metrics.avg_scrape_age_hours > 72) {
    alerts.push({
      severity: 'warning',
      type: 'slow_scraping',
      message: `Average listing age is ${metrics.avg_scrape_age_hours.toFixed(1)} hours (threshold: 72)`,
      metric: metrics.avg_scrape_age_hours,
      threshold: 72,
    });
  }
  
  return alerts;
}
