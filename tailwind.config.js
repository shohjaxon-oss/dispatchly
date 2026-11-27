/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        // ── 3-colour token system ─────────────────────────────────────────
        // Exactly 3 colours: white (#FFFFFF), ink (#131B2B), grey (#7D8798).
        // Dark mode inverts white and #131B2B; grey remains unchanged.
        bg: {
          DEFAULT: 'var(--color-bg)',
          sub: 'var(--color-bg-sub)',
        },
        ink: {
          DEFAULT: 'var(--color-ink)',
          900: '#131B2B',
          800: '#131B2B',
          700: '#131B2B',
          600: '#131B2B',
          500: '#131B2B',
        },
        grey: 'var(--color-grey)',
        border: 'var(--color-border)',
        hover: 'var(--color-hover)',
        active: 'var(--color-active)',

        surface: {
          DEFAULT: 'var(--color-bg-sub)',
          card:    'var(--color-bg)',
          subtle:  'var(--color-bg-sub)',
          hover:   'var(--color-hover)',
        },
        line: {
          DEFAULT: 'var(--color-border)',
          dark:    'var(--color-border)',
        },
        muted:    'var(--color-grey)',
        'text-2': 'var(--color-grey)',

        brand: {
          blue:       '#131B2B',
          'blue-hover':'#131B2B',
          'blue-light':'var(--color-active)',
          'blue-subtle':'var(--color-hover)',
          dark:       '#131B2B',
          gray:       '#7D8798',
          lightgray:  '#7D8798',
          border:     'var(--color-border)',
          card:       'var(--color-bg)',
          bg:         'var(--color-bg-sub)',
          green:      '#131B2B',
          'green-light':'var(--color-active)',
        },
      },
      fontFamily: {
        sans: [
          'Inter',
          '-apple-system',
          'BlinkMacSystemFont',
          'Segoe UI',
          'Roboto',
          'sans-serif',
        ],
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
      boxShadow: {
        none: 'none',
        sm:   'none',
        DEFAULT: 'none',
        md:   'none',
        lg:   'none',
        xl:   'none',
        '2xl':'none',
      },
    },
  },
  plugins: [],
};
