#!/bin/bash
set -e
WORKERS=(api-gateway asin-miner parent-discovery marketplace-sync spapi-sync quality-monitor delegation-analyzer datadog-bridge seller-tracker buybox-monitor bsr-estimator jihad-detector portfolio-scanner)
for worker in "${WORKERS[@]}"; do
    echo "Deploying $worker..."
    if [ "$worker" = "api-gateway" ]; then
        cd apps/api-gateway
    else
        cd workers/$worker
    fi
    wrangler deploy
    cd - > /dev/null
done
echo "✅ All workers deployed!"
