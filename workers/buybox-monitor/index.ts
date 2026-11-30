/**
 * Buy Box Monitor Worker
 * Tracks Buy Box changes and identifies pricing patterns
 */

import type { Env, BuyBoxHistory } from '../../src/types';

export default {
  async scheduled(event: ScheduledEvent, env: Env): Promise<void> {
    console.log('[Buy Box Monitor] Running scheduled check');
    
    // Get top ASINs to monitor
    const { results: topAsins } = await env.DB.prepare(
      `SELECT asin, brand_id FROM asins 
       WHERE estimated_monthly_revenue_cents > 50000
       ORDER BY estimated_monthly_revenue_cents DESC 
       LIMIT 100`
    ).all();

    for (const { asin, brand_id } of topAsins as any[]) {
      await checkBuyBox(asin as string, brand_id as string, env);
    }
  },
};

async function checkBuyBox(asin: string, brandId: string, env: Env): Promise<void> {
  // PRODUCTION: Scrape current Buy Box winner
  // DEMO: Simulate Buy Box data
  const currentSeller = `seller-${Math.random().toString(36).substring(7)}`;
  const currentPrice = Math.floor(Math.random() * 10000) + 1000;

  // Get previous Buy Box holder
  const previous = await env.DB.prepare(
    'SELECT seller_id, price_cents FROM buybox_history WHERE asin = ? ORDER BY captured_at DESC LIMIT 1'
  ).bind(asin).first<BuyBoxHistory>();

  let changedFromSeller: string | null = null;
  let changedFromPrice: number | null = null;

  if (previous && previous.seller_id !== currentSeller) {
    changedFromSeller = previous.seller_id;
    changedFromPrice = previous.price_cents;
    
    console.log(`[Buy Box Monitor] Buy Box changed for ${asin}: ${previous.seller_id} → ${currentSeller}`);
  }

  // Record Buy Box snapshot
  await env.DB.prepare(
    `INSERT INTO buybox_history (asin, seller_id, price_cents, fulfillment_method, changed_from_seller_id, changed_from_price_cents, captured_at)
     VALUES (?, ?, ?, 'FBA', ?, ?, CURRENT_TIMESTAMP)`
  )
    .bind(asin, currentSeller, currentPrice, changedFromSeller, changedFromPrice)
    .run();

  // Update reseller footprint
  await env.DB.prepare(
    `INSERT INTO reseller_footprint (seller_id, brand_id, asin, last_seen_at)
     VALUES (?, ?, ?, CURRENT_TIMESTAMP)
     ON CONFLICT(seller_id, brand_id, asin) DO UPDATE SET
       last_seen_at = CURRENT_TIMESTAMP,
       total_observations = total_observations + 1`
  )
    .bind(currentSeller, brandId, asin)
    .run();
}
