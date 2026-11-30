/**
 * BSR Estimator Worker (Dedicated Service)
 * High-performance BSR estimation service
 */

import { Hono } from 'hono';
import BSREstimator, { CategoryManager } from '../../src/bsr-estimator';
import type { Env } from '../../src/types';

const app = new Hono<{ Bindings: Env }>();

app.post('/estimate', async (c) => {
  const { bsr, category, price_cents, domain } = await c.req.json();
  
  const estimator = new BSREstimator(c.env);
  const result = await estimator.estimateSales(bsr, category, price_cents, domain);
  
  return c.json({ success: true, data: result });
});

app.post('/batch', async (c) => {
  const { items } = await c.req.json();
  
  const estimator = new BSREstimator(c.env);
  const results = await estimator.estimateBatch(items);
  
  return c.json({ success: true, data: Object.fromEntries(results) });
});

app.get('/categories', async (c) => {
  const manager = new CategoryManager(c.env);
  const categories = await manager.getAllCoefficients();
  
  return c.json({ success: true, data: categories });
});

app.post('/categories/:category_id/calibrate', async (c) => {
  const categoryId = c.req.param('category_id');
  const { data_points } = await c.req.json();
  
  const manager = new CategoryManager(c.env);
  const result = await manager.calibrateCategory(categoryId, data_points);
  
  return c.json({ success: true, data: result });
});

app.get('/health', (c) => c.json({ service: 'bsr-estimator', status: 'healthy' }));

export default app;
