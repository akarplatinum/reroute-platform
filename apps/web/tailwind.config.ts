import type { Config } from 'tailwindcss'

export default <Partial<Config>>{
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        // Dark theme surfaces
        'bg-primary': '#0a0a0a',
        'bg-secondary': '#161616',
        'bg-tertiary': '#1f1f1f',
        
        // Borders
        'border-primary': '#262626',
        'border-secondary': '#333333',
        'border-tertiary': '#404040',
        
        // Text
        'text-primary': '#ffffff',
        'text-secondary': '#9ca3af',
        'text-tertiary': '#6b7280',
        'text-disabled': '#4b5563',
        
        // Brand accent (Electric Indigo)
        'accent-primary': '#3938dd',
        'accent-hover': '#4f4ee6',
        'accent-active': '#2825c4',
        
        // Data viz
        'chart-brand': '#0E8F5E',
        'chart-reseller': '#B23A48',
        'chart-gap': '#B9781F',
        'chart-amazon': '#146EB4',
        'chart-neutral': '#6b7280'
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'SF Mono', 'Monaco', 'monospace']
      },
      spacing: {
        '1': '4px',
        '2': '8px',
        '3': '12px',
        '4': '16px',
        '5': '20px',
        '6': '24px',
        '8': '32px',
        '10': '40px',
        '12': '48px',
        '16': '64px',
        '20': '80px',
        '24': '96px',
        '32': '128px'
      },
      borderRadius: {
        'none': '0px',
        'sm': '4px',
        'md': '8px',
        'lg': '12px',
        'xl': '16px',
        'full': '9999px'
      }
    }
  }
}
