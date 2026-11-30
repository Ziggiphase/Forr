/** @type {import('tailwindcss').Config} */

// Forr palette — see the Site Blueprint, section 1 (Look and feel).
// Jasper-inspired, Forr's own values. Never put `coral.bright` under text.
const palette = {
  ink: "#0B1240",
  white: "#FFFFFF",
  warm: "#FFF6F2",
  coral: "#C93D1B",
  coralHover: "#A8301A",
  coralBright: "#F2552C",
  coralTint: "#FFE6DD",
  sky: "#6CB8F0",
  skyTint: "#D4ECFF",
  slate: "#475069",
  line: "#D9DDE6",
  mist: "#F4F6FA",
  error: "#B42318",
  errorTint: "#FEE4E2",
};

module.exports = {
  darkMode: "class",
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        // Blueprint tokens — use these in new code.
        ink: palette.ink,
        warm: palette.warm,
        coral: {
          DEFAULT: palette.coral,
          hover: palette.coralHover,
          bright: palette.coralBright,
          tint: palette.coralTint,
        },
        sky: { DEFAULT: palette.sky, tint: palette.skyTint },
        slate: palette.slate,
        line: palette.line,
        mist: palette.mist,

        // Legacy token names still used by the Inbox and Analytics pages,
        // remapped to the new palette until those pages are rebuilt.
        primary: palette.coral,
        "on-primary": palette.white,
        "primary-container": palette.coralTint,
        "on-primary-container": palette.coralHover,
        background: palette.white,
        surface: palette.white,
        "surface-bright": palette.white,
        "surface-container-lowest": palette.white,
        "surface-container-low": palette.mist,
        "surface-container": palette.mist,
        "surface-container-high": "#EAEDF3",
        "surface-container-highest": "#E2E6EE",
        "on-surface": palette.ink,
        "on-surface-variant": palette.slate,
        "secondary-container": palette.line,
        error: palette.error,
        "error-container": palette.errorTint,
      },
      borderRadius: {
        DEFAULT: "0.25rem",
        lg: "0.5rem",
        xl: "0.75rem",
        "2xl": "1rem",
        full: "9999px",
      },
      spacing: {
        xs: "4px",
        "container-max": "960px",
        base: "8px",
        md: "24px",
        sm: "12px",
        xl: "64px",
        gutter: "24px",
        lg: "40px",
      },
      fontFamily: {
        sans: ["var(--font-inter)", "Inter", "sans-serif"],
        serif: ["var(--font-serif)", "Georgia", "serif"],
        "headline-lg": ["var(--font-inter)", "sans-serif"],
        "headline-lg-mobile": ["var(--font-inter)", "sans-serif"],
        display: ["var(--font-inter)", "sans-serif"],
        "body-md": ["var(--font-inter)", "sans-serif"],
        "label-md": ["var(--font-inter)", "sans-serif"],
        "label-sm": ["var(--font-inter)", "sans-serif"],
        "body-lg": ["var(--font-inter)", "sans-serif"],
        "headline-md": ["var(--font-inter)", "sans-serif"],
      },
      fontSize: {
        "headline-lg": ["32px", { lineHeight: "1.2", letterSpacing: "-0.01em", fontWeight: "600" }],
        "headline-lg-mobile": ["28px", { lineHeight: "1.2", fontWeight: "600" }],
        display: ["48px", { lineHeight: "1.1", letterSpacing: "-0.02em", fontWeight: "600" }],
        "body-md": ["16px", { lineHeight: "1.6", fontWeight: "400" }],
        "label-md": ["14px", { lineHeight: "1.4", letterSpacing: "0.01em", fontWeight: "500" }],
        "label-sm": ["12px", { lineHeight: "1.4", fontWeight: "500" }],
        "body-lg": ["18px", { lineHeight: "1.6", fontWeight: "400" }],
        "headline-md": ["24px", { lineHeight: "1.3", fontWeight: "500" }],
      },
    },
  },
  plugins: [
    require("@tailwindcss/container-queries"),
    require("@tailwindcss/forms"),
  ],
};
