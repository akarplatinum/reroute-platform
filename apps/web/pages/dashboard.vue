<template>
  <NuxtLayout name="default">
    <div class="p-8">
      <!-- Header -->
      <div class="mb-8 flex justify-between items-start">
        <div>
          <h1 class="text-3xl font-bold mb-2">Discovery Dashboard</h1>
          <p class="text-text-secondary">Live intelligence from {{ stats.totals.brands.toLocaleString() }} brands</p>
          <div v-if="syncStatus" class="mt-2 text-xs text-text-tertiary">
            D1 Sync: {{ syncStatus.progress_percent }}% complete ({{ syncStatus.current_brands.toLocaleString() }} / {{ syncStatus.target_brands.toLocaleString() }} brands)
          </div>
        </div>
        <div class="text-right">
          <div class="text-xs text-text-tertiary">Last updated</div>
          <div class="text-sm font-mono">{{ lastUpdated }}</div>
          <button @click="refreshData" class="mt-2 text-xs text-accent-primary hover:text-accent-hover">
            ↻ Refresh
          </button>
        </div>
      </div>
      
      <!-- Key Metrics - LIVE DATA -->
      <div class="grid grid-cols-4 gap-6 mb-8">
        <div class="card">
          <div class="text-sm text-text-tertiary mb-2">Total Brands</div>
          <div class="text-3xl font-mono font-bold text-accent-primary">
            {{ stats.totals.brands.toLocaleString() }}
          </div>
          <div class="text-xs text-success mt-2" v-if="stats.recent.brands_last_7d > 0">
            ↑ {{ stats.recent.brands_last_7d }} this week
          </div>
        </div>
        
        <div class="card">
          <div class="text-sm text-text-tertiary mb-2">Monthly Volume</div>
          <div class="text-3xl font-mono font-bold text-chart-brand">
            ${{ formatRevenue(stats.totals.revenue_monthly_cents) }}
          </div>
          <div class="text-xs text-text-secondary mt-2">Estimated marketplace sales</div>
        </div>
        
        <div class="card">
          <div class="text-sm text-text-tertiary mb-2">Active ASINs</div>
          <div class="text-3xl font-mono font-bold text-chart-amazon">
            {{ formatNumber(stats.totals.asins) }}
          </div>
          <div class="text-xs text-info mt-2" v-if="stats.recent.asins_last_7d > 0">
            +{{ stats.recent.asins_last_7d.toLocaleString() }} this week
          </div>
        </div>
        
        <div class="card">
          <div class="text-sm text-text-tertiary mb-2">Sellers Tracked</div>
          <div class="text-3xl font-mono font-bold text-chart-reseller">
            {{ formatNumber(stats.totals.sellers) }}
          </div>
          <div class="text-xs text-warning mt-2">
            {{ stats.totals.violations.toLocaleString() }} MAP violations
          </div>
        </div>
      </div>

      <!-- Recent Discoveries -->
      <div class="card mb-6" v-if="recentDiscoveries.length > 0">
        <div class="mb-4">
          <h2 class="text-lg font-semibold">Recent Discoveries (Last 24h)</h2>
          <p class="text-sm text-text-secondary">{{ recentDiscoveries.length }} new brands found</p>
        </div>
        <div class="space-y-2 max-h-48 overflow-y-auto">
          <div v-for="discovery in recentDiscoveries.slice(0, 10)" :key="discovery.timestamp" 
               class="flex justify-between items-center p-2 hover:bg-bg-tertiary rounded">
            <div>
              <div class="font-medium text-sm">{{ discovery.name }}</div>
              <div class="text-xs text-text-tertiary">{{ formatTimestamp(discovery.timestamp) }}</div>
            </div>
            <div class="text-sm font-mono text-chart-brand">
              ${{ formatRevenue(discovery.value) }}/mo
            </div>
          </div>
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
          <button class="btn btn-primary" @click="exportData">Export</button>
        </div>
      </div>
      
      <!-- Brands Table - LIVE DATA -->
      <div class="card">
        <div class="mb-4">
          <h2 class="text-lg font-semibold">Top Brands by Revenue</h2>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full">
            <thead class="border-b border-border-primary">
              <tr class="text-left text-xs font-semibold text-text-tertiary uppercase tracking-wider">
                <th class="pb-3">Brand</th>
                <th class="pb-3">Strategy</th>
                <th class="pb-3">Monthly Revenue</th>
                <th class="pb-3">Listings</th>
                <th class="pb-3">Resellers</th>
                <th class="pb-3">Discovered</th>
                <th class="pb-3"></th>
              </tr>
            </thead>
            <tbody class="divide-y divide-border-primary">
              <tr v-for="brand in topBrands" :key="brand.id" class="hover:bg-bg-tertiary cursor-pointer">
                <td class="py-4">
                  <div class="font-medium">{{ brand.name }}</div>
                  <div class="text-xs text-text-tertiary">{{ brand.canonical_name }}</div>
                </td>
                <td class="py-4">
                  <span class="px-2 py-1 rounded text-xs font-medium bg-bg-tertiary">
                    {{ brand.channel_strategy || 'unknown' }}
                  </span>
                </td>
                <td class="py-4 font-mono font-medium text-chart-brand">
                  ${{ formatRevenue(brand.amazon_revenue_monthly_cents) }}
                </td>
                <td class="py-4 font-mono text-sm">{{ brand.listing_count || 0 }}</td>
                <td class="py-4 font-mono text-sm">{{ brand.reseller_count || 0 }}</td>
                <td class="py-4 text-xs text-text-tertiary">
                  {{ formatDate(brand.discovered_at) }}
                </td>
                <td class="py-4">
                  <button class="text-sm text-accent-primary hover:text-accent-hover">View →</button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <div v-if="loading" class="text-center py-8 text-text-tertiary">
          Loading live data...
        </div>
      </div>
    </div>
  </NuxtLayout>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue';

const searchQuery = ref('');
const loading = ref(true);
const lastUpdated = ref('');

// Live stats from API
const stats = ref({
  totals: {
    brands: 0,
    asins: 0,
    sellers: 0,
    violations: 0,
    revenue_monthly_cents: 0,
  },
  recent: {
    brands_last_7d: 0,
    asins_last_7d: 0,
    sellers_last_7d: 0,
  },
});

const syncStatus = ref<any>(null);
const topBrands = ref<any[]>([]);
const recentDiscoveries = ref<any[]>([]);

// Fetch live data
async function fetchLiveData() {
  loading.value = true;
  try {
    // Get stats
    const statsRes = await fetch('https://cerebro-os-main.reroute-f61.workers.dev/api/stats/live');
    const statsData = await statsRes.json();
    if (statsData.success) {
      stats.value = statsData;
      syncStatus.value = statsData.sync_status;
    }

    // Get top brands
    const brandsRes = await fetch('https://cerebro-os-main.reroute-f61.workers.dev/api/brands/top?limit=20');
    const brandsData = await brandsRes.json();
    if (brandsData.success) {
      topBrands.value = brandsData.data;
    }

    // Get recent discoveries
    const discRes = await fetch('https://cerebro-os-main.reroute-f61.workers.dev/api/discoveries/recent?hours=24');
    const discData = await discRes.json();
    if (discData.success) {
      recentDiscoveries.value = discData.discoveries;
    }

    lastUpdated.value = new Date().toLocaleTimeString();
  } catch (error) {
    console.error('Failed to fetch live data:', error);
  } finally {
    loading.value = false;
  }
}

function refreshData() {
  fetchLiveData();
}

function formatRevenue(cents: number): string {
  if (!cents) return '0';
  const millions = cents / 100 / 1000000;
  if (millions >= 1) return `${millions.toFixed(1)}M`;
  const thousands = cents / 100 / 1000;
  return `${thousands.toFixed(0)}K`;
}

function formatNumber(num: number): string {
  if (!num) return '0';
  if (num >= 1000000) return `${(num / 1000000).toFixed(1)}M`;
  if (num >= 1000) return `${(num / 1000).toFixed(0)}K`;
  return num.toString();
}

function formatDate(dateStr: string): string {
  if (!dateStr) return 'Unknown';
  const date = new Date(dateStr);
  return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

function formatTimestamp(dateStr: string): string {
  if (!dateStr) return 'Unknown';
  const date = new Date(dateStr);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMins = Math.floor(diffMs / 60000);
  if (diffMins < 60) return `${diffMins}m ago`;
  const diffHours = Math.floor(diffMins / 60);
  if (diffHours < 24) return `${diffHours}h ago`;
  return formatDate(dateStr);
}

function exportData() {
  // TODO: Implement CSV export
  alert('Export functionality coming soon');
}

onMounted(() => {
  fetchLiveData();
  // Refresh every 30 seconds
  setInterval(fetchLiveData, 30000);
});
</script>
