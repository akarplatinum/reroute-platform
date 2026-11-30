#!/bin/bash
# Deploy delegation-analyzer worker to Cloudflare Workers

set -e

echo "🚀 Deploying delegation-analyzer to Cloudflare Workers"
echo "=================================================="

# Change to worker directory
cd "$(dirname "$0")"

# Check if wrangler is installed
if ! command -v wrangler &> /dev/null; then
    echo "❌ wrangler CLI not found. Installing..."
    npm install -g wrangler
fi

# Check if logged in
if ! wrangler whoami &> /dev/null; then
    echo "❌ Not logged in to Cloudflare. Run: wrangler login"
    exit 1
fi

echo ""
echo "📦 Deploying worker..."
wrangler deploy

echo ""
echo "✅ Deployment complete!"
echo ""
echo "📋 Worker URL will be shown above"
echo ""
echo "🧪 Test endpoints:"
echo "   POST /analyze - Analyze task complexity"
echo "   POST /decompose - Split tasks into subtasks"
echo "   GET /models - List available models"
echo "   GET /health - Health check"
echo ""
echo "Example test:"
echo '  curl -X POST https://delegation-analyzer.SUBDOMAIN.workers.dev/analyze \\'
echo '    -H "Content-Type: application/json" \\'
echo '    -d '"'"'{"task": "Build 20 TypeScript files for brand hierarchy"}'"'"''
echo ""
