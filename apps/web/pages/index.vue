<template>
  <div class="min-h-screen flex items-center justify-center bg-bg-primary">
    <div class="text-center space-y-6">
      <h1 class="text-4xl font-bold">ReRoute Platform</h1>
      <p class="text-text-secondary">Redirecting to marketing page...</p>
      <div class="flex justify-center">
        <div class="animate-spin h-8 w-8 border-4 border-accent-primary border-t-transparent rounded-full"></div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
definePageMeta({
  layout: false
})

// Redirect to marketing page
onMounted(() => {
  setTimeout(() => {
    navigateTo('/marketing')
  }, 500)
})
</script>
