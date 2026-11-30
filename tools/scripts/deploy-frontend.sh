#!/bin/bash
# Deploy frontend to Cloudflare Pages

set -e

echo "=================================="
echo "  ReRoute Frontend Deployment"
echo "=================================="
echo ""

cd /home/sean/reroute-platform/apps/web

echo "1. Building frontend..."
pnpm build

echo ""
echo "2. Deploying to Cloudflare Pages..."
wrangler pages deploy .output/public \
  --project-name=reroute-platform \
  --branch=main

echo ""
echo "✓ Frontend deployed!"
echo "URL: https://reroute-platform.pages.dev"
