/* Vérifie les 37 cycles : les 17 anciens (12 génériques et A à E, lot 07),
   et les 20 cycles C1 à C20 du tirage (v161). Pour tous : une seule semaine
   de test, test en dernière semaine, durée de 6 à 8 semaines, pourcentages
   entre 1 et 100, reps positives. Pour C1 à C20 en plus : 6 semaines
   (S6 allégée, test séparé en semaine 7) ou 8 semaines (S4 allégée, S8
   test), une seule semaine allégée, aucun pourcentage au dessus de 90 ni
   série au dessus de 3 reps hors test, type et explication présents,
   aucun tiret long ou moyen, charges calculables depuis un 1RM.
   v162, pour les 11 cycles à montée de charge (RAMP_CYCLE_IDS, C19 retiré en v163), sur plusieurs
   1RM : la dernière série garde le % du gabarit, les kg ne baissent jamais
   d'une série à la suivante, plancher 20 kg, échauffement et test
   inchangés, une échelle garde une seule charge. Les 8 autres cycles et les
   anciens restent exactement leur gabarit.
   v201, v211 : les 30 cycles par famille C21 à C50 (FAMILY_CYCLE_IDS) : 7 semaines, S6 seule allégée et sous
   65 %, S7 test séparé standard, % max strictement croissant de S1 à S5, structure différente d'une semaine
   à l'autre (S1 à S5 deux à deux), pas de montée automatique, familles valides, chaque famille couverte, et
   gel de C1 à C20 et des anciens cycles (outils/gel-cycles.json). */
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');
const { INTERVAL_WEEKS, describeIntervalWeek, FORCE_CYCLES, GENERIC_CYCLE_IDS, CYCLE_LETTERS, NEW_CYCLE_IDS, FAMILY_CYCLE_IDS, CYCLE_FAMILIES, CYCLE_META, CYCLE_NAMES, RAMP_CYCLE_IDS, getCycleWeekAt, computeWeightFromPercent, shiftCycleSessionSets } = require('./extraire-cycles.js')();
const ANCIENS = GENERIC_CYCLE_IDS.concat(CYCLE_LETTERS);
const TYPES = ['Volume', 'Technique', 'Mixte', 'Intensité'];
let erreurs = 0;

function verifierBase(id, semaines, problemes) {
  if (semaines.length < 6 || semaines.length > 8) problemes.push('durée ' + semaines.length + ' semaines');
  const tests = semaines.filter(function (w) { return w.isTestWeek; });
  if (tests.length !== 1) problemes.push(tests.length + ' semaines de test');
  if (!semaines[semaines.length - 1].isTestWeek) problemes.push('la dernière semaine n\'est pas le test');
  semaines.forEach(function (w, i) {
    if (w.week !== i + 1) problemes.push('numéro de semaine incohérent en position ' + (i + 1));
    if (!w.sets.length) problemes.push('semaine ' + w.week + ' sans série');
    /* lot 13 : drapeau deload posé si et seulement si la phase commence par "Allégée" */
    if (/^Allégée/.test(w.phase) !== !!w.deload) problemes.push('semaine ' + w.week + ' : drapeau deload incohérent avec la phase');
    if (w.deload && w.isTestWeek) problemes.push('semaine ' + w.week + ' : allégée et test à la fois');
    w.sets.forEach(function (s) {
      if (!(s.reps > 0)) problemes.push('semaine ' + w.week + ' : reps invalides');
      if (!(s.percent > 0 && s.percent <= 100)) problemes.push('semaine ' + w.week + ' : pourcentage invalide ' + s.percent);
    });
  });
}

function verifierNouveau(id, semaines, problemes) {
  const meta = CYCLE_META[id];
  if (!meta || TYPES.indexOf(meta.type) === -1) problemes.push('type absent ou inconnu');
  if (!meta || !meta.explication) problemes.push('explication absente');
  const textes = [CYCLE_NAMES[id], meta && meta.explication].concat(semaines.map(function (w) { return w.phase; }));
  if (textes.some(function (t) { return /[–—]/.test(t || ''); })) problemes.push('tiret long ou moyen dans un texte');
  const deloads = semaines.filter(function (w) { return w.deload; }).map(function (w) { return w.week; });
  if (semaines.length === 7) {
    if (deloads.join() !== '6') problemes.push('6 semaines : S6 doit être la seule allégée (' + deloads.join() + ')');
    if (semaines[6].phase !== 'Test 1RM séparé') problemes.push('6 semaines : test séparé attendu en semaine 7');
  } else if (semaines.length === 8) {
    if (deloads.join() !== '4') problemes.push('8 semaines : S4 doit être la seule allégée (' + deloads.join() + ')');
  } else {
    problemes.push('durée inattendue ' + semaines.length);
  }
  semaines.forEach(function (w) {
    if (w.isTestWeek) return;
    w.sets.forEach(function (s) {
      if (s.percent > 90) problemes.push('semaine ' + w.week + ' : ' + s.percent + ' % au dessus de 90');
      if (s.reps > 3) problemes.push('semaine ' + w.week + ' : ' + s.reps + ' reps au dessus de 3');
    });
  });
  /* charges calculées sur un 1RM de 100 kg, arrondies au 0,5 kg : toutes positives */
  semaines.forEach(function (w) {
    w.sets.forEach(function (s) {
      const kg = Math.round(100 * s.percent / 100 * 2) / 2;
      if (!(kg > 0)) problemes.push('semaine ' + w.week + ' : charge non calculable');
    });
  });
}

/* v201 : cycles par famille C21 à C36, v211 : C21 à C50 */
const FAMILLES_ATTENDUES = { squat: ['C21', 'C22', 'C31', 'C37', 'C38'], tirage: ['C23', 'C24', 'C32', 'C39', 'C40'], epaule: ['C25', 'C26', 'C33', 'C41', 'C42'], arrache: ['C27', 'C28', 'C34', 'C43', 'C44'], jete: ['C29', 'C35', 'C45', 'C46', 'C47'], developpe: ['C30', 'C36', 'C48', 'C49', 'C50'] };
/* v211 : épaulé, arraché et jeté (mouvements techniques) : 90 % et 5 reps au plus sur C37 à C50 ; repos
   conformes ; garde-fou de charge de C37 à C50 (au plus 10 séries, 6 à plus de 80 %) */
const TECHNIQUES = ['epaule', 'arrache', 'jete'];
const REPOS_VALIDES = [60, 75, 90, 120, 150, 180];
const IDS_V211 = ['C37', 'C38', 'C39', 'C40', 'C41', 'C42', 'C43', 'C44', 'C45', 'C46', 'C47', 'C48', 'C49', 'C50'];
const TEST_STANDARD = [[5, 40], [3, 60], [1, 75], [1, 85], [1, 92], [1, 97], [1, 100]];
function maxTravail(w) { return Math.max.apply(null, w.sets.filter(function (s) { return !s.warmup; }).map(function (s) { return s.percent; })); }
/* structure d'une semaine : suite des reps et forme de la suite des % (hausse, baisse, égal) */
function structure(w) {
  const reps = w.sets.map(function (s) { return s.reps; }).join('-');
  const forme = w.sets.slice(1).map(function (s, i) { return Math.sign(s.percent - w.sets[i].percent) > 0 ? '+' : (Math.sign(s.percent - w.sets[i].percent) < 0 ? '-' : '='); }).join('');
  return reps + '|' + forme;
}
function verifierFamille(id, semaines, problemes) {
  const meta = CYCLE_META[id];
  if (!meta || TYPES.indexOf(meta.type) === -1) problemes.push('type absent ou inconnu');
  if (!meta || !meta.explication) problemes.push('explication absente');
  if (!meta || !Array.isArray(meta.familles) || meta.familles.length !== 1 || !CYCLE_FAMILIES.some(function (f) { return f.key === meta.familles[0]; })) problemes.push('famille absente ou inconnue');
  else if ((FAMILLES_ATTENDUES[meta.familles[0]] || []).indexOf(id) === -1) problemes.push('famille ' + meta.familles[0] + ' inattendue pour ' + id);
  if (meta && meta.montee) problemes.push('montée automatique interdite sur un cycle par famille');
  if (RAMP_CYCLE_IDS.indexOf(id) !== -1) problemes.push('cycle par famille dans RAMP_CYCLE_IDS');
  const textes = [CYCLE_NAMES[id], meta && meta.explication].concat(semaines.map(function (w) { return w.phase; }));
  if (textes.some(function (t) { return /[–—]/.test(t || ''); })) problemes.push('tiret long ou moyen dans un texte');
  if (semaines.length !== 7) { problemes.push('durée ' + semaines.length + ' au lieu de 7'); return; }
  const deloads = semaines.filter(function (w) { return w.deload; }).map(function (w) { return w.week; });
  if (deloads.join() !== '6') problemes.push('S6 doit être la seule allégée (' + deloads.join() + ')');
  const test = semaines[6];
  if (test.phase !== 'Test 1RM séparé' || !test.isTestWeek || JSON.stringify(test.sets.map(function (s) { return [s.reps, s.percent]; })) !== JSON.stringify(TEST_STANDARD)) problemes.push('S7 : test 1RM séparé standard attendu');
  const travail = semaines.slice(0, 5);
  travail.forEach(function (w, i) {
    if (i > 0 && !(maxTravail(w) > maxTravail(travail[i - 1]))) problemes.push('% max non strictement croissant : S' + w.week + ' ' + maxTravail(w) + ' % après ' + maxTravail(travail[i - 1]) + ' %');
    w.sets.forEach(function (s) {
      if (s.percent > 95) problemes.push('semaine ' + w.week + ' : ' + s.percent + ' % au dessus de 95');
      if (s.reps > 8) problemes.push('semaine ' + w.week + ' : ' + s.reps + ' reps au dessus de 8');
    });
  });
  if (IDS_V211.indexOf(id) !== -1) {
    const technique = meta && TECHNIQUES.indexOf(meta.familles[0]) !== -1;
    semaines.slice(0, 6).forEach(function (w) {
      if (technique) w.sets.forEach(function (s) {
        if (s.percent > 90) problemes.push('semaine ' + w.week + ' : ' + s.percent + ' % au dessus de 90 sur un mouvement technique');
        if (s.reps > 5) problemes.push('semaine ' + w.week + ' : ' + s.reps + ' reps au dessus de 5 sur un mouvement technique');
      });
      if (w.sets.length > 10) problemes.push('semaine ' + w.week + ' : ' + w.sets.length + ' séries (10 au plus)');
      if (w.sets.filter(function (s) { return s.percent > 80; }).length > 6) problemes.push('semaine ' + w.week + ' : plus de 6 séries à plus de 80 %');
    });
    if (technique && !/rep en réserve/.test(meta.explication)) problemes.push('explication sans la consigne "rep en réserve" (mouvement technique)');
  }
  semaines.slice(0, 6).forEach(function (w) {
    const emom = /^EMOM/.test(w.phase);
    if (REPOS_VALIDES.indexOf(w.restSeconds) === -1) problemes.push('semaine ' + w.week + ' : repos ' + w.restSeconds + ' s inconnu');
    if (emom !== !!w.timed) problemes.push('semaine ' + w.week + ' : EMOM et chronométrage incohérents');
    if (emom && w.restSeconds !== 60) problemes.push('semaine ' + w.week + ' : EMOM à ' + w.restSeconds + ' s au lieu de 60');
    if (w.deload && w.restSeconds > 120) problemes.push('semaine ' + w.week + ' : allégée avec ' + w.restSeconds + ' s de repos');
    if (!emom && maxTravail(w) >= 85 && w.restSeconds < 150) problemes.push('semaine ' + w.week + ' : ' + maxTravail(w) + ' % avec seulement ' + w.restSeconds + ' s de repos');
  });
  const vues = {};
  travail.forEach(function (w) {
    const st = structure(w);
    if (vues[st]) problemes.push('S' + w.week + ' a la même structure que S' + vues[st]);
    vues[st] = w.week;
  });
  if (!(maxTravail(semaines[5]) <= 65)) problemes.push('S6 allégée à ' + maxTravail(semaines[5]) + ' % : 65 % maximum');
  if (!(maxTravail(semaines[5]) < maxTravail(semaines[4]))) problemes.push('S6 pas plus légère que S5');
  semaines.forEach(function (w) {
    w.sets.forEach(function (s) {
      if (!(Math.round(100 * s.percent / 100 * 2) / 2 > 0)) problemes.push('semaine ' + w.week + ' : charge non calculable');
    });
  });
}

const UN_RM = [40, 70, 100, 137.5, 250];
function verifierMontee(id, semaines, problemes) {
  const montee = RAMP_CYCLE_IDS.indexOf(id) !== -1;
  if (montee !== !!(CYCLE_META[id] && CYCLE_META[id].montee)) problemes.push('drapeau montee incohérent');
  semaines.forEach(function (w) {
    if (montee && !w.isTestWeek && !/jusqu'à \d+ %/.test(w.phase)) problemes.push('semaine ' + w.week + ' : phase sans "jusqu\'à"');
    if (!montee && /jusqu'à \d+ %/.test(w.phase)) problemes.push('semaine ' + w.week + ' : "jusqu\'à" sur un cycle à charge fixe');
    UN_RM.forEach(function (rm) {
      const sets = getCycleWeekAt({ cycle_actif: id, one_rm_actuel: rm, semaines_modifiees: {} }, w.week).sets;
      const ou = 'semaine ' + w.week + ', 1RM ' + rm + ' : ';
      if (sets.length !== w.sets.length) { problemes.push(ou + 'nombre de séries changé'); return; }
      if (!montee || w.isTestWeek) {
        if (JSON.stringify(sets) !== JSON.stringify(w.sets)) problemes.push(ou + 'séries modifiées hors montée');
        return;
      }
      if (sets[sets.length - 1].percent !== w.sets[w.sets.length - 1].percent) problemes.push(ou + 'dernière série hors % du gabarit');
      let precedent = null;
      sets.forEach(function (s, i) {
        const kg = computeWeightFromPercent(rm, s.percent);
        if (s.warmup) {
          if (s.percent !== w.sets[i].percent) problemes.push(ou + 'échauffement modifié');
          return;
        }
        if (s.reps !== w.sets[i].reps) problemes.push(ou + 'reps modifiées');
        if (kg < Math.min(20, computeWeightFromPercent(rm, w.sets[w.sets.length - 1].percent))) problemes.push(ou + 'sous le plancher de 20 kg');
        if (precedent !== null && kg < precedent) problemes.push(ou + 'kg en baisse série ' + (i + 1));
        if (w.sets[i].ladder != null && i > 0 && w.sets[i - 1].ladder === w.sets[i].ladder && kg !== precedent) problemes.push(ou + 'charge qui change dans une échelle');
        precedent = kg;
      });
    });
  });
}

ANCIENS.concat(NEW_CYCLE_IDS, FAMILY_CYCLE_IDS).forEach(function (id) {
  const semaines = FORCE_CYCLES[id];
  const problemes = [];
  verifierBase(id, semaines, problemes);
  if (NEW_CYCLE_IDS.indexOf(id) !== -1) verifierNouveau(id, semaines, problemes);
  if (FAMILY_CYCLE_IDS.indexOf(id) !== -1) verifierFamille(id, semaines, problemes);
  verifierMontee(id, semaines, problemes);
  console.log((problemes.length ? 'ERREUR ' : 'ok     ') + 'cycle ' + id + ' (' + semaines.length + ' sem.) ' + CYCLE_NAMES[id] + (problemes.length ? ' : ' + problemes.join(', ') : ''));
  if (problemes.length) erreurs++;
});
const MONTEE_ATTENDUE = ['C1', 'C2', 'C3', 'C4', 'C6', 'C7', 'C10', 'C11', 'C12', 'C16', 'C20'];
if (RAMP_CYCLE_IDS.join() !== MONTEE_ATTENDUE.join()) { console.log('ERREUR cycles à montée : ' + RAMP_CYCLE_IDS.join(', ') + ' au lieu de ' + MONTEE_ATTENDUE.join(', ')); erreurs++; }
if (NEW_CYCLE_IDS.length !== 20) { console.log('ERREUR ' + NEW_CYCLE_IDS.length + ' cycles dans le tirage au lieu de 20'); erreurs++; }
if (FAMILY_CYCLE_IDS.length !== 30 || FAMILY_CYCLE_IDS.join() !== Array.from({ length: 30 }, function (_, i) { return 'C' + (21 + i); }).join()) { console.log('ERREUR ' + FAMILY_CYCLE_IDS.length + ' cycles par famille au lieu de C21 à C50'); erreurs++; }
Object.keys(FAMILLES_ATTENDUES).forEach(function (f) {
  const trouves = FAMILY_CYCLE_IDS.filter(function (id) { return CYCLE_META[id] && CYCLE_META[id].familles && CYCLE_META[id].familles[0] === f; });
  if (trouves.join() !== FAMILLES_ATTENDUES[f].join()) { console.log('ERREUR famille ' + f + ' : ' + trouves.join() + ' au lieu de ' + FAMILLES_ATTENDUES[f].join()); erreurs++; }
});
/* v211 : aucun cycle identique (séries des 6 premières semaines) à un autre de sa famille */
Object.keys(FAMILLES_ATTENDUES).forEach(function (f) {
  const ids = FAMILLES_ATTENDUES[f];
  ids.forEach(function (a, i) {
    ids.slice(i + 1).forEach(function (b) {
      const cle = function (id) { return JSON.stringify(FORCE_CYCLES[id].slice(0, 6).map(function (w) { return w.sets.map(function (s) { return [s.reps, s.percent]; }); })); };
      if (cle(a) === cle(b)) { console.log('ERREUR ' + a + ' et ' + b + ' sont identiques (famille ' + f + ')'); erreurs++; }
    });
  });
});
/* gel : C1 à C20 (gabarit, nom, type, explication) et anciens cycles inchangés depuis outils/gel-cycles.json */
(function () {
  const gel = JSON.parse(fs.readFileSync(path.join(__dirname, 'gel-cycles.json'), 'utf8')).empreintes;
  const sha = function (v) { return crypto.createHash('sha256').update(JSON.stringify(v)).digest('hex'); };
  let modifies = [];
  Object.keys(gel).forEach(function (id) {
    const nouveau = NEW_CYCLE_IDS.indexOf(id) !== -1;
    const h = sha(nouveau
      ? { semaines: FORCE_CYCLES[id], nom: CYCLE_NAMES[id], type: CYCLE_META[id].type, explication: CYCLE_META[id].explication, montee: !!CYCLE_META[id].montee }
      : { semaines: FORCE_CYCLES[id] });
    if (h !== gel[id]) modifies.push(id);
  });
  if (Object.keys(gel).length !== 37) { console.log('ERREUR gel : ' + Object.keys(gel).length + ' cycles au lieu de 37'); erreurs++; }
  if (modifies.length) { console.log('ERREUR gel : cycles figés modifiés : ' + modifies.join(', ')); erreurs++; }
  else console.log('ok     gel : les 37 cycles figés (1 à 12, A à E, C1 à C20) sont identiques à outils/gel-cycles.json');
})();
NEW_CYCLE_IDS.forEach(function (id) {
  if (ANCIENS.indexOf(id) !== -1) { console.log('ERREUR id ' + id + ' en collision avec un ancien cycle'); erreurs++; }
});
/* v165 : charge changée en séance (shiftCycleSessionSets) et ajustement
   de fin de séance (ajustement_pct dans getCycleWeekAt). */
function controle(ok, message) {
  console.log((ok ? 'ok     ' : 'ERREUR ') + message);
  if (!ok) erreurs++;
}
function kgDe(rm, sets) { return sets.map(function (s) { return computeWeightFromPercent(rm, s.percent1rm); }); }
function seriesSeance(rm, kgs, faites) {
  return kgs.map(function (kg, i) { return { percent1rm: Math.round(kg / rm * 10000) / 100, done: i < faites }; });
}
(function () {
  let sets = seriesSeance(70, [40, 42.5, 45, 47.5, 50], 1);
  shiftCycleSessionSets(sets, 1, 45, 70);
  controle(kgDe(70, sets).join() === '40,45,47.5,50,52.5', 'séance : série 2 de 42,5 à 45 kg décale les suivantes du même écart (' + kgDe(70, sets).join(', ') + ')');
  controle(sets[0].plannedPercent1rm === undefined && sets[1].plannedPercent1rm != null && sets[4].plannedPercent1rm != null, 'séance : série validée intacte, % prévu gardé sur les séries décalées');
  sets.forEach(function (s, i) { if (i) controle(Math.abs(computeWeightFromPercent(70, s.percent1rm) - s.percent1rm * 70 / 100) < 0.01, 'séance : série ' + (i + 1) + ' garde son % réel (kg / 1RM)'); });
  sets = seriesSeance(70, [25, 27.5, 30, 32.5], 0);
  sets[2].done = true; sets[2].result = 'fail';
  shiftCycleSessionSets(sets, 0, 20, 70);
  controle(kgDe(70, sets).join() === '20,22.5,30,27.5', 'séance : plancher 20 kg, série ratée intacte (' + kgDe(70, sets).join(', ') + ')');
  sets = seriesSeance(100, [60, 60, 60, 60, 62.5], 0);
  sets[0].warmup = sets[1].warmup = true; sets[0].done = true;
  shiftCycleSessionSets(sets, 2, 65, 100);
  controle(kgDe(100, sets).join() === '60,60,65,65,67.5', 'séance : échauffement C16 intact, bloc de force décalé (' + kgDe(100, sets).join(', ') + ')');
  shiftCycleSessionSets(sets, 1, 62.5, 100);
  controle(kgDe(100, sets).join() === '60,62.5,65,65,67.5', 'séance : régler un échauffement ne décale rien d\'autre');

  const base = { cycle_actif: 'C11', one_rm_actuel: 70, semaines_modifiees: {}, ajustement_pct: Math.round(2.5 / 70 * 10000) / 100, ajustement_depuis_semaine: 2 };
  const sans = Object.assign({}, base, { ajustement_pct: null });
  const s1 = getCycleWeekAt(base, 1).sets, s1sans = getCycleWeekAt(sans, 1).sets;
  controle(JSON.stringify(s1) === JSON.stringify(s1sans), 'ajustement : semaine déjà faite (S1) intacte');
  [2, 3, 4, 5, 6, 7].forEach(function (w) {
    const a = getCycleWeekAt(base, w).sets.map(function (s) { return computeWeightFromPercent(70, s.percent); });
    const b = getCycleWeekAt(sans, w).sets.map(function (s) { return computeWeightFromPercent(70, s.percent); });
    controle(a.every(function (kg, i) { return kg === b[i] + 2.5 || (kg === b[i] && b[i] >= 70 * 0.95); }), 'ajustement : S' + w + ' (' + (FORCE_CYCLES.C11[w - 1].deload ? 'allégée' : 'travail') + ') +2,5 kg sur chaque série');
  });
  controle(JSON.stringify(getCycleWeekAt(base, 8)) === JSON.stringify(FORCE_CYCLES.C11[7]), 'ajustement : semaine de test intacte');
  const manuel = Object.assign({}, base, { semaines_modifiees: { 3: [{ reps: 3, percent: 50 }] } });
  controle(JSON.stringify(getCycleWeekAt(manuel, 3).sets) === JSON.stringify([{ reps: 3, percent: 50 }]), 'ajustement : semaine modifiée à la main intacte');
  const haut = Object.assign({}, base, { ajustement_pct: 20 });
  controle(getCycleWeekAt(haut, 7).sets.every(function (s) { return s.percent <= 95; }), 'ajustement : plafond 95 % (S7 de C11 à +20 points)');
  const ancien = { cycle_actif: 'B', one_rm_actuel: 100, semaines_modifiees: {}, ajustement_pct: 5, ajustement_depuis_semaine: 1 };
  controle(getCycleWeekAt(ancien, 5).sets.every(function (s, i) { return s.percent >= FORCE_CYCLES.B[4].sets[i].percent; }), 'ajustement : un % du gabarit déjà au dessus de 95 n\'est jamais baissé (ancien cycle B, S5)');
  const bas = { cycle_actif: 'C1', one_rm_actuel: 40, semaines_modifiees: {}, ajustement_pct: -30, ajustement_depuis_semaine: 1 };
  controle(getCycleWeekAt(bas, 2).sets.every(function (s) { return computeWeightFromPercent(40, s.percent) >= 20; }), 'ajustement : plancher 20 kg (C1, 1RM 40 kg, -30 points)');
  const c16 = { cycle_actif: 'C16', one_rm_actuel: 100, semaines_modifiees: {}, ajustement_pct: 5, ajustement_depuis_semaine: 1 };
  controle(getCycleWeekAt(c16, 1).sets.filter(function (s) { return s.warmup; }).every(function (s) { return s.percent === 60; }), 'ajustement : échauffement C16 intact');
})();

/* lot EMOM : table INTERVAL_WEEKS (départs fixes). Chaque semaine chronométrée a son entrée, avec un intervalle égal
   à son repos, sauf '4' S4 (10x3, repos de 30 s : pas un départ fixe). Les semaines à bloc d'échauffement (C16) ont
   leur entrée "echauffement" et des séries warmup. Aucune entrée ne vise une semaine qui n'existe pas ou qui n'est pas
   concernée, et le texte affiché est calculé sans lire la phase. */
(function () {
  const SANS_ENTREE = { '4': [4] };
  let ok = true;
  Object.keys(FORCE_CYCLES).forEach(function (id) {
    FORCE_CYCLES[id].forEach(function (w) {
      const info = (INTERVAL_WEEKS[id] || {})[w.week];
      const exempte = (SANS_ENTREE[id] || []).indexOf(w.week) !== -1;
      const aBlocEchauffement = w.sets.some(function (s) { return s.warmup; }) && /^(Allégée )?EMOM/.test(w.phase);
      if (w.timed && !exempte) {
        if (!info) { console.log('ERREUR intervalles : ' + id + ' S' + w.week + ' chronométrée sans entrée'); erreurs++; ok = false; }
        else if (info.secondes !== w.restSeconds) { console.log('ERREUR intervalles : ' + id + ' S' + w.week + ' intervalle ' + info.secondes + ' s au lieu de ' + w.restSeconds); erreurs++; ok = false; }
        else if (info.echauffement) { console.log('ERREUR intervalles : ' + id + ' S' + w.week + ' marquée échauffement mais chronométrée'); erreurs++; ok = false; }
      } else if (aBlocEchauffement) {
        if (!info || !info.echauffement || info.secondes !== 60) { console.log('ERREUR intervalles : ' + id + ' S' + w.week + ' bloc EMOM d\'échauffement sans entrée à 60 s'); erreurs++; ok = false; }
      } else if (info) { console.log('ERREUR intervalles : ' + id + ' S' + w.week + ' a une entrée sans être chronométrée ni avoir de bloc d\'échauffement'); erreurs++; ok = false; }
    });
  });
  Object.keys(INTERVAL_WEEKS).forEach(function (id) {
    Object.keys(INTERVAL_WEEKS[id]).forEach(function (n) {
      if (!FORCE_CYCLES[id] || !FORCE_CYCLES[id][Number(n) - 1]) { console.log('ERREUR intervalles : entrée ' + id + ' S' + n + ' sans semaine'); erreurs++; ok = false; }
      else if (!describeIntervalWeek(id, FORCE_CYCLES[id][Number(n) - 1])) { console.log('ERREUR intervalles : ' + id + ' S' + n + ' sans texte'); erreurs++; ok = false; }
    });
  });
  if (ok) console.log('ok     intervalles : ' + Object.keys(INTERVAL_WEEKS).reduce(function (a, id) { return a + Object.keys(INTERVAL_WEEKS[id]).length; }, 0) + ' semaines à départ fixe, table cohérente avec les gabarits');
})();

console.log(erreurs ? '\n' + erreurs + ' cycle(s) à corriger' : '\nTous les cycles sont valides');
process.exit(erreurs ? 1 : 0);
