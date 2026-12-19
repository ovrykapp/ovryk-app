"""Push, lot 4 (v216) : révocation et états de Réglages (faux serveur).
F1  Désactiver hors ligne : l'abonnement local part, aucune erreur visible, révocation notée (ovryk.pushRevoke), retentée au retour du réseau puis effacée
F2  serveur toujours muet : trois essais au total puis abandon, plus aucune requête ensuite
F3  Désactiver en ligne : un seul DELETE, aucune clé de révocation ; 401 du serveur = déjà fait
F4  Réinitialiser : jeton noté puis DELETE au redémarrage (retenté si hors ligne), toutes les clés push effacées ensuite
F5  ovryk.pushRevoke et ovryk.push : jamais dans l'export, ni le jeton
F6  états de Réglages : abonnement disparu (réinstallation), permission retirée puis redonnée, abonnement invalidé par le serveur : "À réactiver", test masqué, Réactiver reprend le même jeton
F7  réinstallation (clé locale perdue, abonnement du navigateur encore là) : Activer crée un nouvel appareil, aucune erreur
F8  alerte à réactiver : le minuteur ne programme rien
Usage : python3 test_push_finitions.py <index.html> [export.json]   (serveur sur 127.0.0.1:8765 pour F4)"""
import sys, json, tempfile, shutil, os, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

HTML = Path(sys.argv[1]).resolve()
EXPORT = Path(sys.argv[2] if len(sys.argv) > 2 else 'backups/ovryk-export-2026-12-03.json')
DATA = json.load(open(EXPORT))['data']
KEYS = ['exercises', 'routines', 'sessions', 'settings', 'forceCycles', 'meta']
URL = os.environ.get('OVRYK_URL', 'http://127.0.0.1:8765/index.html')
SRV = 'https://ovryk-push.ovryk-app.workers.dev'
TOKEN = 'A' * 22 + '.' + 'B' * 43
res = []
def check(c, m): res.append(bool(c)); print(('ok     ' if c else 'ECHEC  ') + m)

TMP = Path(tempfile.mkdtemp(prefix='ovryk-pushfin-'))
marker = "\n  runMuscuPurgeIfNeeded();\n"
src = HTML.read_text(encoding='utf-8'); assert src.count(marker) == 1
(TMP / 'index.html').write_text(src.replace(marker, "\n  window.__t = { collect: collectAllOvrykData, start: startRestTimer };\n  runMuscuPurgeIfNeeded();\n"), encoding='utf-8')
if (HTML.parent / 'assets').exists(): shutil.copytree(HTML.parent / 'assets', TMP / 'assets')
COPY = TMP / 'index.html'

INIT = """(() => {
  window.__pm = { subscribes: 0, unsubs: 0, sub: window.__hasSub === false ? null : { endpoint: 'https://web.push.apple.com/FAKE', toJSON() { return { endpoint: this.endpoint, keys: { p256dh: 'BP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A8', auth: 'BTBZMqHH6r4Tts7J_aSIgg' } }; }, unsubscribe() { window.__pm.unsubs++; window.__pm.sub = null; return Promise.resolve(true); } } };
  const mk = () => ({ endpoint: 'https://web.push.apple.com/FAKE2', toJSON() { return { endpoint: this.endpoint, keys: { p256dh: 'BP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A8', auth: 'BTBZMqHH6r4Tts7J_aSIgg' } }; }, unsubscribe() { window.__pm.unsubs++; window.__pm.sub = null; return Promise.resolve(true); } });
  const reg = { pushManager: { getSubscription: () => Promise.resolve(window.__pm.sub), subscribe() { window.__pm.subscribes++; window.__pm.sub = mk(); return Promise.resolve(window.__pm.sub); } },
    showNotification() { return Promise.resolve(); }, getNotifications() { return Promise.resolve([]); } };
  Object.defineProperty(navigator.serviceWorker, 'ready', { get: () => Promise.resolve(reg) });
  Object.defineProperty(Notification, 'permission', { get: () => window.__perm || 'granted', configurable: true });
  Notification.requestPermission = () => { window.__perm = 'granted'; return Promise.resolve('granted'); };
  window.__dialogs = 0; window.alert = () => { window.__dialogs++; };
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
        if mode in ('401', '409', '500'):
            return route.fulfill(status=int(mode), headers=cors, content_type='application/json', body='{"erreur":"x"}')
        out = {'ok': True, 'token': TOKEN} if path == '/subscribe' else {'ok': True}
        return route.fulfill(status=200, headers=cors, content_type='application/json', body=json.dumps(out))
    def of(self, path, since=0): return [c for c in self.calls[since:] if c['path'] == path]

def boot(b, net, push=True, perm=None, has_sub=True, url=None, extra=None):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
    ctx.route(SRV + '/**', net.handler)
    ctx.add_init_script("window.__perm = %s; window.__hasSub = %s;" % (json.dumps(perm or 'granted'), 'true' if has_sub else 'false'))
    ctx.add_init_script(INIT)
    pg = ctx.new_page(); pg.errors = []; pg.on('pageerror', lambda e: pg.errors.append(str(e)))
    pg.goto(url or COPY.as_uri()); pg.evaluate("() => { localStorage.clear(); localStorage.setItem('ovryk.muscuPurge', '{}'); }")
    for k in KEYS: pg.evaluate("([k, v]) => localStorage.setItem(k, v)", ['ovryk.' + k, json.dumps(DATA[k])])
    if push: pg.evaluate("(t) => localStorage.setItem('ovryk.push', JSON.stringify({ token: t, endpoint: 'https://web.push.apple.com/X', le: 1 }))", TOKEN)
    if extra: pg.evaluate(extra)
    pg.reload(); pg.wait_for_timeout(500); pg.reload(); pg.wait_for_timeout(500)
    return ctx, pg
def settings(pg):
    pg.click('.nav-btn[data-target="dashboard"]'); pg.wait_for_timeout(200); pg.click('#dash-settings-btn'); pg.wait_for_timeout(400)
    pg.evaluate("() => document.getElementById('push-section').scrollIntoView()"); pg.wait_for_timeout(300)
def status(pg): return pg.inner_text('#push-status').strip()
def label(pg): return pg.inner_text('#push-toggle-label').strip()
def ls(pg, k):
    v = pg.evaluate("(k) => localStorage.getItem(k)", k); return json.loads(v) if v else None
def online(pg): pg.evaluate("() => window.dispatchEvent(new Event('online'))"); pg.wait_for_timeout(700)
def w(pg, ms=500): pg.wait_for_timeout(ms)

with sync_playwright() as p:
    b = p.chromium.launch()

    # F1
    net = Net(); net.mode['/device'] = 'down'; ctx, pg = boot(b, net); settings(pg)
    pg.click('#push-toggle-btn'); w(pg, 900)
    check(ls(pg, 'ovryk.push') is None and status(pg) == 'Désactivée' and pg.evaluate('window.__pm.unsubs') == 1, 'F1 Désactiver hors ligne : abonnement local supprimé, navigateur désabonné, état "Désactivée"')
    rv = ls(pg, 'ovryk.pushRevoke')
    check(rv == {'token': TOKEN, 'essais': 1}, 'F1 révocation notée (jeton, 1 essai) %s' % rv)
    check(not pg.errors and pg.evaluate('window.__dialogs') == 0 and 'injoignable' not in pg.inner_text('#push-section').lower(), 'F1 aucune erreur, aucun dialogue, aucun message d\'erreur')
    net.mode.clear(); n0 = len(net.calls); online(pg)
    d = net.of('/device', n0)
    check(len(d) == 1 and d[0]['m'] == 'DELETE' and d[0]['auth'] == 'Bearer ' + TOKEN and ls(pg, 'ovryk.pushRevoke') is None, 'F1 retour du réseau : DELETE /device avec le jeton, révocation effacée')
    n1 = len(net.calls); online(pg); check(net.of('/device', n1) == [], 'F1 ensuite plus aucune requête'); ctx.close()

    # F2 abandon
    net = Net(); net.mode['/device'] = 'down'; ctx, pg = boot(b, net); settings(pg)
    pg.click('#push-toggle-btn'); w(pg, 900)
    for _ in range(4): online(pg)
    n = len(net.of('/device'))
    check(n == 3 and ls(pg, 'ovryk.pushRevoke') is None, 'F2 serveur muet : 3 tentatives au total puis abandon, clé supprimée (%d DELETE)' % n)
    n1 = len(net.calls); online(pg); pg.reload(); w(pg, 800)
    check(net.of('/device', n1) == [] and not pg.errors, 'F2 plus aucune requête après abandon, même après redémarrage'); ctx.close()

    # F3
    net = Net(); ctx, pg = boot(b, net); settings(pg); pg.click('#push-toggle-btn'); w(pg, 900)
    check(len(net.of('/device')) == 1 and ls(pg, 'ovryk.pushRevoke') is None and ls(pg, 'ovryk.push') is None, 'F3 Désactiver en ligne : un seul DELETE, aucune clé de révocation'); ctx.close()
    net = Net(); net.mode['/device'] = '401'; ctx, pg = boot(b, net); settings(pg); pg.click('#push-toggle-btn'); w(pg, 900)
    check(ls(pg, 'ovryk.pushRevoke') is None, 'F3 jeton déjà inconnu du serveur (401) : rien à retenter'); ctx.close()
    net = Net(); net.mode['/device'] = '500'; ctx, pg = boot(b, net); settings(pg); pg.click('#push-toggle-btn'); w(pg, 900)
    check(ls(pg, 'ovryk.pushRevoke') == {'token': TOKEN, 'essais': 1}, 'F3 erreur serveur 500 : révocation retentée plus tard'); ctx.close()

    # F4 Réinitialiser (serveur local nécessaire)
    try: urllib.request.urlopen(URL, timeout=3); srv = True
    except Exception: srv = False
    if srv:
        net = Net(); ctx, pg = boot(b, net, url=URL); settings(pg)
        pg.click('#reset-app-btn'); w(pg, 250); pg.click('#confirm-modal-confirm'); w(pg, 2500)
        d = net.of('/device')
        check(ls(pg, 'ovryk.push') is None and len(d) >= 1 and d[0]['auth'] == 'Bearer ' + TOKEN and ls(pg, 'ovryk.pushRevoke') is None, 'F4 Réinitialiser : ovryk.push effacée, DELETE avec le jeton envoyé au redémarrage, révocation soldée (%d DELETE)' % len(d))
        ctx.close()
        net = Net(); net.mode['/device'] = 'down'; ctx, pg = boot(b, net, url=URL); settings(pg)
        pg.click('#reset-app-btn'); w(pg, 250); pg.click('#confirm-modal-confirm'); w(pg, 2500)
        rv = ls(pg, 'ovryk.pushRevoke')
        check(ls(pg, 'ovryk.push') is None and rv and rv['token'] == TOKEN and 1 <= rv['essais'] <= 3, 'F4 Réinitialiser hors ligne : ovryk.push effacée, révocation conservée pour plus tard %s' % rv)
        net.mode.clear(); online(pg); check(ls(pg, 'ovryk.pushRevoke') is None and net.of('/device')[-1]['auth'] == 'Bearer ' + TOKEN, 'F4 retour du réseau : le serveur est prévenu')
        ctx.close()
    else: print('IGNORÉ F4 : serveur absent')

    # F5 export
    net = Net(); net.mode['/device'] = 'down'; ctx, pg = boot(b, net); settings(pg); pg.click('#push-toggle-btn'); w(pg, 900)
    t = json.dumps(pg.evaluate("() => window.__t.collect()"))
    check('pushRevoke' not in t and 'ovryk.push' not in t and TOKEN not in t, 'F5 export : ni ovryk.push, ni ovryk.pushRevoke, ni le jeton'); ctx.close()

    # F6 états
    net = Net(); ctx, pg = boot(b, net, has_sub=False); settings(pg)
    check(status(pg) == 'À réactiver' and label(pg) == 'Réactiver' and not pg.is_visible('#push-test-btn'), 'F6 abonnement du navigateur disparu (réinstallation) : "À réactiver", Réactiver, pas de test')
    check('disparu' in pg.inner_text('#push-note'), 'F6 texte explicatif')
    n0 = len(net.calls); pg.click('#push-toggle-btn'); w(pg, 900)
    s = net.of('/subscribe', n0)
    check(len(s) == 1 and s[0]['auth'] == 'Bearer ' + TOKEN and status(pg) == 'Activée' and label(pg) == 'Désactiver', 'F6 Réactiver : abonnement recréé avec le même jeton (renouvellement), "Activée"'); ctx.close()
    net = Net(); ctx, pg = boot(b, net, perm='default'); settings(pg)
    check(status(pg) == 'À réactiver' and 'autorisation' in pg.inner_text('#push-note').lower(), 'F6 permission remise à zéro : "À réactiver", explication')
    pg.click('#push-toggle-btn'); w(pg, 900)
    check(status(pg) == 'Activée', 'F6 permission redonnée via Réactiver : "Activée"'); ctx.close()
    net = Net(); ctx, pg = boot(b, net, perm='denied'); settings(pg)
    check(status(pg) == 'Bloquée' and not pg.is_visible('#push-toggle-btn') and 'Réglages > Ovryk' in pg.inner_text('#push-note'), 'F6 permission refusée : "Bloquée", consigne iOS, aucun bouton')
    pg.evaluate("() => { window.__perm = 'granted'; document.dispatchEvent(new Event('visibilitychange')); }"); settings(pg)
    check(status(pg) == 'Activée', 'F6 permission réaccordée dans iOS : état cohérent "Activée"'); ctx.close()
    # abonnement invalidé : le serveur ne connaît plus l'appareil (409) et le réabonnement échoue (autorisation refusée)
    net = Net(); net.mode['/schedule'] = '409'; ctx, pg = boot(b, net); settings(pg)
    pg.evaluate("() => { window.__perm = 'default'; Notification.requestPermission = () => Promise.resolve('denied'); }")
    pg.click('#push-test-btn'); w(pg, 900)
    st = ls(pg, 'ovryk.push')
    check(st and st.get('invalide') is True and st['token'] == TOKEN, 'F6 abonnement invalidé par le serveur : repéré, jeton conservé pour le renouvellement %s' % st)
    check(status(pg) == 'À réactiver' and not pg.is_visible('#push-test-btn') and not pg.errors and pg.evaluate('window.__dialogs') == 0, 'F6 état "À réactiver", test masqué, aucune erreur ni dialogue')
    pg.evaluate("() => { window.__perm = 'granted'; }"); net.mode.clear(); n0 = len(net.calls)
    settings(pg); pg.click('#push-toggle-btn'); w(pg, 900)
    check(status(pg) == 'Activée' and ls(pg, 'ovryk.push').get('invalide') is None and net.of('/subscribe', n0)[0]['auth'] == 'Bearer ' + TOKEN, 'F6 Réactiver : même jeton, état invalide effacé, "Activée"'); ctx.close()

    # F7 réinstallation : clé locale perdue, abonnement navigateur présent
    net = Net(); ctx, pg = boot(b, net, push=False); settings(pg)
    check(status(pg) == 'Désactivée' and label(pg) == 'Activer', 'F7 clé locale absente : "Désactivée", Activer')
    pg.click('#push-toggle-btn'); w(pg, 900); s = net.of('/subscribe')
    check(len(s) == 1 and s[0]['auth'] is None and status(pg) == 'Activée' and ls(pg, 'ovryk.push')['token'] == TOKEN and not pg.errors, 'F7 Activer : nouvel appareil (sans jeton), abonnement du navigateur réutilisé, aucune erreur'); ctx.close()

    # F8 alerte à réactiver : le minuteur ne programme rien
    net = Net(); ctx, pg = boot(b, net, has_sub=False, extra="() => localStorage.setItem('ovryk.push', JSON.stringify({ token: '%s', endpoint: 'x', le: 1, invalide: true }))" % TOKEN)
    pg.evaluate("() => window.__t.start('Back Squat', 60)"); w(pg, 600); pg.evaluate("() => window.__t.start('Back Squat', 60)"); w(pg, 400)
    check(net.of('/schedule') == [] and not pg.errors, 'F8 abonnement invalide : le minuteur ne programme rien, aucune erreur'); ctx.close()
    b.close()

print('\n%d / %d' % (sum(res), len(res)))
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(0 if all(res) else 1)
