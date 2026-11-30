/**
 * Jihad Detector Worker
 * Identifies coordinated reseller attacks and MAP violations
 */

import { Hono } from 'hono';
import type { Env, JihadDetectionResult } from '../../src/types';

const app = new Hono<{ Bindings: Env }>();

app.post('/analyze/:brand_id', async (c) => {
  const brandId = c.req.param('brand_id');
  
  const result = await analyzeJihadRisk(brandId, c.env);
  
  // Update brand risk score
  await c.env.DB.prepare(
    'UPDATE brands SET jihad_risk_score = ? WHERE brand_id = ?'
  ).bind(result.total_risk_score, brandId).run();
  
  return c.json({ success: true, data: result });
});

async function analyzeJihadRisk(brandId: string, env: Env): Promise<JihadDetectionResult> {
  // Get all sellers for this brand
  const { results: sellers } = await env.DB.prepare(
    `SELECT 
       s.seller_id,
       s.seller_name,
       COUNT(DISTINCT rf.asin) as offer_count,
       SUM(rf.undercut_count) as undercut_count,
       AVG(rf.min_price_cents) as avg_min_price
     FROM sellers s
     JOIN reseller_footprint rf ON s.seller_id = rf.seller_id
     WHERE rf.brand_id = ? AND rf.is_authorized_for_brand = 0
     GROUP BY s.seller_id
     HAVING offer_count > 3`
  ).bind(brandId).all();

  const suspectSellers = (sellers as any[]).map(s => {
    const indicators: string[] = [];
    let riskScore = 0;

    // High product coverage
    if (s.offer_count > 10) {
      indicators.push('High product coverage (>10 ASINs)');
      riskScore += 0.3;
    }

    // Frequent undercutting
    if (s.undercut_count > 5) {
      indicators.push(`Frequent price undercutting (${s.undercut_count}x)`);
      riskScore += 0.4;
    }

    // Aggressive pricing
    if (s.avg_min_price < 5000) {
      indicators.push('Aggressive low pricing');
      riskScore += 0.2;
    }

    return {
      seller_id: s.seller_id,
      seller_name: s.seller_name || 'Unknown',
      risk_score: Math.min(1.0, riskScore),
      indicators,
      offer_count: s.offer_count,
      undercut_count: s.undercut_count,
    };
  }).filter(s => s.risk_score > 0.3);

  const totalRiskScore = suspectSellers.length > 0
    ? suspectSellers.reduce((sum, s) => sum + s.risk_score, 0) / suspectSellers.length
    : 0;

  let recommendation: 'monitor' | 'investigate' | 'urgent' = 'monitor';
  if (totalRiskScore > 0.7 || suspectSellers.length > 10) recommendation = 'urgent';
  else if (totalRiskScore > 0.4 || suspectSellers.length > 5) recommendation = 'investigate';

  return {
    brand_id: brandId,
    suspect_sellers: suspectSellers,
    total_risk_score: totalRiskScore,
    recommendation,
  };
}

app.get('/health', (c) => c.json({ service: 'jihad-detector', status: 'healthy' }));

export default app;
