#!/bin/bash
# Deploy everything - frontend + all workers

set -e

echo "=========================================="
echo "  ReRoute Full Platform Deployment"
echo "=========================================="
echo ""

REPO_ROOT="/home/sean/reroute-platform"

# Step 1: Build everything
echo "→ Step 1: Building all apps..."
cd "$REPO_ROOT"
pnpm build
echo "✓ Build complete"
echo ""

# Step 2: Deploy workers
echo "→ Step 2: Deploying workers..."
bash "$REPO_ROOT/tools/scripts/deploy-workers.sh"
echo ""

# Step 3: Deploy frontend
echo "→ Step 3: Deploying frontend..."
bash "$REPO_ROOT/tools/scripts/deploy-frontend.sh"
echo ""

echo "=========================================="
echo "  ✓ Full Platform Deployed!"
echo "=========================================="
echo ""
echo "Frontend: https://reroute-platform.pages.dev"
echo "API: https://reroute-data-api.reroute-f61.workers.dev"
echo "Workers: 13 deployed"
echo ""
echo "Next: Verify all endpoints and check D1 sync status"
