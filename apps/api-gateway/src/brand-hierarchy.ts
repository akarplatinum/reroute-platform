/**
 * Brand Hierarchy Discovery System
 * Discovers parent company relationships through public data sources
 */

export interface ParentCompanyData {
  parent_id: string;
  parent_name: string;
  legal_name?: string;
  ticker_symbol?: string;
  headquarters_country?: string;
  website?: string;
  linkedin_url?: string;
  is_public_company: boolean;
  discovery_method: string[];
  discovery_confidence: number;
  discovery_sources: string[];
  subsidiary_brands: string[];
}

export interface BrandRelationship {
  brand_name: string;
  ownership_pct: number;
  acquired_date?: string;
  source: string;
}

export class ParentCompanyDiscovery {
  /**
   * Discover parent company for a given brand
   */
  async discoverParent(brandName: string): Promise<ParentCompanyData | null> {
    const results: Partial<ParentCompanyData>[] = [];
    const sources: string[] = [];
    const methods: string[] = [];
    
    // Try multiple sources in parallel
    const [wikiData, secData, websiteData] = await Promise.allSettled([
      this.scrapeWikipedia(brandName),
      this.scrapeSECFilings(brandName),
      this.scrapeOfficialWebsite(brandName),
    ]);
    
    // Wikipedia data
    if (wikiData.status === 'fulfilled' && wikiData.value) {
      results.push(wikiData.value);
      sources.push(`https://en.wikipedia.org/wiki/${encodeURIComponent(brandName)}`);
      methods.push('wikipedia');
    }
    
    // SEC data (most authoritative for public companies)
    if (secData.status === 'fulfilled' && secData.value) {
      results.push(secData.value);
      sources.push('sec.gov');
      methods.push('sec_filing');
    }
    
    // Official website
    if (websiteData.status === 'fulfilled' && websiteData.value) {
      results.push(websiteData.value);
      sources.push(websiteData.value.website || '');
      methods.push('brand_website');
    }
    
    // No data found
    if (results.length === 0) {
      return null;
    }
    
    // Aggregate and score confidence
    return this.aggregateResults(brandName, results, sources, methods);
  }
  
  /**
   * Scrape Wikipedia for brand ownership information
   */
  private async scrapeWikipedia(brandName: string): Promise<Partial<ParentCompanyData> | null> {
    try {
      // Wikipedia API - get page extract and infobox data
      const searchUrl = `https://en.wikipedia.org/w/api.php?action=query&format=json&list=search&srsearch=${encodeURIComponent(brandName)}&srlimit=1`;
      const searchResp = await fetch(searchUrl);
      const searchData = await searchResp.json();
      
      if (!searchData.query?.search?.[0]) {
        return null;
      }
      
      const pageTitle = searchData.query.search[0].title;
      
      // Get page content
      const contentUrl = `https://en.wikipedia.org/w/api.php?action=query&format=json&prop=revisions&rvprop=content&titles=${encodeURIComponent(pageTitle)}&rvslots=main`;
      const contentResp = await fetch(contentUrl);
      const contentData = await contentResp.json();
      
      const pages = contentData.query?.pages;
      if (!pages) return null;
      
      const page = Object.values(pages)[0] as any;
      const content = page?.revisions?.[0]?.slots?.main?.['*'];
      
      if (!content) return null;
      
      // Parse infobox for parent company
      const parentMatch = content.match(/\|\s*parent\s*=\s*\[\[([^\]|]+)(?:\|[^\]]+)?\]\]/i);
      const ownerMatch = content.match(/\|\s*owner\s*=\s*\[\[([^\]|]+)(?:\|[^\]]+)?\]\]/i);
      const subsidiaryMatch = content.match(/\|\s*subsid(?:iary|iaries)\s*=\s*([^\n]+)/i);
      
      const parentName = parentMatch?.[1] || ownerMatch?.[1];
      
      if (!parentName) return null;
      
      return {
        parent_name: parentName.trim(),
        parent_id: this.generateParentId(parentName),
        discovery_method: ['wikipedia'],
        discovery_confidence: 0.75, // Wikipedia is generally reliable but not authoritative
        subsidiary_brands: subsidiaryMatch ? this.parseSubsidiaries(subsidiaryMatch[1]) : [],
      };
    } catch (error) {
      console.error('Wikipedia scraping error:', error);
      return null;
    }
  }
  
  /**
   * Scrape SEC EDGAR for public company ownership
   */
  private async scrapeSECFilings(brandName: string): Promise<Partial<ParentCompanyData> | null> {
    try {
      // SEC Company Search API
      const searchUrl = `https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&company=${encodeURIComponent(brandName)}&type=&dateb=&owner=exclude&count=1&output=json`;
      
      const resp = await fetch(searchUrl, {
        headers: {
          'User-Agent': 'ReRoute Brand Intelligence research@reroute.ai',
        },
      });
      
      if (!resp.ok) return null;
      
      const data = await resp.json();
      
      // If company has SEC filings, it's likely the parent OR a subsidiary
      // We need to check 10-K filings for "subsidiaries" section
      
      const cik = data?.cik;
      if (!cik) return null;
      
      // Get latest 10-K filing
      const filingsUrl = `https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=${cik}&type=10-K&count=1&output=json`;
      const filingsResp = await fetch(filingsUrl, {
        headers: {
          'User-Agent': 'ReRoute Brand Intelligence research@reroute.ai',
        },
      });
      
      if (!filingsResp.ok) return null;
      
      const filingsData = await filingsResp.json();
      const companyName = data?.name || brandName;
      
      return {
        parent_name: companyName,
        parent_id: this.generateParentId(companyName),
        legal_name: companyName,
        ticker_symbol: data?.ticker || undefined,
        is_public_company: true,
        discovery_method: ['sec_filing'],
        discovery_confidence: 0.95, // SEC data is highly authoritative
      };
    } catch (error) {
      console.error('SEC scraping error:', error);
      return null;
    }
  }
  
  /**
   * Scrape official brand website for parent company info
   */
  private async scrapeOfficialWebsite(brandName: string): Promise<Partial<ParentCompanyData> | null> {
    try {
      // First, search for the brand's official website
      // This would use a search API or website database
      // For now, we'll attempt to construct likely URLs
      
      const domain = this.guessBrandDomain(brandName);
      const aboutUrl = `https://${domain}/about`;
      
      // This would use Cloudflare Browser to scrape the about page
      // Looking for "parent company", "owned by", etc.
      
      // Placeholder - actual implementation in cloudflare-browser-scraper.ts
      return null;
    } catch (error) {
      console.error('Website scraping error:', error);
      return null;
    }
  }
  
  /**
   * Aggregate results from multiple sources
   */
  private aggregateResults(
    brandName: string,
    results: Partial<ParentCompanyData>[],
    sources: string[],
    methods: string[]
  ): ParentCompanyData {
    // If multiple sources agree on parent company, increase confidence
    const parentNames = results.map(r => r.parent_name).filter(Boolean) as string[];
    const parentCounts = this.countOccurrences(parentNames);
    const mostCommonParent = Object.keys(parentCounts).sort((a, b) => parentCounts[b] - parentCounts[a])[0];
    
    // Calculate confidence based on agreement and source quality
    let confidence = 0;
    const agreementCount = parentCounts[mostCommonParent] || 0;
    
    // Base confidence from agreement
    if (agreementCount === 1) confidence = 0.5;
    else if (agreementCount === 2) confidence = 0.75;
    else if (agreementCount >= 3) confidence = 0.9;
    
    // Boost for SEC data
    if (methods.includes('sec_filing')) confidence = Math.max(confidence, 0.95);
    
    // Find the most complete result
    const bestResult = results.find(r => r.parent_name === mostCommonParent) || results[0];
    
    return {
      parent_id: this.generateParentId(mostCommonParent),
      parent_name: mostCommonParent,
      legal_name: bestResult.legal_name,
      ticker_symbol: bestResult.ticker_symbol,
      headquarters_country: bestResult.headquarters_country,
      website: bestResult.website,
      linkedin_url: bestResult.linkedin_url,
      is_public_company: bestResult.is_public_company || false,
      discovery_method: methods,
      discovery_confidence: confidence,
      discovery_sources: sources,
      subsidiary_brands: bestResult.subsidiary_brands || [],
    };
  }
  
  /**
   * Discover all brands owned by a parent company
   */
  async discoverSubsidiaryBrands(parentName: string): Promise<BrandRelationship[]> {
    const brands: BrandRelationship[] = [];
    
    // Try multiple sources
    const [wikiData, secData] = await Promise.allSettled([
      this.scrapeWikipediaBrandList(parentName),
      this.scrapeSECSubsidiaries(parentName),
    ]);
    
    if (wikiData.status === 'fulfilled' && wikiData.value) {
      brands.push(...wikiData.value);
    }
    
    if (secData.status === 'fulfilled' && secData.value) {
      brands.push(...secData.value);
    }
    
    // Deduplicate by brand name
    return this.deduplicateBrands(brands);
  }
  
  private async scrapeWikipediaBrandList(parentName: string): Promise<BrandRelationship[]> {
    // Similar to scrapeWikipedia but focused on brand lists
    // Would parse "List of X brands" or company page subsidiaries section
    return [];
  }
  
  private async scrapeSECSubsidiaries(parentName: string): Promise<BrandRelationship[]> {
    // Parse SEC Exhibit 21 (Subsidiaries) from 10-K filings
    return [];
  }
  
  /**
   * Utilities
   */
  private generateParentId(parentName: string): string {
    return parentName
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-|-$/g, '');
  }
  
  private guessBrandDomain(brandName: string): string {
    // Simple heuristic - in production would use a domain database
    return `${brandName.toLowerCase().replace(/\s+/g, '')}.com`;
  }
  
  private parseSubsidiaries(text: string): string[] {
    // Parse wikitext links like [[Brand A]], [[Brand B|B]], etc.
    const matches = text.matchAll(/\[\[([^\]|]+)(?:\|[^\]]+)?\]\]/g);
    return Array.from(matches).map(m => m[1].trim());
  }
  
  private countOccurrences(arr: string[]): Record<string, number> {
    return arr.reduce((acc, val) => {
      acc[val] = (acc[val] || 0) + 1;
      return acc;
    }, {} as Record<string, number>);
  }
  
  private deduplicateBrands(brands: BrandRelationship[]): BrandRelationship[] {
    const seen = new Set<string>();
    return brands.filter(b => {
      const key = b.brand_name.toLowerCase();
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    });
  }
}

/**
 * Database operations for parent companies
 */
export class ParentCompanyRepository {
  constructor(private db: any) {}
  
  async upsertParentCompany(data: ParentCompanyData): Promise<void> {
    await this.db.run(
      `INSERT INTO parent_companies (
        parent_id, parent_name, legal_name, ticker_symbol, headquarters_country,
        website, linkedin_url, is_public_company, discovery_method, discovery_confidence,
        discovery_sources, total_brands, last_verified_at, verification_status
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, 'unverified')
      ON CONFLICT(parent_id) DO UPDATE SET
        parent_name = excluded.parent_name,
        legal_name = excluded.legal_name,
        ticker_symbol = excluded.ticker_symbol,
        headquarters_country = excluded.headquarters_country,
        website = excluded.website,
        linkedin_url = excluded.linkedin_url,
        is_public_company = excluded.is_public_company,
        discovery_method = excluded.discovery_method,
        discovery_confidence = excluded.discovery_confidence,
        discovery_sources = excluded.discovery_sources,
        last_verified_at = CURRENT_TIMESTAMP,
        updated_at = CURRENT_TIMESTAMP`,
      data.parent_id,
      data.parent_name,
      data.legal_name,
      data.ticker_symbol,
      data.headquarters_country,
      data.website,
      data.linkedin_url,
      data.is_public_company ? 1 : 0,
      JSON.stringify(data.discovery_method),
      data.discovery_confidence,
      JSON.stringify(data.discovery_sources),
      data.subsidiary_brands.length
    );
  }
  
  async linkBrandToParent(
    brandId: string,
    parentId: string,
    ownershipPct: number,
    discoveryMethod: string,
    confidence: number,
    sources: string[]
  ): Promise<void> {
    await this.db.run(
      `INSERT INTO brand_parent_relationships (
        brand_id, parent_id, ownership_pct, discovery_method,
        discovery_confidence, discovery_sources
      ) VALUES (?, ?, ?, ?, ?, ?)
      ON CONFLICT(brand_id, parent_id) DO UPDATE SET
        ownership_pct = excluded.ownership_pct,
        discovery_confidence = excluded.discovery_confidence,
        discovery_sources = excluded.discovery_sources,
        updated_at = CURRENT_TIMESTAMP`,
      brandId,
      parentId,
      ownershipPct,
      discoveryMethod,
      confidence,
      JSON.stringify(sources)
    );
  }
  
  async getParentCompany(parentId: string): Promise<any> {
    return await this.db.get(
      'SELECT * FROM parent_companies WHERE parent_id = ?',
      parentId
    );
  }
  
  async getBrandHierarchy(brandId: string): Promise<any> {
    return await this.db.get(
      `SELECT pc.*, bpr.ownership_pct, bpr.discovery_confidence
       FROM brand_parent_relationships bpr
       JOIN parent_companies pc ON bpr.parent_id = pc.parent_id
       WHERE bpr.brand_id = ?
       ORDER BY bpr.discovery_confidence DESC
       LIMIT 1`,
      brandId
    );
  }
  
  async getAllBrandsForParent(parentId: string): Promise<any[]> {
    return await this.db.all(
      `SELECT b.*, bpr.ownership_pct, bpr.discovery_confidence
       FROM brands b
       JOIN brand_parent_relationships bpr ON b.brand_id = bpr.brand_id
       WHERE bpr.parent_id = ?
       ORDER BY b.estimated_revenue_cents DESC`,
      parentId
    );
  }
}
