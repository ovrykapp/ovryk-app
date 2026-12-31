/* Ovryk : bibliothèque du module WOD (lot 20). Fichier statique, chargé par une balise script dans l'app
   et lu par outils/construire-catalogue-wod.js ; précaché par sw.js ; jamais écrit dans localStorage.
   Contenu : mouvements génériques, estimation du temps et validation stricte d'un catalogue importé.
   Aucun WOD ici : le catalogue est privé, construit hors dépôt puis importé dans l'app.
   Un nom de mouvement est une clé exacte : le catalogue ne peut citer que les noms de cette liste. */
(function (racine) {
  'use strict';

  var MATERIEL = [
    { id: 'barre', nom: 'Barre' }, { id: 'halteres', nom: 'Haltères' }, { id: 'kettlebell', nom: 'Kettlebell' },
    { id: 'traction', nom: 'Barre de traction' }, { id: 'corde', nom: 'Corde à sauter' }, { id: 'course', nom: 'Course' },
    { id: 'rameur', nom: 'Rameur' }, { id: 'box', nom: 'Box' }, { id: 'airbike', nom: 'Air bike' }
  ];
  var FAMILLES = ['squat', 'hinge', 'tirage', 'poussee', 'cardio', 'gainage', 'portage'];
  var MODALITES = ['mixed', 'weightlifting', 'gymnastics', 'bodyweight'];
  var PARTIES = ['haut', 'bas', 'abdos', 'corps'];
  var FORMATS = ['for_time', 'amrap', 'emom', 'every_x'];
  var TYPES = {
    for_time: ['simple', 'rounds', 'echelle', 'horloge'],
    amrap: ['amrap', 'horloge_max'],
    emom: ['stations', 'stations_max'],
    every_x: ['intervalles', 'fenetres']
  };
  var CATEGORIES = ['wod', 'competitor', 'nomme', 'competition'];
  var UNITES = ['reps', 'm', 'cal', 's'];

  /* [nom exact, famille, matériel, modalité, partie, unité, secondes par unité, charge Rx homme en kg] */
  var M = [
    ['Air squat', 'squat', [], 'bodyweight', 'bas', 'reps', 2.0],
    ['Front squat', 'squat', ['barre'], 'weightlifting', 'bas', 'reps', 3.6, 52],
    ['Back squat', 'squat', ['barre'], 'weightlifting', 'bas', 'reps', 3.6, 61],
    ['Overhead squat', 'squat', ['barre'], 'weightlifting', 'corps', 'reps', 4.0, 43],
    ['Thruster', 'squat', ['barre'], 'weightlifting', 'corps', 'reps', 3.5, 43],
    ['Thruster aux haltères', 'squat', ['halteres'], 'weightlifting', 'corps', 'reps', 3.5, 22.5],
    ['Thruster à un haltère', 'squat', ['halteres'], 'weightlifting', 'corps', 'reps', 3.0, 10],
    ['Goblet squat', 'squat', ['kettlebell'], 'weightlifting', 'bas', 'reps', 3.0, 24],
    ['Fente en front rack', 'squat', ['barre'], 'weightlifting', 'bas', 'reps', 3.0, 43],
    ['Fente aux haltères', 'squat', ['halteres'], 'weightlifting', 'bas', 'reps', 2.8, 22.5],
    ['Fente goblet', 'squat', ['kettlebell'], 'weightlifting', 'bas', 'reps', 2.8, 24],
    ['Squat sur une jambe', 'squat', [], 'gymnastics', 'bas', 'reps', 3.5],
    ['Step-up sur box', 'squat', ['box'], 'bodyweight', 'bas', 'reps', 2.8],
    ['Step-up sur box avec haltères', 'squat', ['box', 'halteres'], 'weightlifting', 'bas', 'reps', 3.2, 22.5],
    ['Box step-over', 'squat', ['box'], 'bodyweight', 'bas', 'reps', 3.0],
    ['Box step-over avec haltères', 'squat', ['box', 'halteres'], 'weightlifting', 'bas', 'reps', 3.4, 22.5],

    ['Deadlift', 'hinge', ['barre'], 'weightlifting', 'corps', 'reps', 3.2, 102],
    ['Sumo deadlift', 'hinge', ['barre'], 'weightlifting', 'corps', 'reps', 3.2, 102],
    ['Clean', 'hinge', ['barre'], 'weightlifting', 'corps', 'reps', 4.5, 61],
    ['Power clean', 'hinge', ['barre'], 'weightlifting', 'corps', 'reps', 4.0, 61],
    ['Hang power clean', 'hinge', ['barre'], 'weightlifting', 'corps', 'reps', 3.6, 61],
    ['Squat clean', 'hinge', ['barre'], 'weightlifting', 'corps', 'reps', 4.5, 61],
    ['Hang squat clean', 'hinge', ['barre'], 'weightlifting', 'corps', 'reps', 4.3, 61],
    ['Clean and jerk', 'hinge', ['barre'], 'weightlifting', 'corps', 'reps', 5.0, 61],
    ['Snatch', 'hinge', ['barre'], 'weightlifting', 'corps', 'reps', 4.8, 43],
    ['Power snatch', 'hinge', ['barre'], 'weightlifting', 'corps', 'reps', 4.0, 43],
    ['Hang power snatch', 'hinge', ['barre'], 'weightlifting', 'corps', 'reps', 3.8, 43],
    ['Squat snatch', 'hinge', ['barre'], 'weightlifting', 'corps', 'reps', 4.8, 43],
    ['Cluster', 'hinge', ['barre'], 'weightlifting', 'corps', 'reps', 5.0, 43],
    ['Kettlebell swing', 'hinge', ['kettlebell'], 'weightlifting', 'corps', 'reps', 2.4, 24],
    ['Snatch au kettlebell', 'hinge', ['kettlebell'], 'weightlifting', 'corps', 'reps', 3.0, 24],
    ['Clean au kettlebell', 'hinge', ['kettlebell'], 'weightlifting', 'corps', 'reps', 3.0, 24],
    ['Snatch à l’haltère', 'hinge', ['halteres'], 'weightlifting', 'corps', 'reps', 2.8, 22.5],
    ['Hang snatch à l’haltère', 'hinge', ['halteres'], 'weightlifting', 'corps', 'reps', 2.7, 22.5],
    ['Clean aux haltères', 'hinge', ['halteres'], 'weightlifting', 'corps', 'reps', 3.2, 22.5],
    ['Hang clean aux haltères', 'hinge', ['halteres'], 'weightlifting', 'corps', 'reps', 3.0, 22.5],
    ['Clean and jerk aux haltères', 'hinge', ['halteres'], 'weightlifting', 'corps', 'reps', 4.0, 22.5],
    ['Deadlift aux haltères', 'hinge', ['halteres'], 'weightlifting', 'corps', 'reps', 2.6, 22.5],
    ['Devil press', 'hinge', ['halteres'], 'weightlifting', 'corps', 'reps', 6.0, 22.5],
    ['Burpee deadlift aux haltères', 'hinge', ['halteres'], 'mixed', 'corps', 'reps', 5.0, 22.5],

    ['Traction', 'tirage', ['traction'], 'gymnastics', 'haut', 'reps', 2.6],
    ['Traction stricte', 'tirage', ['traction'], 'gymnastics', 'haut', 'reps', 4.0],
    ['Burpee traction', 'tirage', ['traction'], 'gymnastics', 'corps', 'reps', 6.0],
    ['Rowing à l’haltère', 'tirage', ['halteres'], 'weightlifting', 'haut', 'reps', 2.5, 22.5],
    ['Renegade row', 'tirage', ['halteres'], 'weightlifting', 'corps', 'reps', 3.5, 15],

    ['Pompe', 'poussee', [], 'bodyweight', 'haut', 'reps', 2.4],
    ['Pompe mains décollées', 'poussee', [], 'bodyweight', 'haut', 'reps', 3.0],
    ['Push press', 'poussee', ['barre'], 'weightlifting', 'haut', 'reps', 3.0, 52],
    ['Strict press', 'poussee', ['barre'], 'weightlifting', 'haut', 'reps', 3.2, 43],
    ['Push jerk', 'poussee', ['barre'], 'weightlifting', 'haut', 'reps', 3.2, 61],
    ['Split jerk', 'poussee', ['barre'], 'weightlifting', 'haut', 'reps', 3.5, 61],
    ['Shoulder-to-overhead', 'poussee', ['barre'], 'weightlifting', 'haut', 'reps', 3.2, 52],
    ['Push press aux haltères', 'poussee', ['halteres'], 'weightlifting', 'haut', 'reps', 2.8, 22.5],
    ['Push jerk aux haltères', 'poussee', ['halteres'], 'weightlifting', 'haut', 'reps', 2.8, 22.5],
    ['Strict press aux haltères', 'poussee', ['halteres'], 'weightlifting', 'haut', 'reps', 3.0, 22.5],
    ['Développé au kettlebell', 'poussee', ['kettlebell'], 'weightlifting', 'haut', 'reps', 2.8, 20],

    ['Course', 'cardio', ['course'], 'mixed', 'bas', 'm', 0.27],
    ['Rameur', 'cardio', ['rameur'], 'mixed', 'corps', 'm', 0.22],
    ['Rameur (calories)', 'cardio', ['rameur'], 'mixed', 'corps', 'cal', 3.6],
    ['Air bike (calories)', 'cardio', ['airbike'], 'mixed', 'corps', 'cal', 3.0],
    ['Corde à sauter', 'cardio', ['corde'], 'mixed', 'bas', 'reps', 0.5],
    ['Burpee', 'cardio', [], 'bodyweight', 'corps', 'reps', 4.2],
    ['Burpee face à la barre', 'cardio', ['barre'], 'bodyweight', 'corps', 'reps', 5.0],
    ['Burpee latéral par-dessus la barre', 'cardio', ['barre'], 'bodyweight', 'corps', 'reps', 5.2],
    ['Burpee par-dessus le rameur', 'cardio', ['rameur'], 'bodyweight', 'corps', 'reps', 5.5],
    ['Burpee par-dessus l’haltère', 'cardio', ['halteres'], 'bodyweight', 'corps', 'reps', 4.8],
    ['Burpee box jump-over', 'cardio', ['box'], 'bodyweight', 'corps', 'reps', 6.5],
    ['Box jump', 'cardio', ['box'], 'bodyweight', 'bas', 'reps', 3.2],
    ['Box jump-over', 'cardio', ['box'], 'bodyweight', 'bas', 'reps', 3.6],
    ['Saut latéral par-dessus la barre', 'cardio', ['barre'], 'bodyweight', 'bas', 'reps', 1.2],
    ['Jumping jack', 'cardio', [], 'bodyweight', 'corps', 'reps', 1.0],
    ['Mountain climber', 'cardio', [], 'bodyweight', 'corps', 'reps', 0.8],

    ['Sit-up', 'gainage', [], 'bodyweight', 'abdos', 'reps', 2.3],
    ['V-up', 'gainage', [], 'bodyweight', 'abdos', 'reps', 2.5],
    ['Hollow rock', 'gainage', [], 'bodyweight', 'abdos', 'reps', 1.2],
    ['Hollow hold', 'gainage', [], 'bodyweight', 'abdos', 's', 1.0],
    ['Planche', 'gainage', [], 'bodyweight', 'abdos', 's', 1.0],
    ['Genoux aux coudes', 'gainage', ['traction'], 'gymnastics', 'abdos', 'reps', 3.0],
    ['Russian twist', 'gainage', ['kettlebell'], 'weightlifting', 'abdos', 'reps', 1.2, 16],

    ['Farmer carry au kettlebell', 'portage', ['kettlebell'], 'weightlifting', 'corps', 'm', 0.6, 24],
    ['Farmer carry aux haltères', 'portage', ['halteres'], 'weightlifting', 'corps', 'm', 0.6, 22.5],
    ['Portage d’un haltère au-dessus de la tête', 'portage', ['halteres'], 'weightlifting', 'haut', 'm', 0.7, 22.5],
    ['Portage en front rack au kettlebell', 'portage', ['kettlebell'], 'weightlifting', 'corps', 'm', 0.65, 24]
  ];
  var MOUVEMENTS = M.map(function (r) {
    var m = { nom: r[0], famille: r[1], materiel: r[2], modalite: r[3], partie: r[4], unite: r[5], sec: r[6] };
    if (r[7] !== undefined) m.rx = r[7];
    return m;
  });
  var PAR_NOM = {};
  MOUVEMENTS.forEach(function (m) { PAR_NOM[m.nom] = m; });

  /* estimation du temps : secondes par unité, transitions, coefficient de calibrage ; un créneau « max »
     compte 60 s ; au-delà de dureeMax un WOD n'entre pas dans le catalogue. */
  var TEMPS = { transitionCreneau: 8, transitionRound: 10, coefficient: 0.97, creneauMax: 60, dureeMax: 1800 };

  /* limites de l'import (l'app refuse tout fichier qui les dépasse) */
  var LIMITES = {
    octets: 524288, wods: 1000, creneaux: 20, nom: 40, echelle: 20,
    rounds: [1, 100], minutes: [1, 60], intervalle: [10, 900], horloge: [60, 3600], repos: [5, 900], cap: [60, 3600],
    echelon: [1, 1000], station: [0, 19], kg: [0.5, 300],
    quantite: { reps: [1, 1000], m: [1, 10000], cal: [1, 500], s: [1, 3600] }
  };

  function creneauSec(c, echelon) {
    if (c.repos !== undefined) return c.repos;
    var q = c.quantite;
    if (q === 'echelle') q = echelon;
    if (q === 'max') return TEMPS.creneauMax;
    if (c.unite === 's') return q;
    return q * PAR_NOM[c.mouvement].sec + TEMPS.transitionCreneau;
  }

  /* lot 22, correctif v232 (décisions de Ruben, 2026-12-29), utilisé par l'estimation (et par le chrono intégré, retiré en v242) :
     - EMOM : repos entre deux rounds = le repos du WOD, sinon la somme de ses créneaux de repos ; jamais
       après le dernier round ;
     - every X « fenêtres » : les créneaux de repos qui terminent un round ne sont pas faits après le dernier. */
  function reposEntreRounds(w) {
    if (w.format === 'emom' && w.repos === undefined) {
      return w.creneaux.reduce(function (s, c) { return s + (c.repos !== undefined ? c.repos : 0); }, 0);
    }
    return w.repos || 0;
  }
  function reposFinal(w) {
    var t = 0;
    for (var i = w.creneaux.length - 1; i >= 0 && w.creneaux[i].repos !== undefined; i--) t += w.creneaux[i].repos;
    return t;
  }

  /* durée estimée en secondes d'un WOD (structure du catalogue) */
  function estimer(w) {
    var r = w.rounds || 1;
    var somme = function (echelon) {
      return w.creneaux.reduce(function (s, c) { return s + creneauSec(c, echelon); }, 0);
    };
    if (w.format === 'amrap' && w.type === 'amrap') return w.minutes * 60 * r + (w.repos || 0) * (r - 1);
    if (w.format === 'amrap') return w.horloge || w.minutes * 60;
    if (w.format === 'emom') return w.minutes * 60 + reposEntreRounds(w) * Math.max(0, r - 1);
    if (w.format === 'every_x') {
      if (w.intervalle) return w.intervalle * r;
      return somme() * r - reposFinal(w) + (w.repos || 0) * (r - 1);
    }
    var travail;
    if (w.type === 'echelle') {
      travail = w.echelle.reduce(function (s, v) { return s + somme(v); }, 0) + TEMPS.transitionRound * w.echelle.length;
    } else {
      travail = (somme() + TEMPS.transitionRound) * r;
    }
    travail *= TEMPS.coefficient;
    if (w.repos && w.type !== 'echelle') travail += w.repos * (r - 1);
    if (w.horloge) travail = Math.min(travail, w.horloge);
    if (w.cap) travail = Math.min(travail, w.cap);
    return travail;
  }

  function entier(v, borne) { return typeof v === 'number' && isFinite(v) && Math.floor(v) === v && v >= borne[0] && v <= borne[1]; }
  function nombre(v, borne) { return typeof v === 'number' && isFinite(v) && v >= borne[0] && v <= borne[1]; }
  function cles(o, permises) {
    return Object.keys(o).filter(function (k) { return permises.indexOf(k) < 0; });
  }
  function estObjet(o) { return !!o && typeof o === 'object' && !Array.isArray(o); }

  /* validation stricte d'un catalogue : renvoie { ok, erreurs } ; aucune erreur n'est tolérée.
     texte : la chaîne brute du fichier si on l'a (contrôle de taille). */
  function valider(obj, texte) {
    var erreurs = [];
    function ko(m) { if (erreurs.length < 50) erreurs.push(m); }
    if (typeof texte === 'string' && texte.length > LIMITES.octets) { ko('fichier trop gros'); return { ok: false, erreurs: erreurs }; }
    if (!estObjet(obj)) { ko('ce n’est pas un catalogue'); return { ok: false, erreurs: erreurs }; }
    if (cles(obj, ['version', 'wods']).length) ko('clé inconnue au premier niveau');
    if (obj.version !== 1) ko('version inconnue');
    if (!Array.isArray(obj.wods) || obj.wods.length === 0) { ko('aucun WOD'); return { ok: false, erreurs: erreurs }; }
    if (obj.wods.length > LIMITES.wods) ko('trop de WODs');
    var ids = {};
    obj.wods.forEach(function (w, i) {
      var ou = 'WOD ' + (i + 1) + ' : ';
      if (!estObjet(w)) { ko(ou + 'structure'); return; }
      if (cles(w, ['id', 'nom', 'categorie', 'format', 'type', 'rounds', 'minutes', 'intervalle', 'horloge', 'repos', 'cap', 'echelle', 'creneaux']).length) ko(ou + 'clé inconnue');
      if (typeof w.id !== 'string' || !/^w\d{4}$/.test(w.id) || ids[w.id]) ko(ou + 'identifiant');
      ids[w.id] = true;
      if (w.nom !== undefined && (typeof w.nom !== 'string' || !w.nom.trim() || w.nom.length > LIMITES.nom || /[<>\u0000-\u001f\u2013\u2014]/.test(w.nom))) ko(ou + 'nom');
      if (CATEGORIES.indexOf(w.categorie) < 0) ko(ou + 'catégorie');
      if (w.nom !== undefined && w.categorie !== 'nomme' && w.categorie !== 'competition') ko(ou + 'nom sur un WOD sans nom');
      if (FORMATS.indexOf(w.format) < 0 || (TYPES[w.format] || []).indexOf(w.type) < 0) { ko(ou + 'format ou type'); return; }
      ['rounds', 'minutes', 'intervalle', 'horloge', 'repos', 'cap'].forEach(function (k) {
        if (w[k] !== undefined && !entier(w[k], LIMITES[k])) ko(ou + k + ' hors plage');
      });
      if (w.echelle !== undefined && !(Array.isArray(w.echelle) && w.echelle.length >= 2 && w.echelle.length <= LIMITES.echelle &&
          w.echelle.every(function (v) { return entier(v, LIMITES.echelon); }))) ko(ou + 'échelle');
      if (w.type === 'echelle' && w.echelle === undefined) ko(ou + 'échelle absente');
      if ((w.format === 'amrap' && w.type === 'amrap' || w.format === 'emom') && w.minutes === undefined) ko(ou + 'durée absente');
      if (w.format === 'amrap' && w.type === 'horloge_max' && w.horloge === undefined) ko(ou + 'horloge absente');
      /* retouches-3 (v240) : un for time « horloge » sans horloge affichait « NaN min » */
      if (w.format === 'for_time' && w.type === 'horloge' && w.horloge === undefined) ko(ou + 'horloge absente');
      if (w.format === 'every_x' && w.type === 'intervalles' && (w.intervalle === undefined || w.rounds === undefined)) ko(ou + 'intervalle absent');
      if (!Array.isArray(w.creneaux) || w.creneaux.length === 0 || w.creneaux.length > LIMITES.creneaux) { ko(ou + 'créneaux'); return; }
      var mouvements = 0;
      w.creneaux.forEach(function (c, j) {
        var oc = ou + 'créneau ' + (j + 1) + ' : ';
        if (!estObjet(c)) { ko(oc + 'structure'); return; }
        if (c.repos !== undefined) {
          if (cles(c, ['repos']).length || !entier(c.repos, LIMITES.repos)) ko(oc + 'repos');
          return;
        }
        if (cles(c, ['mouvement', 'quantite', 'unite', 'kg', 'station']).length) ko(oc + 'clé inconnue');
        var m = typeof c.mouvement === 'string' ? PAR_NOM[c.mouvement] : null;
        if (!m || !Object.prototype.hasOwnProperty.call(PAR_NOM, c.mouvement)) { ko(oc + 'mouvement inconnu'); return; }
        mouvements++;
        if (UNITES.indexOf(c.unite) < 0 || (c.unite !== m.unite && c.unite !== 's')) ko(oc + 'unité');
        var q = c.quantite;
        if (q === 'echelle') { if (w.type !== 'echelle' || c.unite !== m.unite) ko(oc + 'échelle'); }
        /* retouches-3 (v240) : toute quantité (reps, s, m, cal) est un entier ; une charge est un multiple de 0,5 kg */
        else if (q !== 'max' && !(UNITES.indexOf(c.unite) >= 0 && entier(q, LIMITES.quantite[c.unite]))) ko(oc + 'quantité hors plage');
        if (c.kg !== undefined && !(nombre(c.kg, LIMITES.kg) && Math.floor(c.kg * 2) === c.kg * 2)) ko(oc + 'charge hors plage');
        if (c.kg !== undefined && m.rx === undefined) ko(oc + 'charge sur un mouvement sans charge');
        if (c.station !== undefined && !entier(c.station, LIMITES.station)) ko(oc + 'station');
        if (w.format === 'emom' && c.station === undefined) ko(oc + 'station absente');
      });
      if (!mouvements) ko(ou + 'aucun mouvement');
      /* retouches-3 (v240, décision de Ruben) : un EMOM est refusé seulement s'il a plus de stations que de minutes
         (une station ne serait jamais faite) ; des minutes qui ne sont pas un multiple des stations restent permises */
      if (w.format === 'emom' && w.minutes !== undefined) {
        var stations = {};
        w.creneaux.forEach(function (c) { if (estObjet(c) && c.repos === undefined && c.station !== undefined) stations[c.station] = true; });
        if (Object.keys(stations).length > w.minutes) ko(ou + 'plus de stations que de minutes');
      }
      if (!erreurs.length && estimer(w) > TEMPS.dureeMax) ko(ou + 'plus de 30 minutes');
    });
    return { ok: erreurs.length === 0, erreurs: erreurs };
  }

  /* titre lisible d'une carte : le nom court du WOD s'il en a un, sinon ses deux mouvements principaux
     (ceux qui pèsent le plus dans le temps estimé), « A et B » ; jamais l'identifiant technique */
  function titre(w) {
    if (w.nom) return w.nom;
    var poids = {}, ordre = [];
    w.creneaux.forEach(function (c) {
      if (!c.mouvement || !PAR_NOM[c.mouvement]) return;
      var m = PAR_NOM[c.mouvement], q = c.quantite;
      var t = q === 'max' ? TEMPS.creneauMax : q === 'echelle' ? (w.echelle || []).reduce(function (a, b) { return a + b; }, 0) * m.sec
        : c.unite === 's' ? q : q * m.sec;
      if (!(c.mouvement in poids)) { poids[c.mouvement] = 0; ordre.push(c.mouvement); }
      poids[c.mouvement] += t;
    });
    var tries = ordre.slice().sort(function (a, b) { return poids[b] - poids[a] || ordre.indexOf(a) - ordre.indexOf(b); });
    if (!tries.length) return 'WOD';
    return tries.length === 1 ? tries[0] : tries[0] + ' et ' + tries[1];
  }

  /* ---- filtres et tirage (lot 20, A-3) : fonctions pures, partagées par l'app et les tests ---- */
  var DUREES = [{ id: 'moins10', max: 600 }, { id: '10a15', max: 900 }, { id: '15a20', max: 1200 }, { id: '20a30', max: Infinity }];
  var profils = typeof WeakMap === 'function' ? new WeakMap() : null;
  /* tranche de durée d'un WOD (estimation, en secondes : < 600, < 900, < 1200, sinon 20 à 30 min) */
  function tranche(w) {
    var e = estimer(w);
    for (var i = 0; i < DUREES.length; i++) if (e < DUREES[i].max) return DUREES[i].id;
    return '20a30';
  }
  /* matériel, modalités et parties du corps de tous les mouvements d'un WOD, format et tranche de durée */
  function profil(w) {
    if (profils && profils.has(w)) return profils.get(w);
    var mat = {}, mod = {}, par = {};
    w.creneaux.forEach(function (c) {
      var m = c.mouvement ? PAR_NOM[c.mouvement] : null;
      if (!m) return;
      m.materiel.forEach(function (x) { mat[x] = true; });
      mod[m.modalite] = true;
      par[m.partie] = true;
    });
    var p = { materiel: Object.keys(mat), modalites: Object.keys(mod), parties: Object.keys(par), format: w.format, tranche: tranche(w) };
    if (profils) profils.set(w, p);
    return p;
  }
  function inclus(liste, permis) { return liste.every(function (x) { return permis.indexOf(x) >= 0; }); }
  /* un WOD passe si son format et sa tranche sont cochés, et si TOUT son matériel, TOUTES ses modalités
     et TOUTES ses parties du corps le sont. f : { equipment, formats, durations, modalities, bodyParts } */
  function filtrer(wods, f) {
    return wods.filter(function (w) {
      var p = profil(w);
      return f.formats.indexOf(p.format) >= 0 && f.durations.indexOf(p.tranche) >= 0 &&
        inclus(p.materiel, f.equipment) && inclus(p.modalites, f.modalities) && inclus(p.parties, f.bodyParts);
    });
  }
  function melanger(t, alea) {
    for (var i = t.length - 1; i > 0; i--) {
      var j = Math.floor(alea() * (i + 1));
      var x = t[i]; t[i] = t[j]; t[j] = x;
    }
    return t;
  }
  /* pioche jusqu'à n WODs, un format après l'autre (formats variés quand c'est possible) ; boucle bornée */
  function piocher(liste, n, alea) {
    var parFormat = {};
    liste.forEach(function (w) { (parFormat[w.format] = parFormat[w.format] || []).push(w); });
    var formats = melanger(Object.keys(parFormat), alea);
    formats.forEach(function (k) { melanger(parFormat[k], alea); });
    var out = [];
    while (out.length < n) {
      var ajoute = false;
      for (var i = 0; i < formats.length && out.length < n; i++) {
        var g = parFormat[formats[i]];
        if (g.length) { out.push(g.pop()); ajoute = true; }
      }
      if (!ajoute) break;
    }
    return out;
  }
  /* nouveau lot de `taille` WODs pris dans `wods` : jamais un WOD déjà vu tant qu'il en reste ; quand tout a
     été vu, un nouveau tour commence sans reprendre le lot affiché si la liste le permet. etat = { vus, lot }
     (mémoire de session, modifiée ici). Renvoie le lot, de longueur min(taille, wods.length). */
  function tirerLot(wods, etat, taille, alea) {
    alea = alea || Math.random;
    var dansLot = {};
    var lot = piocher(wods.filter(function (w) { return !etat.vus[w.id]; }), taille, alea);
    lot.forEach(function (w) { dansLot[w.id] = true; });
    if (lot.length < taille && lot.length < wods.length) {
      var affiches = {};
      (etat.lot || []).forEach(function (w) { affiches[w.id] = true; });
      etat.vus = {};
      var complement = piocher(wods.filter(function (w) { return !dansLot[w.id] && !affiches[w.id]; }), taille - lot.length, alea);
      if (lot.length + complement.length < taille) {
        complement = complement.concat(piocher(wods.filter(function (w) {
          return !dansLot[w.id] && affiches[w.id];
        }), taille - lot.length - complement.length, alea));
      }
      lot = lot.concat(complement);
    }
    lot.forEach(function (w) { etat.vus[w.id] = true; });
    etat.lot = lot;
    return lot;
  }

  /* retrait du chrono (LOT-24, R-1, v241) : déplacées depuis data/wod-chrono.js (v240-stable), même résultat
     (seul appel changé : bib().estimer devenu estimer, la même fonction ; LOT-25, B1). L'empreinte et le cap sont écrits dans chaque résultat WOD (ovryk.wodResults) :
     ne jamais modifier ces deux fonctions, sinon les résultats déjà enregistrés ne se comparent plus
     (badge Meilleur). Contrôlé par dossier-lots/tests/test_wod_empreinte.js contre v240-stable. */

  /* empreinte FNV-1a 32 bits de la structure du WOD (JSON.stringify de l'objet du catalogue) */
  function empreinte(w) {
    var s = JSON.stringify(w), h = 0x811c9dc5;
    for (var i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = (h + ((h << 1) + (h << 4) + (h << 7) + (h << 8) + (h << 24))) >>> 0;
    }
    return ('0000000' + h.toString(16)).slice(-8);
  }

  /* LOT-25, L-3 (v244) : signature stable d'un WOD, écrite dans les nouveaux résultats (champ sig) pour reconnaître
     un même WOD après un réimport qui renumérote les identifiants ou renomme un WOD. FNV-1a 32 bits (même calcul
     que l'empreinte, qui reste inchangée) du WOD du catalogue SANS id, nom ni catégorie, clés triées à chaque
     niveau (l'ordre des clés du fichier ne compte pas ; l'ordre des créneaux et de l'échelle, si). Ne jamais
     modifier cette fonction : les signatures déjà enregistrées ne se compareraient plus (valeurs figées dans
     dossier-lots/tests/test_wod_signature.js). Ne lève jamais d'exception : null si le WOD n'est pas un objet ou
     ne se lit pas (le résultat est alors enregistré sans sig, jamais avec sig null). */
  var SIG_SANS = { id: true, nom: true, categorie: true };
  function texteCanonique(v, profondeur) {
    if (profondeur > 20) throw new Error('trop profond');
    if (Array.isArray(v)) {
      var t = [];
      for (var i = 0; i < v.length; i++) {
        var e = v[i];
        t.push(e === undefined || typeof e === 'function' ? 'null' : texteCanonique(e, profondeur + 1));
      }
      return '[' + t.join(',') + ']';
    }
    if (v !== null && typeof v === 'object') {
      var ks = Object.keys(v).sort(), parts = [];
      for (var j = 0; j < ks.length; j++) {
        var x = v[ks[j]];
        if (x === undefined || typeof x === 'function') continue;
        if (profondeur === 0 && SIG_SANS[ks[j]] === true) continue;
        parts.push(JSON.stringify(ks[j]) + ':' + texteCanonique(x, profondeur + 1));
      }
      return '{' + parts.join(',') + '}';
    }
    var s = JSON.stringify(v);
    return s === undefined ? 'null' : s;
  }
  function signature(w) {
    try {
      if (!w || typeof w !== 'object' || Array.isArray(w)) return null;
      var s = texteCanonique(w, 0), h = 0x811c9dc5;
      for (var i = 0; i < s.length; i++) {
        h ^= s.charCodeAt(i);
        h = (h + ((h << 1) + (h << 4) + (h << 7) + (h << 8) + (h << 24))) >>> 0;
      }
      var r = ('0000000' + h.toString(16)).slice(-8);
      return /^[0-9a-f]{8}$/.test(r) ? r : null;
    } catch (e) { return null; }
  }

  /* cap en secondes d'un for time : cap écrit, sinon horloge, sinon la règle de la carte
     (estimation + 25 %, arrondie aux 5 minutes, au moins 5 minutes) */
  function capSecondes(w) {
    if (w.horloge) return w.horloge;
    if (w.cap) return w.cap;
    var e = estimer(w);
    return Math.max(300, Math.ceil(e * 1.25 / 300) * 300);
  }

  racine.OVRYK_WOD_BIBLIOTHEQUE = {
    version: 1,
    materiel: MATERIEL, familles: FAMILLES, modalites: MODALITES, parties: PARTIES,
    formats: FORMATS, types: TYPES, categories: CATEGORIES, unites: UNITES,
    temps: TEMPS, limites: LIMITES, mouvements: MOUVEMENTS,
    parNom: function (nom) { return Object.prototype.hasOwnProperty.call(PAR_NOM, nom) ? PAR_NOM[nom] : null; },
    estimer: estimer,
    empreinte: empreinte,
    signature: signature,
    capSecondes: capSecondes,
    reposEntreRounds: reposEntreRounds,
    reposFinal: reposFinal,
    valider: valider,
    titre: titre,
    tranche: tranche,
    profil: profil,
    filtrer: filtrer,
    tirerLot: tirerLot
  };
})(typeof window !== 'undefined' ? window : globalThis);
