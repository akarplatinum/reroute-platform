# ReRoute Data Architecture - Complete Hierarchy

**From Brand Profile → Listing Market Share**

This document shows the complete data hierarchy from top-level company down to individual seller offers and market share calculations.

---

## 🏢 LEVEL 1: CORPORATE STRUCTURE

```
Parent Company (Enterprise Account)
├── Legal Name
├── Ticker Symbol
├── Revenue (annual)
├── HQ Location
├── Founded Date
│
├── Subsidiaries (1:N)
│   ├── Subsidiary A
│   ├── Subsidiary B
│   └── Subsidiary C
│
└── Brands Owned (1:N)
    ├── Brand 1 → $25K/mo potential
    ├── Brand 2 → $25K/mo potential
    └── Brand N
    
    Total Potential: $25K/mo × N brands (enterprise pricing)
```

**Example:**
```
Procter & Gamble
├── 48 brands owned
├── $82B annual revenue
├── Potential: $25K-50K/mo (enterprise contract)
└── Current Status: Stage 3 - Evaluation
```

**Data Tables:**
- `parent_companies`
- `subsidiaries`
- `parent_company_brands` (mapping)

---

## 🏷️ LEVEL 2: BRAND PROFILE

```
Brand
├── Brand Name
├── Parent Company ID
├── Category/Vertical
├── Brand Registry Status
│
├── Channel Intelligence
│   ├── 1P Presence (YES/NO)
│   ├── Brand 3P Account (YES/NO)
│   ├── Agency Account (YES/NO)
│   ├── DTC Presence (YES/NO)
│   ├── Authorized Distributors (count)
│   └── Unauthorized Sellers (count)
│
├── Maturity Stage
│   ├── Stage 1: Unaware (100+ 3P, no control)
│   ├── Stage 2: Aware & Trying (1P+agency, 50+ 3P) ← HOT LEAD
│   ├── Stage 3: Controlled (DTC + <10 3P)
│   └── Stage 4: Advanced (full control)
│
├── Marketplace Metrics (Aggregated)
│   ├── Total Revenue: $15.2M/mo
│   ├── Brand Current Share: 25% ($3.8M/mo)
│   ├── Reseller Share: 60% ($9.1M/mo)
│   ├── Amazon Share: 15% ($2.3M/mo)
│   ├── Recovery Potential: $9.1M/mo
│   └── Deal Size Estimate: $25K/mo
│
├── Product Catalog (1:N)
│   ├── Total Products: 234
│   ├── Active Listings: 198
│   ├── High-Value Products: 45
│   └── Low-Value Products: 153
│
└── Sales Intelligence
    ├── Lead Score: 85/100
    ├── Sales Stage: Evaluation
    ├── Next Action: Send contract to legal
    └── Close Probability: 75%
```

**Data Tables:**
- `brands`
- `brand_channel_intelligence`
- `brand_metrics_aggregated`

---

## 📦 LEVEL 3: PRODUCT / ASIN

```
Product (ASIN)
├── ASIN: B08XYZ123
├── Brand ID: (foreign key)
├── UPC/EAN/GTIN
├── Product Title
├── Category
├── Price Point: $119.99
│
├── Sales Metrics
│   ├── BSR (Best Sellers Rank): 1,234
│   ├── Estimated Monthly Units: 5,000
│   ├── Estimated Monthly Revenue: $600K
│   └── Revenue Trend: +15% (30 days)
│
├── Listing Presence (1:N marketplaces)
│   ├── Amazon US
│   ├── Amazon CA
│   └── Amazon UK
│
└── Historical Data
    ├── First Seen: 2024-03-15
    ├── Last Updated: 2026-11-30
    └── Data Quality: 95%
```

**Data Tables:**
- `asins`
- `asin_sales_metrics`
- `asin_marketplaces`

---

## 🛒 LEVEL 4: LISTING (ASIN on specific marketplace)

```
Listing (ASIN on Amazon US)
├── ASIN: B08XYZ123
├── Marketplace: US
├── Active: TRUE
│
├── Current State
│   ├── Buy Box Winner: Seller ABC123 (FBA)
│   ├── Buy Box Price: $119.99
│   ├── Total Offers: 23
│   ├── Prime Offers: 15
│   └── Last Checked: 2026-11-30 14:35:00
│
├── Listing Market Share ← KEY METRIC
│   ├── Brand Current Share: 15% (200 units/mo)
│   ├── Amazon Share: 35% (467 units/mo)
│   ├── Reseller Share: 45% (600 units/mo)
│   ├── Unassigned: 5% (67 units/mo)
│   │
│   ├── Recovery Waterfall (1/(N+1) Algorithm)
│   │   ├── Current (N=5): 15% → 200 units
│   │   ├── Enter listing (N=4): 20% → 267 units (+67)
│   │   ├── Remove seller 1 (N=3): 25% → 333 units (+66)
│   │   ├── Remove seller 2 (N=2): 33% → 440 units (+107)
│   │   ├── Remove seller 3 (N=1): 50% → 667 units (+227)
│   │   └── Remove Amazon (N=0): 100% → 1,333 units (+666)
│   │
│   └── Share Trajectory
│       ├── 30 days ago: 10%
│       ├── Today: 15%
│       └── Target (90 days): 85%
│
├── Competitive Landscape (see Level 5)
│   ├── Buy Box Competitive: 3 sellers (13%)
│   ├── Competitive: 8 sellers (35%)
│   └── Non-Competitive: 12 sellers (52%)
│
└── Enforcement Status
    ├── Active Takedowns: 2
    ├── Pending C&D: 5
    └── Monitoring: 8
```

**Key Insight:** Listing Market Share = 1/(N+1) realized
- Starts at 0% (not on listing)
- Grows to "some" (1/(N+1) when brand enters)
- Reaches "all" (100% when N=0)

**Data Tables:**
- `listings`
- `listing_market_share` (calculated view)
- `listing_market_share_history` (time series)

---

## 👥 LEVEL 5: SELLERS / OFFERS

```
Seller Offer (on specific listing)
├── Offer ID
├── ASIN: B08XYZ123
├── Seller ID: ABC123
│
├── Seller Identity (Reseller Algorithm)
│   ├── Seat Type: independent_3p
│   ├── Evidence Level: SILVER (name_match)
│   ├── Seller Name: "Discount Electronics LLC"
│   ├── Storefront URL
│   └── Classification: Unauthorized Reseller
│
├── Offer Details
│   ├── Price: $120.49
│   ├── Shipping: $0 (Prime)
│   ├── Total: $120.49
│   ├── Condition: New
│   ├── Fulfillment: FBA
│   └── Stock Level: 47 units
│
├── Buy Box Context
│   ├── Buy Box Price: $119.99
│   ├── Price Delta: +$0.50 (0.4% above)
│   ├── Price Delta Category: Within $2 threshold
│   │
│   ├── Competitiveness: buy_box_competitive ← KEY
│   ├── Eligibility: eligible
│   ├── Counts Toward N: TRUE
│   └── Estimated Buy Box Win Rate: 35%
│
├── Competitive Classification
│   ├── Fulfillment Pool: FBA (priority)
│   ├── Competitive FBA Present: YES
│   ├── Competitive Price: YES
│   └── Threat Level: HIGH (active threat)
│
├── Seller Performance
│   ├── Rating: 4.7/5.0
│   ├── Feedback Count: 12,847
│   ├── Order Defect Rate: 0.8%
│   ├── Late Shipment Rate: 1.2%
│   └── Account Age: 4.2 years
│
├── Revenue Impact
│   ├── Weighted Share: 12.5%
│   ├── Estimated Monthly Units: 167
│   ├── Estimated Monthly Revenue: $20,041
│   └── Brand Lost Revenue: $20,041/mo
│
└── Enforcement
    ├── Priority: HIGH
    ├── Action: C&D candidate
    ├── Status: Queued
    └── Expected Removal Timeline: 30-60 days
```

**Data Tables:**
- `seller_offers`
- `seller_identity` (from Reseller Algorithm)
- `seller_performance_metrics`
- `seller_enforcement_queue`

---

## 📊 LEVEL 6: BUY BOX DYNAMICS (Real-Time)

```
Buy Box Observation (point-in-time snapshot)
├── ASIN: B08XYZ123
├── Timestamp: 2026-11-30 14:35:00
├── Observation Window: 15 minutes
│
├── Current Buy Box Winner
│   ├── Seller ID: Nike Official
│   ├── Price: $119.99
│   ├── Fulfillment: FBA
│   └── Seat Type: brand_own
│
├── Rotation Pool (N sellers)
│   ├── N = 3 (buy box competitive sellers)
│   │   ├── Seller ABC123 (FBA, $120.49, independent_3p)
│   │   ├── Seller DEF456 (FBA, $121.99, independent_3p)
│   │   └── Seller GHI789 (FBA, $119.99, independent_3p)
│   │
│   └── Competitive FBA Present: YES (3 sellers)
│
├── Locked Out Pool (FBM with competitive price)
│   ├── Seller JKL012 (FBM, $119.00) ← Cheaper but locked out
│   └── Note: Will become threat if FBA removed
│
├── Competitive Pool (monitor)
│   ├── 8 sellers ($121.99-$129.99)
│   └── May become threats if prices drop
│
└── Non-Competitive Pool (ignore)
    ├── 12 sellers (>$130)
    └── Priced out of market
```

**Data Tables:**
- `buybox_history` (time series, every 15 min)
- `buybox_rotation_analysis`

---

## 🔄 LEVEL 7: MARKET SHARE CALCULATION (Algorithmic)

```
Market Share Calculation (per listing)
├── Input Data
│   ├── Total Monthly Units: 1,333
│   ├── Current Buy Box Winner: Brand
│   ├── Buy Box Competitive Sellers (N): 3
│   └── All Offers: 23
│
├── 1/(N+1) Base Calculation
│   ├── N = 3 (buy box competitive)
│   ├── Formula: 1 / (3 + 1) = 0.25
│   └── Base Share: 25%
│
├── Weighted Adjustment
│   ├── Brand Price: $119.99 (at buy box)
│   ├── Brand Fulfillment: FBA (1.0x multiplier)
│   ├── Brand Performance: Excellent (1.0x)
│   ├── Weighted Share: 30% (adjusted up)
│   └── Estimated Units: 400/mo
│
├── Observed Share (from buy box history)
│   ├── Buy Box Wins (30 days): 847 / 2,880 observations
│   ├── Actual Win Rate: 29.4%
│   ├── Actual Units: 392/mo
│   └── Variance: -2% (model accuracy: 98%)
│
├── Revenue Distribution
│   ├── Brand Revenue: $47,040/mo (30%)
│   ├── Reseller Revenue: $78,400/mo (50%)
│   ├── Amazon Revenue: $31,360/mo (20%)
│   └── Total: $156,800/mo
│
└── Recovery Potential
    ├── If N=2 (remove 1): 33% → +$4,700/mo
    ├── If N=1 (remove 2): 50% → +$15,680/mo
    ├── If N=0 (remove all): 100% → +$54,880/mo
    └── Total Recovery: $78,400/mo
```

**Data Tables:**
- `listing_market_share_calculated`
- `market_share_waterfall` (recovery projections)

---

## 🎯 COMPLETE DATA FLOW

```
┌─────────────────────────────────────────────────────────────┐
│  LEVEL 1: CORPORATE                                         │
│  Parent Company → Subsidiaries → Brands                     │
│  "P&G owns 48 brands = $25K/mo enterprise deal"            │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│  LEVEL 2: BRAND PROFILE                                     │
│  Brand Metrics (aggregated from all products)               │
│  "Nike: $15.2M/mo, 25% current share, Stage 2 maturity"   │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│  LEVEL 3: PRODUCT                                           │
│  ASIN details, sales metrics, BSR                          │
│  "B08XYZ: Air Zoom Pegasus, $119.99, 1,333 units/mo"      │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│  LEVEL 4: LISTING                                           │
│  ASIN on specific marketplace                              │
│  "Amazon US: 23 sellers, Brand 15% share, 85% recoverable"│
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│  LEVEL 5: SELLER OFFERS                                     │
│  Individual seller offers with competitiveness              │
│  "ABC123: FBA $120.49, buy_box_competitive, HIGH priority" │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│  LEVEL 6: BUY BOX DYNAMICS                                  │
│  Real-time observations, rotation analysis                  │
│  "3 sellers in rotation, 1 locked out, 8 monitoring"      │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│  LEVEL 7: MARKET SHARE                                      │
│  1/(N+1) calculation, weighted, observed                   │
│  "0% → 15% → 85% → 100% (recovery waterfall)"            │
└─────────────────────────────────────────────────────────────┘
```

---

## 📈 MARKET SHARE PROGRESSION (The Core Metric)

### From 0 to All

```
Brand Lifecycle on a Listing:

┌──────────────────────────────────────────────────────────────┐
│  PHASE 0: NOT PRESENT (0% share)                            │
│  ───────────────────────────────────────────────────────────│
│  Brand not selling on this listing                          │
│  N = 5 resellers rotating buy box                           │
│  Brand Revenue: $0/mo                                        │
│  Action: Ship inventory to FBA                              │
└──────────────────────────────────────────────────────────────┘
                           ↓
┌──────────────────────────────────────────────────────────────┐
│  PHASE 1: ENTRY (1/(N+1) share = 17%)                       │
│  ───────────────────────────────────────────────────────────│
│  Brand enters as +1 (N=5, brand = 6th seller)              │
│  Share: 1/6 = 17%                                           │
│  Brand Revenue: $26,656/mo (from $0)                        │
│  Action: Start enforcement on resellers                     │
└──────────────────────────────────────────────────────────────┘
                           ↓
┌──────────────────────────────────────────────────────────────┐
│  PHASE 2: SOME CONTROL (1/(N+1) with N=3 = 25%)            │
│  ───────────────────────────────────────────────────────────│
│  Removed 2 resellers (N=3)                                  │
│  Share: 1/4 = 25%                                           │
│  Brand Revenue: $39,200/mo (+$12,544)                       │
│  Action: Continue enforcement                                │
└──────────────────────────────────────────────────────────────┘
                           ↓
┌──────────────────────────────────────────────────────────────┐
│  PHASE 3: MAJORITY (1/(N+1) with N=1 = 50%)                │
│  ───────────────────────────────────────────────────────────│
│  Removed 4 resellers (N=1, only Amazon left)               │
│  Share: 1/2 = 50%                                           │
│  Brand Revenue: $78,400/mo (+$39,200)                       │
│  Action: Negotiate 1P contract or remove Amazon             │
└──────────────────────────────────────────────────────────────┘
                           ↓
┌──────────────────────────────────────────────────────────────┐
│  PHASE 4: ALL (1/(N+1) with N=0 = 100%)                    │
│  ───────────────────────────────────────────────────────────│
│  All resellers removed (N=0)                                │
│  Share: 1/1 = 100%                                          │
│  Brand Revenue: $156,800/mo (+$78,400)                      │
│  Result: Full listing control                               │
└──────────────────────────────────────────────────────────────┘
```

**Key Metric Tracked:**
```sql
SELECT 
  l.asin,
  l.brand_id,
  lms.brand_share_pct,
  CASE 
    WHEN lms.brand_share_pct = 0 THEN 'Not Present'
    WHEN lms.brand_share_pct < 25 THEN 'Some Control'
    WHEN lms.brand_share_pct < 75 THEN 'Majority Control'
    WHEN lms.brand_share_pct < 95 THEN 'Near-Full Control'
    ELSE 'Full Control'
  END as control_phase,
  lms.n_count,
  lms.recovery_potential_cents
FROM listings l
JOIN listing_market_share lms ON lms.asin = l.asin
WHERE l.brand_id = ?
ORDER BY lms.brand_share_pct ASC;
```

---

## 🎯 KEY RELATIONSHIPS

### Parent Company → Brand → Product → Listing → Market Share

```
1 Parent Company
  → N Brands (48 brands for P&G)
    → M Products per brand (234 ASINs for Nike)
      → K Listings per product (1-5 marketplaces)
        → L Offers per listing (5-100 sellers)
          → Market Share % (0% → 100%)
```

### Examples

**Enterprise View (P&G):**
```
Procter & Gamble
├── 48 brands
├── 11,247 total products
├── $877M/mo marketplace revenue
├── Current brand share: 22%
└── Recovery potential: $683M/mo
```

**Brand View (Nike):**
```
Nike
├── 234 products
├── $15.2M/mo marketplace revenue
├── Current brand share: 25%
└── Recovery potential: $11.4M/mo
```

**Product View (Air Zoom Pegasus):**
```
B08XYZ - Nike Air Zoom Pegasus 38
├── Amazon US listing
├── $156.8K/mo revenue
├── Current brand share: 15%
├── 3 buy box competitive resellers
└── Recovery potential: $78.4K/mo
```

**Listing View (granular):**
```
B08XYZ on Amazon US
├── 23 total sellers
├── 3 buy box competitive (N=3)
├── Brand share: 1/(3+1) = 25% (theoretical)
├── Actual share: 15% (observed, brand underpriced)
└── Next action: Optimize price to $119.99 → capture 30%
```

---

## 🗄️ DATABASE SCHEMA SUMMARY

### Core Tables (in order)

```sql
-- Level 1: Corporate
parent_companies
subsidiaries
parent_company_brands

-- Level 2: Brand
brands
brand_channel_intelligence
brand_metrics_aggregated

-- Level 3: Product
asins
asin_sales_metrics
asin_marketplaces

-- Level 4: Listing
listings
listing_market_share_history

-- Level 5: Sellers
seller_offers
seller_identity
seller_performance_metrics
seller_enforcement_queue

-- Level 6: Buy Box
buybox_history
buybox_rotation_analysis

-- Level 7: Market Share (calculated views)
listing_market_share (calculated from seller_offers + buybox_history)
market_share_waterfall (1/(N+1) projections)
```

### Key Views

```sql
-- Aggregate brand metrics from all listings
CREATE VIEW brand_metrics_aggregated AS
SELECT 
  b.id as brand_id,
  COUNT(DISTINCT l.asin) as total_products,
  SUM(lms.total_revenue_cents) as total_revenue_cents,
  AVG(lms.brand_share_pct) as avg_brand_share_pct,
  SUM(lms.recovery_potential_cents) as total_recovery_potential_cents
FROM brands b
JOIN listings l ON l.brand_id = b.id
JOIN listing_market_share lms ON lms.asin = l.asin
GROUP BY b.id;

-- Current listing market share (calculated from offers)
CREATE VIEW listing_market_share AS
SELECT 
  asin,
  
  -- N calculation (buy box competitive sellers)
  COUNT(DISTINCT seller_id) FILTER (
    WHERE counts_toward_n = TRUE
  ) as n_count,
  
  -- Brand current share (from buy box history)
  SUM(weighted_share) FILTER (
    WHERE seat_type = 'brand_own'
  ) as brand_share_pct,
  
  -- Recovery potential
  SUM(weighted_share) FILTER (
    WHERE seat_type = 'independent_3p'
  ) as recoverable_share_pct,
  
  -- Revenue
  SUM(estimated_monthly_revenue_cents) as total_revenue_cents,
  SUM(estimated_monthly_revenue_cents * weighted_share) FILTER (
    WHERE seat_type = 'brand_own'
  ) as brand_revenue_cents,
  SUM(estimated_monthly_revenue_cents * weighted_share) FILTER (
    WHERE seat_type = 'independent_3p'
  ) as recovery_potential_cents
  
FROM seller_offers
WHERE observed_at > datetime('now', '-1 hour')
GROUP BY asin;
```

---

## 🎯 CRITICAL INSIGHT

**Listing Market Share is THE metric that connects everything:**

- **Corporate level:** "P&G has 22% average share across 48 brands"
- **Brand level:** "Nike has 25% share, targeting 85% in 90 days"
- **Product level:** "Air Zoom Pegasus at 15%, can reach 85% with 3 removals"
- **Listing level:** "Current N=3, brand entering → 25% → 50% → 100%"
- **Seller level:** "Seller ABC123 holds 12.5% → remove = +12.5% to brand"

**The 1/(N+1) algorithm calculates the path from 0 → some → all.**

**This is what brands BUY: the roadmap from 0% to 100% share.**

---

#reroute #architecture #data-hierarchy #market-share
