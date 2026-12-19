/* Écrit docs/CYCLES-KILOS.md : les cycles C21 à C50 en kilos pour les 1RM d'un export (par défaut
   backups/ovryk-export-2026-12-03.json). Un 1RM absent reste en pourcentages ; un 1RM incohérent avec
   un autre mouvement est signalé par (!) : ses charges ne sont pas fiables.
   Usage : node outils/generer-kilos-cycles.js [export.json] */
const fs = require('fs');
const path = require('path');
const { FORCE_CYCLES, FAMILY_CYCLE_IDS, CYCLE_FAMILIES, CYCLE_META, CYCLE_NAMES, computeWeightFromPercent } = require('./extraire-cycles.js')();
const fichier = process.argv[2] || path.join(__dirname, '..', 'backups', 'ovryk-export-2026-12-03.json');
const donnees = JSON.parse(fs.readFileSync(fichier, 'utf8')).data;
const rm = {}; donnees.exercises.forEach(function (e) { rm[e.id] = e.oneRepMax || null; });
const noms = {}; donnees.exercises.forEach(function (e) { noms[e.id] = e.name; });
/* constats du 03/12 : 1RM en contradiction avec un autre mouvement */
const DOUTE = {
  'ex-push-press': 'Push Press 35 sous Strict Press 55',
  'ex-strict-press': 'Strict Press 55 au dessus de Push Press 35 et des jetés (45)',
  'ex-clean-pull': 'Clean Pull 45 sous Power Clean 75',
  'ex-power-clean': 'Power Clean 75 au dessus de Clean Pull 45 et de Squat Clean 70',
  'ex-squat-clean': 'Squat Clean 70 sous Power Clean 75',
  'ex-power-snatch': 'Power Snatch 45 au dessus de Squat Snatch 41',
  'ex-squat-snatch': 'Squat Snatch 41 sous Power Snatch 45 (valeur atypique)',
  'ex-push-jerk': 'Push Jerk 45 sous Strict Press 55 et sous Power Clean & Jerk 55',
  'ex-split-jerk': 'Split Jerk 45 sous Strict Press 55 et sous Power Clean & Jerk 55',
  'ex-power-clean-jerk': 'Power Clean & Jerk 55 au dessus des jetés (45)'
};
function fr(x) { return String(x).replace('.', ','); }
function resume(sets, rmv) {
  const g = [];
  sets.forEach(function (s) {
    const v = rmv ? computeWeightFromPercent(rmv, s.percent) : s.percent;
    const d = g[g.length - 1];
    if (d && d.reps === s.reps && d.v === v) d.n++; else g.push({ reps: s.reps, v: v, n: 1 });
  });
  return g.map(function (x) { return (x.n > 1 ? x.n + 'x' : '') + x.reps + ' à ' + fr(x.v) + (rmv ? ' kg' : ' %'); }).join(', ');
}
let md = '# Cycles C21 à C50 en kilos\n\nFichier généré par outils/generer-kilos-cycles.js à partir de ' + path.basename(fichier) + ' : ne pas modifier à la main.\n' +
  'Charges arrondies à 2,5 kg (grille de base, sans Disques du jour). Un 1RM absent reste en pourcentages. **(!)** : 1RM en contradiction avec un autre mouvement, charges à ne pas lire comme fiables.\n' +
  'La semaine 7 (test 1RM séparé) est la même pour tous les cycles : 5 à 40 %, 3 à 60 %, 1 à 75, 85, 92, 97 et 100 %.\n\n## 1RM utilisés\n\n| Mouvement | 1RM | Remarque |\n|---|---|---|\n';
CYCLE_FAMILIES.forEach(function (f) {
  f.ids.forEach(function (id) {
    md += '| ' + noms[id] + ' | ' + (rm[id] ? rm[id] + ' kg' : 'absent, en %') + ' | ' + (DOUTE[id] ? '(!) ' + DOUTE[id] : '') + ' |\n';
  });
});
FAMILY_CYCLE_IDS.forEach(function (cid) {
  const fam = CYCLE_FAMILIES.filter(function (f) { return f.key === CYCLE_META[cid].familles[0]; })[0];
  md += '\n## Cycle ' + cid.slice(1) + ' (' + cid + ') : ' + CYCLE_NAMES[cid] + ' (famille ' + fam.label + ')\n\n';
  md += '| Semaine | Phase | ' + fam.ids.map(function (id) { return noms[id] + (rm[id] ? ' ' + rm[id] + ' kg' : ' (en %)') + (DOUTE[id] ? ' (!)' : ''); }).join(' | ') + ' |\n';
  md += '|---|---|' + fam.ids.map(function () { return '---'; }).join('|') + '|\n';
  FORCE_CYCLES[cid].slice(0, 6).forEach(function (w) {
    md += '| S' + w.week + ' | ' + w.phase + ' | ' + fam.ids.map(function (id) { return resume(w.sets, rm[id]); }).join(' | ') + ' |\n';
  });
});
fs.writeFileSync(path.join(__dirname, '..', 'docs', 'CYCLES-KILOS.md'), md);
console.log('docs/CYCLES-KILOS.md écrit');
