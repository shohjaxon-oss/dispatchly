/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        // ── 3-colour token system ─────────────────────────────────────────
        // Use these everywhere. Only Sonner toasts may use other colours.
        bg: {
          DEFAULT: 'var(--color-bg)',
          sub: 'var(--color-bg-sub)',
        },
        ink: {
          DEFAULT: 'var(--color-ink)',
          // Legacy aliases kept so existing code doesn't break:
          900: '#202C42',
          800: '#202C42',
          700: '#202C42',
          600: '#202C42',
          500: '#202C42',
        },
        grey: 'var(--color-grey)',
        border: 'var(--color-border)',
        hover: 'var(--color-hover)',
        active: 'var(--color-active)',

        // ── Alias map for legacy utility classes in existing components ────
        // (keeps existing code compiling; colour resolves to token)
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

        // Legacy brand colours — kept so existing classNames don't error
        // but new code should NOT use these.
        brand: {
          blue:       '#202C42',
          'blue-hover':'#202C42',
          'blue-light':'var(--color-active)',
          'blue-subtle':'var(--color-hover)',
          dark:       '#202C42',
          gray:       '#7D8798',
          lightgray:  '#7D8798',
          border:     'var(--color-border)',
          card:       'var(--color-bg)',
          bg:         'var(--color-bg-sub)',
          green:      '#202C42',
          'green-light':'var(--color-active)',
        },
      },
      fontFamily: {
        sans: ['Inter', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
        mono: ['ui-monospace', 'SFMono-Regular', 'Menlo', 'monospace'],
      },
      // No shadow tokens — shadows are forbidden
      boxShadow: {
        none: 'none',
      },
    },
  },
  plugins: [],
};
