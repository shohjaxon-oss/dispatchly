import fs from 'node:fs';
import path from 'node:path';

const argIdx = process.argv.indexOf('--target');
const TARGETS =
  argIdx !== -1 && process.argv[argIdx + 1]
    ? [process.argv[argIdx + 1]]
    : ['src', 'index.html', 'package.json', 'tailwind.config.js'];

const GLOBAL_RULES = [
  { pattern: /\bnumeo\b/i, name: 'competitor brand name (numeo)' },
  { pattern: /shokhjaxon/i, name: 'personal data (name/email)' },
  { pattern: /4242\s*••••/i, name: 'prefilled test card number' },
  { pattern: /silkroadfreight/i, name: 'hard-coded sample domain' },
  { pattern: /exact\s+replica|replica\s+of\s+image/i, name: 'competitor replica comment' },
  { pattern: /\b(alert|confirm|prompt)\s*\(/, name: 'blocking browser dialog' },
];

const COMPONENT_RULES = [
  { pattern: /\bsetTimeout\s*\(/, name: 'setTimeout in component (fake delay risk)' },
];

let errorsFound = 0;

function scanFile(filePath) {
  const rel = path.relative(process.cwd(), filePath).replace(/\\/g, '/');
  const content = fs.readFileSync(filePath, 'utf8');
  const lines = content.split(/\r?\n/);
  const isComponent = rel.startsWith('src/components/');

  lines.forEach((line, idx) => {
    for (const rule of GLOBAL_RULES) {
      if (rule.pattern.test(line)) {
        console.error(`[GUARD ERROR] ${rel}:${idx + 1} - ${rule.name}: "${line.trim()}"`);
        errorsFound += 1;
      }
    }
    if (isComponent) {
      for (const rule of COMPONENT_RULES) {
        if (rule.pattern.test(line)) {
          console.error(`[GUARD ERROR] ${rel}:${idx + 1} - ${rule.name}: "${line.trim()}"`);
          errorsFound += 1;
        }
      }
    }
  });
}

function walk(targetPath) {
  if (!fs.existsSync(targetPath)) return;
  const stat = fs.statSync(targetPath);
  if (stat.isDirectory()) {
    for (const entry of fs.readdirSync(targetPath)) {
      walk(path.join(targetPath, entry));
    }
  } else if (/\.(tsx|ts|css|html|json|js)$/.test(targetPath)) {
    scanFile(targetPath);
  }
}

console.log('--- Dispatchly Truth & Brand Guard Check ---');
for (const target of TARGETS) {
  walk(path.resolve(target));
}

if (errorsFound === 0) {
  console.log('PASS: 0 guard violations found.');
  process.exit(0);
} else {
  console.error(`FAIL: Found ${errorsFound} guard violation(s).`);
  process.exit(1);
}
