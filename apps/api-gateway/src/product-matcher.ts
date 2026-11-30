/**
 * Product Matching System
 * Cross-marketplace product identification and normalization
 */

export interface ProductData {
  product_id: string;
  parent_id?: string;
  brand_id: string;
  upc?: string;
  ean?: string;
  manufacturer_sku?: string;
  canonical_title: string;
  canonical_description?: string;
  category?: string;
  subcategory?: string;
  variant_attributes?: Record<string, any>;
  msrp_cents?: number;
  map_cents?: number;
  primary_image_url?: string;
  discovery_source: string;
  data_quality_score: number;
}

export interface MarketplaceListingData {
  listing_id: string;
  product_id: string;
  marketplace: string;
  marketplace_domain: string;
  marketplace_product_id: string;
  marketplace_url: string;
  marketplace_title: string;
  current_price_cents?: number;
  in_stock: boolean;
  seller_count?: number;
  bsr?: number;
  review_count?: number;
  rating?: number;
}

export interface ProductMatchResult {
  product_id: string;
  listings: MarketplaceListingData[];
  price_analysis: PriceAnalysis;
  seller_analysis: SellerAnalysis;
  match_confidence: number;
}

export interface PriceAnalysis {
  amazon_price?: number;
  walmart_price?: number;
  ebay_avg_price?: number;
  lowest_marketplace: string;
  highest_marketplace: string;
  price_variance_pct: number;
  below_map_count: number;
}

export interface SellerAnalysis {
  amazon_sellers: number;
  amazon_unauthorized: number;
  ebay_sellers: number;
  total_marketplace_exposure: number;
}

export class ProductMatcher {
  constructor(private db: any) {}
  
  /**
   * Match product across all marketplaces by UPC
   */
  async matchByUPC(upc: string): Promise<ProductMatchResult | null> {
    // Find or create canonical product
    let product = await this.db.get(
      'SELECT * FROM products WHERE upc = ?',
      upc
    );
    
    if (!product) {
      return null;
    }
    
    // Find all marketplace listings
    const listings = await this.db.all(
      'SELECT * FROM marketplace_listings WHERE product_id = ?',
      product.product_id
    );
    
    if (listings.length === 0) {
      return null;
    }
    
    // Analyze pricing across marketplaces
    const priceAnalysis = this.analyzePricing(listings, product.map_cents);
    
    // Analyze seller presence
    const sellerAnalysis = this.analyzeSellerPresence(listings);
    
    return {
      product_id: product.product_id,
      listings,
      price_analysis: priceAnalysis,
      seller_analysis: sellerAnalysis,
      match_confidence: 1.0, // UPC match is highest confidence
    };
  }
  
  /**
   * Match products by title similarity when UPC is unavailable
   */
  async matchByTitle(title: string, brandId: string, marketplace: string): Promise<ProductMatchResult | null> {
    // Normalize title for comparison
    const normalizedTitle = this.normalizeTitle(title);
    
    // Find similar products by brand
    const products = await this.db.all(
      `SELECT * FROM products 
       WHERE brand_id = ? 
       AND data_quality_score > 0.5
       ORDER BY created_at DESC
       LIMIT 100`,
      brandId
    );
    
    // Calculate title similarity
    let bestMatch: any = null;
    let bestScore = 0;
    
    for (const product of products) {
      const score = this.calculateTitleSimilarity(normalizedTitle, this.normalizeTitle(product.canonical_title));
      if (score > bestScore && score > 0.7) {
        bestScore = score;
        bestMatch = product;
      }
    }
    
    if (!bestMatch) {
      return null;
    }
    
    // Get all listings for the matched product
    const listings = await this.db.all(
      'SELECT * FROM marketplace_listings WHERE product_id = ?',
      bestMatch.product_id
    );
    
    return {
      product_id: bestMatch.product_id,
      listings,
      price_analysis: this.analyzePricing(listings, bestMatch.map_cents),
      seller_analysis: this.analyzeSellerPresence(listings),
      match_confidence: bestScore,
    };
  }
  
  /**
   * Create or update product from marketplace listing
   */
  async upsertProduct(data: ProductData): Promise<string> {
    const productId = data.product_id || this.generateProductId(data);
    
    await this.db.run(
      `INSERT INTO products (
        product_id, parent_id, brand_id, upc, ean, manufacturer_sku,
        canonical_title, canonical_description, category, subcategory,
        variant_attributes, msrp_cents, map_cents, primary_image_url,
        discovery_source, data_quality_score, is_complete
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
      ON CONFLICT(product_id) DO UPDATE SET
        canonical_title = COALESCE(excluded.canonical_title, canonical_title),
        canonical_description = COALESCE(excluded.canonical_description, canonical_description),
        upc = COALESCE(excluded.upc, upc),
        ean = COALESCE(excluded.ean, ean),
        category = COALESCE(excluded.category, category),
        subcategory = COALESCE(excluded.subcategory, subcategory),
        msrp_cents = COALESCE(excluded.msrp_cents, msrp_cents),
        map_cents = COALESCE(excluded.map_cents, map_cents),
        primary_image_url = COALESCE(excluded.primary_image_url, primary_image_url),
        data_quality_score = excluded.data_quality_score,
        updated_at = CURRENT_TIMESTAMP`,
      productId,
      data.parent_id,
      data.brand_id,
      data.upc,
      data.ean,
      data.manufacturer_sku,
      data.canonical_title,
      data.canonical_description,
      data.category,
      data.subcategory,
      data.variant_attributes ? JSON.stringify(data.variant_attributes) : null,
      data.msrp_cents,
      data.map_cents,
      data.primary_image_url,
      data.discovery_source,
      data.data_quality_score,
      this.isProductComplete(data) ? 1 : 0
    );
    
    return productId;
  }
  
  /**
   * Create or update marketplace listing
   */
  async upsertListing(data: MarketplaceListingData): Promise<void> {
    const listingId = data.listing_id || this.generateListingId(data);
    
    await this.db.run(
      `INSERT INTO marketplace_listings (
        listing_id, product_id, marketplace, marketplace_domain,
        marketplace_product_id, marketplace_url, marketplace_title,
        current_price_cents, in_stock, seller_count,
        bsr, review_count, rating, last_scraped_at
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
      ON CONFLICT(listing_id) DO UPDATE SET
        marketplace_title = excluded.marketplace_title,
        current_price_cents = excluded.current_price_cents,
        in_stock = excluded.in_stock,
        seller_count = excluded.seller_count,
        bsr = excluded.bsr,
        review_count = excluded.review_count,
        rating = excluded.rating,
        last_scraped_at = CURRENT_TIMESTAMP,
        updated_at = CURRENT_TIMESTAMP`,
      listingId,
      data.product_id,
      data.marketplace,
      data.marketplace_domain,
      data.marketplace_product_id,
      data.marketplace_url,
      data.marketplace_title,
      data.current_price_cents,
      data.in_stock ? 1 : 0,
      data.seller_count,
      data.bsr,
      data.review_count,
      data.rating
    );
  }
  
  /**
   * Find or create product from ASIN
   */
  async findOrCreateProductFromASIN(asin: string, brandId: string): Promise<string> {
    // Check if ASIN already linked to a product
    const listing = await this.db.get(
      `SELECT product_id FROM marketplace_listings 
       WHERE marketplace = 'amazon' AND marketplace_product_id = ?`,
      asin
    );
    
    if (listing) {
      return listing.product_id;
    }
    
    // Need to scrape ASIN to get UPC and create product
    // This would trigger a scraping job
    const productId = this.generateProductId({ brand_id: brandId, asin });
    
    return productId;
  }
  
  /**
   * Analyze pricing across marketplaces
   */
  private analyzePricing(listings: any[], mapCents?: number): PriceAnalysis {
    const prices: Record<string, number[]> = {};
    
    for (const listing of listings) {
      if (listing.current_price_cents) {
        if (!prices[listing.marketplace]) {
          prices[listing.marketplace] = [];
        }
        prices[listing.marketplace].push(listing.current_price_cents);
      }
    }
    
    const avgPrices: Record<string, number> = {};
    for (const [marketplace, priceList] of Object.entries(prices)) {
      avgPrices[marketplace] = priceList.reduce((a, b) => a + b, 0) / priceList.length;
    }
    
    const sortedMarketplaces = Object.entries(avgPrices).sort((a, b) => a[1] - b[1]);
    const lowestMarketplace = sortedMarketplaces[0]?.[0] || 'unknown';
    const highestMarketplace = sortedMarketplaces[sortedMarketplaces.length - 1]?.[0] || 'unknown';
    
    const minPrice = sortedMarketplaces[0]?.[1] || 0;
    const maxPrice = sortedMarketplaces[sortedMarketplaces.length - 1]?.[1] || 0;
    const variance = maxPrice > 0 ? ((maxPrice - minPrice) / maxPrice) * 100 : 0;
    
    // Count listings below MAP
    let belowMapCount = 0;
    if (mapCents) {
      for (const listing of listings) {
        if (listing.current_price_cents && listing.current_price_cents < mapCents) {
          belowMapCount++;
        }
      }
    }
    
    return {
      amazon_price: avgPrices['amazon'],
      walmart_price: avgPrices['walmart'],
      ebay_avg_price: avgPrices['ebay'],
      lowest_marketplace: lowestMarketplace,
      highest_marketplace: highestMarketplace,
      price_variance_pct: variance,
      below_map_count: belowMapCount,
    };
  }
  
  /**
   * Analyze seller presence across marketplaces
   */
  private analyzeSellerPresence(listings: any[]): SellerAnalysis {
    let amazonSellers = 0;
    let amazonUnauthorized = 0;
    let ebaySellers = 0;
    
    for (const listing of listings) {
      if (listing.marketplace === 'amazon') {
        amazonSellers += listing.seller_count || 0;
        amazonUnauthorized += listing.unauthorized_seller_count || 0;
      } else if (listing.marketplace === 'ebay') {
        ebaySellers += listing.seller_count || 1; // Each listing is typically one seller on eBay
      }
    }
    
    return {
      amazon_sellers: amazonSellers,
      amazon_unauthorized: amazonUnauthorized,
      ebay_sellers: ebaySellers,
      total_marketplace_exposure: amazonSellers + ebaySellers,
    };
  }
  
  /**
   * Calculate title similarity using Jaccard index on word sets
   */
  private calculateTitleSimilarity(title1: string, title2: string): number {
    const words1 = new Set(title1.split(/\s+/));
    const words2 = new Set(title2.split(/\s+/));
    
    const intersection = new Set([...words1].filter(w => words2.has(w)));
    const union = new Set([...words1, ...words2]);
    
    return intersection.size / union.size;
  }
  
  /**
   * Normalize title for comparison
   */
  private normalizeTitle(title: string): string {
    return title
      .toLowerCase()
      .replace(/[^a-z0-9\s]/g, ' ')
      .replace(/\s+/g, ' ')
      .trim();
  }
  
  /**
   * Generate product ID
   */
  private generateProductId(data: any): string {
    if (data.upc) {
      return `upc-${data.upc}`;
    }
    if (data.ean) {
      return `ean-${data.ean}`;
    }
    // Fallback to brand + hash of title or ASIN
    const hash = this.simpleHash(data.canonical_title || data.asin || Math.random().toString());
    return `${data.brand_id}-${hash}`;
  }
  
  /**
   * Generate listing ID
   */
  private generateListingId(data: MarketplaceListingData): string {
    return `${data.marketplace}-${data.marketplace_product_id}`;
  }
  
  /**
   * Check if product has all required fields
   */
  private isProductComplete(data: ProductData): boolean {
    return !!(
      data.canonical_title &&
      data.brand_id &&
      (data.upc || data.ean) &&
      data.category &&
      data.msrp_cents
    );
  }
  
  /**
   * Simple hash function
   */
  private simpleHash(str: string): string {
    let hash = 0;
    for (let i = 0; i < str.length; i++) {
      const char = str.charCodeAt(i);
      hash = (hash << 5) - hash + char;
      hash = hash & hash; // Convert to 32-bit integer
    }
    return Math.abs(hash).toString(36).substring(0, 8);
  }
  
  /**
   * Extract UPC from product page data
   */
  extractUPC(productDetails: any): string | null {
    // Common places UPCs appear
    const fields = [
      productDetails.upc,
      productDetails.gtin,
      productDetails.ean,
      productDetails.barcode,
    ];
    
    for (const field of fields) {
      if (field && /^\d{12,13}$/.test(field.toString())) {
        return field.toString();
      }
    }
    
    return null;
  }
  
  /**
   * Validate UPC checksum
   */
  validateUPC(upc: string): boolean {
    if (!/^\d{12}$/.test(upc)) return false;
    
    const digits = upc.split('').map(Number);
    const checkDigit = digits.pop()!;
    
    let sum = 0;
    for (let i = 0; i < digits.length; i++) {
      sum += digits[i] * (i % 2 === 0 ? 3 : 1);
    }
    
    const calculatedCheck = (10 - (sum % 10)) % 10;
    return calculatedCheck === checkDigit;
  }
}

/**
 * Cross-marketplace product discovery workflow
 */
export class CrossMarketplaceDiscovery {
  constructor(private matcher: ProductMatcher) {}
  
  /**
   * Discover product across all marketplaces
   */
  async discoverProduct(upc: string): Promise<ProductMatchResult> {
    // This would trigger scraping jobs for each marketplace
    const scrapingJobs = [
      this.scrapeAmazon(upc),
      this.scrapeWalmart(upc),
      this.scrapeEbay(upc),
    ];
    
    const results = await Promise.allSettled(scrapingJobs);
    
    // After scraping, match the product
    const match = await this.matcher.matchByUPC(upc);
    
    if (!match) {
      throw new Error(`Product not found with UPC: ${upc}`);
    }
    
    return match;
  }
  
  private async scrapeAmazon(upc: string): Promise<void> {
    // Trigger Amazon scraping job
    // This would call the marketplace-sync worker
  }
  
  private async scrapeWalmart(upc: string): Promise<void> {
    // Trigger Walmart scraping job
  }
  
  private async scrapeEbay(upc: string): Promise<void> {
    // Trigger eBay scraping job
  }
}
