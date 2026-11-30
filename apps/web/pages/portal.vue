<template>
  <NuxtLayout name="default">
    <div class="p-8">
      <!-- Header -->
      <div class="mb-8">
        <h1 class="text-3xl font-bold mb-2">Brand Intelligence Portal</h1>
        <p class="text-text-secondary">Monitor your reseller network and enforce distribution policies</p>
      </div>
      
      <!-- Alert Banner -->
      <div class="bg-warning-bg border border-warning rounded-lg p-4 mb-8 flex items-center justify-between">
        <div class="flex items-center gap-3">
          <span class="text-2xl">⚠️</span>
          <div>
            <div class="font-semibold text-warning">23 New MAP Violations Detected</div>
            <div class="text-sm text-text-secondary">3 resellers dropped prices below $24.99 threshold</div>
          </div>
        </div>
        <button class="btn btn-primary">Review Now</button>
      </div>
      
      <!-- Key Metrics -->
      <div class="grid grid-cols-4 gap-6 mb-8">
        <div class="card">
          <div class="text-sm text-text-tertiary mb-2">Total Resellers</div>
          <div class="text-3xl font-mono font-bold">67</div>
          <div class="text-xs text-danger mt-2">12 unauthorized</div>
        </div>
        
        <div class="card">
          <div class="text-sm text-text-tertiary mb-2">MAP Violations</div>
          <div class="text-3xl font-mono font-bold text-danger">23</div>
          <div class="text-xs text-text-secondary mt-2">↓ 8 from last week</div>
        </div>
        
        <div class="card">
          <div class="text-sm text-text-tertiary mb-2">Monthly Volume</div>
          <div class="text-3xl font-mono font-bold text-chart-brand">$4.5M</div>
          <div class="text-xs text-success mt-2">↑ 12% MoM</div>
        </div>
        
        <div class="card">
          <div class="text-sm text-text-tertiary mb-2">Active Listings</div>
          <div class="text-3xl font-mono font-bold">142</div>
          <div class="text-xs text-text-secondary mt-2">Across 3 marketplaces</div>
        </div>
      </div>
      
      <!-- Reseller Management -->
      <div class="card mb-6">
        <div class="flex justify-between items-center mb-6">
          <h2 class="text-xl font-semibold">Reseller Network</h2>
          <div class="flex gap-2">
            <button class="btn btn-secondary">Export</button>
            <button class="btn btn-primary">Bulk Action</button>
          </div>
        </div>
        
        <div class="space-y-3">
          <div v-for="reseller in resellers" :key="reseller.id"
               class="p-4 bg-bg-primary rounded-md hover:bg-bg-tertiary transition-colors">
            <div class="flex justify-between items-start">
              <div class="flex-1">
                <div class="flex items-center gap-3 mb-2">
                  <h3 class="font-semibold">{{ reseller.name }}</h3>
                  <span class="px-2 py-1 rounded text-xs font-medium" 
                        :class="reseller.authorized ? 'bg-success-bg text-success' : 'bg-danger-bg text-danger'">
                    {{ reseller.authorized ? 'Authorized' : 'Unauthorized' }}
                  </span>
                  <span v-if="reseller.violations > 0" 
                        class="px-2 py-1 rounded text-xs font-medium bg-warning-bg text-warning">
                    {{ reseller.violations }} violations
                  </span>
                </div>
                <div class="flex gap-6 text-sm text-text-secondary mb-3">
                  <span>Revenue: <span class="font-mono text-chart-brand">${{ (reseller.revenue / 1000).toFixed(0) }}K/mo</span></span>
                  <span>Listings: <span class="font-mono">{{ reseller.listings }}</span></span>
                  <span>Last contact: {{ reseller.lastContact }}</span>
                </div>
                <div class="flex gap-2">
                  <span class="px-2 py-1 rounded-sm text-xs bg-bg-tertiary text-text-tertiary">
                    {{ reseller.marketplace }}
                  </span>
                </div>
              </div>
              <div class="flex gap-2">
                <button class="btn btn-ghost text-sm h-8 px-3">Contact</button>
                <button class="btn btn-secondary text-sm h-8 px-3">Report</button>
                <button class="btn btn-primary text-sm h-8 px-3">View</button>
              </div>
            </div>
          </div>
        </div>
      </div>
      
      <!-- Enforcement Actions -->
      <div class="card">
        <h2 class="text-xl font-semibold mb-4">Recent Enforcement Actions</h2>
        <div class="space-y-3">
          <div v-for="action in actions" :key="action.id"
               class="flex items-center justify-between p-3 bg-bg-primary rounded">
            <div class="flex items-center gap-4">
              <span class="text-2xl">{{ action.icon }}</span>
              <div>
                <div class="font-medium text-sm">{{ action.title }}</div>
                <div class="text-xs text-text-tertiary">{{ action.time }}</div>
              </div>
            </div>
            <span class="px-2 py-1 rounded text-xs font-medium" :class="getActionClass(action.status)">
              {{ action.status }}
            </span>
          </div>
        </div>
      </div>
    </div>
  </NuxtLayout>
</template>

<script setup lang="ts">
const resellers = ref([
  {
    id: '1',
    name: 'Prime Distribution LLC',
    authorized: false,
    violations: 5,
    revenue: 125000,
    listings: 24,
    lastContact: '2 days ago',
    marketplace: 'Amazon'
  },
  {
    id: '2',
    name: 'HealthHub Direct',
    authorized: true,
    violations: 2,
    revenue: 89000,
    listings: 18,
    lastContact: '1 week ago',
    marketplace: 'Amazon'
  },
  {
    id: '3',
    name: 'FitLife Supplies',
    authorized: false,
    violations: 8,
    revenue: 67000,
    listings: 15,
    lastContact: 'Never',
    marketplace: 'eBay'
  }
])

const actions = ref([
  { id: '1', icon: '📧', title: 'Cease & desist sent to Prime Distribution LLC', time: '2 hours ago', status: 'Pending' },
  { id: '2', icon: '⚖️', title: 'Amazon takedown request submitted for ASIN B08X7K2M4N', time: '1 day ago', status: 'In Progress' },
  { id: '3', icon: '✅', title: 'MAP violation resolved - FitLife Supplies', time: '3 days ago', status: 'Completed' },
  { id: '4', icon: '🚫', title: 'Seller account suspended - FastDeals Inc', time: '1 week ago', status: 'Completed' }
])

const getActionClass = (status: string) => {
  if (status === 'Completed') return 'bg-success-bg text-success'
  if (status === 'In Progress') return 'bg-info-bg text-info'
  return 'bg-warning-bg text-warning'
}
</script>
