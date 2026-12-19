"""Contrôle de cohérence des 1RM (PR A, lecture seule). Vérifie :
R1  export du 03/12 (si présent dans backups/) : les incohérences connues ressortent, aucun faux positif sur les valeurs saines
R2  chaque règle : juste dans la marge de 5 % = rien, juste au delà = signalé ; sans 1RM = jamais signalé ; corriger la valeur fait disparaître le signalement
R3  aucune écriture : localStorage identique avant et après tous les affichages (Progrès, aperçu du tirage, fiche)
R4  interface : pastille sur la carte Progrès + phrase, rappel dans l'aperçu du tirage avec "Corriger le 1RM" et "Continuer quand même", Valider jamais bloqué, avertissement de la fiche recalculé après saisie
Usage : python3 test_controle_1rm.py <index.html>   (copie de test avec accès aux fonctions internes ; serveur inutile)"""
import sys, json, tempfile, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else 'index.html').resolve()
TMP = Path(tempfile.mkdtemp(prefix='ovryk-coh-'))
html = SRC.read_text(encoding='utf-8')
marker = "\n  runMuscuPurgeIfNeeded();\n"
assert html.count(marker) == 1
html = html.replace(marker, "\n  window.__t = { issues: getOneRMCoherenceIssues, rules: ONE_RM_COHERENCE_RULES };\n  runMuscuPurgeIfNeeded();\n")
COPY = TMP / 'index.html'; COPY.write_text(html, encoding='utf-8')
if (SRC.parent / 'assets').exists(): shutil.copytree(SRC.parent / 'assets', TMP / 'assets')
res = []
def check(c, m): res.append(bool(c)); print(('ok     ' if c else 'ECHEC  ') + m)
EXPORT = SRC.parent / 'backups' / 'ovryk-export-2026-12-03.json'
KEYS = ['exercises', 'routines', 'sessions', 'settings', 'forceCycles', 'meta']

def load(b, data=None, rms=None, cycles=None):
    ctx = b.new_context(viewport={'width': 390, 'height': 844})
    pg = ctx.new_page(); pg.errors = []
    pg.on('pageerror', lambda e: pg.errors.append(str(e)))
    pg.goto(COPY.as_uri()); pg.wait_for_timeout(400)
    pg.evaluate("""([data, rms, cycles]) => {
      if (data) { Object.keys(data).forEach(k => localStorage.setItem('ovryk.' + k, JSON.stringify(data[k]))); }
      else {
        const ex = JSON.parse(localStorage.getItem('ovryk.exercises'));
        ex.forEach(e => { if (e.category === 'Lifting') e.oneRepMax = (rms && rms[e.id] != null) ? rms[e.id] : null; });
        localStorage.setItem('ovryk.exercises', JSON.stringify(ex));
        localStorage.setItem('ovryk.forceCycles', JSON.stringify(cycles || {}));
      }
    }""", [data, rms, cycles])
    pg.reload(); pg.wait_for_timeout(500)
    return pg
def snap(pg): return pg.evaluate("() => JSON.stringify(Object.keys(localStorage).filter(k => k.startsWith('ovryk.') && !k.startsWith('ovryk.backup.')).sort().map(k => [k, localStorage.getItem(k)]))")
def flagged(pg, ids): return sorted(i for i in ids if pg.evaluate("(i) => window.__t.issues(i).length > 0", i))

with sync_playwright() as p:
    b = p.chromium.launch()
    LIFT = ['ex-back-squat','ex-front-squat','ex-zercher-squat','ex-deadlift','ex-squat-clean','ex-power-clean','ex-hang-power-clean','ex-clean-pull',
            'ex-power-clean-jerk','ex-power-snatch','ex-squat-snatch','ex-push-jerk','ex-split-jerk','ex-push-press','ex-strict-press']

    # R1 export réel
    if EXPORT.exists():
        data = json.loads(EXPORT.read_text())['data']
        data = {k: data[k] for k in KEYS if k in data}
        pg = load(b, data)
        before = snap(pg)
        got = flagged(pg, LIFT)
        want = sorted(['ex-push-press', 'ex-strict-press', 'ex-push-jerk', 'ex-power-clean', 'ex-squat-clean', 'ex-clean-pull', 'ex-power-snatch', 'ex-squat-snatch'])
        check(got == want, 'R1 export 03/12 : signalés = %s' % got)
        healthy = ['ex-back-squat', 'ex-front-squat', 'ex-zercher-squat', 'ex-deadlift', 'ex-hang-power-clean', 'ex-power-clean-jerk', 'ex-split-jerk']
        check(not set(healthy) & set(got), 'R1 aucun faux positif sur les valeurs saines (%d mouvements)' % len(healthy))
        # progrès : une pastille par mouvement signalé qui a un 1RM, phrases dans la carte du graphique
        pg.click('.nav-btn[data-target="progression"]'); pg.wait_for_timeout(300)
        pills = pg.locator('.progress-rm-card .coherence-pill').count()
        check(pills == len(want), 'R4 Progrès : %d pastilles sur les cartes (attendu %d)' % (pills, len(want)))
        card = pg.locator('.progress-rm-card', has_text='Push Press').first
        card.click(); pg.wait_for_timeout(200)
        txt = pg.locator('.progress-chart-card .coherence-note').inner_text()
        check('Strict Press' in txt and 'Push Press' in txt, 'R4 Progrès : phrase sur la carte sélectionnée (%s)' % txt.replace('\n', ' | '))
        card = pg.locator('.progress-rm-card', has_text='Back Squat').first
        card.click(); pg.wait_for_timeout(200)
        check(pg.locator('.progress-chart-card .coherence-note').count() == 0, 'R4 Progrès : carte saine sans phrase')
        check(snap(pg) == before, 'R3 Progrès n\'écrit rien')
        check(not pg.errors, 'aucune erreur JS (R1)')
        pg.context.close()
    else:
        print('SKIP   R1 : export du 03/12 absent de backups/')

    # R2 règles une à une
    pg = load(b)
    rules = pg.evaluate("() => window.__t.rules")
    pg.context.close()
    ok_all = True
    for r in rules:
        a, bb, kind = r['a'], r['b'], r['kind']
        for ratio, expect in ([(1.05, False), (1.06, True)] if kind == 'max' else [(0.95, False), (0.94, True)]):
            rms = {bb: 100, a: round(100 * ratio, 2)}
            pg = load(b, rms=rms)
            fa = pg.evaluate("(i) => window.__t.issues(i).length", a); fb = pg.evaluate("(i) => window.__t.issues(i).length", bb)
            good = (fa > 0 and fb > 0) if expect else (fa == 0 and fb == 0)
            if not good: ok_all = False; print('   règle %s %s %s ratio %s : a=%d b=%d' % (a, kind, bb, ratio, fa, fb))
            if expect:   # corriger la valeur fait disparaître le signalement
                pg.evaluate("([a, v]) => { const l = JSON.parse(localStorage.getItem('ovryk.exercises')); l.forEach(e => { if (e.id === a) e.oneRepMax = v; }); localStorage.setItem('ovryk.exercises', JSON.stringify(l)); }", [a, 100 if kind == 'max' else 105])
                fa2 = pg.evaluate("(i) => window.__t.issues(i).length", a)
                if fa2 != 0: ok_all = False; print('   règle %s : signalement persistant après correction' % a)
            # sans 1RM : jamais signalé
            pg.evaluate("([a]) => { const l = JSON.parse(localStorage.getItem('ovryk.exercises')); l.forEach(e => { if (e.id === a) e.oneRepMax = null; }); localStorage.setItem('ovryk.exercises', JSON.stringify(l)); }", [a])
            if pg.evaluate("(i) => window.__t.issues(i).length", a) != 0 or pg.evaluate("(i) => window.__t.issues(i).length", bb) != 0:
                ok_all = False; print('   règle %s : signalé sans 1RM' % a)
            pg.context.close()
    check(ok_all, 'R2 %d règles : marge de 5 %%, correction, absence de 1RM' % len(rules))

    # R4 aperçu du tirage et fiche : Push Press 35 sous Strict Press 55
    pg = load(b, rms={'ex-push-press': 35, 'ex-strict-press': 55, 'ex-back-squat': 100})
    before = snap(pg)
    pg.click('.nav-btn[data-target="routine"]'); pg.wait_for_timeout(300)
    pg.click('#cycle-new-btn'); pg.wait_for_timeout(300)
    pg.locator('.new-cycle-row', has_text='Push Press').first.click(); pg.wait_for_timeout(300)
    rem = pg.locator('#cycles-drawn-body .coherence-reminder')
    check(rem.count() == 1 and 'Strict Press' in rem.inner_text(), 'R4 aperçu : rappel affiché pour Push Press')
    check(pg.get_by_role('button', name='Corriger le 1RM').count() == 1 and pg.get_by_role('button', name='Continuer quand même').count() == 1, 'R4 aperçu : deux boutons')
    check(pg.locator('#cycles-drawn-validate-btn').is_enabled(), 'R4 aperçu : Valider disponible avec le rappel')
    check(snap(pg) == before, 'R3 aperçu : rien écrit avant Valider')
    pg.get_by_role('button', name='Continuer quand même').click(); pg.wait_for_timeout(200)
    check(pg.locator('#cycles-drawn-body .coherence-reminder').count() == 0 and pg.locator('#cycles-drawn-validate-btn').is_visible(), 'R4 aperçu : "Continuer quand même" masque le rappel, Valider reste')
    pg.click('#cycles-drawn-cancel-btn'); pg.wait_for_timeout(200)
    pg.click('#cycle-new-btn'); pg.wait_for_timeout(300)
    pg.locator('.new-cycle-row', has_text='Push Press').first.click(); pg.wait_for_timeout(300)
    check(pg.locator('#cycles-drawn-body .coherence-reminder').count() == 1, 'R4 aperçu : rappel de nouveau présent au tirage suivant')
    pg.get_by_role('button', name='Corriger le 1RM').click(); pg.wait_for_timeout(300)
    check(pg.locator('#estimate-1rm-page').is_visible() and pg.locator('#estimate-manual-btn').count() == 1, 'R4 "Corriger le 1RM" ouvre le choix (estimer, série, laisser tel quel, saisir à la main)')
    pg.locator('#estimate-manual-btn').click(); pg.wait_for_timeout(300)
    check(pg.locator('#cycles-drawn-page').is_hidden() and pg.locator('#exercise-detail-name').inner_text() == 'Push Press', 'R4 "Corriger le 1RM" ouvre la fiche du mouvement')
    check(pg.locator('#progression-exercise-detail-view .coherence-note').count() == 1, 'R4 fiche : avertissement affiché')
    pg.locator('#progression-exercise-detail-view .exercise-row-orm >> visible=true').first.click(); pg.wait_for_timeout(100)
    inp = pg.locator('#progression-exercise-detail-view .exercise-row-orm-input'); inp.fill('70'); inp.press('Enter'); pg.wait_for_timeout(300)
    check(pg.locator('#progression-exercise-detail-view .coherence-note').count() == 0, 'R4 fiche : avertissement disparu après une valeur cohérente')
    check(not pg.errors, 'aucune erreur JS (R4)')
    pg.context.close()

    # fiche d'un mouvement dont le cycle est en cours : avertissement en lecture seule
    cy = {'ex-push-press': {'exercise_id': 'ex-push-press', 'cycle_actif': 'C30', 'one_rm_actuel': 35, 'semaine_actuelle': 2,
          'historique_1rm': [], 'historique_cycles': [], 'prochain_cycle': None, 'en_attente_de_validation': False,
          'semaines_modifiees': {}, 'test_report_used': False, 'decalage_semaines': 0}}
    pg = load(b, rms={'ex-push-press': 35, 'ex-strict-press': 55}, cycles=cy)
    pg.click('.nav-btn[data-target="progression"]'); pg.wait_for_timeout(300)
    pg.locator('.progress-rm-card', has_text='Push Press').first.click()
    pg.get_by_text('Voir la fiche du mouvement').click(); pg.wait_for_timeout(300)
    check(pg.locator('#exercise-detail-fiche-extra .coherence-note').count() == 1, 'R4 fiche avec cycle en cours : avertissement affiché')
    pg.context.close()
    b.close()
fails = res.count(False)
print('\n%d échec(s) sur %d contrôles' % (fails, len(res)))
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(1 if fails else 0)
