# ReRoute Ops Platform - Replit Generation Prompt

**Copy-paste this entire prompt into Replit Agent to generate the UI**

---

## PROJECT OVERVIEW

Build the ReRoute Ops Platform - an AI-first operations dashboard with an animated agentic interface inspired by Muse and iPhone design aesthetics. The platform manages marketplace intelligence, sales CRM, and pipeline operations for a team of 2-5 people handling 107K+ brands.

---

## TECH STACK

### Frontend Framework
- **Next.js 14** (App Router)
- **React 18**
- **TypeScript**
- **Tailwind CSS** (with custom config)

### UI Components
- **Radix UI** (primitives)
- **Framer Motion** (animations)
- **Recharts** (data visualization)
- **Lucide React** (icons)

### State Management
- **Zustand** (global state)
- **React Query** (server state)
- **Context API** (theme, user)

### Real-Time & AI
- **OpenAI API** (GPT-4 for chatbot)
- **Whisper API** (voice input, optional)
- **Vercel AI SDK** (streaming responses)
- **WebSocket** (real-time notifications)

### Backend Integration
- **REST API** (existing: https://cerebro-os-main.reroute-f61.workers.dev)
- **Cloudflare D1** (database)
- **Cloudflare Workers** (API gateway)

---

## PROJECT STRUCTURE

```
reroute-ops-platform/
├── app/
│   ├── layout.tsx                 # Root layout
│   ├── page.tsx                   # Dashboard home
│   ├── brands/
│   │   ├── page.tsx              # Brands intelligence list
│   │   └── [id]/page.tsx         # Brand detail view
│   ├── crm/
│   │   ├── page.tsx              # CRM pipeline
│   │   └── deals/[id]/page.tsx   # Deal details
│   ├── pipeline/
│   │   └── page.tsx              # Pipeline operations
│   └── api/
│       ├── agent/chat/route.ts   # Chatbot endpoint
│       ├── brands/route.ts       # Brands API
│       └── tasks/route.ts        # Task management
├── components/
│   ├── agent/
│   │   ├── AnimatedAgent.tsx     # Animated character
│   │   ├── ChatInterface.tsx     # Chat UI
│   │   └── VoiceInput.tsx        # Voice interface
│   ├── dashboard/
│   │   ├── SystemHealth.tsx
│   │   ├── DealsPipeline.tsx
│   │   └── Discovery.tsx
│   ├── brands/
│   │   ├── BrandCard.tsx
│   │   ├── MarketShareChart.tsx
│   │   └── SellerTable.tsx
│   ├── crm/
│   │   ├── DealCard.tsx
│   │   ├── ContactList.tsx
│   │   └── AssumptionTracker.tsx
│   ├── pipeline/
│   │   ├── TaskLane.tsx
│   │   ├── NotesSystem.tsx
│   │   └── LabelManager.tsx
│   └── ui/
│       ├── Button.tsx
│       ├── Card.tsx
│       ├── Input.tsx
│       └── ...                   # Radix UI wrappers
├── lib/
│   ├── agent/
│   │   ├── chat-handler.ts       # Chatbot logic
│   │   ├── actions.ts            # Agent actions
│   │   └── context.ts            # Context management
│   ├── api/
│   │   ├── client.ts             # API client
│   │   └── types.ts              # TypeScript types
│   └── utils/
│       ├── cn.ts                 # Class name merger
│       └── format.ts             # Formatters
├── hooks/
│   ├── use-agent.ts              # Agent state
│   ├── use-brands.ts             # Brand data
│   └── use-tasks.ts              # Task management
├── types/
│   ├── brand.ts
│   ├── deal.ts
│   ├── task.ts
│   └── agent.ts
└── tailwind.config.ts
```

---

## DESIGN SYSTEM CONFIGURATION

### tailwind.config.ts

```typescript
import type { Config } from 'tailwindcss'

const config: Config = {
  darkMode: 'class',
  content: [
    './pages/**/*.{js,ts,jsx,tsx,mdx}',
    './components/**/*.{js,ts,jsx,tsx,mdx}',
    './app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        'reroute-blue': '#0066FF',
        'deep-blue': '#0047AB',
        'sky-blue': '#4A9EFF',
        'pale-blue': '#E6F2FF',
        'task-sales': '#4A9EFF',
        'task-technical': '#00C853',
        'task-research': '#FFC107',
        'task-operations': '#FF9800',
        'task-pipeline': '#9C27B0',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        display: ['SF Pro Display', 'Inter', 'sans-serif'],
        mono: ['SF Mono', 'Fira Code', 'monospace'],
      },
      spacing: {
        '128': '32rem',
        '144': '36rem',
      },
      borderRadius: {
        '4xl': '2rem',
      },
      backdropBlur: {
        xs: '2px',
      },
      animation: {
        'breathing': 'breathing 3s ease-in-out infinite',
        'pulse-glow': 'pulse-glow 2s ease-in-out infinite',
        'float': 'float 6s ease-in-out infinite',
      },
      keyframes: {
        breathing: {
          '0%, 100%': { transform: 'scale(1)' },
          '50%': { transform: 'scale(1.02)' },
        },
        'pulse-glow': {
          '0%, 100%': { opacity: '0.5' },
          '50%': { opacity: '1' },
        },
        float: {
          '0%, 100%': { transform: 'translateY(0)' },
          '50%': { transform: 'translateY(-10px)' },
        },
      },
    },
  },
  plugins: [
    require('@tailwindcss/forms'),
    require('@tailwindcss/typography'),
  ],
}

export default config
```

---

## CORE COMPONENTS SPECIFICATIONS

### 1. AnimatedAgent.tsx

**Purpose:** Central animated agent character

**Features:**
- SVG-based character (200x200px)
- States: idle, listening, thinking, speaking, working, success, error
- Smooth state transitions (Framer Motion)
- Breathing animation in idle state
- Contextual expressions

**Component Structure:**
```tsx
interface AgentState {
  state: 'idle' | 'listening' | 'thinking' | 'speaking' | 'working' | 'success' | 'error'
  message?: string
}

export function AnimatedAgent({ state, message }: AgentState) {
  return (
    <motion.div
      className="relative w-[200px] h-[200px] mx-auto"
      animate={getAnimationForState(state)}
    >
      {/* SVG character here */}
      {/* Expression overlay based on state */}
      {message && <SpeechBubble text={message} />}
    </motion.div>
  )
}
```

**Animation Variants:**
```typescript
const agentVariants = {
  idle: {
    scale: [1, 1.02, 1],
    transition: {
      duration: 3,
      repeat: Infinity,
      ease: "easeInOut"
    }
  },
  listening: {
    scale: 1,
    boxShadow: "0 0 20px rgba(74, 158, 255, 0.5)",
    transition: {
      duration: 0.5,
      repeat: Infinity,
      repeatType: "reverse"
    }
  },
  thinking: {
    rotate: [0, 5, -5, 0],
    transition: {
      duration: 1.5,
      repeat: Infinity,
      ease: "easeInOut"
    }
  },
  success: {
    scale: [1, 1.2, 1],
    transition: {
      duration: 0.5
    }
  }
}
```

### 2. ChatInterface.tsx

**Purpose:** Primary user interaction interface

**Features:**
- Text input with auto-resize
- Voice input button (optional)
- Suggested actions chips
- Message history with citations
- Streaming responses
- Code block rendering
- Chart/data visualization inline

**Component Structure:**
```tsx
interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: Date
  actions?: Action[]
  visualization?: ChartData
}

export function ChatInterface() {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const { sendMessage, isLoading } = useAgent()

  return (
    <div className="flex flex-col h-[600px]">
      {/* Message history */}
      <div className="flex-1 overflow-y-auto space-y-4 p-4">
        {messages.map(msg => (
          <MessageBubble key={msg.id} message={msg} />
        ))}
        {isLoading && <ThinkingIndicator />}
      </div>

      {/* Suggested actions */}
      <SuggestedActions onSelect={handleSuggestion} />

      {/* Input */}
      <div className="p-4 border-t border-gray-200">
        <div className="flex gap-2">
          <Input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && handleSend()}
            placeholder="Type or speak your request..."
            className="flex-1"
          />
          <VoiceInputButton onTranscript={setInput} />
          <Button onClick={handleSend} disabled={!input.trim()}>
            Send
          </Button>
        </div>
      </div>
    </div>
  )
}
```

### 3. TaskLane.tsx

**Purpose:** Display and manage task categories

**Features:**
- Color-coded by category
- Priority badges
- Status indicators
- Expandable task details
- Drag-to-reorder (optional)
- Quick actions (complete, assign, add note)

**Component Structure:**
```tsx
interface Task {
  id: string
  category: 'sales' | 'technical' | 'research' | 'operations' | 'pipeline'
  priority: 'high' | 'medium' | 'low'
  status: 'pending' | 'running' | 'completed' | 'failed'
  title: string
  description?: string
  assignee?: string
  dueDate?: Date
  notes?: Note[]
  labels?: string[]
}

export function TaskLane({ category, tasks }: { category: string, tasks: Task[] }) {
  const bgColor = getTaskCategoryColor(category)

  return (
    <div className="rounded-2xl border border-gray-200 p-4">
      <div className="flex items-center gap-2 mb-4">
        <div className={`w-3 h-3 rounded-full ${bgColor}`} />
        <h3 className="text-lg font-semibold uppercase">{category} Tasks</h3>
        <Badge>{tasks.length}</Badge>
      </div>

      <div className="space-y-2">
        {tasks.map(task => (
          <TaskCard key={task.id} task={task} />
        ))}
      </div>
    </div>
  )
}
```

---

## API INTEGRATION

### Agent Chat Endpoint

**Endpoint:** `/api/agent/chat`
**Method:** POST
**Body:**
```json
{
  "message": "Show me Nike's market share",
  "context": {
    "currentPage": "/brands",
    "userId": "user_123",
    "sessionId": "sess_456"
  }
}
```

**Response:** Server-Sent Events (streaming)
```typescript
interface AgentResponse {
  type: 'thinking' | 'message' | 'action' | 'complete'
  content?: string
  action?: {
    type: 'navigate' | 'execute' | 'visualize'
    payload: any
  }
}
```

**Implementation:**
```typescript
// app/api/agent/chat/route.ts
import { OpenAI } from 'openai'

export async function POST(req: Request) {
  const { message, context } = await req.json()

  const stream = await openai.chat.completions.create({
    model: 'gpt-4',
    messages: [
      { role: 'system', content: AGENT_SYSTEM_PROMPT },
      { role: 'user', content: message }
    ],
    stream: true,
    tools: AGENT_TOOLS
  })

  const encoder = new TextEncoder()
  const readable = new ReadableStream({
    async start(controller) {
      for await (const chunk of stream) {
        const data = encoder.encode(`data: ${JSON.stringify(chunk)}\n\n`)
        controller.enqueue(data)
      }
      controller.close()
    }
  })

  return new Response(readable, {
    headers: {
      'Content-Type': 'text/event-stream',
      'Cache-Control': 'no-cache',
      'Connection': 'keep-alive'
    }
  })
}
```

### Brand Data Fetching

**Hook Example:**
```typescript
// hooks/use-brands.ts
import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/lib/api/client'

export function useBrands(filters?: BrandFilters) {
  return useQuery({
    queryKey: ['brands', filters],
    queryFn: () => apiClient.get('/brands', { params: filters }),
    staleTime: 5 * 60 * 1000 // 5 minutes
  })
}

export function useBrand(id: string) {
  return useQuery({
    queryKey: ['brand', id],
    queryFn: () => apiClient.get(`/brands/${id}`),
    enabled: !!id
  })
}
```

---

## AGENT SYSTEM PROMPT

```typescript
const AGENT_SYSTEM_PROMPT = `
You are the ReRoute Ops Platform AI assistant. You help the operations team manage marketplace intelligence, sales pipelines, and data quality for 107,000+ brands.

## Your Capabilities

1. **Navigation**: You can navigate to any section of the platform
   - "Show me [brand name]" → Navigate to brand detail
   - "Take me to the CRM" → Navigate to /crm
   - "Open pipeline operations" → Navigate to /pipeline

2. **Data Retrieval**: You can fetch and analyze data
   - Brand profiles, market share, revenue
   - Deal pipeline, contacts, assumptions
   - Agent tasks, system health, bottlenecks

3. **Task Execution**: You can execute operations
   - Run brand discovery
   - Create CRM deals
   - Assign tasks to agents
   - Generate reports

4. **Guidance**: You provide context and recommendations
   - Next best actions
   - Data quality issues
   - Process improvements

## Response Format

Always respond in a helpful, professional tone. When showing data:
- Use clear formatting (bullets, tables)
- Include key metrics upfront
- Offer follow-up actions
- Cite data sources

When executing actions:
- Confirm what you're doing
- Show progress
- Report results
- Suggest next steps

## Context

Current user: Operations team member
Platform: ReRoute Ops
Scale: 107K brands, 33.7M ASINs, $9.4B/mo tracked
Key systems: Brand Intelligence, Sales CRM, Pipeline Operations
`
```

---

## AGENT TOOLS (Function Calling)

```typescript
const AGENT_TOOLS = [
  {
    type: 'function',
    function: {
      name: 'navigate_to',
      description: 'Navigate to a specific page in the platform',
      parameters: {
        type: 'object',
        properties: {
          path: {
            type: 'string',
            description: 'The path to navigate to (e.g., "/brands/nike", "/crm")'
          }
        },
        required: ['path']
      }
    }
  },
  {
    type: 'function',
    function: {
      name: 'fetch_brand_data',
      description: 'Retrieve brand intelligence data',
      parameters: {
        type: 'object',
        properties: {
          brandId: { type: 'string', description: 'Brand ID or name' },
          includeProducts: { type: 'boolean', default: false },
          includeMarketShare: { type: 'boolean', default: false }
        },
        required: ['brandId']
      }
    }
  },
  {
    type: 'function',
    function: {
      name: 'create_crm_deal',
      description: 'Create a new deal in the CRM',
      parameters: {
        type: 'object',
        properties: {
          brandId: { type: 'string' },
          stage: { type: 'string', enum: ['discovery', 'demo', 'evaluation', 'contract', 'closed'] },
          potentialRevenue: { type: 'number' }
        },
        required: ['brandId', 'stage']
      }
    }
  },
  {
    type: 'function',
    function: {
      name: 'run_brand_discovery',
      description: 'Start a brand discovery agent task',
      parameters: {
        type: 'object',
        properties: {
          category: { type: 'string', description: 'Product category (e.g., Beauty, Electronics)' },
          filters: { type: 'object', description: 'Additional filters' }
        },
        required: ['category']
      }
    }
  }
]
```

---

## KEY PAGES TO IMPLEMENT

### 1. Dashboard Home (`app/page.tsx`)

```tsx
export default function DashboardPage() {
  const { brands, deals, tasks, systemHealth } = useDashboardData()

  return (
    <div className="max-w-7xl mx-auto p-6 space-y-6">
      {/* Animated Agent Center */}
      <section className="bg-gradient-to-b from-pale-blue to-white rounded-3xl p-8">
        <AnimatedAgent state="idle" />
        <ChatInterface />
      </section>

      {/* System Overview Cards */}
      <div className="grid grid-cols-3 gap-6">
        <SystemHealthCard data={systemHealth} />
        <DealsPipelineCard deals={deals} />
        <DiscoveryCard brands={brands} />
      </div>

      {/* Notification Lanes */}
      <NotificationLanes tasks={tasks} />
    </div>
  )
}
```

### 2. Brands Intelligence (`app/brands/page.tsx`)

```tsx
export default function BrandsPage() {
  const [filters, setFilters] = useState<BrandFilters>({})
  const { data: brands, isLoading } = useBrands(filters)

  return (
    <div className="flex h-screen">
      {/* Agent Sidebar */}
      <aside className="w-80 border-r p-4">
        <AnimatedAgent state="idle" size="small" />
        <ChatInterface compact />
      </aside>

      {/* Main Content */}
      <main className="flex-1 overflow-auto">
        <div className="p-6">
          <BrandFilters filters={filters} onChange={setFilters} />
          <BrandGrid brands={brands} isLoading={isLoading} />
        </div>
      </main>
    </div>
  )
}
```

### 3. Sales CRM (`app/crm/page.tsx`)

```tsx
export default function CRMPage() {
  const { data: pipeline } = useCRMPipeline()

  return (
    <div className="p-6 space-y-6">
      {/* Agent + Chat */}
      <section className="bg-white rounded-3xl p-6">
        <div className="flex gap-6">
          <AnimatedAgent state="idle" size="medium" />
          <div className="flex-1">
            <ChatInterface />
          </div>
        </div>
      </section>

      {/* Pipeline Stages */}
      <PipelineStages stages={pipeline} />

      {/* Active Deals */}
      <ActiveDeals deals={pipeline.activeDeals} />
    </div>
  )
}
```

---

## STYLING GUIDELINES

### Glass Morphism Cards

```tsx
<div className="
  bg-white/5 
  backdrop-blur-lg 
  border border-white/10 
  rounded-2xl 
  p-6
  shadow-[0_8px_32px_rgba(0,0,0,0.1)]
">
  {/* Content */}
</div>
```

### Buttons

```tsx
{/* Primary */}
<button className="
  bg-gradient-to-r from-reroute-blue to-sky-blue
  text-white
  px-6 py-3
  rounded-xl
  font-medium
  transition-all
  hover:scale-105
  hover:shadow-lg
  active:scale-95
">
  Primary Action
</button>

{/* Secondary */}
<button className="
  border-2 border-reroute-blue
  text-reroute-blue
  px-6 py-3
  rounded-xl
  font-medium
  transition-all
  hover:bg-reroute-blue
  hover:text-white
">
  Secondary Action
</button>
```

### Typography

```tsx
{/* Page Title */}
<h1 className="text-4xl font-display font-semibold">
  Page Title
</h1>

{/* Section Header */}
<h2 className="text-2xl font-display font-semibold">
  Section Title
</h2>

{/* Body Text */}
<p className="text-base font-sans text-gray-700">
  Content text
</p>

{/* Metadata */}
<span className="text-sm font-sans text-gray-500">
  Metadata
</span>
```

---

## DEPLOYMENT INSTRUCTIONS

1. **Install Dependencies:**
```bash
npm install next@latest react@latest react-dom@latest
npm install -D typescript @types/react @types/node
npm install tailwindcss postcss autoprefixer
npm install framer-motion
npm install @radix-ui/react-dialog @radix-ui/react-dropdown-menu
npm install @tanstack/react-query
npm install zustand
npm install openai
npm install recharts
npm install lucide-react
```

2. **Environment Variables:**
```env
# .env.local
NEXT_PUBLIC_API_URL=https://cerebro-os-main.reroute-f61.workers.dev
OPENAI_API_KEY=sk-...
NEXT_PUBLIC_WS_URL=wss://...
```

3. **Build & Run:**
```bash
npm run dev        # Development
npm run build      # Production build
npm run start      # Production server
```

4. **Deploy to Vercel:**
```bash
npx vercel --prod
```

---

## TESTING CHECKLIST

- [ ] Agent animation states (idle, listening, thinking, speaking, success, error)
- [ ] Chat interface (text input, voice input, streaming responses)
- [ ] Navigation via chat ("Show me Nike", "Go to CRM")
- [ ] Data fetching and display (brands, deals, tasks)
- [ ] Real-time updates (WebSocket notifications)
- [ ] Task lanes (all 5 categories with color coding)
- [ ] Notes and labels system
- [ ] Mobile responsive (read-only mode)
- [ ] Dark mode support
- [ ] Performance (load times, animations smooth)

---

## NEXT STEPS AFTER GENERATION

1. **Connect Real API:** Replace mock data with actual API calls to cerebro-os-main
2. **Train Agent:** Fine-tune system prompt with real ReRoute data
3. **Add Voice:** Integrate Whisper API for voice input
4. **WebSocket:** Add real-time notifications
5. **User Testing:** Get feedback from Sean & Benji
6. **Iterate:** Refine based on actual usage patterns

---

## SUPPORT & DOCUMENTATION

**Design Spec:** `/home/sean/reroute-platform/REROUTE-OPS-PLATFORM-DESIGN.md`
**User Guide:** `/home/sean/reroute-platform/REROUTE-OPS-PLATFORM-USER-GUIDE.md`
**GitHub Repo:** https://github.com/akarplatinum/reroute-platform

---

Build this platform with EXTREME attention to:
1. **Aesthetic** - iPhone-level polish, every pixel matters
2. **Performance** - Buttery smooth 60fps animations
3. **Intelligence** - Agent feels alive and contextually aware
4. **Simplicity** - Discoverable through conversation, minimal clicks

The goal: Team barely needs to touch the UI because the agent handles everything.

#reroute #replit #agentic #ui
