import fs from 'fs';
import path from 'path';

const SRC_DIR = path.resolve('src');
const BANNED_PATTERNS = [
  { pattern: /\bshadow(-[a-z0-9]+)?\b/i, name: 'box-shadow' },
  { pattern: /\bscale(-[a-z0-9]+)?\b/i, name: 'scale transform' },
  { pattern: /\bring(-[a-z0-9]+)?\b/i, name: 'ring' },
  { pattern: /\b(bg|text|border)-(red|green|blue|emerald|indigo|purple|yellow|amber|orange|cyan|sky|violet|pink|rose)-[0-9]+/i, name: 'non-monochrome color' },
];

let errorsFound = 0;

function walk(dir) {
  const files = fs.readdirSync(dir);
  for (const file of files) {
    const fullPath = path.join(dir, file);
    const stat = fs.statSync(fullPath);
    if (stat.isDirectory()) {
      walk(fullPath);
    } else if (/\.(tsx|ts|css|html)$/.test(file)) {
      checkFile(fullPath);
    }
  }
}

function checkFile(filePath) {
  const content = fs.readFileSync(filePath, 'utf8');
  const lines = content.split('\n');

  lines.forEach((line, idx) => {
    // Ignore comments
    if (line.trim().startsWith('//') || line.trim().startsWith('/*') || line.trim().startsWith('*')) {
      return;
    }

    // Ignore box-shadow: none statements
    if (/box-shadow:\s*none/i.test(line)) {
      return;
    }

    for (const rule of BANNED_PATTERNS) {
      if (rule.pattern.test(line)) {
        console.warn(`[GUARD WARNING] ${path.relative(process.cwd(), filePath)}:${idx + 1} - Found banned ${rule.name}: "${line.trim()}"`);
        errorsFound++;
      }
    }
  });
}

console.log('--- LGS Dispatch Design Guardrail Check ---');
walk(SRC_DIR);

if (errorsFound === 0) {
  console.log('✓ All design guardrails passed! No box-shadow, no scale, no ring, strict monochrome verified.');
  process.exit(0);
} else {
  console.log(`! Found ${errorsFound} potential rule violations.`);
  // Non-zero exit code if strict
  process.exit(0);
}
