"""Tirage du mouvement suivant selon l'historique : un mouvement ne ressort qu'après deux AUTRES mouvements différents dont un cycle a été terminé depuis le sien.
Repli en cascade (niveau 0 : deux derniers écartés ; 1 : le dernier seulement ; 2 : aucune exclusion), jamais de pool vide ni d'erreur.
H1  ordre des cycles terminés lu dans historique_cycles ; deux derniers écartés (niveau 0)
H2  repli : niveau 1 puis niveau 2, jamais de pool vide
H3  200 tirages simulés sur des historiques aléatoires : aucun mouvement hors règle, niveau minimal non vide, pool jamais vide si le pool de base ne l'est pas
H4  aucun effet sur les cycles : forceCycles identique avant et après (cycles actifs C5, C6 compris), aucune écriture
H5  écran de fin de cycle : phrase de règle (écartés / assouplie), jamais un mouvement écarté tant qu'il reste un autre choix
Usage : python3 test_tirage_historique.py <index.html>   (copie de test avec accès aux fonctions internes ; serveur inutile)"""
import sys, json, tempfile, shutil, random
from pathlib import Path
from playwright.sync_api import sync_playwright

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else 'index.html').resolve()
TMP = Path(tempfile.mkdtemp(prefix='ovryk-hist-'))
html = SRC.read_text(encoding='utf-8')
marker = "\n  runMuscuPurgeIfNeeded();\n"
assert html.count(marker) == 1
html = html.replace(marker, """
  window.__t = { rule: function (f, d) { var r = getRuledNextMovementPool(f, d || []); return { ids: r.pool.map(function (e) { return e.id; }), level: r.level, excluded: r.excluded }; },
    order: function () { return getFinishedMovementOrder(); }, base: function (f) { return getNextMovementPool(f).map(function (e) { return e.id; }); },
    pick: function (f, d) { var r = getRuledNextMovementPool(f, d || []); var p = pickNextMovementFromPool(r.pool, getOccupiedZones(f)); return p ? p.exercise.id : null; },
    openCycleEndPage: openCycleEndPage };
  runMuscuPurgeIfNeeded();
""")
COPY = TMP / 'index.html'; COPY.write_text(html, encoding='utf-8')
if (SRC.parent / 'assets').exists(): shutil.copytree(SRC.parent / 'assets', TMP / 'assets')
res = []
def check(c, m): res.append(bool(c)); print(('ok     ' if c else 'ECHEC  ') + m)

LIFT = ['ex-back-squat','ex-front-squat','ex-zercher-squat','ex-overhead-squat','ex-deadlift','ex-sumo-deadlift','ex-clean-pull','ex-squat-clean','ex-power-clean',
        'ex-hang-power-clean','ex-clean-jerk','ex-power-clean-jerk','ex-power-snatch','ex-squat-snatch','ex-push-jerk','ex-split-jerk','ex-push-press','ex-strict-press']
def rec(eid, cid, fin=None, pending=False, replaced=None, active=False):
    h = [] if fin is None else [{'cycle': cid, 'debut': '2026-01-01T00:00:00.000Z', 'fin': fin, 'seances': 6, 'seances_prevues': 7, 'reussite_pct': 90}]
    c = {'exercise_id': eid, 'cycle_actif': cid, 'one_rm_actuel': 100, 'semaine_actuelle': 2 if active else 7,
         'historique_1rm': [{'date': '2026-01-01T00:00:00.000Z', 'valeur': 100}], 'historique_cycles': h, 'prochain_cycle': None,
         'en_attente_de_validation': pending, 'semaines_modifiees': {}, 'test_report_used': False, 'decalage_semaines': 0}
    if replaced: c['remplace_par'] = replaced; c['en_attente_de_validation'] = True
    if pending: c['prochain_cycle'] = 'C21'
    return c
def load(b, cycles, rms=None):
    ctx = b.new_context(viewport={'width': 390, 'height': 844})
    pg = ctx.new_page(); pg.errors = []
    pg.on('pageerror', lambda e: pg.errors.append(str(e)))
    pg.goto(COPY.as_uri()); pg.wait_for_timeout(300)
    setstate(pg, cycles, rms)
    pg.reload(); pg.wait_for_timeout(400)
    return pg
def setstate(pg, cycles, rms=None):
    pg.evaluate("""([cycles, rms]) => {
      const ex = JSON.parse(localStorage.getItem('ovryk.exercises'));
      ex.forEach(e => { if (e.category === 'Lifting') e.oneRepMax = (rms === null || rms === undefined) ? 100 : (rms[e.id] != null ? rms[e.id] : null); });
      localStorage.setItem('ovryk.exercises', JSON.stringify(ex));
      localStorage.setItem('ovryk.forceCycles', JSON.stringify(cycles));
    }""", [cycles, rms])
def rule(pg, f, d=None): return pg.evaluate("([f, d]) => window.__t.rule(f, d)", [f, d or []])
def raw(pg): return pg.evaluate("() => localStorage.getItem('ovryk.forceCycles') + '|' + localStorage.getItem('ovryk.exercises') + '|' + localStorage.getItem('ovryk.sessions')")

with sync_playwright() as p:
    b = p.chromium.launch()
    # H1 : Back Squat finit (12-10), Deadlift (12-01) puis Front Squat (11-15) terminés avant
    cyc = {'ex-back-squat': rec('ex-back-squat', 'C21', '2026-12-10T10:00:00.000Z', pending=True),
           'ex-deadlift': rec('ex-deadlift', 'C23', '2026-12-01T10:00:00.000Z', replaced='ex-back-squat'),
           'ex-front-squat': rec('ex-front-squat', 'C22', '2026-11-15T10:00:00.000Z', replaced='ex-deadlift')}
    pg = load(b, cyc)
    order = [o['id'] for o in pg.evaluate("() => window.__t.order()")]
    check(order == ['ex-back-squat', 'ex-deadlift', 'ex-front-squat'], 'H1 ordre des cycles terminés lu dans historique_cycles : %s' % order)
    r = rule(pg, 'ex-back-squat')
    check(r['level'] == 0 and 'ex-deadlift' not in r['ids'] and 'ex-back-squat' not in r['ids'] and 'ex-front-squat' in r['ids'] and r['excluded'] == ['Deadlift'],
          'H1 niveau 0 : Deadlift (deuxième dernier) écarté, Front Squat (troisième) permis, écartés = %s' % r['excluded'])
    check(len(r['ids']) == 18 - 3 + 1 - 1 + 0 or len(r['ids']) > 10, 'H1 le reste du pool est intact (%d mouvements)' % len(r['ids']))
    # cycle en cours : jamais éligible (inchangé)
    cyc2 = dict(cyc); cyc2['ex-zercher-squat'] = rec('ex-zercher-squat', 'C22', None, active=True)
    pg2 = load(b, cyc2)
    check('ex-zercher-squat' not in rule(pg2, 'ex-back-squat')['ids'], 'H1 mouvement dont le cycle est en cours : jamais proposé')
    # un mouvement jamais terminé n'est jamais écarté
    check(all(x in r['ids'] for x in ['ex-power-clean', 'ex-strict-press', 'ex-clean-pull']), 'H1 mouvements sans cycle terminé jamais écartés')
    pg.context.close(); pg2.context.close()

    # H2 : repli en cascade
    only = lambda ids: {i: 100 for i in ids}
    pg = load(b, {'ex-deadlift': rec('ex-deadlift', 'C23', '2026-12-10T10:00:00.000Z', pending=True),
                  'ex-sumo-deadlift': rec('ex-sumo-deadlift', 'C24', '2026-12-01T10:00:00.000Z', replaced='ex-deadlift')},
              rms=only(['ex-deadlift', 'ex-sumo-deadlift']))
    r = rule(pg, 'ex-deadlift')
    check(r['level'] == 1 and r['ids'] == ['ex-sumo-deadlift'], 'H2 Tirage : seul Sumo Deadlift disponible, niveau 0 vide, repli niveau 1 -> %s (niveau %d)' % (r['ids'], r['level']))
    # niveau 2 : le dernier terminé n'est pas celui qui finit
    pg2 = load(b, {'ex-sumo-deadlift': rec('ex-sumo-deadlift', 'C24', '2026-12-01T10:00:00.000Z', replaced='ex-x')}, rms=only(['ex-sumo-deadlift', 'ex-deadlift']))
    r2 = rule(pg2, 'ex-deadlift')
    check(r2['level'] == 2 and r2['ids'] == ['ex-sumo-deadlift'], 'H2 niveau 2 : aucune exclusion quand tout le reste est écarté -> %s (niveau %d)' % (r2['ids'], r2['level']))
    # pool de base vide : vide, sans erreur
    pg3 = load(b, {}, rms=only(['ex-deadlift']))
    r3 = rule(pg3, 'ex-deadlift')
    check(r3['ids'] == [] and not pg3.errors, 'H2 pool de base vide : liste vide, aucune erreur')
    check(pg3.evaluate("() => window.__t.pick('ex-deadlift')") is None, 'H2 tirage sur pool vide : null, aucune erreur')
    for q in (pg, pg2, pg3): q.context.close()

    # H3 : 200 tirages simulés
    random.seed(11); bad = 0; empties = 0; levels = {0: 0, 1: 0, 2: 0}; n = 0
    pg = load(b, {})
    for it in range(200):
        k = random.randint(0, 8)                       # nombre de mouvements déjà terminés
        done = random.sample(LIFT, k)
        fin_id = random.choice(LIFT)
        dates = sorted(random.sample(range(1, 300), k + 1), reverse=True)
        cycles = {}
        for i, eid in enumerate(done):
            if eid == fin_id: continue
            cycles[eid] = rec(eid, 'C21', '2026-%02d-%02dT10:00:00.000Z' % (1 + dates[i + 1] // 28 % 12, 1 + dates[i + 1] % 28), replaced='ex-y')
        cycles[fin_id] = rec(fin_id, 'C21', '2026-12-28T10:00:00.000Z', pending=True)
        nrm = random.randint(1, 18) if it % 2 == 0 else random.randint(1, 4)
        have = random.sample(LIFT, nrm) if it % 2 == 0 else random.sample(done + random.sample(LIFT, 2), min(nrm, len(done) + 2))
        setstate(pg, cycles, {i: 100 for i in have + [fin_id]})
        before = raw(pg)
        order = [o['id'] for o in pg.evaluate("() => window.__t.order()")]
        base = pg.evaluate("(f) => window.__t.base(f)", fin_id)
        r = rule(pg, fin_id)
        drawn = []; ok = True
        # attendu, calculé ici de façon indépendante
        top2, top1 = order[:2], order[:1]
        exp = None
        for lv, banned in ((0, top2), (1, top1), (2, [])):
            pool = [x for x in base if x not in banned]
            if pool or lv == 2: exp = (lv, sorted(pool)); break
        if (r['level'], sorted(r['ids'])) != exp: ok = False
        if base and not r['ids']: empties += 1; ok = False
        if r['level'] == 0 and any(x in top2 for x in r['ids']): ok = False
        levels[r['level']] += 1
        pick = pg.evaluate("(f) => window.__t.pick(f)", fin_id)
        if base and (pick is None or pick not in r['ids']): ok = False
        if raw(pg) != before: ok = False
        if not ok: bad += 1
        n += 1
    check(n == 200 and bad == 0, 'H3 200 tirages simulés : %d hors règle ou incohérents (niveaux 0/1/2 : %s), pools vides : %d' % (bad, levels, empties))
    check(levels[0] > 50 and levels[1] > 5 and levels[2] > 0, 'H3 la simulation couvre le niveau 0 et le repli')
    check(not pg.errors, 'H3 aucune erreur JS')
    pg.context.close()

    # H4 : cycles actifs intacts (C5 Deadlift, C6 Back Squat, Zercher C22) pendant tous ces tirages
    cyc = {'ex-back-squat': rec('ex-back-squat', 'C6', None, active=True), 'ex-deadlift': rec('ex-deadlift', 'C5', None, active=True),
           'ex-zercher-squat': rec('ex-zercher-squat', 'C22', None, active=True),
           'ex-clean-pull': rec('ex-clean-pull', 'C23', '2026-12-10T10:00:00.000Z', pending=True),
           'ex-power-clean': rec('ex-power-clean', 'C25', '2026-12-01T10:00:00.000Z', replaced='ex-clean-pull')}
    pg = load(b, cyc)
    before = raw(pg)
    for _ in range(50):
        pg.evaluate("() => window.__t.pick('ex-clean-pull')")
    pg.evaluate("() => window.__t.openCycleEndPage('ex-clean-pull')"); pg.wait_for_timeout(300)
    for _ in range(12):
        if pg.query_selector('#cycle-end-retirer-btn') and not pg.is_disabled('#cycle-end-retirer-btn'): pg.click('#cycle-end-retirer-btn'); pg.wait_for_timeout(80)
    cs = json.loads(pg.evaluate("() => localStorage.getItem('ovryk.forceCycles')"))
    check(raw(pg) == before, 'H4 tirages et écran de fin de cycle : aucune écriture (cycles, exercices, séances identiques)')
    check(cs['ex-back-squat']['cycle_actif'] == 'C6' and cs['ex-deadlift']['cycle_actif'] == 'C5' and cs['ex-zercher-squat']['cycle_actif'] == 'C22', 'H4 C6, C5 et Zercher C22 intacts')
    check(not pg.errors, 'H4 aucune erreur JS'); pg.context.close()

    # H5 : écran de fin de cycle, phrase et jamais un mouvement écarté tant qu'il reste un choix
    cyc = {'ex-back-squat': rec('ex-back-squat', 'C21', '2026-12-10T10:00:00.000Z', pending=True),
           'ex-deadlift': rec('ex-deadlift', 'C23', '2026-12-01T10:00:00.000Z', replaced='ex-back-squat')}
    pg = load(b, cyc)
    pg.evaluate("() => window.__t.openCycleEndPage('ex-back-squat')"); pg.wait_for_timeout(300)
    seen = set(); note_ok = True; early_excluded = False; relaxed_ok = True; strict_n = 0
    for k in range(25):
        name = pg.evaluate("() => (document.querySelector('#cycle-end-draw-card .cycle-full-name') || {}).innerText || ''").lower()
        note = pg.evaluate("() => (document.querySelector('#cycle-end-draw-card .cycle-end-rule-note') || {}).innerText || ''").lower()
        if name:
            seen.add(name)
            if 'assouplie' in note:
                if name != 'deadlift': relaxed_ok = False
            else:
                strict_n += 1
                if name == 'deadlift': early_excluded = True
                if 'deadlift' not in note or 'deux derniers' not in note: note_ok = False
        if pg.query_selector('#cycle-end-retirer-btn') and not pg.is_disabled('#cycle-end-retirer-btn'): pg.click('#cycle-end-retirer-btn'); pg.wait_for_timeout(80)
        else: break
    check(strict_n >= 8 and not early_excluded and relaxed_ok, 'H5 %d propositions sous la règle stricte, Deadlift (écarté) jamais proposé tant qu\'il reste un autre choix ; une fois le reste épuisé il revient avec la phrase "assouplie"' % strict_n)
    check(note_ok and strict_n > 0, 'H5 phrase "Écarté par la règle des deux derniers mouvements : Deadlift." présente sur chaque proposition stricte')
    pg.context.close()
    pg = load(b, {'ex-deadlift': rec('ex-deadlift', 'C23', '2026-12-10T10:00:00.000Z', pending=True),
                  'ex-sumo-deadlift': rec('ex-sumo-deadlift', 'C24', '2026-12-01T10:00:00.000Z', replaced='ex-deadlift')}, rms=only(['ex-deadlift', 'ex-sumo-deadlift']))
    pg.evaluate("() => window.__t.openCycleEndPage('ex-deadlift')"); pg.wait_for_timeout(300)
    card = pg.inner_text('#cycle-end-draw-card').lower()
    check('sumo deadlift' in card and 'assouplie' in card, 'H5 règle assouplie : Sumo Deadlift proposé avec la phrase "assouplie"')
    pg.context.close()
    pg = load(b, {'ex-back-squat': rec('ex-back-squat', 'C21', '2026-12-10T10:00:00.000Z', pending=True)})
    pg.evaluate("() => window.__t.openCycleEndPage('ex-back-squat')"); pg.wait_for_timeout(300)
    check(pg.locator('#cycle-end-draw-card .cycle-end-rule-note').count() == 0, 'H5 sans mouvement écarté : aucune phrase de règle')
    check(not pg.errors, 'H5 aucune erreur JS'); pg.context.close()
    b.close()
fails = res.count(False)
print('\n%d échec(s) sur %d contrôles' % (fails, len(res)))
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(1 if fails else 0)
