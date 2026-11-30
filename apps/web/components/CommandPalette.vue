<template>
  <Teleport to="body">
    <div class="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-start justify-center pt-32" @click="$emit('close')">
      <div class="w-full max-w-2xl bg-bg-secondary border border-border-primary rounded-lg shadow-xl overflow-hidden" @click.stop>
        <!-- Search Input -->
        <div class="border-b border-border-primary p-4">
          <input 
            ref="searchInput"
            v-model="query"
            type="text"
            placeholder="Ask anything... (e.g., 'Show brands with >$1M revenue' or 'Find Built Bar profile')"
            class="w-full bg-transparent text-lg outline-none"
            @keydown.enter="executeCommand"
            @keydown.esc="$emit('close')"
          />
        </div>
        
        <!-- Results/Chat -->
        <div class="max-h-96 overflow-y-auto p-4 space-y-3">
          <!-- Chat History -->
          <div v-for="(message, idx) in chatHistory" :key="idx" class="space-y-2">
            <div v-if="message.role === 'user'" class="flex justify-end">
              <div class="bg-accent-primary text-white px-4 py-2 rounded-lg max-w-md">
                {{ message.content }}
              </div>
            </div>
            <div v-else class="flex justify-start">
              <div class="bg-bg-tertiary px-4 py-2 rounded-lg max-w-md">
                <div v-if="message.type === 'table'" class="space-y-2">
                  <div class="text-sm text-text-secondary mb-2">{{ message.caption }}</div>
                  <div class="overflow-x-auto">
                    <table class="w-full text-sm">
                      <thead class="border-b border-border-primary">
                        <tr>
                          <th v-for="col in message.data?.columns" :key="col" class="text-left pb-2 text-xs text-text-tertiary uppercase">
                            {{ col }}
                          </th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr v-for="(row, ridx) in message.data?.rows" :key="ridx" class="border-b border-border-primary/50">
                          <td v-for="(cell, cidx) in row" :key="cidx" class="py-2">
                            {{ cell }}
                          </td>
                        </tr>
                      </tbody>
                    </table>
                  </div>
                </div>
                <div v-else>
                  {{ message.content }}
                </div>
              </div>
            </div>
          </div>
          
          <!-- Loading State -->
          <div v-if="loading" class="flex items-center gap-2 text-text-tertiary">
            <div class="animate-spin h-4 w-4 border-2 border-accent-primary border-t-transparent rounded-full"></div>
            <span class="text-sm">Thinking...</span>
          </div>
          
          <!-- Quick Actions (when empty) -->
          <div v-if="chatHistory.length === 0 && !loading" class="space-y-2">
            <div class="text-sm text-text-tertiary mb-3">Quick actions:</div>
            <button 
              v-for="action in quickActions" 
              :key="action.text"
              @click="query = action.query; executeCommand()"
              class="w-full text-left p-3 bg-bg-tertiary hover:bg-bg-primary rounded-md text-sm transition-colors"
            >
              <div class="font-medium">{{ action.text }}</div>
              <div class="text-xs text-text-tertiary mt-1">{{ action.description }}</div>
            </button>
          </div>
        </div>
        
        <!-- Footer -->
        <div class="border-t border-border-primary p-3 bg-bg-primary text-xs text-text-tertiary">
          <div class="flex items-center justify-between">
            <div>Powered by AWS Bedrock AI</div>
            <div class="flex gap-4">
              <span>Press <kbd class="px-1 bg-bg-tertiary rounded">↵</kbd> to send</span>
              <span>Press <kbd class="px-1 bg-bg-tertiary rounded">esc</kbd> to close</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<script setup lang="ts">
const emit = defineEmits(['close'])

interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  type?: 'table' | 'text'
  caption?: string
  data?: {
    columns: string[]
    rows: string[][]
  }
}

const query = ref('')
const loading = ref(false)
const chatHistory = ref<ChatMessage[]>([])
const searchInput = ref<HTMLInputElement>()

const quickActions = [
  {
    text: 'Show top brands by revenue',
    query: 'Show me the top 10 brands by monthly revenue',
    description: 'Query brand rankings with revenue data'
  },
  {
    text: 'Find MAP violations',
    query: 'Show brands with MAP violations > 20',
    description: 'Identify brands with pricing enforcement issues'
  },
  {
    text: 'Search for a specific brand',
    query: 'Find Built Bar profile',
    description: 'Get complete brand intelligence report'
  },
  {
    text: 'List unauthorized resellers',
    query: 'Show unauthorized resellers for Built Bar',
    description: 'Enforcement and tracking data'
  }
]

onMounted(() => {
  searchInput.value?.focus()
})

const executeCommand = async () => {
  if (!query.value.trim() || loading.value) return
  
  const userQuery = query.value
  chatHistory.value.push({
    role: 'user',
    content: userQuery
  })
  
  query.value = ''
  loading.value = true
  
  try {
    // Simulate AI response (in production, call Bedrock API)
    await new Promise(resolve => setTimeout(resolve, 1000))
  
  if (userQuery.toLowerCase().includes('top') && userQuery.toLowerCase().includes('revenue')) {
    chatHistory.value.push({
      role: 'assistant',
      content: '',
      type: 'table',
      caption: 'Top 5 brands by monthly revenue',
      data: {
        columns: ['Brand', 'Revenue', 'Growth', 'Violations'],
        rows: [
          ['Built Bar', '$4.5M', '+12%', '23'],
          ['Copper Fit', '$3.2M', '+8%', '45'],
          ['Gravity Blanket', '$2.8M', '+15%', '12'],
          ['Pura Vida', '$2.1M', '+5%', '67'],
          ['Bearaby', '$1.9M', '+22%', '8']
        ]
      }
    })
  } else if (userQuery.toLowerCase().includes('built bar')) {
    chatHistory.value.push({
      role: 'assistant',
      content: `Built Bar Profile:

• Monthly Revenue: $4.5M
• Total Listings: 142 across 3 marketplaces
• Resellers: 67 (12 unauthorized)
• MAP Violations: 23 active
• Opportunity Score: 92/100

Would you like to see the reseller breakdown or enforcement recommendations?`
    })
  } else {
    chatHistory.value.push({
      role: 'assistant',
      content: `I can help you query brand data, track resellers, monitor violations, and execute enforcement actions. Try asking:\n\n• "Show brands in [category]"\n• "Find [brand name] profile"\n• "List violations for [brand]"\n• "Contact resellers below MAP"`
    })
  }
  } catch (error) {
    console.error('Error executing command:', error)
    chatHistory.value.push({
      role: 'assistant',
      content: 'Sorry, I encountered an error processing your request. Please try again.'
    })
  } finally {
    loading.value = false
  }
}
</script>
