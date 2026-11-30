/**
 * Cerebro OS Main API Worker - PRODUCTION SECURE
 * 
 * Production-grade REST API with comprehensive security:
 * - JWT authentication + API key support
 * - Multi-tenant isolation with RLS
 * - Per-tenant rate limiting
 * - Encrypted credential storage
 * - CORS configuration
 * - Audit logging
 * 
 * @see ARCHITECTURE.md for design decisions
 * @see API.md for endpoint documentation
 * @see SECURITY.md for security architecture
 */

import { Hono } from 'hono';
import { cors } from 'hono/cors';
import type { Env, ApiResponse } from './types';
import BSREstimator from './bsr-estimator';
import { 
  authMiddleware, 
  optionalAuthMiddleware, 
  requireRole, 
  requirePermission,
  getAuth,
  generateAPIKey,
  revokeAPIKey,
  encryptCredentials,
  decryptCredentials,
  type AuthContext 
} from './auth';
import { 
  rateLimitMiddleware, 
  globalRateLimitMiddleware, 
  costBasedRateLimitMiddleware 
} from './rate-limiter';
import { 
  getTenantDB, 
  checkQuota, 
  createTenant, 
  listTenants 
} from './tenant-isolation';

const app = new Hono<{ Bindings: Env; Variables: { auth?: AuthContext } }>();

// ========================================
// CORS CONFIGURATION
// ========================================

app.use('/*', async (c, next) => {
  const allowedOrigins = c.env.ALLOWED_ORIGINS?.split(',') || ['https://app.reroute.com'];
  const origin = c.req.header('Origin') || '';
  
  if (allowedOrigins.includes(origin) || allowedOrigins.includes('*')) {
    c.header('Access-Control-Allow-Origin', origin || allowedOrigins[0]);
    c.header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS');
    c.header('Access-Control-Allow-Headers', 'Content-Type, Authorization');
    c.header('Access-Control-Allow-Credentials', 'true');
    c.header('Access-Control-Max-Age', '86400');
  }
  
  if (c.req.method === 'OPTIONS') {
    return c.text('', 204);
  }
  
  await next();
});

// ========================================
// SECURITY HEADERS
// ========================================

app.use('/*', async (c, next) => {
  c.header('X-Content-Type-Options', 'nosniff');
  c.header('X-Frame-Options', 'DENY');
  c.header('X-XSS-Protection', '1; mode=block');
  c.header('Strict-Transport-Security', 'max-age=31536000; includeSubDomains');
  c.header('Referrer-Policy', 'strict-origin-when-cross-origin');
  await next();
});

// ========================================
// PUBLIC ROUTES (no auth required)
// ========================================

// Health check
app.get('/health', (c) => {
  return c.json({
    success: true,
    service: 'Cerebro OS',
    version: '1.0.0',
    timestamp: new Date().toISOString(),
    environment: c.env.ENVIRONMENT,
  });
});

// Auth status check
app.get('/auth/status', optionalAuthMiddleware, (c) => {
  const auth = c.get('auth');
  
  if (!auth) {
    return c.json({ authenticated: false });
  }
  
  return c.json({
    authenticated: true,
    tenant_id: auth.tenant_id,
    user_id: auth.user_id,
    role: auth.role,
    permissions: auth.permissions,
  });
});

// ========================================
// AUTHENTICATED ROUTES (require auth + rate limiting)
// ========================================

// Apply authentication and rate limiting to all /api/* routes
app.use('/api/*', authMiddleware);
app.use('/api/*', globalRateLimitMiddleware);
app.use('/api/*', rateLimitMiddleware);
app.use('/api/*', costBasedRateLimitMiddleware);

// ========================================
// BRAND ROUTES
// ========================================

app.get('/api/brands', requirePermission('brands:read'), async (c) => {
  const auth = getAuth(c);
  const tenantDB = getTenantDB(c.env, auth);
  
  const limit = parseInt(c.req.query('limit') || '50');
  const offset = parseInt(c.req.query('offset') || '0');
  const sortBy = c.req.query('sort') || 'revenue';

  let orderBy = 'estimated_revenue_cents DESC';
  if (sortBy === 'jihad') orderBy = 'jihad_risk_score DESC';
  if (sortBy === 'asins') orderBy = 'total_asins DESC';
  if (sortBy === 'recent') orderBy = 'last_scan_at DESC';

  const brands = await tenantDB.select(
    'brands',
    '*',
    { tracking_enabled: 1 },
    { orderBy, limit, offset }
  );

  return c.json<ApiResponse>({
    success: true,
    data: { brands, limit, offset },
    timestamp: new Date().toISOString(),
  });
});

app.get('/api/brands/:brand_id', requirePermission('brands:read'), async (c) => {
  const auth = getAuth(c);
  const tenantDB = getTenantDB(c.env, auth);
  const brandId = c.req.param('brand_id');

  const [brand] = await tenantDB.select('brands', '*', { brand_id: brandId });

  if (!brand) {
    return c.json<ApiResponse>({ success: false, error: 'Brand not found' }, 404);
  }

  // Get brand ASINs
  const asins = await tenantDB.select(
    'asins',
    '*',
    { brand_id: brandId },
    { orderBy: 'estimated_monthly_revenue_cents DESC', limit: 100 }
  );

  // Get reseller stats
  const resellerStats = await c.env.DB.prepare(
    `SELECT 
       COUNT(DISTINCT seller_id) as total_sellers,
       COUNT(DISTINCT CASE WHEN is_authorized_for_brand = 0 THEN seller_id END) as unauthorized_sellers
     FROM reseller_footprint 
     WHERE brand_id = ? AND tenant_id = ?`
  )
    .bind(brandId, auth.tenant_id)
    .first();

  return c.json<ApiResponse>({
    success: true,
    data: { brand, asins, reseller_stats: resellerStats },
    timestamp: new Date().toISOString(),
  });
});

app.post('/api/brands', requirePermission('brands:write'), async (c) => {
  const auth = getAuth(c);
  const tenantDB = getTenantDB(c.env, auth);
  
  // Check quota
  const quota = await checkQuota(c.env, auth.tenant_id, 'max_brands');
  if (!quota.allowed) {
    return c.json<ApiResponse>({
      success: false,
      error: 'Brand quota exceeded',
      quota: { current: quota.current, limit: quota.limit }
    }, 429);
  }

  const body = await c.req.json();
  const { brand_name, domain = 'amazon.com', website, category, notes } = body;

  if (!brand_name) {
    return c.json<ApiResponse>({ success: false, error: 'brand_name required' }, 400);
  }

  const brandId = `brand-${Date.now()}-${Math.random().toString(36).substring(7)}`;

  await tenantDB.insert('brands', {
    brand_id: brandId,
    brand_name,
    domain,
    website,
    category,
    notes,
    discovery_source: 'manual',
  });

  // Queue brand scan
  await c.env.DISCOVERY_QUEUE.send({
    type: 'brand_scan',
    brand_id: brandId,
    brand_name,
    tenant_id: auth.tenant_id,
  });

  return c.json<ApiResponse>({
    success: true,
    data: { brand_id: brandId, message: 'Brand added and scan queued' },
    timestamp: new Date().toISOString(),
  });
});

// ========================================
// ASIN ROUTES
// ========================================

app.get('/api/asins/:asin', requirePermission('asins:read'), async (c) => {
  const auth = getAuth(c);
  const tenantDB = getTenantDB(c.env, auth);
  const asin = c.req.param('asin');

  const [asinData] = await tenantDB.select('asins', '*', { asin });

  if (!asinData) {
    return c.json<ApiResponse>({ success: false, error: 'ASIN not found' }, 404);
  }

  // Get current offers
  const offers = await tenantDB.select(
    'offers',
    '*',
    { asin },
    { orderBy: 'observed_at DESC', limit: 20 }
  );

  // Get Buy Box history
  const buyboxHistory = await tenantDB.select(
    'buybox_history',
    '*',
    { asin },
    { orderBy: 'captured_at DESC', limit: 50 }
  );

  return c.json<ApiResponse>({
    success: true,
    data: { asin: asinData, offers, buybox_history: buyboxHistory },
    timestamp: new Date().toISOString(),
  });
});

// ========================================
// BSR ESTIMATION ROUTES
// ========================================

app.post('/api/bsr/estimate', requirePermission('asins:read'), async (c) => {
  const body = await c.req.json();
  const { bsr, category, price_cents, domain = 'amazon.com' } = body;

  if (!bsr || !category) {
    return c.json<ApiResponse>({ success: false, error: 'bsr and category required' }, 400);
  }

  const estimator = new BSREstimator(c.env);
  const estimation = await estimator.estimateSales(bsr, category, price_cents, domain);

  return c.json<ApiResponse>({
    success: true,
    data: estimation,
    timestamp: new Date().toISOString(),
  });
});

app.post('/api/bsr/batch', requirePermission('asins:read'), async (c) => {
  const body = await c.req.json();
  const { items } = body;

  if (!items || !Array.isArray(items)) {
    return c.json<ApiResponse>({ success: false, error: 'items array required' }, 400);
  }

  const estimator = new BSREstimator(c.env);
  const results = await estimator.estimateBatch(items);

  return c.json<ApiResponse>({
    success: true,
    data: { estimations: Object.fromEntries(results) },
    timestamp: new Date().toISOString(),
  });
});

// ========================================
// SELLER INTELLIGENCE ROUTES
// ========================================

app.get('/api/sellers/:seller_id', requirePermission('sellers:read'), async (c) => {
  const auth = getAuth(c);
  const tenantDB = getTenantDB(c.env, auth);
  const sellerId = c.req.param('seller_id');

  const [seller] = await tenantDB.select('sellers', '*', { seller_id: sellerId });

  if (!seller) {
    return c.json<ApiResponse>({ success: false, error: 'Seller not found' }, 404);
  }

  // Get seller footprint with tenant isolation
  const footprint = await tenantDB.raw(
    `SELECT rf.*, b.brand_name, a.title 
     FROM reseller_footprint rf
     JOIN brands b ON rf.brand_id = b.brand_id
     LEFT JOIN asins a ON rf.asin = a.asin
     WHERE rf.seller_id = ? AND rf.tenant_id = ?
     ORDER BY rf.last_seen_at DESC
     LIMIT 100`,
    [sellerId, auth.tenant_id]
  );

  return c.json<ApiResponse>({
    success: true,
    data: { seller, footprint },
    timestamp: new Date().toISOString(),
  });
});

// ========================================
// JIHAD DETECTION ROUTES
// ========================================

app.get('/api/jihad/:brand_id', requirePermission('sellers:read'), async (c) => {
  const auth = getAuth(c);
  const brandId = c.req.param('brand_id');

  // Get suspect sellers with tenant isolation
  const suspectSellers = await getTenantDB(c.env, auth).raw(
    `SELECT 
       s.seller_id,
       s.seller_name,
       s.is_suspect_reseller,
       s.jihad_participant,
       COUNT(DISTINCT rf.asin) as offer_count,
       SUM(rf.undercut_count) as undercut_count,
       AVG(rf.avg_price_cents) as avg_price
     FROM sellers s
     JOIN reseller_footprint rf ON s.seller_id = rf.seller_id
     WHERE rf.brand_id = ? AND s.is_suspect_reseller = 1 AND rf.tenant_id = ?
     GROUP BY s.seller_id
     ORDER BY undercut_count DESC`,
    [brandId, auth.tenant_id]
  );

  // Calculate risk indicators (same logic as before)
  const analysisResults = suspectSellers.map((s: any) => {
    const indicators: string[] = [];
    let riskScore = 0;

    if (s.undercut_count > 10) {
      indicators.push('Frequent price undercutting');
      riskScore += 0.3;
    }
    if (s.offer_count > 20) {
      indicators.push('High product coverage');
      riskScore += 0.2;
    }
    if (s.jihad_participant) {
      indicators.push('Known MAP violator');
      riskScore += 0.4;
    }

    return { ...s, indicators, risk_score: Math.min(1.0, riskScore) };
  });

  const totalRiskScore = analysisResults.reduce((sum: number, s: any) => sum + s.risk_score, 0) / 
                         Math.max(1, analysisResults.length);

  let recommendation: 'monitor' | 'investigate' | 'urgent' = 'monitor';
  if (totalRiskScore > 0.7) recommendation = 'urgent';
  else if (totalRiskScore > 0.4) recommendation = 'investigate';

  return c.json<ApiResponse>({
    success: true,
    data: {
      brand_id: brandId,
      suspect_sellers: analysisResults,
      total_risk_score: totalRiskScore,
      recommendation,
    },
    timestamp: new Date().toISOString(),
  });
});

// ========================================
// DISCOVERY JOB ROUTES
// ========================================

app.get('/api/jobs', requirePermission('jobs:read'), async (c) => {
  const auth = getAuth(c);
  const tenantDB = getTenantDB(c.env, auth);
  
  const status = c.req.query('status') || 'all';
  const limit = parseInt(c.req.query('limit') || '50');

  const where = status !== 'all' ? { status } : {};
  const jobs = await tenantDB.select('discovery_jobs', '*', where, { 
    orderBy: 'created_at DESC', 
    limit 
  });

  return c.json<ApiResponse>({
    success: true,
    data: { jobs, status },
    timestamp: new Date().toISOString(),
  });
});

app.post('/api/jobs/scan-brand/:brand_id', requirePermission('jobs:create'), async (c) => {
  const auth = getAuth(c);
  const tenantDB = getTenantDB(c.env, auth);
  const brandId = c.req.param('brand_id');
  const forceRefresh = c.req.query('force') === 'true';

  // Check job quota
  const quota = await checkQuota(c.env, auth.tenant_id, 'max_concurrent_jobs');
  if (!quota.allowed) {
    return c.json<ApiResponse>({
      success: false,
      error: 'Concurrent job quota exceeded',
      quota: { current: quota.current, limit: quota.limit }
    }, 429);
  }

  const [brand] = await tenantDB.select('brands', '*', { brand_id: brandId });

  if (!brand) {
    return c.json<ApiResponse>({ success: false, error: 'Brand not found' }, 404);
  }

  // Queue discovery job
  await c.env.DISCOVERY_QUEUE.send({
    type: 'brand_scan',
    brand_id: brandId,
    brand_name: (brand as any).brand_name,
    force_refresh: forceRefresh,
    tenant_id: auth.tenant_id,
  });

  return c.json<ApiResponse>({
    success: true,
    data: { message: 'Brand scan queued', brand_id: brandId },
    timestamp: new Date().toISOString(),
  });
});

// ========================================
// DASHBOARD STATS
// ========================================

app.get('/api/stats', requirePermission('brands:read'), async (c) => {
  const auth = getAuth(c);
  const tenantDB = getTenantDB(c.env, auth);

  // All stats are tenant-scoped
  const brandStats = await c.env.DB.prepare(
    `SELECT 
       COUNT(*) as total_brands,
       SUM(total_asins) as total_asins,
       SUM(estimated_revenue_cents) as total_revenue_cents,
       COUNT(CASE WHEN jihad_risk_score > 0.5 THEN 1 END) as high_risk_brands
     FROM brands 
     WHERE tracking_enabled = 1 AND tenant_id = ?`
  ).bind(auth.tenant_id).first();

  const sellerStats = await c.env.DB.prepare(
    `SELECT 
       COUNT(*) as total_sellers,
       COUNT(CASE WHEN is_suspect_reseller = 1 THEN 1 END) as suspect_sellers,
       COUNT(CASE WHEN jihad_participant = 1 THEN 1 END) as jihad_participants
     FROM sellers
     WHERE tenant_id = ?`
  ).bind(auth.tenant_id).first();

  const jobStats = await c.env.DB.prepare(
    `SELECT 
       COUNT(*) as total_jobs,
       COUNT(CASE WHEN status = 'running' THEN 1 END) as running_jobs,
       COUNT(CASE WHEN status = 'failed' THEN 1 END) as failed_jobs
     FROM discovery_jobs 
     WHERE created_at > datetime('now', '-7 days') AND tenant_id = ?`
  ).bind(auth.tenant_id).first();

  return c.json<ApiResponse>({
    success: true,
    data: { brands: brandStats, sellers: sellerStats, jobs: jobStats },
    timestamp: new Date().toISOString(),
  });
});

// ========================================
// ADMIN ROUTES (admin role only)
// ========================================

// API key management
app.post('/api/admin/api-keys', requireRole('admin'), async (c) => {
  const auth = getAuth(c);
  const body = await c.req.json();
  const { name, role = 'user', permissions = [], expires_in_days } = body;

  if (!name) {
    return c.json<ApiResponse>({ success: false, error: 'name required' }, 400);
  }

  const { key, key_id } = await generateAPIKey(
    c.env,
    auth.tenant_id,
    name,
    role,
    auth.user_id,
    permissions,
    expires_in_days
  );

  return c.json<ApiResponse>({
    success: true,
    data: { 
      api_key: key, 
      key_id, 
      warning: 'Save this key securely - it will not be shown again' 
    },
    timestamp: new Date().toISOString(),
  });
});

app.delete('/api/admin/api-keys/:key_id', requireRole('admin'), async (c) => {
  const auth = getAuth(c);
  const keyId = c.req.param('key_id');

  const revoked = await revokeAPIKey(c.env, auth.tenant_id, keyId);

  if (!revoked) {
    return c.json<ApiResponse>({ success: false, error: 'API key not found' }, 404);
  }

  return c.json<ApiResponse>({
    success: true,
    data: { message: 'API key revoked', key_id: keyId },
    timestamp: new Date().toISOString(),
  });
});

// Encrypted credential management
app.post('/api/admin/credentials', requireRole('admin'), async (c) => {
  const auth = getAuth(c);
  const body = await c.req.json();
  const { credential_type, credential_name, data, marketplace, region } = body;

  if (!credential_type || !credential_name || !data) {
    return c.json<ApiResponse>({ 
      success: false, 
      error: 'credential_type, credential_name, and data required' 
    }, 400);
  }

  // Encrypt credentials
  const { encrypted, iv } = await encryptCredentials(
    JSON.stringify(data),
    c.env.CREDENTIALS_ENCRYPTION_KEY
  );

  const credentialId = `cred-${Date.now()}-${Math.random().toString(36).substring(7)}`;

  await c.env.DB.prepare(
    `INSERT INTO encrypted_credentials (
      credential_id, tenant_id, credential_type, credential_name,
      encrypted_data, encryption_iv, marketplace, region, is_active
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)`
  )
    .bind(credentialId, auth.tenant_id, credential_type, credential_name, encrypted, iv, marketplace, region)
    .run();

  return c.json<ApiResponse>({
    success: true,
    data: { credential_id, message: 'Credentials encrypted and stored' },
    timestamp: new Date().toISOString(),
  });
});

// ========================================
// 404 Handler
// ========================================

app.notFound((c) => {
  return c.json<ApiResponse>(
    { success: false, error: 'Not found', timestamp: new Date().toISOString() },
    404
  );
});

// ========================================
// ERROR HANDLER
// ========================================

app.onError((err, c) => {
  console.error('[API Error]', err);
  
  return c.json<ApiResponse>(
    { 
      success: false, 
      error: c.env.ENVIRONMENT === 'production' 
        ? 'Internal server error' 
        : err.message,
      timestamp: new Date().toISOString() 
    },
    500
  );
});

export default app;
