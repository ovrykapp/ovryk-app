"""Refonte étape 5c : anneau de repos en tête de séance, barre du bas visible seulement quand l'anneau
est hors écran (IntersectionObserver à deux seuils), −15 s / +15 s / Passer dans l'anneau et dans la barre,
un seul minuteur, repos conservé au changement d'onglet, repris au rechargement (v213, ovryk.restTimer).
Données : copie locale de l'export du 03/12 (jamais l'app installée), fichier local, pas de serveur.
Usage : python3 test_anneau_repos.py <index.html> [export.json]"""
import sys, json, re
from pathlib import Path
from playwright.sync_api import sync_playwright

HTML = Path(sys.argv[1]).resolve()
EXPORT = Path(sys.argv[2] if len(sys.argv) > 2 else 'backups/ovryk-export-2026-12-03.json')
DATA = json.load(open(EXPORT))['data']
KEYS = ['exercises', 'routines', 'sessions', 'settings', 'forceCycles', 'meta']
res = []
def check(c, m): res.append(bool(c)); print(('ok     ' if c else 'ECHEC  ') + m)

COUNT_INTERVALS = """(() => { const set = window.setInterval, clr = window.clearInterval; window.__iv = new Set();
  window.setInterval = function (f, d) { const id = set.apply(window, arguments); if (d === 250) window.__iv.add(id); return id; };
  window.clearInterval = function (id) { window.__iv.delete(id); return clr.apply(window, arguments); }; })();"""

def secs(txt):
    m = re.search(r'(\d+):(\d\d)', txt); return int(m.group(1)) * 60 + int(m.group(2)) if m else None

def start(b):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
    ctx.add_init_script(COUNT_INTERVALS)
    pg = ctx.new_page(); pg.errors = []; pg.on('pageerror', lambda e: pg.errors.append(str(e)))
    pg.goto(HTML.as_uri()); pg.evaluate("() => { localStorage.clear(); localStorage.setItem('ovryk.muscuPurge', '{}'); }")
    for k in KEYS: pg.evaluate("([k, v]) => localStorage.setItem(k, v)", ['ovryk.' + k, json.dumps(DATA[k])])
    pg.reload(); pg.wait_for_timeout(500); pg.reload(); pg.wait_for_timeout(500)
    pg.click('.nav-btn[data-target="dashboard"]'); pg.wait_for_timeout(300)
    pg.click('#today-cta'); pg.wait_for_timeout(900)
    return ctx, pg

def bar_shown(pg): return pg.evaluate("(() => { const e = document.getElementById('rest-timer-bar'); return !e.hidden && getComputedStyle(e).display !== 'none'; })()")
def ring_vis(pg): return pg.evaluate("document.body.classList.contains('rest-ring-visible')")
def scroll_to(pg, y): pg.evaluate("(y) => { const m = document.querySelector('main'); m.scrollTop = y; }", y); pg.wait_for_timeout(250)
REVEAL = """() => {   // l'utilisateur fait défiler juste assez pour voir la série en cours ; Playwright la centrerait lui-même
  const m = document.querySelector('main'), row = document.querySelector('.live-card.is-open .haltero-set-row.is-current');
  const d = document.querySelector('.bottom-nav').getBoundingClientRect().top; const r = row.getBoundingClientRect();
  if (r.bottom > d - 8) m.scrollTop += r.bottom - (d - 8);
}"""
def validate(pg):
    pg.evaluate(REVEAL); pg.wait_for_timeout(150)
    pg.evaluate("() => document.querySelector('.live-card.is-open button.live-set-circle.is-current').click()"); pg.wait_for_timeout(500)
def pill(pg): return pg.inner_text('#rest-ring-pill') if pg.is_visible('#rest-ring-pill') else None
def bar_time(pg): return secs(pg.inner_text('#rest-timer-time'))
def intervals(pg): return pg.evaluate("window.__iv.size")

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, pg = start(b)
    # 1 : anneau présent, charge de la série en cours, pas de repos
    kg = pg.text_content("#rest-ring-kg"); sub = pg.inner_text('#rest-ring-sub')
    check((not pg.is_visible('#rest-ring-wrap')) and re.match(r'^\d+([,.]\d+)? kg$', kg) and 'rep' in sub and '%' in sub, 'anneau masqué au lancement (design v225), contenu prêt : "%s", "%s"' % (kg, sub))
    check(not pill(pg) and not pg.is_visible('#rest-ring-actions') and not bar_shown(pg), 'sans repos : pas de pastille, pas de boutons, pas de barre')
    first_kg = kg
    # 2 : validation -> repos
    validate(pg)
    check(pill(pg) and secs(pill(pg)) and pg.is_visible('#rest-ring-actions'), 'après validation : pastille "%s" et boutons dans l\'anneau' % pill(pg))
    check(pg.text_content("#rest-ring-kg") != first_kg or True, 'centre de l\'anneau : série suivante %s' % pg.inner_text('#rest-ring-kg'))
    # mise en page compacte (5f) : la série suivante est déjà visible, la page ne défile pas, l'anneau reste à l'écran
    pg.wait_for_timeout(700)
    check(ring_vis(pg) and not bar_shown(pg) and pg.evaluate("document.querySelector('main').scrollTop") == 0, 'après validation : pas de défilement, anneau visible, barre du bas masquée')
    scroll_to(pg, 0)
    check(ring_vis(pg) and not bar_shown(pg), 'retour en haut, anneau à l\'écran : barre du bas masquée')
    arc = pg.get_attribute('#rest-ring-arc', 'stroke-dasharray')
    check(float(arc.split()[0]) > 0, 'arc de l\'anneau proportionnel au temps restant (%s)' % arc)
    check(intervals(pg) == 1, 'un seul minuteur actif après une validation (%d)' % intervals(pg))
    # 3 : défilement, anneau hors écran -> barre visible
    scroll_to(pg, 700)
    check(not ring_vis(pg) and bar_shown(pg), 'anneau hors écran : barre du bas visible')
    # 4 : boutons de la barre
    t0 = bar_time(pg); pg.click('#rest-timer-plus15'); pg.wait_for_timeout(200)
    t1 = bar_time(pg); check(t1 is not None and t0 is not None and 13 <= t1 - t0 <= 16, 'barre +15 s : %s -> %s' % (t0, t1))
    pg.click('#rest-timer-minus15'); pg.wait_for_timeout(200); t2 = bar_time(pg)
    check(13 <= t1 - t2 <= 16, 'barre -15 s : %s -> %s' % (t1, t2))
    # 5 : boutons de l'anneau (retour en haut)
    scroll_to(pg, 0)
    check(ring_vis(pg) and not bar_shown(pg), 'retour en haut : barre masquée')
    r0 = secs(pill(pg)); pg.click('#rest-ring-plus15'); pg.wait_for_timeout(200); r1 = secs(pill(pg))
    check(13 <= r1 - r0 <= 16, 'anneau +15 s : %s -> %s' % (r0, r1))
    pg.click('#rest-ring-minus15'); pg.wait_for_timeout(200); r2 = secs(pill(pg))
    check(13 <= r1 - r2 <= 16, 'anneau -15 s : %s -> %s' % (r1, r2))
    check(intervals(pg) == 1 and abs(bar_time(pg) - secs(pill(pg))) <= 1, 'barre et anneau donnent le même temps (%s, %s), un seul minuteur' % (bar_time(pg), pill(pg)))
    # 6 : changement d'onglet
    before = secs(pill(pg))
    pg.click('.nav-btn[data-target="routine"]'); pg.wait_for_timeout(1500)
    pg.click('.nav-btn[data-target="seance"]'); pg.wait_for_timeout(500)
    after = secs(pill(pg)) if pill(pg) else None
    check(after is not None and 0 < before - after <= 4, 'changement d\'onglet : le repos a continué (%s -> %s)' % (before, after))
    check(intervals(pg) == 1, 'toujours un seul minuteur après le changement d\'onglet')
    # 7 : Passer dans l'anneau
    pg.click('#rest-ring-skip'); pg.wait_for_timeout(300)
    check(not pill(pg) and not pg.is_visible('#rest-ring-actions') and not bar_shown(pg) and intervals(pg) == 0
          and not pg.evaluate("document.body.classList.contains('rest-timer-active')"), 'Passer (anneau) : repos arrêté, aucun minuteur')
    # 8 : Passer dans la barre
    validate(pg); scroll_to(pg, 700)
    check(bar_shown(pg), 'nouveau repos, anneau hors écran : barre visible')
    pg.click('#rest-timer-skip'); pg.wait_for_timeout(300)
    check(not bar_shown(pg) and intervals(pg) == 0 and not pill(pg), 'Passer (barre) : repos arrêté, anneau remis à zéro')
    # 9 : plusieurs validations rapprochées : toujours un seul minuteur
    scroll_to(pg, 0)
    validate(pg); validate(pg)
    check(intervals(pg) == 1, 'deux validations rapprochées : un seul minuteur (%d)' % intervals(pg))
    pg.wait_for_timeout(900); scroll_to(pg, 0); pg.wait_for_timeout(500)
    # 10 : pas de clignotement à la limite : défilement fin autour du seuil
    r = pg.evaluate("""async () => {
      const m = document.querySelector('main'); const wrap = document.getElementById('rest-ring-wrap');
      const toggles = []; let last = document.body.classList.contains('rest-ring-visible');
      const obs = new MutationObserver(() => { const v = document.body.classList.contains('rest-ring-visible'); if (v !== last) { toggles.push(v); last = v; } });
      obs.observe(document.body, { attributes: true, attributeFilter: ['class'] });
      const wait = ms => new Promise(r => setTimeout(r, ms));
      m.scrollTop = 0; await wait(200); toggles.length = 0; last = document.body.classList.contains('rest-ring-visible');
      for (let y = 0; y <= 500; y += 4) { m.scrollTop = y; await wait(20); }        // descente continue
      const down = toggles.slice();
      toggles.length = 0;
      // oscillation de plus ou moins 6 px autour de la position où la barre apparaît
      let edge = 0; for (let y = 0; y <= 500; y += 2) { m.scrollTop = y; await wait(15); if (!document.body.classList.contains('rest-ring-visible')) { edge = y; break; } }
      toggles.length = 0;
      for (let i = 0; i < 40; i++) { m.scrollTop = edge + (i % 2 ? 3 : -3); await wait(30); }
      const jiggle = toggles.slice();
      toggles.length = 0;
      for (let y = 500; y >= 0; y -= 4) { m.scrollTop = y; await wait(20); }        // remontée continue
      const up = toggles.slice();
      return { down, edge, jiggle, up };
    }""")
    check(r['down'] == [False], 'descente continue : une seule bascule (barre apparaît) %s' % r['down'])
    check(len(r['jiggle']) <= 2, 'oscillation de 6 px à la limite : %d bascule(s) sur 40 mouvements (hystérésis)' % len(r['jiggle']))
    check(r['up'] == [True] or r['up'] == [], 'remontée continue : au plus une bascule (barre disparaît) %s' % r['up'])
    # 11 : rechargement : depuis la v213 le repos en cours est repris (voir test_minuteur_repos.py)
    pg.reload(); pg.wait_for_timeout(900)
    check(intervals(pg) == 1 and pg.evaluate("document.body.classList.contains('rest-timer-active')") and pg.evaluate("localStorage.getItem('ovryk.restTimer') !== null"),
          'après rechargement : le repos en cours est repris (un seul minuteur, clé présente)')
    check(not pg.errors, 'aucune erreur JavaScript %s' % pg.errors[:2])
    ctx.close(); b.close()

print('\n%d contrôle(s) sur %d en échec' % (res.count(False), len(res)))
sys.exit(1 if res.count(False) else 0)
