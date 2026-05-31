/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        obsidian: {
          DEFAULT: '#07080D',
          light: '#0D0F18',
          card: '#121522'
        },
        terminal: {
          green: '#00F299',
          green_fade: 'rgba(0, 242, 153, 0.15)',
          red: '#FF4A5A',
          red_fade: 'rgba(255, 74, 90, 0.15)',
          gold: '#FFC837',
          gold_fade: 'rgba(255, 200, 55, 0.15)',
          grid: '#1D243A',
          text: '#98A6C0'
        }
      },
      fontFamily: {
        mono: ['JetBrains Mono', 'Fira Code', 'Courier New', 'monospace'],
        sans: ['Inter', 'Roboto', 'system-ui', 'sans-serif']
      },
      boxShadow: {
        glass: '0 8px 32px 0 rgba(0, 0, 0, 0.37)',
        neon_green: '0 0 15px rgba(0, 242, 153, 0.3)',
        neon_red: '0 0 15px rgba(255, 74, 90, 0.3)'
      }
    },
  },
  plugins: [],
}
