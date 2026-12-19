#!/usr/bin/env node
/* Génère la clé VAPID et le secret des jetons EN MÉMOIRE, puis les range directement dans les secrets
   Cloudflare avec `wrangler secret put` (valeur transmise par l'entrée standard du processus enfant).
   La clé privée n'est jamais affichée, jamais écrite dans un fichier, jamais passée en argument de commande.
   Seule la clé publique est affichée et écrite dans cle-publique-vapid.txt (elle peut aller dans le dépôt).

   Usage : node scripts/generer-cles-vapid.mjs [--force]
   Variables d'environnement pour les tests : WRANGLER_CMD (programme à lancer à la place de npx wrangler),
   PUBLIC_KEY_FILE (chemin du fichier de clé publique). */
import { spawn } from 'node:child_process';
import { existsSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { webcrypto as crypto } from 'node:crypto';

const racine = join(dirname(fileURLToPath(import.meta.url)), '..');
const fichierPublic = process.env.PUBLIC_KEY_FILE || join(racine, 'cle-publique-vapid.txt');
const force = process.argv.includes('--force');

const b64u = (bytes) => Buffer.from(bytes).toString('base64url');

/* range une valeur dans un secret Cloudflare ; la sortie de wrangler est filtrée avant affichage */
function secretPut(nom, valeur) {
  return new Promise((resolve, reject) => {
    const cmd = process.env.WRANGLER_CMD || 'npx';
    const args = (process.env.WRANGLER_CMD ? [] : ['wrangler']).concat(['secret', 'put', nom]);
    const enfant = spawn(cmd, args, { cwd: racine, stdio: ['pipe', 'pipe', 'pipe'] });
    let sortie = '';
    enfant.stdout.on('data', (d) => { sortie += d; });
    enfant.stderr.on('data', (d) => { sortie += d; });
    enfant.on('error', (e) => reject(new Error('impossible de lancer wrangler (' + e.code + ')')));
    enfant.on('close', (code) => {
      const propre = sortie.split(valeur).join('[masqué]').trim();
      if (code === 0) resolve(propre);
      else reject(new Error('wrangler secret put ' + nom + ' a échoué (code ' + code + ')\n' + propre));
    });
    enfant.stdin.on('error', () => { /* l'enfant a pu se terminer avant la fin de l'écriture */ });
    enfant.stdin.end(valeur);
  });
}

if (existsSync(fichierPublic) && !force) {
  console.error('Une clé publique existe déjà (' + fichierPublic + ').\n' +
    'Générer une nouvelle paire invalide tous les abonnements push existants.\n' +
    'Relancez avec --force si c\'est voulu.');
  process.exit(1);
}

const paire = await crypto.subtle.generateKey({ name: 'ECDSA', namedCurve: 'P-256' }, true, ['sign', 'verify']);
const jwk = await crypto.subtle.exportKey('jwk', paire.privateKey);
const privee = JSON.stringify({ kty: jwk.kty, crv: jwk.crv, x: jwk.x, y: jwk.y, d: jwk.d });
const publique = b64u(new Uint8Array(await crypto.subtle.exportKey('raw', paire.publicKey)));
const secretJetons = b64u(crypto.getRandomValues(new Uint8Array(32)));

try {
  await secretPut('VAPID_PRIVATE_KEY', privee);
  console.log('Secret VAPID_PRIVATE_KEY enregistré dans Cloudflare.');
  await secretPut('TOKEN_SECRET', secretJetons);
  console.log('Secret TOKEN_SECRET enregistré dans Cloudflare.');
} catch (e) {
  console.error(String(e.message));
  console.error('Aucune clé publique écrite. Corrigez le problème puis relancez (avec --force si un des secrets a déjà été rangé).');
  process.exit(1);
}
writeFileSync(fichierPublic, publique + '\n');
console.log('\nClé publique VAPID (à donner à l\'app, elle n\'est pas secrète) :\n' + publique);
console.log('\nElle est aussi écrite dans ' + fichierPublic);
