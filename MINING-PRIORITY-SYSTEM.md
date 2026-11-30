# Mining Priority System - Focus on NEW Discovery

**Date:** 2026-11-30  
**Problem:** Wasting CPU re-evaluating 107K known brands  
**Solution:** Priority queue focused on NEW discovery + change tracking

---

## 🎯 CORRECT PRIORITIES

### 1. NEW BRAND DISCOVERY (Highest Priority)
**Goal:** Find brands we DON'T have yet

**Current:** 107,000 brands  
**Market:** ~500K-1M total brands on Amazon  
**Gap:** 393K-893K brands to discover!

**Method:**
- Scrape Amazon category trees
- Parse "Brand" facet filters
- Monitor new seller storefronts
- Track Brand Registry additions
- Watch trending products

**Queue:** `new_brand_discovery` (never evaluated)

---

### 2. CHANGE TRACKING (Existing Brands)
**Goal:** Track what CHANGED, not re-mine everything

#### A. New Sellers (High Priority)
- Brand has 5 sellers → now has 7 sellers? Flag it!
- New unauthorized reseller detected
- MAP violator joined

**Method:**
- Quick seller count check (fast)
- Only deep-mine if count changed
- Track seller IDs, not full profiles

**Queue:** `seller_changes` (check daily)

#### B. Buy Box Winners (High Priority)
- Who won buy box today?
- Did it flip from authorized → unauthorized?
- Price changes triggering violations

**Method:**
- 15-minute buy box checks (light)
- Only flag when winner changes
- Track price + seller ID

**Queue:** `buybox_monitoring` (check every 15min)

#### C. Monthly Sales Tracking (Medium Priority)
- BSR changed significantly?
- Revenue estimate shifted?
- Seasonal spike detected?

**Method:**
- Daily BSR snapshot (1 field)
- Only recalculate if BSR moved >20%
- Monthly revenue aggregation

**Queue:** `sales_tracking` (check daily)

#### D. New ASINs (Lower Priority)
- Brand had 50 ASINs → now 51?
- New product launch detected

**Method:**
- Quick ASIN count check
- Only enumerate if count increased
- Weekly deep scans

**Queue:** `new_asins` (check weekly)

---

### 3. DATA QUALITY (Ongoing)
**Goal:** Fix duplicates, false labels, bad data

#### A. Duplicate Detection
- Same product, different ASINs
- Merged listings
- Variation hell

**Method:**
- Title + image similarity
- UPC/EAN matching
- Parent ASIN consolidation

**Queue:** `deduplication` (batch weekly)

#### B. False Labeling
- ASIN labeled "Nike" but actually generic
- Brand name in title ≠ actual brand
- Private label masquerading

**Method:**
- Title parsing verification
- Brand Registry cross-check
- Image analysis (logo detection)

**Queue:** `quality_check` (batch weekly)

---

## 📊 PRIORITY QUEUE SYSTEM

### Queue Priority (Highest → Lowest)

```
1. new_brand_discovery        (NEW brands we don't have)
2. seller_changes              (New sellers on existing brands)
3. buybox_monitoring           (Buy box flips)
4. sales_tracking              (Revenue changes)
5. new_asins                   (New products for existing brands)
6. deduplication               (Fix data quality)
7. quality_check               (Verify labels)
8. full_re_evaluation          (Complete re-mine, LOWEST priority)
```

### Smart Re-Evaluation Schedule

**Last evaluated:**
- <1 week ago → Skip (bottom of queue)
- 1-4 weeks ago → Low priority (only if signals detected)
- 1-3 months ago → Medium priority
- 3-6 months ago → High priority
- >6 months ago → Top priority
- Never evaluated → HIGHEST priority

---

## 🧠 SMART MINING LOGIC

### Before Re-Mining a Brand:

```python
def should_mine_brand(brand_id):
    """Decide if we should spend CPU on this brand"""
    
    # Check last evaluation
    last_eval = get_last_evaluation(brand_id)
    
    if last_eval is None:
        return Priority.HIGHEST  # Never evaluated!
    
    days_since = (now - last_eval).days
    
    # Recently evaluated? Skip unless signals detected
    if days_since < 7:
        # Only re-mine if change signals detected
        if has_new_sellers(brand_id):
            return Priority.HIGH
        if buybox_flipped(brand_id):
            return Priority.HIGH
        if bsr_spiked(brand_id):
            return Priority.MEDIUM
        
        return Priority.SKIP  # Bottom of queue
    
    # Schedule based on age
    if days_since < 30:
        return Priority.LOW
    elif days_since < 90:
        return Priority.MEDIUM
    elif days_since < 180:
        return Priority.HIGH
    else:
        return Priority.HIGHEST  # Stale data, needs refresh
```

---

## 🎯 NEW BRAND DISCOVERY METHODS

### Method 1: Category Tree Scraping
**Coverage:** ~80% of brands

```
Scan Amazon category pages
  → Extract "Brand" facet
  → Check if brand in DB
  → If not: Add to new_brand_discovery queue
```

**Cost:** Very cheap (HTML parsing)  
**Speed:** 1000s of brands/hour  
**Priority:** Run continuously

### Method 2: Seller Storefront Monitoring
**Coverage:** Catch new sellers + their brands

```
Track all sellers
  → Visit seller storefront
  → Parse brand list
  → Check if brands in DB
  → New brands → discovery queue
```

**Cost:** Moderate (scraping)  
**Speed:** 100s of brands/hour  
**Priority:** Daily scans

### Method 3: Brand Registry Monitoring
**Coverage:** Official brands only

```
Monitor Amazon Brand Registry
  → New brand registered?
  → Add to discovery queue
```

**Cost:** Very cheap (API)  
**Speed:** Real-time  
**Priority:** Daily checks

### Method 4: "Customers Also Viewed" Mining
**Coverage:** Related product discovery

```
For each known ASIN
  → Parse "Customers also viewed"
  → Extract brands from those ASINs
  → New brands → discovery queue
```

**Cost:** Moderate  
**Speed:** 100s of brands/hour  
**Priority:** Background task

---

## 📊 RESOURCE ALLOCATION

### Where to Spend CPU:

```
NEW Brand Discovery:        60% of resources
  → Finding the 393K-893K brands we're missing
  
Change Tracking:            30% of resources
  → Sellers, buy box, sales on existing 107K brands
  
Data Quality:               8% of resources
  → Dedup, verification, cleanup
  
Full Re-Evaluation:         2% of resources
  → Only for stale brands (>6mo old)
```

---

## 🔧 IMPLEMENTATION: Smart Discovery Worker

### Worker: `brand-discovery`

```typescript
export default {
  async scheduled(event: ScheduledEvent, env: Env) {
    // 1. NEW BRAND DISCOVERY (60% of time)
    const categoryBrands = await scrapeCategoryBrands(env);
    for (const brand of categoryBrands) {
      const exists = await env.DB.prepare(
        'SELECT id FROM brands WHERE name = ?'
      ).bind(brand).first();
      
      if (!exists) {
        // NEW BRAND! Top priority
        await env.DISCOVERY_QUEUE.send({
          type: 'new_brand',
          brand_name: brand,
          priority: 1,
          discovered_at: new Date().toISOString()
        });
      }
    }
    
    // 2. CHANGE SIGNALS (30% of time)
    const brandsToCheck = await env.DB.prepare(`
      SELECT id, name, last_seller_count, last_checked_at
      FROM brands
      WHERE last_checked_at < datetime('now', '-1 day')
      ORDER BY last_checked_at ASC
      LIMIT 100
    `).all();
    
    for (const brand of brandsToCheck.results) {
      // Quick check: did seller count change?
      const currentCount = await getSellerCount(brand.name);
      
      if (currentCount !== brand.last_seller_count) {
        // Seller changed! Track it
        await env.DISCOVERY_QUEUE.send({
          type: 'seller_change',
          brand_id: brand.id,
          old_count: brand.last_seller_count,
          new_count: currentCount,
          priority: 2
        });
      }
      
      // Update last_checked timestamp (cheap)
      await env.DB.prepare(`
        UPDATE brands 
        SET last_checked_at = ?, last_seller_count = ?
        WHERE id = ?
      `).bind(new Date().toISOString(), currentCount, brand.id).run();
    }
    
    // 3. SKIP recently-evaluated brands
    // They're at the bottom of the queue already
  }
}
```

---

## 📊 METRICS THAT MATTER

### Track These:

**Discovery Metrics:**
- ✅ NEW brands found/day
- ✅ NEW sellers found/day
- ✅ NEW ASINs found/day
- ✅ Buy box flips detected/day
- ✅ Revenue changes detected/day

**Efficiency Metrics:**
- ✅ CPU spent on NEW discovery vs re-mining
- ✅ Brands checked vs brands deep-mined
- ✅ Change detection hit rate

**Coverage Metrics:**
- ✅ Total brands: 107K → target 500K
- ✅ % brands checked in last 24h
- ✅ % brands fully evaluated in last 30d

---

## 🎯 WHAT TO BUILD NEXT

### 1. Discovery Queue System (Priority)
```sql
CREATE TABLE discovery_queue (
  id INTEGER PRIMARY KEY,
  task_type TEXT,              -- 'new_brand', 'seller_change', 'buybox_flip', etc
  brand_id INTEGER,
  brand_name TEXT,
  priority INTEGER,            -- 1=highest, 10=lowest
  signals JSONB,               -- Change signals that triggered this
  created_at TIMESTAMP,
  claimed_at TIMESTAMP,
  completed_at TIMESTAMP
);

CREATE INDEX idx_queue_priority ON discovery_queue(priority, created_at)
  WHERE completed_at IS NULL;
```

### 2. Brand Evaluation Tracking
```sql
ALTER TABLE brands ADD COLUMN last_evaluated_at TIMESTAMP;
ALTER TABLE brands ADD COLUMN last_seller_count INTEGER;
ALTER TABLE brands ADD COLUMN last_asin_count INTEGER;
ALTER TABLE brands ADD COLUMN last_bsr_check TIMESTAMP;
ALTER TABLE brands ADD COLUMN evaluation_priority INTEGER DEFAULT 5;

-- Never evaluated brands = highest priority
UPDATE brands SET evaluation_priority = 1 WHERE last_evaluated_at IS NULL;
```

### 3. Change Detection System
```sql
CREATE TABLE brand_changes (
  id INTEGER PRIMARY KEY,
  brand_id INTEGER,
  change_type TEXT,            -- 'new_seller', 'buybox_flip', 'revenue_spike'
  old_value TEXT,
  new_value TEXT,
  detected_at TIMESTAMP,
  investigated_at TIMESTAMP
);
```

---

## 🚀 IMMEDIATE ACTIONS

### Priority 1: Stop Re-Mining Known Brands
- Modify workers to check last_evaluated_at
- Skip brands evaluated <7 days ago
- Focus on never-evaluated brands

### Priority 2: Build Category Scraper
- Scrape Amazon category pages
- Extract brand facets
- Find NEW brands we don't have
- Target: 1000+ new brands/day

### Priority 3: Implement Change Detection
- Quick seller count checks
- Buy box monitoring (15min)
- Only deep-mine on change signals

### Priority 4: Resource Reallocation
- 60% CPU → NEW brand discovery
- 30% CPU → Change tracking
- 10% CPU → Everything else

---

## 📝 SUMMARY

**Problem:** Wasting CPU re-evaluating 107K brands we already know

**Solution:**
1. Focus on finding NEW brands (393K-893K to discover)
2. Track CHANGES in existing brands (sellers, buy box, sales)
3. Only re-mine when signals detected or data is stale (>30d)
4. Put recently-evaluated brands at BOTTOM of queue

**Result:**
- 10x more efficient resource usage
- Discover new brands faster
- Track changes in real-time
- Stop wasting CPU on unchanging data

---

**Next Step:** Build the smart discovery queue system?
