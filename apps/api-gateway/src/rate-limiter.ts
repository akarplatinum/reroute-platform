/**
 * Cerebro OS Rate Limiting
 * 
 * Per-tenant token bucket rate limiting with Cloudflare Durable Objects.
 * Prevents abuse and ensures fair resource allocation across tenants.
 * 
 * Features:
 * - Token bucket algorithm (burst tolerance)
 * - Per-tenant and per-endpoint limits
 * - Sliding window for distributed rate limiting
 * - Automatic cleanup of expired buckets
 * - Rate limit headers (X-RateLimit-*)
 */

import { Context } from 'hono';
import type { Env } from './types';
import { getAuth } from './auth';

// ========================================
// RATE LIMIT CONFIGURATION
// ========================================

export interface RateLimitConfig {
  requests: number; // Max requests per window
  window: number; // Window size in seconds
  burst?: number; // Allow burst (default: 2x requests)
}

// Rate limit tiers by role
export const RATE_LIMITS: Record<string, RateLimitConfig> = {
  // Admin tier - highest limits
  admin: {
    requests: 10000,
    window: 3600, // 10k requests per hour
    burst: 20000,
  },
  // User tier - standard limits
  user: {
    requests: 1000,
    window: 3600, // 1k requests per hour
    burst: 2000,
  },
  // Read-only tier - limited writes
  readonly: {
    requests: 500,
    window: 3600, // 500 requests per hour
    burst: 1000,
  },
  // Service tier - higher limits for integrations
  service: {
    requests: 5000,
    window: 3600, // 5k requests per hour
    burst: 10000,
  },
  // Anonymous/unauthenticated - very limited
  anonymous: {
    requests: 100,
    window: 3600, // 100 requests per hour
    burst: 200,
  },
};

// Per-endpoint overrides (more restrictive for expensive operations)
export const ENDPOINT_LIMITS: Record<string, RateLimitConfig> = {
  'POST:/api/brands': {
    requests: 100,
    window: 3600,
  },
  'POST:/api/jobs/scan-brand/:brand_id': {
    requests: 50,
    window: 3600,
  },
  'POST:/api/bsr/batch': {
    requests: 200,
    window: 3600,
  },
};

// ========================================
// RATE LIMITING MIDDLEWARE
// ========================================

/**
 * Rate limiting middleware using token bucket algorithm
 * Stores state in KV for distributed rate limiting
 */
export async function rateLimitMiddleware(
  c: Context<{ Bindings: Env }>,
  next: () => Promise<void>
) {
  const auth = c.get('auth');
  const tenantId = auth?.tenant_id || 'anonymous';
  const role = auth?.role || 'anonymous';
  const path = c.req.path;
  const method = c.req.method;

  // Get rate limit config (endpoint-specific or role-based)
  const endpointKey = `${method}:${path}`;
  const config = ENDPOINT_LIMITS[endpointKey] || RATE_LIMITS[role];

  if (!config) {
    // No rate limit configured, allow request
    await next();
    return;
  }

  // Check rate limit
  const rateLimitKey = `rate_limit:${tenantId}:${endpointKey}`;
  const result = await checkRateLimit(c.env, rateLimitKey, config);

  // Set rate limit headers
  c.header('X-RateLimit-Limit', config.requests.toString());
  c.header('X-RateLimit-Remaining', Math.max(0, result.remaining).toString());
  c.header('X-RateLimit-Reset', result.resetAt.toString());

  if (!result.allowed) {
    const retryAfter = Math.ceil((result.resetAt - Date.now()) / 1000);
    c.header('Retry-After', retryAfter.toString());

    return c.json(
      {
        success: false,
        error: 'Rate limit exceeded',
        limit: config.requests,
        window: config.window,
        retry_after: retryAfter,
        reset_at: new Date(result.resetAt).toISOString(),
      },
      429
    );
  }

  await next();
}

/**
 * Per-tenant global rate limiter (applies across all endpoints)
 */
export async function globalRateLimitMiddleware(
  c: Context<{ Bindings: Env }>,
  next: () => Promise<void>
) {
  const auth = c.get('auth');
  const tenantId = auth?.tenant_id || 'anonymous';
  const role = auth?.role || 'anonymous';

  // Global rate limit is 10x the per-endpoint limit
  const config = RATE_LIMITS[role];
  const globalConfig: RateLimitConfig = {
    requests: config.requests * 10,
    window: config.window,
    burst: config.burst ? config.burst * 10 : config.requests * 20,
  };

  const rateLimitKey = `rate_limit:${tenantId}:global`;
  const result = await checkRateLimit(c.env, rateLimitKey, globalConfig);

  c.header('X-RateLimit-Global-Limit', globalConfig.requests.toString());
  c.header('X-RateLimit-Global-Remaining', Math.max(0, result.remaining).toString());

  if (!result.allowed) {
    const retryAfter = Math.ceil((result.resetAt - Date.now()) / 1000);
    c.header('Retry-After', retryAfter.toString());

    return c.json(
      {
        success: false,
        error: 'Global rate limit exceeded',
        limit: globalConfig.requests,
        window: globalConfig.window,
        retry_after: retryAfter,
      },
      429
    );
  }

  await next();
}

// ========================================
// TOKEN BUCKET IMPLEMENTATION
// ========================================

interface TokenBucket {
  tokens: number;
  lastRefill: number;
  resetAt: number;
}

interface RateLimitResult {
  allowed: boolean;
  remaining: number;
  resetAt: number;
}

/**
 * Check rate limit using token bucket algorithm
 * Stored in KV with TTL for automatic cleanup
 */
async function checkRateLimit(
  env: Env,
  key: string,
  config: RateLimitConfig
): Promise<RateLimitResult> {
  const now = Date.now();
  const windowMs = config.window * 1000;
  const burstLimit = config.burst || config.requests * 2;

  // Try to get existing bucket from KV
  let bucket: TokenBucket | null = null;

  if (env.RATE_LIMIT_KV) {
    const bucketJson = await env.RATE_LIMIT_KV.get(key);
    if (bucketJson) {
      bucket = JSON.parse(bucketJson);
    }
  }

  // Initialize or reset bucket
  if (!bucket || now >= bucket.resetAt) {
    bucket = {
      tokens: burstLimit,
      lastRefill: now,
      resetAt: now + windowMs,
    };
  } else {
    // Refill tokens based on time elapsed
    const elapsedMs = now - bucket.lastRefill;
    const refillRate = config.requests / config.window; // tokens per second
    const refillAmount = (elapsedMs / 1000) * refillRate;

    bucket.tokens = Math.min(burstLimit, bucket.tokens + refillAmount);
    bucket.lastRefill = now;
  }

  // Try to consume a token
  const allowed = bucket.tokens >= 1;

  if (allowed) {
    bucket.tokens -= 1;
  }

  // Store updated bucket in KV
  if (env.RATE_LIMIT_KV) {
    const ttl = Math.ceil((bucket.resetAt - now) / 1000) + 60; // Add 60s buffer
    await env.RATE_LIMIT_KV.put(key, JSON.stringify(bucket), {
      expirationTtl: ttl,
    });
  }

  return {
    allowed,
    remaining: Math.floor(bucket.tokens),
    resetAt: bucket.resetAt,
  };
}

// ========================================
// COST-BASED RATE LIMITING
// ========================================

/**
 * Cost-based rate limiting for expensive operations
 * Different endpoints consume different amounts of "compute credits"
 */
export const ENDPOINT_COSTS: Record<string, number> = {
  'GET:/api/brands': 1,
  'POST:/api/brands': 5,
  'POST:/api/jobs/scan-brand/:brand_id': 10,
  'POST:/api/bsr/estimate': 2,
  'POST:/api/bsr/batch': 10,
  'GET:/api/stats': 3,
};

export async function costBasedRateLimitMiddleware(
  c: Context<{ Bindings: Env }>,
  next: () => Promise<void>
) {
  const auth = c.get('auth');
  const tenantId = auth?.tenant_id || 'anonymous';
  const role = auth?.role || 'anonymous';
  const path = c.req.path;
  const method = c.req.method;

  const endpointKey = `${method}:${path}`;
  const cost = ENDPOINT_COSTS[endpointKey] || 1;

  // Cost-based budget (compute credits per hour)
  const roleBudgets: Record<string, number> = {
    admin: 100000,
    user: 10000,
    readonly: 5000,
    service: 50000,
    anonymous: 1000,
  };

  const budget = roleBudgets[role] || 1000;
  const config: RateLimitConfig = {
    requests: budget,
    window: 3600,
    burst: budget * 2,
  };

  const rateLimitKey = `cost_limit:${tenantId}`;
  const result = await checkRateLimit(c.env, rateLimitKey, {
    ...config,
    requests: Math.floor(config.requests / cost), // Adjust for cost
  });

  c.header('X-Cost-Budget', budget.toString());
  c.header('X-Cost-Remaining', Math.max(0, result.remaining * cost).toString());
  c.header('X-Cost-Reset', result.resetAt.toString());

  if (!result.allowed) {
    const retryAfter = Math.ceil((result.resetAt - Date.now()) / 1000);
    c.header('Retry-After', retryAfter.toString());

    return c.json(
      {
        success: false,
        error: 'Cost budget exceeded',
        cost_budget: budget,
        endpoint_cost: cost,
        retry_after: retryAfter,
      },
      429
    );
  }

  await next();
}

// ========================================
// ADMIN FUNCTIONS
// ========================================

/**
 * Reset rate limit for a tenant (admin only)
 */
export async function resetRateLimit(
  env: Env,
  tenantId: string,
  endpoint?: string
): Promise<void> {
  if (!env.RATE_LIMIT_KV) {
    return;
  }

  if (endpoint) {
    const key = `rate_limit:${tenantId}:${endpoint}`;
    await env.RATE_LIMIT_KV.delete(key);
  } else {
    // Reset all rate limits for tenant
    // Note: KV doesn't support prefix deletion, so we'd need to track keys
    // For now, just delete common patterns
    const patterns = ['global', 'GET:/api/brands', 'POST:/api/brands'];
    await Promise.all(
      patterns.map(pattern =>
        env.RATE_LIMIT_KV!.delete(`rate_limit:${tenantId}:${pattern}`)
      )
    );
  }
}

/**
 * Get rate limit status for a tenant
 */
export async function getRateLimitStatus(
  env: Env,
  tenantId: string,
  endpoint: string
): Promise<TokenBucket | null> {
  if (!env.RATE_LIMIT_KV) {
    return null;
  }

  const key = `rate_limit:${tenantId}:${endpoint}`;
  const bucketJson = await env.RATE_LIMIT_KV.get(key);

  if (!bucketJson) {
    return null;
  }

  return JSON.parse(bucketJson);
}
