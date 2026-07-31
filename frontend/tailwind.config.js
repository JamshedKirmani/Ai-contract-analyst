/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          900: "#12151B",
          800: "#1B2028",
          700: "#252B35",
          600: "#333A46",
        },
        parchment: {
          100: "#EDE9DD",
          200: "#D9D3C2",
          300: "#9C978A",
        },
        brass: {
          400: "#D8B968",
          500: "#C9A44C",
          600: "#A6813A",
        },
        burgundy: {
          400: "#A85252",
          500: "#8C3B3B",
          600: "#6E2C2C",
        },
        ledger: {
          400: "#4E8A7E",
          500: "#3E6B63",
          600: "#2E4F49",
        },
      },
      fontFamily: {
        serif: ["'Source Serif 4'", "Georgia", "serif"],
        sans: ["'IBM Plex Sans'", "system-ui", "sans-serif"],
        mono: ["'IBM Plex Mono'", "monospace"],
      },
    },
  },
  plugins: [],
};
