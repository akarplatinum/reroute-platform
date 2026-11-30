# ReRoute Ops Platform - User Guide

**How to Navigate, Use, and Master the Agentic Interface**

---

## 🎯 PLATFORM OVERVIEW

The ReRoute Ops Platform is an AI-first operations dashboard designed so you **barely need to use it**. The animated agent in the center is your primary interface - everything else is just visual confirmation.

**Philosophy:** Talk to the agent, not the UI.

---

## 🚀 QUICK START

### First Time Login

1. **Open:** `https://ops.getreroute.com` (or your deployed URL)
2. **You'll see:** Animated agent in the center with "How can I help you today?"
3. **Just talk:** Type or speak what you need

**Example first interactions:**
- "Show me today's priorities"
- "What deals need attention?"
- "Take me on a tour"

---

## 💬 TALKING TO THE AGENT

### How to Ask Questions

The agent understands natural language. No special syntax needed.

**Navigation Requests:**
```
✅ "Show me Nike"
✅ "Go to the CRM"
✅ "Take me to pipeline operations"
✅ "Open brand intelligence"
```

**Data Requests:**
```
✅ "What's Nike's current market share?"
✅ "Show me deals in legal review"
✅ "Find brands with revenue >$1M/mo"
✅ "List all tasks assigned to me"
```

**Action Requests:**
```
✅ "Add P&G to the CRM"
✅ "Run brand discovery for Beauty category"
✅ "Create a report on Stage 2 brands"
✅ "Flag this task as broken"
```

**Analysis Requests:**
```
✅ "Why is this deal stuck?"
✅ "What assumptions were validated this month?"
✅ "Show me the competitive landscape for Nike Air Zoom"
✅ "Calculate recovery potential for P&G"
```

### Agent Responses

The agent will:
- **Answer directly** with data
- **Show you** relevant charts/tables
- **Navigate** to the right page
- **Execute** tasks on your behalf
- **Ask clarifying** questions if needed

**Example Exchange:**

**You:** "Show me Nike's market share"

**Agent:** 
```
📊 Nike Market Share Analysis

Current State:
• Total Revenue: $15.2M/mo
• Brand Share: 25% ($3.8M/mo)
• Reseller Share: 60% ($9.1M/mo)
• Amazon Share: 15% ($2.3M/mo)

Recovery Potential: $11.4M/mo (75%)

Would you like to:
• View detailed product breakdown
• See enforcement recommendations
• Add Nike to CRM pipeline
```

**You:** "Add to CRM"

**Agent:**
```
✅ Done! Created deal:
• Stage: Discovery
• Potential: $15K/mo
• Probability: 60%

Preparing company profile now...
```

---

## 🏠 DASHBOARD HOME

**URL:** `/` (default landing page)

### What You'll See

1. **Animated Agent** (center) - Your primary interface
2. **Chat Input** - Type or speak here
3. **System Overview** - Quick health cards
4. **Notification Lanes** - 5 color-coded task categories
5. **Suggested Actions** - Common requests

### Quick Actions

**System Health:**
```
"Check system health"
"Are all agents running?"
"Show me failed tasks"
```

**Deal Pipeline:**
```
"What deals are active?"
"Show me high-priority deals"
"Which deals close this month?"
```

**Discovery:**
```
"How many brands found this week?"
"Run brand discovery for [category]"
"Show me new sellers classified"
```

---

## 🏷️ BRANDS INTELLIGENCE

**URL:** `/brands`

### Navigation

**Agent Commands:**
```
"Show me all brands"
"Find brands in Beauty category"
"Show me Stage 2 brands" (hot leads)
"Search for Nike"
```

### Filters

**Via Agent:**
```
"Show me brands with revenue >$1M/mo"
"Find brands at Stage 2 maturity"
"List Beauty brands with <50% market share"
```

**Via UI:** Use the sidebar filters (but agent is faster!)

### Brand Detail View

**Agent Commands:**
```
"Show me [brand name]"
"What's Nike's market share by product?"
"Who are the buy box competitive sellers?"
"Show me Nike's channel composition"
```

**Tabs Available:**
1. **Overview** - Channel, maturity, metrics
2. **Products** - All ASINs with market share
3. **Sellers** - Competitive landscape
4. **History** - Market share over time
5. **Notes** - Team annotations

---

## 💼 SALES CRM

**URL:** `/crm`

### Pipeline Stages

```
Discovery → Demo → Evaluation → Contract → Closed
```

**Agent Commands:**
```
"Show me the pipeline"
"What deals are in evaluation?"
"Which deals are stuck?"
"Show me P&G deal"
```

### Deal Management

**Create a Deal:**
```
Agent: "Add [brand] to CRM"
Agent: "Create deal for Nike at $15K/mo"
```

**Update a Deal:**
```
Agent: "Move P&G to Contract stage"
Agent: "Update close probability to 90%"
Agent: "Add Jennifer Martinez as decision maker"
```

**Log a Call:**
```
Agent: "Log call with Sarah Johnson"
Agent: "What should I ask on the P&G call?"
Agent: "Generate pre-call intelligence for Unilever"
```

### Assumptions Tracking

**Purpose:** Validate product-market fit

**Agent Commands:**
```
"What assumptions were tested this month?"
"Show me validated vs invalidated assumptions"
"Track assumption: Legal review takes 1 week"
```

**How It Works:**
1. Before calls, state assumptions
2. After calls, mark validated/invalidated
3. Agent learns patterns
4. Playbook improves

---

## ⚙️ PIPELINE OPERATIONS

**URL:** `/pipeline`

### Task Lanes (5 Categories)

**🔵 Sales Tasks**
- Calls scheduled
- Follow-ups needed
- Contracts ready

**🟢 Technical Tasks**
- API integrations
- Data quality checks
- Schema deployments

**🟡 Research Tasks**
- Brand discovery
- Seller investigations
- Market analysis

**🟠 Operations Tasks**
- Pipeline monitoring
- Agent health checks
- Data sync watchdog

**🟣 Pipeline Management**
- System health
- Bottleneck detection
- Overall coordination

### Agent Commands

**View Tasks:**
```
"Show me all tasks"
"What tasks are assigned to me?"
"Show me failed tasks"
"List high-priority tasks"
```

**Manage Tasks:**
```
"Complete this task"
"Assign task to Benji"
"Add note to this task"
"Flag this component as broken"
```

**Check Status:**
```
"Are all agents running?"
"Check D1 sync status"
"Show me pipeline bottlenecks"
"Generate system health report"
```

### Notes & Labels System

**Purpose:** Track what's not working

**How to Use:**

1. **Add a Note:**
```
Agent: "Add note to this task"
Agent will ask: "What's the note?"
You: "UPC resolution failing for 23 brands in Beauty category"
```

2. **Add Labels:**
```
Agent: "Label this #data-quality #upc-resolution"
```

3. **Flag Components:**
```
Agent: "Flag UPC Resolver as broken"
```

4. **Review Issues:**
```
Agent: "Show me all #critical issues"
Agent: "What components are flagged?"
Agent: "Generate issue report"
```

**Label Taxonomy:**

**Component Labels:**
- `#upc-resolution` - UPC matching issues
- `#entity-resolution` - Parent company issues
- `#buy-box-algorithm` - Buy box calculation
- `#market-share-calc` - Market share errors
- `#data-quality` - General quality problems

**Priority Labels:**
- `#critical` - System broken
- `#high` - Major impact
- `#medium` - Notable issue
- `#low` - Minor inconvenience

**Status Labels:**
- `#investigating` - Under review
- `#identified` - Root cause found
- `#fixing` - Fix in progress
- `#fixed` - Resolved
- `#wontfix` - Not actionable

---

## 🎤 VOICE INPUT

**How to Use:**
1. Click microphone icon in chat input
2. Speak your request
3. Agent transcribes and processes

**Tips:**
- Speak clearly and naturally
- No special commands needed
- Works same as text input

---

## 🔗 DEMO LINKS

### VC Demo

**Access:** "Show me the VC demo"
**URL:** https://reroute-platform.pages.dev/vc-demo

**What It Shows:**
- Platform overview
- Market opportunity
- Product demo
- Traction metrics

### Brand Demo

**Access:** "Generate brand demo for [brand]"
**URL:** https://reroute-platform.pages.dev/brand-demo/:brandId

**What It Shows:**
- Brand-specific market share
- Recovery waterfall
- Enforcement roadmap
- ROI calculation

**Use Case:** Share with prospects during sales calls

---

## 🚨 COMMON WORKFLOWS

### Workflow 1: Daily Check-In

```
1. Open platform (agent greets you)
2. Ask: "What needs my attention today?"
3. Agent shows:
   - Deals needing action
   - Failed tasks
   - High-priority items
4. Drill into specifics: "Show me P&G deal"
5. Take action: "Schedule follow-up call"
```

### Workflow 2: Research a Brand

```
1. "Show me [brand name]"
2. Agent loads brand profile
3. Review:
   - Channel composition
   - Market share
   - Competitive landscape
4. "Should we add this to CRM?"
5. Agent analyzes and recommends
6. "Yes, add it"
7. Done!
```

### Workflow 3: Prep for Sales Call

```
1. "Generate pre-call intelligence for P&G"
2. Agent creates brief:
   - Company context
   - Contact history
   - Assumptions to test
   - Talking points
3. Take call
4. After: "Log call notes"
5. Agent asks for:
   - Assumptions validated?
   - Next actions?
   - Sentiment?
6. CRM auto-updates
```

### Workflow 4: Debug a Broken Process

```
1. "Show me failed tasks"
2. Agent lists failures
3. Click task to see details
4. "Add note: UPC resolver failing"
5. "Label #data-quality #critical"
6. "Flag UPC Resolver component"
7. Agent notifies tech team
8. Track resolution: "Show me #critical issues"
```

### Workflow 5: Weekly Pipeline Review

```
1. "Generate weekly pipeline report"
2. Agent compiles:
   - Deals moved
   - Tasks completed
   - Discoveries made
   - Assumptions validated
3. Review with team
4. "What's our close rate?"
5. "Which stage has the longest time?"
6. "What objections came up most?"
7. Agent provides insights
```

---

## ⚡ KEYBOARD SHORTCUTS

**Navigation:**
- `Cmd/Ctrl + K` - Focus chat input
- `Cmd/Ctrl + /` - Open command palette
- `Cmd/Ctrl + B` - Toggle sidebar

**Actions:**
- `Enter` - Send chat message
- `Shift + Enter` - New line in chat
- `Esc` - Close modals/dialogs

**Quick Nav:**
- `G H` - Go home (dashboard)
- `G B` - Go to brands
- `G C` - Go to CRM
- `G P` - Go to pipeline

---

## 🐛 TROUBLESHOOTING

### Agent Not Responding

**Try:**
1. Refresh page
2. Check internet connection
3. Ask: "Are you there?"
4. If still not working: Use manual navigation (top nav)

### Can't Find a Brand

**Try:**
```
"Search for [brand exact name]"
"Show me brands matching [keyword]"
"Find brands in [category]"
```

If still not found:
```
"Is [brand] in the database?"
"Run brand discovery for [brand]"
```

### Task Stuck/Failed

**Agent Commands:**
```
"Why did this task fail?"
"Retry this task"
"Cancel this task"
"Flag this for manual review"
```

### Data Looks Wrong

**Report It:**
```
"This data looks incorrect"
"Flag data quality issue on [brand]"
"Add note: Revenue estimate seems high"
```

Agent will log the issue and notify ops team.

### Slow Performance

**Agent Commands:**
```
"Check system health"
"Are there any bottlenecks?"
"Show me failed agents"
```

If slow:
1. Close unused tabs
2. Refresh page
3. Check pipeline operations for issues

---

## 📊 UNDERSTANDING THE DATA

### Market Share

**What It Means:**
- **0%** - Brand not on listing
- **15%** - Brand has some presence
- **50%** - Brand has majority control
- **100%** - Brand owns the listing

**Progression:**
```
0% → Entry → Some → Majority → All (100%)
```

### Channel Composition

**Types:**
- **1P** - Amazon buying wholesale from brand
- **3P Authorized** - Approved distributors
- **3P Unauthorized** - Grey market resellers
- **Agency** - Hired Amazon management
- **DTC** - Brand's own 3P account

**What It Tells You:**
Maturity and sales readiness (see Brand Intelligence section)

### Competitiveness

**Classifications:**
- **Buy Box Competitive** - Within $2, real threat
- **Competitive** - $2-10 above, monitor
- **Non-Competitive** - >$10 above, ignore

**Why It Matters:**
Focus enforcement on buy box competitive sellers only (85% of losses from 15% of sellers)

---

## 🎓 BEST PRACTICES

### 1. Trust the Agent

Don't navigate manually. Ask the agent. It's faster and contextually aware.

**❌ Don't:** Click through 5 pages to find a brand
**✅ Do:** "Show me Nike"

### 2. Be Specific

The more context you give, the better the response.

**❌ Vague:** "Show me brands"
**✅ Specific:** "Show me Stage 2 Beauty brands with >$1M/mo revenue"

### 3. Use Labels Consistently

When flagging issues, use the standard taxonomy. It helps pattern detection.

**✅ Good:** `#data-quality #upc-resolution #critical`
**❌ Bad:** `#broken #help #wtf`

### 4. Log Everything

After calls, discoveries, decisions - log them. The agent learns from this data.

**Agent:** "Log this call?"
**You:** Always say yes!

### 5. Review Assumptions

Track what you believe, test it in the market, validate or invalidate. This is how you reach PMF.

**Before call:** "We believe legal takes 1 week"
**After call:** "Actually takes 2-3 weeks" ❌
**Agent learns:** Updates playbook, warns future reps

---

## 🆘 GETTING HELP

### Ask the Agent

```
"Help!"
"How do I [task]?"
"What can you do?"
"Show me tutorials"
```

### Contact Support

**Telegram:** @Lelouch_sbot
**Email:** ops@getreroute.com
**GitHub Issues:** https://github.com/akarplatinum/reroute-platform/issues

### Documentation

**Design Spec:** REROUTE-OPS-PLATFORM-DESIGN.md
**Data Architecture:** DATA-ARCHITECTURE-HIERARCHY.md
**Algorithm Reference:** BUY-BOX-AND-RESELLER-ALGORITHMS.md

---

## 🎯 REMEMBER

**The Goal:** You should BARELY need this guide.

Everything is discoverable through the agent. If you're stuck:
1. Ask the agent
2. The agent will show you
3. Next time you'll remember

**The platform learns from you. The more you use it, the smarter it gets.**

---

#reroute #user-guide #agentic #platform
