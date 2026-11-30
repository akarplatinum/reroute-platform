#!/usr/bin/env bash
set -euo pipefail

# Mining Platform Comparison Test Runner
# Runs identical mining tasks on Workers and EC2, compares results

echo "════════════════════════════════════════════════════════════════"
echo "    MINING PLATFORM COMPARISON: Workers vs EC2"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Test configuration
TEST_BRAND="${1:-La Roche-Posay}"
TEST_PHASE="${2:-phase1}"

echo "Test Configuration:"
echo "  Brand: $TEST_BRAND"
echo "  Phase: $TEST_PHASE"
echo "  Time: $(date -u +"%Y-%m-%d %H:%M:%S UTC")"
echo ""

# Create results directory
RESULTS_DIR="/home/sean/mining-comparison-results"
mkdir -p "$RESULTS_DIR"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
RESULTS_FILE="$RESULTS_DIR/test_${TIMESTAMP}.json"

echo "Results will be saved to: $RESULTS_FILE"
echo ""

# Test 1: Workers
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "TEST 1: Cloudflare Workers"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

WORKERS_START=$(date +%s%3N)
WORKERS_RESULT=$(curl -s -X POST \
  "https://cerebro-asin-miner.reroute-f61.workers.dev/mine" \
  -H "Content-Type: application/json" \
  -d "{\"brand\":\"$TEST_BRAND\",\"test_phase\":\"$TEST_PHASE\"}" \
  2>&1 || echo '{"error":"Workers request failed"}')
WORKERS_END=$(date +%s%3N)
WORKERS_DURATION=$((WORKERS_END - WORKERS_START))

echo "Duration: ${WORKERS_DURATION}ms"
echo "Response: $WORKERS_RESULT" | jq . 2>/dev/null || echo "$WORKERS_RESULT"
echo ""

# Test 2: EC2
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "TEST 2: EC2 Instance"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

EC2_START=$(date +%s%3N)

# Run via SSM
CMD_ID=$(aws ssm send-command \
  --instance-ids i-0fdeab5f9eaf86ff1 \
  --region us-east-1 \
  --document-name "AWS-RunShellScript" \
  --comment "Mining comparison test" \
  --parameters "commands=[\"cd /home/ec2-user/miners && python3 test_asin_miner.py '$TEST_BRAND' '$TEST_PHASE'\"]" \
  --query 'Command.CommandId' \
  --output text 2>&1)

echo "Command ID: $CMD_ID"
echo "Waiting for completion..."

# Wait for result
sleep 8

EC2_RESULT=$(aws ssm get-command-invocation \
  --command-id "$CMD_ID" \
  --instance-id i-0fdeab5f9eaf86ff1 \
  --region us-east-1 \
  --query 'StandardOutputContent' \
  --output text 2>&1 || echo '{"error":"EC2 request failed"}')

EC2_END=$(date +%s%3N)
EC2_DURATION=$((EC2_END - EC2_START))

echo "Duration: ${EC2_DURATION}ms"
echo "Response: $EC2_RESULT" | jq . 2>/dev/null || echo "$EC2_RESULT"
echo ""

# Compare results
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "COMPARISON RESULTS"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Parse results
WORKERS_ASINS=$(echo "$WORKERS_RESULT" | jq -r '.asins // 0' 2>/dev/null || echo "0")
EC2_ASINS=$(echo "$EC2_RESULT" | jq -r '.asins // 0' 2>/dev/null || echo "0")

WORKERS_SUCCESS=$(echo "$WORKERS_RESULT" | jq -r '.success // false' 2>/dev/null || echo "false")
EC2_SUCCESS=$(echo "$EC2_RESULT" | jq -r '.success // false' 2>/dev/null || echo "false")

echo ""
printf "%-20s %-15s %-15s %-10s\n" "Metric" "Workers" "EC2" "Winner"
echo "────────────────────────────────────────────────────────────────"
printf "%-20s %-15s %-15s %-10s\n" "Duration (ms)" "$WORKERS_DURATION" "$EC2_DURATION" \
  "$([ $WORKERS_DURATION -lt $EC2_DURATION ] && echo "Workers" || echo "EC2")"
printf "%-20s %-15s %-15s %-10s\n" "ASINs Found" "$WORKERS_ASINS" "$EC2_ASINS" \
  "$([ $WORKERS_ASINS -gt $EC2_ASINS ] && echo "Workers" || echo "EC2")"
printf "%-20s %-15s %-15s %-10s\n" "Success" "$WORKERS_SUCCESS" "$EC2_SUCCESS" \
  "$([ "$WORKERS_SUCCESS" = "true" ] && [ "$EC2_SUCCESS" = "true" ] && echo "Both" || \
    ([ "$WORKERS_SUCCESS" = "true" ] && echo "Workers" || echo "EC2"))"
echo ""

# Save combined results
cat > "$RESULTS_FILE" <<EOF
{
  "test_id": "${TIMESTAMP}",
  "test_phase": "${TEST_PHASE}",
  "brand": "${TEST_BRAND}",
  "timestamp": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
  "workers": {
    "duration_ms": ${WORKERS_DURATION},
    "result": ${WORKERS_RESULT}
  },
  "ec2": {
    "duration_ms": ${EC2_DURATION},
    "result": ${EC2_RESULT}
  },
  "comparison": {
    "speed_winner": "$([ $WORKERS_DURATION -lt $EC2_DURATION ] && echo "workers" || echo "ec2")",
    "volume_winner": "$([ $WORKERS_ASINS -gt $EC2_ASINS ] && echo "workers" || echo "ec2")",
    "speed_advantage_percent": $(echo "scale=2; (($EC2_DURATION - $WORKERS_DURATION) / $EC2_DURATION) * 100" | bc -l 2>/dev/null || echo "0")
  }
}
EOF

echo "✅ Results saved to: $RESULTS_FILE"
echo ""
echo "════════════════════════════════════════════════════════════════"
echo "    Test Complete!"
echo "════════════════════════════════════════════════════════════════"
