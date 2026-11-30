import { Hono } from 'hono';
import { cors } from 'hono/cors';

type Bindings = {
  DB: D1Database;
  DISCOVERY_QUEUE: Queue;
  SELLER_QUEUE: Queue;
  ANALYSIS_QUEUE: Queue;
};

const app = new Hono<{ Bindings: Bindings }>();

// CORS for frontend
app.use('/*', cors({
  origin: ['http://localhost:3000', 'https://reroute-platform.pages.dev'],
  credentials: true,
}));

// Health check
app.get('/health', (c) => {
  return c.json({
    success: true,
    service: 'Cerebro OS',
    version: '1.0.0',
    timestamp: new Date().toISOString(),
    environment: c.env.ENVIRONMENT || 'production',
  });
});

// Live discovery stats - with fallback for missing tables
app.get('/api/stats/live', async (c) => {
  const db = c.env.DB;
  
  try {
    // Get counts from D1 (brands table we know exists)
    const brands = await db.prepare('SELECT COUNT(*) as count FROM brands').first();

    // Try to get other counts, fallback if tables don't exist
    let asins: any = { count: 0 };
    let sellers: any = { count: 0 };
    let violations: any = { count: 0 };
    
    try {
      asins = await db.prepare('SELECT COUNT(*) as count FROM product_listings').first();
    } catch (e) {
      // Table doesn't exist yet
    }

    try {
      sellers = await db.prepare('SELECT COUNT(DISTINCT seller_id) as count FROM seller_listings').first();
    } catch (e) {
      // Table doesn't exist yet  
    }

    try {
      violations = await db.prepare('SELECT COUNT(*) as count FROM jihad_violations WHERE status = ?').bind('active').first();
    } catch (e) {
      // Table doesn't exist yet
    }

    // Get recent discoveries (last 7 days)
    const recentBrands = await db.prepare(`
      SELECT COUNT(*) as count 
      FROM brands 
      WHERE discovered_at >= date('now', '-7 days')
    `).first();

    // Calculate revenue
    const revenue = await db.prepare(`
      SELECT SUM(amazon_revenue_monthly_cents) as total 
      FROM brands 
      WHERE amazon_revenue_monthly_cents > 0
    `).first();

    return c.json({
      success: true,
      timestamp: new Date().toISOString(),
      totals: {
        brands: brands?.count || 0,
        asins: asins?.count || 0,
        sellers: sellers?.count || 0,
        violations: violations?.count || 0,
        revenue_monthly_cents: revenue?.total || 0,
      },
      recent: {
        brands_last_7d: recentBrands?.count || 0,
        asins_last_7d: 0, // Will populate once table exists
        sellers_last_7d: 0,
      },
      sync_status: {
        target_brands: 107000,
        current_brands: brands?.count || 0,
        progress_percent: ((brands?.count || 0) / 107000 * 100).toFixed(1),
      },
    });
  } catch (error: any) {
    return c.json({ success: false, error: error.message, timestamp: new Date().toISOString() }, 500);
  }
});

// Top brands with real data
app.get('/api/brands/top', async (c) => {
  const db = c.env.DB;
  const limit = parseInt(c.req.query('limit') || '20');
  
  try {
    const brands = await db.prepare(`
      SELECT 
        id,
        name,
        canonical_name,
        total_products,
        listing_count,
        reseller_count,
        amazon_revenue_monthly_cents,
        revenue_band,
        channel_strategy,
        discovered_at
      FROM brands
      WHERE amazon_revenue_monthly_cents > 0
      ORDER BY amazon_revenue_monthly_cents DESC
      LIMIT ?
    `).bind(limit).all();

    return c.json({
      success: true,
      data: brands.results,
      count: brands.results?.length || 0,
    });
  } catch (error: any) {
    return c.json({ success: false, error: error.message }, 500);
  }
});

// Recent discoveries feed
app.get('/api/discoveries/recent', async (c) => {
  const db = c.env.DB;
  const hours = parseInt(c.req.query('hours') || '24');
  
  try {
    const discoveries = await db.prepare(`
      SELECT 
        'brand' as type,
        name,
        discovered_at as timestamp,
        amazon_revenue_monthly_cents as value
      FROM brands
      WHERE discovered_at >= datetime('now', '-' || ? || ' hours')
      ORDER BY discovered_at DESC
      LIMIT 100
    `).bind(hours).all();

    return c.json({
      success: true,
      period_hours: hours,
      discoveries: discoveries.results,
      count: discoveries.results?.length || 0,
    });
  } catch (error: any) {
    return c.json({ success: false, error: error.message }, 500);
  }
});

// All existing endpoints...
app.get('/api/brands', async (c) => {
  const db = c.env.DB;
  const limit = parseInt(c.req.query('limit') || '100');
  const offset = parseInt(c.req.query('offset') || '0');
  
  try {
    const brands = await db.prepare(`
      SELECT * FROM brands 
      ORDER BY amazon_revenue_monthly_cents DESC 
      LIMIT ? OFFSET ?
    `).bind(limit, offset).all();
    
    return c.json({ success: true, data: brands.results });
  } catch (error: any) {
    return c.json({ success: false, error: error.message }, 500);
  }
});

export default app;
