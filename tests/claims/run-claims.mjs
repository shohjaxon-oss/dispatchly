import fs from 'node:fs';
import path from 'node:path';

const ROOT = process.cwd();
const CLAIMS_PATH = path.join(ROOT, 'docs', 'claims.yaml');

function parseClaimsYaml(raw) {
  const claims = [];
  let current = null;
  const lines = raw.split(/\r?\n/);

  for (let i = 0; i < lines.length; i += 1) {
    const line = lines[i];
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith('#') || trimmed === 'claims:') {
      continue;
    }
    const idMatch = trimmed.match(/^-\s+id:\s*(.+)$/);
    if (idMatch) {
      if (current) claims.push(current);
      current = { id: unquote(idMatch[1]), claim: '', test: '' };
      continue;
    }
    const kvMatch = trimmed.match(/^(claim|test):\s*(.+)$/);
    if (kvMatch && current) {
      current[kvMatch[1]] = unquote(kvMatch[2]);
    }
  }
  if (current) claims.push(current);
  return claims;
}

function unquote(val) {
  const s = val.trim();
  if ((s.startsWith('"') && s.endsWith('"')) || (s.startsWith("'") && s.endsWith("'"))) {
    return s.slice(1, -1);
  }
  return s;
}

function collectMarkdownFiles(dir) {
  const results = [];
  if (!fs.existsSync(dir)) return results;
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      results.push(...collectMarkdownFiles(full));
    } else if (entry.isFile() && entry.name.endsWith('.md')) {
      results.push(full);
    }
  }
  return results;
}

function main() {
  if (!fs.existsSync(CLAIMS_PATH)) {
    console.error(`ERROR: Missing claims registry at ${CLAIMS_PATH}`);
    process.exit(1);
  }

  const raw = fs.readFileSync(CLAIMS_PATH, 'utf8');
  const claims = parseClaimsYaml(raw);

  if (claims.length === 0) {
    console.error('ERROR: docs/claims.yaml defines 0 claims.');
    process.exit(1);
  }

  let failures = 0;
  const registered = new Map();

  for (const entry of claims) {
    if (!entry.id || !entry.claim || !entry.test) {
      console.error(`ERROR: Incomplete claim entry: ${JSON.stringify(entry)}`);
      failures += 1;
      continue;
    }
    if (registered.has(entry.id)) {
      console.error(`ERROR: Duplicate claim id "${entry.id}" in docs/claims.yaml`);
      failures += 1;
    }
    registered.set(entry.id, entry);

    if (entry.test !== 'none') {
      const testPath = path.resolve(ROOT, entry.test);
      if (!fs.existsSync(testPath)) {
        console.error(`ERROR: Claim "${entry.id}" references missing test file "${entry.test}"`);
        failures += 1;
      }
    }
  }

  const docFiles = [
    path.join(ROOT, 'README.md'),
    ...collectMarkdownFiles(path.join(ROOT, 'docs')),
  ].filter((p) => fs.existsSync(p));

  const claimRefPattern = /\bCLAIM-[A-Z0-9_-]+\b/g;

  for (const docFile of docFiles) {
    const text = fs.readFileSync(docFile, 'utf8');
    const matches = text.match(claimRefPattern) || [];
    for (const ref of matches) {
      if (!registered.has(ref)) {
        console.error(
          `ERROR: ${path.relative(ROOT, docFile)} references unregistered claim id "${ref}"`,
        );
        failures += 1;
      } else if (path.basename(docFile) === 'README.md') {
        const target = registered.get(ref);
        if (target && target.test === 'none') {
          console.error(
            `ERROR: README.md cites "${ref}", whose test is "none" (untested claims are forbidden in README)`,
          );
          failures += 1;
        }
      }
    }
  }

  if (failures > 0) {
    console.error(`Claims check FAILED with ${failures} error(s).`);
    process.exit(1);
  }

  const testedCount = claims.filter((c) => c.test !== 'none').length;
  console.log(
    `Claims check PASSED: ${claims.length} registered claim(s), ${testedCount} backed by tests, ${docFiles.length} doc file(s) scanned.`,
  );
}

main();
