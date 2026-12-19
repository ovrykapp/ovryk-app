import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, writeFileSync, readFileSync, readdirSync, existsSync, chmodSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const racine = join(dirname(fileURLToPath(import.meta.url)), '..');
const script = join(racine, 'scripts', 'generer-cles-vapid.mjs');

/* faux wrangler : consigne ses arguments et son entrée standard dans un dossier de test, jamais ailleurs */
function fauxWrangler(dossier, { echec = false, ecrit = false } = {}) {
  const f = join(dossier, 'faux-wrangler.mjs');
  writeFileSync(f, `#!/usr/bin/env node
import { appendFileSync, readFileSync } from 'node:fs';
const entree = readFileSync(0, 'utf8');
appendFileSync(${JSON.stringify(join(dossier, 'appels.jsonl'))}, JSON.stringify({ argv: process.argv.slice(2), entree }) + '\\n');
${ecrit ? "console.log('valeur recue : ' + entree);" : ''}
${echec ? 'process.exit(1);' : ''}
`);
  chmodSync(f, 0o755);
  return f;
}
function lance(dossier, wrangler, args = []) {
  return spawnSync(process.execPath, [script, ...args], {
    encoding: 'utf8',
    env: { ...process.env, WRANGLER_CMD: wrangler, PUBLIC_KEY_FILE: join(dossier, 'cle-publique.txt') }
  });
}
const appels = (d) => readFileSync(join(d, 'appels.jsonl'), 'utf8').trim().split('\n').map((l) => JSON.parse(l));

test('script de clés : la clé privée va seulement dans l\'entrée standard de wrangler', () => {
  const d = mkdtempSync(join(tmpdir(), 'ovryk-cles-'));
  const r = lance(d, fauxWrangler(d));
  assert.equal(r.status, 0, r.stderr);
  const a = appels(d);
  assert.deepEqual(a.map((x) => x.argv), [['secret', 'put', 'VAPID_PRIVATE_KEY'], ['secret', 'put', 'TOKEN_SECRET']]);
  const jwk = JSON.parse(a[0].entree);
  assert.equal(jwk.kty, 'EC');
  assert.ok(jwk.d, 'clé privée transmise sur l\'entrée standard');
  const jeton = a[1].entree;
  assert.ok(jeton.length >= 43);
  /* rien de secret dans la sortie, les erreurs, les arguments ni le fichier public */
  const pub = readFileSync(join(d, 'cle-publique.txt'), 'utf8').trim();
  for (const secret of [jwk.d, jeton, a[0].entree]) {
    assert.ok(!r.stdout.includes(secret), 'stdout');
    assert.ok(!r.stderr.includes(secret), 'stderr');
    assert.ok(!pub.includes(secret), 'fichier de clé publique');
    for (const x of a) assert.ok(!JSON.stringify(x.argv).includes(secret), 'arguments');
  }
  assert.ok(r.stdout.includes(pub), 'la clé publique est affichée');
  assert.equal(Buffer.from(pub, 'base64url').length, 65);
  assert.ok(!readdirSync(d).some((n) => /prive|private|\.key|\.pem/i.test(n)), 'aucun fichier de clé privée');
  assert.equal(Buffer.from(jwk.x, 'base64url').toString('hex'), Buffer.from(pub, 'base64url').subarray(1, 33).toString('hex'), 'la clé publique correspond');
});

test('script de clés : même si wrangler répète la valeur reçue, elle est masquée', () => {
  const d = mkdtempSync(join(tmpdir(), 'ovryk-cles-'));
  const r = lance(d, fauxWrangler(d, { ecrit: true }));
  assert.equal(r.status, 0);
  const secrets = appels(d).map((x) => x.entree);
  for (const s of secrets) { assert.ok(!r.stdout.includes(s)); assert.ok(!r.stderr.includes(s)); }
});

test('script de clés : échec de wrangler = aucune clé publique écrite, aucune fuite dans l\'erreur', () => {
  const d = mkdtempSync(join(tmpdir(), 'ovryk-cles-'));
  const r = lance(d, fauxWrangler(d, { echec: true, ecrit: true }));
  assert.notEqual(r.status, 0);
  assert.ok(!existsSync(join(d, 'cle-publique.txt')));
  const s = appels(d)[0].entree;
  assert.ok(!r.stdout.includes(s) && !r.stderr.includes(s));
});

test('script de clés : refuse d\'écraser une clé publique existante sans --force', () => {
  const d = mkdtempSync(join(tmpdir(), 'ovryk-cles-'));
  writeFileSync(join(d, 'cle-publique.txt'), 'ancienne\n');
  const w = fauxWrangler(d);
  const r = lance(d, w);
  assert.notEqual(r.status, 0);
  assert.ok(!existsSync(join(d, 'appels.jsonl')), 'wrangler n\'est pas appelé');
  assert.equal(readFileSync(join(d, 'cle-publique.txt'), 'utf8'), 'ancienne\n');
  assert.equal(lance(d, w, ['--force']).status, 0);
});

test('dépôt : aucune clé privée ni secret dans les fichiers de serveur-push', () => {
  const lister = (dir) => readdirSync(dir, { withFileTypes: true }).flatMap((e) =>
    e.name === 'node_modules' || e.name === '.wrangler' ? [] : e.isDirectory() ? lister(join(dir, e.name)) : [join(dir, e.name)]);
  for (const f of lister(racine)) {
    if (/\.(js|mjs|toml|json|md|txt)$/.test(f) && !f.includes('package-lock')) {
      const t = readFileSync(f, 'utf8');
      assert.ok(!/"d"\s*:\s*"[A-Za-z0-9_-]{40,}"/.test(t), 'clé privée JWK dans ' + f);
      assert.ok(!/-----BEGIN [A-Z ]*PRIVATE KEY-----/.test(t), 'PEM dans ' + f);
    }
  }
  assert.ok(!existsSync(join(racine, '.dev.vars')));
});
