"""Export de référence identique à main : charge l'export dans la version de référence (main) et dans la version testée,
fait le tour complet des écrans pour la seconde, puis compare les six clés ovryk.* (exercises, routines, sessions, settings,
forceCycles, meta), vérifie C5 Deadlift et C6 Back Squat, les séances, les routines et les exercices.
Le cycle Zercher C22, s'il figure dans cet export, est couvert par les six clés identiques ; le cas fabriqué est dans test_cycles_c37_c50.py.
Usage : python3 compare_export.py <index.html main> <index.html testé> <export de référence .json>
L'export est un fichier personnel, jamais versionné : il est passé en argument, aucun nom ni chemin n'est écrit ici."""
import os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
if len(sys.argv) < 4: sys.exit('Usage : compare_export.py <index.html main> <index.html testé> <export .json>')
D = json.load(open(sys.argv[3]))['data']
KEYS = ['exercises','routines','sessions','settings','forceCycles','meta']
def run(b, html, tour):
    ctx = b.new_context(viewport={'width':390,'height':844}, service_workers='block')
    ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
    pg = ctx.new_page(); errs=[]; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(Path(html).resolve().as_uri()); pg.evaluate("() => { localStorage.clear(); localStorage.setItem('ovryk.muscuPurge','{}'); }")
    for k in KEYS: pg.evaluate("([k,v]) => localStorage.setItem(k,v)", ['ovryk.'+k, json.dumps(D[k])])
    pg.reload(); pg.wait_for_timeout(500); pg.reload(); pg.wait_for_timeout(500)
    if tour:
        for t in ('routine','seance','progression','dashboard'):
            pg.click('.nav-btn[data-target="%s"]'%t); pg.wait_for_timeout(300)
        pg.click('.nav-btn[data-target="routine"]'); pg.wait_for_timeout(200)
        pg.click('#cycle-new-btn'); pg.wait_for_timeout(300); pg.click('#new-cycle-cancel-btn'); pg.wait_for_timeout(200)
        pg.click('.nav-btn[data-target="progression"]'); pg.wait_for_timeout(200)
        pg.click('#history-open-btn'); pg.wait_for_timeout(300)
        pg.evaluate("() => document.querySelectorAll('#history-list .history-row')[0].click()"); pg.wait_for_timeout(300)
        pg.evaluate("() => { document.getElementById('history-detail-page').hidden = true; document.getElementById('history-page').hidden = true; }")
        pg.click('.nav-btn[data-target="dashboard"]'); pg.click('#dash-settings-btn'); pg.wait_for_timeout(300)
        pg.click('#exercise-add-open-btn'); pg.wait_for_timeout(200); pg.click('#exercise-add-cancel-btn')
        pg.reload(); pg.wait_for_timeout(500)
    out = {k: pg.evaluate("(k) => localStorage.getItem(k)", 'ovryk.'+k) for k in KEYS}
    ctx.close(); return out, errs
with sync_playwright() as p:
    b = p.chromium.launch()
    main_out, e1 = run(b, sys.argv[1], False)
    new_out, e2 = run(b, sys.argv[2], True)
    print('erreurs JS main/refonte:', e1[:1], e2[:1])
    for k in KEYS:
        same = main_out[k] == new_out[k]
        print('%-12s identique à main après chargement + tour complet : %s' % (k, same))
    n = {k: json.loads(new_out[k]) for k in KEYS}
    fc = n['forceCycles']
    for ex_id, label in (('ex-back-squat','C6 Back Squat'),('ex-deadlift','C5 Deadlift')):
        o, c = D['forceCycles'][ex_id], fc.get(ex_id)
        print(label, 'cycle', c['cycle_actif'], 'semaine', c['semaine_actuelle'], '1RM', c['one_rm_actuel'], '| champs de l\'export inchangés :', all(c.get(k)==v for k,v in o.items()))
    print('séances : export', len(D['sessions']), '/ maintenant', len(n['sessions']), '| identiques à l\'export :', n['sessions'] == D['sessions'])
    print('routines : export', len(D['routines']), '/ maintenant', len(n['routines']), '| identiques à l\'export :', n['routines'] == D['routines'])
    print('exercices : export', len(D['exercises']), '/ maintenant', len(n['exercises']))
