# Mining Priority - Triage System

**Key Insight:** Only a fraction of brands have significant revenue/reseller activity, BUT we won't know which ones until we evaluate them.

---

## 🎯 TWO TYPES OF BRANDS

### Type A: Never Evaluated (Unknown Potential)
- **Count:** Could be 393K-893K brands
- **Status:** No data at all
- **Question:** Do they have revenue? Resellers? Activity?
- **Action:** QUICK triage evaluation
- **Priority:** HIGH (we need to know what they are)

### Type B: Evaluated Brands (Known Status)

#### B1: Brands WITH Revenue/Activity
- **Count:** ~20K-30K of our 107K (estimated)
- **Status:** Has resellers, revenue, MAP issues
- **Action:** Track changes (sellers, buy box, revenue)
- **Priority:** HIGHEST (this is where the value is)

#### B2: Brands WITHOUT Revenue/Activity
- **Count:** ~77K-87K of our 107K (estimated)
- **Status:** No resellers, low/no revenue, no activity
- **Action:** Re-check periodically (monthly/quarterly)
- **Priority:** LOW (but not zero - they could grow)

---

## 📊 CORRECTED PRIORITY SYSTEM

### Priority 1: Brands WITH Revenue - Change Tracking
**Who:** Evaluated brands with known revenue/resellers  
**Why:** This is where customers pay us - protect their revenue!  
**What:** Track changes in real-time
- New sellers detected
- Buy box flips
- Revenue changes
- MAP violations

**CPU:** 50% of resources  
**Frequency:** Continuous (sellers: hourly, buy box: 15min)

### Priority 2: Never-Evaluated Brands - Quick Triage
**Who:** Brands we've never looked at  
**Why:** Could be hidden gems with $10M/mo revenue!  
**What:** Fast evaluation to classify them
- Quick revenue check (BSR scrape)
- Seller count
- If revenue >$100K/mo → promote to Priority 1
- If no revenue → demote to Priority 3

**CPU:** 40% of resources  
**Frequency:** One-time triage, then classify

### Priority 3: Brands WITHOUT Revenue - Periodic Re-Check
**Who:** Evaluated brands with no/low revenue  
**Why:** They might grow over time  
**What:** Lightweight checks
- Monthly revenue re-check
- Did they launch new products?
- If revenue increased → promote to Priority 1

**CPU:** 10% of resources  
**Frequency:** Monthly/quarterly

---

## 🧠 TRIAGE WORKFLOW

### Step 1: Quick Evaluation (Never-Evaluated Brands)

```typescript
async function triageBrand(brandName: string) {
  // FAST checks only (< 5 seconds)
  const signals = {
    revenue: await quickRevenueCheck(brandName),    // Sample 1-2 ASINs
    sellerCount: await quickSellerCount(brandName), // Count only
    asinCount: await quickASINCount(brandName),     // Estimate
    hasResellers: null,  // Don't deep-check yet
    mapViolations: null  // Don't deep-check yet
  };
  
  // Classify
  if (signals.revenue > 100000) {  // $100K+/mo
    return {
      classification: 'high_value',
      priority: 1,
      action: 'full_evaluation',
      reason: `$${signals.revenue/1000}K/mo revenue detected`
    };
  }
  
  if (signals.sellerCount > 5) {
    return {
      classification: 'reseller_activity',
      priority: 1,
      action: 'full_evaluation',
      reason: `${signals.sellerCount} sellers detected`
    };
  }
  
  if (signals.revenue < 10000) {  // <$10K/mo
    return {
      classification: 'low_value',
      priority: 3,
      action: 'recheck_monthly',
      reason: 'Low revenue, check back later'
    };
  }
  
  // Medium value - full eval but lower priority
  return {
    classification: 'medium_value',
    priority: 2,
    action: 'full_evaluation',
    reason: 'Moderate signals, needs investigation'
  };
}
```

### Step 2: Full Evaluation (High-Value Brands Only)

Only run expensive operations on brands that passed triage:

```typescript
async function fullEvaluation(brand: Brand) {
  // Now we spend CPU (30-60 seconds)
  const data = {
    allASINs: await enumerateAllASINs(brand),
    allSellers: await getAllSellers(brand),
    buyBoxWinners: await getBuyBoxData(brand),
    revenueEstimate: await calculateFullRevenue(brand),
    mapViolations: await detectViolations(brand)
  };
  
  // Save to DB
  await saveBrandProfile(brand, data);
  
  // Start continuous monitoring
  await addToContinuousTracking(brand);
}
```

---

## 📊 UPDATED RESOURCE ALLOCATION

```
Priority 1: HIGH-VALUE BRANDS (Change Tracking)
  50% CPU → Track changes on ~20K-30K brands with revenue
  - Sellers: Hourly checks
  - Buy box: Every 15 min
  - Revenue: Daily BSR updates
  
Priority 2: TRIAGE NEW BRANDS (Quick Classification)
  40% CPU → Quickly evaluate unknown brands
  - 5-second quick checks
  - Classify: High/medium/low value
  - Promote high-value to Priority 1
  
Priority 3: LOW-VALUE BRANDS (Periodic Re-checks)
  10% CPU → Monthly checks on ~77K-87K inactive brands
  - Revenue re-check
  - Promote if they grew
```

---

## 🎯 WHAT THIS MEANS

### For the 107K Brands We Have:

**Step 1: Classify them all (if not already done)**
```sql
-- Brands that need classification
SELECT COUNT(*) FROM brands 
WHERE revenue_estimate IS NULL 
   OR last_evaluated_at IS NULL;

-- Might be most of the 107K!
```

**Step 2: Triage unknown brands**
- Quick 5-second check per brand
- 107K brands × 5 sec = 148 hours = 6 days continuous
- Classify into high/medium/low value

**Step 3: Focus resources**
- 50% on high-value brands (probably 20K-30K)
- 10% on low-value brands (probably 77K-87K)
- 40% on finding + triaging NEW brands

### For the 393K-893K Brands We DON'T Have:

**Step 1: Discover them**
- Category scraping
- Seller storefronts
- Brand Registry

**Step 2: Quick triage**
- 5-second evaluation
- Classify immediately
- Only deep-mine high-value brands

---

## 📋 DATABASE SCHEMA UPDATES

### Add Classification Fields to Brands Table

```sql
ALTER TABLE brands ADD COLUMN IF NOT EXISTS value_classification TEXT 
  CHECK (value_classification IN ('high_value', 'medium_value', 'low_value', 'unknown'));

ALTER TABLE brands ADD COLUMN IF NOT EXISTS revenue_estimate_monthly_cents INTEGER DEFAULT 0;
ALTER TABLE brands ADD COLUMN IF NOT EXISTS seller_count INTEGER DEFAULT 0;
ALTER TABLE brands ADD COLUMN IF NOT EXISTS asin_count INTEGER DEFAULT 0;
ALTER TABLE brands ADD COLUMN IF NOT EXISTS has_resellers BOOLEAN DEFAULT 0;
ALTER TABLE brands ADD COLUMN IF NOT EXISTS tracking_enabled BOOLEAN DEFAULT 0;

-- Classify existing brands
UPDATE brands 
SET value_classification = CASE
  WHEN revenue_estimate_monthly_cents > 100000 * 100 THEN 'high_value'
  WHEN revenue_estimate_monthly_cents > 10000 * 100 THEN 'medium_value'
  WHEN revenue_estimate_monthly_cents > 0 THEN 'low_value'
  ELSE 'unknown'
END
WHERE value_classification IS NULL;

-- Index for quick filtering
CREATE INDEX idx_brands_classification ON brands(value_classification, tracking_enabled);
```

### Discovery Queue with Classification

```sql
ALTER TABLE discovery_queue ADD COLUMN IF NOT EXISTS value_classification TEXT;

-- Priority based on classification
CREATE INDEX idx_queue_value_priority ON discovery_queue(
  value_classification,
  priority,
  created_at
) WHERE completed_at IS NULL;
```

---

## 🚀 IMPLEMENTATION PLAN

### Phase 1: Classify Existing 107K Brands (Week 1)

**Goal:** Know which brands have revenue/activity

```typescript
// Triage worker
export default {
  async scheduled(event: ScheduledEvent, env: Env) {
    // Get 100 unclassified brands
    const brands = await env.DB.prepare(`
      SELECT id, name 
      FROM brands 
      WHERE value_classification = 'unknown'
         OR value_classification IS NULL
      ORDER BY discovered_at ASC
      LIMIT 100
    `).all();
    
    for (const brand of brands.results) {
      // Quick 5-second triage
      const classification = await triageBrand(brand.name);
      
      await env.DB.prepare(`
        UPDATE brands 
        SET value_classification = ?,
            evaluation_priority = ?,
            last_evaluated_at = ?
        WHERE id = ?
      `).bind(
        classification.classification,
        classification.priority,
        new Date().toISOString(),
        brand.id
      ).run();
      
      // If high-value, queue for full evaluation
      if (classification.priority === 1) {
        await env.DISCOVERY_QUEUE.send({
          type: 'full_evaluation',
          brand_id: brand.id,
          priority: 1
        });
      }
    }
  }
}
```

**Timeline:** 107K brands × 5 sec / 100 brands per run / hourly runs = ~6 days

### Phase 2: Enable Tracking for High-Value Brands (Week 1-2)

```typescript
// Once classified, enable continuous tracking
const highValueBrands = await env.DB.prepare(`
  SELECT id, name 
  FROM brands 
  WHERE value_classification = 'high_value'
    AND tracking_enabled = 0
`).all();

for (const brand of highValueBrands.results) {
  // Enable all tracking
  await enableSellerTracking(brand.id);
  await enableBuyBoxMonitoring(brand.id);
  await enableRevenueTracking(brand.id);
  
  await env.DB.prepare(`
    UPDATE brands SET tracking_enabled = 1 WHERE id = ?
  `).bind(brand.id).run();
}
```

### Phase 3: Discover + Triage New Brands (Ongoing)

```typescript
// Category scraper finds new brands
const newBrands = await scrapeCategoryBrands();

for (const brandName of newBrands) {
  // Check if exists
  const exists = await env.DB.prepare(
    'SELECT id FROM brands WHERE name = ?'
  ).bind(brandName).first();
  
  if (!exists) {
    // NEW brand! Quick triage
    const classification = await triageBrand(brandName);
    
    // Add to DB
    await env.DB.prepare(`
      INSERT INTO brands (name, value_classification, evaluation_priority)
      VALUES (?, ?, ?)
    `).bind(brandName, classification.classification, classification.priority).run();
    
    // Queue full eval if high-value
    if (classification.priority === 1) {
      await env.DISCOVERY_QUEUE.send({
        type: 'full_evaluation',
        brand_name: brandName,
        priority: 1
      });
    }
  }
}
```

---

## 📊 EXPECTED OUTCOMES

### After Triage (107K Existing Brands):

**Estimated Distribution:**
- High-value (revenue >$100K/mo): ~20,000 brands (20%)
- Medium-value (revenue $10K-$100K): ~10,000 brands (10%)
- Low-value (revenue <$10K/mo): ~77,000 brands (70%)

### Resource Allocation After Triage:

```
50% CPU → 20K high-value brands
  - Real-time seller tracking
  - 15-min buy box checks
  - Daily revenue updates
  
40% CPU → New brand discovery + triage
  - Find new brands
  - Quick classification
  - Promote high-value to tracking
  
10% CPU → 77K low-value brands
  - Monthly revenue re-checks
  - Promote if they grow
```

### Month 1 Results:

- ✅ All 107K existing brands classified
- ✅ 20K high-value brands under continuous tracking
- ✅ 10K+ new brands discovered and triaged
- ✅ 50% CPU on brands that actually matter
- ✅ 10x more efficient than before

---

## 🎯 SUMMARY

**You're right:** Only a fraction have revenue/data.

**Both matter because:**
1. **Unevaluated brands:** Could have revenue - we don't know yet!
2. **Evaluated brands:** We know which have revenue - track those!

**Solution: Triage System**
1. Quick evaluation (5 sec) → classify all brands
2. High-value brands → continuous tracking (50% CPU)
3. Low-value brands → periodic re-checks (10% CPU)
4. New brands → quick triage, promote if valuable (40% CPU)

**Next:** Build the triage worker to classify all 107K brands?
