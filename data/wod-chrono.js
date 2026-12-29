/* Ovryk : moteur du chrono du module WOD (lot 22, livraison B-1). Fichier statique, chargé après
   data/wod-bibliotheque.js par une balise script dans l'app et par les tests Node ; précaché par sw.js.
   Fonctions pures : aucune lecture ni écriture de stockage, aucun minuteur, aucune horloge interne. Le temps
   est toujours fourni par l'appelant (Date.now dans l'app, horloge simulée dans les tests).

   Un WOD du catalogue donne une suite de phases : préparation (10 s), travail ou repos, durée fixe en
   secondes ou ouverte (null, terminée par un appui). Un chrono en cours est un journal :
   run = { v: 1, wodId, empreinte, debut, evts: [[t, code], ...] }, t en ms (horloge de l'appelant).
   Codes : 'n' fin de la phase ouverte en cours (Round terminé, Suite), 'r' round compté (AMRAP),
   'f' Terminer, 'p' pause, 'u' reprise, '-' annule le dernier appui encore effectif ('n', 'r' ou 'f').
   L'état affiché se recalcule toujours depuis le journal et l'heure : rien ne dérive.

   Règles (LOT-22.md, décisions de Ruben) : repos entre deux rounds seulement, jamais après le dernier, et
   seulement quand le WOD a plusieurs rounds et un repos (comme l'estimation de la bibliothèque) ; échelle sans
   repos entre les rounds ; every X « intervalles » : le repos écrit est ignoré, comme dans l'estimation ;
   le repos compte dans le temps total et dans le cap. Correctif v232 : un créneau de repos d'EMOM devient un
   repos entre les rounds ; every X « fenêtres » sans les créneaux de repos qui terminent le dernier round. */
(function (racine) {
  'use strict';

  var PREPA = 10;                 /* compte à rebours initial, en secondes */
  var MARGE_PERIME = 600;         /* un chrono plus vieux que préparation + limite + 10 min est ignoré */
  var EVTS_MAX = 500;
  var CODES = ['n', 'r', 'f', 'p', 'u', '-'];
  var ANNULABLES = ['n', 'r', 'f'];

  function bib() { return racine.OVRYK_WOD_BIBLIOTHEQUE || null; }

  /* empreinte FNV-1a 32 bits de la structure du WOD : un réimport qui donnerait le même identifiant à un
     autre WOD invalide la reprise */
  function empreinte(w) {
    var s = JSON.stringify(w), h = 0x811c9dc5;
    for (var i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = (h + ((h << 1) + (h << 4) + (h << 7) + (h << 8) + (h << 24))) >>> 0;
    }
    return ('0000000' + h.toString(16)).slice(-8);
  }

  /* cap en secondes d'un for time : cap écrit, sinon horloge, sinon la règle de la carte
     (estimation + 25 %, arrondie aux 5 minutes, au moins 5 minutes) */
  function capSecondes(w) {
    if (w.horloge) return w.horloge;
    if (w.cap) return w.cap;
    var e = bib().estimer(w);
    return Math.max(300, Math.ceil(e * 1.25 / 300) * 300);
  }

  function indicesMouvements(w) {
    var out = [];
    w.creneaux.forEach(function (c, i) { if (c.repos === undefined) out.push(i); });
    return out;
  }

  /* suite de phases d'un WOD, ou null si sa structure n'est pas prise en charge.
     { prepa, phases: [{ type, duree, etiquette, round, rounds, serie, creneaux, echelon }], ouvert, limite, pause }
     limite : secondes de travail après la préparation (cap si le plan a une phase ouverte, sinon durée totale). */
  function construirePhases(w) {
    if (!bib() || !w || !Array.isArray(w.creneaux)) return null;
    var phases = [];
    var tous = indicesMouvements(w);
    function ph(type, duree, etiquette, extra) {
      var p = { type: type, duree: duree, etiquette: etiquette, round: 0, rounds: 0, creneaux: [] };
      if (extra) Object.keys(extra).forEach(function (k) { p[k] = extra[k]; });
      phases.push(p);
    }
    /* valeur : repos entre les rounds (par défaut celui du WOD) ; jamais après le dernier round */
    function reposEntre(r, total, valeur) {
      var v = valeur === undefined ? w.repos : valeur;
      if (v && total > 1 && r < total - 1) ph('repos', v, 'Repos', { round: r + 1, rounds: total });
    }
    var r, total;
    if (w.format === 'for_time') {
      if (w.type === 'horloge') {
        if (!w.horloge) return null;
        ph('travail', null, 'For time', { round: 1, rounds: 1, creneaux: tous });
      } else {
        var echelle = w.type === 'echelle';
        if (echelle && !(Array.isArray(w.echelle) && w.echelle.length)) return null;
        total = echelle ? w.echelle.length : (w.type === 'rounds' ? (w.rounds || 1) : 1);
        for (r = 0; r < total; r++) {
          /* un round se coupe aux créneaux de repos : segments ouverts, repos fixes à leur place */
          var seg = [];
          var fermer = function () {
            if (seg.length) ph('travail', null, total > 1 ? 'Round ' + (r + 1) + ' sur ' + total : 'For time',
              { round: r + 1, rounds: total, creneaux: seg, echelon: echelle ? w.echelle[r] : undefined });
            seg = [];
          };
          w.creneaux.forEach(function (c, i) {
            if (c.repos !== undefined) { fermer(); ph('repos', c.repos, 'Repos', { round: r + 1, rounds: total }); }
            else seg.push(i);
          });
          fermer();
          if (!echelle) reposEntre(r, total);
        }
      }
    } else if (w.format === 'amrap') {
      if (w.type === 'horloge_max') {
        if (!w.horloge) return null;
        ph('travail', w.horloge, 'Maximum', { round: 1, rounds: 1, serie: 1, creneaux: tous });
      } else {
        if (!w.minutes) return null;
        total = w.rounds || 1;
        for (r = 0; r < total; r++) {
          ph('travail', w.minutes * 60, total > 1 ? 'AMRAP, série ' + (r + 1) + ' sur ' + total : 'AMRAP',
            { round: r + 1, rounds: total, serie: r + 1, creneaux: tous });
          reposEntre(r, total);
        }
      }
    } else if (w.format === 'emom') {
      if (!w.minutes) return null;
      var stations = [];
      w.creneaux.forEach(function (c) { if (c.repos === undefined && stations.indexOf(c.station) < 0) stations.push(c.station); });
      stations.sort(function (a, b) { return a - b; });
      if (!stations.length) return null;
      total = w.rounds || 1;
      if (w.minutes % total !== 0) return null;
      var bloc = w.minutes / total;
      for (r = 0; r < total; r++) {
        for (var m = 0; m < bloc; m++) {
          var k = r * bloc + m;
          var st = stations[m % stations.length];
          var cr = [];
          w.creneaux.forEach(function (c, i) { if (c.repos === undefined && c.station === st) cr.push(i); });
          ph('travail', 60, 'Minute ' + (k + 1) + ' sur ' + w.minutes, { round: r + 1, rounds: total, minute: k + 1, creneaux: cr });
        }
        /* correctif v232 : un créneau de repos d'EMOM devient un repos entre les rounds (bibliothèque) */
        reposEntre(r, total, bib().reposEntreRounds(w));
      }
    } else if (w.format === 'every_x') {
      total = w.rounds || 1;
      if (w.type === 'intervalles') {
        if (!w.intervalle || !w.rounds) return null;
        /* repos écrit ignoré (décision de Ruben, comme l'estimation) */
        for (r = 0; r < total; r++) ph('travail', w.intervalle, 'Round ' + (r + 1) + ' sur ' + total, { round: r + 1, rounds: total, creneaux: tous });
      } else {
        var tm = bib().temps;
        /* correctif v232 : les créneaux de repos qui terminent le round ne sont pas faits après le dernier */
        var dernierMvt = -1;
        w.creneaux.forEach(function (c, i) { if (c.repos === undefined) dernierMvt = i; });
        for (r = 0; r < total; r++) {
          var ouverts = [];
          var vider = function () {
            if (ouverts.length) ph('travail', null, total > 1 ? 'Round ' + (r + 1) + ' sur ' + total : 'Au temps', { round: r + 1, rounds: total, creneaux: ouverts });
            ouverts = [];
          };
          w.creneaux.forEach(function (c, i) {
            if (r === total - 1 && i > dernierMvt) return;
            if (c.repos !== undefined) { vider(); ph('repos', c.repos, 'Repos', { round: r + 1, rounds: total }); }
            else if (c.quantite === 'max') { vider(); ph('travail', tm.creneauMax, 'Maximum', { round: r + 1, rounds: total, creneaux: [i] }); }
            else if (c.unite === 's') { vider(); ph('travail', c.quantite, total > 1 ? 'Round ' + (r + 1) + ' sur ' + total : 'Au temps', { round: r + 1, rounds: total, creneaux: [i] }); }
            else ouverts.push(i);   /* répétitions, mètres, calories : phase ouverte, terminée par Suite */
          });
          vider();
          reposEntre(r, total);
        }
      }
    } else return null;
    if (!phases.length) return null;
    var ouvert = phases.some(function (p) { return p.duree === null; });
    var somme = phases.reduce(function (s, p) { return s + (p.duree || 0); }, 0);
    var limite = w.format === 'for_time' ? capSecondes(w) : (ouvert ? Math.max(300, Math.ceil(bib().estimer(w) * 1.25 / 300) * 300) : somme);
    return { prepa: PREPA, phases: phases, ouvert: ouvert, limite: limite, pause: w.format === 'for_time', format: w.format };
  }

  /* événements effectifs après annulations, en ordre */
  function effectifs(evts) {
    var out = [];
    evts.forEach(function (e) {
      if (e[1] === '-') {
        for (var i = out.length - 1; i >= 0; i--) if (ANNULABLES.indexOf(out[i][1]) >= 0) { out.splice(i, 1); break; }
      } else out.push(e);
    });
    return out;
  }

  /* intervalles de pause [début, fin ou null], en temps réel (seulement si le plan permet la pause) */
  function pauses(plan, evts) {
    var out = [], deb = null;
    if (!plan.pause) return out;
    evts.forEach(function (e) {
      if (e[1] === 'p' && deb === null) deb = e[0];
      else if (e[1] === 'u' && deb !== null) { out.push([deb, e[0]]); deb = null; }
    });
    if (deb !== null) out.push([deb, null]);
    return out;
  }
  /* temps actif (ms depuis le Start, pauses retirées) à l'instant réel t */
  function actif(run, ps, t) {
    var p = 0;
    ps.forEach(function (x) {
      if (x[0] >= t) return;
      p += Math.min(t, x[1] === null ? t : x[1]) - x[0];
    });
    return t - run.debut - p;
  }
  /* inverse : instant réel d'un temps actif ; Infinity s'il tombe après une pause encore ouverte */
  function reel(run, ps, ta) {
    var t = run.debut + ta;
    for (var i = 0; i < ps.length; i++) {
      if (ps[i][0] >= t) break;
      if (ps[i][1] === null) return Infinity;
      t += ps[i][1] - ps[i][0];
    }
    return t;
  }

  /* bornes des phases en temps actif (ms) : [{ debut, fin }] ; fin null si la phase ouverte n'est pas
     encore terminée. Index 0 = préparation. */
  function bornes(plan, run, ps) {
    var ev = effectifs(run.evts).filter(function (e) { return e[1] === 'n'; }).map(function (e) { return actif(run, ps, e[0]); });
    var out = [{ debut: 0, fin: plan.prepa * 1000 }];
    var t = plan.prepa * 1000, j = 0;
    for (var i = 0; i < plan.phases.length; i++) {
      var p = plan.phases[i];
      var fin;
      if (p.duree !== null) fin = t + p.duree * 1000;
      else {
        while (j < ev.length && ev[j] < t) j++;
        if (j < ev.length) { fin = ev[j]; j++; } else fin = null;
      }
      out.push({ debut: t, fin: fin });
      if (fin === null) break;
      t = fin;
    }
    return out;
  }

  /* état du chrono à l'instant now :
     { etat: 'prepa' | 'cours' | 'pause' | 'fin' | 'cap', index (0 = préparation, sinon phase k = index - 1),
       phase, ecoule (ms de travail après la préparation), dansPhase, restePhase (ms ou null), reste (ms avant
       la limite), rounds (rounds terminés), comptes (rounds comptés par série, AMRAP) } */
  function position(plan, run, now) {
    var ps = pauses(plan, run.evts);
    var ta = actif(run, ps, now);
    var eff = effectifs(run.evts);
    var fEvt = eff.filter(function (e) { return e[1] === 'f'; })[0];
    var tf = fEvt ? actif(run, ps, fEvt[0]) : Infinity;
    var capFin = (plan.prepa + plan.limite) * 1000;
    var b = bornes(plan, run, ps);
    var derniere = b[b.length - 1];
    var finPlan = b.length === plan.phases.length + 1 && derniere.fin !== null ? derniere.fin : Infinity;
    var limite = Math.min(ta, tf, capFin, finPlan);
    var etat;
    if (tf <= ta && tf <= capFin && tf <= finPlan) etat = 'fin';
    else if (finPlan <= ta && finPlan <= capFin) etat = 'fin';
    else if (capFin <= ta) etat = 'cap';
    else if (ps.length && ps[ps.length - 1][1] === null) etat = 'pause';
    else etat = limite < plan.prepa * 1000 ? 'prepa' : 'cours';
    var index = 0;
    for (var i = 0; i < b.length; i++) if (b[i].debut <= limite) index = i;
    var cur = b[index];
    var phase = index === 0 ? null : plan.phases[index - 1];
    /* rounds terminés : la dernière phase de travail du round est finie */
    var dernierTravail = {};
    plan.phases.forEach(function (p, k) { if (p.type === 'travail') dernierTravail[p.round] = k + 1; });
    var rounds = 0;
    Object.keys(dernierTravail).forEach(function (r) {
      var k = dernierTravail[r];
      if (k < b.length && b[k].fin !== null && b[k].fin <= limite) rounds = Math.max(rounds, +r);
    });
    var comptes = {};
    eff.forEach(function (e) {
      if (e[1] !== 'r') return;
      var t = actif(run, ps, e[0]);
      if (t > limite) return;
      for (var q = 1; q < b.length; q++) {
        if (t >= b[q].debut && (b[q].fin === null || t < b[q].fin) && plan.phases[q - 1].serie) {
          var s = plan.phases[q - 1].serie;
          comptes[s] = (comptes[s] || 0) + 1;
          break;
        }
      }
    });
    return {
      etat: etat, index: index, phase: phase,
      ecoule: Math.max(0, limite - plan.prepa * 1000),
      dansPhase: Math.max(0, limite - cur.debut),
      restePhase: cur.fin === null ? null : Math.max(0, cur.fin - limite),
      reste: Math.max(0, capFin - limite),
      rounds: rounds, comptes: comptes
    };
  }

  /* bips entre deux instants réels (t0 exclu, t1 inclus) : [{ t, type }], t réel en ms.
     'court' : 3, 2 et 1 secondes avant la fin d'une phase à durée fixe (préparation comprise) et avant le cap ;
     'phase' : début de chaque phase après la préparation ; 'fin' : fin du plan ou cap. Un Terminer ne sonne pas. */
  function bipsEntre(plan, run, t0, t1) {
    var ps = pauses(plan, run.evts);
    var b = bornes(plan, run, ps);
    var eff = effectifs(run.evts);
    var fEvt = eff.filter(function (e) { return e[1] === 'f'; })[0];
    var tf = fEvt ? actif(run, ps, fEvt[0]) : Infinity;
    var capFin = (plan.prepa + plan.limite) * 1000;
    var liste = [];
    /* un Terminer ne sonne pas : rien à partir de son instant ; rien après le cap */
    function ajout(ta, type) { if (ta < tf && ta <= capFin) liste.push({ ta: ta, type: type }); }
    var complet = b.length === plan.phases.length + 1 && b[b.length - 1].fin !== null;
    var finPlan = complet ? b[b.length - 1].fin : Infinity;
    for (var i = 0; i < b.length; i++) {
      if (i > 0) ajout(b[i].debut, 'phase');
      var fixe = i === 0 || plan.phases[i - 1].duree !== null;
      if (fixe && b[i].fin !== null) {
        for (var s = 3; s >= 1; s--) if (b[i].fin - s * 1000 > b[i].debut) ajout(b[i].fin - s * 1000, 'court');
      }
    }
    if (complet && finPlan <= capFin) ajout(finPlan, 'fin');
    if (capFin < finPlan) {
      for (var c = 3; c >= 1; c--) ajout(capFin - c * 1000, 'court');
      ajout(capFin, 'fin');
    }
    /* un seul bip par instant, le plus fort gardé (fin, puis phase, puis court) */
    var rang = { court: 1, phase: 2, fin: 3 }, parT = {};
    liste.forEach(function (x) { if (!parT[x.ta] || rang[x.type] > rang[parT[x.ta].type]) parT[x.ta] = x; });
    var out = [];
    Object.keys(parT).forEach(function (k) {
      var x = parT[k];
      var t = reel(run, ps, x.ta);
      if (t > t0 && t <= t1) out.push({ t: t, type: x.type });
    });
    out.sort(function (a, c2) { return a.t - c2.t; });
    return out;
  }

  /* repère visuel : derniers = dans les 3 dernières secondes d'une phase fixe (ou avant le cap) ;
     nouvelle = dans la première seconde d'une phase après la préparation */
  function indicateurs(plan, run, now) {
    var pos = position(plan, run, now);
    if (pos.etat === 'fin' || pos.etat === 'cap' || pos.etat === 'pause') return { derniers: false, nouvelle: false };
    var derniers = (pos.restePhase !== null && pos.restePhase <= 3000 && pos.restePhase > 0) || (pos.reste <= 3000 && pos.reste > 0);
    var nouvelle = pos.index > 0 && pos.dansPhase < 1000;
    return { derniers: derniers, nouvelle: nouvelle };
  }

  /* lecture d'un chrono enregistré : null si invalide, périmé ou d'un autre WOD (empreinte). Pure. */
  function repriseValide(run, w, now) {
    if (!run || typeof run !== 'object' || Array.isArray(run) || run.v !== 1) return null;
    if (!w || run.wodId !== w.id || run.empreinte !== empreinte(w)) return null;
    if (typeof run.debut !== 'number' || !isFinite(run.debut) || run.debut <= 0 || run.debut > now + 5000) return null;
    if (!Array.isArray(run.evts) || run.evts.length > EVTS_MAX) return null;
    var avant = run.debut;
    for (var i = 0; i < run.evts.length; i++) {
      var e = run.evts[i];
      if (!Array.isArray(e) || e.length !== 2 || typeof e[0] !== 'number' || !isFinite(e[0]) || e[0] < avant || e[0] > now + 5000 || CODES.indexOf(e[1]) < 0) return null;
      avant = e[0];
    }
    var plan = construirePhases(w);
    if (!plan) return null;
    if (now - run.debut > (plan.prepa + plan.limite + MARGE_PERIME) * 1000) return null;
    return plan;
  }

  racine.OVRYK_WOD_CHRONO = {
    version: 1, prepa: PREPA, margePerime: MARGE_PERIME, evtsMax: EVTS_MAX,
    empreinte: empreinte, capSecondes: capSecondes, construirePhases: construirePhases,
    position: position, bipsEntre: bipsEntre, indicateurs: indicateurs, repriseValide: repriseValide,
    effectifs: effectifs
  };
})(typeof window !== 'undefined' ? window : globalThis);
