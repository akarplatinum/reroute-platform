# Quick Reference: Delegation Analyzer API

## 🌐 Deployed URL
https://delegation-analyzer.reroute-f61.workers.dev

## 📋 Endpoints

### Health Check
```bash
curl https://delegation-analyzer.reroute-f61.workers.dev/health
```

### List Models
```bash
curl https://delegation-analyzer.reroute-f61.workers.dev/models
```

### Analyze Task
```bash
curl -X POST https://delegation-analyzer.reroute-f61.workers.dev/analyze \
  -H "Content-Type: application/json" \
  -d '{"task": "YOUR TASK HERE", "context": "OPTIONAL CONTEXT"}'
```

### Decompose Task
```bash
curl -X POST https://delegation-analyzer.reroute-f61.workers.dev/decompose \
  -H "Content-Type: application/json" \
  -d '{"task": "YOUR TASK HERE", "context": "OPTIONAL CONTEXT"}'
```

## 📂 Files Created

- `index.ts` - Main worker (443 lines)
- `wrangler.toml` - Cloudflare config
- `deploy.sh` - Deployment script
- `test.sh` - Test suite (125 lines)
- `README.md` - Full documentation
- `DEPLOYMENT.md` - Deployment summary

## 🎯 Key Features

✅ Fast (<100ms edge compute)
✅ Smart model selection (Haiku/Sonnet/Opus)
✅ Automatic task decomposition
✅ Cost estimation
✅ File count detection
✅ Technology stack analysis
✅ Integration complexity scoring

## 💰 Pricing

- **Haiku**: $0.00025/1K tokens (simple tasks)
- **Sonnet**: $0.003/1K tokens (medium tasks)
- **Opus**: $0.015/1K tokens (complex tasks)

## 🔧 Redeploy

```bash
cd /home/sean/cerebro-os/workers/delegation-analyzer
./deploy.sh
```
