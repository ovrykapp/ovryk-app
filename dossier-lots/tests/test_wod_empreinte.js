#!/usr/bin/env node
/* LOT-24 (retrait du chrono), R-1 : l'empreinte et le cap écrits dans chaque résultat WOD (ovryk.wodResults)
   ne changent pas d'un octet. empreinte(w) et capSecondes(w) ont quitté data/wod-chrono.js (v240-stable) pour
   data/wod-bibliotheque.js. Trois preuves :
   1. valeurs de référence figées ici, calculées une fois avec data/wod-chrono.js de v240-stable ;
   2. comparaison directe avec le code de v240-stable (git show, chargé dans un contexte à part) : empreinte,
      cap, estimation et tranche de durée, sur les WODs fictifs ci-dessous et sur le catalogue fictif ;
   3. avec --catalogue <catalogue privé .json> : la même comparaison sur chaque WOD de ce catalogue, lu en
      argument, jamais copié ; seuls des comptes sont affichés.
   Plus : la formule du time cap des cartes (wodTemps, index.html) est inchangée et donne le même cap.
   Usage : node dossier-lots/tests/test_wod_empreinte.js [--bibliotheque <fichier>] [--catalogue <fichier>]
   Dernières lignes : « 0 échec(s) sur N contrôles » et EMPREINTE_OK, sinon EMPREINTE_FAIL et code 1. */
'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const { execFileSync } = require('child_process');
const RACINE = path.join(__dirname, '..', '..');
const REF_TAG = 'v240-stable';
function arg(nom) { const i = process.argv.indexOf(nom); return i > 0 ? process.argv[i + 1] : null; }

let n = 0, ko = 0;
function check(ok, quoi) { n++; if (!ok) { ko++; console.log('ECHEC : ' + quoi); } }
function fin() {
  console.log(ko + ' échec(s) sur ' + n + ' contrôles');
  console.log(ko ? 'EMPREINTE_FAIL' : 'EMPREINTE_OK');
  process.exit(ko ? 1 : 0);
}

/* bibliothèque actuelle (ou copie mutée) */
require(path.resolve(arg('--bibliotheque') || path.join(RACINE, 'data', 'wod-bibliotheque.js')));
const B = globalThis.OVRYK_WOD_BIBLIOTHEQUE;
check(B && typeof B.empreinte === 'function' && typeof B.capSecondes === 'function', 'empreinte et capSecondes exposées par la bibliothèque');
if (!B || typeof B.empreinte !== 'function' || typeof B.capSecondes !== 'function') fin();

/* code de référence : v240-stable, dans un contexte séparé */
function gitShow(f) {
  return execFileSync('git', ['show', REF_TAG + ':' + f], { cwd: RACINE, encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] });
}
let REF = null;
try {
  const ctx = vm.createContext({});
  vm.runInContext(gitShow('data/wod-bibliotheque.js'), ctx);
  vm.runInContext(gitShow('data/wod-chrono.js'), ctx);
  REF = { B: vm.runInContext('OVRYK_WOD_BIBLIOTHEQUE', ctx), C: vm.runInContext('OVRYK_WOD_CHRONO', ctx) };
} catch (e) { REF = null; }
/* LOT-25, L-1 (remarque R3 de l'audit du LOT-24) : sans le tag local, message clair au lieu d'un échec obscur */
if (!REF) console.log('ECHEC : tag ' + REF_TAG + ' absent de ce dépôt local (lancer : git fetch --tags). Ne jamais supprimer ce tag : il sert de référence à ce test.');
check(REF && REF.C && typeof REF.C.empreinte === 'function', 'code de ' + REF_TAG + ' chargé (git show)');

/* ---------- WODs fictifs (inventés pour le test) ---------- */
const mv = (m, q, u, extra) => Object.assign({ mouvement: m, quantite: q, unite: u || 'reps' }, extra || {});
let num = 0;
const wod = (o) => Object.assign({ id: 'w' + String(++num).padStart(4, '0'), categorie: 'wod' }, o);
const W = [
  wod({ format: 'for_time', type: 'simple', creneaux: [mv('Burpee', 30), mv('Air squat', 40)] }),
  wod({ format: 'for_time', type: 'rounds', rounds: 4, repos: 60, creneaux: [mv('Pompe', 10), mv('Sit-up', 15)] }),
  wod({ format: 'for_time', type: 'rounds', rounds: 5, repos: 60, cap: 300, creneaux: [mv('Burpee', 20)] }),
  wod({ format: 'for_time', type: 'echelle', echelle: [21, 15, 9], repos: 60, creneaux: [mv('Thruster', 'echelle', 'reps', { kg: 42.5 }), mv('Traction', 'echelle')] }),
  wod({ format: 'for_time', type: 'horloge', horloge: 600, creneaux: [mv('Rameur', 1000, 'm'), mv('Burpee', 30)] }),
  wod({ format: 'for_time', type: 'rounds', rounds: 2, creneaux: [mv('Air squat', 20), { repos: 30 }, mv('Pompe', 10)] }),
  wod({ format: 'amrap', type: 'amrap', minutes: 12, creneaux: [mv('Burpee', 5), mv('Air squat', 10)] }),
  wod({ format: 'amrap', type: 'amrap', minutes: 4, rounds: 3, repos: 60, creneaux: [mv('Box jump', 8), mv('Sit-up', 12)] }),
  wod({ format: 'amrap', type: 'horloge_max', horloge: 480, creneaux: [mv('Rameur (calories)', 'max', 'cal')] }),
  wod({ format: 'emom', type: 'stations', minutes: 12, creneaux: [mv('Burpee', 10, 'reps', { station: 0 }), mv('V-up', 12, 'reps', { station: 1 }), mv('Air squat', 15, 'reps', { station: 2 })] }),
  wod({ format: 'emom', type: 'stations', minutes: 10, rounds: 2, creneaux: [mv('Burpee', 8, 'reps', { station: 0 }), { repos: 60, station: 1 }] }),
  wod({ format: 'every_x', type: 'intervalles', intervalle: 180, rounds: 5, repos: 30, creneaux: [mv('Rameur', 250, 'm'), mv('Burpee', 10)] }),
  wod({ format: 'every_x', type: 'fenetres', rounds: 3, creneaux: [mv('Jumping jack', 40, 's'), mv('Pompe', 'max', 'reps'), { repos: 20 }] }),
  /* nom accentué et apostrophe typographique, catégorie nommée */
  wod({ categorie: 'nomme', nom: 'L’Éléphant à Noël', format: 'for_time', type: 'rounds', rounds: 3, creneaux: [mv('Deadlift', 12, 'reps', { kg: 60.5 }), mv('Burpee', 9)] }),
  /* même structure, clés dans un autre ordre : l'empreinte dépend de l'ordre (JSON.stringify) */
  { creneaux: [mv('Burpee', 30), mv('Air squat', 40)], type: 'simple', format: 'for_time', categorie: 'wod', id: 'w0001' },
  /* caractères hors du plan de base (paires de substitution) et guillemets à échapper */
  wod({ nom: 'Test \u{1F4AA} "x" \\ y', format: 'for_time', type: 'simple', cap: 900, creneaux: [mv('Burpee', 100)] }),
  /* objets limites : empreinte définie pour toute valeur sérialisable */
  { id: 'vide' },
  {}
];
/* valeurs figées, calculées avec data/wod-chrono.js de v240-stable (ne jamais les recalculer avec le code actuel) */
const ATTENDU_EMPREINTE = ['5680593c', '5d6e56f6', 'bcf3bb0e', 'b3fe9e68', '5145a484', '65d3713b', '4d545610', '634cf1f8', '35d75e44', '10e340ec', '6058416b', 'dbf57953', '3f1e2a4c', '1283355c', '215997d4', 'c8fcad34', '6898264a', '5465b825'];
const ATTENDU_CAP = { w0001: 300, w0002: 900, w0003: 300, w0004: 600, w0005: 600, w0006: 300, w0014: 600, w0015: 900 };

if (process.argv.indexOf('--calculer-reference') > 0) {
  /* aide ponctuelle : affiche les valeurs de v240-stable à figer ci-dessus */
  console.log(JSON.stringify(W.map(function (w) { return REF.C.empreinte(w); })));
  const caps = {};
  W.forEach(function (w) { if (w.format === 'for_time' && w.id && !caps[w.id]) caps[w.id] = REF.C.capSecondes(w); });
  console.log(JSON.stringify(caps));
  process.exit(0);
}

/* 1. valeurs figées */
check(ATTENDU_EMPREINTE.length === W.length, 'une empreinte figée par WOD fictif');
W.forEach(function (w, i) {
  const e = B.empreinte(w);
  check(e === ATTENDU_EMPREINTE[i], 'empreinte figée du WOD fictif ' + i + ' (obtenu ' + e + ', attendu ' + ATTENDU_EMPREINTE[i] + ')');
  check(/^[0-9a-f]{8}$/.test(e), 'empreinte au format du résultat (8 chiffres hexadécimaux), WOD fictif ' + i);
});
const vusCap = {};
W.forEach(function (w) {
  if (w.format !== 'for_time' || !w.id || vusCap[w.id]) return;
  vusCap[w.id] = true;
  check(B.capSecondes(w) === ATTENDU_CAP[w.id], 'cap figé de ' + w.id + ' (obtenu ' + B.capSecondes(w) + ', attendu ' + ATTENDU_CAP[w.id] + ')');
});
check(Object.keys(vusCap).length === Object.keys(ATTENDU_CAP).length, 'un cap figé par for time fictif');

/* LOT-25, L-1 (mineur M2 de l'audit du LOT-24) : règles d'estimation du correctif v232 en valeur absolue (reprises de
   test_wod_chrono_moteur.js, retiré en v242) : un créneau de repos d'EMOM devient un repos entre les rounds, jamais
   après le dernier ; le repos du WOD prime ; every X fenêtres, repos après le dernier round retiré */
const R232 = [
  ['EMOM 4 rounds, créneau de repos de 60 s : 15 min', wod({ format: 'emom', type: 'stations_max', minutes: 12, rounds: 4, creneaux: [mv('Jumping jack', 60, 's', { station: 0 }), mv('Mountain climber', 60, 's', { station: 1 }), mv('Corde à sauter', 60, 's', { station: 2 }), { repos: 60 }] }), 12 * 60 + 3 * 60],
  ['EMOM d’un seul round, créneau de repos jamais fait : 6 min', wod({ format: 'emom', type: 'stations', minutes: 6, creneaux: [mv('Burpee', 8, 'reps', { station: 0 }), mv('Sit-up', 12, 'reps', { station: 1 }), { repos: 90 }] }), 360],
  ['EMOM, repos du WOD prioritaire sur le créneau de repos : 4:30', wod({ format: 'emom', type: 'stations_max', minutes: 4, rounds: 2, repos: 30, creneaux: [mv('Burpee', 60, 's', { station: 0 }), mv('Sit-up', 60, 's', { station: 1 }), { repos: 120 }] }), 4 * 60 + 30],
  ['fenêtres 3 rounds finissant par un repos : 5:15', wod({ format: 'every_x', type: 'fenetres', rounds: 3, creneaux: [mv('Burpee', 15, 's'), { repos: 45 }, mv('Air squat', 15, 's'), { repos: 45 }] }), 3 * 120 - 45],
  ['fenêtres d’un seul round, repos finaux retirés : 5:00', wod({ format: 'every_x', type: 'fenetres', creneaux: [mv('Course', 120, 's'), { repos: 60 }, mv('Rameur', 120, 's'), { repos: 30 }, { repos: 30 }] }), 300],
  ['fenêtres sans repos final : 16 min', wod({ format: 'every_x', type: 'fenetres', rounds: 2, repos: 120, creneaux: [mv('Course', 180, 's'), { repos: 60 }, mv('Rameur', 180, 's')] }), 960]
];
check(B.valider({ version: 1, wods: R232.map(function (x) { return x[1]; }) }).ok, 'règles v232 : WODs fictifs valides');
R232.forEach(function (x) {
  const e = B.estimer(x[1]);
  check(e === x[2], 'règle v232 : ' + x[0] + ' (obtenu ' + e + ' s, attendu ' + x[2] + ' s)');
});

/* 2. et 3. comparaison directe avec v240-stable */
function comparer(liste, etiquette) {
  if (!REF) return;
  let empOk = 0, capOk = 0, capN = 0, estOk = 0, estN = 0, trOk = 0, carteOk = 0;
  liste.forEach(function (w) {
    if (B.empreinte(w) === REF.C.empreinte(w)) empOk++;
    let structure = true;
    try { REF.B.estimer(w); } catch (e) { structure = false; }
    if (!structure) return;
    estN++;
    if (B.estimer(w) === REF.B.estimer(w)) estOk++;
    if (B.tranche(w) === REF.B.tranche(w)) trOk++;
    if (w.format === 'for_time') {
      capN++;
      const c = B.capSecondes(w);
      if (c === REF.C.capSecondes(w)) capOk++;
      /* formule des cartes (wodTemps), recopiée de index.html et contrôlée plus bas */
      const e = B.estimer(w);
      if ((w.horloge || w.cap || Math.max(300, Math.ceil(e * 1.25 / 300) * 300)) === c) carteOk++;
    }
  });
  check(empOk === liste.length, etiquette + ' : empreinte identique à ' + REF_TAG + ' (' + empOk + ' / ' + liste.length + ')');
  check(capOk === capN, etiquette + ' : cap identique à ' + REF_TAG + ' (' + capOk + ' / ' + capN + ')');
  check(carteOk === capN, etiquette + ' : time cap des cartes égal au cap stocké (' + carteOk + ' / ' + capN + ')');
  check(estOk === estN, etiquette + ' : estimation identique à ' + REF_TAG + ' (' + estOk + ' / ' + estN + ')');
  check(trOk === estN, etiquette + ' : tranche de durée identique à ' + REF_TAG + ' (' + trOk + ' / ' + estN + ')');
  console.log(etiquette + ' : ' + liste.length + ' WODs, empreinte ' + empOk + ' / ' + liste.length + ', cap ' + capOk + ' / ' + capN +
    ', estimation ' + estOk + ' / ' + estN + ', tranche ' + trOk + ' / ' + estN);
}
comparer(W, 'WODs fictifs');
const fictif = JSON.parse(fs.readFileSync(path.join(__dirname, 'fixtures', 'catalogue-wod-fictif.json'), 'utf8'));
check(B.valider(fictif).ok, 'catalogue fictif valide');
comparer(fictif.wods, 'catalogue fictif');
const prive = arg('--catalogue');
if (prive) {
  const cat = JSON.parse(fs.readFileSync(prive, 'utf8'));
  check(B.valider(cat).ok, 'catalogue en argument valide');
  comparer(cat.wods, 'catalogue en argument');
}

/* la formule du time cap des cartes est restée celle recopiée ci-dessus */
const html = fs.readFileSync(path.join(RACINE, 'index.html'), 'utf8');
check(html.split('var cap = w.horloge || w.cap || Math.max(300, Math.ceil(e * 1.25 / 300) * 300);').length === 2,
  'formule du time cap de wodTemps inchangée dans index.html');
fin();
