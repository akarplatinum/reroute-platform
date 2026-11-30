<template>
  <NuxtLayout name="default">
    <div class="p-8">
      <!-- Header -->
      <div class="mb-8">
        <h1 class="text-3xl font-bold mb-2">Discovery Dashboard</h1>
        <p class="text-text-secondary">Monitor 107K+ brands across marketplace channels</p>
      </div>
      
      <!-- Key Metrics -->
      <div class="grid grid-cols-4 gap-6 mb-8">
        <div class="card">
          <div class="text-sm text-text-tertiary mb-2">Total Brands</div>
          <div class="text-3xl font-mono font-bold text-accent-primary">107,284</div>
          <div class="text-xs text-success mt-2">↑ 2.4% this week</div>
        </div>
        
        <div class="card">
          <div class="text-sm text-text-tertiary mb-2">Monthly Volume</div>
          <div class="text-3xl font-mono font-bold text-chart-brand">$2.4B</div>
          <div class="text-xs text-text-secondary mt-2">Estimated marketplace sales</div>
        </div>
        
        <div class="card">
          <div class="text-sm text-text-tertiary mb-2">Active Listings</div>
          <div class="text-3xl font-mono font-bold text-chart-amazon">1.2M</div>
          <div class="text-xs text-warning mt-2">245K MAP violations</div>
        </div>
        
        <div class="card">
          <div class="text-sm text-text-tertiary mb-2">Resellers Tracked</div>
          <div class="text-3xl font-mono font-bold text-chart-reseller">48.3K</div>
          <div class="text-xs text-info mt-2">12.1K unauthorized</div>
        </div>
      </div>
      
      <!-- Search & Filters -->
      <div class="card mb-6">
        <div class="flex gap-4">
          <input 
            type="text" 
            v-model="searchQuery"
            placeholder="Search brands, categories, or ASINs..."
            class="flex-1 bg-bg-primary border border-border-primary rounded-md px-4 py-2 text-sm focus:outline-none focus:border-accent-primary"
          />
          <button class="btn btn-secondary">Filters</button>
          <button class="btn btn-primary">Export</button>
        </div>
      </div>
      
      <!-- Brands Table -->
      <div class="card">
        <div class="overflow-x-auto">
          <table class="w-full">
            <thead class="border-b border-border-primary">
              <tr class="text-left text-xs font-semibold text-text-tertiary uppercase tracking-wider">
                <th class="pb-3">Brand</th>
                <th class="pb-3">Category</th>
                <th class="pb-3">Monthly Revenue</th>
                <th class="pb-3">Listings</th>
                <th class="pb-3">Resellers</th>
                <th class="pb-3">Violations</th>
                <th class="pb-3">Score</th>
                <th class="pb-3"></th>
              </tr>
            </thead>
            <tbody class="divide-y divide-border-primary">
              <tr v-for="brand in topBrands" :key="brand.id" class="hover:bg-bg-tertiary cursor-pointer">
                <td class="py-4">
                  <div class="font-medium">{{ brand.name }}</div>
                  <div class="text-xs text-text-tertiary">{{ brand.domain }}</div>
                </td>
                <td class="py-4 text-sm text-text-secondary">{{ brand.category }}</td>
                <td class="py-4 font-mono font-medium text-chart-brand">${{ formatNumber(brand.revenue) }}</td>
                <td class="py-4 font-mono text-sm">{{ formatNumber(brand.listings) }}</td>
                <td class="py-4 font-mono text-sm">{{ brand.resellers }}</td>
                <td class="py-4">
                  <span v-if="brand.violations > 0" class="text-danger font-mono text-sm">
                    {{ brand.violations }}
                  </span>
                  <span v-else class="text-success text-sm">✓</span>
                </td>
                <td class="py-4">
                  <span class="px-2 py-1 rounded text-xs font-medium" :class="getScoreClass(brand.score)">
                    {{ brand.score }}
                  </span>
                </td>
                <td class="py-4">
                  <button class="text-sm text-accent-primary hover:text-accent-hover">View →</button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </NuxtLayout>
</template>

<script setup lang="ts">
const searchQuery = ref('')

const topBrands = ref([
  {
    id: '1',
    name: 'Built Bar',
    domain: 'builtbar.com',
    category: 'Nutrition',
    revenue: 4500000,
    listings: 142,
    resellers: 67,
    violations: 23,
    score: 92
  },
  {
    id: '2',
    name: 'Copper Fit',
    domain: 'copperfit.com',
    category: 'Wellness',
    revenue: 3200000,
    listings: 218,
    resellers: 124,
    violations: 45,
    score: 87
  },
  {
    id: '3',
    name: 'Gravity Blanket',
    domain: 'gravityblankets.com',
    category: 'Home & Living',
    revenue: 2800000,
    listings: 89,
    resellers: 56,
    violations: 12,
    score: 94
  },
  {
    id: '4',
    name: 'Pura Vida',
    domain: 'puravidabracelets.com',
    category: 'Jewelry',
    revenue: 2100000,
    listings: 356,
    resellers: 203,
    violations: 67,
    score: 78
  },
  {
    id: '5',
    name: 'Bearaby',
    domain: 'bearaby.com',
    category: 'Home & Living',
    revenue: 1900000,
    listings: 45,
    resellers: 28,
    violations: 8,
    score: 96
  }
])

const formatNumber = (num: number) => {
  if (num >= 1000000) return (num / 1000000).toFixed(1) + 'M'
  if (num >= 1000) return (num / 1000).toFixed(1) + 'K'
  return num.toString()
}

const getScoreClass = (score: number) => {
  if (score >= 90) return 'bg-success-bg text-success'
  if (score >= 75) return 'bg-info-bg text-info'
  if (score >= 60) return 'bg-warning-bg text-warning'
  return 'bg-danger-bg text-danger'
}
</script>
