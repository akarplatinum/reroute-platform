/**
 * Brand Hierarchy System Integration
 * Main entry point that orchestrates all components
 */

import { ParentCompanyDiscovery, ParentCompanyRepository } from './brand-hierarchy';
import { ProductMatcher, CrossMarketplaceDiscovery } from './product-matcher';
import { TitleMonitor, TitleMonitoringService } from './title-monitor';
import { SPAPIClient, SPAPIDataParser } from './spapi-client';
import { SPAPIAuthManager, SPAPISyncLogger, AuthorizedSellersManager } from './spapi-auth';

export interface BrandHierarchySystemConfig {
  db: any;
  spapiEncryptionKey?: string;
  enableScheduledJobs?: boolean;
}

export class BrandHierarchySystem {
  // Core components
  private parentDiscovery: ParentCompanyDiscovery;
  private parentRepo: ParentCompanyRepository;
  private productMatcher: ProductMatcher;
  private crossMarketplace: CrossMarketplaceDiscovery;
  private titleMonitor: TitleMonitor;
  private titleService: TitleMonitoringService;
  
  // SP-API components
  private spapiAuthManager: SPAPIAuthManager;
  private spapiSyncLogger: SPAPISyncLogger;
  private authSellersManager: AuthorizedSellersManager;
  
  constructor(private config: BrandHierarchySystemConfig) {
    // Initialize components
    this.parentDiscovery = new ParentCompanyDiscovery();
    this.parentRepo = new ParentCompanyRepository(config.db);
    this.productMatcher = new ProductMatcher(config.db);
    this.crossMarketplace = new CrossMarketplaceDiscovery(this.productMatcher);
    this.titleMonitor = new TitleMonitor(config.db);
    this.titleService = new TitleMonitoringService(this.titleMonitor, config.db);
    
    this.spapiAuthManager = new SPAPIAuthManager(config.db, config.spapiEncryptionKey);
    this.spapiSyncLogger = new SPAPISyncLogger(config.db);
    this.authSellersManager = new AuthorizedSellersManager(config.db);
  }
  
  /**
   * Complete brand onboarding workflow
   */
  async onboardBrand(brandId: string, brandName: string): Promise<{
    parent_company?: any;
    products_discovered: number;
    listings_created: number;
    spapi_enabled: boolean;
  }> {
    const results = {
      parent_company: undefined as any,
      products_discovered: 0,
      listings_created: 0,
      spapi_enabled: false,
    };
    
    // Step 1: Discover parent company
    try {
      const parentData = await this.parentDiscovery.discoverParent(brandName);
      
      if (parentData) {
        await this.parentRepo.upsertParentCompany(parentData);
        await this.parentRepo.linkBrandToParent(
          brandId,
          parentData.parent_id,
          100.0,
          parentData.discovery_method.join(','),
          parentData.discovery_confidence,
          parentData.discovery_sources
        );
        
        results.parent_company = parentData;
      }
    } catch (error) {
      console.error('Parent discovery failed:', error);
    }
    
    // Step 2: Check for SP-API credentials
    const credentials = await this.spapiAuthManager.getCredentials(brandId);
    if (credentials) {
      results.spapi_enabled = true;
      
      // Sync authorized sellers
      try {
        await this.syncAuthorizedSellers(brandId, credentials);
      } catch (error) {
        console.error('Authorized sellers sync failed:', error);
      }
    }
    
    // Step 3: Discover products from existing ASINs
    const asins = await this.config.db.all(
      'SELECT asin FROM asins WHERE brand_id = ? LIMIT 100',
      brandId
    );
    
    for (const row of asins) {
      try {
        const productId = await this.productMatcher.findOrCreateProductFromASIN(
          row.asin,
          brandId
        );
        
        if (productId) {
          results.products_discovered++;
        }
      } catch (error) {
        console.error(`Product discovery failed for ${row.asin}:`, error);
      }
    }
    
    return results;
  }
  
  /**
   * Sync product across all marketplaces
   */
  async syncProductAcrossMarketplaces(upc: string): Promise<{
    product_id: string;
    marketplaces_found: string[];
    total_listings: number;
    price_range: { min: number; max: number };
    total_sellers: number;
  }> {
    const match = await this.crossMarketplace.discoverProduct(upc);
    
    return {
      product_id: match.product_id,
      marketplaces_found: [...new Set(match.listings.map(l => l.marketplace))],
      total_listings: match.listings.length,
      price_range: {
        min: Math.min(...match.listings.map(l => l.current_price_cents || Infinity)),
        max: Math.max(...match.listings.map(l => l.current_price_cents || 0)),
      },
      total_sellers: match.seller_analysis.total_marketplace_exposure,
    };
  }
  
  /**
   * Run title manipulation audit
   */
  async auditTitleManipulation(): Promise<{
    listings_checked: number;
    high_manipulation_count: number;
    alerts_created: number;
  }> {
    return await this.titleService.runDailyAudit();
  }
  
  /**
   * Get brand intelligence report
   */
  async getBrandIntelligenceReport(brandId: string): Promise<any> {
    // Get brand hierarchy
    const hierarchy = await this.parentRepo.getBrandHierarchy(brandId);
    
    // Get products
    const products = await this.config.db.all(
      `SELECT p.*, COUNT(DISTINCT ml.marketplace) as marketplace_count
       FROM products p
       LEFT JOIN marketplace_listings ml ON p.product_id = ml.product_id
       WHERE p.brand_id = ?
       GROUP BY p.product_id`,
      brandId
    );
    
    // Get title manipulation stats
    const manipulationStats = await this.config.db.get(
      `SELECT 
        COUNT(*) as total_listings,
        AVG(manipulation_score) as avg_manipulation_score,
        COUNT(CASE WHEN manipulation_score > 0.7 THEN 1 END) as high_manipulation_count
       FROM marketplace_listings ml
       JOIN products p ON ml.product_id = p.product_id
       WHERE p.brand_id = ?`,
      brandId
    );
    
    // Get SP-API status
    const spapiStatus = await this.spapiAuthManager.getCredentials(brandId);
    
    // Get authorized sellers
    const authorizedSellers = await this.authSellersManager.getAuthorizedSellers(brandId);
    
    return {
      brand_id: brandId,
      hierarchy,
      product_summary: {
        total_products: products.length,
        avg_marketplace_coverage: products.reduce((sum: number, p: any) => sum + p.marketplace_count, 0) / products.length || 0,
      },
      title_quality: {
        total_listings: manipulationStats?.total_listings || 0,
        avg_manipulation_score: manipulationStats?.avg_manipulation_score || 0,
        high_manipulation_count: manipulationStats?.high_manipulation_count || 0,
      },
      spapi: {
        enabled: !!spapiStatus,
        has_brand_registry: spapiStatus?.has_brand_registry_access || false,
        authorized_sellers_count: authorizedSellers.length,
      },
      authorized_sellers: authorizedSellers,
    };
  }
  
  /**
   * Sync with SP-API for a brand
   */
  async syncWithSPAPI(brandId: string, asins: string[]): Promise<{
    synced: number;
    failed: number;
    errors: any[];
  }> {
    const credentials = await this.spapiAuthManager.getCredentials(brandId);
    
    if (!credentials) {
      throw new Error('No SP-API credentials for brand');
    }
    
    const client = new SPAPIClient({
      credentials,
      region: credentials.region,
      marketplace_id: credentials.marketplace_id,
    });
    
    let synced = 0;
    let failed = 0;
    const errors: any[] = [];
    
    for (const asin of asins) {
      try {
        const startTime = Date.now();
        const catalogItem = await client.getCatalogItem(asin);
        const responseTime = Date.now() - startTime;
        
        const parsed = SPAPIDataParser.parseCatalogItem(catalogItem);
        
        // Create or update product
        if (parsed.upc || parsed.ean) {
          await this.productMatcher.upsertProduct({
            product_id: parsed.upc ? `upc-${parsed.upc}` : `ean-${parsed.ean}`,
            brand_id: brandId,
            upc: parsed.upc,
            ean: parsed.ean,
            canonical_title: parsed.title || '',
            canonical_description: parsed.description,
            primary_image_url: parsed.images?.[0],
            discovery_source: 'spapi',
            data_quality_score: 0.95,
          });
        }
        
        // Log success
        await this.spapiSyncLogger.logAPICall({
          credential_id: credentials.credential_id,
          api_endpoint: 'getCatalogItem',
          marketplace_id: credentials.marketplace_id,
          request_params: { asin },
          status_code: 200,
          response_time_ms: responseTime,
          success: true,
          items_returned: 1,
        });
        
        synced++;
        
        // Rate limit
        await new Promise(resolve => setTimeout(resolve, 500));
        
      } catch (error: any) {
        failed++;
        errors.push({
          asin,
          error: error.message,
        });
        
        // Log error
        await this.spapiSyncLogger.logAPICall({
          credential_id: credentials.credential_id,
          api_endpoint: 'getCatalogItem',
          marketplace_id: credentials.marketplace_id,
          request_params: { asin },
          status_code: 500,
          response_time_ms: 0,
          success: false,
          error_message: error.message,
        });
      }
    }
    
    return { synced, failed, errors };
  }
  
  /**
   * Sync authorized sellers from Brand Registry
   */
  private async syncAuthorizedSellers(brandId: string, credentials: any): Promise<void> {
    const client = new SPAPIClient({
      credentials,
      region: credentials.region,
      marketplace_id: credentials.marketplace_id,
    });
    
    // Get brand name
    const brand = await this.config.db.get(
      'SELECT brand_name FROM brands WHERE brand_id = ?',
      brandId
    );
    
    if (!brand) return;
    
    // This would call the actual Brand Registry API
    const authorizedSellers = await client.getBrandAuthorizedSellers(brand.brand_name);
    
    for (const seller of authorizedSellers) {
      await this.authSellersManager.upsertAuthorizedSeller({
        brand_id: brandId,
        seller_id: seller.seller_id,
        seller_name: seller.seller_name,
        authorization_type: seller.authorization_type || 'authorized_reseller',
        authorization_status: 'active',
        discovered_via_spapi: true,
      });
    }
  }
  
  /**
   * Get system health metrics
   */
  async getSystemHealth(): Promise<any> {
    const [
      totalBrands,
      totalProducts,
      totalListings,
      totalParents,
      spapiCredentials,
    ] = await Promise.all([
      this.config.db.get('SELECT COUNT(*) as count FROM brands'),
      this.config.db.get('SELECT COUNT(*) as count FROM products'),
      this.config.db.get('SELECT COUNT(*) as count FROM marketplace_listings'),
      this.config.db.get('SELECT COUNT(*) as count FROM parent_companies'),
      this.config.db.all('SELECT credential_id FROM spapi_credentials WHERE is_active = 1'),
    ]);
    
    return {
      brands: totalBrands?.count || 0,
      products: totalProducts?.count || 0,
      listings: totalListings?.count || 0,
      parent_companies: totalParents?.count || 0,
      spapi_credentials: spapiCredentials?.length || 0,
    };
  }
}

/**
 * Factory function to create system instance
 */
export function createBrandHierarchySystem(config: BrandHierarchySystemConfig): BrandHierarchySystem {
  return new BrandHierarchySystem(config);
}

/**
 * Export all components for direct use
 */
export {
  ParentCompanyDiscovery,
  ParentCompanyRepository,
  ProductMatcher,
  CrossMarketplaceDiscovery,
  TitleMonitor,
  TitleMonitoringService,
  SPAPIClient,
  SPAPIDataParser,
  SPAPIAuthManager,
  SPAPISyncLogger,
  AuthorizedSellersManager,
};
