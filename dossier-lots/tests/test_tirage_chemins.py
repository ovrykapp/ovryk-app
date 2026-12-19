"""Tirage d'un cycle : TOUS les chemins automatiques passent par la même fonction (tirerProchainCycle avec le mouvement) :
pool de la famille du mouvement (C21 à C36), jamais le dernier cycle du mouvement ; C1 à C20 seulement hors famille.
Chemins couverts (app réelle sur données FABRIQUÉES, catalogue par défaut) :
H1  onglet Cycles, bouton "+" (Nouveau cycle), choix d'un mouvement, aperçu du tirage
H2  aperçu : "Relancer" (une carte) et "Tout relancer"
H3  fin de cycle : tirage pour "Continuer avec le même mouvement" (closeCycleAndDrawNext), "Relancer" (redrawPendingCycle) et son bouton
H4  fin de cycle : mouvement suivant proposé et son cycle, "Relancer le cycle", "Retirer"
H5  activation automatique (fiche du mouvement, "Départ du cycle", routine, démarrage) : activateForceCycle sans cycle imposé
H6  dernier cycle du mouvement exclu (cycle remplacé), reconnaissance de la famille par le nom si l'identifiant diffère, hors famille sur C1 à C20
H7  les cycles en cours (Back Squat C6, Deadlift C5) ne bougent pas pendant tous ces tirages
Usage : python3 test_tirage_chemins.py <index.html>   (copie de test avec accès à openCycleEndPage ; serveur inutile)"""
import sys, json, tempfile, shutil, re, copy
from pathlib import Path
from playwright.sync_api import sync_playwright

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else 'index.html').resolve()
TMP = Path(tempfile.mkdtemp(prefix='ovryk-chemins-'))
html = SRC.read_text(encoding='utf-8')
marker = "\n  runMuscuPurgeIfNeeded();\n"
assert html.count(marker) == 1
html = html.replace(marker, "\n  window.__t = { openCycleEndPage: openCycleEndPage, tirerProchainCycle: tirerProchainCycle };\n  runMuscuPurgeIfNeeded();\n")
COPY = TMP / 'index.html'; COPY.write_text(html, encoding='utf-8')
if (SRC.parent / 'assets').exists(): shutil.copytree(SRC.parent / 'assets', TMP / 'assets')
res = []
def check(c, m): res.append(bool(c)); print(('ok     ' if c else 'ECHEC  ') + m)

FAM = {'squat': (['C21', 'C22', 'C31', 'C37', 'C38'], ['ex-back-squat', 'ex-front-squat', 'ex-zercher-squat', 'ex-overhead-squat']),
       'tirage': (['C23', 'C24', 'C32', 'C39', 'C40'], ['ex-deadlift', 'ex-sumo-deadlift', 'ex-clean-pull']),
       'epaule': (['C25', 'C26', 'C33', 'C41', 'C42'], ['ex-squat-clean', 'ex-power-clean', 'ex-hang-power-clean', 'ex-clean-jerk', 'ex-power-clean-jerk']),
       'arrache': (['C27', 'C28', 'C34', 'C43', 'C44'], ['ex-power-snatch', 'ex-squat-snatch']),
       'jete': (['C29', 'C35', 'C45', 'C46', 'C47'], ['ex-push-jerk', 'ex-split-jerk']),
       'developpe': (['C30', 'C36', 'C48', 'C49', 'C50'], ['ex-push-press', 'ex-strict-press'])}
POOL = {i: pool for pool, ids in FAM.values() for i in ids}
OLD = ['C%d' % i for i in range(1, 21)]
NAMES = {'ex-back-squat': 'Back Squat', 'ex-front-squat': 'Front Squat', 'ex-zercher-squat': 'Zercher Squat', 'ex-overhead-squat': 'Overhead Squat',
         'ex-deadlift': 'Deadlift', 'ex-sumo-deadlift': 'Sumo Deadlift', 'ex-clean-pull': 'Clean Pull', 'ex-squat-clean': 'Squat Clean',
         'ex-power-clean': 'Power Clean', 'ex-hang-power-clean': 'Hang Power Clean', 'ex-clean-jerk': 'Clean & Jerk', 'ex-power-clean-jerk': 'Power Clean & Jerk',
         'ex-power-snatch': 'Power Snatch', 'ex-squat-snatch': 'Squat Snatch', 'ex-push-jerk': 'Push Jerk', 'ex-split-jerk': 'Split Jerk',
         'ex-push-press': 'Push Press', 'ex-strict-press': 'Strict Press'}
def cyc(eid, cid, week=7, rm=100, pending=False, replaced=None):
    c = {'exercise_id': eid, 'cycle_actif': cid, 'one_rm_actuel': rm, 'semaine_actuelle': week,
         'historique_1rm': [{'date': '2026-11-30T18:00:00.000Z', 'valeur': rm}], 'historique_cycles': [], 'prochain_cycle': None,
         'en_attente_de_validation': pending, 'semaines_modifiees': {}, 'test_report_used': False, 'decalage_semaines': 0}
    if replaced: c['remplace_par'] = replaced
    return c

def fresh(b, cycles=None, rm=100, extra_ex=None, routines=None):
    ctx = b.new_context(viewport={'width': 390, 'height': 844})
    pg = ctx.new_page(); pg.errors = []
    pg.on('pageerror', lambda e: pg.errors.append(str(e)))
    pg.goto(COPY.as_uri()); pg.wait_for_timeout(400)
    pg.evaluate("""([rm, cycles, extra, routines]) => {
      const ex = JSON.parse(localStorage.getItem('ovryk.exercises'));
      ex.forEach(e => { if (e.category === 'Lifting') e.oneRepMax = rm; });
      (extra || []).forEach(e => ex.push(e));
      localStorage.setItem('ovryk.exercises', JSON.stringify(ex));
      localStorage.setItem('ovryk.forceCycles', JSON.stringify(cycles || {}));
      if (routines) localStorage.setItem('ovryk.routines', JSON.stringify(routines));
    }""", [rm, cycles, extra_ex, routines])
    pg.reload(); pg.wait_for_timeout(500)
    pg.click('.nav-btn[data-target="routine"]'); pg.wait_for_timeout(300)   # onglet Cycles
    return pg
def label_no(txt):
    m = re.search(r'Cycle (\d+)', txt); return 'C' + m.group(1) if m else None
def fc(pg): return json.loads(pg.evaluate("() => localStorage.getItem('ovryk.forceCycles')"))

with sync_playwright() as p:
    b = p.chromium.launch()

    # H1 : "+" Nouveau cycle, un mouvement à la fois (18 mouvements), plusieurs tirages chacun
    pg = fresh(b, {'ex-fixe-bs': cyc('ex-fixe-bs', 'C6', 2), 'ex-fixe-dl': cyc('ex-fixe-dl', 'C5', 2)})
    bad = []; seen = {}
    for eid, name in NAMES.items():
        for k in range(4):
            pg.click('#cycle-new-btn'); pg.wait_for_timeout(150)
            pg.locator('.new-cycle-row', has_text=re.compile('^' + re.escape(name) + r'\s*1RM')).first.click(); pg.wait_for_timeout(250)
            tag = label_no(pg.inner_text('.cycles-drawn-card-tag'))
            seen.setdefault(eid, set()).add(tag)
            if tag not in POOL[eid]: bad.append((name, tag))
            pg.click('#cycles-drawn-cancel-btn'); pg.wait_for_timeout(150)
    check(not bad, 'H1 "+" Nouveau cycle : 18 mouvements x 4 tirages, toujours dans la famille %s' % bad[:3])
    check(not pg.errors, 'H1 aucune erreur JS %s' % pg.errors[:1])

    # H2 : Relancer (carte) et Tout relancer
    bad = []
    for eid in ['ex-zercher-squat', 'ex-sumo-deadlift', 'ex-power-snatch', 'ex-split-jerk', 'ex-strict-press', 'ex-hang-power-clean']:
        pg.click('#cycle-new-btn'); pg.wait_for_timeout(150)
        pg.locator('.new-cycle-row', has_text=re.compile('^' + re.escape(NAMES[eid]) + r'\s*1RM')).first.click(); pg.wait_for_timeout(250)
        for k in range(6):
            pg.locator('.cycles-drawn-redraw-btn').first.click(); pg.wait_for_timeout(120)
            t = label_no(pg.inner_text('.cycles-drawn-card-tag'))
            if t not in POOL[eid]: bad.append(('Relancer', NAMES[eid], t))
        for k in range(4):
            pg.click('#cycles-drawn-redraw-all-btn'); pg.wait_for_timeout(120)
            t = label_no(pg.inner_text('.cycles-drawn-card-tag'))
            if t not in POOL[eid]: bad.append(('Tout relancer', NAMES[eid], t))
        pg.click('#cycles-drawn-cancel-btn'); pg.wait_for_timeout(150)
    check(not bad, 'H2 Relancer (10 fois par mouvement, 6 mouvements) et Tout relancer : toujours dans la famille %s' % bad[:3])
    check(fc(pg).get('ex-fixe-bs', {}).get('cycle_actif') == 'C6' and not pg.errors, 'H2 rien n\'est écrit avant Valider')
    pg.context.close()

    # H3 : fin de cycle, même mouvement
    bad = []
    pg = fresh(b)
    for eid in NAMES:
        for src in ['C5', 'C7', 'C20', POOL[eid][0]]:
            out = pg.evaluate("""([id, src]) => { const o = []; for (let i = 0; i < 25; i++) {
                localStorage.setItem('ovryk.forceCycles', JSON.stringify({[id]: {exercise_id: id, cycle_actif: src, one_rm_actuel: 100, semaine_actuelle: 7,
                  historique_1rm: [{date: '2026-08-01T10:00:00.000Z', valeur: 100}], historique_cycles: [], prochain_cycle: null, en_attente_de_validation: false,
                  semaines_modifiees: {}, test_report_used: false, decalage_semaines: 0}}));
                o.push(OvrykDB.closeCycleAndDrawNext(id, 105).prochain_cycle); o.push(OvrykDB.redrawPendingCycle(id).prochain_cycle); } return o; }""", [eid, src])
            for t in out:
                if t not in POOL[eid] or t == src: bad.append((eid, src, t))
    check(not bad, 'H3 closeCycleAndDrawNext et redrawPendingCycle : 18 mouvements x 4 cycles de départ x 50 tirages, dans la famille et jamais le cycle fini %s' % bad[:3])
    # écran de fin : "Continuer avec le même mouvement" et bouton "Relancer"
    bad = []
    pg.evaluate("""() => localStorage.setItem('ovryk.forceCycles', JSON.stringify({'ex-zercher-squat': {exercise_id: 'ex-zercher-squat', cycle_actif: 'C5', one_rm_actuel: 90, semaine_actuelle: 7,
        historique_1rm: [{date: '2026-08-01T10:00:00.000Z', valeur: 90}], historique_cycles: [{cycle: 'C5', debut: '2026-09-01T00:00:00.000Z', fin: '2026-10-20T00:00:00.000Z', seances: 6, seances_prevues: 7, reussite_pct: 90}],
        prochain_cycle: 'C7', en_attente_de_validation: true, semaines_modifiees: {}, test_report_used: false, decalage_semaines: 0}}))""")
    pg.reload(); pg.wait_for_timeout(400)
    pg.evaluate("() => window.__t.openCycleEndPage('ex-zercher-squat')"); pg.wait_for_timeout(300)
    pg.click('#cycle-end-same-toggle'); pg.wait_for_timeout(150)
    for k in range(10):
        pg.locator('#cycle-end-page').get_by_role('button', name='Relancer', exact=True).first.click(); pg.wait_for_timeout(120)
        stocke = fc(pg)['ex-zercher-squat']['prochain_cycle']
        if stocke not in POOL['ex-zercher-squat']: bad.append(('Relancer', stocke))
    check(not bad, 'H3 écran de fin, "Relancer" x10 (le cycle en attente ancien C7 est remplacé par un cycle de la famille Squat) %s' % bad[:3])
    check(not pg.errors, 'H3 aucune erreur JS %s' % pg.errors[:1]); pg.context.close()

    # H4 : fin de cycle, mouvement suivant proposé (Back Squat finit, tous les autres sans cycle)
    bad = []; props = set()
    pg = fresh(b, {'ex-back-squat': cyc('ex-back-squat', 'C6', 7, 110, pending=True)})
    pg.evaluate("""() => { const c = JSON.parse(localStorage.getItem('ovryk.forceCycles')); const x = c['ex-back-squat'];
      x.historique_cycles = [{cycle: 'C6', debut: '2026-09-01T00:00:00.000Z', fin: '2026-10-20T00:00:00.000Z', seances: 6, seances_prevues: 7, reussite_pct: 90}]; x.prochain_cycle = 'C7';
      localStorage.setItem('ovryk.forceCycles', JSON.stringify(c)); }""")
    pg.reload(); pg.wait_for_timeout(400)
    pg.evaluate("() => window.__t.openCycleEndPage('ex-back-squat')"); pg.wait_for_timeout(300)
    byname = {v.lower(): k for k, v in NAMES.items()}
    n = 0
    for k in range(40):
        name = pg.evaluate("() => (document.querySelector('#cycle-end-draw-card .cycle-full-name') || {}).innerText || null")
        card = pg.inner_text('#cycle-end-draw-card')
        t = label_no(card) if name else None
        eid = byname.get((name or '').lower())
        if name and eid:
            n += 1; props.add((eid, t))
            if t not in POOL[eid] or t == 'C6': bad.append((name, t))
        if k % 3 == 0 and pg.query_selector('#cycle-end-recycle-btn'): pg.click('#cycle-end-recycle-btn')
        elif pg.query_selector('#cycle-end-retirer-btn') and not pg.is_disabled('#cycle-end-retirer-btn'): pg.click('#cycle-end-retirer-btn')
        else: pg.evaluate("() => window.__t.openCycleEndPage('ex-back-squat')")
        pg.wait_for_timeout(100)
    check(n >= 25 and not bad, 'H4 mouvement suivant proposé : %d propositions (mouvements différents : %d), chacune avec un cycle de sa famille %s' % (n, len({x[0] for x in props}), bad[:3]))
    check(not pg.errors, 'H4 aucune erreur JS %s' % pg.errors[:1]); pg.context.close()

    # H5 : activation automatique (activateForceCycle sans cycle imposé) et démarrage avec une routine
    bad = []
    pg = fresh(b)
    for eid in NAMES:
        out = pg.evaluate("""(id) => { const o = []; for (let i = 0; i < 25; i++) { localStorage.setItem('ovryk.forceCycles', '{}'); o.push(OvrykDB.activateForceCycle(id, 100).cycle_actif); } return o; }""", eid)
        bad += [(eid, t) for t in out if t not in POOL[eid]]
    check(not bad, 'H5 activateForceCycle (fiche du mouvement, Départ du cycle, ajout à une routine) : 18 mouvements x 25 tirages dans la famille %s' % bad[:3])
    pg.context.close()
    rt = [{'id': 'r-h5', 'name': 'Routine H5', 'weekdays': [], 'updatedAt': '2026-09-01T00:00:00.000Z',
           'exercises': [{'exerciseId': e, 'restSeconds': 90, 'sets': [{'reps': 5, 'weightKg': 60}]} for e in ['ex-zercher-squat', 'ex-sumo-deadlift', 'ex-power-snatch']]}]
    pg = fresh(b, {}, 100, None, rt)
    cy = fc(pg)
    check(all(e in cy and cy[e]['cycle_actif'] in POOL[e] for e in ['ex-zercher-squat', 'ex-sumo-deadlift', 'ex-power-snatch']),
          'H5 démarrage avec des mouvements en routine et un 1RM : cycles créés automatiquement dans leur famille (%s)' % {e: cy.get(e, {}).get('cycle_actif') for e in ['ex-zercher-squat', 'ex-sumo-deadlift', 'ex-power-snatch']})
    pg.context.close()

    # H6 : dernier cycle exclu, famille par le nom, hors famille
    bad = []
    pg = fresh(b, {'ex-zercher-squat': cyc('ex-zercher-squat', 'C21', 7, 90, pending=True, replaced='ex-push-jerk')}, 90)
    for k in range(6):
        pg.click('#cycle-new-btn'); pg.wait_for_timeout(150)
        pg.locator('.new-cycle-row', has_text=re.compile('^Zercher Squat\\s*1RM')).first.click(); pg.wait_for_timeout(250)
        t = label_no(pg.inner_text('.cycles-drawn-card-tag'))
        if t not in ['C22', 'C31', 'C37', 'C38']: bad.append(t)
        pg.click('#cycles-drawn-cancel-btn'); pg.wait_for_timeout(150)
    check(not bad, 'H6 Nouveau cycle sur un mouvement dont le cycle C21 vient d\'être remplacé : jamais C21 (C22, C31, C37 ou C38) %s' % bad)
    out = pg.evaluate("""() => { const o = {a: new Set(), b: new Set(), c: new Set()}; for (let i = 0; i < 200; i++) {
        o.a.add(window.__t.tirerProchainCycle(null, [], undefined, 'ex-zercher-squat'));
        o.b.add(window.__t.tirerProchainCycle(null, [], undefined, 'ex-perso-zercher'));
        o.c.add(window.__t.tirerProchainCycle(null, [], undefined, 'ex-perso-autre')); }
      return {a: [...o.a].sort(), b: [...o.b].sort(), c: [...o.c].sort()}; }""")
    check(set(out['a']) == {'C22', 'C31', 'C37', 'C38'}, 'H6 tirerProchainCycle direct pour Zercher avec C21 remplacé : C22, C31, C37 ou C38 %s' % out['a'])
    pg.context.close()
    perso = [{'id': 'ex-perso-zercher', 'name': 'Zercher Squat', 'category': 'Lifting', 'equipment': 'Barre', 'unit': 'kg', 'isCustom': True, 'oneRepMax': 90},
             {'id': 'ex-perso-autre', 'name': 'Mouvement perso', 'category': 'Lifting', 'equipment': 'Barre', 'unit': 'kg', 'isCustom': True, 'oneRepMax': 60}]
    pg = fresh(b, {}, 100, perso)
    out = pg.evaluate("""() => { const o = {b: new Set(), c: new Set()}; for (let i = 0; i < 200; i++) {
        o.b.add(window.__t.tirerProchainCycle(null, [], undefined, 'ex-perso-zercher'));
        o.c.add(window.__t.tirerProchainCycle(null, [], undefined, 'ex-perso-autre')); }
      return {b: [...o.b].sort(), c: [...o.c].sort()}; }""")
    check(set(out['b']) == {'C21', 'C22', 'C31', 'C37', 'C38'}, 'H6 un "Zercher Squat" recréé avec un autre identifiant reste de la famille Squat %s' % out['b'])
    check(all(x in OLD for x in out['c']) and len(out['c']) >= 15, 'H6 mouvement hors famille : C1 à C20 seulement (%d distincts)' % len(out['c']))
    pg.context.close()

    # H7 : cycles en cours intacts pendant les tirages
    base = {'ex-back-squat': cyc('ex-back-squat', 'C6', 2, 110), 'ex-deadlift': cyc('ex-deadlift', 'C5', 2, 130)}
    pg = fresh(b, copy.deepcopy(base), 100)
    pg.click('#cycle-new-btn'); pg.wait_for_timeout(150)
    pg.locator('.new-cycle-row', has_text=re.compile('^Zercher Squat\\s*1RM')).first.click(); pg.wait_for_timeout(250)
    for k in range(5): pg.locator('.cycles-drawn-redraw-btn').first.click(); pg.wait_for_timeout(100)
    pg.click('#cycles-drawn-cancel-btn'); pg.wait_for_timeout(200)
    now = fc(pg)
    check(all(now[k][f] == base[k][f] for k in base for f in base[k]) and set(now) == set(base), 'H7 Back Squat C6 et Deadlift C5 : tous les champs identiques après les tirages')
    check(not pg.errors, 'H7 aucune erreur JS %s' % pg.errors[:1]); pg.context.close()

print('\n%d contrôle(s) sur %d en échec' % (res.count(False), len(res)))
sys.exit(1 if False in res else 0)
