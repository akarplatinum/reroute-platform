<template>
  <NuxtLayout name="default">
    <div class="p-8">
      <!-- Header -->
      <div class="mb-8 flex justify-between items-center">
        <div>
          <h1 class="text-3xl font-bold mb-2">CRM Platform</h1>
          <p class="text-text-secondary">Manage brands, resellers, and investor relationships</p>
        </div>
        <button class="btn btn-primary">+ Add Entity</button>
      </div>
      
      <!-- Pipeline Overview -->
      <div class="grid grid-cols-5 gap-4 mb-8">
        <div class="card text-center">
          <div class="text-xs text-text-tertiary uppercase mb-2">Qualified</div>
          <div class="text-2xl font-mono font-bold">342</div>
        </div>
        <div class="card text-center">
          <div class="text-xs text-text-tertiary uppercase mb-2">Contacted</div>
          <div class="text-2xl font-mono font-bold">127</div>
        </div>
        <div class="card text-center">
          <div class="text-xs text-text-tertiary uppercase mb-2">Demo Scheduled</div>
          <div class="text-2xl font-mono font-bold">45</div>
        </div>
        <div class="card text-center">
          <div class="text-xs text-text-tertiary uppercase mb-2">Proposal Sent</div>
          <div class="text-2xl font-mono font-bold">23</div>
        </div>
        <div class="card text-center">
          <div class="text-xs text-text-tertiary uppercase mb-2">Closed Won</div>
          <div class="text-2xl font-mono font-bold text-success">12</div>
        </div>
      </div>
      
      <!-- Entity Type Tabs -->
      <div class="flex gap-2 mb-6 border-b border-border-primary">
        <button 
          v-for="tab in entityTabs" 
          :key="tab.value"
          @click="activeTab = tab.value"
          class="px-4 py-2 text-sm font-medium border-b-2 transition-colors"
          :class="activeTab === tab.value 
            ? 'border-accent-primary text-accent-primary' 
            : 'border-transparent text-text-secondary hover:text-text-primary'"
        >
          {{ tab.label }} ({{ tab.count }})
        </button>
      </div>
      
      <!-- Entities List -->
      <div class="card">
        <div class="space-y-4">
          <div v-for="entity in filteredEntities" :key="entity.id" 
               class="p-4 bg-bg-primary rounded-md hover:bg-bg-tertiary cursor-pointer transition-colors">
            <div class="flex justify-between items-start">
              <div class="flex-1">
                <div class="flex items-center gap-3 mb-2">
                  <h3 class="text-lg font-semibold">{{ entity.name }}</h3>
                  <span class="px-2 py-1 rounded text-xs font-medium bg-info-bg text-info">
                    {{ entity.type }}
                  </span>
                  <span v-if="entity.stage" class="px-2 py-1 rounded text-xs font-medium bg-warning-bg text-warning">
                    {{ entity.stage }}
                  </span>
                </div>
                <p class="text-sm text-text-secondary mb-3">{{ entity.description }}</p>
                <div class="flex gap-6 text-xs text-text-tertiary">
                  <span v-if="entity.revenue">Revenue: <span class="font-mono text-chart-brand">{{ entity.revenue }}</span></span>
                  <span v-if="entity.contacts">Contacts: <span class="font-mono">{{ entity.contacts }}</span></span>
                  <span>Last activity: {{ entity.lastActivity }}</span>
                </div>
              </div>
              <div class="flex gap-2">
                <button class="btn btn-ghost text-sm h-8 px-3">View</button>
                <button class="btn btn-secondary text-sm h-8 px-3">Edit</button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </NuxtLayout>
</template>

<script setup lang="ts">
const activeTab = ref('all')

const entityTabs = [
  { label: 'All Entities', value: 'all', count: 2341 },
  { label: 'Brands', value: 'brand', count: 1456 },
  { label: 'Resellers', value: 'reseller', count: 723 },
  { label: 'Investors', value: 'investor', count: 162 }
]

const entities = ref([
  {
    id: '1',
    name: 'Built Bar',
    type: 'Brand',
    stage: 'Demo Scheduled',
    description: 'High-protein nutrition bars with $4.5M monthly marketplace volume',
    revenue: '$4.5M/mo',
    contacts: 3,
    lastActivity: '2 hours ago'
  },
  {
    id: '2',
    name: 'Consumer Growth Partners',
    type: 'Investor',
    stage: 'Qualified',
    description: 'Series A-B consumer brands, $250M AUM, focus on CPG and health',
    revenue: null,
    contacts: 2,
    lastActivity: '1 day ago'
  },
  {
    id: '3',
    name: 'Prime Distribution LLC',
    type: 'Reseller',
    stage: 'Contacted',
    description: 'Unauthorized reseller of 23 brands, $1.2M monthly volume',
    revenue: '$1.2M/mo',
    contacts: 1,
    lastActivity: '3 days ago'
  },
  {
    id: '4',
    name: 'Gravity Blanket',
    type: 'Brand',
    stage: 'Proposal Sent',
    description: 'Weighted blankets, 89 listings, 12 MAP violations detected',
    revenue: '$2.8M/mo',
    contacts: 4,
    lastActivity: '5 hours ago'
  }
])

const filteredEntities = computed(() => {
  if (activeTab.value === 'all') return entities.value
  return entities.value.filter(e => e.type.toLowerCase() === activeTab.value)
})
</script>
