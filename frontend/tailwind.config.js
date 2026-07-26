/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        base: "#060a13",
        panel: "#0c1322",
        edge: "#1c2940",
        cyan: { DEFAULT: "#22d3ee", dim: "#0e7490" },
        danger: "#f43f5e",
        warn: "#f59e0b",
        ok: "#34d399",
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "monospace"],
      },
      boxShadow: {
        glow: "0 0 18px rgba(34,211,238,0.18)",
        "glow-red": "0 0 18px rgba(244,63,94,0.25)",
      },
    },
  },
  plugins: [],
};
