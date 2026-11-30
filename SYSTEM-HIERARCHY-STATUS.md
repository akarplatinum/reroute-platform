# ReRoute Platform - Complete System Hierarchy & Status

**Date:** 2026-11-30  
**Purpose:** Master overview of data architecture, system components, and implementation status

---

## 🏗️ SYSTEM HIERARCHY (Top to Bottom)

```
┌─────────────────────────────────────────────────────────────────┐
│                     LAYER 1: SALES & GTM                        │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ SALES CRM & INTELLIGENCE                                  │  │
│  │  • Deals Pipeline                                         │  │
│  │  • Contacts & Decision Makers                             │  │
│  │  • Call Tracking & Notes                                  │  │
│  │  • Assumptions Testing (PMF)                              │  │
│  │  • Agent Training / Learning Loop                         │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│              LAYER 2: CORPORATE INTELLIGENCE                    │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ ENTITY RESOLUTION SYSTEM                                  │  │
│  │  • Parent Companies (P&G, Unilever, Nike...)            │  │
│  │  • Subsidiaries (Gillette → P&G)                        │  │
│  │  • Brand → Parent Mapping                                │  │
│  │  • Distributor Networks                                  │  │
│  │  • Seller Authorization Status                           │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                LAYER 3: BRAND INTELLIGENCE                      │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ BRAND DATABASE & CLASSIFICATION                           │  │
│  │  • 107,000 Brands (Current)                              │  │
│  │  • Value Classification (High/Medium/Low)                │  │
│  │  • Revenue Estimates                                     │  │
│  │  • Seller Counts                                         │  │
│  │  • ASIN Counts                                           │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│            LAYER 4: MARKETPLACE INTELLIGENCE                    │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ DISCOVERY & MONITORING SYSTEM                             │  │
│  │  • 33.7M ASINs (Verified Oct 28)                         │  │
│  │  • Sellers Tracking                                      │  │
│  │  • Buy Box Monitoring (15min)                            │  │
│  │  • BSR → Revenue Estimation                              │  │
│  │  • MAP Violation Detection                               │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│          LAYER 5: DATA COLLECTION & MINING                      │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ MINING INFRASTRUCTURE                                     │  │
│  │  • Priority Queue System                                 │  │
│  │  • Triage Workers (5-sec evaluation)                     │  │
│  │  • Category Scrapers (new brand discovery)              │  │
│  │  • Change Detectors (sellers, buy box, revenue)         │  │
│  │  • Full Evaluators (deep brand analysis)                │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│               LAYER 6: PLATFORM & COMPUTE                       │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ INFRASTRUCTURE                                            │  │
│  │  • Cloudflare Workers (mining, API, tracking)           │  │
│  │  • D1 Database (brands, entities, relationships)         │  │
│  │  • EC2 Production (65GB SQLite, 107K brands, 33.7M ASINs)│ │
│  │  • Queues (discovery, seller, analysis)                 │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

---

## 📊 SEGMENT BREAKDOWN

### LAYER 1: SALES & GTM

**Purpose:** Customer acquisition, deal flow, learning loop

**Components:**

1. **Deals Pipeline**
   - Track opportunities from lead → closed
   - Stage: lead, discovery, demo, evaluation, legal, procurement, closed
   - Probability tracking, expected close dates
   - Monthly pipeline value

2. **Contacts & Decision Makers**
   - Person records: name, title, email, phone, LinkedIn
   - Company affiliation, reporting structure
   - Decision authority, budget authority
   - Relationship strength, last contact date

3. **Call Tracking**
   - Pre-call prep (context, assumptions to test)
   - Post-call notes (summary, decision makers, pain points)
   - Next actions, follow-ups
   - Call recordings/transcripts

4. **Assumptions Testing (Product-Market Fit)**
   - Hypothesis → Test → Result
   - Validated vs invalidated assumptions
   - Confidence scores based on test count
   - Evidence from sales calls

5. **Agent Training / Learning Loop**
   - Extract insights from calls via AI
   - Build sales playbook automatically
   - Track what objections work
   - Track what closes deals

**Data Sources:**
- Sales rep manual entry (call notes, contacts)
- AI extraction from call transcripts
- LinkedIn for contact discovery
- Brand Registry for legal entities

**Status:** Schema designed, not built yet

---

### LAYER 2: CORPORATE INTELLIGENCE

**Purpose:** Map corporate hierarchies, understand ownership

**Components:**

1. **Parent Companies**
   - Ultimate owners (P&G, Unilever, Nike Inc.)
   - Stock tickers, headquarters, revenue
   - Number of brands owned
   - ReRoute account status

2. **Subsidiaries**
   - Acquired entities (Gillette → P&G, acquired 2005)
   - Acquisition dates, prices
   - Ownership percentages
   - Status: active, sold, merged, closed

3. **Brand → Parent Mapping**
   - Every brand linked to parent company
   - Ownership confidence score (0.0-1.0)
   - Verification source (Brand Registry, website, etc.)
   - Entity resolution status

4. **Distributor Networks**
   - Authorized distributors per parent company
   - Territory, authorization level
   - Brands carried

5. **Seller Authorization Status**
   - Seller → Brand relationship
   - Type: authorized_direct, authorized_distributor, unauthorized
   - Confidence score, evidence
   - Violation tracking

**Data Sources:**
- Amazon Brand Registry (95% confidence)
- Official brand websites (90% confidence)
- Crunchbase API (85% confidence)
- Wikipedia (75% confidence)
- NLP from product descriptions (50% confidence)

**Status:** Schema designed, entity resolution pipeline designed, not implemented

---

### LAYER 3: BRAND INTELLIGENCE

**Purpose:** Classify brands by value, track evaluation status

**Components:**

1. **Brand Database**
   - 107,000 brands (current)
   - Name, normalized name
   - Discovered date, source
   - Last evaluated date

2. **Value Classification**
   - high_value: revenue >$100K/mo
   - medium_value: revenue $10K-$100K/mo
   - low_value: revenue <$10K/mo
   - unknown: not yet evaluated

3. **Revenue Estimates**
   - Monthly revenue in cents
   - Calculated from BSR + category
   - Confidence score
   - Last updated date

4. **Seller & ASIN Counts**
   - Number of sellers per brand
   - Number of ASINs per brand
   - Has resellers flag
   - Tracking enabled flag

5. **Evaluation Status**
   - Last evaluated timestamp
   - Evaluation priority (1-10)
   - Never-evaluated brands flagged

**Data Sources:**
- Production EC2 database (107K brands)
- D1 database (syncing from production)
- Triage workers (quick evaluation)
- Full evaluation workers (deep analysis)

**Status:** Database exists (107K brands), classification system designed, triage not implemented

---

### LAYER 4: MARKETPLACE INTELLIGENCE

**Purpose:** Track products, sellers, violations in real-time

**Components:**

1. **ASIN Database**
   - 33,741,065 ASINs (verified Oct 28)
   - Product title, brand, category
   - BSR (Best Seller Rank)
   - Price, main image URL
   - Parent ASIN relationships

2. **Seller Tracking**
   - Seller IDs, names
   - Brands sold
   - Authorization status
   - First seen, last seen dates

3. **Buy Box Monitoring**
   - Current buy box winner per ASIN
   - Price at time of win
   - 15-minute check frequency
   - Change detection

4. **BSR → Revenue Estimation**
   - BSR to units/month conversion
   - Category-specific curves
   - Confidence intervals
   - Monthly revenue calculation

5. **MAP Violation Detection**
   - Minimum Advertised Price per brand
   - Current seller prices
   - Violation flagging
   - Violation history

**Data Sources:**
- Keepa historical data (33.7M ASINs)
- Real-time scraping (not active yet)
- Amazon SP-API (official data)
- Brand Registry (authorized sellers)

**Status:** Historical data exists (33.7M ASINs Oct 28), real-time tracking not active

---

### LAYER 5: DATA COLLECTION & MINING

**Purpose:** Discover new brands/ASINs/sellers, track changes

**Components:**

1. **Priority Queue System**
   - discovery_queue table
   - Priority 1 (highest): New brands, never evaluated
   - Priority 2: Seller changes detected
   - Priority 3: Buy box flips
   - Priority 10 (lowest): Recently evaluated brands

2. **Triage Workers**
   - 5-second quick evaluation
   - Sample 1-2 ASINs for revenue
   - Quick seller count
   - Classify: high/medium/low value
   - Decision: full evaluation or skip

3. **Category Scrapers (New Brand Discovery)**
   - Scrape Amazon category pages
   - Extract "Brand" facet filters
   - Check if brand in database
   - Add new brands to discovery queue
   - Target: 1000+ new brands/day

4. **Change Detectors**
   - Seller count changes (hourly)
   - Buy box winner changes (15min)
   - BSR changes (daily)
   - Only trigger full evaluation on change

5. **Full Evaluators**
   - Enumerate all ASINs for brand
   - Get all sellers
   - Calculate full revenue estimate
   - Detect MAP violations
   - Enable continuous tracking

**Data Sources:**
- Amazon category pages (HTML scraping)
- Amazon product pages (HTML scraping)
- Amazon SP-API (official when available)
- Residential proxies (for scraping)
- CAPTCHA solvers (2Captcha)

**Status:** 
- Priority queue: Designed, not implemented
- Triage workers: Designed, not implemented
- Category scrapers: Designed, not implemented
- Change detectors: Designed, not implemented
- Full evaluators: Designed, test version deployed

---

### LAYER 6: PLATFORM & COMPUTE

**Purpose:** Infrastructure, storage, compute

**Components:**

1. **Cloudflare Workers**
   - Main API Worker (cerebro-os-main)
   - ASIN Miner Worker (deployed, tested)
   - 12 other workers (designed, not deployed)
   - Auto-scaling, 30-second CPU limit
   - $130/month cost

2. **D1 Database**
   - Database ID: 3ac24ca5-2eee-476d-8957-12e61206e96e
   - Current: 1,771 brands (1.7% of 107K)
   - ETL syncing from production (PID 83711)
   - Target: 107,000 brands
   - ETA: 2-18 hours to complete

3. **EC2 Production**
   - Instance: i-0fdeab5f9eaf86ff1
   - Database: /mnt/production/live/reroute.db (65GB)
   - Brands: 107,000 (verified)
   - ASINs: 33,741,065 (verified Oct 28)
   - Status: Running, ETL active

4. **Queues**
   - discovery-queue (new brands/ASINs)
   - seller-queue (seller tracking)
   - analysis-queue (deep analysis)
   - Status: Configured, not actively used

**Data Sources:**
- Production database on EC2
- D1 for Workers access
- S3 for archives (cleanup in progress)

**Status:** Infrastructure deployed, Workers partially deployed, Queues configured but not used

---

## 📋 RESOURCE STATUS TABLE

| Resource | Type | Purpose | Status | Tested | Notes |
|----------|------|---------|--------|--------|-------|
| **PRODUCTION DATA** |
| EC2 i-0fdeab5f9eaf86ff1 | Compute | Production database host | ✅ Running | ✅ Verified | 65GB SQLite, 107K brands, 33.7M ASINs |
| /mnt/production/live/reroute.db | Database | Master brand database | ✅ Active | ✅ Verified Oct 28 | Source of truth, forensic count verified |
| D1 reroute-data | Database | Workers-accessible copy | ⏳ Syncing | ✅ Tested | 1,771/107K brands (1.7%), ETL PID 83711 |
| **WORKERS & COMPUTE** |
| cerebro-os-main | Worker | Main API gateway | ✅ Deployed | ✅ Tested | Health check passing, /api/stats/live working |
| cerebro-asin-miner | Worker | Test ASIN miner | ✅ Deployed | ✅ Tested | First test: 227ms, 111 ASINs, <$0.001 cost |
| asin-miner (production) | Worker | Full ASIN discovery | 📋 Designed | ❌ Not tested | Needs deployment + scraping setup |
| seller-tracker | Worker | Seller monitoring | 📋 Designed | ❌ Not tested | Needs deployment |
| buybox-monitor | Worker | Buy box tracking | 📋 Designed | ❌ Not tested | 15-min frequency target |
| bsr-estimator | Worker | Revenue calculation | 📋 Designed | ❌ Not tested | BSR → units/mo conversion |
| jihad-detector | Worker | MAP violations | 📋 Designed | ❌ Not tested | Automated violation detection |
| parent-discovery | Worker | Brand hierarchy | 📋 Designed | ❌ Not tested | Entity resolution |
| marketplace-sync | Worker | Full sync orchestrator | 📋 Designed | ❌ Not tested | Coordinates other workers |
| spapi-sync | Worker | Amazon SP-API | 📋 Designed | ❌ Not tested | Official data integration |
| quality-monitor | Worker | Data quality | 📋 Designed | ❌ Not tested | Duplicate detection |
| **QUEUES** |
| discovery-queue | Queue | New brand/ASIN discovery | ✅ Configured | ❌ Not used | Ready but no producers |
| seller-queue | Queue | Seller tracking tasks | ✅ Configured | ❌ Not used | Ready but no producers |
| analysis-queue | Queue | Deep analysis tasks | ✅ Configured | ❌ Not used | Ready but no producers |
| **SCHEMAS & DESIGN** |
| schema-smart-mining.sql | Schema | Priority queue system | ✅ Designed | ❌ Not applied | discovery_queue, brand_changes, metrics |
| schema-entity-resolution.sql | Schema | Corporate hierarchy | ✅ Designed | ❌ Not applied | parent_companies, subsidiaries, distributors |
| schema-mining-metrics.sql | Schema | Performance tracking | ✅ Designed | ⏳ Partial | Created in D1, not fully used |
| **CRM & SALES** |
| Contacts table | Schema | Decision makers | 📋 Designed | ❌ Not built | For sales team |
| Deals pipeline | Schema | Sales opportunities | 📋 Designed | ❌ Not built | For deal tracking |
| Sales calls | Schema | Call intelligence | 📋 Designed | ❌ Not built | Pre/post call tracking |
| Assumptions tracking | Schema | PMF testing | 📋 Designed | ❌ Not built | Validate/invalidate hypotheses |
| **TESTING & PROTOCOLS** |
| Workers vs EC2 protocol | Framework | Platform comparison | ✅ Designed | ✅ 1 test run | Workers won: 10x cheaper, faster |
| Mining priority protocol | Framework | Resource allocation | ✅ Designed | ❌ Not tested | 60% new discovery, 30% changes |
| Triage system | Framework | Brand classification | ✅ Designed | ❌ Not tested | 5-sec evaluation |
| Entity resolution pipeline | Framework | Parent company matching | ✅ Designed | ❌ Not tested | Multi-source consensus |
| **DOCUMENTATION** |
| MINING-COMPARISON-PROTOCOL.md | Doc | Testing framework | ✅ Complete | - | 3-phase test plan |
| MINING-PRIORITY-SYSTEM.md | Doc | Smart queue design | ✅ Complete | - | Priority-based mining |
| MINING-PRIORITY-TRIAGE.md | Doc | Classification system | ✅ Complete | - | High/medium/low value |
| ENTITY-RESOLUTION-SYSTEM.md | Doc | Corporate mapping | ✅ Complete | - | Parent → subsidiary → brand |
| SALES-INTELLIGENCE-SYSTEM.md | Doc | CRM + learning loop | ✅ Complete | - | Contacts, deals, assumptions |
| **FRONTEND & API** |
| Dashboard (reroute-platform.pages.dev) | Frontend | Web UI | ✅ Deployed | ⏳ Partial | Live stats not integrated yet |
| /api/stats/live | Endpoint | Real-time metrics | ✅ Deployed | ✅ Tested | Returns 1,771 brands, $56.3M revenue |
| /api/brands/top | Endpoint | Top brands | ✅ Deployed | ⏳ Partial | Works but limited data |
| /api/discoveries/recent | Endpoint | Recent finds | ✅ Deployed | ❌ No data | No discoveries table yet |

---

## 🎯 DATA FLOW MAP

### Current (What Exists)

```
EC2 Production Database (107K brands, 33.7M ASINs)
         ↓
    D1 ETL Sync (running, 1.7% complete)
         ↓
    D1 Database (1,771 brands)
         ↓
    API Gateway (cerebro-os-main)
         ↓
    /api/stats/live (working, returns real data)
         ↓
    Frontend Dashboard (deployed, needs integration)
```

### Target (What We're Building)

```
NEW BRAND DISCOVERY (60% CPU)
  Category Scrapers → discovery_queue → Triage Workers
         ↓                                    ↓
  New brands added              High-value → Full Evaluation
                                Low-value → Monthly re-check

CHANGE TRACKING (30% CPU)
  Existing Brands → Quick Checks (seller count, BSR)
         ↓
  Change detected? → discovery_queue → Full Re-evaluation
         ↓
  No change? → Update timestamp, skip

ENTITY RESOLUTION
  Brands → Multi-source lookup → Parent Companies
         ↓
  parent_companies table → subsidiaries table
         ↓
  Complete corporate hierarchy

SALES INTELLIGENCE
  Research Calls → Enter Contacts → Test Assumptions
         ↓
  Post-call analysis → Extract learnings → Update playbook
         ↓
  Agent training → Better next call

DEAL FLOW
  Contacts → Deals → Pipeline stages → Closed/Won
         ↓
  Assumptions validated → Product-market fit data
```

---

## ⚠️ CRITICAL GAPS

### High Priority (Build This Week)

1. **D1 Sync Completion** (⏳ Running)
   - Current: 1.7% complete
   - Target: 100% (107K brands)
   - ETA: 2-18 hours
   - Blocker: None, just waiting

2. **Priority Queue System** (📋 Designed, not implemented)
   - Apply schema-smart-mining.sql to D1
   - Set never-evaluated brands = Priority 1
   - Set recently-evaluated (<7d) = Priority 10

3. **Triage Worker** (📋 Designed, not implemented)
   - Deploy 5-second evaluation worker
   - Classify all 107K brands (6 days continuous)
   - Result: Know which 20K-30K are high-value

4. **Sales CRM Schema** (📋 Designed, not implemented)
   - Contacts table
   - Deals table
   - Sales_calls table
   - Start entering contacts manually

### Medium Priority (Build Next 2 Weeks)

5. **Entity Resolution Worker** (📋 Designed, not implemented)
   - Multi-source parent company lookup
   - 107K brands → 5K-10K parents
   - 5 days with 10 parallel workers

6. **Category Scraper** (📋 Designed, not implemented)
   - Scrape Amazon categories
   - Extract brand facets
   - Find new brands (target 1000+/day)

7. **Change Detectors** (📋 Designed, not implemented)
   - Seller count changes
   - Buy box flips
   - BSR spikes
   - Only trigger evaluation on change

8. **Call Intelligence Forms** (📋 Designed, not implemented)
   - Pre-call prep UI
   - Post-call update UI
   - Assumption tracking UI

### Low Priority (Nice to Have)

9. **Full Worker Deployment** (12 workers designed, 2 deployed)
   - Deploy remaining 10 workers
   - Connect to queues
   - Test end-to-end flow

10. **AI Call Analysis** (Designed, not implemented)
    - Transcript extraction
    - Insight generation
    - Auto-update playbook

---

## 📊 WHAT'S WORKING RIGHT NOW

| Component | Status | Evidence |
|-----------|--------|----------|
| EC2 Production | ✅ Working | 107K brands, 33.7M ASINs verified |
| D1 ETL Sync | ⏳ Running | 1,771 brands synced, 1.7% complete |
| Main API Worker | ✅ Working | Health check passing |
| /api/stats/live | ✅ Working | Returns real data: 1,771 brands, $56.3M |
| Test ASIN Miner | ✅ Working | First test: 227ms, 111 ASINs found |
| Frontend Dashboard | ✅ Deployed | Live at reroute-platform.pages.dev |
| GitHub Repo | ✅ Active | 9 commits today, all systems documented |

---

## 🎯 NEXT ACTIONS (Priority Order)

### Today (High Impact, Low Effort)

1. ✅ **Wait for D1 sync to complete** (2-18 hours, automated)
2. 📋 **Apply smart-mining schema to D1** (5 minutes)
3. 📋 **Apply entity-resolution schema to D1** (5 minutes)
4. 📋 **Create CRM tables in D1** (10 minutes)

### This Week (High Impact, Medium Effort)

5. 📋 **Deploy triage worker** (4 hours)
   - Start classifying 107K brands
   - Run for 6 days continuous
   - Result: Know which are high-value

6. 📋 **Build sales CRM forms** (1 day)
   - Add contact form
   - Pre/post call forms
   - Deal creation form

7. 📋 **Start manual data entry** (ongoing)
   - Enter first 10 target companies
   - Add contacts from research calls
   - Track assumptions

### Next 2 Weeks (High Impact, High Effort)

8. 📋 **Deploy entity resolution worker** (2 days)
   - Multi-source lookup
   - Map 107K brands → parents
   - 5 days runtime

9. 📋 **Deploy category scraper** (2 days)
   - Find new brands
   - Target: 1000+/day

10. 📋 **Build change detectors** (3 days)
    - Seller count checks
    - Buy box monitoring
    - BSR tracking

---

## 💡 KEY INSIGHTS FROM TODAY

**What We Learned:**

1. **Workers win for mining** - 10x cheaper than EC2, faster processing (227ms vs 300ms)
2. **Stop re-mining known brands** - Focus 60% CPU on finding NEW brands (393K-893K to discover)
3. **Triage is critical** - Only 20% of brands have revenue, need 5-sec classification
4. **Entity resolution unlocks enterprise** - Map P&G → 48 brands = one $25K/mo account
5. **Every sales call is training data** - Build CRM that learns and gets smarter
6. **Build in parallel with fundraise** - Research = deal flow = demo material = PMF data

**What's Ready:**

- Infrastructure deployed (Workers, D1, EC2)
- Schemas designed (mining, entities, CRM)
- Testing protocols documented
- First test successful (Workers win)
- 107K brands + 33.7M ASINs verified

**What's Blocking:**

- D1 sync incomplete (1.7%, ETA 2-18h)
- Workers not deployed (design complete)
- CRM not built (schema complete)
- Entity resolution not running
- Sales process not tracking yet

**Timeline to MVP:**

- Week 1: D1 sync + schemas + triage worker + CRM
- Week 2: Entity resolution + change detection
- Week 3: Category scraper + full worker deployment
- Week 4: Polish + launch

---

## 📈 METRICS TO TRACK

### Technical Metrics
- [ ] D1 sync progress (target: 100%)
- [ ] Brands classified (target: 107K → high/medium/low)
- [ ] Parent companies identified (target: 5K-10K)
- [ ] New brands found/week (target: 1000+)
- [ ] Workers deployed (target: 13/13)

### Business Metrics
- [ ] Pipeline value (target: $450K ARR)
- [ ] Deals in motion (target: 20+)
- [ ] Assumptions validated (target: 50+)
- [ ] Contacts entered (target: 100+)
- [ ] Sales calls tracked (target: 30+)

### Product-Market Fit Metrics
- [ ] VP Brand Protection confirmation rate (target: >80%)
- [ ] MAP violation pain point mentions (target: >90%)
- [ ] Contract close rate (target: >60%)
- [ ] Average deal size (target: $15K/mo)
- [ ] Sales cycle length (target: <8 weeks)

---

**This document is the master reference for system status. Update after each major milestone.**
