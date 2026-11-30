/**
 * Marketplace Sync Worker
 * Syncs product data across Amazon, Walmart, eBay using Cloudflare Browser
 */

import puppeteer from '@cloudflare/puppeteer';
import { ProductMatcher } from '../../src/product-matcher';
import { TitleMonitor } from '../../src/title-monitor';

export interface Env {
  DB: D1Database;
  BROWSER: any;
}

export interface SyncRequest {
  product_id?: string;
  upc?: string;
  asin?: string;
  marketplaces?: string[]; // ['amazon', 'walmart', 'ebay']
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);
    
    const corsHeaders = {
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type',
    };
    
    if (request.method === 'OPTIONS') {
      return new Response(null, { headers: corsHeaders });
    }
    
    try {
      // POST /sync - Sync product across marketplaces
      if (request.method === 'POST' && url.pathname === '/sync') {
        const body = await request.json() as SyncRequest;
        
        if (!body.product_id && !body.upc && !body.asin) {
          return new Response(JSON.stringify({ 
            error: 'product_id, upc, or asin required' 
          }), {
            status: 400,
            headers: { ...corsHeaders, 'Content-Type': 'application/json' },
          });
        }
        
        const marketplaces = body.marketplaces || ['amazon', 'walmart', 'ebay'];
        const scraper = new MarketplaceScraper(env);
        const matcher = new ProductMatcher(env.DB);
        const titleMonitor = new TitleMonitor(env.DB);
        
        const results = await scraper.scrapeAllMarketplaces(
          body.upc || '',
          marketplaces
        );
        
        // Process results and update database
        for (const result of results) {
          if (result.success && result.data) {
            // Create or update product
            const productId = body.product_id || await matcher.findOrCreateProductFromASIN(
              result.data.asin || '',
              result.data.brand_id || ''
            );
            
            // Create marketplace listing
            await matcher.upsertListing({
              listing_id: `${result.marketplace}-${result.data.marketplace_product_id}`,
              product_id: productId,
              marketplace: result.marketplace,
              marketplace_domain: result.data.domain || '',
              marketplace_product_id: result.data.marketplace_product_id || '',
              marketplace_url: result.data.url || '',
              marketplace_title: result.data.title || '',
              current_price_cents: result.data.price_cents,
              in_stock: result.data.in_stock || false,
              seller_count: result.data.seller_count,
              bsr: result.data.bsr,
              review_count: result.data.review_count,
              rating: result.data.rating,
            });
            
            // Analyze title if we have canonical
            if (result.data.canonical_title) {
              const analysis = titleMonitor.analyzeTitleManipulation(
                result.data.canonical_title,
                result.data.title || '',
                `${result.marketplace}-${result.data.marketplace_product_id}`
              );
              
              await titleMonitor.updateListingTitleAnalysis(
                `${result.marketplace}-${result.data.marketplace_product_id}`,
                analysis
              );
            }
          }
        }
        
        return new Response(JSON.stringify({
          success: true,
          results,
          synced_marketplaces: results.filter(r => r.success).length,
        }), {
          status: 200,
          headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        });
      }
      
      // POST /scrape/amazon - Scrape single Amazon product
      if (request.method === 'POST' && url.pathname === '/scrape/amazon') {
        const body = await request.json() as { asin: string };
        
        if (!body.asin) {
          return new Response(JSON.stringify({ error: 'asin required' }), {
            status: 400,
            headers: { ...corsHeaders, 'Content-Type': 'application/json' },
          });
        }
        
        const scraper = new MarketplaceScraper(env);
        const data = await scraper.scrapeAmazon(body.asin);
        
        return new Response(JSON.stringify({
          success: true,
          data,
        }), {
          status: 200,
          headers: { ...corsHeaders, 'Content-Type': 'application/json' },
        });
      }
      
      // Health check
      if (request.method === 'GET' && url.pathname === '/health') {
        return new Response(JSON.stringify({ 
          status: 'ok',
          service: 'marketplace-sync-worker',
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
   * Scheduled job: Sync stale listings
   */
  async scheduled(event: ScheduledEvent, env: Env, ctx: ExecutionContext): Promise<void> {
    console.log('Running scheduled marketplace sync job');
    
    try {
      // Get listings that haven't been scraped in 24 hours
      const listings = await env.DB.prepare(`
        SELECT listing_id, product_id, marketplace, marketplace_product_id
        FROM marketplace_listings
        WHERE last_scraped_at < datetime('now', '-24 hours')
        AND marketplace IN ('amazon', 'walmart', 'ebay')
        ORDER BY last_scraped_at ASC
        LIMIT 100
      `).all();
      
      const scraper = new MarketplaceScraper(env);
      const titleMonitor = new TitleMonitor(env.DB);
      
      let synced = 0;
      
      for (const listing of listings.results) {
        try {
          let data: any = null;
          
          if (listing.marketplace === 'amazon') {
            data = await scraper.scrapeAmazon(listing.marketplace_product_id as string);
          } else if (listing.marketplace === 'walmart') {
            data = await scraper.scrapeWalmart(listing.marketplace_product_id as string);
          } else if (listing.marketplace === 'ebay') {
            data = await scraper.scrapeEbay(listing.marketplace_product_id as string);
          }
          
          if (data) {
            // Check for title changes
            await titleMonitor.detectTitleChange(
              listing.listing_id as string,
              data.title
            );
            
            synced++;
          }
          
          // Rate limit
          await new Promise(resolve => setTimeout(resolve, 2000));
          
        } catch (error) {
          console.error(`Error syncing ${listing.listing_id}:`, error);
        }
      }
      
      console.log(`Scheduled job completed: synced ${synced} listings`);
      
    } catch (error) {
      console.error('Scheduled job error:', error);
    }
  },
};

/**
 * Marketplace Scraper using Cloudflare Browser
 */
class MarketplaceScraper {
  constructor(private env: Env) {}
  
  async scrapeAllMarketplaces(upc: string, marketplaces: string[]): Promise<any[]> {
    const results = await Promise.allSettled(
      marketplaces.map(async (marketplace) => {
        if (marketplace === 'amazon') {
          const data = await this.scrapeAmazonByUPC(upc);
          return { marketplace: 'amazon', success: true, data };
        } else if (marketplace === 'walmart') {
          const data = await this.scrapeWalmartByUPC(upc);
          return { marketplace: 'walmart', success: true, data };
        } else if (marketplace === 'ebay') {
          const data = await this.scrapeEbayByUPC(upc);
          return { marketplace: 'ebay', success: true, data };
        }
        return { marketplace, success: false, error: 'Unknown marketplace' };
      })
    );
    
    return results.map(r => r.status === 'fulfilled' ? r.value : { success: false, error: r.reason });
  }
  
  async scrapeAmazon(asin: string): Promise<any> {
    const browser = await puppeteer.launch(this.env.BROWSER);
    const page = await browser.newPage();
    
    try {
      await page.goto(`https://www.amazon.com/dp/${asin}`, {
        waitUntil: 'networkidle2',
        timeout: 30000,
      });
      
      const data = await page.evaluate(() => {
        const title = document.querySelector('#productTitle')?.textContent?.trim();
        const priceWhole = document.querySelector('.a-price-whole')?.textContent?.replace(/[^0-9]/g, '');
        const priceFraction = document.querySelector('.a-price-fraction')?.textContent?.replace(/[^0-9]/g, '');
        const price = priceWhole && priceFraction ? parseInt(priceWhole + priceFraction) : null;
        
        const brand = document.querySelector('#bylineInfo')?.textContent?.replace(/^Brand:\s*/i, '').trim();
        const rating = document.querySelector('[data-hook="rating-out-of-text"]')?.textContent?.match(/[\d.]+/)?.[0];
        const reviewCount = document.querySelector('#acrCustomerReviewText')?.textContent?.match(/[\d,]+/)?.[0]?.replace(/,/g, '');
        
        // Get BSR
        const bsrText = Array.from(document.querySelectorAll('#detailBullets_feature_div li'))
          .find(li => li.textContent?.includes('Best Sellers Rank'))?.textContent;
        const bsr = bsrText?.match(/#([\d,]+)/)?.[1]?.replace(/,/g, '');
        
        // Check stock
        const inStock = !document.querySelector('#availability .a-color-state')?.textContent?.includes('unavailable');
        
        return {
          marketplace_product_id: asin,
          title,
          price_cents: price,
          brand,
          rating: rating ? parseFloat(rating) : null,
          review_count: reviewCount ? parseInt(reviewCount) : null,
          bsr: bsr ? parseInt(bsr) : null,
          in_stock: inStock,
          url: window.location.href,
        };
      });
      
      await browser.close();
      return data;
      
    } catch (error) {
      await browser.close();
      throw error;
    }
  }
  
  async scrapeAmazonByUPC(upc: string): Promise<any> {
    const browser = await puppeteer.launch(this.env.BROWSER);
    const page = await browser.newPage();
    
    try {
      await page.goto(`https://www.amazon.com/s?k=${upc}`, {
        waitUntil: 'networkidle2',
        timeout: 30000,
      });
      
      // Get first result's ASIN
      const asin = await page.evaluate(() => {
        const firstResult = document.querySelector('[data-asin]:not([data-asin=""])');
        return firstResult?.getAttribute('data-asin');
      });
      
      await browser.close();
      
      if (!asin) {
        return null;
      }
      
      // Scrape the product page
      return await this.scrapeAmazon(asin);
      
    } catch (error) {
      await browser.close();
      throw error;
    }
  }
  
  async scrapeWalmart(itemId: string): Promise<any> {
    const browser = await puppeteer.launch(this.env.BROWSER);
    const page = await browser.newPage();
    
    try {
      await page.goto(`https://www.walmart.com/ip/${itemId}`, {
        waitUntil: 'networkidle2',
        timeout: 30000,
      });
      
      const data = await page.evaluate(() => {
        const title = document.querySelector('h1[itemprop="name"]')?.textContent?.trim();
        const priceText = document.querySelector('[itemprop="price"]')?.getAttribute('content');
        const price = priceText ? Math.round(parseFloat(priceText) * 100) : null;
        
        const rating = document.querySelector('[itemprop="ratingValue"]')?.getAttribute('content');
        const reviewCount = document.querySelector('[itemprop="reviewCount"]')?.getAttribute('content');
        
        const inStock = !!document.querySelector('[aria-label="Add to cart"]');
        
        return {
          marketplace_product_id: itemId,
          title,
          price_cents: price,
          rating: rating ? parseFloat(rating) : null,
          review_count: reviewCount ? parseInt(reviewCount) : null,
          in_stock: inStock,
          url: window.location.href,
        };
      });
      
      await browser.close();
      return data;
      
    } catch (error) {
      await browser.close();
      throw error;
    }
  }
  
  async scrapeWalmartByUPC(upc: string): Promise<any> {
    // Similar to Amazon UPC search
    return null;
  }
  
  async scrapeEbay(itemId: string): Promise<any> {
    const browser = await puppeteer.launch(this.env.BROWSER);
    const page = await browser.newPage();
    
    try {
      await page.goto(`https://www.ebay.com/itm/${itemId}`, {
        waitUntil: 'networkidle2',
        timeout: 30000,
      });
      
      const data = await page.evaluate(() => {
        const title = document.querySelector('.x-item-title__mainTitle')?.textContent?.trim();
        const priceText = document.querySelector('.x-price-primary')?.textContent?.match(/[\d.]+/)?.[0];
        const price = priceText ? Math.round(parseFloat(priceText) * 100) : null;
        
        return {
          marketplace_product_id: itemId,
          title,
          price_cents: price,
          in_stock: true,
          url: window.location.href,
        };
      });
      
      await browser.close();
      return data;
      
    } catch (error) {
      await browser.close();
      throw error;
    }
  }
  
  async scrapeEbayByUPC(upc: string): Promise<any> {
    // Similar to Amazon UPC search
    return null;
  }
}
