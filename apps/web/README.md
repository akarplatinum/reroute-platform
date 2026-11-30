# ReRoute Platform - Complete Nuxt 4 Monorepo

Complete marketplace intelligence platform with 5 integrated products, agentic AI chat, and D1 database integration.

## 🚀 Products

1. **Marketing Website** (`/marketing`) - Landing page with features, pricing, CTAs
2. **Discovery Dashboard** (`/dashboard`) - Monitor 107K+ brands and marketplace data
3. **CRM Platform** (`/crm`) - Unified entity store for brands, resellers, investors
4. **Brand Portal** (`/portal`) - Reseller network management and MAP enforcement
5. **Admin Panel** (`/admin`) - System health, worker status, database monitoring

## 🤖 Agentic Chat

Press **CMD+K** anywhere to open the AI command palette:
- Natural language queries: "Show brands with >$1M revenue"
- Brand intelligence: "Find Built Bar profile"
- Data exploration: "List unauthorized resellers"
- Action execution: "Contact resellers below MAP"

## 🏗️ Architecture

- **Framework**: Nuxt 4 + Vue 3 + TypeScript
- **Styling**: Tailwind CSS + Dark-first design system
- **Database**: Cloudflare D1 (reroute-crm)
- **Deployment**: Cloudflare Pages
- **Infrastructure**: 5 Workers, D1, Queues, production data

## 🛠️ Development

```bash
# Install dependencies
npm install

# Start dev server
npm run dev

# Build for production
npm run build

# Deploy to Cloudflare Pages
npm run deploy
```

## 📊 Data Integration

Connected to live ReRoute infrastructure:
- **D1 Database**: `reroute-crm` (entities, relationships, activities)
- **API Endpoint**: `reroute-metrics.sean-ren.workers.dev`
- **Workers**: asin-monitor, entity-labeler, deal-scorer, priority-router
- **Production Data**: 107K brands, 1.2M listings, $2.4B monthly volume

## 🎨 Design System

Based on `/home/sean/reroute-repo/design/DESIGN-SYSTEM.md`:
- **Colors**: Dark-first (#0a0a0a primary, #3938dd accent)
- **Typography**: Inter (UI) + JetBrains Mono (metrics)
- **Components**: Buttons, cards, tables, forms
- **Spacing**: 8px base unit
- **Data viz**: Brand (#0E8F5E), Reseller (#B23A48), Gap (#B9781F)

## 📋 Requirements Checklist

- ✅ Nuxt 4 + TypeScript
- ✅ Tailwind CSS + shadcn-vue ready
- ✅ VC CRM as CORE product (not separate)
- ✅ Agentic chat (CMD+K, AI queries, tool execution)
- ✅ 5 products (Marketing, Dashboard, CRM, Brand Portal, Admin)
- ✅ Astra-inspired architecture (microkernel, clean separation)
- ✅ Cloudflare Pages deployment config
- ✅ D1 integration setup
- 🔄 Browser verification (pending deployment)

## 🚢 Deployment

```bash
# Set environment variables (use your own credentials)
export CLOUDFLARE_API_TOKEN="<your-cloudflare-api-token>"
export CLOUDFLARE_ACCOUNT_ID="<your-cloudflare-account-id>"

# Build and deploy
npm run build
npm run deploy
```

## 📖 Documentation

- Design specs: `/home/sean/reroute-repo/design/`
- Product docs: `/home/sean/reroute-repo/product/`
- Architecture: `ASTRA-REDESIGN-PROPOSAL.md`
- CRM integration: `VC-CRM-INTEGRATION.md`

## 🔗 Infrastructure

**D1 Databases**:
- `reroute-crm`: Main entity store
- `reroute-discovery-db`: Discovery data (407 MB, 4 tables)
- `reroute-ops-db`: Operations (807 MB)

**Workers**:
- `asin-monitor`: ASIN discovery from seller pages
- `entity-labeler`: Brand vs reseller classification
- `deal-scorer`: Opportunity scoring
- `priority-router`: High-value routing
- `reroute-metrics`: API endpoint

**Budget**: ~$67/month (5 Workers + D1 + Queues + Pages)

---

Built with ❤️ for ReRoute by Hermes Agent
