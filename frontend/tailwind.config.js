const cssVar = (name) => `rgb(var(--ws-${name}-rgb) / <alpha-value>)`;

/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: [
          "Inter",
          "Roboto",
          "-apple-system",
          "BlinkMacSystemFont",
          "Segoe UI",
          "Helvetica Neue",
          "Arial",
          "sans-serif",
        ],
        mono: [
          "SFMono-Regular",
          "ui-monospace",
          "Consolas",
          "Liberation Mono",
          "Menlo",
          "monospace",
        ],
      },
      colors: {
        // Every token resolves through CSS variables set by the appearance
        // engine (frontend/src/lib/appearance.js). The defaults are monochrome;
        // an administrator can re-grade accent, canvas, surface and ink, and the
        // grey ramp is derived from the surface/ink pair.
        paper: cssVar("canvas"),
        ink: cssVar("ink"),
        heading: cssVar("heading"),
        "hero-heading": cssVar("hero-heading"),
        line: cssVar("line"),
        muted: cssVar("muted"),
        graphite: cssVar("gray-800"),
        accent: cssVar("accent"),
        "accent-hover": cssVar("accent-hover"),
        "on-accent": cssVar("on-accent"),
        surface: cssVar("surface"),
        canvas: cssVar("canvas"),
        black: cssVar("ink"),
        white: cssVar("surface"),
        gray: {
          50: cssVar("gray-50"),
          100: cssVar("gray-100"),
          200: cssVar("gray-200"),
          300: cssVar("gray-300"),
          400: cssVar("gray-400"),
          500: cssVar("gray-500"),
          600: cssVar("gray-600"),
          700: cssVar("gray-700"),
          800: cssVar("gray-800"),
          900: cssVar("gray-900"),
          950: cssVar("gray-950"),
        },
      },
      letterSpacing: {
        widest: "0.24em",
        mega: "0.34em",
      },
      maxWidth: {
        sheet: "210mm",
      },
    },
  },
  plugins: [],
};
