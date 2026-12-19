"""Push, lot 3 (v215) : le minuteur de repos programme l'alarme du serveur (faux serveur, aucun vrai push).
T1  démarrage d'un repos, alerte activée : un POST /schedule {finLe} égal à ovryk.restTimer.finLe, jeton en en-tête
T2  +15 s et -15 s : replanification de la nouvelle heure ; rafale de taps : l'état final du serveur est le bon
T3  Passer, séance annulée, séance terminée : POST /cancel ; fin naturelle : aucune annulation
T4  EMOM (60 s) : même chemin
T5  reprise après rechargement : reprogrammation idempotente (même finLe) ; séance disparue : annulation
T6  serveur injoignable ou en erreur : aucune erreur JS, aucun dialogue, minuteur normal, nouvel essai au retour au premier plan
T7  alerte désactivée, permission refusée, réglage "Repos terminé" coupé : aucune requête
T8  aucune donnée de séance : tous les corps de requête sont {finLe} ou {}
T9  pas de doublon : annulation de dernière minute à 4 s (page visible) ; pas d'annulation si la page est cachée ; reprogrammation immédiate si la page passe en arrière-plan ensuite
T10 notifications du tag ovryk-rest-timer fermées au retour au premier plan et après une fin visible
Usage : python3 test_push_minuteur.py <index.html> [export.json]"""
import sys, json, tempfile, shutil, os
from pathlib import Path
from playwright.sync_api import sync_playwright

HTML = Path(sys.argv[1]).resolve()
EXPORT = Path(sys.argv[2] if len(sys.argv) > 2 else 'backups/ovryk-export-2026-12-03.json')
DATA = json.load(open(EXPORT))['data']
KEYS = ['exercises', 'routines', 'sessions', 'settings', 'forceCycles', 'meta']
SRV = 'https://ovryk-push.ovryk-app.workers.dev'
TOKEN = 'A' * 22 + '.' + 'B' * 43
res = []
def check(c, m): res.append(bool(c)); print(('ok     ' if c else 'ECHEC  ') + m)

TMP = Path(tempfile.mkdtemp(prefix='ovryk-pushmin-'))
marker = "\n  runMuscuPurgeIfNeeded();\n"
src = HTML.read_text(encoding='utf-8'); assert src.count(marker) == 1
(TMP / 'index.html').write_text(src.replace(marker, "\n  window.__t = { collect: collectAllOvrykData, start: startRestTimer };\n  runMuscuPurgeIfNeeded();\n"), encoding='utf-8')
if (HTML.parent / 'assets').exists(): shutil.copytree(HTML.parent / 'assets', TMP / 'assets')
COPY = TMP / 'index.html'

INIT = """(() => {
  window.__off = 0; const _now = Date.now.bind(Date); Date.now = () => _now() + window.__off;
  window.__vis = 'visible'; Object.defineProperty(document, 'visibilityState', { get: () => window.__vis });
  window.__notifs = []; window.__closed = 0; window.__dialogs = 0; window.alert = () => { window.__dialogs++; };
  const reg = { pushManager: { getSubscription: () => Promise.resolve(null), subscribe: () => Promise.reject(new Error('non')) },
    showNotification() { return Promise.resolve(); },
    getNotifications() { return Promise.resolve(window.__notifs.map(() => ({ close() { window.__closed++; } }))); } };
  Object.defineProperty(navigator.serviceWorker, 'ready', { get: () => Promise.resolve(reg) });
  Object.defineProperty(Notification, 'permission', { get: () => window.__perm || 'granted' });
  navigator.vibrate = () => true;
})();"""

class Net:
    def __init__(self): self.calls = []; self.mode = {}
    def handler(self, route):
        req = route.request
        cors = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': 'Authorization, Content-Type', 'Access-Control-Allow-Methods': 'GET, POST, DELETE, OPTIONS'}
        if req.method == 'OPTIONS': return route.fulfill(status=204, headers=cors)
        path = req.url.replace(SRV, '')
        body = json.loads(req.post_data) if req.post_data else None
        self.calls.append({'m': req.method, 'path': path, 'auth': req.headers.get('authorization'), 'body': body})
        mode = self.mode.get(path, 'ok')
        if mode == 'down': return route.abort()
        if mode == '500': return route.fulfill(status=500, headers=cors, content_type='application/json', body='{"erreur":"interne"}')
        return route.fulfill(status=200, headers=cors, content_type='application/json', body='{"ok":true}')
    def paths(self, since=0): return [c['path'] for c in self.calls[since:]]
    def of(self, path, since=0): return [c for c in self.calls[since:] if c['path'] == path]

def boot(b, net, push=True, perm=None, repos=True):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
    ctx.route(SRV + '/**', net.handler)
    if perm: ctx.add_init_script("window.__perm = %s;" % json.dumps(perm))
    ctx.add_init_script(INIT)
    pg = ctx.new_page(); pg.errors = []; pg.on('pageerror', lambda e: pg.errors.append(str(e)))
    pg.goto(COPY.as_uri()); pg.evaluate("() => { localStorage.clear(); localStorage.setItem('ovryk.muscuPurge', '{}'); }")
    d = json.loads(json.dumps(DATA))
    if not repos: d['settings']['notificationPrefs'] = {'seance': True, 'repos': False, 'resume': False}
    for k in KEYS: pg.evaluate("([k, v]) => localStorage.setItem(k, v)", ['ovryk.' + k, json.dumps(d[k])])
    if push: pg.evaluate("(t) => localStorage.setItem('ovryk.push', JSON.stringify({ token: t, endpoint: 'https://web.push.apple.com/X', le: 1 }))", TOKEN)
    pg.reload(); pg.wait_for_timeout(500); pg.reload(); pg.wait_for_timeout(500)
    pg.click('.nav-btn[data-target="dashboard"]'); pg.wait_for_timeout(300)
    pg.click('#today-cta'); pg.wait_for_timeout(900)
    return ctx, pg
REVEAL = """() => { const m = document.querySelector('main'), row = document.querySelector('.live-card.is-open .haltero-set-row.is-current, .live-card.is-open .muscu-set-row.is-current');
  if (!row) return; const d = document.querySelector('.bottom-nav').getBoundingClientRect().top; const r = row.getBoundingClientRect(); if (r.bottom > d - 8) m.scrollTop += r.bottom - (d - 8); }"""
def validate(pg):
    pg.evaluate(REVEAL); pg.wait_for_timeout(150)
    pg.evaluate("() => document.querySelector('.live-card.is-open button.live-set-circle.is-current').click()"); pg.wait_for_timeout(600)
def key(pg):
    v = pg.evaluate("() => localStorage.getItem('ovryk.restTimer')"); return json.loads(v) if v else None
def vis(pg, v): pg.evaluate("(v) => { window.__vis = v; document.dispatchEvent(new Event('visibilitychange')); }", v); pg.wait_for_timeout(500)
def jump(pg, ms): pg.evaluate("(m) => { window.__off += m; }", ms); pg.wait_for_timeout(700)
def w(pg, ms=500): pg.wait_for_timeout(ms)

with sync_playwright() as p:
    b = p.chromium.launch()

    # T1, T2, T3 (Passer)
    net = Net(); ctx, pg = boot(b, net); validate(pg); k = key(pg)
    s = net.of('/schedule')
    check(k and len(s) == 1 and s[0]['m'] == 'POST' and s[0]['body'] == {'finLe': k['finLe']} and s[0]['auth'] == 'Bearer ' + TOKEN, 'T1 repos démarré : un POST /schedule {finLe} = ovryk.restTimer.finLe, jeton en en-tête %s' % net.paths())
    check(net.paths() == ['/schedule'], 'T1 aucun autre appel')
    pg.click('#rest-ring-plus15'); w(pg); k2 = key(pg)
    check(k2['finLe'] == k['finLe'] + 15000 and net.of('/schedule')[-1]['body']['finLe'] == k2['finLe'], 'T2 +15 s : nouvelle heure programmée')
    pg.click('#rest-ring-minus15'); w(pg)
    check(net.of('/schedule')[-1]['body']['finLe'] == key(pg)['finLe'] == k['finLe'], 'T2 -15 s : replanification à l\'heure d\'origine')
    n0 = len(net.calls)
    for _ in range(5): pg.click('#rest-ring-plus15', no_wait_after=True)
    w(pg, 900); last = net.of('/schedule', n0)[-1]
    check(last['body']['finLe'] == key(pg)['finLe'] == k['finLe'] + 75000 and '/cancel' not in net.paths(n0), 'T2 rafale de 5 taps : le dernier état voulu est celui du serveur, aucune annulation parasite (%d envois)' % len(net.of('/schedule', n0)))
    n0 = len(net.calls); pg.click('#rest-ring-skip'); w(pg)
    check(net.paths(n0) == ['/cancel'] and net.of('/cancel', n0)[0]['auth'] == 'Bearer ' + TOKEN, 'T3 Passer : un POST /cancel')
    pg.click('#rest-ring-skip', timeout=500) if False else None
    check(not pg.errors, 'T1-T3 aucune erreur JS %s' % pg.errors[:1]); ctx.close()

    # T3 séance annulée / terminée
    for label, btn in [('annulée', '#seance-cancel-btn'), ('terminée', '#seance-finish-btn')]:
        net = Net(); ctx, pg = boot(b, net); validate(pg); n0 = len(net.calls)
        pg.click(btn); w(pg, 300); pg.click('#confirm-modal-confirm'); w(pg, 900)
        check('/cancel' in net.paths(n0) and key(pg) is None, 'T3 séance %s pendant un repos : POST /cancel, clé supprimée %s' % (label, net.paths(n0)))
        ctx.close()

    # T3 fin naturelle (page cachée pendant la fin : aucune annulation), T9 cachée
    net = Net(); ctx, pg = boot(b, net); validate(pg); k = key(pg)
    vis(pg, 'hidden'); n0 = len(net.calls); jump(pg, 100000)
    vis(pg, 'visible'); w(pg, 2300)
    check(net.of('/cancel', n0) == [] and key(pg) is None, 'T3 fin naturelle (page cachée jusqu\'au bout) : aucune annulation, repos terminé %s' % net.paths(n0))
    ctx.close()

    # T4 EMOM 60 s
    net = Net(); ctx, pg = boot(b, net); pg.evaluate("() => window.__t.start('Back Squat', 60)"); w(pg); k = key(pg)
    s = net.of('/schedule')
    check(k and k['total'] == 60 and len(s) == 1 and s[0]['body']['finLe'] == k['finLe'], 'T4 EMOM 60 s : programmation identique (finLe du repos de 60 s)')
    pg.click('#rest-ring-plus15'); w(pg)
    check(net.of('/schedule')[-1]['body']['finLe'] == k['finLe'] + 15000, 'T4 EMOM : ±15 s identique'); ctx.close()

    # T5 reprise
    net = Net(); ctx, pg = boot(b, net); validate(pg); k = key(pg); n0 = len(net.calls)
    pg.reload(); w(pg, 1000)
    s = net.of('/schedule', n0)
    check(len(s) == 1 and s[0]['body']['finLe'] == k['finLe'] and net.paths(n0) == ['/schedule'], 'T5 rechargement : reprogrammation du même finLe, un seul appel (idempotent) %s' % net.paths(n0))
    n0 = len(net.calls)
    pg.evaluate("() => { const k = JSON.parse(localStorage.getItem('ovryk.restTimer')); k.seanceId = 'séance-disparue'; localStorage.setItem('ovryk.restTimer', JSON.stringify(k)); }")
    pg.reload(); w(pg, 1000)
    check(net.paths(n0) == ['/cancel'] and key(pg) is None, 'T5 séance disparue au rechargement : annulation de l\'alarme, clé supprimée %s' % net.paths(n0))
    ctx.close()

    # T6 serveur injoignable
    for mode in ['down', '500']:
        net = Net(); net.mode['/schedule'] = mode; net.mode['/cancel'] = mode; ctx, pg = boot(b, net); validate(pg); k = key(pg)
        pg.click('#rest-ring-plus15'); w(pg); pg.click('#rest-ring-minus15'); w(pg)
        vis(pg, 'hidden'); vis(pg, 'visible')
        txt = pg.inner_text('body')
        check(k and key(pg)['finLe'] == k['finLe'] and pg.is_visible('#rest-ring-actions') and not pg.errors and pg.evaluate('window.__dialogs') == 0, 'T6 serveur %s : minuteur normal, aucune erreur JS, aucun dialogue' % mode)
        check('injoignable' not in txt.lower() and 'erreur' not in txt.lower(), 'T6 serveur %s : aucun message d\'erreur à l\'écran' % mode)
        if mode == 'down':
            net.mode.clear(); n0 = len(net.calls); vis(pg, 'hidden'); vis(pg, 'visible'); w(pg, 700)
            check(len(net.of('/schedule', n0)) >= 1 and net.of('/schedule', n0)[-1]['body']['finLe'] == key(pg)['finLe'], 'T6 le serveur revient : nouvel essai au retour au premier plan avec le bon finLe')
        pg.click('#rest-ring-skip'); w(pg); check(not pg.errors, 'T6 serveur %s : Passer sans erreur' % mode)
        ctx.close()

    # T7 aucune requête
    for label, kw in [('alerte désactivée', {'push': False}), ('permission refusée', {'perm': 'denied'}), ('réglage "Repos terminé" coupé', {'repos': False})]:
        net = Net(); ctx, pg = boot(b, net, **kw); validate(pg)
        pg.click('#rest-ring-plus15'); w(pg, 300); pg.click('#rest-ring-skip'); w(pg)
        check(net.calls == [] and not pg.errors, 'T7 %s : aucune requête, minuteur normal' % label); ctx.close()

    # T8 + T9 doublon
    net = Net(); ctx, pg = boot(b, net); validate(pg); k = key(pg)
    jump(pg, 90000 - 9000 - 1500 + 0)   # reste ~ 10 s
    n0 = len(net.calls); check(net.of('/cancel', n0) == [], 'T9 à 10 s de la fin : pas encore d\'annulation')
    jump(pg, 7000)    # reste ~ 3 s
    c = net.of('/cancel', n0)
    check(len(c) == 1 and c[0]['body'] == {}, 'T9 à moins de 4 s de la fin, page visible : une annulation de dernière minute %s' % net.paths(n0))
    n1 = len(net.calls); vis(pg, 'hidden'); w(pg, 600)
    s = net.of('/schedule', n1)
    check(len(s) == 1 and s[0]['body']['finLe'] == k['finLe'], 'T9 la page passe en arrière-plan après l\'annulation : alarme reprogrammée tout de suite (livraison privilégiée)')
    vis(pg, 'visible'); w(pg, 600)
    check(len(net.of('/cancel', n1)) <= 1, 'T9 retour visible dans la dernière seconde : au plus une nouvelle annulation')
    ctx.close()
    net = Net(); ctx, pg = boot(b, net); validate(pg); vis(pg, 'hidden'); n0 = len(net.calls); jump(pg, 82000)
    check(net.of('/cancel', n0) == [], 'T9 page cachée à 4 s de la fin : aucune annulation (la notification écran verrouillé est conservée)'); ctx.close()
    # fin visible : pas d'annulation après la fin, balayage des notifications
    net = Net(); ctx, pg = boot(b, net); validate(pg); pg.evaluate("window.__notifs = [1, 2]"); jump(pg, 91000); w(pg, 2500)
    check(pg.evaluate("window.__closed") >= 2, 'T10 fin visible : les notifications du tag ovryk-rest-timer sont fermées (%d)' % pg.evaluate("window.__closed"))
    vis(pg, 'hidden'); pg.evaluate("window.__closed = 0; window.__notifs = [1]"); vis(pg, 'visible'); w(pg, 500)
    check(pg.evaluate("window.__closed") == 1, 'T10 retour au premier plan : notification fermée'); ctx.close()

    # T8 contenu
    allc = []
    net = Net(); ctx, pg = boot(b, net); validate(pg); pg.click('#rest-ring-plus15'); w(pg); pg.click('#rest-ring-skip'); w(pg); pg.evaluate("() => window.__t.start('Back Squat', 60)"); w(pg)
    raw = json.dumps(net.calls); names = [e['name'] for e in DATA['exercises'] if e.get('name')][:40]
    check(all(c['body'] in ({}, ) or list(c['body'].keys()) == ['finLe'] for c in net.calls) and not any(n in raw for n in names), 'T8 corps = {finLe} ou {} uniquement, aucun nom d\'exercice ni donnée de séance (%d requêtes)' % len(net.calls))
    exp = pg.evaluate("() => window.__t.collect()"); t = json.dumps(exp)
    check('ovryk.push' not in t and TOKEN not in t, 'T8 ovryk.push toujours hors export'); ctx.close()
    b.close()

print('\n%d / %d' % (sum(res), len(res)))
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(0 if all(res) else 1)
