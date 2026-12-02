/**
 * Amazon Category Scraper - Discovery Worker
 * 
 * Purpose: Find NEW brands that aren't in our database yet
 * Strategy: Scrape Amazon category pages and extract brand filters
 * Priority: Adds newly discovered brands to discovery_queue with priority=1 (highest)
 * 
 * Key Innovation: Focuses on DISCOVERY, not re-mining known brands
 */

interface Env {
  DB: D1Database;
  BRANDS_PER_RUN?: string;
  LOG_LEVEL?: string;
}

interface CategoryConfig {
  url: string;
  name: string;
  priority: number; // 1=highest value categories first
}

interface BrandDiscovery {
  brand_name: string;
  discovered_via: string;
  category: string;
  estimated_value: number;
}

// High-value categories to scrape (prioritized by TAM)
const PRIORITY_CATEGORIES: CategoryConfig[] = [
  { url: '/s?i=specialty-aps&bbn=16310091', name: 'Health & Household', priority: 1 },
  { url: '/s?i=specialty-aps&bbn=3760901', name: 'Beauty & Personal Care', priority: 1 },
  { url: '/s?i=specialty-aps&bbn=16310101', name: 'Baby Products', priority: 2 },
  { url: '/s?i=specialty-aps&bbn=15684181', name: 'Pet Supplies', priority: 2 },
  { url: '/s?i=specialty-aps&bbn=3375251', name: 'Sports & Outdoors', priority: 3 },
  { url: '/s?i=specialty-aps&bbn=2619533011', name: 'Toys & Games', priority: 3 },
  { url: '/s?i=specialty-aps&bbn=1055398', name: 'Home & Kitchen', priority: 4 },
  { url: '/s?i=specialty-aps&bbn=7141123011', name: 'Appliances', priority: 4 },
  { url: '/s?i=specialty-aps&bbn=228013', name: 'Electronics', priority: 5 },
];

/**
 * Extract brands from Amazon category page HTML
 */
function extractBrandsFromHTML(html: string): string[] {
  const brands = new Set<string>();
  
  // Pattern 1: Brand refinement filters (most reliable)
  // <span class="a-size-base a-color-base">Nike</span>
  const brandRefinementRegex = /<li[^>]*data-csa-c-element-id="filter-p_89\/[^"]*"[^>]*>.*?<span[^>]*class="a-size-base[^"]*"[^>]*>([^<]+)<\/span>/gs;
  let match;
  while ((match = brandRefinementRegex.exec(html)) !== null) {
    const brand = match[1].trim();
    if (brand && brand.length > 1 && brand.length < 100) {
      brands.add(brand);
    }
  }
  
  // Pattern 2: Brand links in search results
  // <span class="a-color-base">by Nike</span>
  const brandByRegex = /by\s+<a[^>]*>([^<]+)<\/a>/g;
  while ((match = brandByRegex.exec(html)) !== null) {
    const brand = match[1].trim();
    if (brand && brand.length > 2 && brand.length < 100) {
      brands.add(brand);
    }
  }
  
  // Pattern 3: Manufacturer meta tag
  const metaBrandRegex = /<meta[^>]*name="brand"[^>]*content="([^"]+)"/gi;
  while ((match = metaBrandRegex.exec(html)) !== null) {
    const brand = match[1].trim();
    if (brand && brand.length > 1 && brand.length < 100) {
      brands.add(brand);
    }
  }
  
  return Array.from(brands);
}

/**
 * Check if brand already exists in database
 */
async function brandExists(db: D1Database, brandName: string): Promise<boolean> {
  try {
    const result = await db.prepare(`
      SELECT 1 FROM brands 
      WHERE LOWER(name) = LOWER(?) 
      LIMIT 1
    `).bind(brandName).first();
    
    return !!result;
  } catch (e) {
    console.error('Error checking brand existence:', e);
    return false; // Assume doesn't exist on error (better to have duplicates than miss discoveries)
  }
}

/**
 * Add brand to discovery queue with priority 1 (NEW brand = highest priority)
 */
async function queueBrandDiscovery(
  db: D1Database, 
  discovery: BrandDiscovery
): Promise<boolean> {
  try {
    await db.prepare(`
      INSERT INTO discovery_queue 
      (task_type, priority, brand_name, discovered_via, signals, created_at)
      VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
    `).bind(
      'new_brand',
      1, // Highest priority - NEW brand discovery
      discovery.brand_name,
      discovery.discovered_via,
      JSON.stringify({
        category: discovery.category,
        estimated_value: discovery.estimated_value,
        discovery_method: 'category_scrape'
      })
    ).run();
    
    return true;
  } catch (e) {
    console.error('Error queuing brand discovery:', e);
    return false;
  }
}

/**
 * Update discovery metrics (daily tracking)
 */
async function updateMetrics(db: D1Database, newBrandsFound: number, categoryScanned: string) {
  try {
    // Check if today's metrics exist
    const today = new Date().toISOString().split('T')[0];
    const existing = await db.prepare(`
      SELECT id, brands_discovered 
      FROM discovery_metrics 
      WHERE date = ?
    `).bind(today).first();
    
    if (existing) {
      // Update existing
      await db.prepare(`
        UPDATE discovery_metrics 
        SET brands_discovered = brands_discovered + ?,
            categories_scanned = categories_scanned + 1,
            updated_at = CURRENT_TIMESTAMP
        WHERE date = ?
      `).bind(newBrandsFound, today).run();
    } else {
      // Create new
      await db.prepare(`
        INSERT INTO discovery_metrics 
        (date, brands_discovered, categories_scanned, created_at)
        VALUES (?, ?, 1, CURRENT_TIMESTAMP)
      `).bind(today, newBrandsFound).run();
    }
  } catch (e) {
    console.error('Error updating metrics:', e);
  }
}

/**
 * Scrape a single category page
 */
async function scrapeCategory(env: Env, category: CategoryConfig): Promise<BrandDiscovery[]> {
  const discoveries: BrandDiscovery[] = [];
  
  try {
    // Fetch category page from Amazon
    const url = `https://www.amazon.com${category.url}`;
    const response = await fetch(url, {
      headers: {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept-Encoding': 'gzip, deflate, br',
        'DNT': '1',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1'
      }
    });
    
    if (!response.ok) {
      console.error(`Failed to fetch category ${category.name}: ${response.status}`);
      return discoveries;
    }
    
    const html = await response.text();
    const brands = extractBrandsFromHTML(html);
    
    console.log(`Found ${brands.length} brands in ${category.name}`);
    
    // Check each brand against database
    for (const brandName of brands) {
      const exists = await brandExists(env.DB, brandName);
      
      if (!exists) {
        // NEW BRAND DISCOVERED! 🎉
        discoveries.push({
          brand_name: brandName,
          discovered_via: `category:${category.name}`,
          category: category.name,
          estimated_value: 10000 / category.priority // Higher priority = higher value
        });
      }
    }
    
    return discoveries;
    
  } catch (e) {
    console.error(`Error scraping category ${category.name}:`, e);
    return discoveries;
  }
}

/**
 * Main handler - runs on cron schedule
 */
async function handleScheduled(env: Env): Promise<void> {
  console.log('🔍 Category Scraper starting...');
  
  const startTime = Date.now();
  let totalDiscoveries = 0;
  
  try {
    // Scrape high-priority categories first
    for (const category of PRIORITY_CATEGORIES.slice(0, 3)) { // Limit to 3 categories per run
      console.log(`Scraping category: ${category.name}...`);
      
      const discoveries = await scrapeCategory(env, category);
      
      // Queue all new discoveries
      for (const discovery of discoveries) {
        const queued = await queueBrandDiscovery(env.DB, discovery);
        if (queued) {
          totalDiscoveries++;
          console.log(`✨ NEW BRAND DISCOVERED: ${discovery.brand_name} (via ${discovery.discovered_via})`);
        }
      }
      
      // Update metrics
      await updateMetrics(env.DB, discoveries.length, category.name);
      
      // Rate limiting - wait 2 seconds between categories
      await new Promise(resolve => setTimeout(resolve, 2000));
    }
    
    const duration = Date.now() - startTime;
    console.log(`✅ Category Scraper complete: ${totalDiscoveries} new brands discovered in ${duration}ms`);
    
  } catch (e) {
    console.error('❌ Category Scraper failed:', e);
  }
}

/**
 * HTTP handler for manual triggers and status checks
 */
async function handleRequest(request: Request, env: Env): Promise<Response> {
  const url = new URL(request.url);
  
  // Status endpoint
  if (url.pathname === '/status') {
    const stats = await env.DB.prepare(`
      SELECT 
        COUNT(*) as total_queued,
        COUNT(CASE WHEN task_type = 'new_brand' THEN 1 END) as new_brands,
        COUNT(CASE WHEN completed_at IS NOT NULL THEN 1 END) as completed
      FROM discovery_queue
      WHERE created_at > datetime('now', '-24 hours')
    `).first();
    
    const todayMetrics = await env.DB.prepare(`
      SELECT brands_discovered, categories_scanned
      FROM discovery_metrics
      WHERE date = date('now')
    `).first();
    
    return Response.json({
      status: 'running',
      last_24_hours: stats,
      today: todayMetrics || { brands_discovered: 0, categories_scanned: 0 }
    });
  }
  
  // Manual trigger endpoint
  if (url.pathname === '/trigger' && request.method === 'POST') {
    await handleScheduled(env);
    return Response.json({ success: true, message: 'Category scraper triggered' });
  }
  
  return Response.json({ 
    name: 'cerebro-category-scraper',
    version: '1.0.0',
    endpoints: {
      '/status': 'GET - View scraper statistics',
      '/trigger': 'POST - Manually trigger scraper'
    }
  });
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    return handleRequest(request, env);
  },
  
  async scheduled(event: ScheduledEvent, env: Env, ctx: ExecutionContext): Promise<void> {
    ctx.waitUntil(handleScheduled(env));
  }
};
