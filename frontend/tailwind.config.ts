import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          950: "#0A0C12",
          900: "#0E1118",
          800: "#131722",
          700: "#1B2030",
          600: "#232A3D",
          500: "#2E3650",
        },
        mist: {
          400: "#5B6478",
          300: "#8B93A7",
          200: "#B7BECD",
          100: "#E4E7EE",
        },
        signal: {
          DEFAULT: "#7C6CFF",
          dim: "#5B4FCC",
          glow: "#A79BFF",
        },
        ember: {
          DEFAULT: "#FF7A45",
          dim: "#CC5F32",
        },
        success: "#3DDC97",
        danger: "#FF5C7A",
      },
      fontFamily: {
        display: ["var(--font-display)", "sans-serif"],
        body: ["var(--font-body)", "sans-serif"],
        mono: ["var(--font-mono)", "monospace"],
      },
      backgroundImage: {
        "grid-overlay":
          "linear-gradient(to right, rgba(139,147,167,0.06) 1px, transparent 1px), linear-gradient(to bottom, rgba(139,147,167,0.06) 1px, transparent 1px)",
      },
      backgroundSize: {
        grid: "40px 40px",
      },
    },
  },
  plugins: [],
};

export default config;
