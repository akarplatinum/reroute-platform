#!/bin/bash
set -e
echo "🚀 Deploying ReRoute Platform..."
wrangler d1 migrations apply cerebro-os --remote
./tools/deploy/deploy-web.sh
./tools/deploy/deploy-workers.sh
echo "✅ Deployment complete!"
