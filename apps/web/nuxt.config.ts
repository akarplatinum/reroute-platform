// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  compatibilityDate: '2024-11-01',
  devtools: { enabled: true },
  
  modules: [
    '@nuxt/ui'
  ],

  colorMode: {
    preference: 'dark',
    fallback: 'dark'
  },

  tailwindcss: {
    cssPath: '~/assets/css/tailwind.css',
    configPath: 'tailwind.config'
  },

  app: {
    head: {
      title: 'ReRoute - Marketplace Intelligence Platform',
      meta: [
        { charset: 'utf-8' },
        { name: 'viewport', content: 'width=device-width, initial-scale=1' },
        { 
          name: 'description', 
          content: 'Complete marketplace intelligence and enforcement platform for brands, resellers, and investors.' 
        }
      ],
      link: [
        { rel: 'icon', type: 'image/x-icon', href: '/favicon.ico' },
        {
          rel: 'stylesheet',
          href: 'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;500;600;700&display=swap'
        }
      ]
    }
  },

  runtimeConfig: {
    public: {
      cloudflareAccountId: process.env.CLOUDFLARE_ACCOUNT_ID || '',
      d1DatabaseId: process.env.D1_DATABASE_ID || '64abfeb7-ca38-4cae-a221-9fe43be11f30',
      apiEndpoint: process.env.API_ENDPOINT || 'https://reroute-metrics.sean-ren.workers.dev'
    }
  },

  nitro: {
    preset: 'cloudflare-pages',
    rollupConfig: {
      external: ['node:async_hooks']
    }
  },

  typescript: {
    strict: true,
    typeCheck: true
  }
})
