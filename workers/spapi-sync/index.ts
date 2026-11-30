/**
 * SP-API Sync Worker
 * Periodic synchronization with Amazon SP-API for official catalog data
 */

import { SPAPIClient, SPAPIDataParser } from '../../src/spapi-client';
import { SPAPIAuthManager, SPAPISyncLogger, AuthorizedSellersManager } from '../../src/spapi-auth';
import { ProductMatcher } from '../../src/product-matcher';

export interface Env {
  DB: D1Database;
  SPAPI_ENCRYPTION_KEY?: string;
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);
    
    const corsHeaders = {
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type, Authorization',
    };
    
    if (request.method === 'OPTIONS') {
      return new Response(null, { headers: corsHeaders });
    }
    
    try {
      // POST /sync/catalog/:asin - Sync catalog data for ASIN
      if (request.method === 'POST' && url.pathname.startsWith('/sync/catalog/')) {
        const asin = url.pathname.split('/')[3];
        const { brand_id } = await request.json() as { brand_id: string };
        
        if (!asin || !brand_id) {
          return new Response(JSON.stringify({ 
            error: 'asin and brand_id required' 
          }), {
            status: 400,
            headers: { ...corsHeaders, 'Content-Type': 'application/json' },
          });
        }
        
        const authManager = new SPAPIAuthManager(env.DB, env.SPAPI_ENCRYPTION_KEY);
        const credentials = await authManager.getCredentials(brand_id);
        
        if (!credentials) {
          return new Response(JSON.stringify({ 
            error: 'No SP-API credentials found for brand' 
          }), {
            status: 404,
            headers: { ...corsHeaders, 'Content-Type': 'application/json' },
          });
        }
        
        const client = new SPAPIClient({
          credentials,
          region: credentials.region,
          marketplace_id: credentials.marketplace_id,
        });
        
        const syncLogger = new SPAPISyncLogger(env.DB);
        const startTime = Date.now();
        
        try {
          // Get catalog item from SP-API
          const catalogItem = await client.getCatalogItem(asin);
          const responseTime = Date.now() - startTime;
          
          // Parse data
          const parsed = SPAPIDataParser.parseCatalogItem(catalogItem);
          
          // Store in spapi_catalog_items
          await env.DB.prepare(`
            INSERT INTO spapi_catalog_items (
              asin, marketplace_id, spapi_title, spapi_brand, spapi_manufacturer,
              spapi_model_number, spapi_upc, spapi_ean, spapi_isbn,
              spapi_description, spapi_features, spapi_category,
              package_length_cm, package_width_cm, package_height_cm, package_weight_grams,
              item_length_cm, item_width_cm, item_height_cm, item_weight_grams,
              spapi_images, last_synced_at, sync_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, 'synced')
            ON CONFLICT(asin, marketplace_id) DO UPDATE SET
              spapi_title = excluded.spapi_title,
              spapi_brand = excluded.spapi_brand,
              spapi_manufacturer = excluded.spapi_manufacturer,
              spapi_model_number = excluded.spapi_model_number,
              spapi_upc = excluded.spapi_upc,
              spapi_ean = excluded.spapi_ean,
              spapi_isbn = excluded.spapi_isbn,
              spapi_description = excluded.spapi_description,
              spapi_features = excluded.spapi_features,
              spapi_images = excluded.spapi_images,
              last_synced_at = CURRENT_TIMESTAMP,
              sync_status = 'synced',
              updated_at = CURRENT_TIMESTAMP
          `).bind(
            asin,
            credentials.marketplace_id,
            parsed.title,
            parsed.brand,
            parsed.manufacturer,
            parsed.model_number,
            parsed.upc,
            parsed.ean,
            parsed.isbn,
            parsed.description,
            parsed.features ? JSON.stringify(parsed.features) : null,
            null, // category - would need to parse productTypes
            parsed.dimensions?.package?.length_cm,
            parsed.dimensions?.package?.width_cm,
            parsed.dimensions?.package?.height_cm,
            parsed.dimensions?.package?.weight_grams,
            parsed.dimensions?.item?.length_cm,
            parsed.dimensions?.item?.width_cm,
            parsed.dimensions?.item?.height_cm,
            parsed.dimensions?.item?.weight_grams,
            parsed.images ? JSON.stringify(parsed.images) : null
          ).run();
          
          // Update or create canonical product
          if (parsed.upc || parsed.ean) {
            const matcher = new ProductMatcher(env.DB);
            await matcher.upsertProduct({
              product_id: parsed.upc ? `upc-${parsed.upc}` : `ean-${parsed.ean}`,
              brand_id,
              upc: parsed.upc,
              ean: parsed.ean,
              canonical_title: parsed.title || '',
              canonical_description: parsed.description,
              manufacturer_sku: parsed.model_number,
              primary_image_url: parsed.images?.[0],
              discovery_source: 'spapi',
              data_quality_score: 0.95, // SP-API data is high quality
            });
          }
          
          // Log success
          await syncLogger.logAPICall({
            credential_id: credentials.credential_id,
            api_endpoint: 'getCatalogItem',
            marketplace_id: credentials.marketplace_id,
            request_params: { asin },
            status_code: 200,
            response_time_ms: responseTime,
            success: true,
            items_returned: 1,
          });
          
          return new Response(JSON.stringify({
            success: true,
            data: parsed,
          }), {
            status: 200,
            headers: { ...corsHeaders, 'Content-Type': 'application/json' },
          });
          
        } catch (error: any) {
          const responseTime = Date.now() - startTime;
          
          // Log error
          await syncLogger.logAPICall({
            credential_id: credentials.credential_id,
            api_endpoint: 'getCatalogItem',
            marketplace_id: credentials.marketplace_id,
            request_params: { asin },
            status_code: 500,
            response_time_ms: responseTime,
            success: false,
            error_message: error.message,
          });
          
          throw error;
        }
      }
      
      // POST /sync/authorized-sellers - Sync authorized sellers from Brand Registry
      if (request.method === 'POST' && url.pathname === '/sync/authorized-sellers') {
        const { brand_id } = await request.json() as { brand_id: string };
        
        if (!brand_id) {
          return new Response(JSON.stringify({ error: 'brand_id required' }), {
            status: 400,
            headers: { ...corsHeaders, 'Content-Type': 'application/json' },
          });
        }
        
        const authManager = new SPAPIAuthManager(env.DB, env.SPAPI_ENCRYPTION_KEY);
        const credentials = await authManager.getCredentials(brand_id);
        
        if (!credentials || !credentials.has_brand_registry_access) {
          return new Response(JSON.stringify({ 
            error: 'No Brand Registry access for this brand' 
          }), {
            status: 403,
            headers: { ...corsHeaders, 'Content-Type': 'application/json' },
          });
        }
        
        const client = new SPAPIClient({
          credentials,
          region: credentials.region,
          marketplace_id: credentials.marketplace_id,
        });
        
        // Get brand name
        const brand = await env.DB.prepare('SELECT brand_name FROM brands WHERE brand_id = ?')
          .bind(brand_id)
          .first();
        
        if (!brand) {
          return new Response(JSON.stringify({ error: 'Brand not found' }), {
            status: 404,
            headers: { ...corsHeaders, 'Content-Type': 'application/json' },
          });
        }
        
        // This would call the actual Brand Registry API
        // For now, placeholder
        const authorizedSellers = await client.getBrandAuthorizedSellers(brand.brand_name as string);
        
        const sellersManager = new AuthorizedSellersManager(env.DB);
        
        for (const seller of authorizedSellers) {
          await sellersManager.upsertAuthorizedSeller({
            brand_id,
            seller_id: seller.seller_id,
            seller_name: seller.seller_name,
            authorization_type: seller.authorization_type || 'authorized_reseller',
            authorization_status: 'active',
            discovered_via_spapi: true,
          });
        }
        
        return new Response(JSON.stringify({
          success: true,
          synced_sellers: authorizedSellers.length,
        }), {
          status: 200,
          headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        });
      }
      
      // GET /credentials/:brand_id - Get credentials status
      if (request.method === 'GET' && url.pathname.startsWith('/credentials/')) {
        const brandId = url.pathname.split('/')[2];
        
        const authManager = new SPAPIAuthManager(env.DB, env.SPAPI_ENCRYPTION_KEY);
        const credentials = await authManager.getCredentials(brandId);
        
        if (!credentials) {
          return new Response(JSON.stringify({ 
            has_credentials: false 
          }), {
            status: 200,
            headers: { ...corsHeaders, 'Content-Type': 'application/json' },
          });
        }
        
        // Don't return sensitive data
        return new Response(JSON.stringify({
          has_credentials: true,
          seller_id: credentials.seller_id,
          marketplace_id: credentials.marketplace_id,
          region: credentials.region,
          has_brand_registry_access: credentials.has_brand_registry_access,
          has_catalog_api_access: credentials.has_catalog_api_access,
          is_active: credentials.is_active,
        }), {
          status: 200,
          headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        });
      }
      
      // Health check
      if (request.method === 'GET' && url.pathname === '/health') {
        return new Response(JSON.stringify({ 
          status: 'ok',
          service: 'spapi-sync-worker',
          timestamp: new Date().toISOString(),
        }), {
          status: 200,
          headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        });
      }
      
      return new Response(JSON.stringify({ error: 'Not found' }), {
        status: 404,
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
      });
      
    } catch (error: any) {
      console.error('Worker error:', error);
      return new Response(JSON.stringify({ 
        error: 'Internal server error',
        message: error.message,
      }), {
        status: 500,
        headers: { ...corsHeaders, 'Content-Type': 'application/json' },
      });
    }
  },
  
  /**
   * Scheduled job: Sync catalog data for all tracked ASINs
   */
  async scheduled(event: ScheduledEvent, env: Env, ctx: ExecutionContext): Promise<void> {
    console.log('Running scheduled SP-API sync job');
    
    try {
      // Refresh tokens for credentials that need it
      const authManager = new SPAPIAuthManager(env.DB, env.SPAPI_ENCRYPTION_KEY);
      const needsRefresh = await authManager.getCredentialsNeedingRefresh();
      
      for (const creds of needsRefresh) {
        try {
          const client = new SPAPIClient({
            credentials: creds,
            region: creds.region,
            marketplace_id: creds.marketplace_id,
          });
          
          const accessToken = await client.getAccessToken();
          
          if (creds.access_token_expires_at) {
            await authManager.updateAccessToken(
              creds.credential_id,
              accessToken,
              creds.access_token_expires_at
            );
          }
          
        } catch (error: any) {
          console.error(`Error refreshing token for ${creds.credential_id}:`, error);
          await authManager.recordError(creds.credential_id, error.message);
        }
      }
      
      // Sync catalog data for ASINs that haven't been synced recently
      const asins = await env.DB.prepare(`
        SELECT DISTINCT ml.marketplace_product_id as asin, p.brand_id
        FROM marketplace_listings ml
        JOIN products p ON ml.product_id = p.product_id
        LEFT JOIN spapi_catalog_items sci ON ml.marketplace_product_id = sci.asin
        WHERE ml.marketplace = 'amazon'
        AND (sci.last_synced_at IS NULL OR sci.last_synced_at < datetime('now', '-7 days'))
        LIMIT 50
      `).all();
      
      let synced = 0;
      
      for (const row of asins.results) {
        try {
          const credentials = await authManager.getCredentials(row.brand_id as string);
          
          if (!credentials) {
            continue;
          }
          
          const client = new SPAPIClient({
            credentials,
            region: credentials.region,
            marketplace_id: credentials.marketplace_id,
          });
          
          const catalogItem = await client.getCatalogItem(row.asin as string);
          const parsed = SPAPIDataParser.parseCatalogItem(catalogItem);
          
          // Store in database (same as above)
          await env.DB.prepare(`
            INSERT INTO spapi_catalog_items (
              asin, marketplace_id, spapi_title, spapi_brand, spapi_upc, spapi_ean,
              last_synced_at, sync_status
            ) VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, 'synced')
            ON CONFLICT(asin, marketplace_id) DO UPDATE SET
              spapi_title = excluded.spapi_title,
              spapi_brand = excluded.spapi_brand,
              spapi_upc = excluded.spapi_upc,
              spapi_ean = excluded.spapi_ean,
              last_synced_at = CURRENT_TIMESTAMP,
              sync_status = 'synced'
          `).bind(
            row.asin,
            credentials.marketplace_id,
            parsed.title,
            parsed.brand,
            parsed.upc,
            parsed.ean
          ).run();
          
          synced++;
          
          // Rate limit: 2 requests per second
          await new Promise(resolve => setTimeout(resolve, 500));
          
        } catch (error) {
          console.error(`Error syncing ASIN ${row.asin}:`, error);
        }
      }
      
      console.log(`Scheduled job completed: synced ${synced} ASINs`);
      
    } catch (error) {
      console.error('Scheduled job error:', error);
    }
  },
};
