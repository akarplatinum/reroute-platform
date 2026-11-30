# ReRoute Ops Platform - Complete UI/UX Design Specification

**Design Philosophy:** iPhone for Desktop | Muse-Inspired | Agentic-First | Barely-Use Automation

**Version:** 1.0  
**Date:** 2026-11-30  
**Status:** Ready for Implementation

---

## 🎨 DESIGN PHILOSOPHY

### Core Principles

**1. iPhone for Desktop**
- Sleek, minimal, modern aesthetic
- Clean typography (SF Pro Display / Inter)
- Generous whitespace
- Subtle animations and transitions
- Glass morphism effects
- Dark mode optimized

**2. Muse-Inspired**
- **Animated agent CHARACTER in center of interface**
- Agent is focal point of every screen
- Personality-driven interactions
- Contextual awareness
- Smooth, fluid animations

**3. Agentic-First**
- **Chatbot is PRIMARY interface**
- Natural language navigation
- Visual UI confirms agent actions
- Everything discoverable through conversation
- Agent can execute any task

**4. Barely-Use Automation**
- Team should RARELY need manual work
- Automated data flows
- Intelligent notifications (not noise)
- Self-healing systems
- Background agent operations

---

## 🏗️ PLATFORM ARCHITECTURE

### Information Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                     REROUTE OPS PLATFORM                      │
├──────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌────────────────────────────────────────────────────────┐  │
│  │         AGENTIC INTERFACE (CENTER)                     │  │
│  │  ┌──────────────────────────────────────────────────┐  │  │
│  │  │                                                   │  │  │
│  │  │          [ANIMATED AGENT CHARACTER]              │  │  │
│  │  │                                                   │  │  │
│  │  │          "How can I help you today?"            │  │  │
│  │  │                                                   │  │  │
│  │  │  [Chat Input: Type or speak your request...]    │  │  │
│  │  │                                                   │  │  │
│  │  └──────────────────────────────────────────────────┘  │  │
│  │                                                        │  │
│  │  Suggested Actions:                                   │  │
│  │  • Show me today's pipeline health                   │  │
│  │  • Find high-priority deals                          │  │
│  │  • Check brand discovery status                      │  │
│  │  • Review failed agent tasks                         │  │
│  └────────────────────────────────────────────────────────┘  │
│                                                               │
│  ┌─────────────┬─────────────┬─────────────┬─────────────┐  │
│  │  Dashboard  │   Brands    │    Sales    │   Pipeline  │  │
│  │     Home    │ Intelligence│     CRM     │  Operations │  │
│  └─────────────┴─────────────┴─────────────┴─────────────┘  │
│                                                               │
└──────────────────────────────────────────────────────────────┘
```

---

## 📱 CORE SECTIONS

### 1. Dashboard Home (Default Landing)

**Layout:**
```
┌──────────────────────────────────────────────────────────────┐
│  🔵 ReRoute Ops                    [Sean Parker] [@Lelouch]  │
├──────────────────────────────────────────────────────────────┤
│                                                               │
│            ┌──────────────────────────────┐                  │
│            │                              │                  │
│            │   [ANIMATED AGENT AVATAR]   │                  │
│            │                              │                  │
│            │   "Good morning, Sean!"     │                  │
│            │                              │                  │
│            │   • 3 deals need attention  │                  │
│            │   • 2 agents completed work │                  │
│            │   • 107K brands monitored   │                  │
│            │                              │                  │
│            └──────────────────────────────┘                  │
│                                                               │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  💬 Chat with Agent                                   │   │
│  │  ┌────────────────────────────────────────────────┐  │   │
│  │  │  "Show me Nike's current market share"        │  │   │
│  │  │  "What deals are stuck in legal review?"       │  │   │
│  │  │  "Run brand discovery for Beauty category"     │  │   │
│  │  └────────────────────────────────────────────────┘  │   │
│  └──────────────────────────────────────────────────────┘   │
│                                                               │
│  ┌────────────────┬────────────────┬────────────────────┐   │
│  │ 📊 SYSTEM      │ 🎯 DEALS       │ 🔍 DISCOVERY       │   │
│  │ HEALTH         │                │                    │   │
│  │                │ P&G            │ 847 new brands     │   │
│  │ ✅ All agents  │ $25K/mo        │ found this week    │   │
│  │    running     │ 75% close      │                    │   │
│  │                │                │ 2,341 sellers      │   │
│  │ ✅ D1 synced   │ Unilever       │ classified         │   │
│  │    1.7M brands │ $25K/mo        │                    │   │
│  │                │ 70% close      │                    │   │
│  │ ⚠️  3 tasks    │                │                    │   │
│  │    need review │ Nike           │                    │   │
│  │                │ $15K/mo        │                    │   │
│  └────────────────┴────────────────┴────────────────────┘   │
│                                                               │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  🔔 NOTIFICATIONS (5 lanes)                           │   │
│  │  ┌────────────────────────────────────────────────┐  │   │
│  │  │  🔵 Sales  │ Call P&G VP @ 2pm (30 min)       │  │   │
│  │  │  🟢 Tech   │ D1 sync complete (1.7M brands)    │  │   │
│  │  │  🟡 Research│ Brand discovery: 847 new found   │  │   │
│  │  │  🟠 Ops    │ Agent health check: All ✅        │  │   │
│  │  │  🟣 Pipeline│ No bottlenecks detected          │  │   │
│  │  └────────────────────────────────────────────────┘  │   │
│  └──────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────────┘
```

**Agent Capabilities on This Screen:**
- "Show me today's priorities"
- "What deals need attention?"
- "Check pipeline health"
- "Review failed tasks"
- "Find brands with >$1M revenue"

---

### 2. Brands Intelligence

**Navigation:** Dashboard → Brands Intelligence

**Layout:**
```
┌──────────────────────────────────────────────────────────────┐
│  🏷️ Brands Intelligence                                      │
├──────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  💬 "Show me Nike's complete profile"                  │  │
│  │  💬 "Find brands in Beauty with >$1M/mo revenue"       │  │
│  │  💬 "List brands at Stage 2 maturity (hot leads)"      │  │
│  └────────────────────────────────────────────────────────┘  │
│                                                               │
│  ┌────────────┬──────────────────────────────────────────┐  │
│  │  FILTERS   │  RESULTS (107,000 brands)                 │  │
│  │            │                                            │  │
│  │  ☐ Stage 1 │  ┌──────────────────────────────────────┐│  │
│  │  ☑ Stage 2 │  │ 🏷️ Nike                             ││  │
│  │  ☐ Stage 3 │  │ Revenue: $15.2M/mo                   ││  │
│  │  ☐ Stage 4 │  │ Brand Share: 25% → Target: 85%       ││  │
│  │            │  │ Products: 234 ASINs                   ││  │
│  │  Revenue   │  │ Stage: 2 (Aware & Trying) 🔥         ││  │
│  │  ○ Any     │  │ Deal: $15K/mo (75% probability)      ││  │
│  │  ● >$1M/mo │  │ [View Details] [Add to CRM]          ││  │
│  │  ○ >$5M/mo │  └──────────────────────────────────────┘│  │
│  │            │                                            │  │
│  │  Category  │  ┌──────────────────────────────────────┐│  │
│  │  ☐ Beauty  │  │ 🏷️ Procter & Gamble                 ││  │
│  │  ☐ Sports  │  │ Revenue: $877M/mo (48 brands)        ││  │
│  │  ☐ Home    │  │ Avg Brand Share: 22%                 ││  │
│  │            │  │ Recovery Potential: $683M/mo          ││  │
│  └────────────┤  │ Stage: 2 (Aware & Trying) 🔥         ││  │
│                │  │ Deal: $25K/mo enterprise (90% prob)  ││  │
│                │  │ [View Entity Hierarchy] [CRM]        ││  │
│                │  └──────────────────────────────────────┘│  │
│                └──────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────┘
```

**Tabs within Brand Detail View:**
1. **Overview** - Channel composition, maturity, metrics
2. **Products** - All ASINs, market share per listing
3. **Sellers** - Competitive landscape, enforcement targets
4. **History** - Market share progression over time
5. **Notes** - Team annotations, process labels

**Agent Actions:**
- "Show me all brands owned by P&G"
- "Find buy box competitive sellers for Nike"
- "Calculate recovery potential for Beauty brands"
- "Export Stage 2 brands to CRM"

---

### 3. Sales CRM (Admin Portal)

**Navigation:** Dashboard → Sales CRM

**Layout:**
```
┌──────────────────────────────────────────────────────────────┐
│  💼 Sales CRM & Lead Management                              │
├──────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  💬 "Add P&G VP contact Sarah Johnson"                 │  │
│  │  💬 "Show me all deals in legal review"                │  │
│  │  💬 "What assumptions were validated this month?"      │  │
│  └────────────────────────────────────────────────────────┘  │
│                                                               │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  📊 PIPELINE OVERVIEW                                   │  │
│  │  ┌────────┬────────┬────────┬────────┬────────┐        │  │
│  │  │Discovery│ Demo  │Evaluation│Contract│ Closed│        │  │
│  │  │        │       │        │       │       │        │  │
│  │  │  12    │   8   │   5    │   3   │  25   │        │  │
│  │  │ brands │ brands│ brands │ brands│brands │        │  │
│  │  │$180K/mo│$120K  │$75K/mo │$45K   │$375K  │        │  │
│  │  └────────┴────────┴────────┴────────┴────────┘        │  │
│  └────────────────────────────────────────────────────────┘  │
│                                                               │
│  ┌──────────────────────────────────────────────────────────┐│
│  │  🎯 ACTIVE DEALS                                          ││
│  │  ┌────────────────────────────────────────────────────┐  ││
│  │  │  Procter & Gamble ($25K/mo) - Stage: Contract      │  ││
│  │  │  ───────────────────────────────────────────────────│  ││
│  │  │  Contact: Sarah Johnson (VP Brand Protection)       │  ││
│  │  │  Next Action: Jennifer Martinez (SVP Legal) review  │  ││
│  │  │  Close Probability: 90%                             │  ││
│  │  │  Close Date: 2026-12-15 (est)                       │  ││
│  │  │                                                      │  ││
│  │  │  💬 Pre-Call Intelligence:                          │  ││
│  │  │  • 48 brands, $15.2M/mo, 347 unauthorized sellers   │  ││
│  │  │  • 143 MAP violations last month                    │  ││
│  │  │  • Cost: ~$2M/year revenue loss                     │  ││
│  │  │                                                      │  ││
│  │  │  ✅ ASSUMPTIONS TESTED:                             │  ││
│  │  │  • Budget approved Q1 ✅ (validated)                │  ││
│  │  │  • Legal approval 1 week ❌ (actually 2-3 weeks)    │  ││
│  │  │  • Brand-by-brand rollout ✅ (starting Gillette)    │  ││
│  │  │                                                      │  ││
│  │  │  📋 DECISION MAKERS:                                │  ││
│  │  │  • Sarah Johnson (Champion) - Warm                  │  ││
│  │  │  • Jennifer Martinez (Legal Approver) - Cold        │  ││
│  │  │  • Mike Chen (Tech Eval) - Warm                     │  ││
│  │  │                                                      │  ││
│  │  │  [View Full Profile] [Log Call] [Update Deal]      │  ││
│  │  └────────────────────────────────────────────────────┘  ││
│  └──────────────────────────────────────────────────────────┘│
└──────────────────────────────────────────────────────────────┘
```

**Tabs:**
1. **Pipeline** - All deals, stages, forecasting
2. **Contacts** - Decision makers, org charts
3. **Calls** - Pre/post-call intelligence, notes
4. **Assumptions** - PMF tracking, validation rates
5. **Learnings** - What works, objection responses

**Deal Workflow:**
```
Lead Generation → Discovery → Demo → Evaluation → Contract → Closed
     (auto)        (agent)   (manual)   (agent)     (manual)   (auto)
```

**Agent Actions:**
- "Generate pre-call intelligence for P&G"
- "Log post-call notes from Sarah Johnson meeting"
- "Show me all deals stuck >2 weeks"
- "What objections came up most this month?"
- "Export assumptions validation report"

---

### 4. Pipeline Operations

**Navigation:** Dashboard → Pipeline Operations

**Layout:**
```
┌──────────────────────────────────────────────────────────────┐
│  ⚙️ Pipeline Operations & Agent Management                   │
├──────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  💬 "Show me all failed agent tasks from last 24h"     │  │
│  │  💬 "Check D1 sync status"                             │  │
│  │  │  💬 "Run brand discovery for Beauty category"         │  │
│  └────────────────────────────────────────────────────────┘  │
│                                                               │
│  ┌──────────────────────────────────────────────────────────┐│
│  │  🔔 TASK LANES (5 Categories)                            ││
│  │  ┌────────────────────────────────────────────────────┐  ││
│  │  │  🔵 SALES TASKS (3 active)                         │  ││
│  │  │  ───────────────────────────────────────────────────│  ││
│  │  │  ⚠️  HIGH   │ Call P&G VP @ 2pm                    │  ││
│  │  │  📝 MEDIUM  │ Follow-up Unilever (3 days overdue)  │  ││
│  │  │  ✅ LOW     │ Send Nike contract (ready)           │  ││
│  │  │                                                      │  ││
│  │  │  [View All Sales Tasks]                             │  ││
│  │  └────────────────────────────────────────────────────┘  ││
│  │                                                           ││
│  │  ┌────────────────────────────────────────────────────┐  ││
│  │  │  🟢 TECHNICAL TASKS (1 active, 2 completed)        │  ││
│  │  │  ───────────────────────────────────────────────────│  ││
│  │  │  ⚠️  HIGH   │ D1 schema migration pending          │  ││
│  │  │  ✅ DONE    │ D1 sync complete (1.7M brands)       │  ││
│  │  │  ✅ DONE    │ API health check passed              │  ││
│  │  │                                                      │  ││
│  │  │  [View All Technical Tasks]                         │  ││
│  │  └────────────────────────────────────────────────────┘  ││
│  │                                                           ││
│  │  ┌────────────────────────────────────────────────────┐  ││
│  │  │  🟡 RESEARCH TASKS (5 active)                      │  ││
│  │  │  ───────────────────────────────────────────────────│  ││
│  │  │  ⚡ RUNNING │ Brand discovery: Beauty (67% done)   │  ││
│  │  │  📝 QUEUED  │ Seller investigation: 23 targets     │  ││
│  │  │  📝 QUEUED  │ Market analysis: Electronics         │  ││
│  │  │                                                      │  ││
│  │  │  [View All Research Tasks]                          │  ││
│  │  └────────────────────────────────────────────────────┘  ││
│  │                                                           ││
│  │  ┌────────────────────────────────────────────────────┐  ││
│  │  │  🟠 OPERATIONS TASKS (All automated ✅)            │  ││
│  │  │  ───────────────────────────────────────────────────│  ││
│  │  │  ✅ RUNNING │ Pipeline monitoring (every 15 min)   │  ││
│  │  │  ✅ RUNNING │ Agent health checks (every 5 min)    │  ││
│  │  │  ✅ RUNNING │ Data sync watchdog (continuous)      │  ││
│  │  │                                                      │  ││
│  │  │  [View All Operations Tasks]                        │  ││
│  │  └────────────────────────────────────────────────────┘  ││
│  │                                                           ││
│  │  ┌────────────────────────────────────────────────────┐  ││
│  │  │  🟣 PIPELINE MANAGEMENT (System Health)            │  ││
│  │  │  ───────────────────────────────────────────────────│  ││
│  │  │  ✅ All agents operational                          │  ││
│  │  │  ✅ No bottlenecks detected                         │  ││
│  │  │  ✅ Data quality: 98.7%                             │  ││
│  │  │  ⚠️  3 tasks need manual review                     │  ││
│  │  │                                                      │  ││
│  │  │  [View System Dashboard]                            │  ││
│  │  └────────────────────────────────────────────────────┘  ││
│  └──────────────────────────────────────────────────────────┘│
│                                                               │
│  ┌──────────────────────────────────────────────────────────┐│
│  │  📝 NOTES & LABELS (Process Debugging)                   ││
│  │  ┌────────────────────────────────────────────────────┐  ││
│  │  │  Task: Brand discovery - Beauty category            │  ││
│  │  │  Status: RUNNING (67% complete)                     │  ││
│  │  │  Agent: discovery-agent-03                          │  ││
│  │  │                                                      │  ││
│  │  │  💬 Notes:                                          │  ││
│  │  │  "Agent found 847 new brands but 23 failed UPC     │  ││
│  │  │   resolution. Investigating data quality issue."    │  ││
│  │  │                                                      │  ││
│  │  │  🏷️ Labels:                                         │  ││
│  │  │  #data-quality-issue #upc-resolution #beauty       │  ││
│  │  │                                                      │  ││
│  │  │  Component: UPC Resolver                            │  ││
│  │  │  Status: ⚠️ FLAGGED                                 │  ││
│  │  │                                                      │  ││
│  │  │  [Add Note] [Add Label] [Flag Component]           │  ││
│  │  └────────────────────────────────────────────────────┘  ││
│  └──────────────────────────────────────────────────────────┘│
└──────────────────────────────────────────────────────────────┘
```

**Agent Actions:**
- "Show me all tasks assigned to me"
- "What agents are running right now?"
- "Check for bottlenecks in the pipeline"
- "Review tasks labeled #data-quality-issue"
- "Generate system health report"

---

## 🤖 AGENTIC INTERFACE DESIGN

### Animated Agent Character

**Visual Design:**
- **Style:** Minimalist, friendly, professional
- **Animation:** Subtle breathing, eye movements, expressions
- **Position:** Center of screen, always visible
- **Size:** 200x200px main view, scales to 80x80px in sidebar
- **Colors:** ReRoute brand colors (blue/white theme)

**Personality:**
- Professional but warm
- Proactive (suggests next actions)
- Contextually aware
- Celebration on wins (deals closed, tasks completed)
- Empathetic on blockers

**States:**
```
Idle       → Gentle breathing animation, waiting
Listening  → Pulsing glow, audio input active
Thinking   → Rotating dots, processing
Speaking   → Lip sync to speech output
Working    → Progress indicator, task execution
Success    → Checkmark animation, celebration
Error      → Gentle shake, apologetic expression
```

### Chat Interface

**Input Methods:**
1. Text input (primary)
2. Voice input (optional, Whisper API)
3. Quick actions (suggested prompts)

**Response Types:**
1. Text response with citations
2. Data visualization (charts, tables)
3. Navigation ("I'll take you there...")
4. Action execution ("Running brand discovery...")
5. Clarification questions

**Example Interactions:**

**User:** "Show me Nike's market share"

**Agent:** 
```
📊 Nike Market Share Analysis

Current State:
• Total Revenue: $15.2M/mo
• Brand Share: 25% ($3.8M/mo)
• Reseller Share: 60% ($9.1M/mo)
• Amazon Share: 15% ($2.3M/mo)

Recovery Potential: $11.4M/mo (75%)

Top Products:
1. Air Zoom Pegasus 38 - 15% share → 85% target
2. Air Jordan 1 Retro - 22% share → 90% target
3. Dunk Low Pro SB - 10% share → 80% target

Would you like to:
• View detailed product breakdown
• See enforcement recommendations
• Add Nike to CRM pipeline
```

**User:** "Add to CRM"

**Agent:**
```
✅ Added Nike to CRM Pipeline

Deal created:
• Stage: Discovery
• Potential: $15K/mo
• Close Probability: 60% (Stage 2 brand)
• Next Action: Research decision makers

I'll prepare:
• Company profile with org chart
• Pre-call intelligence brief
• Competitive analysis

Notify you when ready?
```

---

## 🔗 INTEGRATION POINTS

### VC Demo Integration

**Location:** Top nav → "VC Demo" button

**Agent Action:** "Show me the VC demo"

**Flow:**
1. Agent opens VC demo in new tab
2. Context preserved (can return to ops)
3. Agent can reference demo data

### Brand Demo Integration

**Location:** Any brand profile → "Demo for Brand" button

**Agent Action:** "Generate brand demo for Nike"

**Flow:**
1. Agent generates brand-specific demo
2. Market share waterfall visualization
3. Recovery potential calculation
4. Enforcement roadmap
5. Shareable link for sales calls

### Demo Links:**
- VC Demo: `https://reroute-platform.pages.dev/vc-demo`
- Brand Demo: `https://reroute-platform.pages.dev/brand-demo/:brandId`

---

## 📋 NOTES & LABELS SYSTEM

### Purpose
Identify broken components, track issues, debug workflows

### Label Taxonomy

**Component Labels:**
- `#upc-resolution` - UPC/GTIN matching issues
- `#entity-resolution` - Parent company matching
- `#buy-box-algorithm` - Buy box calculation errors
- `#market-share-calc` - Market share calculation issues
- `#data-quality` - General data quality problems
- `#api-timeout` - API endpoint timeouts
- `#agent-failure` - Agent task failures
- `#crm-sync` - CRM synchronization issues

**Priority Labels:**
- `#critical` - System broken, immediate attention
- `#high` - Major impact, fix within 24h
- `#medium` - Notable issue, fix within week
- `#low` - Minor inconvenience, backlog

**Status Labels:**
- `#investigating` - Under review
- `#identified` - Root cause found
- `#fixing` - Fix in progress
- `#fixed` - Resolved, monitoring
- `#wontfix` - Not actionable

### Notes Interface

**Quick Add:**
```
┌────────────────────────────────────────────────┐
│  📝 Add Note                                    │
│  ┌──────────────────────────────────────────┐  │
│  │  Describe what's not working...          │  │
│  │                                           │  │
│  └──────────────────────────────────────────┘  │
│                                                 │
│  🏷️ Labels: #data-quality #upc-resolution      │
│  🎯 Component: UPC Resolver                     │
│  ⚠️  Priority: HIGH                             │
│                                                 │
│  [Save Note] [Cancel]                          │
└────────────────────────────────────────────────┘
```

**Agent Actions:**
- "Add note to this task"
- "Show me all #critical issues"
- "What components are flagged?"
- "Generate issue report"

---

## 🎨 VISUAL DESIGN SYSTEM

### Color Palette

**Primary Colors:**
```
ReRoute Blue:   #0066FF  (primary brand)
Deep Blue:      #0047AB  (dark mode accent)
Sky Blue:       #4A9EFF  (interactive elements)
Pale Blue:      #E6F2FF  (backgrounds)
```

**Semantic Colors:**
```
Success:        #00C853  (green)
Warning:        #FFC107  (amber)
Error:          #FF5252  (red)
Info:           #2196F3  (blue)
```

**Task Lane Colors:**
```
Sales:          #4A9EFF  (blue)
Technical:      #00C853  (green)
Research:       #FFC107  (yellow)
Operations:     #FF9800  (orange)
Pipeline:       #9C27B0  (purple)
```

### Typography

**Primary Font:** SF Pro Display / Inter
```
Headings:       SF Pro Display, 600 weight
Body:           Inter, 400 weight
UI Elements:    Inter, 500 weight
Code/Data:      SF Mono / Fira Code
```

**Scale:**
```
H1:  32px / 2rem    (Page titles)
H2:  24px / 1.5rem  (Section headers)
H3:  20px / 1.25rem (Subsections)
Body: 16px / 1rem   (Content)
Small: 14px / 0.875rem (Metadata)
```

### Spacing System

**Grid:** 8px base unit
```
XXS:  4px   (0.25rem)
XS:   8px   (0.5rem)
S:    16px  (1rem)
M:    24px  (1.5rem)
L:    32px  (2rem)
XL:   48px  (3rem)
XXL:  64px  (4rem)
```

### Component Library

**Cards:**
```css
background: rgba(255, 255, 255, 0.05);
backdrop-filter: blur(10px);
border: 1px solid rgba(255, 255, 255, 0.1);
border-radius: 16px;
padding: 24px;
box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
```

**Buttons:**
```
Primary:    Blue gradient, white text, rounded
Secondary:  Outline, blue border, blue text
Tertiary:   Ghost, hover effect only
```

**Animations:**
```
Transition: 200ms cubic-bezier(0.4, 0, 0.2, 1)
Hover:      Scale 1.02, lift shadow
Active:     Scale 0.98
```

---

## 📊 DATA FLOW ARCHITECTURE

### System Integration Flow

```
┌─────────────────────────────────────────────────────────────┐
│  DATA SOURCES                                                │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  EC2 Production DB (reroute.db)                             │
│  ├─ 107K brands                                             │
│  ├─ 33.7M ASINs                                             │
│  └─ Seller/offer data                                       │
│           ↓                                                  │
│  D1 Database (Cloudflare)                                   │
│  ├─ 1.7M brands synced                                      │
│  ├─ Real-time queries                                       │
│  └─ Agent-accessible                                        │
│           ↓                                                  │
│  API Gateway (cerebro-os-main)                              │
│  ├─ RESTful endpoints                                       │
│  ├─ Agent task execution                                    │
│  └─ Webhook integrations                                    │
│           ↓                                                  │
│  OPS PLATFORM FRONTEND                                      │
│  ├─ Agentic interface                                       │
│  ├─ Real-time updates                                       │
│  └─ User interactions                                       │
│                                                              │
└─────────────────────────────────────────────────────────────┘

PARALLEL FLOWS:

Sales CRM ←→ Brand Intelligence
  - Deal creation from brand discovery
  - Market data enriches CRM profiles
  - CRM outcomes validate assumptions

Agent Tasks ←→ Notification Tree
  - Task completion triggers notifications
  - User actions spawn agent tasks
  - Failures route to review queue

Deal Flow ←→ Evaluation Workflow
  - New deals → automatic research
  - Research complete → evaluation stage
  - Approval → release to sales

Learning Loop ←→ Sales Outcomes
  - Call notes → assumption extraction
  - Assumptions → validation tracking
  - Validated patterns → agent training
```

---

## 🚀 AGENT TASK DEFINITIONS

### Task Types & Outcomes

#### 1. Sales Tasks

**Task:** Schedule Call
- **Input:** Brand, contact, proposed times
- **Agent Action:** Calendar invite, pre-call intelligence
- **Outcome:** Call scheduled ✅
- **Checkable:** Calendar entry exists, brief generated

**Task:** Follow-Up
- **Input:** Previous call notes, next action
- **Agent Action:** Reminder, context summary
- **Outcome:** Follow-up sent ✅
- **Checkable:** Email sent, response tracked

**Task:** Contract Preparation
- **Input:** Deal terms, brand details
- **Agent Action:** Generate contract, legal review queue
- **Outcome:** Contract ready ✅
- **Checkable:** Document created, approval requested

#### 2. Technical Tasks

**Task:** D1 Schema Migration
- **Input:** SQL schema changes
- **Agent Action:** Backup, apply, verify
- **Outcome:** Schema updated ✅
- **Checkable:** Tables exist, data migrated

**Task:** API Integration
- **Input:** Endpoint spec, auth credentials
- **Agent Action:** Configure, test, deploy
- **Outcome:** Integration live ✅
- **Checkable:** Health check passing

**Task:** Data Quality Check
- **Input:** Table name, validation rules
- **Agent Action:** Run checks, flag issues
- **Outcome:** Report generated ✅
- **Checkable:** Report exists, issues logged

#### 3. Research Tasks

**Task:** Brand Discovery
- **Input:** Category, criteria
- **Agent Action:** Scrape, classify, enrich
- **Outcome:** N brands found ✅
- **Checkable:** Count matches, records created

**Task:** Seller Investigation
- **Input:** Seller IDs to investigate
- **Agent Action:** Identity resolution, classification
- **Outcome:** Sellers classified ✅
- **Checkable:** Seat types assigned

**Task:** Market Analysis
- **Input:** Brand, timeframe
- **Agent Action:** Trend analysis, report
- **Outcome:** Report complete ✅
- **Checkable:** Report exists, charts generated

#### 4. Operations Tasks

**Task:** Pipeline Monitoring
- **Input:** System metrics
- **Agent Action:** Health checks, alert on issues
- **Outcome:** Monitoring active ✅
- **Checkable:** Logs show checks running

**Task:** Agent Health Check
- **Input:** All agent statuses
- **Agent Action:** Ping agents, restart if needed
- **Outcome:** All agents healthy ✅
- **Checkable:** All agents respond

**Task:** Data Sync Watchdog
- **Input:** Sync status metrics
- **Agent Action:** Monitor sync, alert on stall
- **Outcome:** Sync monitored ✅
- **Checkable:** Alert system active

#### 5. Pipeline Management

**Task:** Bottleneck Detection
- **Input:** System flow metrics
- **Agent Action:** Analyze queues, identify blockages
- **Outcome:** Bottlenecks identified ✅ (or none)
- **Checkable:** Report generated

**Task:** System Health Report
- **Input:** All subsystem statuses
- **Agent Action:** Aggregate health, generate dashboard
- **Outcome:** Report ready ✅
- **Checkable:** Dashboard updated

---

## 🔐 ACCESS CONTROL

### User Roles

**Admin (Sean, Benji):**
- Full access to all sections
- CRM management
- Agent configuration
- System settings

**Sales Team:**
- CRM access (read/write)
- Brand intelligence (read)
- Deal management
- Call logging

**Operations Team:**
- Pipeline operations (full access)
- Brand intelligence (read/write)
- Task management
- System monitoring

**Agent (System):**
- API access
- Task execution
- Data read/write
- Webhook triggers

---

## 📱 RESPONSIVE DESIGN

### Desktop (Primary)
- 1920x1080+ recommended
- Agentic interface full-screen
- Multi-column layouts
- Rich visualizations

### Tablet (Secondary)
- 768px+ width
- Simplified layouts
- Touch-optimized
- Agent sidebar

### Mobile (Read-Only)
- Notifications only
- Quick status checks
- Agent chat available
- No complex workflows

---

## ⚡ PERFORMANCE TARGETS

**Load Times:**
- Initial page load: <2s
- Route transitions: <300ms
- Agent response: <1s
- Data refresh: <500ms

**Optimization:**
- Code splitting per route
- Lazy load components
- Cache API responses
- Optimize images/animations
- Minimize bundle size

---

## 🎯 SUCCESS METRICS

**Adoption:**
- Team uses chatbot >80% of time
- Manual clicks <20% of interactions
- Zero training time needed

**Efficiency:**
- Task completion time -50%
- Agent success rate >95%
- Zero missed notifications

**Quality:**
- Data accuracy >98%
- Zero critical bugs
- Uptime >99.9%

---

#reroute #design #ui-ux #agentic #platform
