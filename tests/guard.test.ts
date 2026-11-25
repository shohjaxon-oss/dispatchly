import { describe, it, expect } from 'vitest';
import { execSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

describe('scripts/guard.js', () => {
  it('passes on the repository source tree', () => {
    const out = execSync('node scripts/guard.js', { encoding: 'utf8' });
    expect(out).toContain('PASS: 0 guard violations found.');
  });

  it('exits non-zero when a branding, PII, or setTimeout violation is introduced', () => {
    const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'yolbars-guard-'));
    const badFile = path.join(tmpDir, 'bad.tsx');
    fs.writeFileSync(badFile, 'export const bad = "Numeo Spot";\n', 'utf8');

    let exitedNonZero = false;
    try {
      execSync(`node scripts/guard.js --target "${tmpDir}"`, { stdio: 'pipe' });
    } catch (err) {
      exitedNonZero = true;
      const stderr = String((err as { stderr?: Buffer }).stderr || '');
      expect(stderr).toContain('competitor brand name');
    } finally {
      fs.rmSync(tmpDir, { recursive: true, force: true });
    }

    expect(exitedNonZero).toBe(true);
  });
});
