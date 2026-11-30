# FBM Buy Box Eligibility - The Competitive Pool Rule

**Critical Insight:** FBM sellers CAN win buy box, but only when no FBA sellers are competitively priced.

This is why the **competitive/non-competitive classification** is essential.

---

## 🎯 The Competitive Pool Rule

Amazon's buy box algorithm operates in TWO stages:

### Stage 1: Check for Competitive FBA/SFP Sellers

**Question:** Are there ANY FBA or SFP sellers priced within competitive range?

**Competitive range:** Typically within $2-5 of lowest offer (varies by category)

### Stage 2: Pick Winner

**If competitive FBA/SFP exist:**
- Pick from FBA/SFP pool ONLY
- FBM sellers effectively locked out
- Price, performance, stock determine winner among FBA/SFP

**If NO competitive FBA/SFP:**
- FBM sellers now eligible
- Price, performance, stock determine winner among ALL sellers
- FBM can win buy box

---

## 📊 Examples

### Example 1: FBM Locked Out

```
ASIN: B08XYZ (Nike Air Zoom)

Offers:
1. FBA Seller A     $119.99    ← Buy box winner
2. FBA Seller B     $120.49    ← Competitive (within $0.50)
3. FBA Seller C     $121.99    ← Competitive (within $2)
4. FBM Seller D     $119.00    ← CHEAPER but locked out
5. FBM Seller E     $125.00    

Result: FBM Seller D is $0.99 CHEAPER but can't win.
Competitive FBA pool exists → FBM excluded.
```

**Classification:**
- Sellers 1-3: Buy box competitive (FBA)
- Seller D: **Competitive BUT locked out** (FBM with competitive FBA present)
- Seller E: Competitive (FBM)

### Example 2: FBM Can Compete

```
ASIN: B09ABC (Generic Product)

Offers:
1. FBM Seller A     $24.99     ← Buy box winner
2. FBM Seller B     $25.49     ← Competitive
3. FBM Seller C     $27.99     ← Competitive
4. FBA Seller D     $39.99     ← NON-COMPETITIVE (priced too high)
5. FBA Seller E     $42.00     ← NON-COMPETITIVE

Result: NO competitive FBA → FBM pool competes normally.
FBM Seller A wins (lowest price + good metrics).
```

**Classification:**
- Sellers A-C: Buy box competitive (FBM, no FBA competition)
- Sellers D-E: Non-competitive (priced out)

### Example 3: Mixed Scenario

```
ASIN: B10DEF (Electronics)

Offers:
1. FBA Seller A     $89.99     ← Buy box winner
2. FBA Seller B     $91.99     ← Buy box competitive
3. FBM Seller C     $89.00     ← Locked out (competitive FBA present)
4. FBM Seller D     $95.00     ← Competitive (but can't win)
5. FBM Seller E     $120.00    ← Non-competitive
6. FBA Seller F     $150.00    ← Non-competitive

Result: Sellers A & B rotate buy box (both FBA, competitively priced).
FBM Seller C is CHEAPEST but excluded from rotation.
```

**Classification:**
- A, B: Buy box competitive (FBA)
- C: **Competitive price BUT locked out** (critical label!)
- D: Competitive (FBM, can't win)
- E, F: Non-competitive

---

## 💡 Why This Matters for Classification

### The Problem

Traditional classification:
- ❌ "Within $2 = buy box competitive"
- ❌ Misses FBM lock-out rule

### The Solution

**Enhanced classification:**
```
Buy Box Competitive (FBA/SFP)
  → Can actually win buy box

Buy Box Competitive (FBM, locked out)
  → Competitive price BUT can't win
  → FBA sellers prevent rotation
  
Competitive (FBM, eligible)
  → Can win if FBA remains non-competitive
  → Lower priority enforcement

Non-competitive
  → Priced out of market
  → Ignore
```

---

## 🔧 Updated Classification Function

```typescript
function classifySellerCompetitiveness(
  seller: Seller,
  buyBoxPrice: number,
  allOffers: Seller[],
  category: string,
  productPrice: number
): {
  competitiveness: string;
  eligibility: string;
  priceDelta: number;
  estimatedBuyBoxWinRate: number;
} {
  const priceDelta = seller.price - buyBoxPrice;
  const thresholds = getCompetitivenessThreshold(category, productPrice);
  
  // Check for competitive FBA/SFP sellers
  const competitiveFBA = allOffers.filter(o => 
    (o.fulfillment === 'FBA' || o.fulfillment === 'SFP') &&
    Math.abs(o.price - buyBoxPrice) <= thresholds.buyBoxCompetitiveMax
  );
  
  let competitiveness: string;
  let eligibility: string;
  let estimatedBuyBoxWinRate: number;
  
  // Determine competitiveness
  if (priceDelta <= thresholds.buyBoxCompetitiveMax) {
    competitiveness = 'buybox_competitive';
    
    if (seller.fulfillment === 'FBA' || seller.fulfillment === 'SFP') {
      eligibility = 'eligible';
      estimatedBuyBoxWinRate = 0.35; // Can compete
    } else {
      // FBM: Check if locked out
      if (competitiveFBA.length > 0) {
        eligibility = 'locked_out';
        estimatedBuyBoxWinRate = 0.01; // Competitive price but can't win
      } else {
        eligibility = 'eligible';
        estimatedBuyBoxWinRate = 0.30; // Can compete (no FBA blocking)
      }
    }
    
  } else if (priceDelta <= thresholds.competitiveMax) {
    competitiveness = 'competitive';
    
    if (seller.fulfillment === 'FBM' && competitiveFBA.length > 0) {
      eligibility = 'locked_out';
      estimatedBuyBoxWinRate = 0.005;
    } else {
      eligibility = 'low_probability';
      estimatedBuyBoxWinRate = 0.05;
    }
    
  } else {
    competitiveness = 'non_competitive';
    eligibility = 'ineligible';
    estimatedBuyBoxWinRate = 0.001;
  }
  
  return {
    competitiveness,
    eligibility,
    priceDelta,
    estimatedBuyBoxWinRate
  };
}
```

---

## 📊 Updated Schema

```sql
CREATE TABLE seller_offers (
  id INTEGER PRIMARY KEY,
  asin TEXT NOT NULL,
  seller_id TEXT NOT NULL,
  
  -- Pricing
  offer_price_cents INTEGER NOT NULL,
  buybox_price_cents INTEGER,
  price_delta_cents INTEGER,
  
  -- Fulfillment
  fulfillment_method TEXT CHECK (fulfillment_method IN ('FBA', 'SFP', 'FBM')),
  prime_eligible BOOLEAN,
  
  -- Competitiveness classification
  competitiveness TEXT CHECK (competitiveness IN (
    'buybox_competitive',
    'competitive',
    'non_competitive'
  )),
  
  -- Eligibility status (NEW)
  eligibility TEXT CHECK (eligibility IN (
    'eligible',           -- Can win buy box
    'locked_out',         -- Competitive price but FBM blocked by FBA
    'low_probability',    -- Technically eligible, low chance
    'ineligible'          -- Priced out
  )),
  
  -- Buy box probability
  estimated_buybox_win_rate REAL,
  
  -- Context flags
  competitive_fba_present BOOLEAN,  -- Are there FBA sellers in competitive range?
  
  -- Timestamps
  observed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  
  FOREIGN KEY (asin) REFERENCES asins(asin)
);

-- View: Identify locked-out FBM sellers
CREATE VIEW fbm_locked_out AS
SELECT 
  asin,
  seller_id,
  offer_price_cents,
  price_delta_cents,
  'FBM with competitive price but locked out by FBA' as note
FROM seller_offers
WHERE 
  fulfillment_method = 'FBM'
  AND competitiveness IN ('buybox_competitive', 'competitive')
  AND eligibility = 'locked_out'
  AND competitive_fba_present = TRUE
ORDER BY price_delta_cents ASC;
```

---

## 🎯 Enforcement Priority

### High Priority

**Buy box competitive + FBA + Independent:**
- Actually winning buy box rotation
- Taking real revenue NOW

**Buy box competitive + FBM + Locked out:**
- Would win if FBA sellers removed
- SECONDARY enforcement target
- Remove FBA first, these become primary threats

### Medium Priority

**Competitive + FBM + Eligible:**
- Can win if prices shift
- Monitor for price drops

### Low Priority

**Non-competitive:**
- Ignore (priced out)

---

## 💡 Brand Communication

**Don't say:**
"You have 87 sellers"

**Do say:**
"You have:
- 8 FBA sellers actively winning buy box (85% of losses)
- 4 FBM sellers priced competitively but currently locked out
- 31 competitive sellers that could become threats
- 44 non-competitive sellers (ignore these)

**Strategy:**
Remove the 8 FBA sellers first → the 4 locked-out FBM sellers immediately become threats → remove those next."

---

## 🔑 Key Takeaway

**FBM is NOT absolutely excluded.**

**FBM is excluded WHEN competitive FBA/SFP sellers exist.**

This is why competitive/non-competitive classification is ESSENTIAL:
- Tells you if FBA pool exists
- Determines if FBM can compete
- Prioritizes enforcement order

**Enforcement waterfall:**
1. Buy box competitive FBA (active threats)
2. Buy box competitive FBM locked out (latent threats)
3. Competitive FBA (monitor)
4. Competitive FBM (monitor)
5. Non-competitive (ignore)

#reroute #algorithms #buybox #classification
