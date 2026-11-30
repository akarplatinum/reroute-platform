# Entity Resolution & Relationship Mapping - The Real System

**Key Insight:** Brands don't exist in isolation. They're owned by parent companies, distributed through networks, and connected through corporate hierarchies.

**The Goal:** Map the entire ecosystem so we can create ONE account per parent company, track ALL their brands, and see the full distributor/reseller network.

---

## 🎯 THE REAL PROBLEM

### Current (Wrong): Flat Brand List
```
Brand: Nike
Brand: Jordan
Brand: Converse
Brand: Hurley
Brand: Cole Haan
```
❌ 5 separate brands, no connection
❌ Can't see they're all Nike Inc.
❌ Can't track corporate-level patterns
❌ Wrong account structure

### Correct: Corporate Hierarchy
```
Nike Inc. (Parent Company)
  └── Nike (Brand)
      ├── Air Jordan (Product Line)
      └── Nike SB (Product Line)
  └── Jordan (Brand - subsidiary)
  └── Converse (Brand - acquired)
  └── Hurley (Brand - acquired, sold 2019)
  └── Cole Haan (Brand - sold 2012)
```
✅ One parent company = one account
✅ Track all subsidiaries
✅ Understand corporate structure
✅ See acquisition history

---

## 🏢 ENTITY TYPES

### 1. Parent Companies (Ultimate Owners)
- Procter & Gamble
- Unilever
- Nestlé
- Nike Inc.
- VF Corporation

**Key Fields:**
- Corporate name
- Stock ticker
- Headquarters
- Annual revenue
- Number of brands owned

### 2. Subsidiaries (Owned Entities)
- Gillette (owned by P&G)
- Dove (owned by Unilever)
- Nespresso (owned by Nestlé)
- The North Face (owned by VF Corp)

**Key Fields:**
- Parent company ID
- Acquisition date
- Ownership percentage
- Operating independently?

### 3. Brands (Consumer-Facing)
- Gillette
- Dove
- Nespresso
- The North Face

**Key Fields:**
- Owner (parent or subsidiary)
- Brand category
- Market position
- Target demographic

### 4. Product Lines (Under Brands)
- Gillette Fusion
- Dove Men+Care
- Nespresso Vertuo
- North Face Summit Series

### 5. Distributors (Authorized Resellers)
- Wholesale networks
- Regional distributors
- Authorized retailers
- Official resellers

**Key Fields:**
- Territory
- Brands carried
- Authorization level
- Contract terms

### 6. Sellers (Individual Merchants)
- Amazon sellers
- eBay sellers
- Independent retailers
- Unauthorized resellers

**Key Fields:**
- Authorization status
- Brands sold
- Distributor relationships
- Violation history

---

## 🕸️ RELATIONSHIP GRAPH

### The Complete Ecosystem

```
Procter & Gamble (NYSE: PG)
  │
  ├─→ Gillette (Subsidiary, acquired 2005)
  │     │
  │     ├─→ Gillette Fusion (Product Line)
  │     │     ├─→ ASIN B001234... (Product)
  │     │     └─→ ASIN B002345... (Product)
  │     │
  │     └─→ Gillette SkinGuard (Product Line)
  │           └─→ ASIN B003456... (Product)
  │
  ├─→ Tide (Brand)
  │     └─→ Tide PODS (Product Line)
  │
  ├─→ Pampers (Brand)
  │
  └─→ Crest (Brand)

Authorized Distributors:
  ├─→ P&G Professional (Direct)
  ├─→ Essendant (Wholesale)
  └─→ United Stationers (Wholesale)
       └─→ Authorized Retailers
            ├─→ Target
            ├─→ Walmart
            └─→ CVS

Unauthorized Sellers:
  ├─→ Seller XYZ123 (Buy box hijacker)
  ├─→ Seller ABC789 (MAP violator)
  └─→ Seller DEF456 (Counterfeit suspect)
```

---

## 📊 SCHEMA: Corporate Hierarchy

### Parent Companies Table

```sql
CREATE TABLE parent_companies (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  legal_name TEXT,
  stock_ticker TEXT,
  exchange TEXT,  -- NYSE, NASDAQ, private
  
  -- Corporate info
  headquarters_country TEXT,
  headquarters_city TEXT,
  founded_year INTEGER,
  
  -- Scale
  annual_revenue_usd BIGINT,
  employee_count INTEGER,
  brands_owned_count INTEGER,
  
  -- Contact
  website TEXT,
  investor_relations_email TEXT,
  
  -- ReRoute relationship
  account_created BOOLEAN DEFAULT 0,
  account_id TEXT,
  contract_tier TEXT,  -- enterprise, mid-market, smb
  
  -- Discovery
  discovered_at TIMESTAMP,
  discovered_via TEXT,
  verified BOOLEAN DEFAULT 0,
  
  UNIQUE(name)
);

CREATE INDEX idx_parent_ticker ON parent_companies(stock_ticker);
CREATE INDEX idx_parent_account ON parent_companies(account_id);
```

### Subsidiaries Table

```sql
CREATE TABLE subsidiaries (
  id INTEGER PRIMARY KEY,
  parent_company_id INTEGER NOT NULL,
  name TEXT NOT NULL,
  legal_name TEXT,
  
  -- Ownership
  acquisition_date DATE,
  acquisition_price_usd BIGINT,
  ownership_percentage REAL DEFAULT 100.0,
  operating_independently BOOLEAN DEFAULT 0,
  
  -- Status
  status TEXT CHECK (status IN ('active', 'sold', 'merged', 'closed')),
  sold_date DATE,
  sold_to_company_id INTEGER,
  
  -- Brands under this subsidiary
  brands_count INTEGER DEFAULT 0,
  
  discovered_at TIMESTAMP,
  verified BOOLEAN DEFAULT 0,
  
  FOREIGN KEY (parent_company_id) REFERENCES parent_companies(id),
  FOREIGN KEY (sold_to_company_id) REFERENCES parent_companies(id)
);

CREATE INDEX idx_subsidiary_parent ON subsidiaries(parent_company_id);
CREATE INDEX idx_subsidiary_status ON subsidiaries(status);
```

### Updated Brands Table

```sql
-- Add corporate hierarchy to brands
ALTER TABLE brands ADD COLUMN parent_company_id INTEGER;
ALTER TABLE brands ADD COLUMN subsidiary_id INTEGER;
ALTER TABLE brands ADD COLUMN ownership_verified BOOLEAN DEFAULT 0;
ALTER TABLE brands ADD COLUMN ownership_confidence REAL;  -- 0.0-1.0
ALTER TABLE brands ADD COLUMN ownership_source TEXT;      -- 'brand_registry', 'corporate_site', 'manual', 'inferred'

CREATE INDEX idx_brands_parent ON brands(parent_company_id);
CREATE INDEX idx_brands_subsidiary ON brands(subsidiary_id);
CREATE INDEX idx_brands_ownership ON brands(ownership_verified, ownership_confidence DESC);
```

### Distributors Table

```sql
CREATE TABLE distributors (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  
  -- Type
  distributor_type TEXT CHECK (distributor_type IN (
    'manufacturer_direct',
    'wholesale',
    'regional',
    'authorized_retail',
    'online_retailer'
  )),
  
  -- Territory
  territory_country TEXT,
  territory_region TEXT,
  territory_exclusive BOOLEAN DEFAULT 0,
  
  -- Relationships
  parent_companies TEXT,  -- JSON array of parent_company_ids
  brands_authorized TEXT, -- JSON array of brand_ids
  
  -- Authorization
  authorization_level TEXT CHECK (authorization_level IN (
    'tier_1_direct',
    'tier_2_wholesale',
    'tier_3_retail',
    'unauthorized'
  )),
  
  -- Contact
  website TEXT,
  contact_email TEXT,
  
  discovered_at TIMESTAMP,
  verified BOOLEAN DEFAULT 0
);

CREATE INDEX idx_distributor_type ON distributors(distributor_type);
CREATE INDEX idx_distributor_territory ON distributors(territory_country, territory_region);
```

### Seller Relationships Table

```sql
CREATE TABLE seller_relationships (
  id INTEGER PRIMARY KEY,
  seller_id TEXT NOT NULL,
  
  -- Who they're connected to
  distributor_id INTEGER,
  parent_company_id INTEGER,
  brand_id INTEGER,
  
  -- Relationship type
  relationship_type TEXT CHECK (relationship_type IN (
    'authorized_direct',      -- Authorized by parent company
    'authorized_distributor', -- Authorized through distributor
    'unauthorized',           -- No authorization found
    'suspected_counterfeit',  -- Fake products
    'suspected_gray_market'   -- Real products, wrong channel
  )),
  
  -- Evidence
  authorization_evidence TEXT,  -- Link to authorization document
  relationship_confidence REAL, -- 0.0-1.0
  detected_via TEXT,            -- How we found this relationship
  
  -- Status
  relationship_status TEXT CHECK (relationship_status IN (
    'active',
    'suspended',
    'terminated'
  )),
  
  first_seen TIMESTAMP,
  last_verified TIMESTAMP,
  
  FOREIGN KEY (distributor_id) REFERENCES distributors(id),
  FOREIGN KEY (parent_company_id) REFERENCES parent_companies(id),
  FOREIGN KEY (brand_id) REFERENCES brands(id)
);

CREATE INDEX idx_seller_rel_seller ON seller_relationships(seller_id);
CREATE INDEX idx_seller_rel_type ON seller_relationships(relationship_type);
CREATE INDEX idx_seller_rel_parent ON seller_relationships(parent_company_id);
```

---

## 🧠 ENTITY RESOLUTION SYSTEM

### Challenge: Same Entity, Different Names

**Example:**
- "Procter & Gamble"
- "P&G"
- "The Procter & Gamble Company"
- "Procter and Gamble Co."
- "PG"

All the same company!

### Solution: Entity Resolution Pipeline

```typescript
interface EntityCandidate {
  name: string;
  confidence: number;
  source: string;
}

async function resolveParentCompany(brandName: string): Promise<EntityCandidate[]> {
  const candidates: EntityCandidate[] = [];
  
  // 1. Check Amazon Brand Registry (highest confidence)
  const registryData = await checkBrandRegistry(brandName);
  if (registryData?.parent_company) {
    candidates.push({
      name: registryData.parent_company,
      confidence: 0.95,
      source: 'brand_registry'
    });
  }
  
  // 2. Check brand's official website (high confidence)
  const website = await getBrandWebsite(brandName);
  if (website) {
    const parentFromSite = await scrapeParentCompany(website);
    if (parentFromSite) {
      candidates.push({
        name: parentFromSite,
        confidence: 0.90,
        source: 'official_website'
      });
    }
  }
  
  // 3. Check corporate databases (medium-high confidence)
  const crunchbaseData = await checkCrunchbase(brandName);
  if (crunchbaseData?.parent_organization) {
    candidates.push({
      name: crunchbaseData.parent_organization,
      confidence: 0.85,
      source: 'crunchbase'
    });
  }
  
  // 4. Check Wikipedia (medium confidence)
  const wikiData = await checkWikipedia(brandName);
  if (wikiData?.owner) {
    candidates.push({
      name: wikiData.owner,
      confidence: 0.75,
      source: 'wikipedia'
    });
  }
  
  // 5. NLP pattern matching on product descriptions (low confidence)
  const inferredParent = await inferFromProductDescriptions(brandName);
  if (inferredParent) {
    candidates.push({
      name: inferredParent,
      confidence: 0.50,
      source: 'inferred'
    });
  }
  
  // Deduplicate and normalize
  return deduplicateEntities(candidates);
}

function deduplicateEntities(candidates: EntityCandidate[]): EntityCandidate[] {
  // Normalize company names
  const normalized = candidates.map(c => ({
    ...c,
    normalizedName: normalizeCompanyName(c.name)
  }));
  
  // Group by normalized name, keep highest confidence
  const groups = groupBy(normalized, 'normalizedName');
  
  return Object.values(groups).map(group => {
    const best = maxBy(group, 'confidence');
    return {
      name: best.name,
      confidence: best.confidence,
      source: best.source
    };
  });
}

function normalizeCompanyName(name: string): string {
  return name
    .toLowerCase()
    .replace(/\b(inc|corp|corporation|company|co|llc|ltd|limited)\b\.?/g, '')
    .replace(/[^\w\s]/g, '')
    .replace(/\s+/g, ' ')
    .trim();
}
```

---

## 🔍 DISCOVERY METHODS

### Method 1: Brand Registry Mining (Highest Confidence)

Amazon Brand Registry links brands to parent companies:

```typescript
async function mineBrandRegistry() {
  // For each brand we know
  for (const brand of brands) {
    const registryData = await lookupBrandRegistry(brand.name);
    
    if (registryData) {
      await upsertParentCompany({
        name: registryData.legal_entity,
        source: 'brand_registry',
        verified: true
      });
      
      await linkBrandToParent(brand.id, parentCompany.id, {
        confidence: 0.95,
        source: 'brand_registry'
      });
    }
  }
}
```

### Method 2: Corporate Website Scraping

```typescript
async function scrapeParentFromWebsite(brandName: string) {
  const website = await getBrandWebsite(brandName);
  if (!website) return null;
  
  // Look for common patterns
  const html = await fetchPage(website + '/about');
  
  // Pattern 1: "X is a subsidiary of Y"
  const subsidiaryMatch = html.match(
    /(?:is a|owned by|subsidiary of)\s+([A-Z][A-Za-z\s&,]+(?:Inc|Corp|Company))/i
  );
  
  // Pattern 2: Copyright footer
  const copyrightMatch = html.match(
    /©\s*\d{4}\s+([A-Z][A-Za-z\s&,]+(?:Inc|Corp|Company))/i
  );
  
  // Pattern 3: Meta tags
  const organizationMeta = extractMetaTag(html, 'og:site_name');
  
  return {
    subsidiary: subsidiaryMatch?.[1],
    copyright: copyrightMatch?.[1],
    meta: organizationMeta,
    confidence: subsidiaryMatch ? 0.90 : 0.70
  };
}
```

### Method 3: Product Description NLP

```typescript
async function inferParentFromProducts(brandName: string) {
  // Get sample product descriptions
  const products = await db.query(`
    SELECT title, description 
    FROM asins 
    WHERE brand_name = ?
    LIMIT 100
  `, [brandName]);
  
  // Look for patterns like:
  // "Made by X Company"
  // "A Y Brand"
  // "From the makers of Z"
  
  const patterns = [
    /made by\s+([A-Z][A-Za-z\s&,]+)/i,
    /from\s+([A-Z][A-Za-z\s&,]+(?:Inc|Corp))/i,
    /a\s+([A-Z][A-Za-z\s&,]+)\s+brand/i
  ];
  
  const mentions: Record<string, number> = {};
  
  for (const product of products) {
    const text = product.title + ' ' + product.description;
    
    for (const pattern of patterns) {
      const match = text.match(pattern);
      if (match) {
        const company = normalizeCompanyName(match[1]);
        mentions[company] = (mentions[company] || 0) + 1;
      }
    }
  }
  
  // Most mentioned company is likely the parent
  const topMention = Object.entries(mentions)
    .sort((a, b) => b[1] - a[1])[0];
  
  if (topMention && topMention[1] >= 5) {
    return {
      parent: topMention[0],
      confidence: Math.min(0.50 + (topMention[1] / 100), 0.80),
      evidence: `Mentioned in ${topMention[1]} product descriptions`
    };
  }
  
  return null;
}
```

### Method 4: Cross-Reference External Databases

```typescript
async function enrichFromExternalSources(brandName: string) {
  const sources = await Promise.allSettled([
    checkCrunchbase(brandName),
    checkWikipedia(brandName),
    checkLinkedIn(brandName),
    checkSEC_Edgar(brandName),  // For public companies
    checkDnB(brandName)          // Dun & Bradstreet
  ]);
  
  const results = sources
    .filter(s => s.status === 'fulfilled')
    .map(s => s.value)
    .filter(Boolean);
  
  return {
    parent: findConsensus(results, 'parent_company'),
    confidence: calculateConsensusConfidence(results),
    sources: results.map(r => r.source)
  };
}
```

---

## 🎯 ACCOUNT CREATION STRATEGY

### Current (Wrong): One Account Per Brand

```
Account: Gillette
  Brands: [Gillette]
  Revenue: $500K/mo

Account: Tide  
  Brands: [Tide]
  Revenue: $800K/mo

Account: Pampers
  Brands: [Pampers]
  Revenue: $1.2M/mo
```

❌ 3 separate accounts
❌ P&G has to manage 3 logins
❌ Can't see corporate-level patterns
❌ Harder to sell enterprise deals

### Correct: One Account Per Parent Company

```
Account: Procter & Gamble
  Parent Company: Procter & Gamble (NYSE: PG)
  Brands: [Gillette, Tide, Pampers, Crest, Bounty, ...]
  Total Revenue Tracked: $15.2M/mo
  Contract Tier: Enterprise
  Price: $25K/mo
  
  Brand Breakdown:
    - Gillette: $500K/mo, 23 sellers, 4 violations
    - Tide: $800K/mo, 31 sellers, 7 violations
    - Pampers: $1.2M/mo, 45 sellers, 12 violations
    - ... (45 more brands)
```

✅ One account for entire corporation
✅ See all brands in one dashboard
✅ Corporate-level insights
✅ Higher contract value
✅ Easier to manage

---

## 📊 CORPORATE DASHBOARD

### Parent Company View

```
┌────────────────────────────────────────────────────────────┐
│  Procter & Gamble                        NYSE: PG          │
│  48 Brands | 2,847 ASINs | $15.2M/mo Tracked              │
├────────────────────────────────────────────────────────────┤
│                                                             │
│  BRAND PORTFOLIO                                            │
│  ┌──────────────┬─────────┬─────────┬────────────┐        │
│  │ Brand        │ Revenue │ Sellers │ Violations │        │
│  ├──────────────┼─────────┼─────────┼────────────┤        │
│  │ Gillette     │ $500K   │ 23      │ 4          │        │
│  │ Tide         │ $800K   │ 31      │ 7          │        │
│  │ Pampers      │ $1.2M   │ 45      │ 12         │        │
│  │ Crest        │ $650K   │ 19      │ 3          │        │
│  └──────────────┴─────────┴─────────┴────────────┘        │
│                                                             │
│  DISTRIBUTOR NETWORK                                        │
│  ┌────────────────────────────────────────────┐           │
│  │ Authorized:    P&G Professional            │           │
│  │                Essendant                   │           │
│  │                United Stationers           │           │
│  │                                            │           │
│  │ Unauthorized:  347 sellers detected        │  ⚠️      │
│  └────────────────────────────────────────────┘           │
│                                                             │
│  VIOLATIONS (Last 30 Days)                                 │
│  MAP Violations:    143 incidents                          │
│  Counterfeit:       7 suspected                            │
│  Unauthorized:      89 sellers flagged                     │
│                                                             │
└────────────────────────────────────────────────────────────┘
```

---

## 🚀 IMPLEMENTATION PLAN

### Phase 1: Entity Resolution (Week 1-2)

**Goal:** Map existing 107K brands to parent companies

```typescript
// Worker: entity-resolver
export default {
  async scheduled(event: ScheduledEvent, env: Env) {
    // Get brands without parent companies
    const brands = await env.DB.prepare(`
      SELECT id, name 
      FROM brands 
      WHERE parent_company_id IS NULL
      LIMIT 100
    `).all();
    
    for (const brand of brands.results) {
      // Run entity resolution
      const candidates = await resolveParentCompany(brand.name);
      
      if (candidates.length > 0) {
        const best = candidates[0];
        
        // Create or find parent company
        const parent = await upsertParentCompany(best.name);
        
        // Link brand to parent
        await env.DB.prepare(`
          UPDATE brands 
          SET parent_company_id = ?,
              ownership_confidence = ?,
              ownership_source = ?,
              ownership_verified = ?
          WHERE id = ?
        `).bind(
          parent.id,
          best.confidence,
          best.source,
          best.confidence > 0.90 ? 1 : 0,
          brand.id
        ).run();
      }
    }
  }
}
```

**Timeline:** 107K brands / 100 per hour = ~45 days continuous
**Optimization:** Run 10 workers in parallel = ~5 days

### Phase 2: Hierarchy Building (Week 2-3)

**Goal:** Map subsidiaries and acquisitions

```typescript
async function buildCorporateHierarchy(parentCompanyId: number) {
  const parentCompany = await getParentCompany(parentCompanyId);
  
  // Check for subsidiaries
  const subsidiaries = await fetchSubsidiaries(parentCompany.name);
  
  for (const sub of subsidiaries) {
    await db.query(`
      INSERT INTO subsidiaries (
        parent_company_id,
        name,
        acquisition_date,
        verified
      ) VALUES (?, ?, ?, ?)
    `, [
      parentCompanyId,
      sub.name,
      sub.acquired_date,
      true
    ]);
    
    // Link brands to subsidiary
    await db.query(`
      UPDATE brands 
      SET subsidiary_id = ?
      WHERE parent_company_id = ?
        AND name LIKE ?
    `, [
      subsidiary.id,
      parentCompanyId,
      `%${sub.name}%`
    ]);
  }
}
```

### Phase 3: Distributor Mapping (Week 3-4)

**Goal:** Identify authorized distributor networks

```typescript
async function mapDistributorNetwork(parentCompanyId: number) {
  const parentCompany = await getParentCompany(parentCompanyId);
  
  // Scrape authorized distributor list from corporate site
  const authDistributors = await scrapeAuthorizedDistributors(
    parentCompany.website
  );
  
  for (const dist of authDistributors) {
    const distributor = await upsertDistributor({
      name: dist.name,
      type: dist.type,
      authorization_level: 'tier_1_direct',
      verified: true
    });
    
    // Link to parent company
    await linkDistributorToParent(distributor.id, parentCompanyId);
  }
  
  // Map unauthorized sellers
  const sellers = await getUnauthorizedSellers(parentCompanyId);
  
  for (const seller of sellers) {
    await db.query(`
      INSERT INTO seller_relationships (
        seller_id,
        parent_company_id,
        relationship_type,
        relationship_confidence,
        detected_via
      ) VALUES (?, ?, 'unauthorized', 0.80, 'no_authorization_found')
    `, [seller.id, parentCompanyId]);
  }
}
```

### Phase 4: Account Migration (Week 4)

**Goal:** Consolidate brand accounts into parent company accounts

```typescript
async function consolidateAccounts() {
  // For each parent company with multiple brand accounts
  const parents = await db.query(`
    SELECT pc.id, pc.name, 
           COUNT(DISTINCT b.account_id) as account_count
    FROM parent_companies pc
    JOIN brands b ON b.parent_company_id = pc.id
    WHERE b.account_id IS NOT NULL
    GROUP BY pc.id
    HAVING account_count > 1
  `);
  
  for (const parent of parents) {
    // Create parent company account
    const account = await createEnterpriseAccount({
      company_name: parent.name,
      account_type: 'enterprise',
      tier: 'parent_company'
    });
    
    // Migrate all brand accounts
    await db.query(`
      UPDATE brands
      SET account_id = ?
      WHERE parent_company_id = ?
    `, [account.id, parent.id]);
    
    // Notify customer of consolidation
    await notifyAccountConsolidation(parent.id, account.id);
  }
}
```

---

## 📊 EXPECTED RESULTS

### After Full Implementation:

**Current State:**
- 107,000 brands
- Flat list, no relationships
- One account per brand
- No corporate hierarchy

**New State:**
- 107,000 brands
- ~5,000-10,000 parent companies identified
- ~15,000-20,000 subsidiaries mapped
- ~2,000-3,000 authorized distributors tracked
- One account per parent company (enterprise)
- Full relationship graph

**Account Structure:**
- Enterprise accounts: ~1,000-2,000 (parent companies)
- Mid-market accounts: ~3,000-5,000 (independent brands)
- SMB accounts: ~15,000-20,000 (small brands)

**Value:**
- Higher contract values (consolidate brand spend)
- Better insights (corporate-level view)
- Easier management (one login, all brands)
- Network effects (see distributor patterns)

---

## 🎯 KEY INSIGHT

**You're absolutely right:**

> "Creating a smart way to detect the brand or its parent company is key... that's why the labeling is important for account creation per brand on the company level. You can map out everything if you create it properly."

**This isn't just brand discovery - it's CORPORATE ENTITY RESOLUTION.**

The goal:
1. ✅ Map parent companies → subsidiaries → brands
2. ✅ Track authorized distributor networks
3. ✅ Identify unauthorized seller relationships
4. ✅ Create ONE account per parent company
5. ✅ Build the complete relationship graph

**When you map it correctly, you unlock:**
- Enterprise sales (one deal = all brands)
- Network intelligence (see distributor patterns)
- Corporate-level insights
- Higher contract values
- Better product

Ready to build the entity resolution system?
