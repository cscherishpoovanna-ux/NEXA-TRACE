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
          DEFAULT: '#080808',
          light: '#101010',
          lighter: '#1a1a1a',
        },
        chrome: {
          DEFAULT: '#CDCBCA',
          dark: '#a0a0a0',
          light: '#e8e8e8',
        },
        laser: {
          DEFAULT: '#D41514',
          dark: '#a31010',
          light: '#e83838',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
    },
  },
  plugins: [],
}