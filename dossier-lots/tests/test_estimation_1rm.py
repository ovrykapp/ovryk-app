"""Estimation d'un 1RM (PR B). Vérifie :
E1  Epley : 1 à 5 reps (arraché, jeté, épaulé) ou 1 à 8, 1 rep = charge telle quelle, TOUJOURS arrondi à la baisse au 2,5 kg
E2  les 21 ratios validés : valeur = ratio x référence arrondie à la baisse, jamais d'avertissement de cohérence sur le résultat
E3  références : la plus proche d'abord, jamais une référence signalée, estimée ou sans 1RM
E4  interface : choix depuis un mouvement proche (ratio affiché, valeur modifiable, changement de référence), depuis une série, laisser tel quel ; rien n'est écrit avant Valider dans l'aperçu
E5  champ oneRepMaxEstimated : écrit à Valider, conservé au démarrage d'un cycle, effacé par une saisie manuelle et par le test de fin de cycle, sans avertissement de cohérence, pastille "estimé"
E6  export, validateBackupFile, restauration (applyBackupData), migrateSchema (idempotent), fusion des doublons : le champ passe, une valeur invalide est retirée
Usage : python3 test_estimation_1rm.py <index.html>   (copie de test avec accès aux fonctions internes ; serveur inutile)"""
import sys, json, tempfile, shutil, math, random
from pathlib import Path
from playwright.sync_api import sync_playwright

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else 'index.html').resolve()
TMP = Path(tempfile.mkdtemp(prefix='ovryk-est-'))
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

TABLE = {('ex-front-squat','ex-back-squat'):.85, ('ex-back-squat','ex-front-squat'):1.15, ('ex-zercher-squat','ex-back-squat'):.80,
 ('ex-strict-press','ex-push-press'):.80, ('ex-push-press','ex-strict-press'):1.25, ('ex-push-press','ex-push-jerk'):.90, ('ex-push-jerk','ex-push-press'):1.10,
 ('ex-push-jerk','ex-strict-press'):1.35, ('ex-split-jerk','ex-push-press'):1.10, ('ex-squat-clean','ex-power-clean'):1.15, ('ex-power-clean','ex-squat-clean'):.85,
 ('ex-hang-power-clean','ex-power-clean'):.90, ('ex-power-clean','ex-hang-power-clean'):1.10, ('ex-clean-pull','ex-power-clean'):1.10, ('ex-power-clean','ex-clean-pull'):.90,
 ('ex-power-snatch','ex-squat-snatch'):.85, ('ex-squat-snatch','ex-power-snatch'):1.15, ('ex-squat-snatch','ex-squat-clean'):.75, ('ex-squat-clean','ex-squat-snatch'):1.30,
 ('ex-power-clean-jerk','ex-power-clean'):.90, ('ex-power-clean','ex-power-clean-jerk'):1.10}

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = load(b)
    # E1 Epley
    f = lambda i, w, r: pg.evaluate("([i, w, r]) => window.__t.fromSet(i, w, r)", [i, w, r])
    check(f('ex-back-squat', 100, 5) == 115 and f('ex-back-squat', 100, 1) == 100 and f('ex-back-squat', 102, 3) == 110, 'E1 Epley 100x5=115, 100x1=100, 102x3=110 (à la baisse)')
    check(f('ex-back-squat', 100, 8) is not None and f('ex-back-squat', 100, 9) is None and f('ex-back-squat', 100, 0) is None, 'E1 Back Squat : 1 à 8 reps')
    check(f('ex-deadlift', 100, 8) is not None and f('ex-deadlift', 100, 9) is None, 'E1 Deadlift : 1 à 8 reps')
    lim = all(f(i, 80, 5) is not None and f(i, 80, 6) is None for i in ['ex-squat-clean', 'ex-power-clean', 'ex-hang-power-clean', 'ex-power-snatch', 'ex-squat-snatch', 'ex-push-jerk', 'ex-split-jerk', 'ex-clean-jerk', 'ex-power-clean-jerk'])
    check(lim, 'E1 épaulé, arraché, jeté : 1 à 5 reps')
    random.seed(7); bad = 0
    for _ in range(300):
        w = round(random.uniform(20, 200) * 2) / 2; r = random.randint(1, 5)
        v = f('ex-back-squat', w, r)
        raw = w if r == 1 else w * (1 + r / 30)
        if v is None or v % 2.5 != 0 or v > raw + 1e-9 or raw - v >= 2.5 + 1e-9: bad += 1
    check(bad == 0, 'E1 300 séries aléatoires : multiple de 2,5, jamais au dessus, jamais plus de 2,5 en dessous')

    # E2 ratios
    rt = pg.evaluate("() => window.__t.ratios")
    check({(r['target'], r['ref']): r['ratio'] for r in rt} == TABLE, 'E2 les 21 ratios sont ceux validés')
    ok = True
    for (t, ref), ratio in TABLE.items():
        for rm in (47, 66.5, 80, 113, 145):
            setrm(pg, {ref: rm}); pg2 = pg
            r = pg2.evaluate("(t) => window.__t.refs(t)", t)
            want = math.floor(rm * ratio / 2.5 + 1e-9) * 2.5
            if len(r) != 1 or r[0]['id'] != ref or r[0]['value'] != want or want % 2.5 != 0 or want > rm * ratio + 1e-9: ok = False; print('   ', t, ref, rm, r, want)
            else:
                # appliquer l'estimation ne déclenche aucun avertissement de cohérence
                bad = pg2.evaluate("([t, v]) => window.__t.issues(t, v, false).length", [t, want])
                if bad: ok = False; print('   avertissement', t, ref, rm, want)
    check(ok, 'E2 valeur = ratio x référence arrondie à la baisse, sans avertissement de cohérence (21 ratios x 5 valeurs)')

    # E3 références
    pg3 = pg; setrm(pg3, {'ex-squat-clean': 100, 'ex-power-clean': 85, 'ex-hang-power-clean': 78, 'ex-clean-pull': 90})
    r = pg3.evaluate("() => window.__t.refs('ex-power-clean-jerk')")
    check([x['id'] for x in r] == ['ex-power-clean'], 'E3 Power Clean & Jerk : une seule référence (Power Clean)')
    r = pg3.evaluate("() => window.__t.refs('ex-power-clean')")
    check([x['id'] for x in r][0] in ('ex-hang-power-clean', 'ex-clean-pull') and abs(math.log(r[0]['ratio'])) <= abs(math.log(r[-1]['ratio'])) and len(r) == 3,
          'E3 Power Clean : 3 références, la plus proche (ratio le plus proche de 1) en premier : %s' % [(x['id'], x['ratio']) for x in r])
    # référence signalée : Squat Clean 70 sous Power Clean 75 -> Power Clean signalé, Squat Clean aussi
    setrm(pg3, {'ex-squat-clean': 70, 'ex-power-clean': 75})
    check(pg3.evaluate("() => window.__t.refs('ex-hang-power-clean')") == [], 'E3 référence elle même signalée : jamais proposée')
    setrm(pg3, {'ex-power-clean': 80}, {'ex-power-clean': {'oneRepMaxEstimated': True}})
    check(pg3.evaluate("() => window.__t.refs('ex-hang-power-clean')") == [] and pg3.evaluate("() => window.__t.estimated('ex-power-clean')"), 'E3 référence estimée : jamais proposée')
    pg.context.close()

    # E4/E5 interface : aperçu du tirage, rien écrit avant Valider
    pg = load(b, rms={'ex-power-clean': 80, 'ex-squat-clean': 90})
    before = snap(pg)
    new_cycle_open(pg)
    pg.locator('.new-cycle-quick', has_text='Hang Power Clean').first.locator('.new-cycle-row').click(); pg.wait_for_timeout(200)
    pg.locator('.new-cycle-quick', has_text='Hang Power Clean').first.get_by_role('button', name='Estimer').click(); pg.wait_for_timeout(300)
    check(pg.locator('#estimate-1rm-page').is_visible(), 'E4 "Estimer" ouvre le choix')
    btns = pg.locator('#estimate-1rm-body .estimate-ref')
    txt = pg.locator('#estimate-1rm-body').inner_text()
    check(btns.count() == 1 and 'Power Clean' in btns.first.inner_text() and '0,9' in btns.first.inner_text(), 'E4 référence et ratio affichés : %s' % btns.first.inner_text())
    check('Ratio utilisé : 0,9 × 80 kg' in pg.locator('#estimate-ref-ratio').inner_text() and pg.locator('#estimate-ref-value').input_value() == '70', 'E4 ratio utilisé affiché, valeur 70 proposée')
    check(pg.get_by_role('button', name='Laisser tel quel').count() == 1 and 'Epley' in txt and '1 à 5' in txt, 'E4 série récente (Epley 1 à 5 pour un épaulé) et "Laisser tel quel" présents')
    pg.locator('#estimate-ref-value').fill('72.5')
    pg.locator('#estimate-ref-use').click(); pg.wait_for_timeout(300)
    check(pg.locator('#cycles-drawn-body .estimate-pill').count() == 1 and '72.5' in pg.locator('#cycles-drawn-body .cycles-drawn-card-orm').inner_text(), 'E4 aperçu : 1RM 72,5 marqué "estimé" (valeur modifiée gardée)')
    check(snap(pg) == before, 'E4 rien n\'est écrit avant Valider')
    check(pg.locator('#cycles-drawn-body .coherence-reminder').count() == 0, 'E5 pas d\'avertissement de cohérence sur une valeur estimée')
    pg.click('#cycles-drawn-validate-btn'); pg.wait_for_timeout(500)
    close_coord(pg)
    e = ex(pg, 'ex-hang-power-clean')
    check(e['oneRepMax'] == 72.5 and e['oneRepMaxEstimated'] is True, 'E5 Valider écrit 72,5 et oneRepMaxEstimated = true')
    pg.click('.nav-btn[data-target="progression"]'); pg.wait_for_timeout(300)
    check(pg.locator('.progress-rm-card', has_text='Hang Power Clean').locator('.estimate-pill').count() == 1, 'E5 Progrès : pastille "estimé" sur la carte')
    check(not pg.errors, 'aucune erreur JS (E4)')
    pg.context.close()

    # F1 changer de référence, série récente
    pg = load(b, rms={'ex-hang-power-clean': 72.5, 'ex-clean-pull': 88})
    new_cycle_open(pg)
    quick = pg.locator('.new-cycle-quick', has_text='Power Clean').filter(has_not_text='Hang').filter(has_not_text='& Jerk').first
    quick.locator('.new-cycle-row').click(); pg.wait_for_timeout(200)
    quick.get_by_role('button', name='Estimer').click(); pg.wait_for_timeout(300)
    refs = pg.locator('#estimate-1rm-body .estimate-ref')
    check(refs.count() == 2 and 'Hang Power Clean' in refs.nth(0).inner_text() and 'le plus proche' in refs.nth(0).inner_text(), 'F1 deux références, la plus proche en premier : %s' % refs.nth(0).inner_text())
    refs.nth(1).click()
    check('Clean Pull' in pg.locator('#estimate-ref-ratio').inner_text() and pg.locator('#estimate-ref-value').input_value() == '77.5', 'F1 changer de référence met à jour le ratio affiché et la valeur')
    pg.locator('#estimate-set-weight').fill('80'); pg.locator('#estimate-set-reps').fill('6')
    check(pg.locator('#estimate-set-use').is_disabled() and '1 à 5' in pg.locator('#estimate-set-result').inner_text(), 'F1 série : 6 reps refusées pour un épaulé')
    pg.locator('#estimate-set-reps').fill('3')
    check('87,5' in pg.locator('#estimate-set-result').inner_text() and pg.locator('#estimate-set-use').is_enabled(), 'F1 série 80 x 3 : 87,5 kg (Epley, à la baisse)')
    pg.locator('#estimate-set-use').click(); pg.wait_for_timeout(300)
    check('87.5' in pg.locator('#cycles-drawn-body .cycles-drawn-card-orm').inner_text() and pg.locator('#cycles-drawn-body .estimate-pill').count() == 1, 'F1 aperçu : 87,5 marqué "estimé"')
    pg.context.close()

    # F2 fiche : mouvement sans 1RM
    pg = load(b, rms={'ex-power-clean': 80})
    pg.evaluate("() => window.__t.openFiche('ex-hang-power-clean')"); pg.wait_for_timeout(300)
    check(pg.locator('#exercise-detail-estimate-btn').inner_text().lower() == 'estimer le 1rm', 'F2 fiche sans 1RM : bouton "Estimer le 1RM"')
    pg.locator('#exercise-detail-estimate-btn').click(); pg.wait_for_timeout(300)
    before = snap(pg)
    pg.get_by_role('button', name='Laisser tel quel').click(); pg.wait_for_timeout(200)
    check(pg.locator('#estimate-1rm-page').is_hidden() and snap(pg) == before, 'F2 "Laisser tel quel" ne change rien')
    pg.locator('#exercise-detail-estimate-btn').click(); pg.wait_for_timeout(300)
    pg.locator('#estimate-ref-use').click(); pg.wait_for_timeout(300)   # 80 x 0,9 = 72 -> 70
    e = ex(pg, 'ex-hang-power-clean')
    check(e['oneRepMax'] == 70 and e['oneRepMaxEstimated'] is True, 'F2 fiche : estimation validée, écrite à 70 et marquée')
    check(pg.locator('#exercise-detail-fiche-extra .estimate-pill').count() == 1 and pg.locator('#exercise-detail-estimate-btn').count() == 0, 'F2 fiche : pastille "estimé", plus de bouton')
    pg.locator('#progression-exercise-detail-view .exercise-row-orm >> visible=true').first.click(); pg.wait_for_timeout(100)
    inp = pg.locator('#progression-exercise-detail-view .exercise-row-orm-input'); inp.fill('72.5'); inp.press('Enter'); pg.wait_for_timeout(300)
    e = ex(pg, 'ex-hang-power-clean')
    check(e['oneRepMax'] == 72.5 and 'oneRepMaxEstimated' not in e, 'F2 saisie à la main : vraie valeur, marquage effacé')
    check(pg.locator('#exercise-detail-fiche-extra .estimate-pill').count() == 0, 'F2 la pastille disparaît')
    check(not pg.errors, 'aucune erreur JS (F2)')
    pg.context.close()

    # F3 démarrer un cycle sur un 1RM estimé garde le marquage
    pg = load(b, rms={'ex-hang-power-clean': 70}, extra={'ex-hang-power-clean': {'oneRepMaxEstimated': True}})
    new_cycle_open(pg)
    row = pg.locator('.new-cycle-row', has_text='Hang Power Clean').first
    check('estimé' in row.inner_text(), 'F3 liste Nouveau cycle : "(estimé)"')
    row.click(); pg.wait_for_timeout(300)
    check(pg.locator('#cycles-drawn-body .estimate-pill').count() == 1, 'F3 aperçu : "estimé"')
    pg.click('#cycles-drawn-validate-btn'); pg.wait_for_timeout(500); close_coord(pg)
    e = ex(pg, 'ex-hang-power-clean')
    check(e['oneRepMax'] == 70 and e['oneRepMaxEstimated'] is True, 'F3 démarrage du cycle : 1RM 70 toujours marqué estimé')
    pg.context.close()

    # F4 le test de fin de cycle remplace la valeur estimée
    def cy(eid, start, now, hist):
        return {eid: {'exercise_id': eid, 'cycle_actif': 'C25', 'one_rm_actuel': now, 'semaine_actuelle': 7,
                'historique_1rm': [{'date': '2026-11-30T18:00:00.000Z', 'valeur': start}], 'historique_cycles': hist, 'prochain_cycle': None,
                'en_attente_de_validation': True, 'semaines_modifiees': {}, 'test_report_used': False, 'decalage_semaines': 0}}
    done = [{'cycle': 'C25', 'one_rm_avant': 70, 'one_rm_apres': 77.5}]
    pg = load(b, rms={'ex-hang-power-clean': 70}, extra={'ex-hang-power-clean': {'oneRepMaxEstimated': True}}, cycles=cy('ex-hang-power-clean', 70, 77.5, []))
    check(pg.evaluate("() => window.__t.estimated('ex-hang-power-clean')") is True, 'F4 cycle sans test fait : toujours estimé')
    pg.context.close()
    pg = load(b, rms={'ex-hang-power-clean': 70}, extra={'ex-hang-power-clean': {'oneRepMaxEstimated': True}}, cycles=cy('ex-hang-power-clean', 70, 77.5, done))
    check(pg.evaluate("() => window.__t.estimated('ex-hang-power-clean')") is False, 'F4 test fait : plus estimé')
    pg.evaluate("() => window.__t.writeValidated(['ex-hang-power-clean'])")
    e = ex(pg, 'ex-hang-power-clean')
    check(e['oneRepMax'] == 77.5 and 'oneRepMaxEstimated' not in e, 'F4 1RM validé recopié (77,5), marquage effacé')
    pg.context.close()
    pg = load(b, rms={'ex-hang-power-clean': 70}, extra={'ex-hang-power-clean': {'oneRepMaxEstimated': True}}, cycles=cy('ex-hang-power-clean', 70, 70, [dict(done[0], one_rm_apres=70)]))
    pg.evaluate("() => window.__t.writeValidated(['ex-hang-power-clean'])")
    e = ex(pg, 'ex-hang-power-clean')
    check(e['oneRepMax'] == 70 and 'oneRepMaxEstimated' not in e, 'F4 test refait à la même valeur : marquage tout de même effacé')
    pg.context.close()

    # F5 export, validation, restauration, migration
    pg = load(b, rms={'ex-hang-power-clean': 70, 'ex-power-clean': 80}, extra={'ex-hang-power-clean': {'oneRepMaxEstimated': True}})
    exp = pg.evaluate("() => window.__t.collect()")
    got = {e['id']: e.get('oneRepMaxEstimated') for e in exp['data']['exercises'] if e['id'] in ('ex-hang-power-clean', 'ex-power-clean')}
    check(got == {'ex-hang-power-clean': True, 'ex-power-clean': None}, 'F5 export : le champ est exporté')
    v = pg.evaluate("(x) => window.__t.validate(x)", exp)
    vg = {e['id']: e.get('oneRepMaxEstimated') for e in v['data']['exercises'] if e['id'] in ('ex-hang-power-clean', 'ex-power-clean')}
    check('error' not in v and vg == got, 'F5 validateBackupFile : fichier avec champ accepté, champ gardé (checksum compris)')
    bad = json.loads(json.dumps(exp)); bad.pop('summary', None)
    for e in bad['data']['exercises']:
        if e['id'] == 'ex-power-clean': e['oneRepMaxEstimated'] = 'oui'
        if e['id'] == 'ex-hang-power-clean': e['oneRepMax'] = None
    v2 = pg.evaluate("(x) => window.__t.validate(x)", bad)
    vb = {e['id']: ('oneRepMaxEstimated' in e) for e in v2['data']['exercises'] if e['id'] in ('ex-hang-power-clean', 'ex-power-clean')}
    check(vb == {'ex-hang-power-clean': False, 'ex-power-clean': False}, 'F5 validateBackupFile : valeur invalide ou sans 1RM retirée')
    old = json.loads(json.dumps(exp)); old.pop('summary', None)
    for e in old['data']['exercises']: e.pop('oneRepMaxEstimated', None)
    v3 = pg.evaluate("(x) => window.__t.validate(x)", old)
    check('error' not in v3 and not any('oneRepMaxEstimated' in e for e in v3['data']['exercises']), 'F5 ancien export sans le champ : accepté, rien ajouté')
    # restauration : applyBackupData sur le résultat validé
    setrm(pg, {}); 
    pg.evaluate("(d) => window.__t.apply(d)", v['data'])
    check(ex(pg, 'ex-hang-power-clean').get('oneRepMaxEstimated') is True, 'F5 restauration : le champ revient')
    # migrateSchema : retire l'invalide, garde le valide, idempotent
    pg.evaluate("""() => { const l = JSON.parse(localStorage.getItem('ovryk.exercises'));
      l.find(e => e.id === 'ex-power-clean').oneRepMaxEstimated = 'oui';
      l.find(e => e.id === 'ex-back-squat').oneRepMaxEstimated = true;            // sans 1RM
      localStorage.setItem('ovryk.exercises', JSON.stringify(l)); }""")
    pg.reload(); pg.wait_for_timeout(500)
    a1 = pg.evaluate("() => localStorage.getItem('ovryk.exercises')")
    pg.reload(); pg.wait_for_timeout(500)
    a2 = pg.evaluate("() => localStorage.getItem('ovryk.exercises')")
    check('oneRepMaxEstimated' not in ex(pg, 'ex-power-clean') and 'oneRepMaxEstimated' not in ex(pg, 'ex-back-squat') and ex(pg, 'ex-hang-power-clean')['oneRepMaxEstimated'] is True and a1 == a2,
          'F5 migrateSchema : invalide retiré, valide gardé, idempotent')
    pg.context.close()

    # F6 fusion des doublons (ex-snatch -> ex-squat-snatch) : le marquage suit la valeur gardée
    for (fv, ff, tv, tf, want_v, want_f) in [(80, True, 60, False, 80, True), (50, True, 60, False, 60, None), (80, False, 60, True, 80, None)]:
        pg = load(b)
        pg.evaluate("""([fv, ff, tv, tf]) => { const l = JSON.parse(localStorage.getItem('ovryk.exercises'));
          const t = l.find(e => e.id === 'ex-squat-snatch'); const f = JSON.parse(JSON.stringify(t));
          f.id = 'ex-snatch'; f.name = 'Snatch'; f.oneRepMax = fv; if (ff) f.oneRepMaxEstimated = true; else delete f.oneRepMaxEstimated;
          t.oneRepMax = tv; if (tf) t.oneRepMaxEstimated = true; else delete t.oneRepMaxEstimated;
          l.push(f); localStorage.setItem('ovryk.exercises', JSON.stringify(l)); localStorage.removeItem('ovryk.meta'); }""", [fv, ff, tv, tf])
        pg.reload(); pg.wait_for_timeout(500)
        e = ex(pg, 'ex-squat-snatch')
        check(ex(pg, 'ex-snatch') is None and e['oneRepMax'] == want_v and e.get('oneRepMaxEstimated') == want_f,
              'F6 fusion : de %s%s vers %s%s -> %s%s' % (fv, ' estimé' if ff else '', tv, ' estimé' if tf else '', e['oneRepMax'], ' estimé' if e.get('oneRepMaxEstimated') else ''))
        pg.context.close()
    b.close()
fails = res.count(False)
print('\n%d échec(s) sur %d contrôles' % (fails, len(res)))
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(1 if fails else 0)
