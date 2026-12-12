import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        canvas: "#050507",
        elevated: "#0C0C10",
        surface: "#14141A",
        hover: "#1C1C24",
        brand: {
          primary: "#E11D48",
          hover: "#F43F5E",
          secondary: "#FFFFFF",
          amber: "#F59E0B",
        },
        borderSubtle: "#23232E",
      },
      fontFamily: {
        display: ["var(--font-sans)", "sans-serif"],
        sans: ["var(--font-sans)", "sans-serif"],
        mono: ["var(--font-mono)", "monospace"],
      },
    },
  },
  plugins: [],
};

export default config;
