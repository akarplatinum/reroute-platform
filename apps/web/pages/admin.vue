<template>
  <NuxtLayout name="default">
    <div class="p-8">
      <!-- Header -->
      <div class="mb-8">
        <h1 class="text-3xl font-bold mb-2">Admin Control Panel</h1>
        <p class="text-text-secondary">System health, worker status, and infrastructure monitoring</p>
      </div>
      
      <!-- System Health -->
      <div class="grid grid-cols-4 gap-6 mb-8">
        <div class="card">
          <div class="text-sm text-text-tertiary mb-2">Workers Status</div>
          <div class="text-3xl font-mono font-bold text-success">5/5</div>
          <div class="text-xs text-success mt-2">All healthy</div>
        </div>
        
        <div class="card">
          <div class="text-sm text-text-tertiary mb-2">D1 Database</div>
          <div class="text-3xl font-mono font-bold text-success">✓</div>
          <div class="text-xs text-text-secondary mt-2">388 MB / 10 GB</div>
        </div>
        
        <div class="card">
          <div class="text-sm text-text-tertiary mb-2">Queue Backlog</div>
          <div class="text-3xl font-mono font-bold">1.2K</div>
          <div class="text-xs text-text-secondary mt-2">Avg wait: 45s</div>
        </div>
        
        <div class="card">
          <div class="text-sm text-text-tertiary mb-2">Monthly Costs</div>
          <div class="text-3xl font-mono font-bold text-chart-brand">$67</div>
          <div class="text-xs text-text-secondary mt-2">Under budget</div>
        </div>
      </div>
      
      <!-- Workers Status -->
      <div class="card mb-6">
        <h2 class="text-xl font-semibold mb-4">Cloudflare Workers</h2>
        <div class="space-y-3">
          <div v-for="worker in workers" :key="worker.name"
               class="flex items-center justify-between p-4 bg-bg-primary rounded-md">
            <div class="flex items-center gap-4">
              <span class="w-3 h-3 rounded-full" :class="worker.status === 'healthy' ? 'bg-success' : 'bg-danger'"></span>
              <div>
                <div class="font-medium">{{ worker.name }}</div>
                <div class="text-xs text-text-tertiary">{{ worker.description }}</div>
              </div>
            </div>
            <div class="flex gap-8 text-sm">
              <div class="text-center">
                <div class="font-mono font-semibold">{{ worker.requests }}</div>
                <div class="text-xs text-text-tertiary">Requests/min</div>
              </div>
              <div class="text-center">
                <div class="font-mono font-semibold">{{ worker.latency }}ms</div>
                <div class="text-xs text-text-tertiary">Avg latency</div>
              </div>
              <div class="text-center">
                <div class="font-mono font-semibold">{{ worker.errors }}%</div>
                <div class="text-xs text-text-tertiary">Error rate</div>
              </div>
            </div>
          </div>
        </div>
      </div>
      
      <!-- Database Tables -->
      <div class="card mb-6">
        <h2 class="text-xl font-semibold mb-4">D1 Database Tables</h2>
        <div class="overflow-x-auto">
          <table class="w-full">
            <thead class="border-b border-border-primary">
              <tr class="text-left text-xs font-semibold text-text-tertiary uppercase">
                <th class="pb-3">Table</th>
                <th class="pb-3">Row Count</th>
                <th class="pb-3">Size</th>
                <th class="pb-3">Last Updated</th>
                <th class="pb-3"></th>
              </tr>
            </thead>
            <tbody class="divide-y divide-border-primary">
              <tr v-for="table in tables" :key="table.name" class="hover:bg-bg-tertiary">
                <td class="py-3 font-medium">{{ table.name }}</td>
                <td class="py-3 font-mono text-sm">{{ table.rows }}</td>
                <td class="py-3 font-mono text-sm">{{ table.size }}</td>
                <td class="py-3 text-sm text-text-tertiary">{{ table.updated }}</td>
                <td class="py-3">
                  <button class="text-sm text-accent-primary hover:text-accent-hover">Query →</button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
      
      <!-- Recent Activity -->
      <div class="card">
        <h2 class="text-xl font-semibold mb-4">Recent Activity</h2>
        <div class="space-y-2">
          <div v-for="activity in activities" :key="activity.id"
               class="flex items-center justify-between p-3 bg-bg-primary rounded text-sm">
            <div class="flex items-center gap-3">
              <span class="text-lg">{{ activity.icon }}</span>
              <span>{{ activity.message }}</span>
            </div>
            <span class="text-xs text-text-tertiary">{{ activity.time }}</span>
          </div>
        </div>
      </div>
    </div>
  </NuxtLayout>
</template>

<script setup lang="ts">
const workers = ref([
  {
    name: 'asin-monitor',
    description: 'Discovers ASINs from seller pages',
    status: 'healthy',
    requests: 234,
    latency: 145,
    errors: 0.1
  },
  {
    name: 'entity-labeler',
    description: 'Classifies brands vs resellers',
    status: 'healthy',
    requests: 89,
    latency: 230,
    errors: 0.3
  },
  {
    name: 'deal-scorer',
    description: 'Scores brand opportunities',
    status: 'healthy',
    requests: 156,
    latency: 180,
    errors: 0.2
  },
  {
    name: 'priority-router',
    description: 'Routes high-value discoveries',
    status: 'healthy',
    requests: 203,
    latency: 95,
    errors: 0.0
  },
  {
    name: 'reroute-metrics',
    description: 'API endpoint for dashboards',
    status: 'healthy',
    requests: 412,
    latency: 65,
    errors: 0.1
  }
])

const tables = ref([
  { name: 'entities', rows: '107,284', size: '245 MB', updated: '2 min ago' },
  { name: 'relationships', rows: '523,891', size: '89 MB', updated: '5 min ago' },
  { name: 'activities', rows: '1,245,672', size: '34 MB', updated: '1 min ago' },
  { name: 'listings', rows: '1,203,456', size: '156 MB', updated: '3 min ago' }
])

const activities = ref([
  { id: '1', icon: '🔍', message: 'asin-monitor discovered 234 new ASINs', time: '2 min ago' },
  { id: '2', icon: '🏷️', message: 'entity-labeler classified 89 sellers', time: '5 min ago' },
  { id: '3', icon: '📊', message: 'deal-scorer updated 156 brand scores', time: '8 min ago' },
  { id: '4', icon: '🚀', message: 'priority-router flagged 23 high-priority brands', time: '12 min ago' }
])
</script>
