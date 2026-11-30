# Deployment Guide - ReRoute Platform

## Quick Deploy to Cloudflare Pages

### Prerequisites
1. Cloudflare account with API token
2. Node.js 18+ installed
3. `wrangler` CLI configured

### Step 1: Set Environment Variables

```bash
# Export your Cloudflare credentials
export CLOUDFLARE_API_TOKEN="your-api-token-here"
export CLOUDFLARE_ACCOUNT_ID="your-account-id-here"

# Or add to .env file (do NOT commit)
cp .env.example .env
# Edit .env with your credentials
```

### Step 2: Install Dependencies

```bash
cd /home/sean/reroute-monorepo
npm install --production
```

### Step 3: Build the Application

```bash
npm run build
```

This generates a static site in `.output/public/`

### Step 4: Deploy to Cloudflare Pages

```bash
# First-time deployment
wrangler pages deploy .output/public --project-name=reroute-platform

# Subsequent deployments
npm run deploy
```

### Step 5: Configure Environment Variables in Cloudflare Dashboard

1. Go to https://dash.cloudflare.com
2. Navigate to Pages > reroute-platform > Settings > Environment Variables
3. Add these variables:
   - `D1_DATABASE_ID`: Your D1 database UUID
   - `API_ENDPOINT`: Your metrics API endpoint
   - `CLOUDFLARE_ACCOUNT_ID`: Your account ID

### Step 6: Bind D1 Database

In `wrangler.toml`, the D1 binding is already configured:

```toml
[[d1_databases]]
binding = "DB"
database_name = "reroute-crm"
database_id = "your-database-id-here"
```

Replace `your-database-id-here` with your actual D1 database UUID, then:

```bash
wrangler pages deploy .output/public
```

## Alternative: Local Development

```bash
# Start dev server (requires full npm install)
npm run dev

# Access at http://localhost:3000
```

## Verification

After deployment, verify:
1. Visit your Cloudflare Pages URL (e.g., `https://reroute-platform.pages.dev`)
2. Check all 5 pages load:
   - `/marketing` - Landing page
   - `/dashboard` - Discovery dashboard
   - `/crm` - CRM platform
   - `/portal` - Brand portal
   - `/admin` - Admin panel
3. Test CMD+K command palette
4. Verify design system (dark theme, correct colors)

## Troubleshooting

### Build Fails
- Check Node.js version: `node --version` (needs 18+)
- Clear cache: `rm -rf .nuxt node_modules && npm install`

### Deployment Fails
- Verify wrangler is authenticated: `wrangler whoami`
- Check API token permissions (needs Workers and Pages access)

### Pages Don't Load
- Check browser console for errors
- Verify Cloudflare Pages is active (not paused)
- Check environment variables are set correctly

## Production Checklist

Before going live:
- [ ] All environment variables set via Cloudflare dashboard
- [ ] SSL/TLS certificate active (Cloudflare auto-provisions)
- [ ] Custom domain configured (optional)
- [ ] D1 database connected and seeded
- [ ] Security headers configured
- [ ] Rate limiting enabled
- [ ] Authentication implemented

## Monitoring

Monitor deployment health:
- Cloudflare Analytics: Track page views, performance
- Wrangler tail: Stream worker logs
- D1 metrics: Query performance, storage usage

```bash
# View deployment logs
wrangler pages deployment tail

# Check D1 database stats
wrangler d1 info reroute-crm
```

## Rollback

If issues occur:

```bash
# List deployments
wrangler pages deployment list --project-name=reroute-platform

# Promote a previous deployment
wrangler pages deployment promote <deployment-id>
```

---

**Support**: Review `SECURITY-REVIEW.md` for security best practices and `README.md` for architecture details.
