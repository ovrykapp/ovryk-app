#!/usr/bin/env node
/* LOT-25, L-3 (v244) : signature(w) de data/wod-bibliotheque.js, écrite dans les nouveaux résultats WOD (champ sig).
   Une signature déjà enregistrée ne doit jamais changer. Contrôles :
   S1 valeurs de référence figées ici (catalogue fictif et un WOD écrit à la main), calculées une fois en v244 ;
   S2 définition refaite à part : FNV-1a 32 bits de JSON.stringify du WOD sans id, nom ni catégorie, clés triées ;
   S3 indépendante de l'ordre des clés, à tous les niveaux ;
   S4 indépendante de l'identifiant, du nom et de la catégorie (réimport qui renumérote : signatures identiques,
      empreintes différentes) ;
   S5 tout changement de structure change la signature (quantité, charge, minutes, ordre des créneaux, échelle...) ;
   S6 valeurs hostiles : jamais d'exception, null ou 8 caractères hexadécimaux, jamais autre chose ;
   S7 empreinte inchangée (valeurs figées, mêmes qu'en v243) ;
   S8 avec --catalogue <catalogue privé .json> : chaque WOD a une signature, stable quand les clés sont mélangées ;
      seuls des comptes sont affichés.
   Usage : node dossier-lots/tests/test_wod_signature.js [--bibliotheque <fichier>] [--catalogue <fichier>]
   Dernières lignes : « 0 échec(s) sur N contrôles » et SIGNATURE_OK, sinon SIGNATURE_FAIL et code 1. */
'use strict';
const fs = require('fs');
const path = require('path');
const RACINE = path.join(__dirname, '..', '..');
function arg(nom) { const i = process.argv.indexOf(nom); return i > 0 ? process.argv[i + 1] : null; }

let n = 0, ko = 0;
function check(ok, quoi) { n++; if (!ok) { ko++; console.log('ECHEC : ' + quoi); } }
function fin() {
  console.log(ko + ' échec(s) sur ' + n + ' contrôles');
  console.log(ko ? 'SIGNATURE_FAIL' : 'SIGNATURE_OK');
  process.exit(ko ? 1 : 0);
}

require(path.resolve(arg('--bibliotheque') || path.join(RACINE, 'data', 'wod-bibliotheque.js')));
const B = globalThis.OVRYK_WOD_BIBLIOTHEQUE;
check(B && typeof B.signature === 'function' && typeof B.empreinte === 'function', 'signature et empreinte exposées par la bibliothèque');
if (!B || typeof B.signature !== 'function') fin();
const sig = (w) => { try { return B.signature(w); } catch (e) { return 'EXCEPTION ' + e.message; } };
const HEX = /^[0-9a-f]{8}$/;

const FIX = JSON.parse(fs.readFileSync(path.join(RACINE, 'dossier-lots', 'tests', 'fixtures', 'catalogue-wod-fictif.json'), 'utf8'));
const MAIN = { id: 'w0001', categorie: 'girl', format: 'for_time', type: 'rounds', rounds: 3, creneaux: [{ mouvement: 'Burpee', quantite: 10, unite: 'reps' }] };

/* S1 valeurs figées (signature) et S7 (empreinte), par identifiant du catalogue fictif */
const FIGEES = {
  w0001: ['3df201f6', 'd017ff58'], w0002: ['53aca69c', '37ebc04e'], w0003: ['daec4d96', 'a8972186'], w0004: ['4eeacdd9', '4d6e6738'],
  w0005: ['c2de3a65', 'aa1be695'], w0006: ['2c811a66', '8b541f1d'], w0007: ['dc093737', '768579e1'], w0008: ['e5d2b3fc', 'e51c26d7'],
  w0009: ['9759aaa2', '12f8c0a4'], w0010: ['e089ea6a', 'd0002efc'], w0011: ['12bc832e', '9d181aff'], w0012: ['9c9b0b05', 'ef90d84d'],
  w0013: ['04c854a1', '51570378'], w0014: ['2df45a6a', 'd4470fae'], w0015: ['20b2e518', '3bf3cbd8']
};
check(FIX.wods.length === 15 && Object.keys(FIGEES).length === 15, 'catalogue fictif : 15 WODs');
FIX.wods.forEach((w) => {
  const f = FIGEES[w.id] || [];
  check(sig(w) === f[0], 'S1 signature figée de ' + w.id + ' (' + sig(w) + ' au lieu de ' + f[0] + ')');
  check(B.empreinte(w) === f[1], 'S7 empreinte inchangée de ' + w.id);
});
check(sig(MAIN) === '48bbedcd', 'S1 signature figée du WOD écrit à la main (' + sig(MAIN) + ')');

/* S2 définition refaite à part */
function fnv(s) {
  let h = 0x811c9dc5;
  for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = (h + ((h << 1) + (h << 4) + (h << 7) + (h << 8) + (h << 24))) >>> 0; }
  return ('0000000' + h.toString(16)).slice(-8);
}
function trie(v) {
  if (Array.isArray(v)) return v.map(trie);
  if (v && typeof v === 'object') { const o = {}; Object.keys(v).sort().forEach((k) => { o[k] = trie(v[k]); }); return o; }
  return v;
}
function reference(w) { const c = Object.assign({}, w); delete c.id; delete c.nom; delete c.categorie; return fnv(JSON.stringify(trie(c))); }
check(FIX.wods.concat([MAIN]).every((w) => sig(w) === reference(w)), 'S2 définition refaite à part : FNV-1a du WOD sans id, nom ni catégorie, clés triées (16 WODs)');

/* S3 ordre des clés */
function inverse(v) {
  if (Array.isArray(v)) return v.map(inverse);
  if (v && typeof v === 'object') { const o = {}; Object.keys(v).reverse().forEach((k) => { o[k] = inverse(v[k]); }); return o; }
  return v;
}
check(FIX.wods.every((w) => JSON.stringify(inverse(w)) !== JSON.stringify(w) && sig(inverse(w)) === sig(w)), 'S3 clés dans l’ordre inverse à tous les niveaux : même signature (15 WODs)');
check(FIX.wods.every((w) => sig(JSON.parse(JSON.stringify(w))) === sig(w)), 'S3 copie relue depuis le texte : même signature');

/* S4 identifiant, nom, catégorie */
const renum = FIX.wods.map((w, i) => Object.assign({}, w, { id: 'w' + String(9000 + i) }));
check(renum.every((w, i) => sig(w) === sig(FIX.wods[i]) && B.empreinte(w) !== B.empreinte(FIX.wods[i])),
  'S4 réimport qui renumérote les identifiants : signatures identiques, empreintes différentes (15 WODs)');
const nomme = FIX.wods.find((w) => w.nom);
check(!!nomme && sig(Object.assign({}, nomme, { nom: 'Autre nom' })) === sig(nomme) && sig(Object.assign({}, nomme, { categorie: 'competition' })) === sig(nomme)
  && sig((() => { const c = Object.assign({}, nomme); delete c.nom; return c; })()) === sig(nomme), 'S4 nom changé, retiré, ou catégorie changée : même signature');

/* S5 changements de structure */
const base = JSON.parse(JSON.stringify(MAIN));
base.creneaux.push({ mouvement: 'Thruster', quantite: 15, unite: 'reps', kg: 42.5 });
const variantes = [
  ['quantité', (w) => { w.creneaux[0].quantite = 11; }], ['charge', (w) => { w.creneaux[1].kg = 43; }], ['charge retirée', (w) => { delete w.creneaux[1].kg; }],
  ['rounds', (w) => { w.rounds = 4; }], ['minutes ajoutées', (w) => { w.minutes = 12; }], ['format', (w) => { w.format = 'amrap'; }], ['type', (w) => { w.type = 'simple'; }],
  ['unité', (w) => { w.creneaux[0].unite = 's'; }], ['mouvement', (w) => { w.creneaux[0].mouvement = 'Air squat'; }],
  ['ordre des créneaux', (w) => { w.creneaux.reverse(); }], ['station', (w) => { w.creneaux[0].station = 1; }], ['repos ajouté', (w) => { w.creneaux.push({ repos: 60 }); }],
  ['cap', (w) => { w.cap = 600; }], ['échelle', (w) => { w.echelle = [21, 15, 9]; }]
];
const s0 = sig(base), vues = { [s0]: true };
variantes.forEach(([nom, f]) => {
  const w = JSON.parse(JSON.stringify(base)); f(w); const s = sig(w);
  check(HEX.test(s) && !vues[s], 'S5 ' + nom + ' : signature différente');
  vues[s] = true;
});
const e1 = Object.assign({}, base, { echelle: [21, 15, 9] }), e2 = Object.assign({}, base, { echelle: [9, 15, 21] });
check(sig(e1) !== sig(e2), 'S5 ordre de l’échelle : signature différente');

/* S6 valeurs hostiles */
const cycle = { format: 'for_time' }; cycle.moi = cycle;
let profond = { x: 1 }; for (let i = 0; i < 30; i++) profond = { a: profond };
const getter = { format: 'for_time' }; Object.defineProperty(getter, 'creneaux', { enumerable: true, get() { throw new Error('piège'); } });
const proxy = new Proxy({}, { ownKeys() { throw new Error('piège'); } });
const proto = JSON.parse('{"__proto__": {"x": 1}, "format": "for_time"}');
const nuls = [['null', null], ['undefined', undefined], ['nombre', 5], ['texte', 'w0001'], ['vrai', true], ['liste vide', []], ['liste', [MAIN]],
  ['fonction', function () {}], ['objet cyclique', cycle], ['30 niveaux', profond], ['getter qui lève', getter], ['proxy qui lève', proxy]];
nuls.forEach(([nom, v]) => { const s = sig(v); check(s === null, 'S6 ' + nom + ' : null, sans exception (' + s + ')'); });
const bizarres = [['objet vide', {}], ['__proto__ en clé propre', proto], ['NaN et Infinity', { a: NaN, b: Infinity }], ['undefined dans une liste', { a: [undefined, 1] }],
  ['fonction en valeur', { a: function () {}, b: 1 }], ['texte avec guillemets et accents', { a: '"é\\\u2028' }], ['nombre énorme', { a: 1e308 }]];
bizarres.forEach(([nom, v]) => { const s = sig(v); check(typeof s === 'string' && HEX.test(s), 'S6 ' + nom + ' : 8 caractères hexadécimaux (' + s + ')'); });
check(sig(proto) !== sig({ format: 'for_time' }), 'S6 __proto__ en clé propre : compté comme une clé ordinaire');
check(sig({ a: function () {}, b: 1 }) === sig({ b: 1 }) && sig({ a: [undefined, 1] }) === sig({ a: [null, 1] }), 'S6 fonctions et undefined lus comme JSON.stringify');

/* S8 catalogue privé, comptes seulement */
const cat = arg('--catalogue');
if (cat) {
  let obj = null;
  try { obj = JSON.parse(fs.readFileSync(cat, 'utf8')); } catch (e) { obj = null; }
  check(obj && Array.isArray(obj.wods) && obj.wods.length > 0, 'S8 catalogue privé lisible');
  if (obj && Array.isArray(obj.wods)) {
    const ss = obj.wods.map(sig);
    const distinctes = new Set(ss).size, emp = new Set(obj.wods.map((w) => B.empreinte(w))).size;
    check(ss.every((s) => HEX.test(s)), 'S8 chaque WOD du catalogue privé a une signature');
    check(obj.wods.every((w, i) => sig(inverse(w)) === ss[i] && sig(Object.assign({}, w, { id: 'w9999' })) === ss[i]), 'S8 stable quand les clés sont inversées ou l’identifiant changé');
    check(obj.wods.every((w, i) => reference(w) === ss[i]), 'S8 définition refaite à part, sur chaque WOD');
    console.log('catalogue privé : ' + obj.wods.length + ' WODs, ' + distinctes + ' signatures distinctes, ' + emp + ' empreintes distinctes');
  }
}
fin();
