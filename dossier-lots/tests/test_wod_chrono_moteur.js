#!/usr/bin/env node
/* Lot 22, B-1 : moteur du chrono WOD (data/wod-chrono.js), sur des WODs fictifs inventés pour le test.
   Usage : node dossier-lots/tests/test_wod_chrono_moteur.js [--moteur <fichier>] [--bibliotheque <fichier>] [--catalogue <catalogue privé .json>]
   --moteur, --bibliotheque : autre copie du moteur ou de la bibliothèque (tests de mutation). --catalogue : contrôle de cohérence sur un catalogue
   lu en argument (jamais copié) ; n'affiche que des comptes. Dernières lignes : « 0 échec(s) sur N contrôles »
   et CHRONO_OK, sinon CHRONO_FAIL et code 1. Horloge : toujours un nombre passé aux fonctions (aucun Date.now). */
'use strict';
const fs = require('fs');
const path = require('path');
const RACINE = path.join(__dirname, '..', '..');
function arg(nom) { const i = process.argv.indexOf(nom); return i > 0 ? process.argv[i + 1] : null; }
require(path.resolve(arg('--bibliotheque') || path.join(RACINE, 'data', 'wod-bibliotheque.js')));
require(path.resolve(arg('--moteur') || path.join(RACINE, 'data', 'wod-chrono.js')));
const B = globalThis.OVRYK_WOD_BIBLIOTHEQUE, C = globalThis.OVRYK_WOD_CHRONO;

let n = 0, ko = 0;
function check(ok, quoi) { n++; if (!ok) { ko++; console.log('ECHEC : ' + quoi); } }
function egal(a, b, quoi) { check(JSON.stringify(a) === JSON.stringify(b), quoi + ' (obtenu ' + JSON.stringify(a) + ', attendu ' + JSON.stringify(b) + ')'); }

/* ---------- WODs fictifs (mouvements de la bibliothèque, structures du catalogue) ---------- */
const mv = (m, q, u, extra) => Object.assign({ mouvement: m, quantite: q, unite: u || 'reps' }, extra || {});
let num = 0;
const wod = (o) => Object.assign({ id: 'w' + String(++num).padStart(4, '0'), categorie: 'wod' }, o);
const W = {
  simple: wod({ format: 'for_time', type: 'simple', creneaux: [mv('Burpee', 30), mv('Air squat', 40)] }),
  roundsRepos: wod({ format: 'for_time', type: 'rounds', rounds: 4, repos: 60, creneaux: [mv('Pompe', 10), mv('Sit-up', 15)] }),
  rounds: wod({ format: 'for_time', type: 'rounds', rounds: 3, creneaux: [mv('Box jump', 10), mv('Traction', 5)] }),
  capCourt: wod({ format: 'for_time', type: 'rounds', rounds: 5, repos: 60, cap: 300, creneaux: [mv('Burpee', 20)] }),
  echelle: wod({ format: 'for_time', type: 'echelle', echelle: [21, 15, 9], repos: 60, creneaux: [mv('Thruster', 'echelle', 'reps', { kg: 43 }), mv('Traction', 'echelle')] }),
  horloge: wod({ format: 'for_time', type: 'horloge', horloge: 600, creneaux: [mv('Rameur', 1000, 'm'), mv('Burpee', 30)] }),
  horlogeSans: wod({ format: 'for_time', type: 'horloge', creneaux: [mv('Burpee', 30)] }),
  reposInterne: wod({ format: 'for_time', type: 'rounds', rounds: 2, creneaux: [mv('Air squat', 20), { repos: 30 }, mv('Pompe', 10)] }),
  amrap: wod({ format: 'amrap', type: 'amrap', minutes: 12, creneaux: [mv('Burpee', 5), mv('Air squat', 10)] }),
  amrapSeries: wod({ format: 'amrap', type: 'amrap', minutes: 4, rounds: 3, repos: 60, creneaux: [mv('Box jump', 8), mv('Sit-up', 12)] }),
  amrapRepos1: wod({ format: 'amrap', type: 'amrap', minutes: 10, repos: 60, creneaux: [mv('Burpee', 10)] }),
  max: wod({ format: 'amrap', type: 'horloge_max', horloge: 480, creneaux: [mv('Rameur (calories)', 'max', 'cal')] }),
  emom: wod({ format: 'emom', type: 'stations', minutes: 12, creneaux: [mv('Burpee', 10, 'reps', { station: 0 }), mv('V-up', 12, 'reps', { station: 1 }), mv('Air squat', 15, 'reps', { station: 2 })] }),
  emomRepos: wod({ format: 'emom', type: 'stations_max', minutes: 18, rounds: 6, repos: 60, creneaux: [mv('Jumping jack', 60, 's', { station: 0 }), mv('Mountain climber', 60, 's', { station: 1 }), mv('Corde à sauter', 60, 's', { station: 2 })] }),
  emom10: wod({ format: 'emom', type: 'stations', minutes: 10, creneaux: [mv('Burpee', 8, 'reps', { station: 0 }), mv('Sit-up', 12, 'reps', { station: 1 }), mv('Pompe', 10, 'reps', { station: 2 })] }),
  emomPartage: wod({ format: 'emom', type: 'stations', minutes: 6, creneaux: [mv('Burpee', 5, 'reps', { station: 0 }), mv('Air squat', 10, 'reps', { station: 0 }), mv('Sit-up', 12, 'reps', { station: 1 })] }),
  emomBancal: wod({ format: 'emom', type: 'stations_max', minutes: 10, rounds: 3, repos: 60, creneaux: [mv('Burpee', 60, 's', { station: 0 }), mv('Sit-up', 60, 's', { station: 1 })] }),
  intervalles: wod({ format: 'every_x', type: 'intervalles', intervalle: 120, rounds: 6, repos: 60, creneaux: [mv('Rameur', 300, 'm'), mv('Pompe', 10)] }),
  fenetres: wod({ format: 'every_x', type: 'fenetres', rounds: 2, repos: 120, creneaux: [mv('Course', 180, 's'), { repos: 60 }, mv('Rameur', 180, 's')] }),
  /* correctif v232 */
  emomCreneauRepos: wod({ format: 'emom', type: 'stations_max', minutes: 12, rounds: 4, creneaux: [mv('Jumping jack', 60, 's', { station: 0 }), mv('Mountain climber', 60, 's', { station: 1 }), mv('Corde à sauter', 60, 's', { station: 2 }), { repos: 60 }] }),
  emomCreneauRepos1: wod({ format: 'emom', type: 'stations', minutes: 6, creneaux: [mv('Burpee', 8, 'reps', { station: 0 }), mv('Sit-up', 12, 'reps', { station: 1 }), { repos: 90 }] }),
  emomDeuxRepos: wod({ format: 'emom', type: 'stations_max', minutes: 4, rounds: 2, repos: 30, creneaux: [mv('Burpee', 60, 's', { station: 0 }), mv('Sit-up', 60, 's', { station: 1 }), { repos: 120 }] }),
  fenetresReposFinal: wod({ format: 'every_x', type: 'fenetres', rounds: 3, creneaux: [mv('Burpee', 15, 's'), { repos: 45 }, mv('Air squat', 15, 's'), { repos: 45 }] }),
  fenetresReposFinal1: wod({ format: 'every_x', type: 'fenetres', creneaux: [mv('Course', 120, 's'), { repos: 60 }, mv('Rameur', 120, 's'), { repos: 30 }, { repos: 30 }] }),
  fenetresOuvertes: wod({ format: 'every_x', type: 'fenetres', creneaux: [mv('Burpee', 10), mv('Air squat', 20), mv('Planche', 60, 's'), mv('Sit-up', 'max')] })
};
/* les WODs fictifs (sauf horlogeSans, emomBancal : formes que la validation accepte mais que le moteur refuse) sont des catalogues valides */
const valides = Object.keys(W).filter(k => k !== 'horlogeSans' && k !== 'emomBancal').map(k => W[k]);
const v = B.valider({ version: 1, wods: valides });
check(v.ok, 'fixtures du test : catalogue valide (' + (v.erreurs || []).slice(0, 2).join(' ; ') + ')');

const P = {}; Object.keys(W).forEach(k => { P[k] = C.construirePhases(W[k]); });
const forme = (p) => p.phases.map(x => (x.type === 'repos' ? 'R' : 'T') + (x.duree === null ? '' : x.duree));
const somme = (p) => p.phases.reduce((s, x) => s + (x.duree || 0), 0);

/* ---------- suites de phases ---------- */
egal(forme(P.simple), ['T'], 'for time simple : une phase ouverte');
check(P.simple.ouvert && P.simple.limite === C.capSecondes(W.simple) && P.simple.pause, 'for time simple : cap de la carte, pause permise');
egal(forme(P.roundsRepos), ['T', 'R60', 'T', 'R60', 'T', 'R60', 'T'], 'for time 4 rounds, repos 60 s : repos entre les rounds, jamais après le dernier');
egal(forme(P.rounds), ['T', 'T', 'T'], 'for time 3 rounds sans repos');
egal(forme(P.echelle), ['T', 'T', 'T'], 'échelle 21-15-9 : trois rounds, repos écrit ignoré (comme l’estimation)');
egal(P.echelle.phases.map(x => x.echelon), [21, 15, 9], 'échelle : quantité de chaque round');
egal(forme(P.horloge), ['T'], 'for time sur horloge : une phase ouverte');
check(P.horloge.limite === 600, 'for time sur horloge : limite = horloge');
check(P.horlogeSans === null, 'horloge absente : structure refusée (Start refusé, jamais NaN)');
egal(forme(P.reposInterne), ['T', 'R30', 'T', 'T', 'R30', 'T'], 'créneau de repos dans un round : repos à sa place');
egal(P.reposInterne.phases.map(x => x.round), [1, 1, 1, 2, 2, 2], 'créneau de repos : rounds des phases');
egal(forme(P.amrap), ['T720'], 'AMRAP 12 min');
egal(forme(P.amrapSeries), ['T240', 'R60', 'T240', 'R60', 'T240'], 'AMRAP 3 séries de 4 min, repos 60 s entre les séries');
egal(forme(P.amrapRepos1), ['T600'], 'AMRAP d’une seule série : repos écrit ignoré');
egal(forme(P.max), ['T480'], 'maximum sur horloge de 8 min');
egal(forme(P.emom), Array(12).fill('T60'), 'EMOM 12 min : 12 minutes');
egal(P.emom.phases.map(x => W.emom.creneaux[x.creneaux[0]].station), [0, 1, 2, 0, 1, 2, 0, 1, 2, 0, 1, 2], 'EMOM : station de chaque minute');
egal(forme(P.emomRepos), [].concat(...Array(6).fill(0).map((_, i) => i < 5 ? ['T60', 'T60', 'T60', 'R60'] : ['T60', 'T60', 'T60'])),
  'EMOM 6 rounds de 3 stations, repos 1 min entre les rounds');
check(somme(P.emomRepos) === 23 * 60, 'EMOM 6 x 3 avec repos : 18 min de travail, 23 min au total');
egal(P.emom10.phases.map(x => W.emom10.creneaux[x.creneaux[0]].station), [0, 1, 2, 0, 1, 2, 0, 1, 2, 0], 'EMOM 10 min, 3 stations : la 10e minute reprend la première station');
egal(P.emomPartage.phases.map(x => x.creneaux), [[0, 1], [2], [0, 1], [2], [0, 1], [2]], 'EMOM : deux mouvements de la même station affichés ensemble');
check(P.emomBancal === null, 'EMOM dont les minutes ne se divisent pas par les rounds : refusé');
egal(forme(P.intervalles), Array(6).fill('T120'), 'every 2:00 x 6 : repos écrit ignoré (décision de Ruben)');
egal(forme(P.fenetres), ['T180', 'R60', 'T180', 'R120', 'T180', 'R60', 'T180'], 'fenêtres : créneaux au temps, repos interne, repos entre les rounds');
egal(forme(P.fenetresOuvertes), ['T', 'T60', 'T60'], 'fenêtres : répétitions regroupées en une phase ouverte, maximum compté 60 s');
check(P.fenetresOuvertes.ouvert && !P.fenetresOuvertes.pause, 'fenêtres ouvertes : limite fixe, pas de pause');
/* correctif v232, règle 1 : un créneau de repos d'EMOM devient un repos entre les rounds, jamais après le dernier */
egal(forme(P.emomCreneauRepos), [].concat(...Array(4).fill(0).map((_, i) => i < 3 ? ['T60', 'T60', 'T60', 'R60'] : ['T60', 'T60', 'T60'])),
  'EMOM 4 rounds de 3 stations et créneau de repos de 60 s : repos entre les rounds, jamais après le dernier');
check(B.estimer(W.emomCreneauRepos) === 12 * 60 + 3 * 60, 'EMOM, créneau de repos : estimation 15 min (' + B.estimer(W.emomCreneauRepos) + ' s)');
egal(forme(P.emomCreneauRepos1), Array(6).fill('T60'), 'EMOM d’un seul round : créneau de repos jamais fait (après le dernier)');
check(B.estimer(W.emomCreneauRepos1) === 360, 'EMOM d’un seul round, créneau de repos : estimation inchangée (6 min)');
egal(forme(P.emomDeuxRepos), ['T60', 'T60', 'R30', 'T60', 'T60'], 'EMOM avec repos du WOD et créneau de repos : le repos du WOD prime');
check(B.estimer(W.emomDeuxRepos) === 4 * 60 + 30, 'EMOM, repos du WOD prioritaire : estimation 4:30');
/* règle 2 : every X fenêtres, repos final du dernier round retiré */
egal(forme(P.fenetresReposFinal), ['T15', 'R45', 'T15', 'R45', 'T15', 'R45', 'T15', 'R45', 'T15', 'R45', 'T15'], 'fenêtres 3 rounds finissant par un repos : pas de repos après le dernier round');
check(B.estimer(W.fenetresReposFinal) === 3 * 120 - 45, 'fenêtres, repos final retiré : estimation 5:15 (' + B.estimer(W.fenetresReposFinal) + ' s)');
egal(forme(P.fenetresReposFinal1), ['T120', 'R60', 'T120'], 'fenêtres d’un seul round : tous les repos qui suivent le dernier créneau de travail sont retirés');
check(B.estimer(W.fenetresReposFinal1) === 300, 'fenêtres d’un seul round : estimation 5:00 (' + B.estimer(W.fenetresReposFinal1) + ' s)');
check(P.fenetres.phases.length === 7 && B.estimer(W.fenetres) === 960, 'fenêtres sans repos final : inchangées');
['emomCreneauRepos', 'emomDeuxRepos', 'fenetresReposFinal', 'fenetresReposFinal1'].forEach(k => {
  check(P[k].phases[P[k].phases.length - 1].type === 'travail', k + ' : le plan finit par du travail');
});
['amrap', 'amrapSeries', 'max', 'emom', 'emomRepos', 'intervalles', 'fenetres', 'emomCreneauRepos', 'emomCreneauRepos1', 'emomDeuxRepos', 'fenetresReposFinal', 'fenetresReposFinal1'].forEach(k => {
  check(Math.abs(somme(P[k]) - B.estimer(W[k])) < 1e-6 && P[k].limite === somme(P[k]), k + ' : durée totale égale à l’estimation de la bibliothèque');
});
check(['amrap', 'emom', 'intervalles', 'max'].every(k => !P[k].pause), 'pause seulement pour un for time');

/* ---------- position (horloge simulée) ---------- */
const T0 = 1.8e12, S = 1000, PR = C.prepa * S;
const run = (w, evts) => ({ v: 1, wodId: w.id, empreinte: C.empreinte(w), debut: T0, evts: (evts || []).map(e => [T0 + e[0], e[1]]) });
let p = C.position(P.amrap, run(W.amrap), T0 + 5 * S);
check(p.etat === 'prepa' && p.restePhase === 5 * S, 'préparation de 10 s : 5 s restantes à 5 s');
p = C.position(P.amrap, run(W.amrap), T0 + PR + 60 * S);
check(p.etat === 'cours' && p.restePhase === 660 * S && p.ecoule === 60 * S, 'AMRAP : 11 min restantes après 1 min');
p = C.position(P.amrap, run(W.amrap), T0 + PR + 900 * S);
check(p.etat === 'fin' && p.ecoule === 720 * S, 'AMRAP : fin à 12 min, temps figé');

const rr = run(W.roundsRepos, [[PR + 100 * S, 'n']]);
p = C.position(P.roundsRepos, rr, T0 + PR + 130 * S);
check(p.phase && p.phase.type === 'repos' && p.restePhase === 30 * S && p.rounds === 1, 'for time : repos de 60 s lancé par Round terminé, 1 round fait');
p = C.position(P.roundsRepos, rr, T0 + PR + 170 * S);
check(p.phase.type === 'travail' && p.phase.round === 2 && p.restePhase === null, 'for time : round 2 ouvert après le repos');
check(p.ecoule === 170 * S, 'for time : le repos compte dans le temps total');
const fini = run(W.roundsRepos, [[PR + 100 * S, 'n'], [PR + 260 * S, 'n'], [PR + 420 * S, 'n'], [PR + 580 * S, 'n']]);
p = C.position(P.roundsRepos, fini, T0 + PR + 900 * S);
check(p.etat === 'fin' && p.ecoule === 580 * S && p.rounds === 4, 'for time : dernier round terminé, temps figé à 9:40');
const tropTot = run(W.roundsRepos, [[PR + 100 * S, 'n'], [PR + 120 * S, 'n']]);
p = C.position(P.roundsRepos, tropTot, T0 + PR + 125 * S);
check(p.phase.type === 'repos' && p.rounds === 1, 'un appui pendant un repos fixe est sans effet');

p = C.position(P.simple, run(W.simple), T0 + PR + 10000 * S);
check(p.etat === 'cap' && p.ecoule === P.simple.limite * S, 'for time sans appui : arrêt au cap, temps figé au cap');
const cc = run(W.capCourt, [[PR + 100 * S, 'n'], [PR + 220 * S, 'n']]);
p = C.position(P.capCourt, cc, T0 + PR + 299 * S);
check(p.etat === 'cours' && p.reste === 1 * S, 'cap de 5 min : 1 s restante à 4:59, repos compris');
p = C.position(P.capCourt, cc, T0 + PR + 320 * S);
check(p.etat === 'cap' && p.ecoule === 300 * S && p.rounds === 2, 'cap de 5 min atteint : 2 rounds, temps figé à 5:00');

const ft = run(W.simple, [[PR + 200 * S, 'f']]);
p = C.position(P.simple, ft, T0 + PR + 500 * S);
check(p.etat === 'fin' && p.ecoule === 200 * S, 'Terminer fige le temps');
const ftu = run(W.simple, [[PR + 200 * S, 'f'], [PR + 210 * S, '-']]);
p = C.position(P.simple, ftu, T0 + PR + 250 * S);
check(p.etat === 'cours' && p.ecoule === 250 * S, 'annuler Terminer : le chrono reprend sans perdre de temps');
const nu = run(W.rounds, [[PR + 50 * S, 'n'], [PR + 52 * S, '-']]);
p = C.position(P.rounds, nu, T0 + PR + 60 * S);
check(p.rounds === 0 && p.phase.round === 1, 'annuler le dernier appui : le round 1 est de nouveau en cours');
const nu2 = run(W.rounds, [[PR + 50 * S, 'n'], [PR + 90 * S, 'n'], [PR + 95 * S, '-']]);
p = C.position(P.rounds, nu2, T0 + PR + 100 * S);
check(p.rounds === 1 && p.phase.round === 2, 'annuler n’efface que le dernier appui');
const fin3 = run(W.rounds, [[PR + 50 * S, 'n'], [PR + 90 * S, 'n'], [PR + 130 * S, 'n'], [PR + 140 * S, '-']]);
p = C.position(P.rounds, fin3, T0 + PR + 150 * S);
check(p.etat === 'cours' && p.phase.round === 3, 'annuler le dernier round : le chrono reprend');
egal(C.effectifs([[1, 'p'], [2, 'n'], [3, '-'], [4, '-']]).map(e => e[1]), ['p'], 'annuler ne touche jamais une pause');

const pa = run(W.simple, [[PR + 60 * S, 'p'], [PR + 90 * S, 'u']]);
p = C.position(P.simple, pa, T0 + PR + 120 * S);
check(p.ecoule === 90 * S, 'pause de 30 s : temps de travail sans la pause');
p = C.position(P.simple, run(W.simple, [[PR + 60 * S, 'p']]), T0 + PR + 120 * S);
check(p.etat === 'pause' && p.ecoule === 60 * S, 'en pause : temps arrêté');
p = C.position(P.amrap, run(W.amrap, [[PR + 60 * S, 'p']]), T0 + PR + 120 * S);
check(p.etat === 'cours' && p.ecoule === 120 * S, 'AMRAP : la pause est ignorée (l’horloge continue)');

const am = run(W.amrapSeries, [[PR + 30 * S, 'r'], [PR + 60 * S, 'r'], [PR + 90 * S, 'r'], [PR + 250 * S, 'r'], [PR + 320 * S, 'r'], [PR + 400 * S, 'r'], [PR + 401 * S, '-']]);
p = C.position(P.amrapSeries, am, T0 + PR + 500 * S);
egal(p.comptes, { 1: 3, 2: 1 }, 'AMRAP en séries : rounds comptés par série, appui pendant le repos ignoré, annulation');
p = C.position(P.emom, run(W.emom), T0 + PR + 4 * 60 * S + 10 * S);
check(p.phase.minute === 5 && p.restePhase === 50 * S, 'EMOM : minute 5, 50 s restantes');

/* ---------- bips ---------- */
const nb = (plan, r, t1) => C.bipsEntre(plan, r, T0, T0 + (t1 || 1e9)).length;
const types = (plan, r) => C.bipsEntre(plan, r, T0, T0 + 1e9).map(b => b.type);
check(nb(P.amrap, run(W.amrap)) === 8, 'AMRAP : 8 bips (3-2-1 de départ, départ, 3-2-1 de fin, fin), ' + nb(P.amrap, run(W.amrap)));
check(nb(P.emom, run(W.emom)) === 3 + 12 + 36 + 1, 'EMOM 12 min : 52 bips (' + nb(P.emom, run(W.emom)) + ')');
const bE = C.bipsEntre(P.emom, run(W.emom), T0, T0 + 1e9);
check(bE.filter(b => b.type === 'phase').map(b => (b.t - T0 - PR) / 60000).join() === '0,1,2,3,4,5,6,7,8,9,10,11', 'EMOM : un bip de changement au début de chaque minute');
check(bE.filter(b => b.type === 'court').slice(0, 3).map(b => b.t - T0).join() === '7000,8000,9000', 'préparation : bips à 3, 2 et 1 s');
check(nb(P.emomRepos, run(W.emomRepos)) === 3 + 23 + 23 * 3 + 1, 'EMOM avec repos : bips du repos compris (' + nb(P.emomRepos, run(W.emomRepos)) + ')');
check(nb(P.simple, run(W.simple)) === 8, 'for time sans appui : 3-2-1, départ, 3-2-1 du cap, fin du cap (' + nb(P.simple, run(W.simple)) + ')');
egal(types(P.simple, ft), ['court', 'court', 'court', 'phase'], 'Terminer : aucun bip après l’appui');
const fiBips = C.bipsEntre(P.roundsRepos, fini, T0, T0 + 1e9);
check(fiBips[fiBips.length - 1].type === 'fin' && fiBips[fiBips.length - 1].t === T0 + PR + 580 * S, 'for time : bip de fin au dernier Round terminé');
check(fiBips.filter(b => b.type === 'court').length === 3 + 9, 'for time avec repos : 3-2-1 de chaque repos (' + fiBips.filter(b => b.type === 'court').length + ')');
const pr = run(W.reposInterne, [[PR + 40 * S, 'p'], [PR + 70 * S, 'u'], [PR + 80 * S, 'n']]);
const bp = C.bipsEntre(P.reposInterne, pr, T0, T0 + 1e9).filter(b => b.type === 'phase').map(b => (b.t - T0 - PR) / S);
egal(bp.slice(0, 3), [0, 80, 110], 'pause : les bips du repos suivant sont décalés de la pause');
const coupe = [0, 30, 300, 701, 1e6].map(x => T0 + x * S);
let tot = 0; for (let i = 0; i < coupe.length - 1; i++) tot += C.bipsEntre(P.amrap, run(W.amrap), coupe[i], coupe[i + 1]).length;
check(tot === nb(P.amrap, run(W.amrap)), 'bips par fenêtres successives : aucun doublon, aucun oubli');
const chaque = new Set(bE.map(b => b.t));
check(chaque.size === bE.length, 'un seul bip par instant');

/* ---------- repère visuel ---------- */
let ind = C.indicateurs(P.amrap, run(W.amrap), T0 + 8 * S);
check(ind.derniers && !ind.nouvelle, 'repère : 3 dernières secondes de la préparation');
ind = C.indicateurs(P.amrap, run(W.amrap), T0 + PR + 500);
check(ind.nouvelle && !ind.derniers, 'repère : nouvelle phase pendant 1 s');
ind = C.indicateurs(P.amrap, run(W.amrap), T0 + PR + 300 * S);
check(!ind.nouvelle && !ind.derniers, 'repère : rien au milieu d’une phase');
ind = C.indicateurs(P.emom, run(W.emom), T0 + PR + 58 * S);
check(ind.derniers, 'repère : 3 dernières secondes d’une minute d’EMOM');
ind = C.indicateurs(P.simple, run(W.simple), T0 + PR + (P.simple.limite - 2) * S);
check(ind.derniers, 'repère : 3 dernières secondes avant le cap d’un for time');
ind = C.indicateurs(P.amrap, run(W.amrap), T0 + PR + 800 * S);
check(!ind.nouvelle && !ind.derniers, 'repère : éteint une fois le WOD fini');

/* ---------- reprise ---------- */
const r0 = run(W.amrap, [[PR + 30 * S, 'r']]);
check(C.repriseValide(r0, W.amrap, T0 + 60 * S) !== null, 'reprise : chrono valide relu');
check(C.repriseValide(Object.assign({}, r0, { empreinte: '00000000' }), W.amrap, T0 + 60 * S) === null, 'reprise : empreinte différente (catalogue réimporté) refusée');
check(C.repriseValide(r0, Object.assign({}, W.amrap, { minutes: 13 }), T0 + 60 * S) === null, 'reprise : même identifiant, autre WOD : refusée');
check(C.repriseValide(r0, W.emom, T0 + 60 * S) === null, 'reprise : autre identifiant refusé');
const limiteMs = (C.prepa + P.amrap.limite + C.margePerime) * S;
check(C.repriseValide(r0, W.amrap, T0 + limiteMs - S) !== null, 'reprise : encore valide juste avant cap + 10 min');
check(C.repriseValide(r0, W.amrap, T0 + limiteMs + S) === null, 'reprise : périmée après cap + 10 min');
check(C.repriseValide(Object.assign({}, r0, { evts: [[T0 + 5, 'x']] }), W.amrap, T0 + 60 * S) === null, 'reprise : code inconnu refusé');
check(C.repriseValide(Object.assign({}, r0, { evts: [[T0 + 50, 'n'], [T0 + 10, 'n']] }), W.amrap, T0 + 60 * S) === null, 'reprise : événements dans le désordre refusés');
check(C.repriseValide(Object.assign({}, r0, { debut: T0 + 3600 * S }), W.amrap, T0) === null, 'reprise : départ dans le futur refusé');
check(C.repriseValide(Object.assign({}, r0, { evts: Array(C.evtsMax + 1).fill([T0 + 1, 'r']) }), W.amrap, T0 + 60 * S) === null, 'reprise : journal trop long refusé');
check(C.repriseValide('{"v":1}', W.amrap, T0) === null && C.repriseValide(null, W.amrap, T0) === null, 'reprise : valeur abîmée refusée sans exception');
check(C.repriseValide(Object.assign({}, run(W.horlogeSans)), W.horlogeSans, T0) === null, 'reprise : structure non prise en charge refusée');

/* ---------- précache et chargement ---------- */
const sw = fs.readFileSync(path.join(RACINE, 'sw.js'), 'utf8');
check(sw.indexOf("'./data/wod-chrono.js'") > 0, 'sw.js : data/wod-chrono.js précaché');
const html = fs.readFileSync(path.join(RACINE, 'index.html'), 'utf8');
const iB = html.indexOf('<script src="data/wod-bibliotheque.js"></script>'), iC = html.indexOf('<script src="data/wod-chrono.js"></script>');
check(iB > 0 && iC > iB, 'index.html : moteur chargé après la bibliothèque');
check(!/Date\.now|setInterval|setTimeout|localStorage|navigator/.test(fs.readFileSync(path.resolve(arg('--moteur') || path.join(RACINE, 'data', 'wod-chrono.js')), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '')),
  'moteur pur : aucune horloge, aucun minuteur, aucun stockage');

/* ---------- catalogue privé (facultatif, comptes seulement) ---------- */
const cat = arg('--catalogue');
if (cat) {
  const c = JSON.parse(fs.readFileSync(cat, 'utf8'));
  let sans = 0, ecart = 0, fixes = 0;
  c.wods.forEach(w => {
    const pl = C.construirePhases(w);
    if (!pl) { sans++; return; }
    if (!pl.ouvert) { fixes++; if (Math.abs(somme(pl) - B.estimer(w)) > 1e-6) ecart++; }
  });
  console.log('catalogue : ' + c.wods.length + ' WODs, sans plan ' + sans + ', plans fixes ' + fixes + ', durée différente de l’estimation ' + ecart);
  check(sans === 0, 'catalogue privé : chaque WOD a une suite de phases');
  check(ecart === 0, 'catalogue privé : durée des plans fixes égale à l’estimation');
}

console.log(ko + ' échec(s) sur ' + n + ' contrôles');
console.log(ko ? 'CHRONO_FAIL' : 'CHRONO_OK');
process.exit(ko ? 1 : 0);
