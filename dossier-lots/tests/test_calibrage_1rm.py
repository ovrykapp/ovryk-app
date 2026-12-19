"""Calibrer mon 1RM (lot B). Vérifie :
K1  fiche du mouvement : bouton "Calibrer mon 1RM" ; étapes 1 (5 reps, obligatoire), 2 (3 reps) et 3 (simple) facultatives ; charge suggérée ou consigne "5 reps avec 1 rep en réserve"
K2  Epley et plafonds de reps réutilisés (estimateOneRMFromSet, getEpleyMaxReps) : 1 à 5 reps arraché, jeté, épaulé, 1 à 8 sinon, arrondi toujours à la baisse au 2,5 kg
K3  1RM proposé = série la plus lourde (au choix parmi toutes les estimations) ; étape 1 obligatoire
K4  sécurité : rep en réserve partout, jamais d'échec ; pareur ou barres de sécurité pour squat et développé seulement
K5  annuler, fermer, et même "Enregistrer" jamais cliqué : aucune écriture ; la fiche écrit à "Enregistrer ce 1RM" avec le marqueur "estimé"
K6  Nouveau cycle : "Calibrer" ; l'aperçu du tirage reçoit la valeur, rien n'est écrit avant Valider
K7  export, validateBackupFile, restauration : le champ oneRepMaxEstimated passe ; test sur l'export du 03/12 (cycles C5 et C6 intacts)
Usage : python3 test_calibrage_1rm.py <index.html> [export.json]   (copie de test avec accès aux fonctions internes ; serveur inutile)"""
import sys, json, tempfile, shutil, math, random
from pathlib import Path
from playwright.sync_api import sync_playwright

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else 'index.html').resolve()
EXPORT = Path(sys.argv[2]) if len(sys.argv) > 2 else None
TMP = Path(tempfile.mkdtemp(prefix='ovryk-cal-'))
html = SRC.read_text(encoding='utf-8')
marker = "\n  runMuscuPurgeIfNeeded();\n"
assert html.count(marker) == 1
html = html.replace(marker, """
  window.__t = { issues: getOneRMCoherenceIssues, ratios: ESTIMATE_RATIOS, fromSet: function (id, w, r) { return estimateOneRMFromSet(OvrykDB.getExerciseById(id), w, r); },
    refs: function (id) { return getEstimateReferences(OvrykDB.getExerciseById(id)).map(function (r) { return { id: r.exercise.id, ratio: r.ratio, value: r.value }; }); },
    estimated: function (id) { return isOneRMEstimated(OvrykDB.getExerciseById(id)); }, validate: validateBackupFile, collect: collectAllOvrykData,
    apply: applyBackupData, writeValidated: writeValidatedOneRMs,
    openFiche: function (id) { exerciseDetailOrigin = 'main'; setActiveView('progression'); openExerciseDetail(id); } };
  runMuscuPurgeIfNeeded();
""")
COPY = TMP / 'index.html'; COPY.write_text(html, encoding='utf-8')
if (SRC.parent / 'assets').exists(): shutil.copytree(SRC.parent / 'assets', TMP / 'assets')
res = []
def check(c, m): res.append(bool(c)); print(('ok     ' if c else 'ECHEC  ') + m)

def load(b, rms=None, extra=None, cycles=None):
    ctx = b.new_context(viewport={'width': 390, 'height': 844})
    pg = ctx.new_page(); pg.errors = []
    pg.on('pageerror', lambda e: pg.errors.append(str(e)))
    pg.goto(COPY.as_uri()); pg.wait_for_timeout(400)
    pg.evaluate("""([rms, extra, cycles]) => {
      const ex = JSON.parse(localStorage.getItem('ovryk.exercises'));
      ex.forEach(e => { if (e.category === 'Lifting') { e.oneRepMax = (rms && rms[e.id] != null) ? rms[e.id] : null; delete e.oneRepMaxEstimated; } });
      Object.keys(extra || {}).forEach(id => { const e = ex.find(x => x.id === id); Object.assign(e, extra[id]); });
      localStorage.setItem('ovryk.exercises', JSON.stringify(ex));
      localStorage.setItem('ovryk.forceCycles', JSON.stringify(cycles || {}));
    }""", [rms, extra, cycles])
    pg.reload(); pg.wait_for_timeout(500)
    return pg
def setrm(pg, rms, extra=None):
    pg.evaluate("""([rms, extra]) => {
      const ex = JSON.parse(localStorage.getItem('ovryk.exercises'));
      ex.forEach(e => { if (e.category === 'Lifting') { e.oneRepMax = (rms && rms[e.id] != null) ? rms[e.id] : null; delete e.oneRepMaxEstimated; } });
      Object.keys(extra || {}).forEach(id => { Object.assign(ex.find(x => x.id === id), extra[id]); });
      localStorage.setItem('ovryk.exercises', JSON.stringify(ex)); localStorage.setItem('ovryk.forceCycles', '{}');
    }""", [rms, extra])
def ex(pg, i): return pg.evaluate("(i) => JSON.parse(localStorage.getItem('ovryk.exercises')).find(e => e.id === i)", i)
def snap(pg): return pg.evaluate("() => JSON.stringify(Object.keys(localStorage).filter(k => k.startsWith('ovryk.') && !k.startsWith('ovryk.backup.')).sort().map(k => [k, localStorage.getItem(k)]))")
def close_coord(pg):
    pg.wait_for_timeout(200)
    if pg.locator('#coordination-page').is_visible(): pg.click('#coordination-back-btn'); pg.wait_for_timeout(200)
def new_cycle_open(pg):
    pg.click('.nav-btn[data-target="routine"]'); pg.wait_for_timeout(300)
    pg.click('#cycle-new-btn'); pg.wait_for_timeout(300)


def fill(pg, k, w, r):
    pg.locator('#calibrate-weight-' + k).fill(str(w)); pg.locator('#calibrate-reps-' + k).fill(str(r))
def open_fiche_cal(pg, eid):
    pg.evaluate("(i) => window.__t.openFiche(i)", eid); pg.wait_for_timeout(300)
    pg.locator('#exercise-detail-calibrate-btn').click(); pg.wait_for_timeout(250)

with sync_playwright() as p:
    b = p.chromium.launch()
    # K1/K2/K3/K5 : Back Squat 100 kg, fiche
    pg = load(b, rms={'ex-back-squat': 100})
    before = snap(pg)
    pg.evaluate("() => window.__t.openFiche('ex-back-squat')"); pg.wait_for_timeout(300)
    check(pg.locator('#exercise-detail-calibrate-btn').inner_text().lower() == 'calibrer mon 1rm', 'K1 fiche : bouton "Calibrer mon 1RM"')
    pg.locator('#exercise-detail-calibrate-btn').click(); pg.wait_for_timeout(250)
    check(pg.locator('#calibrate-1rm-page').is_visible() and 'Étape 1' in pg.locator('#calibrate-1rm-body').inner_text() and 'facultative' in pg.locator('#calibrate-1rm-body').inner_text().lower(), 'K1 assistant ouvert : étape 1 puis étapes facultatives')
    h = pg.locator('#calibrate-hint-a').inner_text()
    check('85' in h and 'suggérée' in h, 'K1 charge suggérée pour 5 reps d\'après 1RM 100 : 85 kg (%s)' % h)
    fill(pg, 'a', 80, 5)
    res = pg.locator('#calibrate-estimates .estimate-ref').all_inner_texts()
    check(len(res) == 1 and '92,5' in res[0], 'K2 80 x 5 : Epley 93,3 arrondi à la baisse = 92,5 (%s)' % res)
    check('(d\'après ta série 1)' in pg.locator('#calibrate-hint-b').inner_text() and 'suggérée' in pg.locator('#calibrate-hint-c').inner_text(), 'K1 suggestions des étapes 2 et 3 d\'après la série 1')
    fill(pg, 'b', 90, 3); fill(pg, 'c', 100, 1)
    res = pg.locator('#calibrate-estimates .estimate-ref').all_inner_texts()
    check(len(res) == 3 and '97,5' in res[1] and '100 kg' in res[2] and 'la plus lourde' in res[2], 'K3 3 estimations montrées (92,5 / 97,5 / 100), la plus lourde repérée (%s)' % res)
    act = pg.locator('#calibrate-estimates .estimate-ref.is-active').inner_text()
    check('100 kg' in act and pg.locator('#calibrate-save-btn').is_enabled(), 'K3 1RM proposé par défaut = série la plus lourde')
    pg.locator('#calibrate-estimates .estimate-ref').nth(0).click()
    check('92,5' in pg.locator('#calibrate-estimates .estimate-ref.is-active').inner_text(), 'K3 une autre estimation peut être choisie')
    check(snap(pg) == before, 'K5 avant "Enregistrer" : aucune écriture')
    pg.locator('#calibrate-cancel-btn').click(); pg.wait_for_timeout(200)
    check(not pg.locator('#calibrate-1rm-page').is_visible() and snap(pg) == before, 'K5 "Annuler" : fermé, aucune écriture')
    pg.locator('#exercise-detail-calibrate-btn').click(); pg.wait_for_timeout(250)
    fill(pg, 'a', 80, 5)
    pg.click('#calibrate-1rm-close-btn'); pg.wait_for_timeout(200)
    check(snap(pg) == before, 'K5 bouton du haut (Annuler) : aucune écriture')
    pg.locator('#exercise-detail-calibrate-btn').click(); pg.wait_for_timeout(250)
    check(pg.locator('#calibrate-weight-a').input_value() == '', 'K5 rouvert : formulaire vide (rien de gardé)')
    fill(pg, 'a', 80, 5); pg.locator('#calibrate-save-btn').click(); pg.wait_for_timeout(300)
    e = ex(pg, 'ex-back-squat')
    check(e['oneRepMax'] == 92.5 and e.get('oneRepMaxEstimated') is True, 'K5 "Enregistrer ce 1RM" : 92,5 écrit et marqué estimé (%s)' % {k: e.get(k) for k in ('oneRepMax', 'oneRepMaxEstimated')})
    check(pg.locator('#exercise-detail-fiche-extra .estimate-pill, #exercise-detail-fiche-extra ~ * .estimate-pill, .estimate-pill').count() >= 1, 'K5 pastille "estimé" visible')
    check(not pg.errors, 'K1 à K5 aucune erreur JS %s' % pg.errors[:1]); pg.context.close()

    # K3 étape 1 obligatoire, plus lourde = étape 2
    pg = load(b, rms={'ex-back-squat': 100})
    open_fiche_cal(pg, 'ex-back-squat')
    fill(pg, 'c', 100, 1)
    check(pg.locator('#calibrate-save-btn').is_disabled() and 'obligatoire' in pg.locator('#calibrate-result-help').inner_text(), 'K3 sans série de l\'étape 1 : enregistrement impossible')
    fill(pg, 'a', 90, 5); fill(pg, 'b', 100, 3); pg.locator('#calibrate-weight-c').fill(''); pg.locator('#calibrate-reps-c').fill('')
    act = pg.locator('#calibrate-estimates .estimate-ref.is-active').inner_text()
    check('110 kg' in act and '3 x 100' in act, 'K3 série la plus lourde = étape 2 (100 kg x 3 = 110) proposée (%s)' % act)
    fill(pg, 'a', 90, 'abc') if False else None
    pg.locator('#calibrate-weight-b').fill(''); pg.locator('#calibrate-reps-b').fill('')
    check(pg.locator('#calibrate-save-btn').is_enabled(), 'K3 étapes 2 et 3 facultatives : étape 1 seule suffit')
    check(not pg.errors, 'K3 aucune erreur JS'); pg.context.close()

    # K2/K4 plafonds de reps, sécurité
    pg = load(b, rms={'ex-power-clean': 80, 'ex-back-squat': 100, 'ex-deadlift': 120})
    open_fiche_cal(pg, 'ex-power-clean')
    safe = pg.locator('#calibrate-safety').inner_text().lower()
    check('1 rep en réserve' in safe and 'échec' in safe and 'pareur' not in safe and 'technique' in safe, 'K4 épaulé : rep en réserve, jamais à l\'échec, pas de pareur (%s)' % safe[:90])
    fill(pg, 'a', 60, 6)
    check('de 1 à 5' in pg.locator('#calibrate-error-a').inner_text() and pg.locator('#calibrate-save-btn').is_disabled(), 'K2 épaulé : 6 reps refusées (1 à 5)')
    fill(pg, 'a', 60, 5)
    check(pg.locator('#calibrate-error-a').inner_text() == '' and '70 kg' in pg.locator('#calibrate-estimates .estimate-ref').first.inner_text(), 'K2 épaulé 60 x 5 : 70 kg')
    txt_all = pg.locator('#calibrate-1rm-body').inner_text().lower()
    check('jusqu\'à l\'échec' not in txt_all and 'à l\'échec' in txt_all and 'jamais à l\'échec' in txt_all, 'K4 aucune consigne d\'aller à l\'échec : seulement "jamais à l\'échec"')
    pg.click('#calibrate-cancel-btn')
    for eid, rep_ok, rep_ko in (('ex-back-squat', 8, 9), ('ex-deadlift', 8, 9)):
        pg.evaluate("(i) => window.__t.openFiche(i)", eid); pg.wait_for_timeout(300)
        pg.locator('#exercise-detail-calibrate-btn').click(); pg.wait_for_timeout(250)
        fill(pg, 'a', 60, rep_ko)
        ko = 'de 1 à 8' in pg.locator('#calibrate-error-a').inner_text() and pg.locator('#calibrate-save-btn').is_disabled()
        fill(pg, 'a', 60, rep_ok)
        ok = pg.locator('#calibrate-error-a').inner_text() == '' and pg.locator('#calibrate-save-btn').is_enabled()
        check(ko and ok, 'K2 %s : %d reps acceptées, %d refusées (1 à 8)' % (eid, rep_ok, rep_ko))
        if eid == 'ex-back-squat':
            s2 = pg.locator('#calibrate-safety').inner_text().lower()
            check('barres de sécurité ou un pareur' in s2 and '1 rep en réserve' in s2, 'K4 squat : rappel pareur ou barres de sécurité')
        pg.click('#calibrate-cancel-btn')
    check(not pg.errors, 'K2/K4 aucune erreur JS %s' % pg.errors[:1]); pg.context.close()
    pg = load(b, rms={'ex-push-press': 50})
    open_fiche_cal(pg, 'ex-push-press')
    check('pareur' in pg.locator('#calibrate-safety').inner_text().lower(), 'K4 développé : rappel pareur ou barres de sécurité'); pg.context.close()

    # K1 sans 1RM ni référence : consigne écrite
    pg = load(b)
    open_fiche_cal(pg, 'ex-back-squat')
    h = pg.locator('#calibrate-hint-a').inner_text()
    check('5 reps' in h and '1 rep en réserve' in h and 'suggérée' not in h, 'K1 sans 1RM : consigne "charge avec laquelle tu peux faire 5 reps en gardant 1 rep en réserve" (%s)' % h)
    fill(pg, 'a', 50, 5)
    check('1RM actuel' not in pg.locator('#calibrate-hint-b').inner_text() and 'ta série 1' in pg.locator('#calibrate-hint-b').inner_text(), 'K1 suggestions suivantes d\'après la série 1 saisie')
    pg.context.close()
    # suggestion depuis un mouvement proche
    pg = load(b, rms={'ex-back-squat': 100})
    open_fiche_cal(pg, 'ex-front-squat')
    check('mouvement proche' in pg.locator('#calibrate-hint-a').inner_text(), 'K1 sans 1RM mais avec un mouvement proche : suggestion d\'après ce mouvement (%s)' % pg.locator('#calibrate-hint-a').inner_text()[:80])
    pg.context.close()

    # K6 Nouveau cycle : Calibrer, rien écrit avant Valider
    pg = load(b, rms={'ex-power-clean': 80})
    new_cycle_open(pg)
    q = pg.locator('.new-cycle-quick', has_text='Hang Power Clean').first
    q.locator('.new-cycle-row').click(); pg.wait_for_timeout(200)
    before = snap(pg)
    q.get_by_role('button', name='Calibrer').click(); pg.wait_for_timeout(300)
    check(pg.locator('#calibrate-1rm-page').is_visible(), 'K6 "Calibrer" ouvre l\'assistant')
    fill(pg, 'a', 60, 5); pg.locator('#calibrate-save-btn').click(); pg.wait_for_timeout(400)
    check('70' in pg.locator('#cycles-drawn-body .cycles-drawn-card-orm').inner_text() and pg.locator('#cycles-drawn-body .estimate-pill').count() == 1, 'K6 aperçu : 70 kg marqué "estimé"')
    check(snap(pg) == before, 'K6 aucune écriture avant Valider')
    pg.click('#cycles-drawn-validate-btn'); pg.wait_for_timeout(500); close_coord(pg)
    e = ex(pg, 'ex-hang-power-clean')
    check(e['oneRepMax'] == 70 and e.get('oneRepMaxEstimated') is True, 'K6 après Valider : 1RM 70 estimé écrit')
    fc = json.loads(pg.evaluate("() => localStorage.getItem('ovryk.forceCycles')"))
    check('ex-hang-power-clean' in fc and fc['ex-hang-power-clean']['one_rm_actuel'] == 70, 'K6 cycle lancé à 70 kg')
    check(not pg.errors, 'K6 aucune erreur JS %s' % pg.errors[:1]); pg.context.close()
    pg = load(b, rms={'ex-power-clean': 80})
    new_cycle_open(pg)
    q = pg.locator('.new-cycle-quick', has_text='Hang Power Clean').first
    q.locator('.new-cycle-row').click(); pg.wait_for_timeout(200)
    before = snap(pg)
    q.get_by_role('button', name='Calibrer').click(); pg.wait_for_timeout(300)
    fill(pg, 'a', 60, 5); pg.click('#calibrate-cancel-btn'); pg.wait_for_timeout(200)
    check(snap(pg) == before and not pg.locator('#cycles-drawn-page').is_visible(), 'K6 annulation : aucune écriture, pas d\'aperçu')
    pg.context.close()

    # K7 export, validation, restauration
    pg = load(b, rms={'ex-back-squat': 100})
    open_fiche_cal(pg, 'ex-back-squat'); fill(pg, 'a', 80, 5); pg.locator('#calibrate-save-btn').click(); pg.wait_for_timeout(300)
    exp = pg.evaluate("() => window.__t.collect()")
    got = [e for e in exp['data']['exercises'] if e['id'] == 'ex-back-squat'][0]
    check(got['oneRepMax'] == 92.5 and got.get('oneRepMaxEstimated') is True, 'K7 export : valeur calibrée et marquage exportés')
    v = pg.evaluate("(x) => window.__t.validate(x)", exp)
    check('error' not in v and [e for e in v['data']['exercises'] if e['id'] == 'ex-back-squat'][0].get('oneRepMaxEstimated') is True, 'K7 validateBackupFile : accepté, champ gardé')
    setrm(pg, {})
    pg.evaluate("(d) => window.__t.apply(d)", v['data'])
    check(ex(pg, 'ex-back-squat')['oneRepMax'] == 92.5 and ex(pg, 'ex-back-squat').get('oneRepMaxEstimated') is True, 'K7 restauration : valeur et marquage reviennent')
    pg.context.close()

    # K7 export réel du 03/12
    if EXPORT and EXPORT.exists():
        E = json.loads(EXPORT.read_text(encoding='utf-8'))
        pg = load(b)
        v = pg.evaluate("(x) => window.__t.validate(x)", E)
        pg.evaluate("(d) => window.__t.apply(d)", v['data']); pg.reload(); pg.wait_for_timeout(600)
        fc0 = pg.evaluate("() => localStorage.getItem('ovryk.forceCycles')")
        ex0 = pg.evaluate("() => localStorage.getItem('ovryk.exercises')"); sess0 = pg.evaluate("() => localStorage.getItem('ovryk.sessions')")
        before = snap(pg)
        pg.evaluate("() => window.__t.openFiche('ex-back-squat')"); pg.wait_for_timeout(400)
        check(pg.locator('#exercise-detail-calibrate-btn').count() == 0, 'réel : Back Squat (cycle C6 en cours) : pas de bouton, le 1RM du cycle n\'est pas modifiable depuis la fiche')
        open_fiche_cal(pg, 'ex-front-squat')
        h = pg.locator('#calibrate-hint-a').inner_text()
        check('suggérée' in h and '85' in pg.locator('#calibrate-1rm-body .estimate-help').first.inner_text(), 'réel : assistant sur Front Squat (1RM 85, sans cycle) : %s' % h[:70])
        fill(pg, 'a', 100, 5)
        pg.click('#calibrate-cancel-btn'); pg.wait_for_timeout(200)
        check(snap(pg) == before, 'réel : annulation, aucune clé modifiée')
        open_fiche_cal(pg, 'ex-front-squat'); fill(pg, 'a', 100, 5); pg.locator('#calibrate-save-btn').click(); pg.wait_for_timeout(300)
        fcs = json.loads(pg.evaluate("() => localStorage.getItem('ovryk.forceCycles')")); orig = json.loads(fc0)
        check(fcs == orig and fcs['ex-deadlift']['cycle_actif'] == 'C5' and fcs['ex-back-squat']['cycle_actif'] == 'C6', 'réel : cycles C5 (Deadlift) et C6 (Back Squat) strictement inchangés après un calibrage enregistré')
        check(pg.evaluate("() => localStorage.getItem('ovryk.sessions')") == sess0, 'réel : 10 séances passées inchangées')
        e = ex(pg, 'ex-front-squat'); eo = [x for x in json.loads(ex0) if x['id'] == 'ex-front-squat'][0]
        diff = {k: (eo.get(k), e.get(k)) for k in set(e) | set(eo) if e.get(k) != eo.get(k)}
        check(set(diff) == {'oneRepMax', 'oneRepMaxEstimated'} and e['oneRepMax'] == 115, 'réel : seul le 1RM du Front Squat change (115, estimé) : %s' % diff)
        others = [x for x in json.loads(pg.evaluate("() => localStorage.getItem('ovryk.exercises')")) if x['id'] != 'ex-front-squat']
        check(others == [x for x in json.loads(ex0) if x['id'] != 'ex-front-squat'], 'réel : les autres exercices identiques')
        check(not pg.errors, 'réel : aucune erreur JS %s' % pg.errors[:1]); pg.context.close()
    b.close()
fails = res.count(False)
print('\n%d échec(s) sur %d contrôles' % (fails, len(res)))
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(1 if fails else 0)
