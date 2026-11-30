<template>
  <div class="min-h-screen bg-bg-primary">
    <!-- Hero Section -->
    <section class="relative overflow-hidden">
      <div class="max-w-7xl mx-auto px-6 py-32">
        <div class="text-center space-y-8">
          <h1 class="text-6xl font-black tracking-tight">
            Marketplace Intelligence<br/>
            <span class="text-accent-primary">That Actually Works</span>
          </h1>
          
          <p class="text-xl text-text-secondary max-w-2xl mx-auto leading-relaxed">
            Find unauthorized resellers, enforce MAP policies, and discover hidden marketplace opportunities with real-time data from 107K+ brands.
          </p>
          
          <div class="flex gap-4 justify-center">
            <button class="btn btn-primary text-lg px-8 h-14">
              Start Free Trial
            </button>
            <button class="btn btn-secondary text-lg px-8 h-14">
              Book Demo
            </button>
          </div>
          
          <div class="flex gap-8 justify-center text-sm text-text-tertiary pt-8">
            <div class="flex items-center gap-2">
              <span class="text-green-500">✓</span>
              <span>No credit card required</span>
            </div>
            <div class="flex items-center gap-2">
              <span class="text-green-500">✓</span>
              <span>Setup in 60 seconds</span>
            </div>
            <div class="flex items-center gap-2">
              <span class="text-green-500">✓</span>
              <span>Cancel anytime</span>
            </div>
          </div>
        </div>
      </div>
      
      <!-- Gradient Background -->
      <div class="absolute inset-0 -z-10">
        <div class="absolute top-0 left-1/4 w-96 h-96 bg-accent-primary/20 rounded-full blur-3xl"></div>
        <div class="absolute bottom-0 right-1/4 w-96 h-96 bg-chart-brand/20 rounded-full blur-3xl"></div>
      </div>
    </section>
    
    <!-- Stats Section -->
    <section class="py-20 border-t border-border-primary">
      <div class="max-w-7xl mx-auto px-6">
        <div class="grid grid-cols-4 gap-8">
          <div class="text-center">
            <div class="text-5xl font-mono font-bold text-accent-primary">107K+</div>
            <div class="text-sm text-text-secondary mt-2">Brands Tracked</div>
          </div>
          <div class="text-center">
            <div class="text-5xl font-mono font-bold text-chart-brand">$2.4B</div>
            <div class="text-sm text-text-secondary mt-2">Monthly Volume</div>
          </div>
          <div class="text-center">
            <div class="text-5xl font-mono font-bold text-chart-amazon">1.2M+</div>
            <div class="text-sm text-text-secondary mt-2">Listings Monitored</div>
          </div>
          <div class="text-center">
            <div class="text-5xl font-mono font-bold text-warning">24/7</div>
            <div class="text-sm text-text-secondary mt-2">Real-Time Updates</div>
          </div>
        </div>
      </div>
    </section>
    
    <!-- Features Section -->
    <section class="py-20">
      <div class="max-w-7xl mx-auto px-6">
        <h2 class="text-4xl font-bold text-center mb-16">Everything You Need</h2>
        
        <div class="grid md:grid-cols-3 gap-8">
          <div class="card card-hover">
            <div class="text-3xl mb-4">🔍</div>
            <h3 class="text-xl font-semibold mb-2">Reseller Discovery</h3>
            <p class="text-text-secondary">
              Find every seller moving your products across Amazon, eBay, and Walmart. Real-time alerts on new unauthorized distributors.
            </p>
          </div>
          
          <div class="card card-hover">
            <div class="text-3xl mb-4">📉</div>
            <h3 class="text-xl font-semibold mb-2">MAP Enforcement</h3>
            <p class="text-text-secondary">
              Automated pricing violation detection. One-click Amazon takedown requests with evidence documentation.
            </p>
          </div>
          
          <div class="card card-hover">
            <div class="text-3xl mb-4">📊</div>
            <h3 class="text-xl font-semibold mb-2">Revenue Analytics</h3>
            <p class="text-text-secondary">
              True marketplace revenue by channel, SKU-level velocity, and competitive positioning insights.
            </p>
          </div>
          
          <div class="card card-hover">
            <div class="text-3xl mb-4">🤖</div>
            <h3 class="text-xl font-semibold mb-2">AI Assistant</h3>
            <p class="text-text-secondary">
              Chat with your data. Ask questions, get insights, execute actions—all from one command palette.
            </p>
          </div>
          
          <div class="card card-hover">
            <div class="text-3xl mb-4">📧</div>
            <h3 class="text-xl font-semibold mb-2">Reseller CRM</h3>
            <p class="text-text-secondary">
              Track outreach, document evidence, manage enforcement pipeline from contact to delisting.
            </p>
          </div>
          
          <div class="card card-hover">
            <div class="text-3xl mb-4">🎯</div>
            <h3 class="text-xl font-semibold mb-2">Deal Scoring</h3>
            <p class="text-text-secondary">
              Investor-grade opportunity scoring. Find category winners before your competitors do.
            </p>
          </div>
        </div>
      </div>
    </section>
    
    <!-- CTA Section -->
    <section class="py-20 border-t border-border-primary">
      <div class="max-w-4xl mx-auto px-6 text-center">
        <h2 class="text-4xl font-bold mb-4">Ready to take control?</h2>
        <p class="text-xl text-text-secondary mb-8">
          Join 50+ brands using ReRoute to protect their marketplace presence.
        </p>
        <button class="btn btn-primary text-lg px-8 h-14">
          Start Free Trial →
        </button>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
definePageMeta({
  layout: false
})
</script>
