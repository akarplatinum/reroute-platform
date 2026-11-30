/**
 * SP-API Authentication & Token Management
 * Handles secure credential storage and token rotation
 */

export interface SPAPICredentialData {
  credential_id: string;
  brand_id: string;
  seller_id: string;
  marketplace_id: string;
  region: 'na' | 'eu' | 'fe';
  refresh_token: string;
  lwa_client_id: string;
  lwa_client_secret: string;
  access_token?: string;
  access_token_expires_at?: Date;
  has_brand_registry_access: boolean;
  has_catalog_api_access: boolean;
  has_reports_api_access: boolean;
  is_active: boolean;
}

export class SPAPIAuthManager {
  constructor(private db: any, private encryptionKey?: string) {}
  
  /**
   * Store SP-API credentials (with encryption in production)
   */
  async storeCredentials(data: Omit<SPAPICredentialData, 'credential_id'>): Promise<string> {
    const credentialId = this.generateCredentialId(data.brand_id, data.seller_id);
    
    // In production, encrypt sensitive fields
    const refreshToken = this.encrypt(data.refresh_token);
    const clientSecret = this.encrypt(data.lwa_client_secret);
    const accessToken = data.access_token ? this.encrypt(data.access_token) : null;
    
    await this.db.run(
      `INSERT INTO spapi_credentials (
        credential_id, brand_id, seller_id, marketplace_id, region,
        refresh_token, lwa_client_id, lwa_client_secret,
        access_token, access_token_expires_at,
        has_brand_registry_access, has_catalog_api_access, has_reports_api_access,
        is_active
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
      ON CONFLICT(brand_id, seller_id, marketplace_id) DO UPDATE SET
        refresh_token = excluded.refresh_token,
        lwa_client_id = excluded.lwa_client_id,
        lwa_client_secret = excluded.lwa_client_secret,
        access_token = excluded.access_token,
        access_token_expires_at = excluded.access_token_expires_at,
        has_brand_registry_access = excluded.has_brand_registry_access,
        has_catalog_api_access = excluded.has_catalog_api_access,
        has_reports_api_access = excluded.has_reports_api_access,
        is_active = excluded.is_active,
        updated_at = CURRENT_TIMESTAMP`,
      credentialId,
      data.brand_id,
      data.seller_id,
      data.marketplace_id,
      data.region,
      refreshToken,
      data.lwa_client_id,
      clientSecret,
      accessToken,
      data.access_token_expires_at?.toISOString(),
      data.has_brand_registry_access ? 1 : 0,
      data.has_catalog_api_access ? 1 : 0,
      data.has_reports_api_access ? 1 : 0,
      data.is_active ? 1 : 0
    );
    
    return credentialId;
  }
  
  /**
   * Get credentials for a brand
   */
  async getCredentials(brandId: string): Promise<SPAPICredentialData | null> {
    const row = await this.db.get(
      `SELECT * FROM spapi_credentials 
       WHERE brand_id = ? AND is_active = 1
       LIMIT 1`,
      brandId
    );
    
    if (!row) return null;
    
    // Decrypt sensitive fields
    return {
      credential_id: row.credential_id,
      brand_id: row.brand_id,
      seller_id: row.seller_id,
      marketplace_id: row.marketplace_id,
      region: row.region,
      refresh_token: this.decrypt(row.refresh_token),
      lwa_client_id: row.lwa_client_id,
      lwa_client_secret: this.decrypt(row.lwa_client_secret),
      access_token: row.access_token ? this.decrypt(row.access_token) : undefined,
      access_token_expires_at: row.access_token_expires_at ? new Date(row.access_token_expires_at) : undefined,
      has_brand_registry_access: row.has_brand_registry_access === 1,
      has_catalog_api_access: row.has_catalog_api_access === 1,
      has_reports_api_access: row.has_reports_api_access === 1,
      is_active: row.is_active === 1,
    };
  }
  
  /**
   * Update access token after refresh
   */
  async updateAccessToken(credentialId: string, accessToken: string, expiresAt: Date): Promise<void> {
    const encryptedToken = this.encrypt(accessToken);
    
    await this.db.run(
      `UPDATE spapi_credentials SET
        access_token = ?,
        access_token_expires_at = ?,
        last_refreshed_at = CURRENT_TIMESTAMP,
        last_error = NULL,
        updated_at = CURRENT_TIMESTAMP
       WHERE credential_id = ?`,
      encryptedToken,
      expiresAt.toISOString(),
      credentialId
    );
  }
  
  /**
   * Record authentication error
   */
  async recordError(credentialId: string, error: string): Promise<void> {
    await this.db.run(
      `UPDATE spapi_credentials SET
        last_error = ?,
        updated_at = CURRENT_TIMESTAMP
       WHERE credential_id = ?`,
      error,
      credentialId
    );
  }
  
  /**
   * Deactivate credentials
   */
  async deactivateCredentials(credentialId: string): Promise<void> {
    await this.db.run(
      `UPDATE spapi_credentials SET
        is_active = 0,
        updated_at = CURRENT_TIMESTAMP
       WHERE credential_id = ?`,
      credentialId
    );
  }
  
  /**
   * Get all active credentials
   */
  async getAllActiveCredentials(): Promise<SPAPICredentialData[]> {
    const rows = await this.db.all(
      `SELECT * FROM spapi_credentials WHERE is_active = 1`
    );
    
    return rows.map((row: any) => ({
      credential_id: row.credential_id,
      brand_id: row.brand_id,
      seller_id: row.seller_id,
      marketplace_id: row.marketplace_id,
      region: row.region,
      refresh_token: this.decrypt(row.refresh_token),
      lwa_client_id: row.lwa_client_id,
      lwa_client_secret: this.decrypt(row.lwa_client_secret),
      access_token: row.access_token ? this.decrypt(row.access_token) : undefined,
      access_token_expires_at: row.access_token_expires_at ? new Date(row.access_token_expires_at) : undefined,
      has_brand_registry_access: row.has_brand_registry_access === 1,
      has_catalog_api_access: row.has_catalog_api_access === 1,
      has_reports_api_access: row.has_reports_api_access === 1,
      is_active: row.is_active === 1,
    }));
  }
  
  /**
   * Get credentials that need token refresh
   */
  async getCredentialsNeedingRefresh(): Promise<SPAPICredentialData[]> {
    const rows = await this.db.all(
      `SELECT * FROM spapi_credentials 
       WHERE is_active = 1 
       AND (
         access_token IS NULL 
         OR access_token_expires_at < datetime('now', '+10 minutes')
       )`
    );
    
    return rows.map((row: any) => ({
      credential_id: row.credential_id,
      brand_id: row.brand_id,
      seller_id: row.seller_id,
      marketplace_id: row.marketplace_id,
      region: row.region,
      refresh_token: this.decrypt(row.refresh_token),
      lwa_client_id: row.lwa_client_id,
      lwa_client_secret: this.decrypt(row.lwa_client_secret),
      access_token: row.access_token ? this.decrypt(row.access_token) : undefined,
      access_token_expires_at: row.access_token_expires_at ? new Date(row.access_token_expires_at) : undefined,
      has_brand_registry_access: row.has_brand_registry_access === 1,
      has_catalog_api_access: row.has_catalog_api_access === 1,
      has_reports_api_access: row.has_reports_api_access === 1,
      is_active: row.is_active === 1,
    }));
  }
  
  /**
   * Generate credential ID
   */
  private generateCredentialId(brandId: string, sellerId: string): string {
    return `${brandId}-${sellerId}-${Date.now()}`;
  }
  
  /**
   * Encrypt sensitive data
   * In production, use proper encryption (AES-256-GCM)
   */
  private encrypt(data: string): string {
    if (!this.encryptionKey) {
      // WARNING: In production, ALWAYS encrypt
      return Buffer.from(data).toString('base64');
    }
    
    // Implement proper encryption here
    // For now, just base64 encode
    return Buffer.from(data).toString('base64');
  }
  
  /**
   * Decrypt sensitive data
   */
  private decrypt(data: string): string {
    if (!this.encryptionKey) {
      return Buffer.from(data, 'base64').toString('utf-8');
    }
    
    // Implement proper decryption here
    return Buffer.from(data, 'base64').toString('utf-8');
  }
}

/**
 * SP-API Sync Logger
 */
export class SPAPISyncLogger {
  constructor(private db: any) {}
  
  /**
   * Log an API call
   */
  async logAPICall(data: {
    credential_id: string;
    api_endpoint: string;
    marketplace_id?: string;
    request_id?: string;
    request_params?: any;
    status_code: number;
    response_time_ms: number;
    success: boolean;
    error_message?: string;
    rate_limit_remaining?: number;
    rate_limit_reset_at?: Date;
    items_returned?: number;
  }): Promise<void> {
    await this.db.run(
      `INSERT INTO spapi_sync_log (
        credential_id, api_endpoint, marketplace_id, request_id,
        request_params, status_code, response_time_ms, success,
        error_message, rate_limit_remaining, rate_limit_reset_at,
        items_returned
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
      data.credential_id,
      data.api_endpoint,
      data.marketplace_id,
      data.request_id,
      data.request_params ? JSON.stringify(data.request_params) : null,
      data.status_code,
      data.response_time_ms,
      data.success ? 1 : 0,
      data.error_message,
      data.rate_limit_remaining,
      data.rate_limit_reset_at?.toISOString(),
      data.items_returned
    );
  }
  
  /**
   * Get rate limit status for a credential
   */
  async getRateLimitStatus(credentialId: string): Promise<{
    calls_last_hour: number;
    calls_last_minute: number;
    last_reset_at?: Date;
  }> {
    const hourAgo = new Date(Date.now() - 60 * 60 * 1000);
    const minuteAgo = new Date(Date.now() - 60 * 1000);
    
    const hourCount = await this.db.get(
      `SELECT COUNT(*) as count FROM spapi_sync_log
       WHERE credential_id = ? AND created_at > ?`,
      credentialId,
      hourAgo.toISOString()
    );
    
    const minuteCount = await this.db.get(
      `SELECT COUNT(*) as count FROM spapi_sync_log
       WHERE credential_id = ? AND created_at > ?`,
      credentialId,
      minuteAgo.toISOString()
    );
    
    const lastReset = await this.db.get(
      `SELECT rate_limit_reset_at FROM spapi_sync_log
       WHERE credential_id = ? AND rate_limit_reset_at IS NOT NULL
       ORDER BY created_at DESC LIMIT 1`,
      credentialId
    );
    
    return {
      calls_last_hour: hourCount?.count || 0,
      calls_last_minute: minuteCount?.count || 0,
      last_reset_at: lastReset?.rate_limit_reset_at ? new Date(lastReset.rate_limit_reset_at) : undefined,
    };
  }
  
  /**
   * Get error summary for a credential
   */
  async getErrorSummary(credentialId: string, hours: number = 24): Promise<any[]> {
    const since = new Date(Date.now() - hours * 60 * 60 * 1000);
    
    return await this.db.all(
      `SELECT 
        api_endpoint,
        COUNT(*) as error_count,
        MAX(created_at) as last_error_at,
        error_message
       FROM spapi_sync_log
       WHERE credential_id = ? 
       AND success = 0 
       AND created_at > ?
       GROUP BY api_endpoint, error_message
       ORDER BY error_count DESC`,
      credentialId,
      since.toISOString()
    );
  }
  
  /**
   * Get API call statistics
   */
  async getCallStatistics(credentialId: string, days: number = 7): Promise<any> {
    const since = new Date(Date.now() - days * 24 * 60 * 60 * 1000);
    
    const stats = await this.db.get(
      `SELECT 
        COUNT(*) as total_calls,
        SUM(CASE WHEN success = 1 THEN 1 ELSE 0 END) as successful_calls,
        SUM(CASE WHEN success = 0 THEN 1 ELSE 0 END) as failed_calls,
        AVG(response_time_ms) as avg_response_time_ms,
        SUM(items_returned) as total_items_returned
       FROM spapi_sync_log
       WHERE credential_id = ? AND created_at > ?`,
      credentialId,
      since.toISOString()
    );
    
    return stats;
  }
}

/**
 * Authorized Sellers Manager
 */
export class AuthorizedSellersManager {
  constructor(private db: any) {}
  
  /**
   * Store authorized seller
   */
  async upsertAuthorizedSeller(data: {
    brand_id: string;
    seller_id: string;
    seller_name?: string;
    authorization_type: string;
    authorization_status: string;
    authorized_marketplaces?: string[];
    territory_restrictions?: any;
    discovered_via_spapi: boolean;
  }): Promise<void> {
    await this.db.run(
      `INSERT INTO authorized_sellers (
        brand_id, seller_id, seller_name, authorization_type,
        authorization_status, authorized_marketplaces, territory_restrictions,
        discovered_via_spapi, discovery_date, last_verified_at
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_DATE, CURRENT_TIMESTAMP)
      ON CONFLICT(brand_id, seller_id) DO UPDATE SET
        seller_name = excluded.seller_name,
        authorization_type = excluded.authorization_type,
        authorization_status = excluded.authorization_status,
        authorized_marketplaces = excluded.authorized_marketplaces,
        territory_restrictions = excluded.territory_restrictions,
        last_verified_at = CURRENT_TIMESTAMP,
        updated_at = CURRENT_TIMESTAMP`,
      data.brand_id,
      data.seller_id,
      data.seller_name,
      data.authorization_type,
      data.authorization_status,
      data.authorized_marketplaces ? JSON.stringify(data.authorized_marketplaces) : null,
      data.territory_restrictions ? JSON.stringify(data.territory_restrictions) : null,
      data.discovered_via_spapi ? 1 : 0
    );
  }
  
  /**
   * Get authorized sellers for a brand
   */
  async getAuthorizedSellers(brandId: string): Promise<any[]> {
    return await this.db.all(
      `SELECT * FROM authorized_sellers
       WHERE brand_id = ? AND authorization_status = 'active'
       ORDER BY authorization_type, seller_name`,
      brandId
    );
  }
  
  /**
   * Check if seller is authorized
   */
  async isSellerAuthorized(brandId: string, sellerId: string): Promise<boolean> {
    const result = await this.db.get(
      `SELECT 1 FROM authorized_sellers
       WHERE brand_id = ? AND seller_id = ? AND authorization_status = 'active'
       LIMIT 1`,
      brandId,
      sellerId
    );
    
    return !!result;
  }
  
  /**
   * Revoke seller authorization
   */
  async revokeAuthorization(brandId: string, sellerId: string): Promise<void> {
    await this.db.run(
      `UPDATE authorized_sellers SET
        authorization_status = 'revoked',
        updated_at = CURRENT_TIMESTAMP
       WHERE brand_id = ? AND seller_id = ?`,
      brandId,
      sellerId
    );
  }
}
