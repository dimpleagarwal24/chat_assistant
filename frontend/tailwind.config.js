/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50:  "#eef4ff",
          100: "#dbe6ff",
          200: "#bccfff",
          300: "#8eaeff",
          400: "#5b85ff",
          500: "#345fff",
          600: "#1f40f4",
          700: "#1730d0",
          800: "#152aa6",
          900: "#142a82",
        },
      },
      keyframes: {
        "bounce-dot": {
          "0%, 80%, 100%": { transform: "scale(0.5)", opacity: "0.4" },
          "40%": { transform: "scale(1)", opacity: "1" },
        },
        "fade-in": {
          "0%": { opacity: "0", transform: "translateY(4px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
      },
      animation: {
        "bounce-dot": "bounce-dot 1.2s infinite ease-in-out",
        "fade-in": "fade-in 0.18s ease-out both",
      },
    },
  },
  plugins: [],
};
