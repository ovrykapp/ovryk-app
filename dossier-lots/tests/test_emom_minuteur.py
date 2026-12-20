"""Lot EMOM, livraison 2 : minuteur par intervalle (ovryk.emom).
Donnees FABRIQUEES, aucun export, aucun reseau. Temps simule (Date.now decale).
Usage : python3 test_emom_minuteur.py <index.html>   (fichier local, pas de serveur)"""
import sys, json, tempfile, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else 'index.html').resolve()
TMP = Path(tempfile.mkdtemp(prefix='ovryk-emomt-'))
res = []
def check(c, m): res.append(bool(c)); print(('ok     ' if c else 'ECHEC  ') + m)

html = SRC.read_text(encoding='utf-8')
marker = "\n  runMuscuPurgeIfNeeded();\n"
assert html.count(marker) == 1
html = html.replace(marker, "\n  window.__t = { startEmom: startEmom, stopEmom: stopEmom, resume: resumeEmomFromStorage, emomPlanFor: emomPlanFor, emomRunning: emomRunning, startRestTimer: startRestTimer, stopRestTimer: stopRestTimer, startRestAfterSet: startRestAfterSet, setActive: function (v) { activeSession = v; }, collect: collectAllOvrykData, wipe: wipeAppDataAndReload, showSeanceStart: showSeanceStart };" + marker)
(TMP / 'index.html').write_text(html, encoding='utf-8')
if (SRC.parent / 'assets').exists(): shutil.copytree(SRC.parent / 'assets', TMP / 'assets')

INIT = """(() => {
  window.__off = 0; const _now = Date.now.bind(Date); Date.now = () => _now() + window.__off;
  window.__alerts = { vibrate: 0, osc: 0 };
  navigator.vibrate = () => { window.__alerts.vibrate++; return true; };
  const AC = window.AudioContext || window.webkitAudioContext;
  if (AC) { const co = AC.prototype.createOscillator; AC.prototype.createOscillator = function () { window.__alerts.osc++; return co.apply(this, arguments); }; }
})();"""

SEX = {'cycleIdUsed': 'C41', 'cycleWeekUsed': 3, 'exerciseName': 'Snatch'}
def others(pg): return pg.evaluate("() => JSON.stringify(Object.keys(localStorage).filter(k => k !== 'ovryk.emom').sort().map(k => [k, localStorage.getItem(k)]))")
def emom_key(pg):
    v = pg.evaluate("() => localStorage.getItem('ovryk.emom')"); return json.loads(v) if v else None
def bar_visible(pg): return pg.evaluate("() => !document.getElementById('emom-bar').hidden")
def rest_visible(pg): return pg.evaluate("() => !document.getElementById('rest-timer-bar').hidden")
def alerts(pg): return pg.evaluate("() => window.__alerts.vibrate")

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
    ctx.add_init_script(INIT)
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto((TMP / 'index.html').as_uri()); pg.wait_for_timeout(500)
    pg.evaluate("() => window.__t.setActive({id: 's1'})")

    # --- intervalles issus de la table, jamais du texte ---
    plan = lambda c, w: pg.evaluate("([c, w]) => window.__t.emomPlanFor({cycleIdUsed: c, cycleWeekUsed: w, exerciseName: 'x'})", [c, w])
    pl = plan('C7', 3);  check(pl and pl['secondes'] == 90 and pl['nombre'] == 5, 'C7 S3 : départ toutes les 90 s, 5 départs (%s)' % pl)
    pl = plan('C17', 3); check(pl and pl['secondes'] == 120, 'C17 S3 : toutes les 2 min (%s)' % pl)
    pl = plan('C41', 3); check(pl and pl['secondes'] == 60 and pl['nombre'] == 6, 'C41 S3 : toutes les minutes, 6 départs (%s)' % pl)
    pl = plan('C16', 1); check(pl and pl['secondes'] == 60 and pl['nombre'] < 7, 'C16 S1 : seul le bloc d\'échauffement (%s)' % pl)
    check(plan('C41', 1) is None and plan('C6', 2) is None, 'semaine ordinaire : pas de minuteur')

    # --- démarrage : état, barre, rien d'autre n'est écrit ---
    before = others(pg)
    pg.evaluate("(s) => window.__t.startEmom(s)", SEX); pg.wait_for_timeout(300)
    k = emom_key(pg)
    check(bar_visible(pg), 'barre EMOM affichée')
    check(k and set(k) == {'seanceId', 'nom', 'secondes', 'minutes', 'debutLe'} and k['secondes'] == 60 and k['minutes'] == 6 and k['seanceId'] == 's1', 'clé ovryk.emom : forme attendue (%s)' % k)
    check(others(pg) == before, 'aucune autre clé touchée au démarrage')
    check(alerts(pg) == 0, 'aucun signal au toucher du bouton')
    txt = pg.inner_text('#emom-name').lower()
    check('préparation' in txt and 'snatch' in txt, 'état préparation affiché (%s)' % txt)
    t0 = pg.inner_text('#emom-time')
    check(t0 in ('0:10', '0:09'), 'décompte de préparation de 10 s (%s)' % t0)
    check(pg.inner_text('#emom-stop').lower() == 'annuler', 'bouton « Annuler » pendant la préparation')
    now0 = pg.evaluate("() => Date.now()")
    check(8000 < k['debutLe'] - now0 <= 10000, 'debutLe fixé à la fin de la préparation (+%d ms)' % (k['debutLe'] - now0))
    # fin de la préparation : signal de départ, premier départ
    pg.evaluate("() => { window.__off = 10300; }"); pg.wait_for_timeout(600)
    check(alerts(pg) == 1, 'signal de départ à la fin des 10 s')
    txt = pg.inner_text('#emom-name').lower()
    check('départ 1 / 6' in txt and 'préparation' not in txt, 'premier départ affiché (%s)' % txt)
    check(pg.inner_text('#emom-stop').lower() == 'arrêter', 'bouton « Arrêter » une fois lancé')
    t1 = pg.inner_text('#emom-time'); check(t1 in ('1:00', '0:59', '0:58'), 'compte à rebours jusqu\'au prochain départ (%s)' % t1)

    # --- passage de minute : signal visuel et sonore ---
    a0 = alerts(pg)
    pg.evaluate("() => { window.__off = 70400; }"); pg.wait_for_timeout(600)
    check('départ 2 / 6' in pg.inner_text('#emom-name').lower(), 'passage au départ 2')
    check(alerts(pg) == a0 + 1, 'un signal au changement de minute')
    # grand saut (retour d'arrière plan) : affichage rattrapé, pas de signal en retard
    a1 = alerts(pg)
    pg.evaluate("() => { window.__off = 200000; }"); pg.wait_for_timeout(600)
    check('départ 4 / 6' in pg.inner_text('#emom-name').lower() and alerts(pg) == a1, 'retour d\'arrière plan : affichage rattrapé sans signal en retard')

    # --- fin ---
    a2 = alerts(pg)
    pg.evaluate("() => { window.__off = 371000; }"); pg.wait_for_timeout(600)
    check(not pg.evaluate("() => window.__t.emomRunning()") and emom_key(pg) is None, 'fin : état et clé supprimés')
    check(alerts(pg) == a2 + 1, 'signal de fin')
    pg.wait_for_timeout(2800)
    check(not bar_visible(pg) and not pg.evaluate("() => document.body.classList.contains('emom-active')"), 'barre rangée après la fin')
    pg.evaluate("() => { window.__off = 0; }")

    # --- cohabitation avec le repos : un seul actif ---
    pg.evaluate("() => window.__t.startRestTimer('Back Squat', 90)"); pg.wait_for_timeout(200)
    check(rest_visible(pg) and pg.evaluate("() => localStorage.getItem('ovryk.restTimer')") is not None, 'repos en cours avant l\'EMOM')
    pg.evaluate("(s) => window.__t.startEmom(s)", SEX); pg.wait_for_timeout(300)
    check(bar_visible(pg) and not rest_visible(pg) and pg.evaluate("() => localStorage.getItem('ovryk.restTimer')") is None, 'lancer l\'EMOM arrête le repos (barre et clé)')
    pg.evaluate("() => window.__t.startRestAfterSet({exerciseName: 'Snatch', restSeconds: 60, cycleIdUsed: 'C41', cycleWeekUsed: 3}, {reps: 2})"); pg.wait_for_timeout(200)
    check(not rest_visible(pg) and pg.evaluate("() => localStorage.getItem('ovryk.restTimer')") is None and bar_visible(pg), 'valider une série pendant l\'EMOM ne lance pas de repos')
    pg.evaluate("() => { window.__t.stopEmom(); window.__t.startRestAfterSet({exerciseName: 'Snatch', restSeconds: 60, cycleIdUsed: 'C41', cycleWeekUsed: 3}, {reps: 2}); }"); pg.wait_for_timeout(200)
    check(rest_visible(pg) and not bar_visible(pg), 'après l\'arrêt de l\'EMOM, le repos automatique revient')
    pg.evaluate("() => window.__t.stopRestTimer()")

    # --- annuler pendant la préparation : rien ne sonne ensuite ---
    pg.evaluate("(s) => window.__t.startEmom(s)", SEX); pg.wait_for_timeout(200)
    a4 = alerts(pg)
    pg.evaluate("() => document.getElementById('emom-stop').click()"); pg.wait_for_timeout(200)
    pg.evaluate("() => { window.__off = 12000; }"); pg.wait_for_timeout(600)
    check(not bar_visible(pg) and emom_key(pg) is None and alerts(pg) == a4, 'Annuler pendant la préparation : barre et clé supprimées, aucun signal ensuite')
    pg.evaluate("() => { window.__off = 0; }")

    # --- Arrêter ---
    pg.evaluate("(s) => window.__t.startEmom(s)", SEX); pg.wait_for_timeout(200)
    pg.evaluate("() => document.getElementById('emom-stop').click()"); pg.wait_for_timeout(200)
    check(not bar_visible(pg) and emom_key(pg) is None, 'Arrêter : barre rangée, clé supprimée')

    # --- reprise après rechargement (état disque simulé) ---
    def resume_with(state, seance='s1'):
        pg.evaluate("() => { window.__t.stopEmom(); window.__t.setActive({id: 's1'}); }")
        pg.evaluate("([s, id]) => { window.__t.setActive({id: id}); localStorage.setItem('ovryk.emom', typeof s === 'string' ? s : JSON.stringify(s)); window.__t.resume(); }", [state, seance])
        pg.wait_for_timeout(200)
        r = (bar_visible(pg), pg.evaluate("() => localStorage.getItem('ovryk.emom')") is not None)
        pg.evaluate("() => { window.__t.stopEmom(); window.__t.setActive({id: 's1'}); }")
        return r
    now = pg.evaluate("() => Date.now()")
    good = {'seanceId': 's1', 'nom': 'Snatch', 'secondes': 60, 'minutes': 6, 'debutLe': now - 150000}
    a3 = alerts(pg)
    check(resume_with(good) == (True, True), 'reprise : minute et compte à rebours retrouvés')
    check(alerts(pg) == a3, 'reprise : ni son ni vibration')
    pg.evaluate("([s]) => { window.__t.setActive({id: 's1'}); localStorage.setItem('ovryk.emom', JSON.stringify(s)); window.__t.resume(); }", [good]); pg.wait_for_timeout(200)
    check('départ 3 / 6' in pg.inner_text('#emom-name').lower(), 'reprise à 2 min 30 : départ 3 / 6')
    pg.evaluate("() => window.__t.stopEmom()")
    # reprise pendant la préparation : préparation reprise, pas de signal à la reprise, signal à la fin des 10 s
    prep = dict(good, debutLe=now + 6000)
    a5 = alerts(pg)
    pg.evaluate("([s]) => { window.__t.setActive({id: 's1'}); localStorage.setItem('ovryk.emom', JSON.stringify(s)); window.__t.resume(); }", [prep]); pg.wait_for_timeout(300)
    check('préparation' in pg.inner_text('#emom-name').lower() and alerts(pg) == a5, 'reprise pendant la préparation : préparation reprise, sans signal')
    pg.evaluate("() => { window.__off = 6300; }"); pg.wait_for_timeout(600)
    check(alerts(pg) == a5 + 1 and 'départ 1 / 6' in pg.inner_text('#emom-name').lower(), 'reprise : le signal de départ sonne à la fin de la préparation')
    pg.evaluate("() => { window.__t.stopEmom(); window.__off = 0; }")
    bads = {'terminé': dict(good, debutLe=now - 400000), 'autre séance': good, 'nom invalide': dict(good, nom=5), 'secondes trop courtes': dict(good, secondes=5),
            'trop de minutes': dict(good, minutes=99), 'départ dans le futur': dict(good, debutLe=now + 600000), 'JSON abîmé': '{oups', 'tableau': '[]'}
    for name, st in bads.items():
        r = resume_with(st, 'autre' if name == 'autre séance' else 's1')
        check(r == (False, False), 'état invalide (%s) : rien affiché, clé supprimée' % name)

    # --- jamais exporté ; effacé par Réinitialiser ---
    pg.evaluate("(s) => window.__t.startEmom(s)", SEX); pg.wait_for_timeout(200)
    exp = pg.evaluate("() => JSON.stringify(window.__t.collect())")
    check('emom' not in exp.lower().replace('"emom"', '') and 'debutLe' not in exp, 'ovryk.emom absente de l\'export')
    check(emom_key(pg) is not None, 'EMOM en cours avant Réinitialiser')
    pg.evaluate("() => { const o = Storage.prototype.removeItem; Storage.prototype.removeItem = function (k) { const l = JSON.parse(sessionStorage.getItem('__rm') || '[]'); l.push(k); sessionStorage.setItem('__rm', JSON.stringify(l)); return o.apply(this, arguments); }; window.__t.wipe(); }"); pg.wait_for_timeout(900)
    check('ovryk.emom' in json.loads(pg.evaluate("() => sessionStorage.getItem('__rm') || '[]'")) and emom_key(pg) is None, 'Réinitialiser efface explicitement ovryk.emom')

    # --- fin ou abandon de séance ---
    pg.evaluate("() => window.__t.setActive({id: 's1'})")
    pg.evaluate("(s) => window.__t.startEmom(s)", SEX); pg.wait_for_timeout(200)
    pg.evaluate("() => window.__t.showSeanceStart()"); pg.wait_for_timeout(200)
    check(emom_key(pg) is None and not bar_visible(pg), 'fin ou abandon de séance : EMOM arrêté')

    # --- dans une vraie séance : carte, bouton, barre, validation, rechargement ---
    now_iso = '2026-12-01T10:00:00.000Z'
    cyc = {'exercise_id': 'ex-power-snatch', 'cycle_actif': 'C41', 'one_rm_actuel': 60, 'semaine_actuelle': 3,
           'historique_1rm': [{'date': now_iso, 'valeur': 60}], 'historique_cycles': [], 'prochain_cycle': None,
           'en_attente_de_validation': False, 'semaines_modifiees': {}, 'test_report_used': False, 'decalage_semaines': 0}
    routine = {'id': 'r-emom', 'name': 'Test EMOM', 'weekdays': [], 'updatedAt': now_iso, 'createdAt': now_iso,
               'exercises': [{'exerciseId': 'ex-power-snatch', 'restSeconds': 60, 'sets': [{'reps': 2, 'weight': 40, 'weightKg': 40}]}]}
    ctx2 = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
    ctx2.add_init_script(INIT)
    q = ctx2.new_page(); q.on('pageerror', lambda e: errs.append(str(e)))
    q.goto((TMP / 'index.html').as_uri()); q.wait_for_timeout(400)
    q.evaluate("([c, r]) => { const ex = JSON.parse(localStorage.getItem('ovryk.exercises')); ex.forEach(e => { if (e.id === 'ex-power-snatch') e.oneRepMax = 60; }); localStorage.setItem('ovryk.exercises', JSON.stringify(ex)); localStorage.setItem('ovryk.forceCycles', JSON.stringify({'ex-power-snatch': c})); localStorage.setItem('ovryk.routines', JSON.stringify([r])); }", [cyc, routine])
    q.reload(); q.wait_for_timeout(500)
    q.click('.nav-btn[data-target="seance"]'); q.wait_for_timeout(300)
    q.evaluate("() => window.__ovrykTest.launchRoutine('r-emom', 'onair')"); q.wait_for_timeout(900)
    card_txt = q.evaluate("() => (document.querySelector('.live-card.is-open') || document.querySelector('.live-card') || document.body).innerText")
    check('EMOM : 2 reps toutes les minutes pendant 6 min' in card_txt, 'carte de séance : ligne EMOM affichée')
    btn = q.locator('.live-emom-start')
    check(btn.count() == 1 and 'lancer l' in btn.inner_text().lower(), 'carte de séance : bouton de départ (%s)' % (btn.inner_text() if btn.count() else '-'))
    before = others(q)
    btn.click(); q.wait_for_timeout(500)
    check(q.is_visible('#emom-bar') and emom_key(q) is not None, 'bouton : barre EMOM visible et clé écrite')
    check(q.evaluate("() => { const r = document.getElementById('emom-bar').getBoundingClientRect(); return r.bottom <= window.innerHeight && r.height > 20; }"), 'barre EMOM dans l\'écran')
    check('préparation' in q.inner_text('#emom-name').lower(), 'bouton : la barre démarre en préparation')
    check(btn.is_disabled() and 'en cours' in btn.inner_text().lower(), 'bouton : devient « EMOM en cours »')
    q.evaluate("() => { const m = document.querySelector('main'); const row = document.querySelector('.live-card.is-open .haltero-set-row.is-current, .live-card.is-open .muscu-set-row.is-current'); if (row) { const d = document.querySelector('.bottom-nav').getBoundingClientRect().top; const r = row.getBoundingClientRect(); const bar = document.getElementById('emom-bar').getBoundingClientRect(); if (r.bottom > bar.top - 8) m.scrollTop += r.bottom - (bar.top - 8); } }"); q.wait_for_timeout(150)
    q.evaluate("() => document.querySelector('.live-card.is-open button.live-set-circle.is-current').click()"); q.wait_for_timeout(600)
    check(not q.is_visible('#rest-timer-bar') and q.evaluate("() => localStorage.getItem('ovryk.restTimer')") is None, 'série validée pendant l\'EMOM : pas de repos')
    check(q.is_visible('#emom-bar'), 'la barre EMOM reste affichée après validation')
    k0 = emom_key(q)
    q.reload(); q.wait_for_timeout(900)
    check('préparation' in q.inner_text('#emom-name').lower(), 'rechargement pendant la préparation : préparation reprise')
    k1 = emom_key(q)
    check(k1 is not None and k1['debutLe'] == k0['debutLe'], 'rechargement : état conservé')
    check(q.is_visible('#emom-bar'), 'rechargement : barre EMOM reprise')
    ctx2.close()
    check(not errs, 'aucune erreur JavaScript %s' % errs[:2])
    b.close()

print('\n%d contrôle(s) sur %d en échec' % (res.count(False), len(res)))
sys.exit(1 if res.count(False) else 0)
