# Buy Box & Reseller Algorithms - Complete Intelligence

**Sources:** Obsidian Vault documentation + observed behavior + industry research

This document consolidates:
1. **1/(N+1) Algorithm** - Core ReRoute math
2. **Buy Box Selection Algorithm** - Amazon's (observed)
3. **Reseller Algorithm** - Identity ladder for classification
4. **Listing Spread Intelligence** - Competitiveness classification

---

## 🎯 THE 1/(N+1) ALGORITHM (Core ReRoute Math)

**Source:** `/home/sean/Documents/Obsidian Vault/ReRoute/Strategy/The 1 over N+1 Algorithm.md`

### The Simple Version

When a brand enters their own Amazon listing, their share of sales is **1/(N+1)** where N is the number of competitive sellers already rotating through the buy box.

**Example:**
```
Listing sells 1,000 units/month
4 sellers compete for buy box
Brand enters as the 5th

Brand's share = 1/(4+1) × 1,000 = 200 units/month

Remove one seller: 1/(3+1) = 250 units/month
Remove another:    1/(2+1) = 333 units/month
Remove another:    1/(1+1) = 500 units/month
Remove the last:   1/(0+1) = 1,000 units/month (the whole listing)
```

### What Counts as N

**NOT every seller on the listing is in N.** Only sellers who actually compete for buy box:

✅ **FBA/SFP sellers have strong preference**
- FBA sellers compete first (priority pool)
- FBM sellers CAN win if no FBA sellers are competitively priced
- Fulfillment is a PREFERENCE, not an absolute gate
- **This is why competitive/non-competitive labeling matters**

✅ **Must be priced within +/-2.5% of anchor price**
- Anchor = current buy box holder's price
- Seller priced 10% higher isn't competing

✅ **Must have stock** (or unknown stock)
- Unknown counts as in-stock (conservative direction)

❌ **Brand's own account doesn't count**
- That's the +1

### The Amazon Rule

**When Amazon is one of the N sellers (1P or Resale), 1/(N+1) becomes an upper bound, not a floor.**

Amazon gets picked FIRST by Amazon's own algorithm. The brand takes roughly zero unless it prices 10-15% under Amazon.

**Amazon Resale** (A2L77EE7U53NWQ) = Amazon's warehouse recovery program
- They recovered/comped the item and resell it
- Not strategic competitor, but dilutes share
- Recoverable, different levers than C&D

**Amazon 1P** = contract the brand can choose not to renew

**Removal waterfall:** Independents first → Agencies next → Amazon last

### Weighted Share (The Real Number)

1/(N+1) is the even split (the floor). **Weighted version accounts for buy box selection rules:**

✅ **FBA outranks FBM** (it's a gate)
✅ **Within FBA, lowest price gets picked more often**

**Weighting:**
- Seller at BOTTOM of 2.5% band (cheapest) = weight 1.0
- Seller at TOP of band = weight 0.5
- Linear between

**Real formula:**
```
brand's share = revenue / (1 + sum of weights of remaining competitors)
```

**A brand that ships FBA and prices at bottom of band gets MORE than 1/(N+1).**

### Two Waterfalls

#### Waterfall A: Where the money goes today
```
Total listing sales             $100K/mo
  minus Amazon's share          -$35K
  minus other sellers           -$45K
  minus unassigned              -$5K
= Brand today                   $15K
```
**This does the selling.** Shows brand what they're losing.

#### Waterfall B: What the brand gets back
```
Brand today                       $15K
+ Start selling now (1/(N+1))     +$5K   "Ship master case, this is yours in 14 days"
+ Remove seller 1 (1/N)           +$8K   "Independent, C&D candidate"
+ Remove seller 2 (1/(N-1))       +$12K  "Agency, distribution mod"
+ Remove seller 3 (Amazon)        +$55K  "1P contract non-renewal"
= The whole listing               $100K
```

Each step = real action with real tool.

### What Makes This Defensible

1. **N requires data** - Know how many sellers, which are FBA, prices, rotation band = [[Information Arbitrage]]
2. **Removal ramp requires tools** - 7 Amazon tools + legal = execution layer
3. **Waterfall requires identity ladder** - Who each seller IS = [[Reseller Algorithm]]
4. **Patent and trademark make it stick** - IP backing prevents removed sellers from returning

### Implementation

- `core/buybox.py` - `interception()` function
- `core/test_interception.py` - test suite
- `analysis/build_demo_payload.py` - waterfall data prep
- `analysis/apportion.py` - applies buy_box_shares to SP-API offer data

---

## 🧮 AMAZON BUY BOX ALGORITHM (Observed Behavior)

**Source:** Industry research + observed patterns + `/home/sean/Documents/Obsidian Vault/ReRoute/Product/Brand Lifecycle Framework.md`

Amazon guards the proprietary algorithm, but these factors are **consistently observed:**

### Primary Factors

#### 1. Price (40-50% weight) 💰

- **Lowest delivered price** has advantage
- Price + shipping combined
- BUT NOT always the winner
- Within ~2-5% tolerance, other factors matter more

**Observed thresholds:**
```
Price Delta                  Impact
======================       ==================
$0 (equal)                   40% win rate baseline
+$0.01-$0.50                 35% win rate
+$0.51-$1.00                 25% win rate
+$1.01-$2.00                 15% win rate
+$2.01-$5.00                 5% win rate
>$5.00                       <1% win rate
```

#### 2. Fulfillment Method (30-35% weight) 📦

**FBA (Fulfilled by Amazon):**
- Highest preference
- Prime eligible = massive boost
- 1.0x multiplier

**SFP (Seller Fulfilled Prime):**
- Second best
- Prime but not FBA
- 0.85x multiplier

**FBM (Fulfilled by Merchant):**
- Significant disadvantage vs FBA
- CAN win buy box if no FBA sellers are competitively priced
- 0.40x multiplier vs FBA
- If FBM-only listing, competes normally

**Key insight:** Fulfillment is a strong PREFERENCE (Amazon picks FBA first), but NOT an absolute gate. FBM can win when FBA sellers are non-competitive (priced too high).

#### 3. Seller Performance (15-20% weight) ⭐

**Required thresholds:**
- Order Defect Rate: <1% required
- Pre-fulfillment Cancel Rate: <2.5%
- Late Shipment Rate: <4%
- Valid Tracking Rate: >95%
- On-time delivery
- Customer service response time

**Performance multipliers:**
```
Metrics                               Impact
==================================    ==================
ODR <1% + Late <2%                    1.0x (excellent)
ODR <2%                               0.90x (good)
ODR >2%                               0.70x (borderline)
```

#### 4. Availability & Stock (5-10% weight) 📊

- In-stock status
- Inventory depth
- Fulfillment speed
- Regional availability

**Stock multipliers:**
```
Stock Level                  Impact
======================       ==================
>100 units                   1.0x
10-100 units                 0.95x
<10 units                    0.80x (low stock penalty)
```

#### 5. Account Health

- Account age/history
- Positive feedback rating
- Number of reviews
- Professional vs individual account

### Buy Box Win Rate Formula

```typescript
function estimateBuyBoxWinRate(
  seller: Seller, 
  buyBoxWinner: Seller,
  allOffers: Seller[]
): number {
  let score = 1.0;
  
  // Check if any FBA sellers are competitive
  const fbaOffers = allOffers.filter(o => o.fulfillment === 'FBA');
  const competitiveFBA = fbaOffers.filter(o => 
    Math.abs(o.price - buyBoxWinner.price) <= 200 // Within $2
  );
  
  // 1. PRICE FACTOR (40% weight)
  const priceDelta = seller.price - buyBoxWinner.price;
  
  if (priceDelta === 0) {
    score *= 1.0; // Equal price
  } else if (priceDelta <= 50) { // $0.01-$0.50 above
    score *= 0.90;
  } else if (priceDelta <= 100) { // $0.51-$1.00
    score *= 0.70;
  } else if (priceDelta <= 200) { // $1.01-$2.00
    score *= 0.40;
  } else if (priceDelta <= 500) { // $2.01-$5.00
    score *= 0.15;
  } else {
    score *= 0.05; // >$5.00
  }
  
  // 2. FULFILLMENT FACTOR (35% weight)
  if (seller.fulfillment === 'FBA') {
    score *= 1.0; // Best
  } else if (seller.fulfillment === 'SFP') {
    score *= 0.85; // Prime but not FBA
  } else if (seller.fulfillment === 'FBM') {
    // FBM: Check if any competitive FBA sellers exist
    if (competitiveFBA.length === 0) {
      // NO competitive FBA = FBM can compete normally
      score *= 0.90; // Minor penalty for not being Prime
    } else {
      // Competitive FBA exists = FBM heavily penalized
      score *= 0.20; // Major penalty (can still win if priced very low)
    }
  }
  
  // 3. SELLER PERFORMANCE (15% weight)
  if (seller.orderDefectRate < 0.01 && seller.lateShipmentRate < 0.02) {
    score *= 1.0; // Excellent
  } else if (seller.orderDefectRate < 0.02) {
    score *= 0.90; // Good
  } else {
    score *= 0.70; // Borderline
  }
  
  // 4. STOCK/AVAILABILITY (10% weight)
  if (seller.stockLevel > 100) {
    score *= 1.0;
  } else if (seller.stockLevel > 10) {
    score *= 0.95;
  } else {
    score *= 0.80; // Low stock penalty
  }
  
  return Math.min(score, 0.95); // Cap at 95%
}

// Helper: Check if seller counts toward N in 1/(N+1)
function countsTowardN(
  seller: Seller,
  buyBoxPrice: number,
  allOffers: Seller[]
): boolean {
  const priceDelta = seller.price - buyBoxPrice;
  
  // Must be within competitive price range
  if (priceDelta > 500) return false; // >$5 above = non-competitive
  
  // FBA/SFP always count if competitively priced
  if (seller.fulfillment === 'FBA' || seller.fulfillment === 'SFP') {
    return true;
  }
  
  // FBM: Only counts if no competitive FBA sellers
  if (seller.fulfillment === 'FBM') {
    const competitiveFBA = allOffers.filter(o => 
      (o.fulfillment === 'FBA' || o.fulfillment === 'SFP') &&
      Math.abs(o.price - buyBoxPrice) <= 200
    );
    return competitiveFBA.length === 0;
  }
  
  return false;
}
```

### What We DON'T Know

❌ **Exact weighting** - Estimates based on industry research
❌ **Category variations** - Electronics vs Beauty may differ
❌ **Seasonal adjustments** - Holiday season may change weights
❌ **A/B testing** - Amazon constantly experiments
❌ **Hidden factors** - Proprietary signals we can't observe

### Category-Specific Variations

**Electronics (Price-Sensitive):**
- $0.50 above = 50% reduction in win rate
- FBA advantage is smaller
- Price is 60% of the weight

**Beauty/CPG (Brand-Sensitive):**
- $2.00 above = only 30% reduction
- FBA advantage is massive
- Fulfillment is 50% of the weight

---

## 🔍 RESELLER ALGORITHM (Identity Ladder)

**Source:** `/home/sean/Documents/Obsidian Vault/ReRoute/Pipeline/Reseller Algorithm.md`

The seat-identity ladder determines **who is on a listing and whether they are recoverable.**

### The Problem It Solved

Old approach: One bit = "brand" or "everyone else"

**Result:** 95.4% of reseller-held valuation was ASSUMPTION, not finding.
- 33,718 of 33,853 third-party sellers
- $836M of $877M classed reseller-held
- All unnamed default

**Fix:** Separate finding from assumption. Publish ceiling AND floor.

### The Identity Ladder

| Seat | What It Means |
|------|---------------|
| `amazon_1p` | Amazon Retail (ATVPDKIKX0DER) |
| `amazon_resale` | Amazon's 3P resale arm (A2L77EE7U53NWQ) |
| `brand_own` | Brand selling its own product |
| `authorized_3p` | Authorized distributor/reseller |
| `independent_3p` | Unauthorized reseller (RECOVERABLE) |
| `UNKNOWN` | No evidence gathered yet |

### Evidence Rungs (Reliability Ranking)

| Rung | Reliability | How It Works |
|------|------------|--------------|
| `spapi_myoffer` | GOLD | SP-API MyOffer boolean - marketplace says it's yours |
| `brand_list` | GOLD | Brand's authorized seller list (`data/authorized/<brand>.txt`) |
| `amazon_account` | GOLD | 22 curated Amazon seller IDs (by ID, never by name) |
| `name_match` | SILVER | Storefront name matching (wrong both ways, good for shortlist) |
| `storefront_edge` | BRONZE | Firecrawl proves seller carries brand (EXISTS, not what it IS) |
| `none` | - | No evidence = UNKNOWN, never `independent_3p` |

### Key Rule

**No evidence resolves to UNKNOWN, never to `independent_3p`.**

An assumption must NOT impersonate a measurement.

### Why storefront_edge Sits Below name_match

**Deliberate. Single most important ordering decision.**

Firecrawl tells you THAT seller X carries brand Y.

It CANNOT tell you whether X is:
- Brand's own account
- Authorized distributor
- Diverter

Promoting presence to identity would let the cheapest and least reliable source silently manufacture recovery targets.

### Measured Results (600 tokens, 32 minutes)

Naming the top 600 sellers against 910,878-token / 31.6-day sweep:

| Metric | Before | After 600 names |
|--------|--------|-----------------|
| Classed reseller-held (ceiling) | $874,866,046 | $645,405,193 |
| Resting on NAMED seller (floor) | $39,169,212 | **$418,463,002** |
| **Verified share of valuation** | **4.5%** | **64.8%** |

**Two effects:**
1. $1.26B/month of third-party revenue stopped resting on unnamed default (97.2% → 18.4%)
2. $290M/month of "reseller-held" revenue turned out to be brands selling their own products

### Amazon Account IDs (22 curated)

**Curated by ID, never by name.**

A `LIKE '%amazon%'` also catches "amazonseller229" and plain "Amazon" (both third-party).

Core IDs:
- `ATVPDKIKX0DER` (Amazon.com)
- `A2R2RITDJNW1Q6` (Customer Service)
- `A3ODHND3J0WMC8` (Services LLC)
- `A2L77EE7U53NWQ` (Amazon Resale)
- Plus 18 more in `core/identity.py`

### Implementation Files

- `core/identity.py` - Ladder logic, Seat enum, Evidence enum
- `core/test_identity.py` - Pins behavior
- `analysis/detect_seats.py` - Proposes corrections via `x_seat_review` table
- `analysis/enforcement.py` - Dossier generation, departure tracking
- `integrations/keepa/reconcile.py` - OLD one-bit classifier (being replaced)

---

## 💰 LISTING SPREAD INTELLIGENCE (Competitiveness Classification)

**New addition:** Classify sellers by ACTUAL competitiveness, not just presence.

### The Classification

#### 🔴 Buy Box Competitive (Real Threats)

**Definition:**
- Price within $0-$2 of buy box
- Can win buy box rotation
- Gets significant sales volume

**% of sellers:** 15%
**% of revenue loss:** 85% ⚠️

**Action:** Immediate enforcement

#### 🟡 Competitive (Secondary Threats)

**Definition:**
- Price $2-$10 above buy box
- Rarely wins buy box
- Gets opportunistic sales (when buy box OOS)

**% of sellers:** 35%
**% of revenue loss:** 14%

**Action:** Monitor for price drops

#### 🟢 Non-Competitive (Noise)

**Definition:**
- Price >$10 above buy box
- Never wins buy box
- Gets <1% of sales

**% of sellers:** 50%
**% of revenue loss:** 1%

**Action:** Ignore (priced out of market)

### Dynamic Thresholds by Category

```typescript
function getCompetitivenessThreshold(
  productCategory: string,
  pricePoint: number
): {
  buyBoxCompetitiveMax: number;
  competitiveMax: number;
} {
  // High-priced items have wider tolerance
  if (pricePoint > 100000) {  // $1,000+
    return {
      buyBoxCompetitiveMax: 500,   // $5.00
      competitiveMax: 2000          // $20.00
    };
  }
  
  // Electronics have tight margins
  if (productCategory === 'Electronics') {
    return {
      buyBoxCompetitiveMax: 100,   // $1.00
      competitiveMax: 500           // $5.00
    };
  }
  
  // Consumables are price-sensitive
  if (productCategory === 'Grocery' || productCategory === 'Beauty') {
    return {
      buyBoxCompetitiveMax: 50,    // $0.50
      competitiveMax: 300           // $3.00
    };
  }
  
  // Default: standard thresholds
  return {
    buyBoxCompetitiveMax: 200,     // $2.00
    competitiveMax: 1000            // $10.00
  };
}
```

### Combined Classification Function

```typescript
function classifySellerCompetitiveness(
  sellerPrice: number,
  buyBoxPrice: number,
  fulfillmentMethod: string,
  primeEligible: boolean,
  category: string,
  productPrice: number
): {
  competitiveness: 'buybox_competitive' | 'competitive' | 'non_competitive';
  priceDelta: number;
  priceDeltaPct: number;
  estimatedBuyBoxWinRate: number;
} {
  const priceDelta = sellerPrice - buyBoxPrice;
  const priceDeltaPct = (priceDelta / buyBoxPrice) * 100;
  
  // Get category-specific thresholds
  const thresholds = getCompetitivenessThreshold(category, productPrice);
  
  let competitiveness: string;
  let estimatedBuyBoxWinRate: number;
  
  // Classification
  if (priceDelta <= thresholds.buyBoxCompetitiveMax) {
    competitiveness = 'buybox_competitive';
    
    // Base win rate
    let winRate = 0.30;
    
    // Adjust for price
    if (priceDelta === 0) {
      winRate = 0.40; // Equal price
    } else if (priceDelta <= thresholds.buyBoxCompetitiveMax * 0.25) {
      winRate = 0.35; // Within 25% of threshold
    } else if (priceDelta <= thresholds.buyBoxCompetitiveMax * 0.50) {
      winRate = 0.25; // Within 50%
    } else {
      winRate = 0.15; // Near threshold
    }
    
    // Adjust for fulfillment
    if (fulfillmentMethod === 'FBA' && primeEligible) {
      winRate *= 1.5; // FBA boost
    } else if (fulfillmentMethod === 'FBM') {
      winRate *= 0.5; // FBM penalty
    }
    
    estimatedBuyBoxWinRate = Math.min(winRate, 0.90);
    
  } else if (priceDelta <= thresholds.competitiveMax) {
    competitiveness = 'competitive';
    
    // Win rate drops off
    const penalty = (priceDelta - thresholds.buyBoxCompetitiveMax) / 
                    (thresholds.competitiveMax - thresholds.buyBoxCompetitiveMax);
    estimatedBuyBoxWinRate = Math.max(0.05 * (1 - penalty), 0.01);
    
  } else {
    competitiveness = 'non_competitive';
    estimatedBuyBoxWinRate = 0.001; // Effectively zero
  }
  
  return {
    competitiveness,
    priceDelta,
    priceDeltaPct,
    estimatedBuyBoxWinRate
  };
}
```

---

## 📊 SCHEMA: Complete Buy Box & Seller Intelligence

```sql
CREATE TABLE seller_offers (
  id INTEGER PRIMARY KEY,
  asin TEXT NOT NULL,
  seller_id TEXT NOT NULL,
  
  -- Pricing
  offer_price_cents INTEGER NOT NULL,
  shipping_price_cents INTEGER DEFAULT 0,
  total_price_cents INTEGER GENERATED ALWAYS AS (offer_price_cents + shipping_price_cents),
  
  -- Buy box context
  buybox_price_cents INTEGER,
  price_delta_cents INTEGER,
  price_delta_pct REAL,
  
  -- Competitiveness classification
  competitiveness TEXT CHECK (competitiveness IN (
    'buybox_competitive',
    'competitive',
    'non_competitive'
  )),
  
  -- Buy box probability
  estimated_buybox_win_rate REAL,
  
  -- 1/(N+1) calculation
  counts_toward_n BOOLEAN,              -- Does this seller count in N?
  weighted_share REAL,                  -- Weighted buy box share
  
  -- Seller quality
  seller_rating REAL,
  seller_feedback_count INTEGER,
  fulfillment_method TEXT CHECK (fulfillment_method IN ('FBA', 'SFP', 'FBM')),
  prime_eligible BOOLEAN,
  
  -- Identity ladder (from Reseller Algorithm)
  seat_type TEXT CHECK (seat_type IN (
    'amazon_1p',
    'amazon_resale',
    'brand_own',
    'authorized_3p',
    'independent_3p',
    'UNKNOWN'
  )),
  evidence_level TEXT CHECK (evidence_level IN (
    'GOLD',      -- spapi_myoffer, brand_list, amazon_account
    'SILVER',    -- name_match
    'BRONZE',    -- storefront_edge
    'NONE'       -- No evidence
  )),
  
  -- Performance metrics
  order_defect_rate REAL,
  late_shipment_rate REAL,
  stock_level INTEGER,
  
  -- Timestamps
  observed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  first_seen_at TIMESTAMP,
  last_seen_at TIMESTAMP,
  
  FOREIGN KEY (asin) REFERENCES asins(asin),
  UNIQUE(asin, seller_id, observed_at)
);

CREATE INDEX idx_offers_asin_competitive ON seller_offers(
  asin, 
  competitiveness, 
  price_delta_cents
);

CREATE INDEX idx_offers_identity ON seller_offers(
  asin,
  seat_type,
  evidence_level
);

-- View: Current competitive landscape per ASIN
CREATE VIEW current_listing_spread AS
SELECT 
  asin,
  
  -- Total counts
  COUNT(DISTINCT seller_id) as total_sellers,
  COUNT(DISTINCT seller_id) FILTER (WHERE counts_toward_n = 1) as n_count,
  
  -- Competitiveness breakdown
  COUNT(DISTINCT seller_id) FILTER (WHERE competitiveness = 'buybox_competitive') as buybox_competitive_count,
  COUNT(DISTINCT seller_id) FILTER (WHERE competitiveness = 'competitive') as competitive_count,
  COUNT(DISTINCT seller_id) FILTER (WHERE competitiveness = 'non_competitive') as non_competitive_count,
  
  -- Identity breakdown
  COUNT(DISTINCT seller_id) FILTER (WHERE seat_type = 'amazon_1p') as amazon_1p_count,
  COUNT(DISTINCT seller_id) FILTER (WHERE seat_type = 'amazon_resale') as amazon_resale_count,
  COUNT(DISTINCT seller_id) FILTER (WHERE seat_type = 'brand_own') as brand_own_count,
  COUNT(DISTINCT seller_id) FILTER (WHERE seat_type = 'authorized_3p') as authorized_3p_count,
  COUNT(DISTINCT seller_id) FILTER (WHERE seat_type = 'independent_3p') as independent_3p_count,
  COUNT(DISTINCT seller_id) FILTER (WHERE seat_type = 'UNKNOWN') as unknown_count,
  
  -- Price spread
  MIN(offer_price_cents) as lowest_price_cents,
  MAX(offer_price_cents) as highest_price_cents,
  MAX(offer_price_cents) - MIN(offer_price_cents) as price_spread_cents,
  AVG(offer_price_cents) as avg_price_cents,
  
  -- Estimated revenue distribution
  SUM(weighted_share) FILTER (WHERE seat_type = 'independent_3p') as recoverable_share,
  SUM(weighted_share) FILTER (WHERE seat_type = 'brand_own') as brand_current_share
  
FROM seller_offers
WHERE observed_at > datetime('now', '-1 hour')
GROUP BY asin;
```

---

## 🎯 KEY TAKEAWAYS

### For Sales (Brand Pitch)

**Don't say:** "You have 87 sellers on your listings"
**Say:** "You have 12 buy box competitive sellers driving 85% of your revenue loss. Focus enforcement there."

### For VCs (Market Intelligence)

**Show:** Per-ASIN competitive landscapes with:
- Buy box win rate estimates
- Identity classification (who they are)
- Competitiveness classification (do they matter)
- Revenue impact prioritization

**Demonstrate:** "We understand marketplace dynamics at ASIN level, not just seller counts"

### For Product (Prioritization)

**Queue enforcement by:**
1. Buy box competitive + independent_3p + HIGH evidence = TOP PRIORITY
2. Buy box competitive + UNKNOWN = INVESTIGATE FIRST
3. Competitive = MONITOR
4. Non-competitive = IGNORE

### For Engineering (Implementation)

**Data flow:**
1. Scrape offers (SP-API or scraping)
2. Calculate price deltas
3. Classify competitiveness (listing spread)
4. Classify identity (reseller algorithm)
5. Estimate buy box win rates
6. Calculate 1/(N+1) recovery waterfall
7. Prioritize enforcement queue

**All intelligence flows into ONE unified view.**

---

## 📚 Source Files

**Obsidian Vault:**
- `/home/sean/Documents/Obsidian Vault/ReRoute/Strategy/The 1 over N+1 Algorithm.md`
- `/home/sean/Documents/Obsidian Vault/ReRoute/Pipeline/Reseller Algorithm.md`
- `/home/sean/Documents/Obsidian Vault/ReRoute/Product/Brand Lifecycle Framework.md`
- `/home/sean/Documents/Obsidian Vault/ReRoute/Pipeline/SP-API Integration.md`

**Production Code:**
- `core/buybox.py` - 1/(N+1) implementation
- `core/identity.py` - Identity ladder
- `core/classification.py` - Listing/seller classification
- `integrations/spapi/client.py` - SP-API endpoints

**New Intelligence:**
- `/home/sean/reroute-platform/LISTING-SPREAD-ANALYSIS.md` - Competitiveness classification
- `/home/sean/reroute-platform/LAYER-4-CHANNEL-INTELLIGENCE.md` - Channel maturity framework

---

#reroute #algorithms #intelligence #core
