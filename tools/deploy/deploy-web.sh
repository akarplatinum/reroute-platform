#!/bin/bash
set -e
cd apps/web
pnpm build
wrangler pages deploy .output/public --project-name reroute-platform --branch main
echo "✅ Frontend deployed!"
