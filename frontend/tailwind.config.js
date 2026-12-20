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
          DEFAULT: 'rgb(var(--color-obsidian) / <alpha-value>)',
          light: 'rgb(var(--color-obsidian-light) / <alpha-value>)',
          lighter: 'rgb(var(--color-obsidian-lighter) / <alpha-value>)',
        },
        chrome: {
          DEFAULT: 'rgb(var(--color-chrome) / <alpha-value>)',
          dark: 'rgb(var(--color-chrome-dark) / <alpha-value>)',
          light: 'rgb(var(--color-chrome-light) / <alpha-value>)',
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