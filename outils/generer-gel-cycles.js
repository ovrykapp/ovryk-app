/* Écrit outils/gel-cycles.json : empreinte (sha256) de chaque cycle figé, C1 à C20 (gabarit, nom, type,
   explication) et anciens cycles ('1' à '12', 'A' à 'E', gabarit seulement). verifier-cycles.js compare
   index.html à ce fichier : modifier un de ces cycles fait échouer le contrôle (des cycles en cours les utilisent).
   Usage : node outils/generer-gel-cycles.js [fichier.html]   (par défaut index.html ; à ne relancer que
   volontairement, à partir d'un index.html dont ces cycles sont ceux à figer). */
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const charger = require('./extraire-cycles.js');
const source = process.argv[2] ? path.resolve(process.argv[2]) : null;
const donnees = charger(source);
const sha = function (v) { return crypto.createHash('sha256').update(JSON.stringify(v)).digest('hex'); };
const ids = donnees.GENERIC_CYCLE_IDS.concat(donnees.CYCLE_LETTERS, donnees.NEW_CYCLE_IDS);
const empreintes = {};
ids.forEach(function (id) {
  const nouveau = donnees.NEW_CYCLE_IDS.indexOf(id) !== -1;
  empreintes[id] = sha(nouveau
    ? { semaines: donnees.FORCE_CYCLES[id], nom: donnees.CYCLE_NAMES[id], type: donnees.CYCLE_META[id].type, explication: donnees.CYCLE_META[id].explication, montee: !!donnees.CYCLE_META[id].montee }
    : { semaines: donnees.FORCE_CYCLES[id] });
});
fs.writeFileSync(path.join(__dirname, 'gel-cycles.json'), JSON.stringify({
  _info: 'Généré par outils/generer-gel-cycles.js. Empreintes des cycles figés (C1 à C20, 1 à 12, A à E). Ne pas modifier à la main.',
  empreintes: empreintes
}, null, 2) + '\n');
console.log('outils/gel-cycles.json écrit (' + ids.length + ' cycles figés)');
