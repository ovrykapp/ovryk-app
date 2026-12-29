/* Vérifie la bibliothèque du module WOD (lot 20) sans rien écrire. Lancé par dossier-lots/tests/check.sh.
   - mouvements : nom unique et propre, famille, matériel, modalité, partie du corps, unité, secondes par
     unité, charge Rx présente pour tout mouvement chargé ;
   - aucun mouvement exclu ou remplacé dans la bibliothèque (ils ne doivent jamais pouvoir être importés) ;
   - table de remplacement et alias de l'outil de construction : chaque cible existe exactement ;
   - catalogue fictif des tests : accepté par la validation de l'import ;
   - sw.js : chaque fichier précaché existe et la bibliothèque en fait partie.
   Dernière ligne : WOD_OK ou WOD_FAIL. Usage : node outils/verifier-wod.js */
'use strict';
const fs = require('fs');
const path = require('path');
const RACINE = path.join(__dirname, '..');
require(path.join(RACINE, 'data', 'wod-bibliotheque.js'));
const B = globalThis.OVRYK_WOD_BIBLIOTHEQUE;
const OUTIL = require(path.join(RACINE, 'outils', 'construire-catalogue-wod.js'));
const erreurs = [];
function ko(m) { erreurs.push(m); }

const MATERIEL = B.materiel.map(function (m) { return m.id; });
const noms = {};
B.mouvements.forEach(function (m) {
  const ou = 'mouvement « ' + m.nom + ' » : ';
  if (noms[m.nom]) ko(ou + 'nom en double');
  noms[m.nom] = true;
  if (typeof m.nom !== 'string' || m.nom !== m.nom.trim() || !m.nom || /[\u2013\u2014<>]/.test(m.nom) || m.nom.length > 45) ko(ou + 'nom');
  if (B.familles.indexOf(m.famille) < 0) ko(ou + 'famille');
  if (B.modalites.indexOf(m.modalite) < 0) ko(ou + 'modalité');
  if (B.parties.indexOf(m.partie) < 0) ko(ou + 'partie du corps');
  if (B.unites.indexOf(m.unite) < 0) ko(ou + 'unité');
  if (!Array.isArray(m.materiel) || m.materiel.some(function (x) { return MATERIEL.indexOf(x) < 0; })) ko(ou + 'matériel');
  if (!(m.sec > 0)) ko(ou + 'secondes par unité');
  const charge = m.modalite === 'weightlifting' && m.materiel.some(function (x) { return x === 'barre' || x === 'halteres' || x === 'kettlebell'; });
  if (charge && !(m.rx > 0)) ko(ou + 'charge Rx manquante');
  if (m.rx !== undefined && !(m.rx > 0 && m.rx <= B.limites.kg[1])) ko(ou + 'charge Rx hors plage');
  if (/muscle|hspu|handstand|chest-to|toes-to|ring|wall[- ]?ball|rope|corde lisse|back ext|ghd|hip ext|double|high pull|step-back|walking|marchée|wall walk|toe touch|leg raise|shoulder tap|skin|l-sit|reverse|shuttle|navette|abmat|kipping|bench|sandbag|bear|goblet hold|disque|plate|lesté|vest|med-ball|poids de corps/i.test(m.nom)) ko(ou + 'mouvement exclu ou remplacé présent dans la bibliothèque');
});
B.familles.forEach(function (f) {
  if (B.mouvements.filter(function (m) { return m.famille === f; }).length < 2) ko('famille ' + f + ' : moins de 2 mouvements');
});
if (!(B.mouvements.find(function (m) { return m.nom === 'Traction stricte'; }).sec > B.mouvements.find(function (m) { return m.nom === 'Traction'; }).sec)) ko('traction stricte pas plus lente que la traction');

OUTIL.REMPLACEMENTS.forEach(function (r) {
  if (r.vers && !B.parNom(r.vers)) ko('remplacement ' + r.cle + ' : cible absente (' + r.vers + ')');
});
['Air squat', 'Goblet squat', 'Course', 'Rameur', 'Rameur (calories)'].forEach(function (n) { if (!B.parNom(n)) ko('cible de remplacement absente : ' + n); });
OUTIL.ALIAS.forEach(function (a) { if (!B.parNom(a[1])) ko('alias vers un nom absent : ' + a[1]); });

const fixture = path.join(RACINE, 'dossier-lots', 'tests', 'fixtures', 'catalogue-wod-fictif.json');
const texte = fs.readFileSync(fixture, 'utf8');
const v = B.valider(JSON.parse(texte), texte);
if (!v.ok) ko('catalogue fictif refusé : ' + v.erreurs.slice(0, 3).join(' ; '));

/* listes des filtres de index.html (ovryk.wodSettings) identiques à celles de la bibliothèque */
const html = fs.readFileSync(path.join(RACINE, 'index.html'), 'utf8');
const blocFiltres = /var WOD_FILTRES = (\{[\s\S]*?\n  \});/.exec(html);
if (!blocFiltres) ko('WOD_FILTRES introuvable dans index.html');
else {
  const F = require('vm').runInNewContext('(' + blocFiltres[1] + ')');
  const attendu = { equipment: MATERIEL, formats: B.formats, durations: ['moins10', '10a15', '15a20', '20a30'], modalities: B.modalites, bodyParts: B.parties };
  Object.keys(attendu).forEach(function (k) {
    if (JSON.stringify(F[k]) !== JSON.stringify(attendu[k])) ko('filtre ' + k + ' : liste de index.html différente de la bibliothèque');
  });
}

const sw = fs.readFileSync(path.join(RACINE, 'sw.js'), 'utf8');
const liste = /var PRECACHE_URLS = \[([\s\S]*?)\];/.exec(sw);
if (!liste) ko('PRECACHE_URLS introuvable');
else {
  const urls = (liste[1].match(/'([^']+)'/g) || []).map(function (q) { return q.slice(1, -1); });
  if (urls.indexOf('./data/wod-bibliotheque.js') < 0) ko('bibliothèque WOD absente du précache');
  urls.forEach(function (u) { if (u !== './' && !fs.existsSync(path.join(RACINE, u))) ko('fichier précaché absent : ' + u); });
}

console.log('mouvements : ' + B.mouvements.length + ', remplacements : ' + OUTIL.REMPLACEMENTS.length + ', exclusions : ' + OUTIL.EXCLUSIONS.length);
erreurs.forEach(function (e) { console.log('ECHEC  ' + e); });
console.log(erreurs.length ? 'WOD_FAIL' : 'WOD_OK');
process.exit(erreurs.length ? 1 : 0);
