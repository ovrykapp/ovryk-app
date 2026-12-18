"""Refonte étape 6 : écran Progrès (cartes de 1RM, graphique par cycle, dernières séances).
Compare avec la version d'avant (index.html avant) sur l'export du 03/12 : fiches Back Squat et Deadlift identiques,
aucune clé ovryk.* modifiée, marques « terminé » et « remplacé par » conservées.
Usage : python3 test_progres.py <index.html après> <index.html avant> [export.json]"""
import sys, json, copy
from pathlib import Path
from playwright.sync_api import sync_playwright
NEW = Path(sys.argv[1]).resolve(); OLD = Path(sys.argv[2]).resolve()
EXPORT = Path(sys.argv[3] if len(sys.argv) > 3 else 'backups/ovryk-export-2026-12-03.json')
DATA = json.load(open(EXPORT))['data']
KEYS = ['exercises', 'routines', 'sessions', 'settings', 'forceCycles', 'meta']
res = []
def check(c, m): res.append(bool(c)); print(('ok     ' if c else 'ECHEC  ') + m)

def hc(c, a, b): return {'cycle': c, 'debut': '2026-09-01T00:00:00.000Z', 'fin': '2026-10-01T00:00:00.000Z', 'seances': 6, 'seances_prevues': 7, 'reussite_pct': 90, 'one_rm_avant': a, 'one_rm_apres': b}
def replaced_data():
    d = copy.deepcopy(DATA)
    d['forceCycles']['ex-deadlift']['historique_cycles'] = [hc('C1', 100, 110), hc('C2', 110, 118), hc('C3', 118, 125)]
    bs = d['forceCycles']['ex-back-squat']
    bs['historique_cycles'] = [hc('C4', 90, 100), hc('C5', 100, 105), hc('C6', 105, 112)]
    bs['one_rm_actuel'] = 112; bs['en_attente_de_validation'] = True; bs['remplace_par'] = 'ex-front-squat'
    return d

def load(b, html, data):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
    pg = ctx.new_page(); pg.errors = []; pg.on('pageerror', lambda e: pg.errors.append(str(e)))
    pg.goto(html.as_uri()); pg.evaluate("() => { localStorage.clear(); localStorage.setItem('ovryk.muscuPurge', '{}'); }")
    for k in KEYS: pg.evaluate("([k, v]) => localStorage.setItem(k, v)", ['ovryk.' + k, json.dumps(data[k])])
    pg.reload(); pg.wait_for_timeout(500); pg.reload(); pg.wait_for_timeout(500)
    return ctx, pg

def store(pg): return pg.evaluate("() => { const o = {}; for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); if (k.startsWith('ovryk.') && !k.startsWith('ovryk.backup')) o[k] = localStorage.getItem(k); } return o; }")

def open_fiche(pg, name):
    pg.click('.nav-btn[data-target="progression"]'); pg.wait_for_timeout(300)
    pg.locator('#progression-lifting-list .picker-row', has_text=name).first.click(); pg.wait_for_timeout(400)
    t = pg.inner_text('#progression-exercise-detail-view')
    pg.click('#exercise-detail-back-btn'); pg.wait_for_timeout(300)
    return t

with sync_playwright() as p:
    b = p.chromium.launch()
    # 1 : export réel, lecture seule, fiches identiques à l'ancienne version
    ctxN, n = load(b, NEW, DATA); ctxO, o = load(b, OLD, DATA)
    before = store(n)
    n.click('.nav-btn[data-target="progression"]'); n.wait_for_timeout(400)
    cards = n.locator('.progress-rm-card')
    names = cards.all_inner_texts()
    check(cards.count() >= 2 and 'Back Squat' in names[0] and '110' in names[0] and 'Deadlift' in names[1] and '130' in names[1], 'cartes de 1RM : %s' % [x.replace('\n', ' ') for x in names[:3]])
    check(n.locator('.progress-rm-card.is-active').count() == 1 and 'Back Squat' in n.inner_text('#progress-chart-card'), 'un mouvement sélectionné, graphique « 1RM Back Squat par cycle »')
    n.locator('.progress-rm-card', has_text='Deadlift').first.click(); n.wait_for_timeout(200)
    check('Deadlift' in n.inner_text('#progress-chart-card') and '130' in n.inner_text('#progress-chart-card'), 'sélection d\'une autre carte : graphique Deadlift, 130 kg')
    check(n.locator('.progress-recent-row').count() == 4, '4 dernières séances affichées')
    n.locator('.progress-recent-row').first.click(); n.wait_for_timeout(400)
    check(n.is_visible('#history-detail-page'), 'une ligne de séance ouvre le détail de la séance')
    n.evaluate("() => document.getElementById('history-detail-page').hidden = true")
    check(n.evaluate("document.documentElement.scrollWidth <= 390"), 'aucun débordement horizontal à 390 px')
    for name in ('Back Squat', 'Deadlift'):
        check(open_fiche(n, name) == open_fiche(o, name), 'fiche %s identique à celle d\'avant (hero, historique, graphiques)' % name)
    check(store(n) == before, 'aucune clé ovryk.* modifiée par la consultation de Progrès')
    check(not n.errors, 'aucune erreur JavaScript %s' % n.errors[:2])
    ctxN.close(); ctxO.close()
    # 2 : cycles terminés et remplacés
    d = replaced_data()
    ctxN, n = load(b, NEW, d); ctxO, o = load(b, OLD, d)
    n.click('.nav-btn[data-target="progression"]'); n.wait_for_timeout(400)
    card = n.locator('.progress-rm-card', has_text='Back Squat').first.inner_text()
    chart = n.inner_text('#progress-chart-card')
    check('terminé' in card and '112' in card, 'carte Back Squat : « %s »' % card.replace('\n', ' '))
    check('terminé, remplacé par Front Squat' in chart, 'graphique : « Cycle 6 terminé, remplacé par Front Squat »')
    labels = n.evaluate("[...document.querySelectorAll('#progress-chart-card svg text')].map(t => t.textContent)")
    check(all(x in labels for x in ['Cycle 4', 'Cycle 5', 'Cycle 6', '112 kg']), 'graphique : 3 cycles en abscisse, dernier 1RM 112 kg %s' % labels)
    n.locator('.progress-rm-card', has_text='Deadlift').first.click(); n.wait_for_timeout(200)
    labels = n.evaluate("[...document.querySelectorAll('#progress-chart-card svg text')].map(t => t.textContent)")
    check(all(x in labels for x in ['Cycle 1', 'Cycle 2', 'Cycle 3', 'Cycle 5', '130 kg']), 'Deadlift : cycles 1, 2, 3 terminés puis cycle 5 en cours, 130 kg %s' % labels)
    # marques de la liste complète et de la fiche, comme avant
    for pg, tag in ((n, 'après'), (o, 'avant')):
        pg.click('.nav-btn[data-target="progression"]'); pg.wait_for_timeout(300)
    rowN = n.locator('#progression-lifting-list .picker-row', has_text='Back Squat').first.inner_text()
    rowO = o.locator('#progression-lifting-list .picker-row', has_text='Back Squat').first.inner_text()
    check(rowN == rowO and 'terminé' in rowN, 'liste complète : « %s » identique à avant' % rowN.replace('\n', ' '))
    ficheN = open_fiche(n, 'Back Squat'); ficheO = open_fiche(o, 'Back Squat')
    check(ficheN == ficheO and 'remplacé par Front Squat' in ficheN, 'fiche : « remplacé par Front Squat » conservé, identique à avant')
    check(not n.errors, 'aucune erreur JavaScript %s' % n.errors[:2])
    ctxN.close(); ctxO.close()
    b.close()
print('\n%d contrôle(s) sur %d en échec' % (res.count(False), len(res)))
sys.exit(1 if res.count(False) else 0)
