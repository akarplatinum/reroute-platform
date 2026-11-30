/**
 * Amazon SP-API Client for Cloudflare Workers
 * Handles authentication and API calls to Amazon Selling Partner API
 */

import { createHmac } from 'crypto';

export interface SPAPIConfig {
  credentials: SPAPICredentials;
  region: 'na' | 'eu' | 'fe'; // North America, Europe, Far East
  marketplace_id: string;
}

export interface SPAPICredentials {
  refresh_token: string;
  lwa_client_id: string;
  lwa_client_secret: string;
  access_token?: string;
  access_token_expires_at?: Date;
}

export interface SPAPICatalogItem {
  asin: string;
  attributes: {
    item_name?: Array<{ value: string }>;
    brand?: Array<{ value: string }>;
    manufacturer?: Array<{ value: string }>;
    model_number?: Array<{ value: string }>;
    external_product_id?: Array<{
      external_product_id_type: string;
      value: string;
    }>;
    product_description?: Array<{ value: string }>;
    bullet_point?: Array<{ value: string }>;
    item_dimensions?: Array<{
      length?: { value: number; unit: string };
      width?: { value: number; unit: string };
      height?: { value: number; unit: string };
      weight?: { value: number; unit: string };
    }>;
    package_dimensions?: Array<{
      length?: { value: number; unit: string };
      width?: { value: number; unit: string };
      height?: { value: number; unit: string };
      weight?: { value: number; unit: string };
    }>;
  };
  images?: Array<{
    variant: string;
    link: string;
    height: number;
    width: number;
  }>;
  productTypes?: Array<{
    productType: string;
  }>;
}

export class SPAPIClient {
  private config: SPAPIConfig;
  private endpoint: string;
  
  // SP-API endpoints by region
  private static ENDPOINTS = {
    na: 'https://sellingpartnerapi-na.amazon.com',
    eu: 'https://sellingpartnerapi-eu.amazon.com',
    fe: 'https://sellingpartnerapi-fe.amazon.com',
  };
  
  // LWA (Login with Amazon) token endpoint
  private static LWA_ENDPOINT = 'https://api.amazon.com/auth/o2/token';
  
  constructor(config: SPAPIConfig) {
    this.config = config;
    this.endpoint = SPAPIClient.ENDPOINTS[config.region];
  }
  
  /**
   * Get access token (refresh if needed)
   */
  async getAccessToken(): Promise<string> {
    // Check if current token is still valid
    if (this.config.credentials.access_token && this.config.credentials.access_token_expires_at) {
      const now = new Date();
      const expiresAt = new Date(this.config.credentials.access_token_expires_at);
      
      // Token valid for at least 5 more minutes
      if (expiresAt.getTime() - now.getTime() > 5 * 60 * 1000) {
        return this.config.credentials.access_token;
      }
    }
    
    // Refresh token
    return await this.refreshAccessToken();
  }
  
  /**
   * Refresh access token using refresh token
   */
  private async refreshAccessToken(): Promise<string> {
    const params = new URLSearchParams({
      grant_type: 'refresh_token',
      refresh_token: this.config.credentials.refresh_token,
      client_id: this.config.credentials.lwa_client_id,
      client_secret: this.config.credentials.lwa_client_secret,
    });
    
    const response = await fetch(SPAPIClient.LWA_ENDPOINT, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
      body: params.toString(),
    });
    
    if (!response.ok) {
      const error = await response.text();
      throw new Error(`Failed to refresh access token: ${error}`);
    }
    
    const data = await response.json() as {
      access_token: string;
      expires_in: number;
    };
    
    // Update credentials
    this.config.credentials.access_token = data.access_token;
    this.config.credentials.access_token_expires_at = new Date(
      Date.now() + data.expires_in * 1000
    );
    
    return data.access_token;
  }
  
  /**
   * Get catalog item by ASIN
   */
  async getCatalogItem(asin: string): Promise<SPAPICatalogItem> {
    const accessToken = await this.getAccessToken();
    
    const url = `${this.endpoint}/catalog/2022-04-01/items/${asin}`;
    const params = new URLSearchParams({
      marketplaceIds: this.config.marketplace_id,
      includedData: 'attributes,images,productTypes,dimensions',
    });
    
    const response = await fetch(`${url}?${params}`, {
      method: 'GET',
      headers: {
        'x-amz-access-token': accessToken,
        'Content-Type': 'application/json',
      },
    });
    
    if (!response.ok) {
      const error = await response.text();
      throw new Error(`SP-API error: ${response.status} ${error}`);
    }
    
    const data = await response.json();
    return data;
  }
  
  /**
   * Search catalog items
   */
  async searchCatalogItems(query: {
    keywords?: string;
    brandNames?: string[];
    identifiers?: string[];
    pageSize?: number;
    pageToken?: string;
  }): Promise<{
    items: SPAPICatalogItem[];
    nextToken?: string;
  }> {
    const accessToken = await this.getAccessToken();
    
    const params = new URLSearchParams({
      marketplaceIds: this.config.marketplace_id,
      includedData: 'attributes,images',
      pageSize: (query.pageSize || 20).toString(),
    });
    
    if (query.keywords) params.append('keywords', query.keywords);
    if (query.brandNames) params.append('brandNames', query.brandNames.join(','));
    if (query.identifiers) params.append('identifiers', query.identifiers.join(','));
    if (query.pageToken) params.append('pageToken', query.pageToken);
    
    const url = `${this.endpoint}/catalog/2022-04-01/items`;
    const response = await fetch(`${url}?${params}`, {
      method: 'GET',
      headers: {
        'x-amz-access-token': accessToken,
        'Content-Type': 'application/json',
      },
    });
    
    if (!response.ok) {
      const error = await response.text();
      throw new Error(`SP-API error: ${response.status} ${error}`);
    }
    
    const data = await response.json();
    return {
      items: data.items || [],
      nextToken: data.pagination?.nextToken,
    };
  }
  
  /**
   * Get authorized sellers for a brand (Brand Registry API)
   * Note: Requires Brand Registry access
   */
  async getBrandAuthorizedSellers(brandName: string): Promise<any[]> {
    // This is a placeholder - actual Brand Registry API endpoints may differ
    // The Brand Registry features are accessed through reports or specific endpoints
    
    const accessToken = await this.getAccessToken();
    
    // This would use the actual Brand Registry endpoint
    // For now, return empty array
    return [];
  }
  
  /**
   * Get competitive pricing for ASINs
   */
  async getCompetitivePricing(asins: string[]): Promise<any> {
    const accessToken = await this.getAccessToken();
    
    const url = `${this.endpoint}/products/pricing/v0/competitivePrice`;
    const params = new URLSearchParams({
      MarketplaceId: this.config.marketplace_id,
      Asins: asins.join(','),
      ItemType: 'Asin',
    });
    
    const response = await fetch(`${url}?${params}`, {
      method: 'GET',
      headers: {
        'x-amz-access-token': accessToken,
        'Content-Type': 'application/json',
      },
    });
    
    if (!response.ok) {
      const error = await response.text();
      throw new Error(`SP-API error: ${response.status} ${error}`);
    }
    
    return await response.json();
  }
  
  /**
   * Get offers for an ASIN
   */
  async getItemOffers(asin: string): Promise<any> {
    const accessToken = await this.getAccessToken();
    
    const url = `${this.endpoint}/products/pricing/v0/items/${asin}/offers`;
    const params = new URLSearchParams({
      MarketplaceId: this.config.marketplace_id,
      ItemCondition: 'New',
    });
    
    const response = await fetch(`${url}?${params}`, {
      method: 'GET',
      headers: {
        'x-amz-access-token': accessToken,
        'Content-Type': 'application/json',
      },
    });
    
    if (!response.ok) {
      const error = await response.text();
      throw new Error(`SP-API error: ${response.status} ${error}`);
    }
    
    return await response.json();
  }
  
  /**
   * Create a report (for bulk data extraction)
   */
  async createReport(reportType: string, options?: any): Promise<string> {
    const accessToken = await this.getAccessToken();
    
    const url = `${this.endpoint}/reports/2021-06-30/reports`;
    const body = {
      reportType,
      marketplaceIds: [this.config.marketplace_id],
      ...options,
    };
    
    const response = await fetch(url, {
      method: 'POST',
      headers: {
        'x-amz-access-token': accessToken,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(body),
    });
    
    if (!response.ok) {
      const error = await response.text();
      throw new Error(`SP-API error: ${response.status} ${error}`);
    }
    
    const data = await response.json();
    return data.reportId;
  }
  
  /**
   * Get report status
   */
  async getReport(reportId: string): Promise<any> {
    const accessToken = await this.getAccessToken();
    
    const url = `${this.endpoint}/reports/2021-06-30/reports/${reportId}`;
    const response = await fetch(url, {
      method: 'GET',
      headers: {
        'x-amz-access-token': accessToken,
        'Content-Type': 'application/json',
      },
    });
    
    if (!response.ok) {
      const error = await response.text();
      throw new Error(`SP-API error: ${response.status} ${error}`);
    }
    
    return await response.json();
  }
  
  /**
   * Get report document
   */
  async getReportDocument(reportDocumentId: string): Promise<string> {
    const accessToken = await this.getAccessToken();
    
    const url = `${this.endpoint}/reports/2021-06-30/documents/${reportDocumentId}`;
    const response = await fetch(url, {
      method: 'GET',
      headers: {
        'x-amz-access-token': accessToken,
        'Content-Type': 'application/json',
      },
    });
    
    if (!response.ok) {
      const error = await response.text();
      throw new Error(`SP-API error: ${response.status} ${error}`);
    }
    
    const data = await response.json();
    
    // Download the actual report content
    const contentResponse = await fetch(data.url);
    return await contentResponse.text();
  }
}

/**
 * SP-API data parser
 */
export class SPAPIDataParser {
  /**
   * Parse catalog item into our product format
   */
  static parseCatalogItem(item: SPAPICatalogItem): {
    title?: string;
    brand?: string;
    manufacturer?: string;
    model_number?: string;
    upc?: string;
    ean?: string;
    isbn?: string;
    description?: string;
    features?: string[];
    dimensions?: any;
    images?: string[];
  } {
    const attrs = item.attributes;
    
    // Extract UPC/EAN/ISBN
    let upc: string | undefined;
    let ean: string | undefined;
    let isbn: string | undefined;
    
    if (attrs.external_product_id) {
      for (const id of attrs.external_product_id) {
        if (id.external_product_id_type === 'UPC') upc = id.value;
        else if (id.external_product_id_type === 'EAN') ean = id.value;
        else if (id.external_product_id_type === 'ISBN') isbn = id.value;
      }
    }
    
    // Extract dimensions
    const itemDims = attrs.item_dimensions?.[0];
    const pkgDims = attrs.package_dimensions?.[0];
    
    return {
      title: attrs.item_name?.[0]?.value,
      brand: attrs.brand?.[0]?.value,
      manufacturer: attrs.manufacturer?.[0]?.value,
      model_number: attrs.model_number?.[0]?.value,
      upc,
      ean,
      isbn,
      description: attrs.product_description?.[0]?.value,
      features: attrs.bullet_point?.map(bp => bp.value),
      dimensions: {
        item: itemDims ? {
          length_cm: this.convertToMetric(itemDims.length),
          width_cm: this.convertToMetric(itemDims.width),
          height_cm: this.convertToMetric(itemDims.height),
          weight_grams: this.convertWeightToGrams(itemDims.weight),
        } : null,
        package: pkgDims ? {
          length_cm: this.convertToMetric(pkgDims.length),
          width_cm: this.convertToMetric(pkgDims.width),
          height_cm: this.convertToMetric(pkgDims.height),
          weight_grams: this.convertWeightToGrams(pkgDims.weight),
        } : null,
      },
      images: item.images?.map(img => img.link),
    };
  }
  
  private static convertToMetric(dimension?: { value: number; unit: string }): number | undefined {
    if (!dimension) return undefined;
    
    if (dimension.unit === 'centimeters') return dimension.value;
    if (dimension.unit === 'inches') return dimension.value * 2.54;
    if (dimension.unit === 'feet') return dimension.value * 30.48;
    
    return dimension.value;
  }
  
  private static convertWeightToGrams(weight?: { value: number; unit: string }): number | undefined {
    if (!weight) return undefined;
    
    if (weight.unit === 'grams') return weight.value;
    if (weight.unit === 'kilograms') return weight.value * 1000;
    if (weight.unit === 'pounds') return weight.value * 453.592;
    if (weight.unit === 'ounces') return weight.value * 28.3495;
    
    return weight.value;
  }
}

/**
 * Rate limiter for SP-API calls
 */
export class SPAPIRateLimiter {
  private lastCallTime: number = 0;
  private callsInWindow: number = 0;
  private windowStart: number = 0;
  
  constructor(
    private maxCallsPerSecond: number = 2,
    private burstCapacity: number = 10
  ) {}
  
  async waitForSlot(): Promise<void> {
    const now = Date.now();
    
    // Reset window if 1 second has passed
    if (now - this.windowStart > 1000) {
      this.callsInWindow = 0;
      this.windowStart = now;
    }
    
    // Check burst capacity
    if (this.callsInWindow >= this.burstCapacity) {
      const waitTime = 1000 - (now - this.windowStart);
      await new Promise(resolve => setTimeout(resolve, waitTime));
      this.callsInWindow = 0;
      this.windowStart = Date.now();
    }
    
    // Enforce rate limit
    const timeSinceLastCall = now - this.lastCallTime;
    const minInterval = 1000 / this.maxCallsPerSecond;
    
    if (timeSinceLastCall < minInterval) {
      await new Promise(resolve => setTimeout(resolve, minInterval - timeSinceLastCall));
    }
    
    this.lastCallTime = Date.now();
    this.callsInWindow++;
  }
}
