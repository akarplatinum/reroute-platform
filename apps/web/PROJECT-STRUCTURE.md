# ReRoute Platform - Project Structure

```
/home/sean/reroute-monorepo/
├── .env.example                 # Environment variables template (DO NOT commit .env)
├── .gitignore                   # Enhanced security patterns
├── README.md                    # Project overview and setup
├── SECURITY-REVIEW.md           # Comprehensive security audit (14KB)
├── DEPLOYMENT.md                # Step-by-step deployment guide
├── BUILD-VERIFICATION.md        # Build status and verification report
├── ENGINEERING-STANDARDS.md     # Code quality standards
│
├── package.json                 # Dependencies (Nuxt 4, Vue 3, TypeScript)
├── nuxt.config.ts              # Nuxt configuration
├── tsconfig.json               # TypeScript strict mode config
├── tailwind.config.ts          # Design system tokens
├── wrangler.toml               # Cloudflare Pages deployment config
│
├── app.vue                     # Root Vue application
│
├── layouts/
│   └── default.vue             # Main layout with sidebar navigation
│
├── pages/
│   ├── index.vue               # Redirect to marketing
│   ├── marketing.vue           # 🚀 Landing page with features & CTAs
│   ├── dashboard.vue           # 📊 Discovery Dashboard (107K brands)
│   ├── crm.vue                 # 👥 CRM Platform (entities & pipeline)
│   ├── portal.vue              # 🏢 Brand Portal (reseller management)
│   └── admin.vue               # ⚙️ Admin Panel (workers & monitoring)
│
├── components/
│   └── CommandPalette.vue      # 🤖 Agentic chat (CMD+K)
│
├── assets/
│   └── css/
│       └── tailwind.css        # Global styles & design system
│
└── public/
    └── index.html              # HTML entry point

Total Files: 25
Lines of Code: ~1,200
Components: 11 Vue files
Documentation: 5 markdown files
```

## Page Routing

| Route | File | Description |
|-------|------|-------------|
| `/` | `pages/index.vue` | Redirects to `/marketing` |
| `/marketing` | `pages/marketing.vue` | Landing page (hero, features, CTAs) |
| `/dashboard` | `pages/dashboard.vue` | Discovery Dashboard (brand monitoring) |
| `/crm` | `pages/crm.vue` | CRM Platform (entity management) |
| `/portal` | `pages/portal.vue` | Brand Portal (reseller enforcement) |
| `/admin` | `pages/admin.vue` | Admin Panel (system monitoring) |

## Component Architecture

### Layouts
- `default.vue`: Sidebar navigation + main content area
  - Includes navigation links for all 5 products
  - CMD+K shortcut integration
  - Dark theme wrapper

### Pages (Product Views)
Each page follows the pattern:
```vue
<template>
  <NuxtLayout name="default">
    <!-- Page-specific content -->
  </NuxtLayout>
</template>

<script setup lang="ts">
  // Page logic
</script>
```

### Components
- `CommandPalette.vue`: AI-powered chat interface
  - Teleports to body (overlay)
  - Keyboard shortcuts (CMD+K, ESC)
  - Query input + response rendering
  - Quick actions menu

## Design System

Implemented in `tailwind.config.ts` and `assets/css/tailwind.css`:

**Colors**:
- Dark surfaces: `#0a0a0a`, `#161616`, `#1f1f1f`
- Accent: `#3938dd` (electric indigo)
- Data viz: `#0E8F5E` (brand), `#B23A48` (reseller), `#B9781F` (gap)

**Typography**:
- UI: Inter (400-900 weights)
- Metrics: JetBrains Mono

**Components**:
- `.btn` (primary, secondary, ghost, danger)
- `.card` (with hover states)
- `.metric` (monospace formatting)

## Configuration Files

### `nuxt.config.ts`
- Nuxt 4 configuration
- Tailwind CSS integration
- Runtime config for environment variables
- Cloudflare Pages preset

### `wrangler.toml`
- Cloudflare Pages deployment
- D1 database bindings
- Environment variable instructions (no secrets committed)

### `package.json`
```json
{
  "dependencies": {
    "@nuxt/ui": "^2.18.7",
    "nuxt": "^3.13.0",
    "vue": "^3.4.0"
  },
  "scripts": {
    "dev": "nuxt dev",
    "build": "nuxt build",
    "deploy": "wrangler pages deploy .output/public"
  }
}
```

## Documentation

### README.md (3.5KB)
- Project overview
- Product descriptions
- Quick start guide
- Architecture summary

### SECURITY-REVIEW.md (14KB)
- Comprehensive security audit
- 10-point security checklist
- Code quality metrics
- Production readiness assessment

### DEPLOYMENT.md (3.5KB)
- Step-by-step deployment guide
- Environment variable setup
- Troubleshooting tips
- Production checklist

### BUILD-VERIFICATION.md (12KB)
- Build status report
- Product feature verification
- Design system compliance check
- Handoff checklist for Benji

### ENGINEERING-STANDARDS.md (11KB)
- Code quality standards
- Best practices
- Architecture decisions
- Testing strategy

## Data Flow

```
User Input → Vue Component → Sample Data → UI Render
                                 ↓
                          (Future: D1 Query)
                                 ↓
                          (Future: AI Processing)
```

**Current**: Static sample data for demo  
**Production**: Replace with live D1 queries and Bedrock AI

## Security Architecture

```
Environment Variables (.env) → NOT COMMITTED
         ↓
  wrangler.toml → Sanitized (no secrets)
         ↓
  Cloudflare Dashboard → Environment Variables
         ↓
  Runtime Config → Application
```

**Security Layers**:
1. `.env.example` templates (never commit .env)
2. `.gitignore` prevents secret leaks
3. `wrangler.toml` has security comments
4. No hardcoded credentials in source code

## Build Pipeline

```bash
1. npm install          # Install dependencies
2. npm run build        # Nuxt builds to .output/public/
3. npm run deploy       # Wrangler uploads to Cloudflare Pages
4. Browser verification # MCP tools verify pages render
```

## Integration Points

### Cloudflare Infrastructure
- **Workers**: 5 workers (asin-monitor, entity-labeler, deal-scorer, priority-router, reroute-metrics)
- **D1 Database**: `reroute-crm` (entities, relationships, activities tables)
- **Pages**: Static site hosting + functions
- **CDN**: Global edge network

### External APIs (Future)
- AWS Bedrock (AI chat)
- Keepa (price history)
- Amazon SP-API (listing data)

## Development Workflow

```bash
# Start dev server
npm run dev

# Access at http://localhost:3000
# Hot module reload enabled
# TypeScript type checking active
```

## Deployment Workflow

```bash
# Production build
npm run build

# Preview locally
npm run preview

# Deploy to Cloudflare
npm run deploy

# Verify at https://reroute-platform.pages.dev
```

## File Size Summary

| Category | Size | Files |
|----------|------|-------|
| Vue Components | ~35 KB | 11 files |
| Configuration | ~8 KB | 5 files |
| Documentation | ~44 KB | 5 files |
| Styles | ~2 KB | 1 file |
| **Total** | **~89 KB** | **25 files** |

(Excluding node_modules: ~341 MB, 3,500+ files)

---

**Last Updated**: 2026-11-29  
**Version**: 1.0.0  
**Status**: Production-ready for demo/staging
