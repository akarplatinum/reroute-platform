<template>
  <div class="flex min-h-screen">
    <!-- Sidebar Navigation -->
    <aside class="w-64 bg-bg-secondary border-r border-border-primary flex flex-col">
      <div class="p-6 border-b border-border-primary">
        <h1 class="text-2xl font-bold text-accent-primary">ReRoute</h1>
        <p class="text-sm text-text-tertiary mt-1">Marketplace Intelligence</p>
      </div>
      
      <nav class="flex-1 p-4 space-y-1">
        <NuxtLink
          v-for="item in navigation"
          :key="item.path"
          :to="item.path"
          class="flex items-center gap-3 px-4 py-3 rounded-md text-sm font-medium transition-colors"
          :class="isActive(item.path) 
            ? 'bg-accent-muted text-accent-primary' 
            : 'text-text-secondary hover:bg-bg-tertiary hover:text-text-primary'"
        >
          <span class="text-lg">{{ item.icon }}</span>
          <span>{{ item.label }}</span>
        </NuxtLink>
      </nav>
      
      <div class="p-4 border-t border-border-primary">
        <button class="btn btn-ghost w-full text-left" @click="openCommandPalette">
          <span class="flex items-center justify-between">
            <span class="text-sm text-text-tertiary">Command Palette</span>
            <kbd class="px-2 py-1 text-xs bg-bg-tertiary rounded border border-border-primary">⌘K</kbd>
          </span>
        </button>
      </div>
    </aside>
    
    <!-- Main Content -->
    <main class="flex-1 overflow-auto">
      <slot />
    </main>
    
    <!-- Command Palette Modal -->
    <CommandPalette v-if="showCommandPalette" @close="showCommandPalette = false" />
  </div>
</template>

<script setup lang="ts">
const route = useRoute()
const showCommandPalette = ref(false)

const navigation = [
  { label: 'Marketing', path: '/marketing', icon: '🚀' },
  { label: 'Discovery Dashboard', path: '/dashboard', icon: '📊' },
  { label: 'CRM Platform', path: '/crm', icon: '👥' },
  { label: 'Brand Portal', path: '/portal', icon: '🏢' },
  { label: 'Admin Panel', path: '/admin', icon: '⚙️' }
]

const isActive = (path: string) => {
  return route.path.startsWith(path)
}

const openCommandPalette = () => {
  showCommandPalette.value = true
}

// CMD+K shortcut
onMounted(() => {
  const handleKeydown = (e: KeyboardEvent) => {
    if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
      e.preventDefault()
      openCommandPalette()
    }
  }
  window.addEventListener('keydown', handleKeydown)
  onUnmounted(() => window.removeEventListener('keydown', handleKeydown))
})
</script>
