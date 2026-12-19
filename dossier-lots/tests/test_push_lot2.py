"""Push, lot 2 (v214) : section Réglages "Alerte écran verrouillé", clé ovryk.push, gestionnaire push de sw.js.
P1  ouverture de Réglages : état "Désactivée", aucune requête réseau, aucune écriture
P2  activation : un seul POST /subscribe, corps = abonnement du navigateur seulement, jeton enregistré dans ovryk.push, état "Activée"
P3  test 30 s : POST /schedule {finLe} à 30 s près, jeton en en-tête, rien d'autre dans le corps
P4  serveur injoignable (activation puis test) : "Serveur injoignable", pas d'erreur JS, pas de boîte de dialogue, l'app reste utilisable
P5  horloge décalée : un seul nouvel essai avec l'heure du serveur ; 409 : réabonnement puis un seul nouvel essai ; 401 : nouveau jeton
P6  désactivation : DELETE /device, désabonnement, clé supprimée
P7  permission refusée : "Bloquée", aucun bouton ; navigateur sans push : "Indisponible"
P8  aucune donnée de séance dans aucune requête ; aucune autre clé ovryk.* modifiée
P9  export, validation, application d'une restauration : ovryk.push absente de l'export, intacte après restauration
P10 Réinitialiser efface ovryk.push et prévient le serveur (DELETE /device avec le jeton)
P11 sw.js : l'événement push affiche toujours "Repos terminé" avec le tag ovryk-rest-timer, même sans données ; notificationclick conservé ; le serveur de push ne passe pas par le cache
Usage : python3 test_push_lot2.py <index.html> [export.json]   (serveur sur 127.0.0.1:8765 pour P10 et P11)"""
import sys, json, tempfile, shutil, os, re, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

HTML = Path(sys.argv[1]).resolve()
EXPORT = Path(sys.argv[2] if len(sys.argv) > 2 else 'backups/ovryk-export-2026-12-03.json')
DATA = json.load(open(EXPORT))['data']
KEYS = ['exercises', 'routines', 'sessions', 'settings', 'forceCycles', 'meta']
URL = os.environ.get('OVRYK_URL', 'http://127.0.0.1:8765/index.html')
SRV = 'https://ovryk-push.ovryk-app.workers.dev'
res = []
def check(c, m): res.append(bool(c)); print(('ok     ' if c else 'ECHEC  ') + m)

TMP = Path(tempfile.mkdtemp(prefix='ovryk-push-'))
marker = "\n  runMuscuPurgeIfNeeded();\n"
src = HTML.read_text(encoding='utf-8'); assert src.count(marker) == 1
(TMP / 'index.html').write_text(src.replace(marker, "\n  window.__t = { collect: collectAllOvrykData, validate: validateBackupFile, apply: applyBackupData };\n  runMuscuPurgeIfNeeded();\n"), encoding='utf-8')
if (HTML.parent / 'assets').exists(): shutil.copytree(HTML.parent / 'assets', TMP / 'assets')
COPY = TMP / 'index.html'

# faux PushManager : abonnement en mémoire, compteurs
INIT = """(() => {
  window.__pm = { subscribes: 0, unsubs: 0, sub: null };
  const mk = () => ({ endpoint: 'https://web.push.apple.com/FAKE-ENDPOINT',
    toJSON() { return { endpoint: this.endpoint, keys: { p256dh: 'BP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A8', auth: 'BTBZMqHH6r4Tts7J_aSIgg' } }; },
    unsubscribe() { window.__pm.unsubs++; window.__pm.sub = null; return Promise.resolve(true); } });
  const reg = { pushManager: {
    getSubscription() { return Promise.resolve(window.__pm.sub); },
    subscribe(o) { window.__pm.subscribes++; window.__pm.opts = { uvo: o.userVisibleOnly, keyLen: o.applicationServerKey.length, key0: o.applicationServerKey[0] }; window.__pm.sub = mk(); return Promise.resolve(window.__pm.sub); } },
    showNotification() { return Promise.resolve(); } };
  Object.defineProperty(navigator.serviceWorker, 'ready', { get: () => Promise.resolve(reg) });
  if (window.__perm) Object.defineProperty(Notification, 'permission', { get: () => window.__perm });
  window.__dialogs = 0; window.alert = () => { window.__dialogs++; };
})();"""

class Net:
    """faux serveur : file de réponses ('ok' par défaut), 'down' = réseau coupé"""
    def __init__(self): self.calls = []; self.queue = {}; self.server_now = None
    def push(self, path, *r): self.queue.setdefault(path, []).extend(r)
    def handler(self, route):
        req = route.request
        cors = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': 'Authorization, Content-Type', 'Access-Control-Allow-Methods': 'GET, POST, DELETE, OPTIONS'}
        if req.method == 'OPTIONS': return route.fulfill(status=204, headers=cors)
        path = req.url.replace(SRV, '')
        body = json.loads(req.post_data) if req.post_data else None
        self.calls.append({'m': req.method, 'path': path, 'auth': req.headers.get('authorization'), 'body': body, 'raw': req.post_data})
        q = self.queue.get(path, [])
        r = q.pop(0) if q else 'ok'
        if r == 'down': return route.abort()
        if r == 'ok':
            out = {'ok': True, 'token': 'A' * 22 + '.' + 'B' * 43} if path == '/subscribe' else {'ok': True}
            return route.fulfill(status=200, headers=cors, content_type='application/json', body=json.dumps(out))
        status, out = r
        return route.fulfill(status=status, headers=cors, content_type='application/json', body=json.dumps(out))
    def only(self, path): return [c for c in self.calls if c['path'] == path]

def boot(b, url, net, perm=None, nopush=False):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
    ctx.route(SRV + '/**', net.handler)
    ctx.add_init_script("window.__perm = %s;" % json.dumps(perm or 'granted'))
    ctx.add_init_script(INIT)
    pg = ctx.new_page(); pg.errors = []; pg.on('pageerror', lambda e: pg.errors.append(str(e)))
    pg.goto(url); pg.evaluate("() => { localStorage.clear(); localStorage.setItem('ovryk.muscuPurge', '{}'); }")
    for k in KEYS: pg.evaluate("([k, v]) => localStorage.setItem(k, v)", ['ovryk.' + k, json.dumps(DATA[k])])
    pg.reload(); pg.wait_for_timeout(500); pg.reload(); pg.wait_for_timeout(500)
    return ctx, pg
def settings(pg):
    pg.click('.nav-btn[data-target="dashboard"]'); pg.wait_for_timeout(200); pg.click('#dash-settings-btn'); pg.wait_for_timeout(400)
    pg.evaluate("() => document.getElementById('push-section').scrollIntoView()"); pg.wait_for_timeout(150)
def status(pg): return pg.inner_text('#push-status').strip()
def vis(pg, sel): return pg.is_visible(sel)
def pstate(pg):
    v = pg.evaluate("() => localStorage.getItem('ovryk.push')"); return json.loads(v) if v else None
def others(pg): return pg.evaluate("() => JSON.stringify(Object.keys(localStorage).filter(k => k.startsWith('ovryk.') && k !== 'ovryk.push' && !k.startsWith('ovryk.backup.')).sort().map(k => [k, localStorage.getItem(k)]))")
def wait(pg, ms=600): pg.wait_for_timeout(ms)

with sync_playwright() as p:
    b = p.chromium.launch()

    # P1
    net = Net(); ctx, pg = boot(b, COPY.as_uri(), net); snap = others(pg)
    settings(pg)
    check(vis(pg, '#push-section') and 'alerte écran verrouillé' in pg.text_content('#push-section').lower(), 'P1 section "Alerte écran verrouillé" affichée dans Réglages')
    check(status(pg) == 'Désactivée' and not vis(pg, '#push-test-btn') and pg.inner_text('#push-toggle-label') == 'Activer', 'P1 état "Désactivée", bouton Activer, pas de bouton de test')
    check(not net.calls and pstate(pg) is None, 'P1 ouverture de Réglages : aucune requête réseau, aucune écriture')
    check(others(pg) == snap, 'P1 aucune autre clé modifiée')

    # P2
    pg.click('#push-toggle-btn'); wait(pg, 800)
    subs = net.only('/subscribe'); st = pstate(pg)
    check(len(subs) == 1 and subs[0]['m'] == 'POST' and subs[0]['auth'] is None, 'P2 un seul POST /subscribe, sans jeton à la première activation')
    check(subs and set(subs[0]['body'].keys()) == {'subscription'} and set(subs[0]['body']['subscription'].keys()) == {'endpoint', 'keys'} and set(subs[0]['body']['subscription']['keys'].keys()) == {'p256dh', 'auth'}, 'P2 corps = abonnement du navigateur seulement')
    o = pg.evaluate("window.__pm.opts")
    check(o['uvo'] is True and o['keyLen'] == 65 and o['key0'] == 4, 'P2 subscribe : userVisibleOnly, clé VAPID publique de 65 octets (0x04)')
    check(st and st['token'] == 'A' * 22 + '.' + 'B' * 43 and st['endpoint'].startswith('https://web.push.apple.com/'), 'P2 jeton et abonnement enregistrés dans ovryk.push')
    check(status(pg) == 'Activée' and vis(pg, '#push-test-btn') and pg.inner_text('#push-toggle-label') == 'Désactiver', 'P2 état "Activée", test et Désactiver proposés')

    # P3
    t0 = pg.evaluate("Date.now()"); pg.click('#push-test-btn'); wait(pg, 600)
    sch = net.only('/schedule'); t1 = pg.evaluate("Date.now()")
    check(len(sch) == 1 and sch[0]['m'] == 'POST' and sch[0]['auth'] == 'Bearer ' + st['token'], 'P3 POST /schedule avec le jeton d\'appareil en en-tête')
    check(sch and list(sch[0]['body'].keys()) == ['finLe'] and t0 + 30000 <= sch[0]['body']['finLe'] <= t1 + 30000, 'P3 corps = {finLe} à maintenant + 30 s')
    check('30 secondes' in pg.inner_text('#push-note'), 'P3 message de confirmation affiché')
    check(not pg.errors and pg.evaluate('window.__dialogs') == 0, 'P3 aucune erreur JS, aucune boîte de dialogue')

    # P6 désactivation
    pg.click('#push-toggle-btn'); wait(pg, 800)
    dele = net.only('/device')
    check(len(dele) == 1 and dele[0]['m'] == 'DELETE' and dele[0]['auth'] == 'Bearer ' + st['token'] and dele[0]['raw'] is None, 'P6 DELETE /device avec le jeton, sans corps')
    check(pstate(pg) is None and pg.evaluate("window.__pm.unsubs") == 1 and status(pg) == 'Désactivée', 'P6 clé supprimée, navigateur désabonné, état "Désactivée"')
    # P8 : tout le trafic et aucune donnée de séance
    allraw = json.dumps(net.calls)
    names = [e['name'] for e in DATA['exercises'] if e.get('name')][:30]
    check(not any(n in allraw for n in names) and '"sessions"' not in allraw and 'oneRepMax' not in allraw, 'P8 aucune donnée de séance, d\'exercice ni de 1RM dans les requêtes')
    check(others(pg) == snap, 'P8 activer, tester, désactiver : aucune autre clé ovryk.* modifiée')
    check(not pg.errors, 'P8 aucune erreur JS %s' % pg.errors[:1]); ctx.close()

    # P4 serveur injoignable
    net = Net(); net.push('/subscribe', 'down'); ctx, pg = boot(b, COPY.as_uri(), net); snap = others(pg); settings(pg)
    pg.click('#push-toggle-btn'); wait(pg, 800)
    check(status(pg) == 'Serveur injoignable' and pstate(pg) is None and vis(pg, '#push-note'), 'P4 activation sans serveur : "Serveur injoignable", rien d\'enregistré')
    check(not pg.errors and pg.evaluate('window.__dialogs') == 0 and others(pg) == snap, 'P4 aucune erreur JS, aucune boîte de dialogue, données intactes')
    pg.click('#push-toggle-btn'); wait(pg, 800)
    check(status(pg) == 'Activée' and pg.evaluate("window.__pm.subscribes") == 1, 'P4 le serveur revient : activation réussie, l\'abonnement du navigateur est réutilisé')
    net.push('/schedule', 'down'); pg.click('#push-test-btn'); wait(pg, 700)
    check(status(pg) == 'Serveur injoignable' and pstate(pg) is not None, 'P4 test sans serveur : "Serveur injoignable", l\'abonnement est conservé')
    net.push('/schedule', (500, {'erreur': 'interne'})); pg.click('#push-test-btn'); wait(pg, 700)
    check(status(pg) == 'Serveur injoignable', 'P4 erreur 500 : traitée comme injoignable')
    check(not pg.errors and pg.evaluate('window.__dialogs') == 0, 'P4 aucune erreur JS, aucune boîte de dialogue'); ctx.close()

    # P5 horloge décalée, 409, 401
    net = Net(); ctx, pg = boot(b, COPY.as_uri(), net); settings(pg)
    pg.click('#push-toggle-btn'); wait(pg, 700)
    srv_now = pg.evaluate("Date.now()") + 7 * 60000
    net.push('/schedule', (400, {'erreur': 'finLe_trop_lointain', 'serveurMaintenant': srv_now}))
    pg.click('#push-test-btn'); wait(pg, 800); sch = net.only('/schedule')
    check(len(sch) == 2 and abs(sch[1]['body']['finLe'] - (srv_now + 30000)) < 2000 and status(pg) == 'Activée', 'P5 horloge décalée : un seul nouvel essai avec l\'heure du serveur')
    n0 = len(net.calls); net.push('/schedule', (409, {'erreur': 'pas_d_abonnement'}))
    pg.click('#push-test-btn'); wait(pg, 900); seq = [(c['m'], c['path']) for c in net.calls[n0:]]
    check(seq == [('POST', '/schedule'), ('POST', '/subscribe'), ('POST', '/schedule')], 'P5 409 : réabonnement puis un seul nouvel essai %s' % seq)
    check(net.only('/subscribe')[-1]['auth'] is not None, 'P5 le réabonnement garde le même jeton (renouvellement)')
    n0 = len(net.calls); net.push('/schedule', (401, {'erreur': 'jeton_invalide'}), (401, {'erreur': 'jeton_invalide'}))
    pg.click('#push-test-btn'); wait(pg, 900); seq = [(c['m'], c['path'], c['auth'] is None) for c in net.calls[n0:]]
    check(seq == [('POST', '/schedule', False), ('POST', '/subscribe', True), ('POST', '/schedule', False)], 'P5 401 : jeton oublié, nouvel abonnement sans jeton, un seul nouvel essai %s' % seq)
    check(not pg.errors, 'P5 aucune erreur JS'); ctx.close()

    # P7
    net = Net(); ctx, pg = boot(b, COPY.as_uri(), net, perm='denied'); settings(pg)
    check(status(pg) == 'Bloquée' and not vis(pg, '#push-toggle-btn') and not vis(pg, '#push-test-btn') and vis(pg, '#push-note'), 'P7 permission refusée : "Bloquée", aucun bouton, explication')
    check(not net.calls and pstate(pg) is None, 'P7 aucune requête, aucune écriture'); ctx.close()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block'); ctx.route(SRV + '/**', Net().handler)
    ctx.add_init_script("delete window.PushManager;")
    pg = ctx.new_page(); pg.errors = []; pg.on('pageerror', lambda e: pg.errors.append(str(e)))
    pg.goto(COPY.as_uri()); pg.evaluate("() => { localStorage.clear(); localStorage.setItem('ovryk.muscuPurge', '{}'); }")
    for k in KEYS: pg.evaluate("([k, v]) => localStorage.setItem(k, v)", ['ovryk.' + k, json.dumps(DATA[k])])
    pg.reload(); wait(pg, 500); pg.reload(); wait(pg, 500); settings(pg)
    check(status(pg) == 'Indisponible' and not vis(pg, '#push-toggle-btn') and not pg.errors, 'P7 navigateur sans push : "Indisponible", aucun bouton, aucune erreur'); ctx.close()

    # P9 export / restauration
    net = Net(); ctx, pg = boot(b, COPY.as_uri(), net); settings(pg)
    pg.click('#push-toggle-btn'); wait(pg, 700); tok = pstate(pg)['token']
    exp = pg.evaluate("() => window.__t.collect()"); txt = json.dumps(exp)
    check('ovryk.push' not in txt and tok not in txt and 'web.push.apple.com' not in txt, 'P9 export : ni la clé, ni le jeton, ni l\'abonnement')
    check(set(exp['data'].keys()) <= set(KEYS), 'P9 export : mêmes sections qu\'avant %s' % sorted(exp['data'].keys()))
    bad = json.loads(txt); bad.pop('summary', None); bad['data']['push'] = {'token': 'x'}; bad['data']['ovryk.push'] = {'token': 'x'}
    v = pg.evaluate("(x) => window.__t.validate(x)", bad)
    before = pg.evaluate("() => localStorage.getItem('ovryk.push')")
    if 'error' not in v: pg.evaluate("(d) => window.__t.apply(d)", v['data']); wait(pg, 400)
    check(pg.evaluate("() => localStorage.getItem('ovryk.push')") == before and 'x' not in json.dumps(pstate(pg)), 'P9 import : une clé push glissée dans un fichier n\'est jamais écrite')
    before = pg.evaluate("() => localStorage.getItem('ovryk.push')")
    good = json.loads(txt); good.pop('summary', None)
    v = pg.evaluate("(x) => window.__t.validate(x)", good)
    if 'error' not in v:
        pg.evaluate("(d) => window.__t.apply(d)", v['data']); wait(pg, 400)
    check(pg.evaluate("() => localStorage.getItem('ovryk.push')") == before, 'P9 restauration : ovryk.push intacte (ni écrasée ni supprimée)'); ctx.close()

    # P10 / P11 (serveur local nécessaire)
    try: urllib.request.urlopen(URL, timeout=3); srv = True
    except Exception: srv = False
    if srv:
        net = Net(); ctx, pg = boot(b, URL, net); settings(pg)
        pg.click('#push-toggle-btn'); wait(pg, 700); tok = pstate(pg)['token']
        pg.click('#reset-app-btn'); wait(pg, 250); pg.click('#confirm-modal-confirm'); wait(pg, 2200)
        check(pg.evaluate("() => localStorage.getItem('ovryk.push')") is None, 'P10 Réinitialiser : ovryk.push effacée')
        d = net.only('/device')
        check(len(d) == 1 and d[0]['m'] == 'DELETE' and d[0]['auth'] == 'Bearer ' + tok, 'P10 Réinitialiser : le serveur est prévenu (DELETE /device avec le jeton)')
        ctx.close()
        # P11 : vrai service worker
        base = URL.rsplit('/', 1)[0]
        ctx = b.new_context(service_workers='allow'); ctx.grant_permissions(['notifications'], origin=base); pg = ctx.new_page(); pg.goto(base + '/index.html'); wait(pg, 1500)
        w = ctx.service_workers[0] if ctx.service_workers else None
        if w is None:
            pg.wait_for_timeout(2000); w = ctx.service_workers[0] if ctx.service_workers else None
        check(w is not None, 'P11 service worker actif')
        if w:
            swsrc = urllib.request.urlopen(base + '/sw.js').read().decode()
            check("addEventListener('push'" in swsrc and "addEventListener('notificationclick'" in swsrc and "ovryk-push.ovryk-app.workers.dev" in swsrc, 'P11 gestionnaires push et notificationclick présents, serveur de push hors cache')
            # Chrome sans interface refuse d'afficher (pas d'autorisation) : on espionne showNotification
            def deliver(init):
                return w.evaluate("""async (init) => {
                  const calls = []; const reg = self.registration; const orig = reg.showNotification;
                  reg.showNotification = function (title, opts) { calls.push({ title, body: opts.body, tag: opts.tag, icon: opts.icon, vibrate: !!opts.vibrate }); return Promise.resolve(); };
                  let waited = 0; const ev = new PushEvent('push', init); const wu = ev.waitUntil.bind(ev);
                  ev.waitUntil = (p) => { waited++; return wu(p); };
                  self.dispatchEvent(ev); await new Promise(r => setTimeout(r, 300));
                  reg.showNotification = orig; return { calls, waited }; }""", init)
            try:
                for label, init in [('avec données', {'data': 'n\'importe quoi'}), ('sans données', {}), ('avec JSON illisible', {'data': '{pas du json'})]:
                    out = deliver(init)
                    c = out['calls']
                    check(len(c) == 1 and out['waited'] == 1 and c[0]['title'] == 'Repos terminé' and c[0]['tag'] == 'ovryk-rest-timer' and c[0]['icon'], 'P11 push %s : une notification visible "Repos terminé", attachée à waitUntil %s' % (label, c))
                    check(c and 'Squat' not in json.dumps(c) and c[0]['body'] == 'C’est reparti pour la série suivante.', 'P11 push %s : texte fixe' % label)
            except Exception as e:
                check(False, 'P11 livraison d\'un push simulé impossible : %s' % str(e)[:160])
            tag_app = re.search(r"reg\.showNotification\('Repos terminé', \{[^}]*tag: '([^']+)'", src, re.S)
            check(tag_app and tag_app.group(1) == 'ovryk-rest-timer' and "tag: 'ovryk-rest-timer'" in swsrc, 'P11 même tag que la notification locale de l\'app (la seconde remplace la première, pas de doublon)')
        ctx.close()
    else:
        print('IGNORÉ P10 et P11 : serveur absent')
    b.close()

print('\n%d / %d' % (sum(res), len(res)))
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(0 if all(res) else 1)
