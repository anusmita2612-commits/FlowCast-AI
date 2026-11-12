import type { Config } from 'tailwindcss';

export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        freeflow: '#22c55e',
        moderate: '#facc15',
        heavy: '#f97316',
        severe: '#ef4444',
      },
    },
  },
  plugins: [],
} satisfies Config;
