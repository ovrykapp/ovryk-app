#!/usr/bin/env node
/* Construit le catalogue privé du module WOD (lot 20) à partir d'un fichier texte de programmation.
   Usage : node outils/construire-catalogue-wod.js <programme .txt> <catalogue .json>
   Ce fichier ne contient que du code et la table de remplacement validée : aucune donnée.
   Lecture et écriture seulement dans le dossier privé ~/Desktop/WOD (pour les tests : un dossier
   temporaire donné par OVRYK_WOD_DOSSIER, accepté seulement s'il est sous le dossier temporaire du
   système). Le JSON produit ne contient que des noms exacts de mouvements de data/wod-bibliotheque.js,
   des nombres, le format et le nom court des WODs nommés ou de compétition ; il est validé par la
   même fonction que l'import de l'app avant d'être écrit.
   Rapport : uniquement des comptes par motif. Option --inconnus : liste, sur la console seulement,
   les noms de mouvements non reconnus (aide à la mise au point, jamais écrite dans un fichier). */
'use strict';
const fs = require('fs');
const os = require('os');
const path = require('path');

require(path.join(__dirname, '..', 'data', 'wod-bibliotheque.js'));
const BIB = globalThis.OVRYK_WOD_BIBLIOTHEQUE;

/* ---------- dossiers autorisés ---------- */
function reel(p) {
  const abs = path.resolve(p);
  try { return fs.realpathSync(abs); } catch (e) { return path.join(fs.realpathSync(path.dirname(abs)), path.basename(abs)); }
}
function dossierAutorise() {
  const test = process.env.OVRYK_WOD_DOSSIER;
  if (test) {
    const tmp = fs.realpathSync(os.tmpdir());
    const d = fs.realpathSync(path.resolve(test));
    if (d !== tmp && d.indexOf(tmp + path.sep) === 0) return d;
    throw new Error('OVRYK_WOD_DOSSIER doit être sous le dossier temporaire du système');
  }
  return fs.realpathSync(path.join(os.homedir(), 'Desktop', 'WOD'));
}
function dansDossier(fichier, dossier) { return path.dirname(fichier) === dossier; }
/* retouches-3 : un lien symbolique (même cassé) n'est jamais suivi, ni en lecture ni en écriture.
   Un lien cassé faisait échouer realpathSync : le chemin du lien passait le contrôle du dossier,
   et l'écriture aurait suivi le lien hors du dossier. */
function estLien(p) {
  try { return fs.lstatSync(path.resolve(p)).isSymbolicLink(); } catch (e) { return false; }
}

/* ---------- lecture des nombres et des charges ---------- */
function nombre(s) { return parseFloat(String(s).replace(/,(?=\d{3}\b)/g, '').replace(',', '.')); }
function secondes(s) {
  const m = /^(\d+)?:(\d\d)$/.exec(String(s).trim());
  return m ? (parseInt(m[1] || '0', 10) * 60 + parseInt(m[2], 10)) : null;
}
function versKg(v, unite) {
  const u = unite.toLowerCase().replace(/^-/, '');
  if (u === 'kg') return Math.round(v * 2) / 2;
  if (u === 'pood') return Math.round(v * 16 * 2) / 2;
  return Math.round(v * 0.45359237);
}
const CHARGE = /(\d+(?:[.,]\d+)?)\s*(?:\/\s*(\d+(?:[.,]\d+)?))?\s*(-?kgs?\b|-?lbs?\b|#|-?pounds?\b|-?pood\b)/i;

/* ---------- charges absentes (décision de Ruben, 2026-12-29) ----------
   Une charge absente de la ligne est cherchée dans le WOD, dans cet ordre :
   1. la charge déjà écrite pour le même mouvement ailleurs dans le WOD ;
   2. la charge homme d'une ligne femme/homme (♀ … ♂ …), selon le matériel qu'elle cite ;
   3. la charge de la barre quand une note dit « même barre ».
   Après ces règles, tout mouvement chargé à la barre (deadlift, squats, fentes à la barre, push press, etc.)
   sans charge fait écarter le WOD, jamais de repli sur la bibliothèque (décision de Ruben, 2026-12-29) ;
   un mouvement aux haltères ou au kettlebell reste léger et garde la charge Rx de la bibliothèque. */
function estLourd(nom) {
  const m = BIB.parNom(nom);
  return !!m && m.modalite === 'weightlifting' && m.materiel.indexOf('barre') >= 0;
}
/* charges homme d'une ligne femme/homme : { barre, kettlebell, halteres } en kg */
function chargesHomme(lignes) {
  const out = {};
  lignes.forEach(function (l) {
    const i = l.indexOf('♂');
    if (i < 0) return;
    const partie = l.slice(i + 1).split('♀')[0];
    const re = new RegExp(CHARGE.source, 'ig');
    let m, vuKg = {};
    while ((m = re.exec(partie))) {
      const avant = partie.slice(Math.max(0, m.index - 20), m.index).toLowerCase();
      const apres = partie.slice(m.index, m.index + m[0].length + 25).toLowerCase();
      const genre = /kettlebell|\bkb\b|pood/.test(apres + ' ' + avant) ? 'kettlebell' : /dumbbell|\bdb\b/.test(apres + ' ' + avant) ? 'halteres' : 'barre';
      const unite = m[3].replace(/s$/i, '').replace(/^#$/, 'lb');
      const kg = versKg(Math.max(nombre(m[1]), m[2] !== undefined ? nombre(m[2]) : 0), unite);
      const enKg = /kg/i.test(unite);
      if (out[genre] === undefined || (enKg && !vuKg[genre])) { out[genre] = kg; if (enKg) vuKg[genre] = true; }
    }
  });
  return out;
}

/* ---------- table de remplacement validée par Ruben (2026-12-29) ----------
   exclu, remplaçant, ratio (quantité finale) et règle de charge. Les WODs nommés concernés perdent leur nom. */
const pas2 = function (q) { return Math.ceil(q / 2); };
const REMPLACEMENTS = [
  { cle: 'muscle-up', re: /muscle[- ]?ups?/, vers: 'Traction', q: function (q) { return q * 3; } },
  { cle: 'hspu', re: /handstand push|\bhspu/, vers: 'Pompe', q: function (q) { return q * 2; } },
  { cle: 'chest-to-bar', re: /chest[- ]to[- ]bar|\bc2b\b/, vers: 'Traction' },
  { cle: 'toes-to-bar', re: /toes[- ]to[- ]bar|\bt2b\b/, vers: 'V-up' },
  { cle: 'ring dip', re: /ring dips?/, vers: 'Pompe', q: function (q) { return q * 2; } },
  { cle: 'ring row', re: /ring rows?/, vers: 'Rowing à l’haltère', kg: 22.5 },
  { cle: 'handstand walk', re: /handstand walk/, vers: 'Pompe', metres: true },
  { cle: 'wall ball', re: /wall[- ]?ball|\bwbs?\b/, vers: 'Thruster à un haltère', kg: 10 },
  { cle: 'montée de corde', re: /rope climb|rope ascent|legless rope/, vers: 'Traction', q: function (q) { return q * 3; } },
  { cle: 'back extension', re: /back extension/, vers: 'Kettlebell swing', kg: 16 },
  { cle: 'ghd sit-up', re: /ghd sit/, vers: 'Sit-up' },
  { cle: 'hip extension', re: /hip extension/, vers: 'Kettlebell swing', kg: 16 },
  { cle: 'double-under', re: /double[- ]?unders?/, vers: 'Corde à sauter', q: function (q) { return q * 2; } },
  { cle: 'sumo deadlift high pull', re: /sumo deadlift high pull|\bsdhp\b/, vers: 'Kettlebell swing', kg: 24 },
  { cle: 'fente arrière en back rack', re: /step[- ]?back lunge|back[- ]rack.*lunge/, vers: 'Back squat', q: pas2, memeCharge: true },
  { cle: 'fente arrière en front rack', re: /reverse lunge|front[- ]rack.*reverse/, vers: 'Front squat', q: pas2, memeCharge: true },
  { cle: 'walking lunge', re: /walking lunge/, fente: true },
  { cle: 'wall walk', re: /wall walk/, vers: 'Pompe', q: function (q) { return q * 3; } },
  { cle: 'supine toe touch', re: /toe touch/, vers: 'V-up' },
  { cle: 'lying leg raise', re: /leg raise/, vers: 'Hollow rock' },
  { cle: 'shoulder tap', re: /shoulder tap/, vers: 'Mountain climber' },
  { cle: 'skin-the-cat', re: /skin[- ]the[- ]cat/, vers: 'V-up', q: function (q) { return q * 2; } },
  { cle: 'l-sit pull-up', re: /l-?sit pull/, vers: 'Traction stricte' },
  { cle: 'shuttle run', re: /shuttle/, navette: true },
  { cle: 'abmat sit-up', re: /abmat/, vers: 'Sit-up' },
  { cle: 'kipping pull-up', re: /kipping pull/, vers: 'Traction stricte' },
  { cle: 'ski erg ou machine au choix', re: /\bski\b|skierg|ski erg|any machine|choice of machine|machine of choice/, machine: true }
];
/* mouvements qui font écarter tout le WOD (décision de Ruben) */
const EXCLUSIONS = [
  { cle: 'bench press', re: /bench press|benchpress/ },
  { cle: 'sandbag', re: /sandbag/ },
  { cle: 'bear crawl', re: /bear crawl/ },
  { cle: 'l-sit', re: /l-?sit(?! pull)/ },
  { cle: 'goblet hold', re: /goblet hold/ },
  { cle: 'disque', re: /\bplates?\b/ },
  { cle: 'sac ou gilet lesté', re: /\bruck|\bvest\b|weight vest|weighted vest/ },
  { cle: 'charge au poids de corps', re: /body[- ]?weight/ },
  { cle: 'med-ball', re: /med[- ]?ball|medicine ball/ }
];
/* noms rencontrés (minuscules) vers nom exact de la bibliothèque, dans l'ordre */
const ALIAS = [
  [/squat clean thrusters?|clusters?/, 'Cluster'],
  [/(db|dumbbell)s? (hang )?(power )?clean (and|&) jerk|db c&j/, 'Clean and jerk aux haltères'],
  [/(clean (and|&) jerk|c&j|ground[- ]to[- ]overhead)/, 'Clean and jerk'],
  [/(db|dumbbell)s? hang (power |squat )?clean/, 'Hang clean aux haltères'],
  [/(db|dumbbell)s? (power |squat )?clean/, 'Clean aux haltères'],
  [/(kb|kettlebell)s? clean/, 'Clean au kettlebell'],
  [/hang squat clean/, 'Hang squat clean'],
  [/hang (power )?clean/, 'Hang power clean'],
  [/squat clean/, 'Squat clean'],
  [/power clean/, 'Power clean'],
  [/\bcleans?\b/, 'Clean'],
  [/(db|dumbbell)s? hang (power )?snatch/, 'Hang snatch à l’haltère'],
  [/(db|dumbbell)s? (power )?snatch/, 'Snatch à l’haltère'],
  [/(kb|kettlebell)s? snatch/, 'Snatch au kettlebell'],
  [/hang (power )?snatch/, 'Hang power snatch'],
  [/squat snatch/, 'Squat snatch'],
  [/power snatch/, 'Power snatch'],
  [/\bsnatch(es)?\b/, 'Snatch'],
  [/burpee (db |dumbbell )?deadlift/, 'Burpee deadlift aux haltères'],
  [/sumo deadlift/, 'Sumo deadlift'],
  [/(db|dumbbell)s? deadlift/, 'Deadlift aux haltères'],
  [/dead ?lifts?/, 'Deadlift'],
  [/overhead squat|\bohs\b/, 'Overhead squat'],
  [/(db|dumbbell)s? thruster/, 'Thruster aux haltères'],
  [/thrusters?/, 'Thruster'],
  [/front squats?/, 'Front squat'],
  [/back squats?/, 'Back squat'],
  [/goblet lunge|goblet[- ]hold lunge/, 'Fente goblet'],
  [/goblet squats?/, 'Goblet squat'],
  [/(db|dumbbell).*lunge/, 'Fente aux haltères'],
  [/front[- ]rack lunge|barbell lunge/, 'Fente en front rack'],
  [/single[- ]leg squat|pistol/, 'Squat sur une jambe'],
  [/(db|dumbbell).*step[- ]?over/, 'Box step-over avec haltères'],
  [/box step[- ]?over/, 'Box step-over'],
  [/(db|dumbbell).*step[- ]?up/, 'Step-up sur box avec haltères'],
  [/step[- ]?ups?/, 'Step-up sur box'],
  [/air squats?|\bsquats?\b/, 'Air squat'],
  [/(kb|kettlebell|russian|american).*swings?|\bswings?\b/, 'Kettlebell swing'],
  [/devil.?s? press/, 'Devil press'],
  [/burpee pull[- ]?ups?/, 'Burpee traction'],
  [/strict pull[- ]?ups?/, 'Traction stricte'],
  [/pull[- ]?ups?|pullups?/, 'Traction'],
  [/renegade rows?/, 'Renegade row'],
  [/(db|dumbbell)s?.*\brows?\b/, 'Rowing à l’haltère'],
  [/hand[- ]release push[- ]?ups?/, 'Pompe mains décollées'],
  [/push[- ]?ups?|pushups?/, 'Pompe'],
  [/(db|dumbbell)s? push press/, 'Push press aux haltères'],
  [/(db|dumbbell)s? push jerk/, 'Push jerk aux haltères'],
  [/(db|dumbbell)s? (strict |shoulder )?press/, 'Strict press aux haltères'],
  [/push[- ]press/, 'Push press'],
  [/split jerk/, 'Split jerk'],
  [/push jerk|\bjerks?\b/, 'Push jerk'],
  [/shoulder[- ]to[- ]overhead|\bs2oh\b|\bstoh\b/, 'Shoulder-to-overhead'],
  [/strict press|shoulder press/, 'Strict press'],
  [/(kb|kettlebell)s? press/, 'Développé au kettlebell'],
  [/burpee box jump[- ]?over/, 'Burpee box jump-over'],
  [/lateral burpees?|burpees? over the bar|lateral bar burpee/, 'Burpee latéral par-dessus la barre'],
  [/bar[- ]facing burpee/, 'Burpee face à la barre'],
  [/burpees? over the (rower|erg)/, 'Burpee par-dessus le rameur'],
  [/burpees? over the (db|dumbbell)/, 'Burpee par-dessus l’haltère'],
  [/burpees?/, 'Burpee'],
  [/box jump[- ]?overs?/, 'Box jump-over'],
  [/box jumps?/, 'Box jump'],
  [/lateral hops?/, 'Saut latéral par-dessus la barre'],
  [/jumping jacks?/, 'Jumping jack'],
  [/mountain climbers?/, 'Mountain climber'],
  [/v-?ups?/, 'V-up'],
  [/hollow rocks?/, 'Hollow rock'],
  [/hollow hold/, 'Hollow hold'],
  [/plank/, 'Planche'],
  [/knees[- ]to[- ]elbows?|\bk2e\b/, 'Genoux aux coudes'],
  [/russian twist/, 'Russian twist'],
  [/sit[- ]?ups?/, 'Sit-up'],
  [/(kb|kettlebell).*farmer/, 'Farmer carry au kettlebell'],
  [/farmers?.?s? carry|farmer.?s walk|suitcase carry|single[- ]db carry|(db|dumbbell) carry/, 'Farmer carry aux haltères'],
  [/overhead (carry|walk)/, 'Portage d’un haltère au-dessus de la tête'],
  [/front[- ]rack carry/, 'Portage en front rack au kettlebell'],
  [/single[- ]unders?|jump rope|skipping/, 'Corde à sauter'],
  [/\brun\b|\brunning\b|\bsprint\b|\bruns\b|\bjog\b/, 'Course'],
  [/\brow\b|\browing\b|\brower\b|\berg\b/, 'Rameur'],
  [/bike|echo|assault/, 'Air bike (calories)']
];

/* ---------- découpage du fichier ---------- */
function decouper(texte) {
  const entrees = [];
  let cur = null;
  texte.split(/\r?\n/).forEach(function (l) {
    const m = /^(\d{4}-\d{2}-\d{2}) \| (.+)$/.exec(l);
    if (m) { cur = { titre: m[2].trim(), lignes: [] }; entrees.push(cur); }
    else if (cur) cur.lignes.push(l);
  });
  return entrees;
}

/* catégorie d'un titre, ou motif hors périmètre */
function classerTitre(t) {
  const k = t.toLowerCase();
  if (/p(re|ost)[ -]?w\w*out|warm[- ]?up|mobilit/.test(k)) return { hors: 'pre ou post workout' };
  if (/skill/.test(k)) return { hors: 'skill work' };
  if (/accessor|\bab\b|abdo|core/.test(k)) return { hors: 'accessoire' };
  if (/\b\d+\s*x\s*\d+\b/.test(k)) return { hors: 'série de force' };
  if (/kids|teens|enfant|ado/.test(k)) return { hors: 'enfants ou ados' };
  if (/competitor/.test(k)) return { categorie: 'competitor' };
  if (/\bpart\b|partie/.test(k)) return { categorie: 'wod', multi: true };
  if (/^wod\b/.test(k)) {
    const nom = /^wod\s*[-:]\s*(.+)$/i.exec(t);
    return nom ? { categorie: 'nomme', nom: nom[1] } : { categorie: 'wod' };
  }
  if (/\bopen\b|regional|\biqf\b|quarterfinal|sectional|semifinal|community cup|team spirit|\bgames\b|qualifier/.test(k)) return { categorie: 'competition', nom: t };
  return { categorie: 'nomme', nom: t };
}
function nomCourt(n) {
  const s = n.replace(/[“”"«»]/g, '').replace(/\s+/g, ' ').replace(/[.\s]+$/, '').trim();
  if (!s || s.length > BIB.limites.nom || /[<>\u2013\u2014]/.test(s)) return null;
  return s;
}

/* ---------- analyse d'une ligne de mouvement ---------- */
function analyserLigne(brut) {
  let l = brut.trim().replace(/^[•·*\-]\s*/, '').replace(/^(buy[- ]in|cash[- ]out)\s*:\s*/i, '');
  l = l.replace(/^min(?:ute)?\.?\s*\d+\s*[|:]?\s*/i, '').replace(/^(odd|even)\s*min(?:ute)?s?\.?\s*[|:]?\s*/i, '');
  let kg;
  const ch = CHARGE.exec(l);
  if (ch) {
    const a = nombre(ch[1]); const b = ch[2] !== undefined ? nombre(ch[2]) : a;
    kg = versKg(Math.max(a, b), ch[3].replace(/s$/i, '').replace(/^#$/, 'lb'));
    l = (l.slice(0, ch.index) + ' ' + l.slice(ch.index + ch[0].length));
  }
  const dist = /\((\d[\d,.]*)\s*-?\s*(m|meters?|ft)\)/i.exec(l);
  l = l.replace(/\([^)]*\)/g, ' ').replace(/\s+/g, ' ').trim();
  if (dist && !/^\d/.test(l) && !/^max/i.test(l)) l = dist[1] + ' ' + dist[2] + ' ' + l;
  let q = null, unite = 'reps', nom = l, m;
  if ((m = /^(\d*:\d\d)\s+(?:of\s+)?(.+)$/i.exec(l))) { q = secondes(m[1]); unite = 's'; nom = m[2]; }
  else if ((m = /^max(?:imum)?[\s-]*(rep|reps|calories?|cals?)?\s*(.+)$/i.exec(l))) { q = 'max'; nom = m[2]; if (/cal/i.test(m[1] || '') || /cal/i.test(nom)) unite = 'cal'; }
  else if ((m = /^(run|row|bike|ski|sprint|swim)\s+(\d[\d,.]*)\s*(m|meters?|metres?|cal|calories|ft|feet|miles?|km)\b/i.exec(l))) {
    q = nombre(m[2]); unite = m[3]; nom = m[1];
  } else if ((m = /^(\d[\d,.]*)(?:\s*\/\s*(\d[\d,.]*))?\s*(?:-\s*)?(m|meters?|metres?|cals?|calories?|ft|feet|miles?|km|sec|seconds|s)?\b[\s-]*(.+)$/i.exec(l))) {
    q = Math.max(nombre(m[1]), m[2] !== undefined ? nombre(m[2]) : 0); unite = m[3] || 'reps'; nom = m[4];
  } else if ((m = /^(.+?),\s*(\d+)(?:\s*reps?)?$/i.exec(l))) { q = nombre(m[2]); nom = m[1]; }
  unite = unite.toLowerCase();
  if (/^(m|meters?|metres?)$/.test(unite)) unite = 'm';
  else if (/^(cals?|calories?)$/.test(unite)) unite = 'cal';
  else if (/^(ft|feet)$/.test(unite)) { q = Math.round(q * 0.3048); unite = 'm'; }
  else if (/^miles?$/.test(unite)) { q = Math.round(q * 1609); unite = 'm'; }
  else if (unite === 'km') { q = Math.round(q * 1000); unite = 'm'; }
  else if (/^(sec|seconds|s)$/.test(unite)) unite = 's';
  if (/calorie|\bcals?\b/i.test(nom) && unite === 'reps' && typeof q === 'number') unite = 'cal';
  return { nom: nom.toLowerCase().replace(/[,;.:]+$/, '').trim(), q: q, unite: unite, kg: kg };
}

/* nom lu vers créneau de la bibliothèque, ou motif d'exclusion */
function resoudre(lu, stats) {
  const n = lu.nom;
  for (const ex of EXCLUSIONS) if (ex.re.test(n)) return { exclu: 'mouvement exclu : ' + ex.cle };
  for (const r of REMPLACEMENTS) {
    if (!r.re.test(n)) continue;
    let nom = r.vers, q = lu.q, unite = lu.unite, kg;
    if (r.fente) {
      if (unite === 'm') return { exclu: 'fente marchée en distance' };
      const auTemps = unite === 's';
      const charge = lu.kg !== undefined || /\b(db|dumbbell|kb|kettlebell|goblet|front[- ]rack|overhead|barbell|weighted)\b/.test(n);
      if (charge) {
        nom = 'Goblet squat'; q = typeof q === 'number' && !auTemps ? Math.ceil(q / 2) : q;
        kg = lu.kg !== undefined && /\b(db|dumbbell|kb|kettlebell|goblet)\b/.test(n) ? lu.kg : 24;
      } else nom = 'Air squat';
    } else if (r.navette) {
      nom = 'Course';
      if (unite !== 'm' && typeof q === 'number') q = Math.max(10, Math.round(q * 15 / 10) * 10);
      unite = 'm';
    } else if (r.machine) {
      nom = unite === 'cal' || q === 'max' ? 'Rameur (calories)' : 'Rameur';
      if (q === 'max') unite = 'cal';
    } else if (r.metres) {
      if (typeof q === 'number') q = Math.max(1, Math.round(q));
      unite = 'reps';
    } else {
      /* les ratios portent sur des répétitions : une durée (station au temps) reste la même */
      if (typeof q === 'number' && r.q && unite !== 's') q = r.q(q);
      if (r.kg !== undefined) kg = r.kg;
      else if (r.memeCharge) kg = lu.kg;
      if (unite !== 's' && unite !== 'reps' && !r.memeCharge) unite = 'reps';
    }
    stats.remplacements[r.cle] = (stats.remplacements[r.cle] || 0) + 1;
    const res = creer(nom, q, unite, kg, true);
    res.cle = r.cle;
    return res;
  }
  for (const a of ALIAS) {
    if (!a[0].test(n)) continue;
    let nom = a[1];
    if (nom === 'Rameur' && lu.unite === 'cal') nom = 'Rameur (calories)';
    if (nom === 'Air bike (calories)' && lu.unite === 'm') return { exclu: 'bike en mètres' };
    return creer(nom, lu.q, lu.unite, lu.kg, false);
  }
  return { inconnu: n };
}
function creer(nom, q, unite, kg, remplace) {
  const m = BIB.parNom(nom);
  if (!m) return { inconnu: nom };
  if (unite === 'reps' && m.unite !== 'reps' && typeof q === 'number') unite = m.unite;
  const c = { mouvement: nom, quantite: q, unite: unite };
  let defaut = false;
  if (kg !== undefined && m.rx !== undefined) c.kg = kg;
  else if (m.rx !== undefined && kg === undefined) { c.kg = m.rx; defaut = true; }
  return { creneau: c, remplace: remplace, defaut: defaut };
}

/* ---------- en-tête et format ---------- */
function estEntete(l) {
  const k = l.toLowerCase().trim();
  if (/^\d+(-\d+)+(\s+reps?)?(\s+for time)?(\s+of)?:?$/.test(k)) return true;
  if (k.endsWith(':') && /for time|for reps|for load|for calories|rounds?|amrap|emom|every|clock|as many|max rounds|sets|reps|minutes|tabata|intervals?/.test(k)) return true;
  if (/^(for time|amrap|emom|as many|every|against|on an? \d)/.test(k)) return true;
  return false;
}
function lireEntete(lignes) {
  const h = lignes.join(' ').toLowerCase();
  const i = {};
  let m;
  if ((m = /(\d+)\s+rounds?/.exec(h))) i.rounds = +m[1];
  if ((m = /emom\s*(\d+)/.exec(h) || /every minute on the minute for (\d+)/.exec(h))) i.emom = +m[1];
  if ((m = /amrap\s*(?:in\s*)?(\d+)/.exec(h) || /as many (?:rounds|reps)[^.]*? in (\d+)/.exec(h) || /max rounds in (\d+)/.exec(h))) i.amrap = +m[1];
  if ((m = /(\d+)\s*x\s*amrap\s*(\d+)/.exec(h))) { i.amrap = +m[2]; i.rounds = +m[1]; }
  if ((m = /every\s+(\d*:\d\d)\s*(?:min(?:ute)?s?\s*)?(?:for|x)\s*(\d+)\s*(?:rounds|sets)/.exec(h))) { i.every = secondes(m[1]); i.rounds = +m[2]; }
  else if ((m = /every\s+(\d*:\d\d)\s*for\s*(\d+):00/.exec(h))) { i.every = secondes(m[1]); i.rounds = Math.round(+m[2] * 60 / secondes(m[1])); }
  else if ((m = /(\d+)\s*x\s*(\d*:\d\d)\s*rounds/.exec(h))) { i.every = secondes(m[2]); i.rounds = +m[1]; }
  if ((m = /(?:on an?|against an?) (\d+):(\d\d)(?: running)? clock/.exec(h))) i.clock = +m[1] * 60 + +m[2];
  if ((m = /(?:^|\s)(\d+(?:-\d+){1,})(?:\s|:|$)/.exec(h))) i.echelle = m[1].split('-').map(Number);
  if (/for time/.test(h)) i.forTime = true;
  if (/for reps|for calories|for max/.test(h)) i.forReps = true;
  if (/for load|build to|heavy/.test(h)) i.force = true;
  if (/tabata/.test(h)) i.tabata = true;
  return i;
}

/* ---------- une entrée vers un WOD ou un motif ---------- */
function construireWod(e, cls, stats) {
  stats.reglesCharge = stats.reglesCharge || {};
  const corps = [], notes = [];
  for (const brut of e.lignes) {
    const s = brut.trim();
    if (!s) continue;
    if (/goal|^>>|^score|^time:/i.test(s)) break;
    if (/^[–—]/.test(s)) { notes.push(s.replace(/^[–—]\s*/, '').toLowerCase()); continue; }
    corps.push(s);
  }
  if (!corps.length) return { motif: 'sans mouvement' };
  const tout = (corps.join(' ') + ' ' + notes.join(' ') + ' ' + e.titre).toLowerCase();
  if (/partner|\bteams?\b|synchro|\brelay|relais|together|split (the )?reps|you go,? i go|\bygig\b|in pairs|with a buddy|\bshare\b/.test(tout)) return { motif: 'partner, team, synchro ou relais' };
  if (cls.multi) return { motif: 'plusieurs parties' };
  const entete = [];
  let i = 0;
  while (i < corps.length && i < 3 && estEntete(corps[i])) entete.push(corps[i++]);
  const lignes = [];
  let capCorps;
  const lignesSexe = notes.filter(function (n) { return n.indexOf('♂') >= 0; });
  for (; i < corps.length; i++) {
    const l = corps[i];
    const lc = l.toLowerCase().replace(/^[•·*\-]\s*/, '');
    if (/^(part\s*\d|then\b|followed by|rest .* then)/i.test(lc) || (estEntete(l) && lignes.length)) return { motif: 'plusieurs parties' };
    if (/^\d*:\d\d\s*-\s*\d*:\d\d/.test(lc)) break;
    let mc;
    if ((mc = /^(?:time cap|ct)\s*:?\s*(\d+)(?::(\d\d))?\s*(?:min|minutes|'|$)/.exec(lc))) { capCorps = +mc[1] * 60 + (mc[2] ? +mc[2] : 0); continue; }
    if (/^(?:time cap|ct)\b/.test(lc) || /https?:/.test(lc)) break;
    if (/^cal$/.test(lc)) continue;
    if (/^[♀♂]/.test(lc)) { lignesSexe.push(l); continue; }
    if (/^rest\b|^\d+\s*minutes? of rest/.test(lc)) { lignes.push(l); continue; }
    if (/\betc\b|…/.test(lc)) return { motif: 'format non reconnu' };
    if (lignes.length && /\.$/.test(lc)) break;
    if (lignes.length && /:$/.test(lc)) return { motif: 'plusieurs parties' };
    lignes.push(l);
  }
  const info = lireEntete(entete.length ? entete : corps.slice(0, 1));
  if (info.tabata) return { motif: 'format non reconnu' };
  if (info.force && !info.forTime && !info.amrap && !info.clock) return { motif: 'série de force' };
  let repos, cap;
  notes.forEach(function (n) {
    let m;
    if ((m = /rest\s+(\d*:\d\d)/.exec(n)) && repos === undefined) repos = secondes(m[1]);
    if ((m = /(\d+):00 time cap|time cap[^0-9]*(\d+)/.exec(n)) && cap === undefined) cap = (+(m[1] || m[2])) * 60;
  });
  const creneaux = [];
  let station = 0, remplace = false;
  const defauts = [], cles = [];
  for (const l of lignes) {
    if (/^rest\b|^\d+\s*minutes? of rest/i.test(l.replace(/^[•·*\-]\s*/, ''))) {
      const r = /(\d*:\d\d)/.exec(l) || /(\d+)\s*min/i.exec(l);
      if (r) creneaux.push({ repos: r[1].indexOf(':') >= 0 ? secondes(r[1]) : +r[1] * 60 });
      continue;
    }
    let ajoute = false;
    for (const morceau of l.split(/\s\+\s|\s+and then\s+/i)) {
      if (!morceau.trim()) continue;
      const lu = analyserLigne(morceau);
      if (!lu.nom) continue;
      if (/^rest\b/.test(lu.nom)) { if (lu.unite === 's' && lu.q > 0) creneaux.push({ repos: lu.q }); continue; }
      const res = resoudre(lu, stats);
      if (res.exclu) return { motif: res.exclu };
      if (res.inconnu) { stats.inconnus[res.inconnu] = (stats.inconnus[res.inconnu] || 0) + 1; return { motif: 'mouvement hors bibliothèque' }; }
      if (res.remplace) remplace = true;
      res.creneau._defaut = res.defaut;
      if (res.cle) cles.push(res.cle);
      res.creneau.station = station;
      creneaux.push(res.creneau); ajoute = true;
    }
    if (ajoute) station++;
  }
  const mvts = creneaux.filter(function (c) { return c.mouvement; });
  const materielDe = function (c) { return BIB.parNom(c.mouvement).materiel; };
  mvts.forEach(function (c) {
    if (!c._defaut) return;
    const meme = mvts.find(function (d) { return d !== c && d.mouvement === c.mouvement && !d._defaut && d.kg !== undefined; });
    if (meme) { c.kg = meme.kg; c._defaut = false; ajouter(stats.reglesCharge, 'même mouvement'); }
  });
  const homme = chargesHomme(lignesSexe);
  mvts.forEach(function (c) {
    if (!c._defaut) return;
    const genre = ['barre', 'kettlebell', 'halteres'].find(function (g) { return materielDe(c).indexOf(g) >= 0 && homme[g] !== undefined; });
    if (genre) { c.kg = homme[genre]; c._defaut = false; ajouter(stats.reglesCharge, 'ligne femme/homme'); }
  });
  if (notes.some(function (n) { return /same (bar|barbell|load|weight)|m[eê]me barre/.test(n); })) {
    const barre = mvts.find(function (d) { return !d._defaut && d.kg !== undefined && materielDe(d).indexOf('barre') >= 0; });
    if (barre) mvts.forEach(function (c) {
      if (c._defaut && materielDe(c).indexOf('barre') >= 0) { c.kg = barre.kg; c._defaut = false; ajouter(stats.reglesCharge, 'même barre'); }
    });
  }

  if (!mvts.length) return { motif: 'sans mouvement' };
  if (info.echelle) mvts.forEach(function (c) { if (c.quantite === null) { c.quantite = 'echelle'; c.unite = BIB.parNom(c.mouvement).unite; } });
  if ((info.amrap || info.clock) && mvts.length === 1 && mvts[0].quantite === null) mvts[0].quantite = 'max';
  if (mvts.some(function (c) { return c.quantite === null || (typeof c.quantite === 'number' && !isFinite(c.quantite)); })) return { motif: 'quantité absente' };
  const stationsMin = mvts.length >= 2 && mvts.every(function (c) { return c.unite === 's' && c.quantite === 60; });
  let format, type;
  if (info.emom || stationsMin) { format = 'emom'; type = stationsMin ? 'stations_max' : 'stations'; }
  else if (info.every) { format = 'every_x'; type = 'intervalles'; }
  else if (info.amrap) { format = 'amrap'; type = 'amrap'; }
  else if (info.clock && mvts.some(function (c) { return c.quantite === 'max'; })) { format = 'amrap'; type = 'horloge_max'; }
  else if (info.clock) { format = 'for_time'; type = 'horloge'; }
  else if (info.forTime || info.echelle) { format = 'for_time'; type = info.echelle ? 'echelle' : (info.rounds > 1 ? 'rounds' : 'simple'); }
  else if (info.forReps || repos) { format = 'every_x'; type = 'fenetres'; }
  else return { motif: 'format non reconnu' };
  if (format === 'every_x' && type === 'fenetres' && mvts.length === 1 && mvts[0].unite === 's') return { motif: 'format non reconnu' };
  /* garde-fou, après les contrôles de structure : il ne compte que des WODs qui seraient gardés */
  if (mvts.some(function (c) { return c._defaut && estLourd(c.mouvement); })) return { motif: 'charge manquante sur un mouvement lourd' };
  mvts.forEach(function (c) { if (c._defaut) defauts.push(c.mouvement); });
  const w = { categorie: cls.categorie, format: format, type: type };
  if (info.rounds && (type !== 'simple')) w.rounds = info.rounds;
  if (format === 'amrap' && type === 'amrap') w.minutes = info.amrap;
  if (format === 'emom') w.minutes = stationsMin ? mvts.length * (info.rounds || 1) : info.emom;
  if (format === 'every_x' && type === 'intervalles') w.intervalle = info.every;
  if (info.clock) w.horloge = info.clock;
  if (type === 'echelle') w.echelle = info.echelle;
  if (repos) w.repos = repos;
  if (cap || capCorps) w.cap = cap || capCorps;
  w.creneaux = creneaux.map(function (c) {
    if (c.repos !== undefined) return c;
    const o = { mouvement: c.mouvement, quantite: c.quantite, unite: c.unite };
    if (c.kg !== undefined) o.kg = c.kg;
    if (format === 'emom') o.station = c.station;
    return o;
  });
  return { wod: w, remplace: remplace, defauts: defauts, remplacements: cles };
}

function signature(w) {
  const o = {};
  Object.keys(w).forEach(function (k) { if (k !== 'id' && k !== 'nom' && k !== 'categorie') o[k] = w[k]; });
  return JSON.stringify(o);
}
function ajouter(t, k, n) { t[k] = (t[k] || 0) + (n || 1); }

function construire(texte) {
  /* chargesParDefaut : créneaux gardés dont la charge vient de la bibliothèque, faute de charge dans le fichier */
  const stats = { entrees: 0, titres: {}, hors: {}, ecartes: {}, remplacements: {}, perdentNom: 0, inconnus: {}, chargesParDefaut: {}, reglesCharge: {} };
  const defautsGardes = [], remplacesGardes = [];
  const entrees = decouper(texte);
  stats.entrees = entrees.length;
  const gardes = [];
  const vus = {};
  entrees.forEach(function (e) {
    const cls = classerTitre(e.titre);
    ajouter(stats.titres, cls.hors ? 'hors périmètre' : cls.categorie);
    if (cls.hors) { ajouter(stats.hors, cls.hors); return; }
    const r = construireWod(e, cls, stats);
    if (r.motif) { ajouter(stats.ecartes, r.motif); return; }
    const w = r.wod;
    if (cls.nom && (cls.categorie === 'nomme' || cls.categorie === 'competition')) {
      if (r.remplace) { stats.perdentNom++; w.categorie = 'wod'; }
      else {
        const nom = nomCourt(cls.nom);
        if (nom) w.nom = nom; else w.categorie = 'wod';
      }
    } else if (w.categorie !== 'competitor') w.categorie = 'wod';
    const ordre = ['nom', 'categorie', 'format', 'type', 'rounds', 'minutes', 'intervalle', 'horloge', 'repos', 'cap', 'echelle', 'creneaux'];
    const propre = { id: 'w0000' };
    ordre.forEach(function (k) { if (w[k] !== undefined) propre[k] = w[k]; });
    const v = BIB.valider({ version: 1, wods: [propre] });
    if (!v.ok) {
      ajouter(stats.ecartes, /plus de 30 minutes/.test(v.erreurs.join(' ')) ? 'plus de 30 minutes' : 'hors limites');
      return;
    }
    const sig = signature(propre);
    if (vus[sig] !== undefined) {
      const autre = gardes[vus[sig]];
      if (!autre.nom && propre.nom) { gardes[vus[sig]] = propre; defautsGardes[vus[sig]] = r.defauts; remplacesGardes[vus[sig]] = r.remplacements; }
      ajouter(stats.ecartes, 'doublon');
      return;
    }
    vus[sig] = gardes.length;
    gardes.push(propre);
    defautsGardes.push(r.defauts);
    remplacesGardes.push(r.remplacements);
  });
  gardes.forEach(function (w, i) { w.id = 'w' + String(i + 1).padStart(4, '0'); });
  const catalogue = { version: 1, wods: gardes };
  defautsGardes.forEach(function (liste) { liste.forEach(function (n) { ajouter(stats.chargesParDefaut, n); }); });
  /* defauts : pour chaque WOD gardé, les mouvements dont la charge vient de la bibliothèque (jamais écrit) */
  return { catalogue: catalogue, stats: stats, defauts: defautsGardes, remplacements: remplacesGardes };
}

function rapport(stats, catalogue) {
  const out = [];
  const par = function (f) { const t = {}; catalogue.wods.forEach(function (w) { ajouter(t, f(w)); }); return t; };
  out.push('entrées du fichier : ' + stats.entrees);
  out.push('titres : ' + JSON.stringify(stats.titres));
  out.push('hors périmètre : ' + JSON.stringify(stats.hors));
  out.push('écartés : ' + JSON.stringify(stats.ecartes));
  out.push('WODs gardés : ' + catalogue.wods.length);
  out.push('par catégorie : ' + JSON.stringify(par(function (w) { return w.categorie; })));
  out.push('par format : ' + JSON.stringify(par(function (w) { return w.format; })));
  out.push('par format et type : ' + JSON.stringify(par(function (w) { return w.format + ' / ' + w.type; })));
  out.push('remplacements appliqués (créneaux) : ' + JSON.stringify(stats.remplacements));
  out.push('WODs nommés ou de compétition qui perdent leur nom : ' + stats.perdentNom);
  out.push('charges retrouvées dans le WOD (créneaux, par règle) : ' + JSON.stringify(stats.reglesCharge));
  out.push('charges prises dans la bibliothèque faute de charge dans le fichier (créneaux, mouvements légers) : ' + JSON.stringify(stats.chargesParDefaut));
  return out.join('\n');
}

if (require.main === module) {
  const args = process.argv.slice(2).filter(function (a) { return !a.startsWith('--'); });
  const inconnus = process.argv.indexOf('--inconnus') >= 0;
  if (args.length !== 2) { console.error('Usage : node outils/construire-catalogue-wod.js <programme .txt> <catalogue .json>'); process.exit(2); }
  let dossier;
  try { dossier = dossierAutorise(); } catch (e) { console.error(e.message); process.exit(2); }
  if (estLien(args[0]) || estLien(args[1])) { console.error('Refus : le programme et le catalogue ne peuvent pas être des liens symboliques.'); process.exit(3); }
  const entree = reel(args[0]), sortie = reel(args[1]);
  if (!dansDossier(entree, dossier)) { console.error('Refus : le programme doit être dans le dossier privé WOD.'); process.exit(3); }
  if (!dansDossier(sortie, dossier) || !/\.json$/i.test(sortie)) { console.error('Refus : le catalogue ne s’écrit que dans le dossier privé WOD, en .json.'); process.exit(3); }
  const res = construire(fs.readFileSync(entree, 'utf8'));
  const v = BIB.valider(res.catalogue);
  if (!v.ok) { console.error('Catalogue invalide, rien n’est écrit : ' + v.erreurs.slice(0, 5).join(' ; ')); process.exit(4); }
  const json = '{"version":1,"wods":[\n' + res.catalogue.wods.map(function (w) { return JSON.stringify(w); }).join(',\n') + '\n]}\n';
  if (json.length > BIB.limites.octets) { console.error('Catalogue trop gros pour l’import, rien n’est écrit.'); process.exit(4); }
  fs.writeFileSync(sortie, json, 'utf8');
  console.log(rapport(res.stats, res.catalogue));
  console.log('taille : ' + Buffer.byteLength(json) + ' octets');
  if (inconnus) {
    Object.keys(res.stats.inconnus).sort(function (a, b) { return res.stats.inconnus[b] - res.stats.inconnus[a]; })
      .forEach(function (k) { console.error('inconnu ' + res.stats.inconnus[k] + ' : ' + k); });
  }
}

module.exports = { estLourd: estLourd, chargesHomme: chargesHomme, construire: construire, decouper: decouper, classerTitre: classerTitre, construireWod: construireWod, REMPLACEMENTS: REMPLACEMENTS, EXCLUSIONS: EXCLUSIONS, ALIAS: ALIAS, dossierAutorise: dossierAutorise };
