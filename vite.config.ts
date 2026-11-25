import { defineConfig, loadEnv, type Plugin } from 'vite';
import react from '@vitejs/plugin-react';
import { fileURLToPath, URL } from 'node:url';

function forbidDemoInProduction(mode: string, env: Record<string, string>): Plugin {
  const check = () => {
    const demoFlag = (env.VITE_DEMO_MODE ?? process.env.VITE_DEMO_MODE ?? '').trim().toLowerCase();
    if (mode === 'production' && (demoFlag === 'true' || demoFlag === '1')) {
      throw new Error(
        'BUILD FAILED: VITE_DEMO_MODE=true is forbidden in production builds (see docs/GLOBAL_RULES.md Rule A.2).',
      );
    }
  };
  return {
    name: 'forbid-demo-in-production',
    configResolved: check,
    buildStart: check,
  };
}

// https://vitejs.dev/config/
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '');
  const demoFlag = (env.VITE_DEMO_MODE ?? process.env.VITE_DEMO_MODE ?? '').trim().toLowerCase();
  if (mode === 'production' && (demoFlag === 'true' || demoFlag === '1')) {
    throw new Error(
      'BUILD FAILED: VITE_DEMO_MODE=true is forbidden in production builds (see docs/GLOBAL_RULES.md Rule A.2).',
    );
  }

  return {
    plugins: [react(), forbidDemoInProduction(mode, env)],
    resolve: {
      alias: {
        '@': fileURLToPath(new URL('./src', import.meta.url)),
      },
    },
    optimizeDeps: {
      exclude: ['lucide-react'],
    },
  };
});
