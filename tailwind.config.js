/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        numeo: {
          blue: '#1D68FE',
          'blue-hover': '#1554D1',
          'blue-light': '#EBF3FF',
          'blue-subtle': '#F0F6FF',
          dark: '#0F172A',
          gray: '#64748B',
          lightgray: '#94A3B8',
          border: '#E2E8F0',
          card: '#FFFFFF',
          bg: '#F8FAFC',
          green: '#10B981',
          'green-light': '#ECFDF5',
        },
        ink: {
          DEFAULT: '#0F172A',
          900: '#0F172A',
          800: '#1E293B',
          700: '#334155',
          600: '#475569',
          500: '#64748B',
        },
        bg: '#FFFFFF',
        surface: {
          DEFAULT: '#F8FAFC',
          card: '#FFFFFF',
          subtle: '#F1F5F9',
          hover: '#E2E8F0',
        },
        line: {
          DEFAULT: '#E2E8F0',
          dark: '#CBD5E1',
        },
        'text-2': '#334155',
        muted: '#64748B',
      },
      fontFamily: {
        sans: ['Inter', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
        mono: ['ui-monospace', 'SFMono-Regular', 'Menlo', 'monospace'],
      },
    },
  },
  plugins: [],
};
