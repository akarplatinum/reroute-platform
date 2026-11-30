/**
 * Parent Company Discovery Worker
 * Cloudflare Worker that discovers parent companies via Wikipedia/SEC scraping
 */

import { ParentCompanyDiscovery, ParentCompanyRepository } from '../../src/brand-hierarchy';

export interface Env {
  DB: D1Database;
  BROWSER: any; // Cloudflare Browser binding
}

export interface DiscoveryRequest {
  brand_id: string;
  brand_name: string;
  priority?: number;
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);
    
    // CORS headers
    const corsHeaders = {
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type',
    };
    
    if (request.method === 'OPTIONS') {
      return new Response(null, { headers: corsHeaders });
    }
    
    try {
      // POST /discover - Discover parent company for a brand
      if (request.method === 'POST' && url.pathname === '/discover') {
        const body = await request.json() as DiscoveryRequest;
        
        if (!body.brand_name) {
          return new Response(JSON.stringify({ error: 'brand_name required' }), {
            status: 400,
            headers: { ...corsHeaders, 'Content-Type': 'application/json' },
          });
        }
        
        // Create discovery instance
        const discovery = new ParentCompanyDiscovery();
        const repo = new ParentCompanyRepository(env.DB);
        
        // Discover parent company
        const parentData = await discovery.discoverParent(body.brand_name);
        
        if (!parentData) {
          return new Response(JSON.stringify({ 
            success: false,
            message: 'No parent company found',
          }), {
            status: 404,
            headers: { ...corsHeaders, 'Content-Type': 'application/json' },
          });
        }
        
        // Store in database
        await repo.upsertParentCompany(parentData);
        
        // Link to brand
        await repo.linkBrandToParent(
          body.brand_id,
          parentData.parent_id,
          100.0, // Assume 100% ownership unless specified
          parentData.discovery_method.join(','),
          parentData.discovery_confidence,
          parentData.discovery_sources
        );
        
        return new Response(JSON.stringify({
          success: true,
          parent_data: parentData,
        }), {
          status: 200,
          headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        });
      }
      
      // POST /discover-subsidiaries - Discover all brands owned by parent
      if (request.method === 'POST' && url.pathname === '/discover-subsidiaries') {
        const body = await request.json() as { parent_name: string };
        
        if (!body.parent_name) {
          return new Response(JSON.stringify({ error: 'parent_name required' }), {
            status: 400,
            headers: { ...corsHeaders, 'Content-Type': 'application/json' },
          });
        }
        
        const discovery = new ParentCompanyDiscovery();
        const brands = await discovery.discoverSubsidiaryBrands(body.parent_name);
        
        return new Response(JSON.stringify({
          success: true,
          parent_name: body.parent_name,
          brands: brands,
          count: brands.length,
        }), {
          status: 200,
          headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        });
      }
      
      // GET /hierarchy/:brand_id - Get brand hierarchy
      if (request.method === 'GET' && url.pathname.startsWith('/hierarchy/')) {
        const brandId = url.pathname.split('/')[2];
        
        const repo = new ParentCompanyRepository(env.DB);
        const hierarchy = await repo.getBrandHierarchy(brandId);
        
        if (!hierarchy) {
          return new Response(JSON.stringify({ 
            success: false,
            message: 'No hierarchy found for brand',
          }), {
            status: 404,
            headers: { ...corsHeaders, 'Content-Type': 'application/json' },
          });
        }
        
        return new Response(JSON.stringify({
          success: true,
          hierarchy,
        }), {
          status: 200,
          headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        });
      }
      
      // GET /parent/:parent_id/brands - Get all brands for parent
      if (request.method === 'GET' && url.pathname.startsWith('/parent/')) {
        const pathParts = url.pathname.split('/');
        if (pathParts.length === 4 && pathParts[3] === 'brands') {
          const parentId = pathParts[2];
          
          const repo = new ParentCompanyRepository(env.DB);
          const brands = await repo.getAllBrandsForParent(parentId);
          
          return new Response(JSON.stringify({
            success: true,
            parent_id: parentId,
            brands,
            count: brands.length,
          }), {
            status: 200,
            headers: { ...corsHeaders, 'Content-Type': 'application/json' },
          });
        }
      }
      
      // Health check
      if (request.method === 'GET' && url.pathname === '/health') {
        return new Response(JSON.stringify({ 
          status: 'ok',
          service: 'parent-discovery-worker',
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
   * Scheduled job: Discover parent companies for new brands
   */
  async scheduled(event: ScheduledEvent, env: Env, ctx: ExecutionContext): Promise<void> {
    console.log('Running scheduled parent discovery job');
    
    try {
      // Get brands without parent companies
      const brands = await env.DB.prepare(`
        SELECT b.brand_id, b.brand_name
        FROM brands b
        LEFT JOIN brand_parent_relationships bpr ON b.brand_id = bpr.brand_id
        WHERE bpr.parent_id IS NULL
        AND b.tracking_enabled = 1
        LIMIT 10
      `).all();
      
      const discovery = new ParentCompanyDiscovery();
      const repo = new ParentCompanyRepository(env.DB);
      
      let discovered = 0;
      
      for (const brand of brands.results) {
        try {
          const parentData = await discovery.discoverParent(brand.brand_name as string);
          
          if (parentData) {
            await repo.upsertParentCompany(parentData);
            await repo.linkBrandToParent(
              brand.brand_id as string,
              parentData.parent_id,
              100.0,
              parentData.discovery_method.join(','),
              parentData.discovery_confidence,
              parentData.discovery_sources
            );
            discovered++;
          }
          
          // Rate limit: wait 1 second between brands
          await new Promise(resolve => setTimeout(resolve, 1000));
          
        } catch (error) {
          console.error(`Error discovering parent for ${brand.brand_name}:`, error);
        }
      }
      
      console.log(`Scheduled job completed: discovered ${discovered} parent companies`);
      
    } catch (error) {
      console.error('Scheduled job error:', error);
    }
  },
};
