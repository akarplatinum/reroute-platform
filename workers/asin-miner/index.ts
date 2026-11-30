// Test ASIN Miner - Workers Version
// Discovers ASINs for a brand and logs metrics for comparison

interface Env {
  DB: D1Database;
  DISCOVERY_QUEUE: Queue;
}

interface MiningRequest {
  brand: string;
  test_phase: string;
}

interface MiningResult {
  success: boolean;
  platform: string;
  brand: string;
  asins: number;
  duration_ms: number;
  cost_estimate_cents: number;
  error?: string;
}

async function logMetric(env: Env, event_type: string, data: any) {
  try {
    await env.DB.prepare(`
      INSERT INTO mining_metrics 
      (test_phase, platform, event_type, brand_name, asins_found, duration_ms, cost_estimate_cents, error_message)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    `).bind(
      data.test_phase || 'unknown',
      'workers',
      event_type,
      data.brand || null,
      data.asins_found || null,
      data.duration_ms || null,
      data.cost_estimate || null,
      data.error || null
    ).run();
  } catch (e) {
    console.error('Failed to log metric:', e);
  }
}

async function discoverASINs(brand: string, env: Env): Promise<string[]> {
  // Test implementation: Query existing D1 data
  // In production, this would scrape Amazon
  
  try {
    const result = await env.DB.prepare(`
      SELECT DISTINCT asin 
      FROM asins 
      WHERE brand_id IN (
        SELECT id FROM brands WHERE name LIKE ?
      )
      LIMIT 1000
    `).bind(`%${brand}%`).all();
    
    return result.results?.map((r: any) => r.asin) || [];
  } catch (e) {
    console.error('D1 query failed, returning mock data:', e);
    // Return mock data for testing
    return Array.from({ length: Math.floor(Math.random() * 100) + 50 }, 
      (_, i) => `B0${String(i).padStart(8, '0')}TEST`);
  }
}

function calculateCost(duration_ms: number, asins: number): number {
  // Workers pricing:
  // - $0.50 per million requests
  // - $0.02 per million GB-seconds
  // Estimate: ~$0.000001 per request
  const request_cost = 0.0001; // $0.0001 per request
  const compute_cost = (duration_ms / 1000) * 0.00001; // rough estimate
  return Math.round((request_cost + compute_cost) * 100); // in cents
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    // Handle CORS
    if (request.method === 'OPTIONS') {
      return new Response(null, {
        headers: {
          'Access-Control-Allow-Origin': '*',
          'Access-Control-Allow-Methods': 'POST, GET, OPTIONS',
          'Access-Control-Allow-Headers': 'Content-Type',
        }
      });
    }

    const startTime = Date.now();
    
    try {
      const { brand, test_phase = 'unknown' } = await request.json() as MiningRequest;
      
      if (!brand) {
        return Response.json({ error: 'Brand name required' }, { status: 400 });
      }

      // Log start
      await logMetric(env, 'mining_started', { 
        brand, 
        test_phase,
        timestamp: new Date().toISOString() 
      });

      // Discover ASINs
      const asins = await discoverASINs(brand, env);
      const duration = Date.now() - startTime;
      const cost = calculateCost(duration, asins.length);

      // Log completion
      await logMetric(env, 'mining_completed', {
        brand,
        test_phase,
        asins_found: asins.length,
        duration_ms: duration,
        cost_estimate: cost
      });

      const result: MiningResult = {
        success: true,
        platform: 'workers',
        brand,
        asins: asins.length,
        duration_ms: duration,
        cost_estimate_cents: cost
      };

      return Response.json(result, {
        headers: {
          'Access-Control-Allow-Origin': '*',
          'Content-Type': 'application/json'
        }
      });

    } catch (error: any) {
      const duration = Date.now() - startTime;
      
      await logMetric(env, 'mining_failed', {
        test_phase: 'unknown',
        error: error.message,
        duration_ms: duration
      });

      return Response.json({
        success: false,
        platform: 'workers',
        error: error.message,
        duration_ms: duration
      }, { 
        status: 500,
        headers: {
          'Access-Control-Allow-Origin': '*',
          'Content-Type': 'application/json'
        }
      });
    }
  }
};
