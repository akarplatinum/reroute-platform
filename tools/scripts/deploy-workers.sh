#!/bin/bash
# Deploy all ReRoute workers to Cloudflare

set -e

echo "=================================="
echo "  ReRoute Workers Deployment"
echo "=================================="
echo ""

WORKERS_DIR="/home/sean/reroute-platform/workers"
DEPLOYED=0
FAILED=0

cd "$WORKERS_DIR"

for worker in */; do
    worker_name=$(basename "$worker")
    
    echo "→ Deploying $worker_name..."
    
    if cd "$WORKERS_DIR/$worker_name" && [ -f "wrangler.toml" ]; then
        if wrangler deploy 2>&1 | tee /tmp/deploy-$worker_name.log; then
            echo "  ✓ $worker_name deployed"
            DEPLOYED=$((DEPLOYED + 1))
        else
            echo "  ✗ $worker_name failed"
            FAILED=$((FAILED + 1))
        fi
    else
        echo "  ⚠ Skipped (no wrangler.toml)"
    fi
    
    echo ""
done

echo "=================================="
echo "  Deployment Summary"
echo "=================================="
echo "Deployed: $DEPLOYED"
echo "Failed: $FAILED"
echo ""

if [ $FAILED -gt 0 ]; then
    echo "⚠ Some workers failed. Check logs in /tmp/deploy-*.log"
    exit 1
else
    echo "✓ All workers deployed successfully!"
fi
