import { describe, it, expect } from 'vitest';
import { execSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const ROOT = process.cwd();

describe('DEMO mode & production bundle guards', () => {
  it('rejects production build when VITE_DEMO_MODE=true', () => {
    let failed = false;
    try {
      execSync('npx vite build --mode production', {
        cwd: ROOT,
        env: { ...process.env, VITE_DEMO_MODE: 'true' },
        stdio: 'pipe',
      });
    } catch (err) {
      failed = true;
      const output = String((err as { stderr?: Buffer; stdout?: Buffer }).stderr || '');
      expect(output).toContain('VITE_DEMO_MODE=true is forbidden in production builds');
    }
    expect(failed).toBe(true);
  }, 30000);

  it('ensures built production bundle (dist/) contains no demo fixtures, PII, or competitor branding', () => {
    const assetsDir = path.join(ROOT, 'dist', 'assets');
    if (!fs.existsSync(assetsDir)) {
      throw new Error('dist/assets does not exist; run npm run build before verifying bundle.');
    }

    const forbidden = [
      /Demo Carrier Alpha/i,
      /Demo Freight Brokerage/i,
      /DEMO DATA — Simulated/i,
      /\bnumeo\b/i,
      /shokhjaxon/i,
      /4242\s*••••/,
      /silkroadfreight/i,
    ];

    const files = fs.readdirSync(assetsDir).filter((f) => f.endsWith('.js'));
    expect(files.length).toBeGreaterThan(0);

    for (const file of files) {
      const content = fs.readFileSync(path.join(assetsDir, file), 'utf8');
      for (const pattern of forbidden) {
        expect(content).not.toMatch(pattern);
      }
    }
  });
});
