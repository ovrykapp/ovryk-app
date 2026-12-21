"""Cycles par famille C21 à C50 (v201, v202 et v211).
G1  tirage : un mouvement d'une famille ne tire que dans sa famille (5 par famille : Squat C21/C22/C31/C37/C38, Tirage C23/C24/C32/C39/C40, Épaulé C25/C26/C33/C41/C42,
    Arraché C27/C28/C34/C43/C44, Jeté C29/C35/C45/C46/C47, Développé C30/C36/C48/C49/C50), jamais le cycle qui vient de finir ; un mouvement hors famille reste sur C1 à C20.
G2  relances (redrawPendingCycle) : même règle.
G3  "Choisir moi même" : les 50 cycles sont proposables.
G4  séance sur un cycle par famille : la phase (pause, tempo, EMOM, tenue) est affichée dans l'écran de séance, séries et kg corrects.
G5  semaine EMOM : le chrono de repos démarre à 60 s après une série validée.
G6  Disques du jour avec C21 à C36 : charges = référence indépendante, % inchangés ; jamais au dessus de la cible à 85 % et plus.
G7  cycles en cours C5 et C6 du vrai export (03/12) : inchangés, semaines et kg identiques à ceux de main.
Données FABRIQUÉES sauf G7. Usage : python3 test_cycles_famille.py <dossier de travail> [export]."""
import json, copy, math, sys
from restore_commun import *
from playwright.sync_api import sync_playwright
F = workdir()
EXPORT = sys.argv[2] if len(sys.argv) > 2 else 'backups/ovryk-export-2026-12-03.json'

FAMILIES = {'squat': (['C21', 'C22', 'C31', 'C37', 'C38'], ['ex-back-squat', 'ex-front-squat', 'ex-zercher-squat', 'ex-overhead-squat']),
            'tirage': (['C23', 'C24', 'C32', 'C39', 'C40'], ['ex-deadlift', 'ex-sumo-deadlift', 'ex-clean-pull']),
            'epaule': (['C25', 'C26', 'C33', 'C41', 'C42'], ['ex-squat-clean', 'ex-power-clean', 'ex-hang-power-clean', 'ex-clean-jerk', 'ex-power-clean-jerk']),
            'arrache': (['C27', 'C28', 'C34', 'C43', 'C44'], ['ex-power-snatch', 'ex-squat-snatch']),
            'jete': (['C29', 'C35', 'C45', 'C46', 'C47'], ['ex-push-jerk', 'ex-split-jerk']),
            'developpe': (['C30', 'C36', 'C48', 'C49', 'C50'], ['ex-push-press', 'ex-strict-press'])}
NEW20 = ['C%d' % i for i in range(1, 21)]
ALL50 = ['C%d' % i for i in range(1, 51)]

def cyc(eid, cid, week, rm):
    c = copy.deepcopy(CYCLE); c.update({'exercise_id': eid, 'cycle_actif': cid, 'semaine_actuelle': week, 'one_rm_actuel': rm}); return c
def data_for(eid, name, cid, week, rm):
    d = dataset('cf', 1, 1)
    e = ex(eid, name); e['oneRepMax'] = rm
    d['exercises'] = [e]; d['routines'] = []; d['sessions'] = []; d['forceCycles'] = {eid: cyc(eid, cid, week, rm)}
    return d
def start(page):
    page.click('.nav-btn[data-target="dashboard"]'); page.wait_for_timeout(300)
    page.click('#today-cta'); page.wait_for_timeout(700)
def live(page):
    l = [s for s in jget(page, 'ovryk.sessions') if s['status'] == 'in_progress']
    return l[0] if l else None
def labels(page):
    return [t.split('kg')[0].strip().replace('.', ',') for t in page.locator('.live-card.is-open .haltero-set-kg').all_inner_texts()]
def r_half_up(x): return math.floor(x + 0.5)
def raw_kg(rm, pct): return r_half_up(rm * pct / 100 / 2.5) * 2.5
def feasible(bar, plates):
    MAXU = 25000; ok = [False] * (MAXU + 1); ok[0] = True
    for w in plates:
        u = int(round(w * 100))
        for i in range(u, MAXU + 1):
            if ok[i - u]: ok[i] = True
    return [round(bar + 2 * i / 100.0, 2) for i in range(MAXU + 1) if ok[i]]
def ref_day(rm, pct, sans):
    loads = feasible(20.0, [w for w in [25, 20, 15, 10, 5, 2.5, 1.25] if w not in sans])
    kg = raw_kg(rm, pct)
    below = max(l for l in loads if l <= kg + 1e-6)
    if abs(below - kg) < 1e-6: return below
    above = min(l for l in loads if l > kg + 1e-6)
    if pct >= 85: return below
    return below if (kg - below) <= (above - kg) + 1e-9 else above
def fmt(x): return ('%g' % x).replace('.', ',')

with sync_playwright() as p:
    b = p.chromium.launch()
    # ---- G1, G2 : tirage par famille
    d = dataset('cf', 1, 1)
    exs = []; fc = {}
    for fam, (pool, ids) in FAMILIES.items():
        for i in ids:
            e = ex(i, i); e['oneRepMax'] = 100; exs.append(e)
    e = ex('ex-hors', 'Hors famille'); e['oneRepMax'] = 100; exs.append(e)
    d['exercises'] = exs; d['routines'] = []; d['sessions'] = []
    ctx, page, errors = fresh(b, d)
    bad = []; seen = {}
    for fam, (pool, ids) in FAMILIES.items():
        for eid in ids[:2]:
            for src in pool + ['C5', 'A', '7']:
                draws = page.evaluate("""([id, src]) => { const base = {exercise_id: id, cycle_actif: src, semaine_actuelle: 7, one_rm_actuel: 100, historique_1rm: [{date: '2026-08-01T10:00:00.000Z', valeur: 100}],
                    historique_cycles: [], prochain_cycle: null, en_attente_de_validation: false, semaines_modifiees: {}, test_report_used: false, decalage_semaines: 0};
                  const out = [];
                  for (let i = 0; i < 80; i++) { localStorage.setItem('ovryk.forceCycles', JSON.stringify({[id]: base}));
                    out.push(OvrykDB.closeCycleAndDrawNext(id, 105).prochain_cycle); out.push(OvrykDB.redrawPendingCycle(id).prochain_cycle); }
                  return out; }""", [eid, src])
                seen.setdefault(fam, set()).update(draws)
                if not all(x in pool and x != src for x in draws): bad.append((eid, src, sorted(set(draws))))
    check(not bad, 'G1/G2 6 familles, 2 mouvements, chaque cycle de fin possible, 160 tirages et relances : toujours dans la famille, jamais le cycle fini %s' % bad[:2])
    check(all(seen[f] == set(FAMILIES[f][0]) for f in FAMILIES), 'G1 chaque cycle de chaque famille est effectivement tiré %s' % {f: sorted(v) for f, v in seen.items()})
    hors = page.evaluate("""() => { const out = new Set(); for (let i = 0; i < 400; i++) { localStorage.setItem('ovryk.forceCycles', JSON.stringify({'ex-hors': {exercise_id: 'ex-hors', cycle_actif: 'C3', semaine_actuelle: 7, one_rm_actuel: 100, historique_1rm: [{date: '2026-08-01T10:00:00.000Z', valeur: 100}], historique_cycles: [], prochain_cycle: null, en_attente_de_validation: false, semaines_modifiees: {}, test_report_used: false, decalage_semaines: 0}}));
        out.add(OvrykDB.closeCycleAndDrawNext('ex-hors', 105).prochain_cycle); } return Array.from(out); }""")
    check(all(x in NEW20 and x != 'C3' for x in hors) and len(hors) >= 15, 'G1 mouvement hors famille : tirage dans C1 à C20 seulement (%d distincts)' % len(hors))
    # Jeté (5 cycles) : après C29, jamais C29 et toujours dans la famille
    j = page.evaluate("""() => { const out = new Set(); for (let i = 0; i < 100; i++) { localStorage.setItem('ovryk.forceCycles', JSON.stringify({'ex-push-jerk': {exercise_id: 'ex-push-jerk', cycle_actif: 'C29', semaine_actuelle: 7, one_rm_actuel: 100, historique_1rm: [{date: '2026-08-01T10:00:00.000Z', valeur: 100}], historique_cycles: [], prochain_cycle: null, en_attente_de_validation: false, semaines_modifiees: {}, test_report_used: false, decalage_semaines: 0}}));
        out.add(OvrykDB.closeCycleAndDrawNext('ex-push-jerk', 105).prochain_cycle); } return Array.from(out); }""")
    check(j and 'C29' not in j and set(j) <= set(FAMILIES['jete'][0]), 'G1 Jeté après C29 : jamais C29, toujours dans la famille (%s)' % j)
    check(not errors, 'G1 aucune erreur JS %s' % errors[:1]); ctx.close()

    # ---- G3 : liste "Choisir moi même"
    ctx, page, errors = fresh(b, data_for('ex-deadlift', 'Deadlift', 'C5', 7, 130))
    n_ids = page.evaluate("() => (OvrykDB.getForceCycle('ex-deadlift') || {}).cycle_actif")
    page.evaluate("""() => { const c = JSON.parse(localStorage.getItem('ovryk.forceCycles')); const x = c['ex-deadlift']; x.en_attente_de_validation = true; x.prochain_cycle = 'C23'; x.semaine_actuelle = 7; localStorage.setItem('ovryk.forceCycles', JSON.stringify(c)); }""")
    page.reload(); page.wait_for_timeout(600)
    # le choix manuel passe par setPendingCycle : n'importe lequel des 50 est accepté
    acc = page.evaluate("""(ids) => ids.filter(id => { OvrykDB.setPendingCycle('ex-deadlift', id); return OvrykDB.getForceCycle('ex-deadlift').prochain_cycle === id; })""", ALL50)
    check(acc == ALL50, 'G3 choix manuel : les 50 cycles sont acceptés (%d)' % len(acc))
    check(not errors, 'G3 aucune erreur JS %s' % errors[:1]); ctx.close()

    # ---- G4, G5 : séance, phase affichée, chrono EMOM
    CASES = [('ex-back-squat', 'Back Squat', 110, 'C22', 1, 'tempo 3 s'), ('ex-deadlift', 'Deadlift', 130, 'C23', 3, 'pause 2 s sous les genoux'),
             ('ex-power-clean', 'Power Clean', 75, 'C33', 1, 'pause 2 s au dessus du genou'), ('ex-power-snatch', 'Power Snatch', 45, 'C34', 3, 'EMOM 8 min'),
             ('ex-push-jerk', 'Push Jerk', 45, 'C35', 1, 'tenue 2 s'), ('ex-push-press', 'Push Press', 35, 'C30', 2, 'EMOM 8 min, 2 reps'),
             ('ex-back-squat', 'Back Squat', 110, 'C37', 1, 'tempo 3 s'), ('ex-power-clean', 'Power Clean', 75, 'C41', 3, 'EMOM 6 min, 2 reps'),
             ('ex-push-jerk', 'Push Jerk', 45, 'C45', 3, 'EMOM 8 min, 1 rep'), ('ex-strict-press', 'Strict Press', 55, 'C50', 2, 'EMOM 6 min, 3 reps')]
    for eid, name, rm, cid, week, frag in CASES:
        ctx, page, errors = fresh(b, data_for(eid, name, cid, week, rm)); start(page)
        s = live(page); sx = s['exercises'][0]
        rem = page.locator('.live-card.is-open .live-cycle-reminder').first.inner_text()
        kgs = labels(page)
        tag = page.locator('.live-card.is-open .live-card-tag').first.inner_text()  # v224 : cycle et semaine sont dans l'étiquette, plus dans la consigne
        check(frag in rem and cid[1:] in tag and ('semaine %d' % week) in tag.lower() and len(sx['sets']) == len(kgs),
              'G4 %s %s S%d : la phase est affichée en séance ("%s"), %d séries' % (name, cid, week, rem, len(kgs)))
        if 'EMOM' in frag:
            page.locator('.live-card.is-open button.live-set-circle.is-current').first.click(); page.wait_for_timeout(500)
            txt = page.evaluate("() => { const e = document.querySelector('.rest-timer-time'); return e ? e.textContent : ''; }")
            txt2 = page.evaluate("() => (document.body.innerText.match(/\\b0?[01]:[0-5][0-9]\\b/) || [''])[0]")
            check(txt.strip() in ('1:00', '0:59', '0:58', '01:00') or txt2 in ('1:00', '0:59', '0:58', '01:00'), 'G5 %s %s S%d EMOM : chrono de repos lancé à 60 s ("%s" / "%s")' % (name, cid, week, txt, txt2))
        check(not errors, 'G4 %s aucune erreur JS %s' % (cid, errors[:1])); ctx.close()

    # ---- G6 : Disques du jour avec les nouveaux cycles
    bad = []; n = 0
    SETTINGS = [('sans 1,25', [1.25]), ('sans 2,5', [2.5]), ('sans 1,25 ni 2,5', [1.25, 2.5])]
    for cid in ['C21', 'C22', 'C31', 'C33', 'C36']:
        for week in (3, 5):
            for sname, sans in SETTINGS:
                ctx, page, errors = fresh(b, data_for('ex-back-squat', 'Back Squat', cid, week, 110)); start(page)
                before_p = [x['percent1rm'] for x in live(page)['exercises'][0]['sets']]
                before_cyc = jget(page, 'ovryk.forceCycles')
                page.click('#day-plates-chip'); page.wait_for_timeout(250)
                if 1.25 in sans: page.click('#day-plates-no-125')
                if 2.5 in sans: page.click('#day-plates-no-25')
                page.click('#day-plates-apply-btn'); page.wait_for_timeout(350)
                got = labels(page); exp = [fmt(ref_day(110, pc, sans)) for pc in before_p]
                after_p = [x['percent1rm'] for x in live(page)['exercises'][0]['sets']]
                n += 1
                if got != exp or after_p != before_p or jget(page, 'ovryk.forceCycles') != before_cyc or errors: bad.append((cid, week, sname, got, exp))
                ctx.close()
    check(not bad, 'G6 %d combinaisons (5 cycles x 2 semaines x 3 réglages) : charges = référence, %% et cycle inchangés %s' % (n, bad[:2]))

    # ---- G7 : cycles en cours du vrai export
    E = json.load(open(EXPORT))['data']
    dd = {k: E[k] for k in ['exercises', 'routines', 'sessions', 'settings', 'forceCycles', 'meta'] if k in E}
    ctx, page, errors = fresh(b, dd)
    fcs = jget(page, 'ovryk.forceCycles')
    ok = fcs['ex-deadlift']['cycle_actif'] == 'C5' and fcs['ex-deadlift']['semaine_actuelle'] == 2 and fcs['ex-deadlift']['one_rm_actuel'] == 130 \
        and fcs['ex-back-squat']['cycle_actif'] == 'C6' and fcs['ex-back-squat']['semaine_actuelle'] == 2 and fcs['ex-back-squat']['one_rm_actuel'] == 110
    check(ok, 'G7 C5 (Deadlift, S2, 1RM 130) et C6 (Back Squat, S2, 1RM 110) intacts après chargement')
    check(all(jget(page, 'ovryk.forceCycles')[k].get(f) == E['forceCycles'][k].get(f) for k in E['forceCycles'] for f in E['forceCycles'][k]), 'G7 tous les champs des cycles de l\'export identiques')
    check(not errors, 'G7 aucune erreur JS %s' % errors[:1]); ctx.close()
done()
