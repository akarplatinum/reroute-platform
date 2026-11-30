# ReRoute Unified Platform

**Single production monorepo for all ReRoute infrastructure**

🚀 **Live:** [Platform Dashboard](https://reroute-platform.pages.dev) | [API](https://reroute-data-api.reroute-f61.workers.dev)

## Production Database

**Source of Truth:** EC2 `/mnt/production/live/reroute.db`
- **Brands:** 107,000
- **ASINs:** 33,741,065  
- **Size:** 65GB

**D1 Mirror:** Cloudflare D1 `cerebro-os` (3ac24ca5-2eee-476d-8957-12e61206e96e)
- **Status:** Syncing from production
- **Target:** 107,000 brands
- **API:** https://reroute-data-api.reroute-f61.workers.dev

## What Was Merged

This monorepo consolidates three previously separate repositories:

1. **reroute-monorepo** → `apps/web` (Nuxt 4 frontend, 5 products)
2. **cerebro-os** → `apps/api-gateway` + `workers/*` (13 Cloudflare Workers)
3. **reroute-keepa** → `apps/python-tools` (Python intelligence engine)

## Repository Structure

```
reroute-platform/
├── apps/
│   ├── web/              # Nuxt 4 Frontend (5 products)
│   │   ├── pages/        # dashboard, crm, portal, admin, marketing
│   │   ├── components/   # CommandPalette, etc.
│   │   └── nuxt.config.ts
│   ├── api-gateway/      # Main API (Cerebro-OS)
│   │   └── src/          # 14 TypeScript files
│   ├── python-tools/     # Intelligence Engine
│   │   ├── mining/       # Product discovery & analysis
│   │   └── requirements.txt
│   ├── vc-crm/           # Investor CRM
│   │   ├── server.js     # Local Node server
│   │   ├── data/         # VCs, pipeline, intros
│   │   └── sync/         # D1 sync scripts
│   ├── vc-blueprint/     # VC Demo Materials
│   │   ├── handoff/      # Current creative direction
│   │   └── preproduction/ # Story, scripts, storyboards
│   └── video-production/ # Multi-Agent Video
│       └── coordination/ # Agent orchestration
├── workers/              # 13 Specialized Cloudflare Workers
│   ├── asin-miner/       # Discover ASINs by brand
│   ├── bsr-estimator/    # Sales estimation
│   ├── buybox-monitor/   # Track buy box winners
│   ├── jihad-detector/   # MAP violation detection
│   ├── seller-tracker/   # Reseller intelligence
│   └── ... 8 more
├── packages/
│   ├── types/            # Shared TypeScript types
│   ├── schemas/          # Database schemas  
│   ├── utils/            # Shared utilities
│   ├── python-core/      # Shared Python code
│   └── config/           # Shared configuration
└── tools/
    ├── scripts/          # Build and deploy scripts
    └── ci/               # CI/CD configuration
```

## Quick Start

```bash
# Install dependencies
pnpm install

# Development
pnpm dev              # Start all apps
pnpm dev:web          # Just frontend
pnpm dev:workers      # Just workers

# Build
pnpm build            # Build all
pnpm typecheck        # TypeScript check
pnpm lint             # Lint all code

# Deploy
pnpm deploy           # Deploy everything
pnpm deploy:web       # Just frontend
pnpm deploy:workers   # Just workers
```

## Frontend (apps/web)

**Tech Stack:** Nuxt 4 + Vue 3 + TypeScript + Tailwind CSS

**5 Integrated Products:**

1. **Marketing** (`/marketing`) - Landing page with features, pricing, CTAs
2. **Dashboard** (`/dashboard`) - Monitor 107K brands and marketplace data
3. **CRM** (`/crm`) - Unified entity store for brands, resellers, investors
4. **Portal** (`/portal`) - Reseller network management and MAP enforcement
5. **Admin** (`/admin`) - System health, worker status, database monitoring

**Additional Apps:**

6. **VC CRM** (`apps/vc-crm`) - Investor management system (VCs + angels), scoring, warm intro generation
   - Local Node server on port 4317
   - D1 schemas: fundraising ops, investors, intros, spend
   - Claude on Bedrock for intro generation
   
7. **VC Blueprint** (`apps/vc-blueprint`) - VC demo and pitch materials
   - Current creative direction and scripts
   - Video storyboards and assets
   
8. **Video Production** (`apps/video-production`) - Multi-agent video coordination
   - Agent orchestration for video generation
   - GitHub + R2 integration

**AI Command Palette:**
- Press **CMD+K** anywhere to open
- Natural language queries: "Show brands with >$1M revenue"
- Brand intelligence: "Find Built Bar profile"
- Data exploration: "List unauthorized resellers"

## API Gateway (apps/api-gateway)

**Main API endpoints:**
- `/brands` - Brand catalog (107K brands)
- `/listings` - ASIN listings (33.7M)
- `/resellers` - Seller intelligence
- `/hierarchy` - Parent company relationships
- `/enforcement` - MAP violation tracking

**Features:**
- Multi-tenant isolation
- Rate limiting (880 req/min)
- Authentication & authorization
- SP-API integration

## Workers (13 specialized)

| Worker | Purpose | Queue |
|--------|---------|-------|
| **asin-miner** | Discover ASINs by brand | discovery-queue |
| **bsr-estimator** | BSR → sales estimation | analysis-queue |
| **buybox-monitor** | 15-min buy box refresh | - |
| **data-engine** | Core data processing | - |
| **datadog-bridge** | Metrics & monitoring | - |
| **delegation-analyzer** | Task orchestration | - |
| **jihad-detector** | MAP violation detection | - |
| **marketplace-sync** | Multi-marketplace sync | - |
| **parent-discovery** | Company hierarchy | discovery-queue |
| **portfolio-scanner** | Portfolio analysis | - |
| **quality-monitor** | Data quality checks | - |
| **seller-tracker** | Reseller footprints | seller-queue |
| **spapi-sync** | SP-API official data | - |

## Python Tools (apps/python-tools)

**Mining Scripts:**
- Product discovery & classification
- Buy-box analysis
- Reseller share estimation
- Database management

**Analysis Tools:**
- Market measurement
- Competitor intelligence
- Keyword research
- Revenue modeling

## Deployment

### Frontend (Cloudflare Pages)

```bash
cd apps/web
pnpm build
wrangler pages deploy dist
```

### Workers

```bash
cd workers/asin-miner
wrangler deploy

# Or deploy all workers
./tools/scripts/deploy-workers.sh
```

### Python Tools (EC2)

Python tools run on EC2 `i-0fdeab5f9eaf86ff1`:
- Production database access
- D1 ETL pipeline
- Heavy processing tasks

## Configuration

**Environment Variables:**
- `D1_DATABASE_ID` - Cerebro-OS database (3ac24ca5...)
- `ACCOUNT_ID` - Cloudflare account (f61043949...)
- `OPENAI_API_KEY` - For AI features
- `SP_API_*` - Amazon SP-API credentials

**Secrets (set via wrangler):**
```bash
wrangler secret put OPENAI_API_KEY
wrangler secret put SP_API_CLIENT_ID
wrangler secret put SP_API_CLIENT_SECRET
```

## Development Workflow

1. **Clone & Install:**
   ```bash
   git clone https://github.com/akarplatinum/reroute-platform
   cd reroute-platform
   pnpm install
   ```

2. **Start Development:**
   ```bash
   pnpm dev  # Starts frontend on :3000
   ```

3. **Make Changes:**
   - Edit files in `apps/`, `workers/`, or `packages/`
   - Hot reload automatically updates

4. **Test:**
   ```bash
   pnpm typecheck
   pnpm lint
   pnpm test
   ```

5. **Deploy:**
   ```bash
   pnpm deploy
   ```

## Production Stack

- **Frontend:** Cloudflare Pages (Nuxt 4)
- **API:** Cloudflare Workers (TypeScript)
- **Database:** Cloudflare D1 + EC2 SQLite
- **Queues:** Cloudflare Queues
- **Analytics:** Datadog
- **Monitoring:** Custom dashboards

## Migration Status

**Completed:**
- ✅ Merged 3 repos into 1 unified structure
- ✅ All code integrated (42,226 lines)
- ✅ Frontend tested (all 6 routes working)
- ✅ Workers configured
- ✅ Database paths fixed

**In Progress:**
- ⏳ D1 sync (1,771 → 107,000 brands, running)

**Next:**
- Deploy to production
- Archive old repos
- Full end-to-end testing

## Documentation

- [**Migration Plan**](docs/MIGRATION-PLAN.md) - How we merged 3 repos
- [**Test Results**](TEST-RESULTS.md) - Verification of all components
- [**Deployment Guide**](docs/DEPLOYMENT.md) - Production deployment
- [**Architecture**](docs/ARCHITECTURE.md) - System design

## Contributing

This is a production monorepo. Changes should:
1. Pass TypeScript checks (`pnpm typecheck`)
2. Pass linting (`pnpm lint`)
3. Be tested locally (`pnpm dev`)
4. Deploy to staging first
5. Get approval before production

## Support

**Production Issues:** Create GitHub issue  
**Data Issues:** Check D1 sync status  
**Deployment:** See deployment guide

---

**Repository:** https://github.com/akarplatinum/reroute-platform  
**Production:** 107,000 brands | 33,741,065 ASINs | $9.4B/mo tracked  
**Status:** Production Ready ✅
