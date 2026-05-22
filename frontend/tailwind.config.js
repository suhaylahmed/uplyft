/** @type {import('tailwindcss').Config} */
export default {
    content: [
        "./index.html",
        "./src/**/*.{js,ts,jsx,tsx}",
    ],
    theme: {
        extend: {
            colors: {
                // Theme-aware (CSS variable-based)
                'theme-primary': 'var(--bg-primary)',
                'theme-secondary': 'var(--bg-secondary)',
                'theme-elevated': 'var(--bg-elevated)',
                'theme-text': 'var(--text-primary)',
                'theme-text-secondary': 'var(--text-secondary)',
                'theme-text-muted': 'var(--text-muted)',
                'theme-border': 'var(--border-subtle)',
                'theme-border-active': 'var(--border-active)',

                // Legacy aliases (gradual migration)
                background: 'var(--bg-primary)',
                surface: 'var(--bg-elevated)',
                primary: 'var(--text-primary)',
                secondary: 'var(--text-secondary)',
                muted: 'var(--text-muted)',
                card: 'var(--bg-secondary)',
                border: 'var(--border-subtle)',
                borderLight: 'var(--border-subtle)',

                // Brand accents (static)
                accent: {
                    blue: '#4a93db',
                    deep: '#2563b8',
                },

                // Semantic colors (CSS variable-based)
                success: 'var(--color-success)',
                error: 'var(--color-error)',
                warning: 'var(--color-warning)',
            },
            fontFamily: {
                sans: ['DM Sans', 'system-ui', 'sans-serif'],
            },
            boxShadow: {
                'soft': 'none',
                'card': 'none',
                'elevated': 'none',
                'glow': 'none',
            },
            borderRadius: {
                'xl': '1rem',
                '2xl': '1.25rem',
                '3xl': '1.5rem',
            },
        },
    },
    plugins: [
        require('@tailwindcss/typography'),
    ],
}