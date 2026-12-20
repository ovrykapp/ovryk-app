"""Fabrique un export Ovryk DE TEST pour essayer le minuteur EMOM sur un autre appareil.
Aucune donnée personnelle : catalogue par défaut de l'app, trois mouvements génériques, une routine.
  Back Squat   : C41, semaine 3 (EMOM, 6 départs de 60 s)   [cycle choisi à la main : C41 est un cycle de la famille épaulé]
  Deadlift     : C7, semaine 3 (départ fixe toutes les 90 s, 5 départs)
  Strict Press : C50, semaine 2 (EMOM, 3 reps, 6 départs de 60 s)
Le fichier est produit par l'app elle-même (collectAllOvrykData : forme et empreinte valides pour l'import).
Usage : python3 fabriquer_export_emom.py <index.html> <fichier de sortie.json>"""
import sys, json, tempfile, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

SRC = Path(sys.argv[1]).resolve(); OUT = Path(sys.argv[2]).resolve()
TMP = Path(tempfile.mkdtemp(prefix='ovryk-fab-'))
html = SRC.read_text(encoding='utf-8')
marker = "\n  runMuscuPurgeIfNeeded();\n"
assert html.count(marker) == 1
(TMP / 'index.html').write_text(html.replace(marker, "\n  window.__t = { collect: collectAllOvrykData };" + marker), encoding='utf-8')
if (SRC.parent / 'assets').exists(): shutil.copytree(SRC.parent / 'assets', TMP / 'assets')

NOW = '2026-12-01T10:00:00.000Z'
def cyc(eid, cycle, week, rm):
    return {'exercise_id': eid, 'cycle_actif': cycle, 'one_rm_actuel': rm, 'semaine_actuelle': week,
            'historique_1rm': [{'date': NOW, 'valeur': rm}], 'historique_cycles': [], 'prochain_cycle': None,
            'en_attente_de_validation': False, 'semaines_modifiees': {}, 'test_report_used': False, 'decalage_semaines': 0}
LIFTS = {'ex-back-squat': ('C41', 3, 100), 'ex-deadlift': ('C7', 3, 120), 'ex-strict-press': ('C50', 2, 60)}
routine = {'id': 'rt-test-emom', 'name': 'Test EMOM', 'weekdays': [], 'createdAt': NOW, 'updatedAt': NOW,
           'exercises': [{'id': 'rex-test-%d' % i, 'exerciseId': eid, 'restSeconds': 90,
                          'sets': [{'id': 'set-test-%d' % i, 'repType': 'fixed', 'reps': 2, 'weightKg': 40}]} for i, eid in enumerate(LIFTS)]}
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context().new_page()
    pg.goto((TMP / 'index.html').as_uri()); pg.wait_for_timeout(500)
    pg.evaluate("""([lifts, routine, cycles]) => {
      const ex = JSON.parse(localStorage.getItem('ovryk.exercises'));
      ex.forEach(e => { if (lifts[e.id]) e.oneRepMax = lifts[e.id][2]; });
      localStorage.setItem('ovryk.exercises', JSON.stringify(ex));
      localStorage.setItem('ovryk.forceCycles', JSON.stringify(cycles));
      localStorage.setItem('ovryk.routines', JSON.stringify([routine]));
    }""", [LIFTS, routine, {eid: cyc(eid, *v) for eid, v in LIFTS.items()}])
    pg.reload(); pg.wait_for_timeout(500)
    data = pg.evaluate("() => window.__t.collect()")
    b.close()
OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding='utf-8')
print('export de test écrit : %d séances, %d routine, %d exercices, %d cycles' % (len(data['data']['sessions']), len(data['data']['routines']), len(data['data']['exercises']), len(data['data']['forceCycles'])))
