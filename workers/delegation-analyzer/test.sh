#!/bin/bash
# Test suite for delegation-analyzer worker

WORKER_URL="https://delegation-analyzer.reroute-f61.workers.dev"

echo "🧪 Testing Delegation Analyzer Worker"
echo "======================================"
echo ""

# Test 1: Health check
echo "Test 1: Health Check"
echo "---------------------"
response=$(curl -s "$WORKER_URL/health")
echo "$response"
status=$(echo "$response" | grep -o '"status":"ok"')
if [ -n "$status" ]; then
    echo "✅ PASS"
else
    echo "❌ FAIL"
fi
echo ""

# Test 2: Get models
echo "Test 2: Get Models"
echo "------------------"
response=$(curl -s "$WORKER_URL/models")
echo "$response" | head -c 500
echo "..."
count=$(echo "$response" | grep -o '"count":3')
if [ -n "$count" ]; then
    echo "✅ PASS - 3 models returned"
else
    echo "❌ FAIL"
fi
echo ""

# Test 3: Analyze simple task
echo "Test 3: Analyze Simple Task (1-2 files)"
echo "----------------------------------------"
response=$(curl -s -X POST "$WORKER_URL/analyze" \
  -H "Content-Type: application/json" \
  -d '{"task": "Fix bug in config.ts"}')
echo "$response"
model=$(echo "$response" | grep -o 'haiku')
if [ -n "$model" ]; then
    echo "✅ PASS - Recommended Haiku for simple task"
else
    echo "⚠️  Different model recommended"
fi
echo ""

# Test 4: Analyze medium task
echo "Test 4: Analyze Medium Task (5 files)"
echo "--------------------------------------"
response=$(curl -s -X POST "$WORKER_URL/analyze" \
  -H "Content-Type: application/json" \
  -d '{"task": "Build REST API with 5 endpoints"}')
echo "$response"
model=$(echo "$response" | grep -o 'sonnet')
if [ -n "$model" ]; then
    echo "✅ PASS - Recommended Sonnet for medium task"
else
    echo "⚠️  Different model recommended"
fi
echo ""

# Test 5: Analyze complex task
echo "Test 5: Analyze Complex Task (20 files)"
echo "----------------------------------------"
response=$(curl -s -X POST "$WORKER_URL/analyze" \
  -H "Content-Type: application/json" \
  -d '{"task": "Build complete brand hierarchy with 20 TypeScript files", "context": "Include schema, workers, types"}')
echo "$response"
should_split=$(echo "$response" | grep -o '"should_split":true')
if [ -n "$should_split" ]; then
    echo "✅ PASS - Correctly identified task needs splitting"
else
    echo "❌ FAIL"
fi
echo ""

# Test 6: Decompose task
echo "Test 6: Decompose Task into Subtasks"
echo "-------------------------------------"
response=$(curl -s -X POST "$WORKER_URL/decompose" \
  -H "Content-Type: application/json" \
  -d '{
    "task": "Build worker system",
    "context": "Files:\n- worker1.ts\n- worker2.ts\n- worker3.ts\n- worker4.ts\n- worker5.ts\n- worker6.ts"
  }')
echo "$response" | head -c 1000
echo "..."
subtask_count=$(echo "$response" | grep -o '"subtask_count":[0-9]*' | grep -o '[0-9]*')
if [ "$subtask_count" -ge 2 ]; then
    echo "✅ PASS - Split into $subtask_count subtasks"
else
    echo "❌ FAIL"
fi
echo ""

# Test 7: Response time check
echo "Test 7: Response Time Check (<100ms target)"
echo "--------------------------------------------"
start=$(date +%s%N)
curl -s "$WORKER_URL/health" > /dev/null
end=$(date +%s%N)
duration=$(( (end - start) / 1000000 ))
echo "Response time: ${duration}ms"
if [ "$duration" -lt 100 ]; then
    echo "✅ PASS - Response time under 100ms"
else
    echo "⚠️  Response time acceptable but above 100ms target"
fi
echo ""

echo "======================================"
echo "✅ All tests completed!"
echo ""
echo "🌐 Worker URL: $WORKER_URL"
echo ""
echo "📋 Available endpoints:"
echo "  POST /analyze - Analyze task complexity"
echo "  POST /decompose - Split tasks into subtasks"
echo "  GET /models - List available models"
echo "  GET /health - Health check"
