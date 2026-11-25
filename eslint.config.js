import js from '@eslint/js';
import globals from 'globals';
import reactHooks from 'eslint-plugin-react-hooks';
import reactRefresh from 'eslint-plugin-react-refresh';
import tseslint from 'typescript-eslint';

export default tseslint.config(
  { ignores: ['dist'] },
  {
    extends: [js.configs.recommended, ...tseslint.configs.recommended],
    files: ['**/*.{ts,tsx}'],
    languageOptions: {
      ecmaVersion: 2020,
      globals: globals.browser,
    },
    plugins: {
      'react-hooks': reactHooks,
      'react-refresh': reactRefresh,
    },
    rules: {
      ...reactHooks.configs.recommended.rules,
      'no-console': ['error', { allow: ['warn', 'error'] }],
      'react-refresh/only-export-components': [
        'warn',
        { allowConstantExport: true },
      ],
    },
  },
  {
    files: ['src/components/**/*.{ts,tsx}'],
    rules: {
      'no-restricted-globals': [
        'error',
        {
          name: 'setTimeout',
          message: 'setTimeout is forbidden in components to prevent simulated delays.',
        },
      ],
      'no-restricted-properties': [
        'error',
        {
          object: 'window',
          property: 'setTimeout',
          message: 'window.setTimeout is forbidden in components to prevent simulated delays.',
        },
        {
          object: 'globalThis',
          property: 'setTimeout',
          message: 'globalThis.setTimeout is forbidden in components to prevent simulated delays.',
        },
      ],
    },
  },
);
