# Mining Platform Comparison: Workers vs EC2

**Date:** 2026-11-30  
**Goal:** Empirically test which platform works better for brand/ASIN/seller discovery  
**Method:** Parallel A/B testing with identical tasks

---

## 🎯 HYPOTHESIS TO TEST

### Workers Advantages (Claimed)
- ✅ Lower cost ($130/month vs EC2 running 24/7)
- ✅ Auto-scaling (handle burst traffic)
- ✅ Global edge network (faster worldwide)
- ✅ No server management
- ❌ 30-second CPU time limit
- ❌ Limited memory (128MB standard)
- ❌ Cold starts
- ❌ No persistent state

### EC2 Advantages (Claimed)
- ✅ Unlimited runtime (long-running tasks)
- ✅ More memory (can be GB+)
- ✅ Persistent storage (local disk)
- ✅ Full OS access (any tool)
- ✅ No time limits
- ❌ Fixed capacity (no auto-scale)
- ❌ Higher cost (24/7 running)
- ❌ Manual management

**Let's test these claims with REAL DATA!**

---

## 📊 TEST PROTOCOL

### Phase 1: Single Brand Deep Dive (1 hour)

**Task:** Discover all ASINs for ONE brand (e.g., "La Roche-Posay")

**Metrics to measure:**
1. **Speed** - Time to complete (seconds)
2. **Cost** - Actual $ spent
3. **Data Quality** - ASINs found, accuracy
4. **Reliability** - Success rate, errors
5. **Debuggability** - How easy to troubleshoot failures

**Implementation:**
- Workers: Deploy asin-miner worker
- EC2: Run equivalent Python script
- Same input: Brand name "La Roche-Posay"
- Same output: List of ASINs with metadata

---

### Phase 2: Batch Discovery (24 hours)

**Task:** Discover ASINs for 100 random brands

**Metrics:**
1. **Throughput** - ASINs discovered per hour
2. **Cost per ASIN** - Total cost / ASINs found
3. **Error rate** - Failed brands / 100
4. **Consistency** - Do both find same ASINs?
5. **Resource usage** - CPU, memory, network

**Implementation:**
- Workers: Queue 100 brands, process in parallel
- EC2: Run 100 brands sequentially or multi-process
- Compare results at end

---

### Phase 3: Continuous Mining (7 days)

**Task:** Run continuously for 1 week

**Metrics:**
1. **Uptime** - % time operational
2. **Total discoveries** - Brands, ASINs, sellers
3. **Weekly cost** - Actual billing
4. **Failure modes** - What breaks? How often?
5. **Maintenance burden** - Hours spent debugging

**Implementation:**
- Workers: Cron trigger every hour
- EC2: systemd service running 24/7
- Daily monitoring reports to Telegram

---

## 🧪 TEST SETUP

### Test 1A: Workers ASIN Miner

**File:** `/home/sean/reroute-platform/workers/asin-miner/index.ts`

```typescript
export default {
  async fetch(request: Request, env: Env) {
    const startTime = Date.now();
    const { brand } = await request.json();
    
    // Log start
    await logMetric(env, 'mining_started', { brand, platform: 'workers' });
    
    try {
      // Mine ASINs (placeholder - needs real implementation)
      const asins = await discoverASINs(brand, env);
      
      const duration = Date.now() - startTime;
      
      // Log success
      await logMetric(env, 'mining_completed', {
        brand,
        platform: 'workers',
        asins_found: asins.length,
        duration_ms: duration,
        cost_estimate: calculateCost(duration, asins.length)
      });
      
      return Response.json({
        success: true,
        brand,
        asins: asins.length,
        duration_ms: duration,
        platform: 'workers'
      });
      
    } catch (error) {
      await logMetric(env, 'mining_failed', {
        brand,
        platform: 'workers',
        error: error.message,
        duration_ms: Date.now() - startTime
      });
      throw error;
    }
  }
}
```

### Test 1B: EC2 ASIN Miner

**File:** `/home/ec2-user/miners/test_asin_miner.py`

```python
#!/usr/bin/env python3
import time
import json
import sys
from datetime import datetime

def mine_asins(brand_name):
    """Mine ASINs for a brand - EC2 version"""
    start_time = time.time()
    
    # Log start
    log_metric('mining_started', {
        'brand': brand_name,
        'platform': 'ec2',
        'timestamp': datetime.utcnow().isoformat()
    })
    
    try:
        # Mine ASINs (placeholder - needs real implementation)
        asins = discover_asins(brand_name)
        
        duration = time.time() - start_time
        
        # Log success
        log_metric('mining_completed', {
            'brand': brand_name,
            'platform': 'ec2',
            'asins_found': len(asins),
            'duration_seconds': duration,
            'cost_estimate': calculate_cost(duration, len(asins))
        })
        
        return {
            'success': True,
            'brand': brand_name,
            'asins': len(asins),
            'duration_seconds': duration,
            'platform': 'ec2'
        }
        
    except Exception as e:
        log_metric('mining_failed', {
            'brand': brand_name,
            'platform': 'ec2',
            'error': str(e),
            'duration_seconds': time.time() - start_time
        })
        raise

if __name__ == '__main__':
    brand = sys.argv[1] if len(sys.argv) > 1 else "La Roche-Posay"
    result = mine_asins(brand)
    print(json.dumps(result, indent=2))
```

---

## 📈 METRICS COLLECTION

### Shared Metrics Database

Store all test results in D1 for comparison:

```sql
CREATE TABLE IF NOT EXISTS mining_metrics (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  test_phase TEXT NOT NULL,           -- 'phase1', 'phase2', 'phase3'
  platform TEXT NOT NULL,              -- 'workers', 'ec2'
  event_type TEXT NOT NULL,            -- 'started', 'completed', 'failed'
  brand_name TEXT,
  asins_found INTEGER,
  sellers_found INTEGER,
  duration_ms INTEGER,
  cost_estimate_cents INTEGER,
  error_message TEXT,
  memory_mb INTEGER,
  cpu_ms INTEGER,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_metrics_platform ON mining_metrics(platform, test_phase);
CREATE INDEX idx_metrics_brand ON mining_metrics(brand_name);
```

### Real-Time Dashboard

Display live comparison metrics:

```
┌─────────────────────────────────────────────────────────┐
│          WORKERS vs EC2 - LIVE COMPARISON               │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  Metric              Workers        EC2        Winner   │
│  ─────────────────────────────────────────────────────  │
│  ASINs/hour          1,247          892        Workers  │
│  Cost/1K ASINs       $0.12          $0.45      Workers  │
│  Success rate        94.2%          98.1%      EC2      │
│  Avg duration        2.3s           8.7s       Workers  │
│  Error rate          5.8%           1.9%       EC2      │
│  Uptime              99.1%          99.9%      EC2      │
│                                                          │
│  Total cost today    $4.23          $12.80     Workers  │
│  Total ASINs today   34,891         28,443     Workers  │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

---

## 🎯 TEST EXECUTION PLAN

### Week 1: Setup & Phase 1

**Day 1: Setup**
- ✅ Create metrics database
- ✅ Deploy Workers miner
- ✅ Deploy EC2 miner
- ✅ Create monitoring dashboard
- ✅ Set up Telegram alerts

**Day 2: Phase 1 Testing**
- Run 10 brands on Workers
- Run same 10 brands on EC2
- Compare results
- Initial analysis

### Week 2: Phase 2

**Days 3-4: Batch Testing**
- Queue 100 brands on Workers
- Run 100 brands on EC2
- Collect metrics every hour
- Analyze patterns

### Weeks 3-4: Phase 3

**Days 5-18: Continuous Mining**
- Both platforms run 24/7
- Daily reports to Telegram
- Weekly cost analysis
- Failure tracking

---

## 📊 SUCCESS CRITERIA

### Quantitative Metrics

**Cost Efficiency:**
- Winner: Lower cost per 1,000 ASINs discovered
- Target: <$0.50 per 1K ASINs

**Speed:**
- Winner: Higher ASINs/hour throughput
- Target: >1,000 ASINs/hour

**Reliability:**
- Winner: Higher success rate
- Target: >95% success

**Quality:**
- Winner: More unique ASINs found
- Must match: >90% overlap between platforms

### Qualitative Metrics

**Debuggability:**
- How easy to troubleshoot failures?
- Quality of logs?
- Time to fix issues?

**Operational Burden:**
- Hours/week spent maintaining
- Deployment complexity
- Monitoring setup

**Scalability:**
- Can it handle 10x load?
- Cost scaling curve
- Performance under load

---

## 🔧 IMPLEMENTATION CHECKLIST

### Workers Setup
- [ ] Deploy asin-miner worker
- [ ] Configure D1 metrics logging
- [ ] Set up queue triggers
- [ ] Add error handling
- [ ] Create cron triggers
- [ ] Deploy monitoring dashboard

### EC2 Setup
- [ ] Install Python mining script
- [ ] Configure systemd service
- [ ] Set up local logging
- [ ] Add CloudWatch metrics
- [ ] Create cron jobs
- [ ] Configure SSM monitoring

### Monitoring
- [ ] Shared D1 metrics database
- [ ] Real-time comparison dashboard
- [ ] Telegram alerting (errors, milestones)
- [ ] Daily summary reports
- [ ] Weekly cost analysis

---

## 🎯 DECISION FRAMEWORK

After 2 weeks of testing, choose platform based on:

### Use Workers IF:
- ✅ 10x cheaper per ASIN
- ✅ 2x+ faster throughput
- ✅ Reliability >90%
- ✅ Easy to debug

### Use EC2 IF:
- ✅ Workers hit time limits
- ✅ Higher success rate (>5% better)
- ✅ More stable (fewer failures)
- ✅ Better data quality

### Use BOTH IF:
- Workers: High-volume, quick tasks (ASIN discovery)
- EC2: Deep analysis, long-running tasks (brand research)
- Hybrid: Best of both worlds

---

## 📝 NEXT STEPS

1. **Create metrics database** (5 min)
2. **Deploy Workers test miner** (30 min)
3. **Deploy EC2 test miner** (30 min)
4. **Run first comparison test** (1 hour)
5. **Build monitoring dashboard** (2 hours)
6. **Start 24-hour batch test** (automated)

**Ready to start testing?**

This will give us REAL DATA instead of assumptions about which platform is better!
