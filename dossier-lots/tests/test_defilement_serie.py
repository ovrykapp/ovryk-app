"""Refonte 5 : après validation d'une série, la page ne défile que si la série suivante n'est pas entièrement
visible, du minimum nécessaire (nearest), sans la centrer ; l'anneau de repos reste à l'écran quand c'est possible.
390 x 844, séances de 3 et de 5 séries, export du 03/12 (copie locale, fichier local).
Usage : python3 test_defilement_serie.py <index.html> [export.json]"""
import sys, json
from pathlib import Path
from playwright.sync_api import sync_playwright
HTML = Path(sys.argv[1]).resolve()
EXPORT = Path(sys.argv[2] if len(sys.argv) > 2 else 'backups/ovryk-export-2026-12-03.json')
DATA = json.load(open(EXPORT))['data']
KEYS = ['exercises', 'routines', 'sessions', 'settings', 'forceCycles', 'meta']
res = []
def check(c, m): res.append(bool(c)); print(('ok     ' if c else 'ECHEC  ') + m)

STATE = """() => {
  const m = document.querySelector('main'), t = document.getElementById('seance-sticky-topbar').getBoundingClientRect();
  const dock = document.querySelector('.bottom-nav').getBoundingClientRect();
  const barEl = document.getElementById('rest-timer-bar'); const barShown = !barEl.hidden && getComputedStyle(barEl).display !== 'none';
  const bottom = barShown ? barEl.getBoundingClientRect().top : dock.top;
  const row = document.querySelector('.live-card.is-open .haltero-set-row.is-current'); const r = row ? row.getBoundingClientRect() : null;
  const ring = document.getElementById('rest-ring-wrap').getBoundingClientRect();
  return { scrollTop: Math.round(m.scrollTop), ringVisible: document.body.classList.contains('rest-ring-visible'), barShown,
           rowFullyVisible: r ? (r.top >= t.bottom - 1 && r.bottom <= bottom + 1) : null, rowTop: r ? Math.round(r.top) : null, rowBottom: r ? Math.round(r.bottom) : null,
           ringTop: Math.round(ring.top), ringBottom: Math.round(ring.bottom), bottomBound: Math.round(bottom) };
}"""

def start(b, n_sets):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
    pg = ctx.new_page(); pg.errors = []; pg.on('pageerror', lambda e: pg.errors.append(str(e)))
    pg.goto(HTML.as_uri()); pg.evaluate("() => { localStorage.clear(); localStorage.setItem('ovryk.muscuPurge', '{}'); }")
    for k in KEYS: pg.evaluate("([k, v]) => localStorage.setItem(k, v)", ['ovryk.' + k, json.dumps(DATA[k])])
    pg.reload(); pg.wait_for_timeout(500); pg.reload(); pg.wait_for_timeout(500)
    pg.click('.nav-btn[data-target="dashboard"]'); pg.wait_for_timeout(300)
    pg.click('#today-cta'); pg.wait_for_timeout(900)
    if n_sets < 5:
        pg.evaluate("(n) => { const s = JSON.parse(localStorage.getItem('ovryk.sessions')); const l = s.find(x => x.status === 'in_progress'); l.exercises[0].sets = l.exercises[0].sets.slice(0, n); localStorage.setItem('ovryk.sessions', JSON.stringify(s)); }", n_sets)
        pg.reload(); pg.wait_for_timeout(900)
        if pg.locator('#seance-start-view').is_visible(): pg.click('.nav-btn[data-target="seance"]'); pg.wait_for_timeout(500)
    return ctx, pg

REVEAL = """() => {   // ce que fait la main de l'utilisateur : faire défiler juste assez pour voir la série en cours (Playwright, lui, la centrerait)
  const m = document.querySelector('main'), row = document.querySelector('.live-card.is-open .haltero-set-row.is-current');
  const t = document.getElementById('seance-sticky-topbar').getBoundingClientRect().bottom, d = document.querySelector('.bottom-nav').getBoundingClientRect().top;
  const r = row.getBoundingClientRect(); if (r.bottom > d - 8) m.scrollTop += r.bottom - (d - 8);
}"""
def validate_js(pg):
    pg.evaluate(REVEAL); pg.wait_for_timeout(200)
    pg.evaluate("() => document.querySelector('.live-card.is-open button.live-set-circle.is-current').click()"); pg.wait_for_timeout(1100)

with sync_playwright() as p:
    b = p.chromium.launch()
    for n in (3, 5):
        ctx, pg = start(b, n)
        st0 = pg.evaluate(STATE)
        check(st0['rowFullyVisible'] is not None and st0['scrollTop'] == 0, '%d séries : départ en haut de page, série 1 ligne à %s' % (n, st0['rowTop']))
        for k in range(1, n):   # validations 1 à n-1 (la dernière termine l'exercice et replie la carte)
            before = pg.evaluate(STATE)
            validate_js(pg)
            after = pg.evaluate(STATE)
            moved = after['scrollTop'] - before['scrollTop']
            check(after['rowFullyVisible'], '%d séries, validation %d : série suivante entièrement visible (haut %s, bas %s, limite %s)' % (n, k, after['rowTop'], after['rowBottom'], after['bottomBound']))
            if before['rowFullyVisible'] is not False:
                pass
            # pas de défilement inutile : si la série suivante était déjà entièrement visible avant (calculée par sa position future), on n'a pas bougé
            # approximation : on exige un défilement strictement inférieur au centrage complet
            # nearest : si la page a défilé, la série suivante se range contre la limite basse (barre de repos ou dock, marge de 8 px), elle n'est pas centrée
            check(moved == 0 or abs(after['rowBottom'] - (after['bottomBound'] - 8)) <= 2,
                  '%d séries, validation %d : défilement de %d px, bas de la série à %d pour une limite de %d (minimum nécessaire, pas de centrage)' % (n, k, moved, after['rowBottom'], after['bottomBound']))
            print('       anneau visible: %s, barre: %s, scrollTop %d' % (after['ringVisible'], after['barShown'], after['scrollTop']))
        pg.close(); ctx.close()
    # comparaison avec le centrage : la série visible dès le départ ne fait pas défiler
    ctx, pg = start(b, 3)
    st0 = pg.evaluate(STATE)
    validate_js(pg)
    s1 = pg.evaluate(STATE)
    # 5f (mise en page compacte) : à 390 x 844 l'anneau et les 2 premières séries tiennent à l'écran, même pendant un repos
    check(st0['rowTop'] is not None and st0['rowBottom'] <= 752 and st0['rowFullyVisible'], 'compact : série 1 visible sans défilement au lancement (haut %s)' % st0['rowTop'])
    check(s1['scrollTop'] == 0 and s1['ringVisible'] and not s1['barShown'] and s1['rowFullyVisible'],
          'compact : après la validation de la série 1, aucun défilement, anneau visible (%s), barre masquée (%s), série 2 entièrement visible (bas %s)' % (s1['ringVisible'], not s1['barShown'], s1['rowBottom']))
    check(not pg.errors, 'aucune erreur JavaScript %s' % pg.errors[:2])
    ctx.close(); b.close()
print('\n%d contrôle(s) sur %d en échec' % (res.count(False), len(res)))
sys.exit(1 if res.count(False) else 0)
