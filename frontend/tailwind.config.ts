import type { Config } from "tailwindcss";

const config: Config = {
    content: [
        "./pages/**/*.{js,ts,jsx,tsx,mdx}",
        "./components/**/*.{js,ts,jsx,tsx,mdx}",
        "./app/**/*.{js,ts,jsx,tsx,mdx}",
    ],
    theme: {
        extend: {
            colors: {
                background: "var(--background)",
                foreground: "var(--foreground)",
                rc: {
                    primary:       "#224d39",
                    "primary-dark": "#0e2d1e",
                    "primary-hover": "#1b3c2c",
                    amber:         "#FBBF24",
                    "amber-dim":   "#d4a017",
                    forest:        "#3A7D44",
                    parchment:     "#f8faf8",
                    surface:       "#FFFFFF",
                    "surface-gray": "#F9FAFB",
                    border:        "#E5E7EB",
                    ink:           "#1C1A17",
                    muted:         "#6B7280",
                    vata:          "#3B9BD4",
                    pitta:         "#E05A25",
                    kapha:         "#2D8C52",
                },
            },
            fontFamily: {
                sans:  ["Inter", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "Roboto", "sans-serif"],
                serif: ["Playfair Display", "Iowan Old Style", "Georgia", "serif"],
                mono:  ["JetBrains Mono", "ui-monospace", "SF Mono", "Menlo", "Consolas", "monospace"],
            },
            boxShadow: {
                "rc-sm": "0 1px 3px rgba(28,26,23,0.05), 0 1px 2px rgba(28,26,23,0.03)",
                "rc-md": "0 4px 12px rgba(28,26,23,0.06), 0 2px 4px rgba(28,26,23,0.04)",
                "rc-lg": "0 12px 28px rgba(28,26,23,0.08), 0 6px 12px rgba(28,26,23,0.05)",
                "rc-xl": "0 24px 56px rgba(28,26,23,0.12), 0 12px 24px rgba(28,26,23,0.06)",
                "rc-btn": "0 4px 12px rgba(34,77,57,0.25)",
                "rc-btn-hover": "0 6px 18px rgba(34,77,57,0.32)",
                "rc-focus": "0 0 0 3px rgba(34,77,57,0.12)",
                "rc-card": "0 24px 64px rgba(14,45,30,0.18), 0 4px 16px rgba(14,45,30,0.08)",
            },
            keyframes: {
                "fade-up": {
                    "0%":   { opacity: "0", transform: "translateY(12px)" },
                    "100%": { opacity: "1", transform: "translateY(0)" },
                },
                "fade-in": {
                    "0%":   { opacity: "0" },
                    "100%": { opacity: "1" },
                },
            },
            animation: {
                "fade-up":  "fade-up 0.4s cubic-bezier(0,0,0.2,1) both",
                "fade-in":  "fade-in 0.3s cubic-bezier(0,0,0.2,1) both",
            },
        },
    },
    plugins: [],
};
export default config;
