# DataDog Bridge Worker

Cloudflare Worker that forwards metrics from other workers to DataDog and triggers Telegram alerts on anomalies.

## Deployment

**Status:** ✅ Deployed to https://datadog-bridge.reroute-f61.workers.dev/

## Endpoints

- `GET /` - Health check (returns "DataDog Bridge OK")
- `POST /metric` - Forward metric to DataDog and check thresholds
- `POST /alert` - Send alert to Telegram

## Configuration

### Secrets Required

Before the worker can send metrics or alerts, set these secrets:

```bash
cd ~/cerebro-os/workers/datadog-bridge
npx wrangler secret put DATADOG_API_KEY
npx wrangler secret put TELEGRAM_BOT_TOKEN
```

### Environment Variables

- `TELEGRAM_CHAT_ID`: `7156365371` (configured in wrangler.toml)

## Usage

### Send a Metric

```bash
curl -X POST https://datadog-bridge.reroute-f61.workers.dev/metric \
  -H "Content-Type: application/json" \
  -d '{
    "name": "cerebro.worker.execution_time",
    "value": 123.45,
    "threshold": 200,
    "tags": ["worker:parent-discovery", "env:production"]
  }'
```

If `value > threshold`, a Telegram alert is automatically sent.

### Send an Alert

```bash
curl -X POST https://datadog-bridge.reroute-f61.workers.dev/alert \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Worker Error",
    "message": "parent-discovery worker failed with timeout"
  }'
```

## Testing

```bash
# Health check
curl https://datadog-bridge.reroute-f61.workers.dev/
# Expected: "DataDog Bridge OK"
```

## Redeploy

```bash
npm run deploy:datadog-bridge
# or
cd ~/cerebro-os/workers/datadog-bridge && npx wrangler deploy
```

## Next Steps

1. Set the required secrets (DATADOG_API_KEY and TELEGRAM_BOT_TOKEN)
2. Update other workers to send metrics to this bridge
3. Configure DataDog dashboards for Cerebro-OS metrics
