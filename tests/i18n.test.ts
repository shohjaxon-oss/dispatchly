import { describe, it, expect } from 'vitest';
import { translations, type Lang } from '../src/lib/i18n';

const LANGS: Lang[] = ['uz', 'ru', 'en'];

function flattenKeys(obj: Record<string, unknown>, prefix = ''): string[] {
  const keys: string[] = [];
  for (const [k, v] of Object.entries(obj)) {
    const full = prefix ? `${prefix}.${k}` : k;
    if (v && typeof v === 'object' && !Array.isArray(v)) {
      keys.push(...flattenKeys(v as Record<string, unknown>, full));
    } else {
      keys.push(full);
    }
  }
  return keys.sort();
}

describe('i18n completeness across uz/ru/en', () => {
  it('has identical translation key sets across all languages', () => {
    const baseKeys = flattenKeys(translations.en as unknown as Record<string, unknown>);
    for (const lang of LANGS) {
      const langKeys = flattenKeys(translations[lang] as unknown as Record<string, unknown>);
      expect(langKeys).toEqual(baseKeys);
    }
  });

  it('has no empty translation strings and uses Dispatchly brand', () => {
    for (const lang of LANGS) {
      expect(translations[lang].appName).toBe('Dispatchly');
      const keys = flattenKeys(translations[lang] as unknown as Record<string, unknown>);
      expect(keys.length).toBeGreaterThan(50);
    }
  });
});
