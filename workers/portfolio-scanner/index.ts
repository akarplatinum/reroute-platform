/**
 * Portfolio Scanner Worker
 * Scans seller portfolios to discover new brands/products
 */

import type { Env } from '../../src/types';

export default {
  async scheduled(event: ScheduledEvent, env: Env): Promise<void> {
    console.log('[Portfolio Scanner] Running discovery scan');
    
    // Find sellers with high product counts (likely resellers)
    const { results: activeSellers } = await env.DB.prepare(
      `SELECT seller_id, unique_brands_count, total_offers 
       FROM sellers 
       WHERE total_offers > 20
       ORDER BY last_seen_at DESC 
       LIMIT 50`
    ).all();

    for (const seller of activeSellers as any[]) {
      await scanSellerForNewBrands(seller.seller_id, env);
    }
  },
};

async function scanSellerForNewBrands(sellerId: string, env: Env): Promise<void> {
  // PRODUCTION: Scrape seller storefront
  // DEMO: Simulate finding new products
  
  const discoveredProducts = generateDiscoveredProducts();
  
  for (const product of discoveredProducts) {
    // Check if brand exists
    const existingBrand = await env.DB.prepare(
      'SELECT brand_id FROM brands WHERE brand_name = ?'
    ).bind(product.brand_name).first();

    let brandId: string;

    if (!existingBrand) {
      // New brand discovered!
      brandId = `brand-discovered-${Date.now()}-${Math.random().toString(36).substring(7)}`;
      
      await env.DB.prepare(
        `INSERT INTO brands (brand_id, brand_name, domain, discovery_source, discovery_confidence, tracking_enabled)
         VALUES (?, ?, 'amazon.com', 'seller_network', 0.7, 1)`
      ).bind(brandId, product.brand_name).run();

      console.log(`[Portfolio Scanner] NEW BRAND DISCOVERED: ${product.brand_name} via ${sellerId}`);
      
      // Queue brand scan
      await env.DISCOVERY_QUEUE.send({
        type: 'brand_scan',
        brand_id: brandId,
        brand_name: product.brand_name,
      });
    } else {
      brandId = (existingBrand as any).brand_id;
    }

    // Add ASIN if new
    const existingAsin = await env.DB.prepare(
      'SELECT asin FROM asins WHERE asin = ?'
    ).bind(product.asin).first();

    if (!existingAsin) {
      await env.DB.prepare(
        `INSERT INTO asins (asin, brand_id, domain, discovery_method, discovered_at)
         VALUES (?, ?, 'amazon.com', 'seller_portfolio', CURRENT_TIMESTAMP)`
      ).bind(product.asin, brandId).run();
    }
  }
}

function generateDiscoveredProducts() {
  const brandNames = ['Acme Co', 'TechPro', 'HomeEssentials', 'PetLove', 'FitGear'];
  const count = Math.floor(Math.random() * 3) + 1;
  
  return Array.from({ length: count }, () => ({
    asin: `B0${Math.random().toString(36).substring(2, 9).toUpperCase()}`,
    brand_name: brandNames[Math.floor(Math.random() * brandNames.length)],
  }));
}
