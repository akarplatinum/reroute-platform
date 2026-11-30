/**
 * Seller Tracker Worker
 * Tracks seller activity across brands and builds seller network graphs
 */

import type { Env, QueueMessage, SellerScanMessage, Seller } from '../../src/types';

export default {
  async queue(batch: MessageBatch<QueueMessage>, env: Env): Promise<void> {
    for (const message of batch.messages) {
      try {
        if (message.body.type === 'seller_scan') {
          await processSellerScan(message.body as SellerScanMessage, env);
        }
        message.ack();
      } catch (error) {
        console.error('Seller Tracker error:', error);
        message.retry();
      }
    }
  },
};

async function processSellerScan(message: SellerScanMessage, env: Env): Promise<void> {
  const { seller_id, depth = 1 } = message;
  
  console.log(`[Seller Tracker] Scanning seller: ${seller_id}, depth: ${depth}`);

  // Get seller's current portfolio
  const { results: footprint } = await env.DB.prepare(
    'SELECT * FROM reseller_footprint WHERE seller_id = ?'
  ).bind(seller_id).all();

  const brands = new Set(footprint.map((f: any) => f.brand_id));
  const totalOffers = footprint.length;

  // Update seller record
  await env.DB.prepare(
    `INSERT INTO sellers (seller_id, total_offers, unique_brands_count, brands_carried, last_seen_at)
     VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
     ON CONFLICT(seller_id) DO UPDATE SET
       total_offers = excluded.total_offers,
       unique_brands_count = excluded.unique_brands_count,
       brands_carried = excluded.brands_carried,
       last_seen_at = CURRENT_TIMESTAMP`
  )
    .bind(seller_id, totalOffers, brands.size, JSON.stringify([...brands]))
    .run();

  // Calculate jihad risk
  const isJihadParticipant = await detectJihadParticipation(seller_id, env);
  
  if (isJihadParticipant) {
    await env.DB.prepare(
      'UPDATE sellers SET jihad_participant = 1, is_suspect_reseller = 1 WHERE seller_id = ?'
    ).bind(seller_id).run();
  }

  console.log(`[Seller Tracker] Updated ${seller_id}: ${totalOffers} offers across ${brands.size} brands`);
}

async function detectJihadParticipation(sellerId: string, env: Env): Promise<boolean> {
  const { results } = await env.DB.prepare(
    'SELECT SUM(undercut_count) as total_undercuts FROM reseller_footprint WHERE seller_id = ?'
  ).bind(sellerId).all();

  return (results[0] as any)?.total_undercuts > 10;
}
