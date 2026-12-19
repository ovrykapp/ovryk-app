"""Minuteur de repos qui survit au rechargement (v213). Clé ovryk.restTimer = {nom, total, finLe, seanceId}.
M1  repos de 90 s : la clé est écrite au démarrage, rechargement : reprise avec le temps restant exact (barre et anneau)
M2  rechargement après la fin : aucun minuteur, aucun son, aucune vibration, aucune notification, clé supprimée
M3  retour d'arrière-plan (visibilitychange, pageshow) : temps restant juste, calculé par finLe moins maintenant
M4  clé corrompue ou incohérente (JSON invalide, finLe absent, total négatif ou nul, plus de 60 min, type faux) : ignorée, supprimée, aucune erreur
M5  séance annulée ou terminée pendant un repos : clé supprimée ; séance disparue au rechargement : clé supprimée
M6  nouveau repos pendant un repos : un seul minuteur (un seul intervalle), une seule clé
M7  "Réinitialiser" efface la clé ; +15 s met la clé à jour ; "Passer" la supprime ; fin naturelle la supprime
M8  la clé n'est jamais exportée ni importée ni restaurée ; aucune autre clé modifiée par un repos
Usage : python3 test_minuteur_repos.py <index.html> [export.json]   (serveur sur 127.0.0.1:8765 pour M7, sinon M7 est ignoré)"""
import sys, json, re, tempfile, shutil, os, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

HTML = Path(sys.argv[1]).resolve()
EXPORT = Path(sys.argv[2] if len(sys.argv) > 2 else 'backups/ovryk-export-2026-12-03.json')
DATA = json.load(open(EXPORT))['data']
KEYS = ['exercises', 'routines', 'sessions', 'settings', 'forceCycles', 'meta']
URL = os.environ.get('OVRYK_URL', 'http://127.0.0.1:8765/index.html')
res = []
def check(c, m): res.append(bool(c)); print(('ok     ' if c else 'ECHEC  ') + m)

TMP = Path(tempfile.mkdtemp(prefix='ovryk-rest-'))
marker = "\n  runMuscuPurgeIfNeeded();\n"
src = HTML.read_text(encoding='utf-8'); assert src.count(marker) == 1
(TMP / 'index.html').write_text(src.replace(marker, "\n  window.__t = { collect: collectAllOvrykData, validate: validateBackupFile, apply: applyBackupData };\n  runMuscuPurgeIfNeeded();\n"), encoding='utf-8')
if (HTML.parent / 'assets').exists(): shutil.copytree(HTML.parent / 'assets', TMP / 'assets')
COPY = TMP / 'index.html'

INIT = """(() => {
  window.__off = 0; const _now = Date.now.bind(Date); Date.now = () => _now() + window.__off;
  window.__alerts = { vibrate: 0, osc: 0, notif: 0 };
  navigator.vibrate = () => { window.__alerts.vibrate++; return true; };
  const AC = window.AudioContext || window.webkitAudioContext;
  if (AC) { const co = AC.prototype.createOscillator; AC.prototype.createOscillator = function () { window.__alerts.osc++; return co.apply(this, arguments); }; }
  if (window.ServiceWorkerRegistration) ServiceWorkerRegistration.prototype.showNotification = function () { window.__alerts.notif++; return Promise.resolve(); };
  const set = window.setInterval, clr = window.clearInterval; window.__iv = new Set();
  window.setInterval = function (f, d) { const id = set.apply(window, arguments); if (d === 250) window.__iv.add(id); return id; };
  window.clearInterval = function (id) { window.__iv.delete(id); return clr.apply(window, arguments); };
})();"""

def secs(txt):
    m = re.search(r'(\d+):(\d\d)', txt or ''); return int(m.group(1)) * 60 + int(m.group(2)) if m else None
def boot(b, url, fresh=True):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
    ctx.add_init_script(INIT)
    pg = ctx.new_page(); pg.errors = []; pg.on('pageerror', lambda e: pg.errors.append(str(e)))
    pg.goto(url); pg.evaluate("() => { localStorage.clear(); localStorage.setItem('ovryk.muscuPurge', '{}'); }")
    for k in KEYS: pg.evaluate("([k, v]) => localStorage.setItem(k, v)", ['ovryk.' + k, json.dumps(DATA[k])])
    pg.reload(); pg.wait_for_timeout(500); pg.reload(); pg.wait_for_timeout(500)
    pg.click('.nav-btn[data-target="dashboard"]'); pg.wait_for_timeout(300)
    pg.click('#today-cta'); pg.wait_for_timeout(900)
    return ctx, pg
REVEAL = """() => { const m = document.querySelector('main'), row = document.querySelector('.live-card.is-open .haltero-set-row.is-current, .live-card.is-open .muscu-set-row.is-current');
  if (!row) return; const d = document.querySelector('.bottom-nav').getBoundingClientRect().top; const r = row.getBoundingClientRect(); if (r.bottom > d - 8) m.scrollTop += r.bottom - (d - 8); }"""
def validate(pg):
    pg.evaluate(REVEAL); pg.wait_for_timeout(150)
    pg.evaluate("() => document.querySelector('.live-card.is-open button.live-set-circle.is-current').click()"); pg.wait_for_timeout(500)
def key(pg):
    v = pg.evaluate("() => localStorage.getItem('ovryk.restTimer')"); return json.loads(v) if v else None
def raw(pg): return pg.evaluate("() => localStorage.getItem('ovryk.restTimer')")
def others(pg): return pg.evaluate("() => JSON.stringify(Object.keys(localStorage).filter(k => k.startsWith('ovryk.') && k !== 'ovryk.restTimer' && !k.startsWith('ovryk.backup.')).sort().map(k => [k, localStorage.getItem(k)]))")
def bar_on(pg): return pg.evaluate("document.body.classList.contains('rest-timer-active') && !document.getElementById('rest-timer-bar').hidden")
def bar_t(pg): return secs(pg.inner_text('#rest-timer-time'))
def pill_t(pg): return secs(pg.inner_text('#rest-ring-pill')) if pg.is_visible('#rest-ring-pill') else None
def ivs(pg): return pg.evaluate("window.__iv.size")
def alerts(pg): return pg.evaluate("window.__alerts")
def reload(pg, ms=900): pg.reload(); pg.wait_for_timeout(ms)

with sync_playwright() as p:
    b = p.chromium.launch()
    # M1 : repos réel, rechargement
    ctx, pg = boot(b, HTML.as_uri())
    check(key(pg) is None and not bar_on(pg), 'M1 avant tout repos : aucune clé, aucune barre')
    before = others(pg)
    validate(pg)
    k = key(pg)
    check(k and set(k) == {'nom', 'total', 'finLe', 'seanceId'} and isinstance(k['nom'], str) and k['total'] > 0 and k['finLe'] > 1e12, 'M1 clé écrite au démarrage du repos : %s' % k)
    t0 = k['total']; 
    pg.wait_for_timeout(2500)
    reload(pg)
    k2 = key(pg)
    check(k2 and k2['finLe'] == k['finLe'] and bar_on(pg) and ivs(pg) == 1, 'M1 après rechargement : même finLe, barre active, un seul intervalle')
    left = (k['finLe'] - pg.evaluate("Date.now()")) / 1000
    check(abs(bar_t(pg) - round(left)) <= 1 and pill_t(pg) is not None and abs(pill_t(pg) - round(left)) <= 1, 'M1 barre %s s et anneau %s s = temps restant exact (%.1f s)' % (bar_t(pg), pill_t(pg), left))
    check(0 < left < t0, 'M1 le temps restant est entre 0 et la durée totale (%.1f / %s s)' % (left, t0))
    w = pg.evaluate("document.getElementById('rest-timer-fill').style.width")
    check(abs(float(w.strip('%')) - 100 * left / t0) < 2.5, 'M1 remplissage de la barre cohérent (%s pour %.1f %%)' % (w, 100 * left / t0))
    check(alerts(pg) == {'vibrate': 0, 'osc': 0, 'notif': 0}, 'M1 reprise silencieuse : aucun son, vibration ni notification')
    # M1 bis : repos de 90 s, rechargement "à 30 s" (finLe décalé comme si 30 s s'étaient écoulées)
    pg.evaluate("""() => { const k = JSON.parse(localStorage.getItem('ovryk.restTimer')); k.total = 90; k.finLe = Date.now() + 60000; localStorage.setItem('ovryk.restTimer', JSON.stringify(k)); }""")
    reload(pg)
    check(55 <= bar_t(pg) <= 60 and 55 <= pill_t(pg) <= 60 and bar_on(pg), 'M1 repos de 90 s rechargé à 30 s : reprise à environ 60 s (barre %s, anneau %s)' % (bar_t(pg), pill_t(pg)))
    check(not pg.errors, 'M1 aucune erreur JS %s' % pg.errors[:1])
    # fin naturelle de la reprise : son, notification absente (premier plan), clé supprimée
    pg.evaluate("() => { const k = JSON.parse(localStorage.getItem('ovryk.restTimer')); k.finLe = Date.now() + 1200; localStorage.setItem('ovryk.restTimer', JSON.stringify(k)); }")
    reload(pg, 400)
    pg.click('main', position={'x': 5, 'y': 5}); pg.wait_for_timeout(1900)
    check(key(pg) is None, 'M7 fin naturelle d\'un repos repris : clé supprimée')
    check(alerts(pg)['vibrate'] >= 1, 'M7 fin naturelle après reprise : l\'alerte (vibration) est bien jouée une fois')
    pg.wait_for_timeout(1700)
    check(not bar_on(pg) and ivs(pg) == 0, 'M7 barre masquée et plus d\'intervalle après la fin')
    ctx.close()

    # M2 : rechargement après la fin
    ctx, pg = boot(b, HTML.as_uri()); validate(pg)
    pg.evaluate("() => { const k = JSON.parse(localStorage.getItem('ovryk.restTimer')); k.finLe = Date.now() - 20000; localStorage.setItem('ovryk.restTimer', JSON.stringify(k)); }")
    reload(pg)
    check(key(pg) is None and not bar_on(pg) and ivs(pg) == 0, 'M2 finLe passé : aucun minuteur, aucun intervalle, clé supprimée')
    pg.wait_for_timeout(1200)
    check(alerts(pg) == {'vibrate': 0, 'osc': 0, 'notif': 0} and not pg.is_visible('#rest-ring-pill') and not pg.is_visible('#rest-ring-actions'), 'M2 ni son, ni vibration, ni notification, ni pastille de repos : %s' % alerts(pg))
    check(not pg.errors, 'M2 aucune erreur JS %s' % pg.errors[:1]); ctx.close()

    # M3 : retour d'arrière-plan
    ctx, pg = boot(b, HTML.as_uri()); validate(pg)
    k = key(pg); total = k['total']
    pg.evaluate("() => { window.__off = 20000; document.dispatchEvent(new Event('visibilitychange')); }"); pg.wait_for_timeout(500)
    left = (k['finLe'] - pg.evaluate("Date.now()")) / 1000
    check(abs(bar_t(pg) - round(left)) <= 1 and abs(pill_t(pg) - round(left)) <= 1 and left < total - 15, 'M3 retour après 20 s en arrière-plan : barre %s s, anneau %s s (%.0f s attendues)' % (bar_t(pg), pill_t(pg), left))
    pg.evaluate("() => { window.__off = 35000; window.dispatchEvent(new Event('pageshow')); }"); pg.wait_for_timeout(500)
    left = (k['finLe'] - pg.evaluate("Date.now()")) / 1000
    check(abs(bar_t(pg) - round(left)) <= 1 and key(pg)['finLe'] == k['finLe'], 'M3 pageshow après 35 s : %s s (%.0f s attendues), clé inchangée' % (bar_t(pg), left))
    check(not pg.errors, 'M3 aucune erreur JS'); ctx.close()

    # M4 : clés corrompues ou incohérentes
    BAD = {'JSON invalide': '{pas du json', 'null': 'null', 'tableau': '[1,2]', 'chaîne': '"abc"', 'finLe absent': '{"nom":"Squat","total":90}',
           'finLe texte': '{"nom":"Squat","total":90,"finLe":"demain"}', 'total négatif': '{"nom":"Squat","total":-90,"finLe":%d}', 'total nul': '{"nom":"Squat","total":0,"finLe":%d}',
           'plus de 60 min (total)': '{"nom":"Squat","total":4000,"finLe":%d}', 'plus de 60 min (fin lointaine)': '{"nom":"Squat","total":90,"finLe":%d}',
           'nom absent': '{"total":90,"finLe":%d}', 'seanceId faux type': '{"nom":"Squat","total":90,"finLe":%d,"seanceId":12}', 'vide': ''}
    ctx, pg = boot(b, HTML.as_uri()); validate(pg); pg.evaluate("() => { localStorage.removeItem('ovryk.restTimer'); }")
    ok_all = True
    for name, val in BAD.items():
        far = '9999999999999' if 'fin lointaine' in name else None
        v = val
        if '%d' in v: v = v % (int(far) if far else pg.evaluate("Date.now()") + 60000)
        pg.evaluate("(v) => localStorage.setItem('ovryk.restTimer', v)", v)
        reload(pg, 700)
        good = key_none = pg.evaluate("() => localStorage.getItem('ovryk.restTimer')") is None and not bar_on(pg) and ivs(pg) == 0 and not pg.errors
        if not good: ok_all = False; print('   détail', name, pg.evaluate("() => localStorage.getItem('ovryk.restTimer')"), bar_on(pg), pg.errors[:1])
    check(ok_all, 'M4 %d clés corrompues ou incohérentes : ignorées, supprimées, aucun minuteur, aucune erreur JS' % len(BAD))
    ctx.close()

    # M5 : séance annulée / terminée / disparue
    ctx, pg = boot(b, HTML.as_uri()); validate(pg)
    check(key(pg) is not None, 'M5 repos en cours avant annulation')
    pg.click('#seance-cancel-btn'); pg.wait_for_timeout(300); pg.click('#confirm-modal-confirm'); pg.wait_for_timeout(500)
    check(key(pg) is None and not bar_on(pg), 'M5 séance annulée pendant un repos : clé supprimée, barre masquée')
    reload(pg); check(key(pg) is None and not bar_on(pg), 'M5 après rechargement : rien'); ctx.close()
    ctx, pg = boot(b, HTML.as_uri()); validate(pg)
    pg.click('#seance-finish-btn'); pg.wait_for_timeout(300); pg.click('#confirm-modal-confirm'); pg.wait_for_timeout(900)
    check(key(pg) is None and not bar_on(pg), 'M5 séance terminée pendant un repos : clé supprimée, barre masquée')
    check(not pg.errors, 'M5 aucune erreur JS %s' % pg.errors[:1]); ctx.close()
    ctx, pg = boot(b, HTML.as_uri()); validate(pg)
    pg.evaluate("() => { const k = JSON.parse(localStorage.getItem('ovryk.restTimer')); k.seanceId = 'séance-disparue'; localStorage.setItem('ovryk.restTimer', JSON.stringify(k)); }")
    reload(pg); check(key(pg) is None and not bar_on(pg), 'M5 séance associée absente au rechargement : clé supprimée, aucun minuteur orphelin')
    ctx.close()
    ctx, pg = boot(b, HTML.as_uri()); validate(pg)
    pg.evaluate("""() => { const s = JSON.parse(localStorage.getItem('ovryk.sessions')); s.forEach(x => { if (x.status === 'in_progress') x.status = 'completed'; }); localStorage.setItem('ovryk.sessions', JSON.stringify(s)); }""")
    reload(pg); check(key(pg) is None and not bar_on(pg), 'M5 plus aucune séance en cours au rechargement : clé supprimée')
    ctx.close()

    # M6 : un seul minuteur, une seule clé ; +15 s ; Passer
    ctx, pg = boot(b, HTML.as_uri()); validate(pg)
    k1 = key(pg); validate(pg); k2 = key(pg)
    check(ivs(pg) == 1 and k2 and k2['finLe'] >= k1['finLe'] and pg.evaluate("Object.keys(localStorage).filter(k => k === 'ovryk.restTimer').length") == 1, 'M6 deuxième repos pendant un repos : un seul intervalle, une seule clé (finLe %s -> %s)' % (k1['finLe'] % 100000, k2['finLe'] % 100000))
    f0 = key(pg)['finLe']
    pg.click('#rest-timer-plus15') if pg.is_visible('#rest-timer-plus15') else pg.click('#rest-ring-plus15'); pg.wait_for_timeout(300)
    check(key(pg)['finLe'] == f0 + 15000, 'M7 +15 s : la clé suit (finLe + 15 s)')
    pg.click('#rest-timer-minus15') if pg.is_visible('#rest-timer-minus15') else pg.click('#rest-ring-minus15'); pg.wait_for_timeout(300)
    check(key(pg)['finLe'] == f0, 'M7 -15 s : la clé suit')
    reload(pg); check(bar_on(pg) and ivs(pg) == 1, 'M6 rechargement : un seul minuteur repris')
    pg.click('#rest-timer-skip') if pg.is_visible('#rest-timer-skip') else pg.click('#rest-ring-skip'); pg.wait_for_timeout(300)
    check(key(pg) is None and not bar_on(pg) and ivs(pg) == 0, 'M7 "Passer" : clé supprimée, barre masquée, intervalle arrêté')
    check(not pg.errors, 'M6 aucune erreur JS %s' % pg.errors[:1]); ctx.close()

    # M7 : Réinitialiser (serveur nécessaire)
    try: urllib.request.urlopen(URL, timeout=3); srv = True
    except Exception: srv = False
    if srv:
        ctx, pg = boot(b, URL); validate(pg)
        check(key(pg) is not None, 'M7 repos en cours avant Réinitialiser')
        pg.click('.nav-btn[data-target="dashboard"]'); pg.wait_for_timeout(200); pg.click('#dash-settings-btn'); pg.wait_for_timeout(400)
        pg.click('#reset-app-btn'); pg.wait_for_timeout(250); pg.click('#confirm-modal-confirm'); pg.wait_for_timeout(2200)
        check(pg.evaluate("() => localStorage.getItem('ovryk.restTimer')") is None, 'M7 Réinitialiser : la clé est effacée')
        check(not bar_on(pg), 'M7 après Réinitialiser : aucun minuteur')
        ctx.close()
    else:
        print('IGNORÉ M7 Réinitialiser : serveur absent')

    # M8 : export, import, restauration
    ctx, pg = boot(b, COPY.as_uri()); validate(pg)
    snap0 = others(pg)
    check(key(pg) is not None, 'M8 repos en cours')
    exp = pg.evaluate("() => window.__t.collect()")
    txt = json.dumps(exp)
    check('ovryk.restTimer' not in txt and '"finLe"' not in txt and '"restTimer"' not in txt, 'M8 export : la clé et son contenu n\'y figurent jamais')
    check(set(exp['data'].keys()) <= {'exercises', 'routines', 'sessions', 'settings', 'forceCycles', 'meta'}, 'M8 export : mêmes sections qu\'avant %s' % sorted(exp['data'].keys()))
    bad = json.loads(json.dumps(exp)); bad.pop('summary', None); bad['data']['restTimer'] = {'nom': 'x', 'total': 90, 'finLe': 1}
    v = pg.evaluate("(x) => window.__t.validate(x)", bad)
    print('   validation :', 'error' in v and v['error'], sorted(v.get('data', {}).keys()))
    pg.evaluate("() => localStorage.removeItem('ovryk.restTimer')")
    pg.evaluate("(d) => window.__t.apply(d)", v['data'] if 'data' in v else {})
    check(pg.evaluate("() => localStorage.getItem('ovryk.restTimer')") is None, 'M8 import : un restTimer glissé dans un fichier n\'écrit jamais ovryk.restTimer')
    good = pg.evaluate("(x) => window.__t.validate(x)", exp)
    pg.evaluate("() => localStorage.removeItem('ovryk.restTimer')")
    pg.evaluate("(d) => window.__t.apply(d)", good['data'])
    check(pg.evaluate("() => localStorage.getItem('ovryk.restTimer')") is None, 'M8 restauration : la clé n\'est jamais recréée')
    ctx.close()
    b.close()
shutil.rmtree(TMP, ignore_errors=True)
print('\n%d contrôle(s) sur %d en échec' % (res.count(False), len(res)))
sys.exit(1 if res.count(False) else 0)
