"""Cycles C37 à C50 (v211) : 5 cycles par famille, tirage par famille.
F1  chaque famille a exactement 5 cycles (30 au total, C21 à C50), tous de 7 semaines, type valide
F2  tirage : pour chaque mouvement de chaque famille et chaque cycle fini (les 5 de la famille, plus C5 et A), 100 tirages : jamais le cycle fini, toujours dans la famille, jamais vide ; les 5 cycles sortent
F3  pool jamais vide, même si les 30 cycles sont déjà actifs ailleurs (extraActifs) ou si le mouvement vient d'un cycle remplacé
F4  "Choisir moi même" : 50 lignes (C1 à C50), dont C37 et C50
F5  cycles actifs C5 (Deadlift), C6 (Back Squat) et Zercher C22 : enregistrements identiques après 300 tirages, un renouvellement d'un autre mouvement et l'écran de fin de cycle ; semaines C1 à C36 identiques à main si <main.html> est donné
F6  séance : chaque nouveau cycle donne, pour chaque semaine, les séries du gabarit (aucune montée automatique) et une durée de 7
Usage : python3 test_cycles_c37_c50.py <index.html> [main.html]   (copie de test avec accès aux fonctions internes ; serveur inutile)"""
import sys, json, tempfile, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else 'index.html').resolve()
MAIN = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None
TMP = Path(tempfile.mkdtemp(prefix='ovryk-c50-'))
marker = "\n  runMuscuPurgeIfNeeded();\n"
HOOK = """
  window.__t = { FAMILY: FAMILY_CYCLE_IDS, META: CYCLE_META, FC: FORCE_CYCLES, NEW: NEW_CYCLE_IDS, draw: tirerProchainCycle, len: cycleLength, week: getCycleWeekAt,
    openCycleEndPage: openCycleEndPage };
  runMuscuPurgeIfNeeded();
"""
def prep(src, name):
    html = src.read_text(encoding='utf-8'); assert html.count(marker) == 1
    d = TMP / name; d.mkdir(); (d / 'index.html').write_text(html.replace(marker, HOOK), encoding='utf-8')
    if (src.parent / 'assets').exists(): shutil.copytree(src.parent / 'assets', d / 'assets')
    return d / 'index.html'
COPY = prep(SRC, 'new'); COPY_MAIN = prep(MAIN, 'main') if MAIN else None
res = []
def check(c, m): res.append(bool(c)); print(('ok     ' if c else 'ECHEC  ') + m)

FAMILIES = {'squat': ['C21', 'C22', 'C31', 'C37', 'C38'], 'tirage': ['C23', 'C24', 'C32', 'C39', 'C40'], 'epaule': ['C25', 'C26', 'C33', 'C41', 'C42'],
            'arrache': ['C27', 'C28', 'C34', 'C43', 'C44'], 'jete': ['C29', 'C35', 'C45', 'C46', 'C47'], 'developpe': ['C30', 'C36', 'C48', 'C49', 'C50']}
MOVES = {'squat': ['ex-back-squat', 'ex-front-squat', 'ex-zercher-squat', 'ex-overhead-squat'], 'tirage': ['ex-deadlift', 'ex-sumo-deadlift', 'ex-clean-pull'],
         'epaule': ['ex-squat-clean', 'ex-power-clean', 'ex-hang-power-clean', 'ex-clean-jerk', 'ex-power-clean-jerk'], 'arrache': ['ex-power-snatch', 'ex-squat-snatch'],
         'jete': ['ex-push-jerk', 'ex-split-jerk'], 'developpe': ['ex-push-press', 'ex-strict-press']}
def rec(eid, cid, week=7, pending=False, replaced=None):
    c = {'exercise_id': eid, 'cycle_actif': cid, 'one_rm_actuel': 100, 'semaine_actuelle': week,
         'historique_1rm': [{'date': '2026-01-01T00:00:00.000Z', 'valeur': 100}], 'historique_cycles': [{'cycle': cid, 'debut': '2026-01-01T00:00:00.000Z', 'fin': '2026-12-10T10:00:00.000Z', 'seances': 6, 'seances_prevues': 7, 'reussite_pct': 90}] if pending else [], 'prochain_cycle': None,
         'en_attente_de_validation': pending, 'semaines_modifiees': {}, 'test_report_used': False, 'decalage_semaines': 0}
    if replaced: c['remplace_par'] = replaced; c['en_attente_de_validation'] = True
    if pending: c['prochain_cycle'] = 'C21'
    return c
def load(b, path, cycles=None):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}); pg = ctx.new_page(); pg.errors = []
    pg.on('pageerror', lambda e: pg.errors.append(str(e)))
    pg.goto(path.as_uri()); pg.wait_for_timeout(300)
    if cycles is not None:
        pg.evaluate("""(cycles) => { const ex = JSON.parse(localStorage.getItem('ovryk.exercises'));
          ex.forEach(e => { if (e.category === 'Lifting') e.oneRepMax = 100; });
          localStorage.setItem('ovryk.exercises', JSON.stringify(ex)); localStorage.setItem('ovryk.forceCycles', JSON.stringify(cycles)); }""", cycles)
        pg.reload(); pg.wait_for_timeout(400)
    return pg

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = load(b, COPY)
    # F1
    ids = pg.evaluate("() => window.__t.FAMILY"); meta = pg.evaluate("() => window.__t.META")
    par = {f: [i for i in ids if meta[i]['familles'][0] == f] for f in FAMILIES}
    check(ids == ['C%d' % i for i in range(21, 51)], 'F1 FAMILY_CYCLE_IDS = C21 à C50 (%d)' % len(ids))
    check(par == FAMILIES, 'F1 5 cycles par famille : %s' % {f: len(v) for f, v in par.items()})
    check(all(pg.evaluate("(i) => window.__t.len(i)", i) == 7 for i in ids), 'F1 les 30 cycles font 7 semaines (cycleLength)')
    check(all(meta[i]['type'] in ('Volume', 'Technique', 'Mixte', 'Intensité') and meta[i]['explication'] for i in ids), 'F1 type et explication présents')
    # F6
    bad = []
    for i in ['C%d' % n for n in range(37, 51)]:
        for w in range(1, 8):
            got = pg.evaluate("([i, w]) => window.__t.week({cycle_actif: i, one_rm_actuel: 100, semaines_modifiees: {}}, w).sets.map(s => [s.reps, s.percent])", [i, w])
            ref = pg.evaluate("([i, w]) => window.__t.FC[i][w - 1].sets.map(s => [s.reps, s.percent])", [i, w])
            if got != ref or not got: bad.append((i, w))
    check(not bad, 'F6 14 cycles x 7 semaines : séries de la séance = gabarit, sans montée automatique %s' % bad[:2])
    check(not pg.errors, 'F1/F6 aucune erreur JS %s' % pg.errors[:1]); pg.context.close()

    # F2, F3
    cyc0 = {}
    pg = load(b, COPY, cyc0)
    bad = []; vus = {f: set() for f in FAMILIES}; vide = 0
    for fam, pool in FAMILIES.items():
        for eid in MOVES[fam]:
            for src in pool + ['C5', 'A']:
                draws = pg.evaluate("""([eid, src]) => { localStorage.setItem('ovryk.forceCycles', JSON.stringify({[eid]: {exercise_id: eid, cycle_actif: src, one_rm_actuel: 100, semaine_actuelle: 7,
                    historique_1rm: [], historique_cycles: [], prochain_cycle: null, en_attente_de_validation: false, semaines_modifiees: {}, test_report_used: false, decalage_semaines: 0}}));
                    const out = []; for (let i = 0; i < 100; i++) out.push(window.__t.draw(src, undefined, undefined, eid)); return out; }""", [eid, src])
                vus[fam].update(draws)
                if any(d is None or d not in pool or d == src for d in draws): bad.append((eid, src, sorted(set(map(str, draws)))))
                vide += sum(1 for d in draws if not d)
    check(not bad, 'F2 18 mouvements x (5 cycles finis + C5 + A) x 100 tirages : dans la famille, jamais le cycle fini %s' % bad[:2])
    check(all(vus[f] == set(FAMILIES[f]) for f in FAMILIES), 'F2 les 5 cycles de chaque famille sortent bien %s' % {f: len(v) for f, v in vus.items()})
    check(vide == 0, 'F2 aucun tirage vide')
    # après Intensité (C38, C50) : jamais un autre Intensité tant qu'une alternative existe
    ints = [i for i in ids if meta[i]['type'] == 'Intensité']
    check(set(ints) >= {'C38', 'C50'}, 'F2 C38 et C50 sont de type Intensité')
    # F3 : tous les cycles de la famille actifs ailleurs, mouvement venant d'un cycle remplacé
    bad = []
    for fam, pool in FAMILIES.items():
        for src in pool:
            d = pg.evaluate("""([eid, src, tous]) => { localStorage.setItem('ovryk.forceCycles', JSON.stringify({[eid]: {exercise_id: eid, cycle_actif: src, one_rm_actuel: 100, semaine_actuelle: 7,
                  historique_1rm: [], historique_cycles: [], prochain_cycle: null, en_attente_de_validation: false, semaines_modifiees: {}, test_report_used: false, decalage_semaines: 0}}));
                  const out = []; for (let i = 0; i < 50; i++) out.push(window.__t.draw(src, tous, src, eid)); return out; }""", [MOVES[fam][0], src, ids])
            if any(x is None or x == src or x not in pool for x in d): bad.append((src, sorted(set(map(str, d)))))
    check(not bad, 'F3 30 cycles déjà actifs ailleurs, cyclePrecedent = cycle fini : pool jamais vide, jamais le cycle fini %s' % bad[:2])
    check(not pg.errors, 'F2/F3 aucune erreur JS %s' % pg.errors[:1]); pg.context.close()

    # F4 : Choisir moi même
    pg = load(b, COPY, {'ex-deadlift': rec('ex-deadlift', 'C23', pending=True)})
    pg.evaluate("() => window.__t.openCycleEndPage('ex-deadlift')"); pg.wait_for_timeout(300)
    pg.click('text=Continuer avec le même mouvement'); pg.wait_for_timeout(150)
    pg.click('#cycle-end-same-box .cycle-end-choose-toggle'); pg.wait_for_timeout(150)
    rows = pg.evaluate("() => Array.from(document.querySelectorAll('#cycle-end-same-box .cycle-end-choose-toggle + .exercise-list .picker-row-name')).map(e => e.innerText)")
    check(len(rows) == 50, 'F4 "Choisir moi même" : %d lignes (50 attendues)' % len(rows))
    check(any('C37' in r or 'Squat D' in r for r in rows) and any('Développé E' in r for r in rows), 'F4 C37 (Squat D) et C50 (Développé E) listés')
    pg.click('#cycle-end-same-box .cycle-end-choose-toggle + .exercise-list .picker-row:last-child'); pg.wait_for_timeout(200)
    got = json.loads(pg.evaluate("() => localStorage.getItem('ovryk.forceCycles')"))['ex-deadlift']['prochain_cycle']
    check(got == 'C50', 'F4 choisir le dernier de la liste enregistre C50 (%s)' % got)
    check(not pg.errors, 'F4 aucune erreur JS %s' % pg.errors[:1]); pg.context.close()

    # F5 : cycles actifs intacts
    base = {'ex-deadlift': rec('ex-deadlift', 'C5', 2), 'ex-back-squat': rec('ex-back-squat', 'C6', 2), 'ex-zercher-squat': rec('ex-zercher-squat', 'C22', 3),
            'ex-push-press': rec('ex-push-press', 'C30', 7)}
    pg = load(b, COPY, base)
    before = pg.evaluate("() => localStorage.getItem('ovryk.forceCycles')")
    pg.evaluate("""() => { for (let i = 0; i < 300; i++) window.__t.draw('C30', undefined, undefined, 'ex-push-press'); }""")
    pg.evaluate("() => { OvrykDB.closeCycleAndDrawNext('ex-push-press', 105); }")
    mid = json.loads(pg.evaluate("() => localStorage.getItem('ovryk.forceCycles')"))
    keep = json.loads(before)
    check(all(mid[k] == keep[k] for k in ('ex-deadlift', 'ex-back-squat', 'ex-zercher-squat')), 'F5 C5, C6 et Zercher C22 : enregistrements identiques après 300 tirages et un renouvellement d\'un autre mouvement')
    check(mid['ex-push-press']['prochain_cycle'] in FAMILIES['developpe'] and mid['ex-push-press']['prochain_cycle'] != 'C30', 'F5 le renouvellement du Développé tire dans sa famille, pas C30 (%s)' % mid['ex-push-press']['prochain_cycle'])
    pg.evaluate("() => window.__t.openCycleEndPage('ex-push-press')"); pg.wait_for_timeout(300)
    after = json.loads(pg.evaluate("() => localStorage.getItem('ovryk.forceCycles')"))
    check(all(after[k] == keep[k] for k in ('ex-deadlift', 'ex-back-squat', 'ex-zercher-squat')), 'F5 écran de fin de cycle : C5, C6, C22 toujours identiques')
    sem = pg.evaluate("() => JSON.stringify(['C5', 'C6', 'C22'].map(i => window.__t.FC[i]))")
    if COPY_MAIN:
        pm = load(b, COPY_MAIN)
        ref = pm.evaluate("() => JSON.stringify(['C5', 'C6', 'C22'].map(i => window.__t.FC[i]))")
        check(sem == ref, 'F5 semaines de C5, C6 et C22 identiques à main')
        n = pg.evaluate("() => JSON.stringify(Array.from({length: 36}, (_, k) => window.__t.FC['C' + (k + 1)]))")
        nm = pm.evaluate("() => JSON.stringify(Array.from({length: 36}, (_, k) => window.__t.FC['C' + (k + 1)]))")
        check(n == nm, 'F5 les 36 premiers cycles (C1 à C36) identiques à main, octet pour octet (%d caractères)' % len(n))
        a = pg.evaluate("() => JSON.stringify(['1','2','3','4','5','6','7','8','9','10','11','12','A','B','C','D','E'].map(i => window.__t.FC[i]))")
        am = pm.evaluate("() => JSON.stringify(['1','2','3','4','5','6','7','8','9','10','11','12','A','B','C','D','E'].map(i => window.__t.FC[i]))")
        check(a == am, 'F5 anciens cycles 1 à 12 et A à E identiques à main')
        pm.context.close()
    check(not pg.errors, 'F5 aucune erreur JS %s' % pg.errors[:1]); pg.context.close()
    b.close()
fails = res.count(False)
print('\n%d échec(s) sur %d contrôles' % (fails, len(res)))
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(1 if fails else 0)
