import fs from 'node:fs';
import path from 'node:path';

const pkg = JSON.parse(fs.readFileSync('package.json', 'utf8'));
const declaredFrontend = new Set([
  ...Object.keys(pkg.dependencies || {}),
  ...Object.keys(pkg.devDependencies || {}),
]);

const pyprojectText = fs.readFileSync('backend/pyproject.toml', 'utf8').toLowerCase();

const PY_IMPORT_TO_PKG = {
  fastapi: 'fastapi',
  uvicorn: 'uvicorn',
  pydantic: 'pydantic',
  pydantic_settings: 'pydantic-settings',
  sqlalchemy: 'sqlalchemy',
  asyncpg: 'asyncpg',
  alembic: 'alembic',
  redis: 'redis',
  arq: 'arq',
  jose: 'python-jose',
  jwt: 'pyjwt',
  passlib: 'passlib',
  pyotp: 'pyotp',
  httpx: 'httpx',
  structlog: 'structlog',
  opentelemetry: 'opentelemetry-api',
  prometheus_client: 'prometheus-client',
  orjson: 'orjson',
  slugify: 'python-slugify',
  email_validator: 'email-validator',
  tenacity: 'tenacity',
  bleach: 'bleach',
  minio: 'minio',
  pypdf: 'pypdf',
  cryptography: 'cryptography',
  urllib3: 'minio',
  starlette: 'fastapi',
};

const PY_STDLIB = new Set([
  '__future__', 'abc', 'asyncio', 'base64', 'collections', 'contextlib', 'csv',
  'dataclasses', 'datetime', 'decimal', 'email', 'enum', 'functools', 'hashlib',
  'hmac', 'io', 'ipaddress', 'json', 'logging', 'math', 'mimetypes', 'os',
  'pathlib', 're', 'secrets', 'shutil', 'smtplib', 'socket', 'statistics', 'subprocess', 'sys', 'tempfile', 'time', 'typing', 'urllib',
  'uuid', 'zipfile', 'zoneinfo',
]);

function walk(dir, extRegex, results = []) {
  if (!fs.existsSync(dir)) return results;
  for (const entry of fs.readdirSync(dir)) {
    const full = path.join(dir, entry);
    const stat = fs.statSync(full);
    if (stat.isDirectory()) walk(full, extRegex, results);
    else if (extRegex.test(full)) results.push(full);
  }
  return results;
}

const errors = [];

// 1. Check frontend imports in src/
for (const file of walk('src', /\.(ts|tsx)$/)) {
  const content = fs.readFileSync(file, 'utf8');
  const importRe = /^\s*import\s+(?:type\s+)?(?:[\s\S]*?\s+from\s+)?['"]([^'"]+)['"]/gm;
  let m;
  while ((m = importRe.exec(content)) !== null) {
    const spec = m[1];
    if (spec.startsWith('.') || spec.startsWith('/')) continue;
    const pkgName = spec.startsWith('@')
      ? spec.split('/').slice(0, 2).join('/')
      : spec.split('/')[0];
    if (!declaredFrontend.has(pkgName)) {
      errors.push(`[Frontend] Undeclared import '${pkgName}' in ${file}`);
    }
  }
}

// 2. Check backend imports in backend/app/
for (const file of walk('backend/app', /\.py$/)) {
  const content = fs.readFileSync(file, 'utf8');
  const importRe = /^(?:from|import)\s+([a-zA-Z0-9_]+)/gm;
  let m;
  while ((m = importRe.exec(content)) !== null) {
    const mod = m[1];
    if (mod === 'app' || PY_STDLIB.has(mod)) continue;
    const mappedPkg = PY_IMPORT_TO_PKG[mod] || mod.toLowerCase().replace(/_/g, '-');
    if (!pyprojectText.includes(`"${mappedPkg}`)) {
      errors.push(`[Backend] Undeclared import '${mod}' (expected '${mappedPkg}') in ${file}`);
    }
  }
}

if (errors.length > 0) {
  for (const err of [...new Set(errors)]) console.error(err);
  process.exit(1);
}

console.log('PASS: All frontend and backend runtime imports are declared.');
