/**
 * Cerebro OS Tenant Isolation
 * 
 * Row-level security (RLS) enforcement for multi-tenancy.
 * Ensures Brand A cannot access Brand B's data at the database layer.
 * 
 * Features:
 * - Automatic tenant_id injection in queries
 * - Query wrapper with built-in RLS
 * - Tenant-scoped database helpers
 * - Audit logging for data access
 */

import type { Env } from './types';
import type { AuthContext } from './auth';

// ========================================
// TENANT-SCOPED DATABASE WRAPPER
// ========================================

/**
 * Tenant-scoped database query builder
 * Automatically adds tenant_id to all queries
 */
export class TenantDB {
  constructor(
    private env: Env,
    private tenantId: string,
    private userId: string
  ) {}

  /**
   * Execute SELECT query with automatic tenant isolation
   */
  async select<T = any>(
    table: string,
    columns: string = '*',
    where: Record<string, any> = {},
    options: {
      orderBy?: string;
      limit?: number;
      offset?: number;
    } = {}
  ): Promise<T[]> {
    // Build WHERE clause with tenant_id
    const conditions = [`tenant_id = ?`];
    const bindings: any[] = [this.tenantId];

    for (const [key, value] of Object.entries(where)) {
      conditions.push(`${key} = ?`);
      bindings.push(value);
    }

    // Build query
    let query = `SELECT ${columns} FROM ${table} WHERE ${conditions.join(' AND ')}`;

    if (options.orderBy) {
      query += ` ORDER BY ${options.orderBy}`;
    }

    if (options.limit) {
      query += ` LIMIT ${options.limit}`;
    }

    if (options.offset) {
      query += ` OFFSET ${options.offset}`;
    }

    const { results } = await this.env.DB.prepare(query).bind(...bindings).all();

    // Audit log
    await this.auditLog('SELECT', table, null, { where, options });

    return results as T[];
  }

  /**
   * Execute INSERT with automatic tenant_id injection
   */
  async insert(
    table: string,
    data: Record<string, any>
  ): Promise<{ success: boolean; id?: string | number }> {
    // Inject tenant_id
    const insertData = { ...data, tenant_id: this.tenantId };

    // Build query
    const columns = Object.keys(insertData);
    const placeholders = columns.map(() => '?').join(', ');
    const values = columns.map(col => insertData[col]);

    const query = `INSERT INTO ${table} (${columns.join(', ')}) VALUES (${placeholders})`;

    const result = await this.env.DB.prepare(query).bind(...values).run();

    // Audit log
    await this.auditLog('INSERT', table, null, { data: insertData });

    return {
      success: result.success,
      id: result.meta.last_row_id,
    };
  }

  /**
   * Execute UPDATE with tenant isolation
   */
  async update(
    table: string,
    id: string | number,
    idColumn: string,
    data: Record<string, any>
  ): Promise<{ success: boolean; changes: number }> {
    // Build SET clause
    const setClauses = Object.keys(data).map(key => `${key} = ?`);
    const values = Object.values(data);

    // Add WHERE conditions
    values.push(id, this.tenantId);

    const query = `UPDATE ${table} SET ${setClauses.join(', ')} WHERE ${idColumn} = ? AND tenant_id = ?`;

    const result = await this.env.DB.prepare(query).bind(...values).run();

    // Audit log
    await this.auditLog('UPDATE', table, id, { data });

    return {
      success: result.success,
      changes: result.meta.changes ?? 0,
    };
  }

  /**
   * Execute DELETE with tenant isolation
   */
  async delete(
    table: string,
    id: string | number,
    idColumn: string
  ): Promise<{ success: boolean; changes: number }> {
    const query = `DELETE FROM ${table} WHERE ${idColumn} = ? AND tenant_id = ?`;

    const result = await this.env.DB.prepare(query).bind(id, this.tenantId).run();

    // Audit log
    await this.auditLog('DELETE', table, id, {});

    return {
      success: result.success,
      changes: result.meta.changes ?? 0,
    };
  }

  /**
   * Execute raw SQL query with explicit tenant check
   * USE WITH CAUTION - does not automatically inject tenant_id
   */
  async raw<T = any>(query: string, bindings: any[] = []): Promise<T[]> {
    // Verify query contains tenant_id check
    if (!query.toLowerCase().includes('tenant_id')) {
      console.warn('[TenantDB] Raw query without tenant_id check:', query);
      throw new Error('Raw queries must include tenant_id filtering');
    }

    const { results } = await this.env.DB.prepare(query).bind(...bindings).all();

    // Audit log
    await this.auditLog('RAW', 'raw_query', null, { query, bindings });

    return results as T[];
  }

  /**
   * Check if record exists and belongs to tenant
   */
  async exists(
    table: string,
    id: string | number,
    idColumn: string
  ): Promise<boolean> {
    const result = await this.env.DB.prepare(
      `SELECT 1 FROM ${table} WHERE ${idColumn} = ? AND tenant_id = ? LIMIT 1`
    )
      .bind(id, this.tenantId)
      .first();

    return result !== null;
  }

  /**
   * Count records for tenant
   */
  async count(table: string, where: Record<string, any> = {}): Promise<number> {
    const conditions = [`tenant_id = ?`];
    const bindings: any[] = [this.tenantId];

    for (const [key, value] of Object.entries(where)) {
      conditions.push(`${key} = ?`);
      bindings.push(value);
    }

    const query = `SELECT COUNT(*) as count FROM ${table} WHERE ${conditions.join(' AND ')}`;

    const result = await this.env.DB.prepare(query).bind(...bindings).first<{ count: number }>();

    return result?.count ?? 0;
  }

  /**
   * Audit log for data access
   */
  private async auditLog(
    action: string,
    table: string,
    recordId: string | number | null,
    details: any
  ): Promise<void> {
    // Only log in production or if audit logging is enabled
    if (this.env.ENVIRONMENT !== 'production' && !this.env.AUDIT_LOGGING_ENABLED) {
      return;
    }

    try {
      await this.env.DB.prepare(
        `INSERT INTO audit_log (
          tenant_id, user_id, action, table_name, record_id, 
          details, ip_address, user_agent
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)`
      )
        .bind(
          this.tenantId,
          this.userId,
          action,
          table,
          recordId?.toString() || null,
          JSON.stringify(details),
          null, // IP address (would be passed from middleware)
          null // User agent (would be passed from middleware)
        )
        .run();
    } catch (error) {
      console.error('[TenantDB] Audit log failed:', error);
      // Don't fail the actual operation if audit log fails
    }
  }
}

// ========================================
// HELPER FUNCTIONS
// ========================================

/**
 * Create tenant-scoped DB instance from auth context
 */
export function getTenantDB(env: Env, auth: AuthContext): TenantDB {
  return new TenantDB(env, auth.tenant_id, auth.user_id);
}

/**
 * Verify tenant owns a resource before allowing access
 */
export async function verifyTenantOwnership(
  env: Env,
  tenantId: string,
  table: string,
  id: string | number,
  idColumn: string
): Promise<boolean> {
  const result = await env.DB.prepare(
    `SELECT 1 FROM ${table} WHERE ${idColumn} = ? AND tenant_id = ? LIMIT 1`
  )
    .bind(id, tenantId)
    .first();

  return result !== null;
}

/**
 * Get all tenants (admin only)
 */
export async function listTenants(env: Env): Promise<
  Array<{
    tenant_id: string;
    tenant_name: string;
    created_at: string;
    is_active: number;
  }>
> {
  const { results } = await env.DB.prepare(
    'SELECT tenant_id, tenant_name, created_at, is_active FROM tenants ORDER BY created_at DESC'
  ).all();

  return results as any[];
}

/**
 * Create new tenant
 */
export async function createTenant(
  env: Env,
  tenantName: string,
  adminEmail: string
): Promise<string> {
  const tenantId = `tenant-${Date.now()}-${Math.random().toString(36).substring(7)}`;

  await env.DB.prepare(
    `INSERT INTO tenants (tenant_id, tenant_name, admin_email, is_active)
     VALUES (?, ?, ?, 1)`
  )
    .bind(tenantId, tenantName, adminEmail)
    .run();

  return tenantId;
}

/**
 * Deactivate tenant (soft delete)
 */
export async function deactivateTenant(env: Env, tenantId: string): Promise<boolean> {
  const result = await env.DB.prepare('UPDATE tenants SET is_active = 0 WHERE tenant_id = ?')
    .bind(tenantId)
    .run();

  return result.success && (result.meta.changes ?? 0) > 0;
}

// ========================================
// TENANT RESOURCE QUOTAS
// ========================================

export interface TenantQuotas {
  max_brands: number;
  max_asins: number;
  max_api_keys: number;
  max_concurrent_jobs: number;
}

export const DEFAULT_QUOTAS: Record<string, TenantQuotas> = {
  free: {
    max_brands: 10,
    max_asins: 1000,
    max_api_keys: 2,
    max_concurrent_jobs: 2,
  },
  starter: {
    max_brands: 50,
    max_asins: 10000,
    max_api_keys: 5,
    max_concurrent_jobs: 5,
  },
  professional: {
    max_brands: 500,
    max_asins: 100000,
    max_api_keys: 20,
    max_concurrent_jobs: 20,
  },
  enterprise: {
    max_brands: -1, // unlimited
    max_asins: -1,
    max_api_keys: -1,
    max_concurrent_jobs: 50,
  },
};

/**
 * Check if tenant is within quota limits
 */
export async function checkQuota(
  env: Env,
  tenantId: string,
  resource: keyof TenantQuotas
): Promise<{ allowed: boolean; current: number; limit: number }> {
  // Get tenant's plan
  const tenant = await env.DB.prepare('SELECT plan FROM tenants WHERE tenant_id = ?')
    .bind(tenantId)
    .first<{ plan: string }>();

  if (!tenant) {
    return { allowed: false, current: 0, limit: 0 };
  }

  const quotas = DEFAULT_QUOTAS[tenant.plan] || DEFAULT_QUOTAS.free;
  const limit = quotas[resource];

  // If limit is -1, it's unlimited
  if (limit === -1) {
    return { allowed: true, current: 0, limit: -1 };
  }

  // Get current usage
  let current = 0;

  switch (resource) {
    case 'max_brands':
      const brandCount = await env.DB.prepare(
        'SELECT COUNT(*) as count FROM brands WHERE tenant_id = ?'
      )
        .bind(tenantId)
        .first<{ count: number }>();
      current = brandCount?.count ?? 0;
      break;

    case 'max_asins':
      const asinCount = await env.DB.prepare(
        'SELECT COUNT(*) as count FROM asins WHERE tenant_id = ?'
      )
        .bind(tenantId)
        .first<{ count: number }>();
      current = asinCount?.count ?? 0;
      break;

    case 'max_api_keys':
      const keyCount = await env.DB.prepare(
        'SELECT COUNT(*) as count FROM api_keys WHERE tenant_id = ? AND is_active = 1'
      )
        .bind(tenantId)
        .first<{ count: number }>();
      current = keyCount?.count ?? 0;
      break;

    case 'max_concurrent_jobs':
      const jobCount = await env.DB.prepare(
        "SELECT COUNT(*) as count FROM discovery_jobs WHERE tenant_id = ? AND status = 'running'"
      )
        .bind(tenantId)
        .first<{ count: number }>();
      current = jobCount?.count ?? 0;
      break;
  }

  return {
    allowed: current < limit,
    current,
    limit,
  };
}
