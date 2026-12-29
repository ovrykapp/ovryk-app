#!/usr/bin/env node
/* Contrôle anti-recopie du module WOD (lot 20). Usage :
     node outils/anti-recopie-wod.js <programme privé .txt> <catalogue privé .json>
   Les deux fichiers privés sont lus en argument, jamais copiés. Parcourt :
   - les fichiers suivis et les fichiers nouveaux non ignorés du dépôt ;
   - toutes les lignes ajoutées par tous les commits de toutes les branches locales ;
   - les messages de ces commits.
   Cherche : toute suite de 8 mots du programme (les suites faites seulement de nombres sont des schémas de
   répétitions, pas du texte, et sont ignorées), et chaque nom de WOD du catalogue privé (mot exact,
   casse comprise). N'affiche que le nombre de correspondances et l'endroit (fichier ou commit), jamais
   le texte trouvé. Dernière ligne : ANTI_RECOPIE_OK ou ANTI_RECOPIE_FAIL. */
'use strict';
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');
const RACINE = path.join(__dirname, '..');
const N = 8;

if (process.argv.length !== 4) { console.error('Usage : node outils/anti-recopie-wod.js <programme .txt> <catalogue .json>'); process.exit(2); }
const programme = fs.readFileSync(process.argv[2], 'utf8');
const catalogue = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));

function mots(t) {
  return t.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').match(/[a-z0-9]+/g) || [];
}
const ref = new Set();
const m = mots(programme);
for (let i = 0; i + N <= m.length; i++) {
  const s = m.slice(i, i + N);
  if (s.filter(function (w) { return !/^\d+$/.test(w); }).length >= 2) ref.add(s.join(' '));
}
const noms = Array.from(new Set((catalogue.wods || []).map(function (w) { return w.nom; }).filter(Boolean)));
const motifsNoms = noms.map(function (n) {
  return new RegExp('(^|[^\\p{L}\\p{N}])' + n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?=$|[^\\p{L}\\p{N}])', 'u');
});

let total = 0;
function controler(texte, ou) {
  const w = mots(texte);
  let n = 0;
  for (let i = 0; i + N <= w.length; i++) if (ref.has(w.slice(i, i + N).join(' '))) n++;
  const nomsTrouves = motifsNoms.filter(function (re) { return re.test(texte); }).length;
  if (n || nomsTrouves) { total += n + nomsTrouves; console.log('correspondance : ' + ou + ' (' + n + ' suites, ' + nomsTrouves + ' noms)'); }
}
function git(args) { return execFileSync('git', args, { cwd: RACINE, encoding: 'utf8', maxBuffer: 1 << 30 }); }

const BINAIRE = /\.(png|jpe?g|gif|ico|woff2?|ttf|pdf|zip)$/i;
const fichiers = git(['ls-files']).split('\n').concat(git(['ls-files', '--others', '--exclude-standard']).split('\n')).filter(Boolean);
fichiers.forEach(function (f) {
  if (BINAIRE.test(f)) return;
  const p = path.join(RACINE, f);
  if (!fs.existsSync(p)) return;
  controler(fs.readFileSync(p, 'utf8'), f);
});
const commits = git(['rev-list', '--branches']).split('\n').filter(Boolean);
commits.forEach(function (c) {
  controler(git(['log', '-1', '--format=%B', c]), 'message du commit ' + c.slice(0, 8));
  const diff = git(['show', '--format=', '--no-color', '--unified=0', c]);
  const ajouts = diff.split('\n').filter(function (l) { return l.startsWith('+') && !l.startsWith('+++'); }).map(function (l) { return l.slice(1); }).join('\n');
  controler(ajouts, 'ajouts du commit ' + c.slice(0, 8));
});
console.log('fichiers contrôlés : ' + fichiers.length + ', commits : ' + commits.length + ', suites de référence : ' + ref.size + ', noms : ' + noms.length);
console.log('correspondances : ' + total);
console.log(total ? 'ANTI_RECOPIE_FAIL' : 'ANTI_RECOPIE_OK');
process.exit(total ? 1 : 0);
