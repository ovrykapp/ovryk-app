"""LOT-26 (v245) : lancement d'un WOD (bouton « Lancer », sans chrono ni son). « Enregistrer mon résultat » n'apparaît qu'une
fois le WOD lancé. Clé temporaire ovryk.wodLance hors DB_KEYS ({ v: 1, sig, le }). Données FABRIQUÉES (catalogue fictif),
sauvegarde en ligne simulée (routes Playwright), aucun vrai export, aucun appel réseau.
  L1  valeurs hostiles sur la clé (JSON cassé, tableau, objet vide, __proto__, clé en trop, signature mal formée, horodatage
      absurde, version inconnue, texte trop long) : aucune exception, aucune carte « Lancé », clé laissée telle quelle ;
      témoin : une clé valide fait bien apparaître « Lancé »
  L2  carte sans lancement : seulement « Lancer », pas de bouton Enregistrer ; aucune clé WOD écrite au chargement, à
      l'ouverture de l'onglet, au défilement des cartes, à l'ouverture de « Mes résultats » et à la bascule (espion posé
      avant le chargement) ; L1 aussi : une clé abîmée vaut « rien de lancé » (Lancer sans confirmation)
  L3  « Lancer » : clé { v, sig, le } (signature du WOD, jamais son identifiant), une seule écriture, carte « Lancé » avec
      Enregistrer et Annuler le lancement, les autres cartes inchangées
  L4  le lancement survit à un rechargement
  L5  second lancement : confirmation « Remplacer le WOD lancé par celui-ci ? » ; annulée : rien ne change ; acceptée : remplacé
  L6  « Annuler le lancement » : clé effacée, carte revenue à « Lancer »
  L7  résultat enregistré : sig du WOD, lancement effacé
  L8  stockage plein à l'enregistrement : lancement conservé, le résultat reste enregistrable
  L9  stockage plein au lancement : message clair, la carte n'affiche pas « Lancé », puis lancement possible
  L10 réimport du catalogue qui renumérote : la signature retrouve le WOD, la clé n'est pas réécrite
  L11 catalogue absent, illisible, ou WOD disparu : aucune carte « Lancé », clé intacte, aucune erreur
  L12 deux WODs de même signature : les deux apparaissent lancés
  L13 la clé n'est pas dans l'export
  L14 la clé n'est pas dans la sauvegarde en ligne
  L15 restauration (fichier normal, et fichier qui contiendrait la clé) : la clé du téléphone n'est jamais touchée
  L16 la réinitialisation efface la clé
  L17 390 et 375 px : Lancer, Enregistrer, Annuler le lancement d'au moins 44 px, aucun débordement
  L18 résultats existants, regroupement « Par WOD » et badges Meilleur identiques à v244-stable (git show)
  L19 bouton Enregistrer devenu périmé (lancement effacé ailleurs) : le formulaire ne s'ouvre pas, la carte se met à jour
Usage : python3 test_wod_lance.py <dossier de travail>   (site servi sur OVRYK_URL)"""
import json, os, re, socket, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import restore_commun as R
from restore_commun import check

W = R.workdir()
RACINE = Path(__file__).resolve().parents[2]
FIX = RACINE / 'dossier-lots' / 'tests' / 'fixtures' / 'catalogue-wod-fictif.json'
FIXTURE = json.loads(FIX.read_text(encoding='utf-8'))
LANCE, CLE, CAT, SET = 'ovryk.wodLance', 'ovryk.wodResults', 'ovryk.wodCatalog', 'ovryk.wodSettings'
HOST = 'https://hroxwrcxvhpvlpmxeixw.supabase.co'
A, B, C = FIXTURE['wods'][0], FIXTURE['wods'][2], FIXTURE['wods'][3]   # w0001 et w0003 for time, w0004 amrap

def catalogue(wods): return json.dumps({'version': FIXTURE.get('version', 1), 'wods': wods}, ensure_ascii=False)
def onglet(page): page.click('.nav-btn[data-target="wod"]'); page.wait_for_timeout(250)
def poser_cat(page, wods):
    page.evaluate("([k, v]) => localStorage.setItem(k, v)", [CAT, catalogue(wods)]); page.reload(); page.wait_for_timeout(400); onglet(page)
def brut(page, k): return page.evaluate("(k) => localStorage.getItem(k)", k)
def poser(page, k, v): page.evaluate("([k, v]) => v === null ? localStorage.removeItem(k) : localStorage.setItem(k, v)", [k, v])
def bib(page, fn, w): return page.evaluate("([f, w]) => window.OVRYK_WOD_BIBLIOTHEQUE[f](w)", [fn, w])
ESPION = """() => { if (window.__espion) return; window.__espion = true; window.__cles = []; const o = Storage.prototype.setItem, r = Storage.prototype.removeItem;
  Storage.prototype.setItem = function (k, v) { window.__cles.push('set:' + k); return o.call(this, k, v); };
  Storage.prototype.removeItem = function (k) { window.__cles.push('del:' + k); return r.call(this, k); }; }"""
def espion(page): page.evaluate(ESPION); page.evaluate("() => { window.__cles = []; }")
def ecrit(page): return page.evaluate("() => window.__cles || []")
def cartes(page):
    """{ id : (lancé ?, [textes des boutons]) } des cartes affichées"""
    return page.evaluate("""() => Object.fromEntries([...document.querySelectorAll('#wod-cartes .wod-carte')].map(c => [c.getAttribute('data-wod-id'),
        [!!c.querySelector('.wod-lance-etat'), [...c.querySelectorAll('.wod-carte-actions button')].map(b => b.textContent)]]))""")
NON = [False, ['Lancer']]
OUI = [True, ['Enregistrer mon résultat', 'Annuler le lancement']]
def clic(page, classe, wid):
    """clique le bouton s'il existe ; sinon ne fait rien (le contrôle qui suit échoue proprement, sans arrêter le test)"""
    sel = '#wod-cartes .%s[data-wod-id="%s"]' % (classe, wid)
    if not page.query_selector(sel): return False
    page.click(sel); page.wait_for_timeout(200); return True
def modal(page): return page.is_visible('#confirm-modal-overlay')
def message(page): return page.inner_text('#wod-message') if page.is_visible('#wod-message') else ''
def plein(page, cle, actif):
    page.evaluate("""([c, a]) => { window.__plein = a ? c : null; if (window.__pleinPose) return; window.__pleinPose = true; const o = Storage.prototype.setItem;
        Storage.prototype.setItem = function (k, v) { if (window.__plein && k === window.__plein) { const e = new Error('plein'); e.name = 'QuotaExceededError'; throw e; } return o.call(this, k, v); }; }""", [cle, actif])
def fermer_panneaux(page):
    for sel in ('#wod-formulaire-fermer', '#wod-resultats-fermer'):
        if page.is_visible(sel): page.click(sel); page.wait_for_timeout(120)
def exporter(page, nom):
    R.settings(page)
    with page.expect_download() as dl:
        page.click('#dashboard-export-btn')
    p = W / nom; dl.value.save_as(str(p))
    return p
def rec(rid, i, emp, sig=None, rx=True, t=600):
    d = {'v': 1, 'id': rid, 'date': '2026-12-%02d' % (1 + i), 'creeLe': 1767000000000 + i, 'titre': 'For time 12 min', 'format': 'for_time',
         'type': 'rounds', 'duree': 720, 'cap': 900, 'empreinte': emp}
    if sig: d['sig'] = sig
    d.update({'rx': rx, 'score': {'t': t}, 'note': ''}); return d

class Fake:
    def __init__(self, page, plan):
        self.plan = plan; self.sent = []
        page.route(re.compile(r'https://[^/]*\.supabase\.co/.*'), self.handle)
    def handle(self, route, request):
        key = request.method + ' ' + request.url.replace(HOST, '')
        if key.startswith('GET /rest/v1/backups?id=eq.') and key.endswith('&select=fingerprint,sessions_count'): key = 'VERIFY'
        if key == 'POST /rest/v1/backups':
            try: self.sent.append(request.post_data)
            except Exception: self.sent.append(None)
        seq = self.plan.get(key)
        if not seq: route.fulfill(status=599, body='inattendu'); return
        st, body = seq[0]
        if body == 'echo':
            last = json.loads(self.sent[-1] or '{}')
            body = [{'fingerprint': last.get('fingerprint'), 'sessions_count': last.get('sessions_count')}]
        route.fulfill(status=st, body=body if isinstance(body, str) else json.dumps(body), headers={'content-type': 'application/json'})
def connecter(page):
    page.evaluate("(s) => localStorage.setItem('ovryk.cloud.auth', JSON.stringify(s))",
                  {'access_token': 'acc-0', 'refresh_token': 'ref-0', 'expires_at': int(time.time()) + 3600,
                   'user': {'id': 'u-1', 'email': 'un@exemple.test'}, 'savedAt': '2026-10-14T10:00:00.000Z'})
    page.reload(); page.wait_for_timeout(300)

def port_libre():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p
def site_du_tag(tag, dest):
    """fichiers suivis du tag, lus un par un par git show (jamais l'arbre de travail)"""
    noms = subprocess.run(['git', 'ls-tree', '-r', '--name-only', tag], cwd=str(RACINE), capture_output=True, text=True, check=True).stdout.split('\n')
    for n in noms:
        if not n or not (n in ('index.html', 'sw.js', 'manifest.json') or n.startswith('data/') or n.startswith('assets/') or n.endswith('.png')): continue
        if '/' in n and n.split('/')[0] not in ('data', 'assets'): continue
        f = dest / n; f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(subprocess.run(['git', 'show', tag + ':' + n], cwd=str(RACINE), capture_output=True, check=True).stdout)
def servir(dossier):
    port = port_libre()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], cwd=str(dossier), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = 'http://127.0.0.1:%d/index.html' % port
    for _ in range(50):
        try: urllib.request.urlopen(url, timeout=1).read(1); break
        except Exception: time.sleep(0.1)
    return srv, url

TMP = Path(tempfile.mkdtemp(prefix='ovryk-lot26-'))
serveurs = []
with sync_playwright() as p:
    b = p.chromium.launch()
    try:
        ctx, page, errors = R.fresh(b, R.dataset('a', 2))
        page.set_default_timeout(8000)
        poser_cat(page, [A, B])
        sA, sB = bib(page, 'signature', A), bib(page, 'signature', B)
        T0 = int(time.time() * 1000)

        # L1 valeurs hostiles
        valide = json.dumps({'v': 1, 'sig': sA, 'le': T0})
        hostiles = ['{', '[]', '[1,2]', '{}', 'null', '"abc"', '123', 'true',
                    '{"__proto__":{"v":1},"v":1,"sig":"%s","le":%d}' % (sA, T0), '{"__proto__":1,"sig":"%s","le":%d}' % (sA, T0),
                    json.dumps({'v': 1, 'sig': sA, 'le': T0, 'x': 1}), json.dumps({'v': 1, 'sig': sA}), json.dumps({'v': 2, 'sig': sA, 'le': T0}),
                    json.dumps({'v': 1, 'sig': sA.upper(), 'le': T0}), json.dumps({'v': 1, 'sig': sA[:7], 'le': T0}), json.dumps({'v': 1, 'sig': 'zzzzzzzz', 'le': T0}),
                    json.dumps({'v': 1, 'sig': None, 'le': T0}), json.dumps({'v': 1, 'sig': [sA], 'le': T0}),
                    json.dumps({'v': 1, 'sig': sA, 'le': -5}), json.dumps({'v': 1, 'sig': sA, 'le': T0 + 0.5}), json.dumps({'v': 1, 'sig': sA, 'le': str(T0)}),
                    json.dumps({'v': 1, 'sig': sA, 'le': 7258118400000}), json.dumps({'v': 1, 'sig': sA, 'le': 1e300}), json.dumps({'v': 1, 'sig': sA, 'le': 0}),
                    json.dumps({'v': 1, 'sig': sA, 'le': T0, 'n': 'x' * 300})]
        rates = []
        for v in hostiles:
            poser(page, LANCE, v); n_err = len(errors)
            page.reload(); page.wait_for_timeout(300); onglet(page)
            c = cartes(page)
            if not (c and all(x == NON for x in c.values()) and brut(page, LANCE) == v and len(errors) == n_err): rates.append((v[:40], c, errors[n_err:n_err + 1]))
        check(not rates, 'L1 %d valeurs hostiles : aucune exception, aucune carte « Lancé », clé laissée telle quelle (%s)' % (len(hostiles), rates[:2]))
        # une clé abîmée vaut « rien de lancé » : « Lancer » ne demande aucune confirmation de remplacement
        rates = []
        for v in (json.dumps({'v': 1, 'sig': sB.upper(), 'le': T0}), json.dumps({'v': 1, 'sig': 'zzzzzzzz', 'le': T0}), json.dumps({'v': 1, 'sig': [sB], 'le': T0}),
                  json.dumps({'v': 1, 'sig': sB, 'le': 7258118400000}), json.dumps({'v': 1, 'sig': sB, 'le': T0, 'x': 1}), '[1,2]', '{'):
            poser(page, LANCE, v); page.reload(); page.wait_for_timeout(300); onglet(page)
            clic(page, 'wod-lancer-btn', A['id'])
            conf = modal(page)
            if conf: page.click('#confirm-modal-cancel'); page.wait_for_timeout(120)
            k = json.loads(brut(page, LANCE) or 'null') if brut(page, LANCE) not in ('{', '[1,2]') else None
            if conf or not (isinstance(k, dict) and k.get('sig') == sA): rates.append(v[:40])
        check(not rates, 'L1 clé abîmée (signature mal formée, horodatage absurde, clé en trop, tableau, JSON cassé) : « Lancer » sans confirmation de remplacement (%s)' % rates)
        poser(page, LANCE, valide); page.reload(); page.wait_for_timeout(300); onglet(page)
        check(cartes(page) == {A['id']: OUI, B['id']: NON}, 'L1 témoin : une clé valide fait apparaître « Lancé » sur son WOD seulement (%s)' % cartes(page))
        poser(page, LANCE, None)

        # L2 carte sans lancement, rien n'est écrit à l'ouverture : espion posé avant le chargement (les cartes peuvent être
        #    construites dès le démarrage) ; seules les clés WOD comptent (le démarrage a ses propres écritures, hors lot)
        page.add_init_script(ESPION.replace('() => {', '(() => {', 1) + ')();')
        page.reload(); page.wait_for_timeout(300)
        onglet(page)
        c = cartes(page)
        page.evaluate("() => { const e = document.getElementById('wod-cartes'); e.scrollLeft = e.clientWidth; e.dispatchEvent(new Event('scroll')); }"); page.wait_for_timeout(150)
        page.click('#wod-resultats-btn' if page.is_visible('#wod-resultats-btn') else '#wod-vide-resultats-btn'); page.wait_for_timeout(200)
        if page.is_visible('#wod-vue-wod'): page.click('#wod-vue-wod'); page.wait_for_timeout(120); page.click('#wod-vue-date'); page.wait_for_timeout(120)
        fermer_panneaux(page)
        check(c == {A['id']: NON, B['id']: NON} and not page.query_selector('#wod-cartes .wod-resultat-btn'),
              'L2 sans lancement : chaque carte n’a que « Lancer », aucun bouton « Enregistrer mon résultat » (%s)' % c)
        wod_ecrits = [x for x in ecrit(page) if x.split(':', 1)[1].startswith('ovryk.wod')]
        check(page.evaluate("() => !!window.__espion") and wod_ecrits == [],
              'L2 chargement, onglet, défilement des cartes, « Mes résultats », bascule : aucune clé WOD écrite (%s)' % wod_ecrits)

        # L3 Lancer
        R.jset(page, CLE, [rec('rex00001', 1, bib(page, 'empreinte', A), t=700), rec('rex00002', 2, bib(page, 'empreinte', A), t=650)])
        page.reload(); page.wait_for_timeout(300); onglet(page); espion(page)
        res_avant = brut(page, CLE); set_avant = brut(page, SET); cat_avant = brut(page, CAT)
        clic(page, 'wod-lancer-btn', A['id'])
        k = json.loads(brut(page, LANCE) or 'null')
        check(isinstance(k, dict) and list(k.keys()) == ['v', 'sig', 'le'] and k['v'] == 1 and k['sig'] == sA and isinstance(k['le'], int) and abs(k['le'] - time.time() * 1000) < 60000
              and A['id'] not in json.dumps(k), 'L3 « Lancer » : clé { v, sig, le } avec la signature du WOD, jamais son identifiant (%s)' % k)
        check(ecrit(page) == ['set:' + LANCE], 'L3 une seule écriture, la clé du lancement (%s)' % ecrit(page))
        check(cartes(page) == {A['id']: OUI, B['id']: NON}, 'L3 carte « Lancé » avec Enregistrer et Annuler le lancement ; l’autre carte inchangée (%s)' % cartes(page))
        check(page.evaluate("(id) => document.activeElement && document.activeElement.closest('.wod-carte') && document.activeElement.closest('.wod-carte').getAttribute('data-wod-id') === id", A['id']),
              'L3 le focus reste sur la carte lancée')
        check(brut(page, CLE) == res_avant and brut(page, SET) == set_avant and brut(page, CAT) == cat_avant, 'L3 résultats, filtres et catalogue inchangés')

        # L4 rechargement
        k_brut = brut(page, LANCE)
        page.reload(); page.wait_for_timeout(300); onglet(page)
        check(cartes(page) == {A['id']: OUI, B['id']: NON} and brut(page, LANCE) == k_brut, 'L4 le lancement survit à un rechargement')

        # L5 second lancement
        espion(page)
        clic(page, 'wod-lancer-btn', B['id'])
        txt = page.inner_text('#confirm-modal-message') if modal(page) else ''
        check(txt == 'Remplacer le WOD lancé par celui-ci ?', 'L5 second lancement : confirmation « Remplacer le WOD lancé par celui-ci ? » (%s)' % txt)
        if modal(page): page.click('#confirm-modal-cancel'); page.wait_for_timeout(150)
        check(brut(page, LANCE) == k_brut and cartes(page) == {A['id']: OUI, B['id']: NON} and ecrit(page) == [],
              'L5 confirmation annulée : rien n’est écrit, le premier WOD reste lancé (%s)' % ecrit(page))
        clic(page, 'wod-lancer-btn', B['id'])
        if modal(page): page.click('#confirm-modal-confirm'); page.wait_for_timeout(200)
        k = json.loads(brut(page, LANCE) or 'null')
        check(k and k['sig'] == sB and cartes(page) == {A['id']: NON, B['id']: OUI}, 'L5 confirmation acceptée : le second WOD remplace le premier, un seul lancé (%s)' % cartes(page))

        # L6 Annuler le lancement
        espion(page)
        clic(page, 'wod-annuler-lancement-btn', B['id'])
        check(brut(page, LANCE) is None and ecrit(page) == ['del:' + LANCE] and cartes(page) == {A['id']: NON, B['id']: NON},
              'L6 « Annuler le lancement » : clé effacée, cartes revenues à « Lancer » (%s)' % ecrit(page))

        # L19 bouton Enregistrer périmé
        clic(page, 'wod-lancer-btn', A['id'])
        poser(page, LANCE, None)
        clic(page, 'wod-resultat-btn', A['id'])
        check(not page.is_visible('#wod-formulaire') and cartes(page) == {A['id']: NON, B['id']: NON},
              'L19 lancement effacé ailleurs : « Enregistrer » ne s’ouvre pas, la carte revient à « Lancer »')

        # L7 résultat enregistré : lancement effacé
        clic(page, 'wod-lancer-btn', A['id'])
        clic(page, 'wod-resultat-btn', A['id'])
        if page.is_visible('#wod-formulaire'): page.fill('#wod-f-min', '9'); page.fill('#wod-f-sec', '30'); page.click('#wod-f-enregistrer'); page.wait_for_timeout(300)
        neufs = [r for r in json.loads(brut(page, CLE) or '[]') if r['id'] not in ('rex00001', 'rex00002')]
        fermer_panneaux(page)
        check(len(neufs) == 1 and neufs[0].get('sig') == sA and neufs[0]['score'] == {'t': 570} and brut(page, LANCE) is None and cartes(page) == {A['id']: NON, B['id']: NON},
              'L7 résultat enregistré avec la signature du WOD, puis lancement effacé (%s)' % cartes(page))

        # L8 stockage plein à l'enregistrement (départ sans lancement, quel que soit l'état laissé par L7)
        poser(page, LANCE, None); page.reload(); page.wait_for_timeout(300); onglet(page)
        clic(page, 'wod-lancer-btn', A['id']); k_brut = brut(page, LANCE)
        res_avant = brut(page, CLE)
        plein(page, CLE, True)
        clic(page, 'wod-resultat-btn', A['id'])
        if page.is_visible('#wod-formulaire'): page.fill('#wod-f-min', '8'); page.fill('#wod-f-sec', '0'); page.click('#wod-f-enregistrer'); page.wait_for_timeout(300)
        alerte = page.is_visible('#wod-resultats-alerte')
        fermer_panneaux(page)
        check(alerte and brut(page, CLE) == res_avant and brut(page, LANCE) == k_brut and cartes(page)[A['id']] == OUI,
              'L8 stockage plein à l’enregistrement : alerte, lancement conservé, carte toujours « Lancé » (%s)' % cartes(page))
        clic(page, 'wod-resultat-btn', A['id'])
        check(page.is_visible('#wod-formulaire'), 'L8 le résultat reste enregistrable (le formulaire s’ouvre)')
        fermer_panneaux(page); plein(page, CLE, False)
        page.reload(); page.wait_for_timeout(300); onglet(page)

        # L9 stockage plein au lancement
        poser(page, LANCE, None); page.reload(); page.wait_for_timeout(300); onglet(page)
        plein(page, LANCE, True)
        clic(page, 'wod-lancer-btn', A['id'])
        msg = message(page)
        check('Stockage plein : le WOD n’est pas lancé' in msg and brut(page, LANCE) is None and cartes(page) == {A['id']: NON, B['id']: NON},
              'L9 stockage plein au lancement : message clair, aucune carte « Lancé » à tort (%s)' % msg[:90])
        plein(page, LANCE, False)
        clic(page, 'wod-lancer-btn', A['id'])
        check(cartes(page)[A['id']] == OUI and 'Stockage plein' not in message(page), 'L9 place libérée : lancement réussi, message retiré')

        # L10 réimport qui renumérote
        k_brut = brut(page, LANCE)
        poser_cat(page, [dict(B, id=A['id']), dict(A, id='w0042')]); espion(page)
        page.reload(); page.wait_for_timeout(300); espion(page); onglet(page)
        check(cartes(page) == {A['id']: NON, 'w0042': OUI} and brut(page, LANCE) == k_brut and ecrit(page) == [],
              'L10 réimport qui renumérote : la signature retrouve le WOD (nouvel identifiant), clé non réécrite (%s)' % cartes(page))

        # L11 catalogue absent, illisible, WOD disparu
        rates = []
        for nom, val in (('absent', None), ('illisible', '{'), ('invalide', '{"version":1,"wods":[{"x":1}]}'), ('WOD disparu', catalogue([B]))):
            poser(page, CAT, val); n_err = len(errors)
            page.reload(); page.wait_for_timeout(300); onglet(page)
            c = cartes(page)
            if page.query_selector('.wod-lance-etat') or brut(page, LANCE) != k_brut or len(errors) != n_err or (nom == 'WOD disparu' and c != {B['id']: NON}):
                rates.append((nom, c, errors[n_err:n_err + 1]))
        check(not rates, 'L11 catalogue absent, illisible, invalide ou WOD disparu : aucune carte « Lancé », clé intacte, aucune erreur (%s)' % rates)

        # L12 deux WODs de même signature
        poser_cat(page, [A, dict(A, id='w0099'), B])
        check(cartes(page) == {A['id']: OUI, 'w0099': OUI, B['id']: NON}, 'L12 deux WODs de même signature : les deux apparaissent lancés (%s)' % cartes(page))
        poser_cat(page, [A, B])

        # L13 export
        f = exporter(page, 'lot26-export.json'); texte = f.read_text(encoding='utf-8'); d = json.loads(texte)
        check(brut(page, LANCE) == k_brut and 'wodLance' not in texte and 'wodLance' not in d.get('data', {}), 'L13 la clé du lancement n’est pas dans l’export')

        # L15 restauration : fichier normal, puis fichier qui contiendrait la clé
        for nom, contenu in (('normal', d), ('avec la clé', dict(d, data=dict(d['data'], wodLance={'v': 1, 'sig': sB, 'le': T0})))):
            fp = W / ('lot26-restaure-%d.json' % len(nom)); fp.write_text(json.dumps(contenu), encoding='utf-8')
            R.import_file(page, str(fp), 800)
            ouvert = R.restore_open(page)
            if ouvert:
                page.click('#restore-confirm-btn'); page.wait_for_timeout(250)
                if modal(page): page.click('#confirm-modal-confirm'); page.wait_for_timeout(1500)
                R.wait_reload(page)
            check(brut(page, LANCE) == k_brut, 'L15 restauration (fichier %s, %s) : la clé du lancement du téléphone n’est pas touchée'
                  % (nom, 'restauré' if ouvert else 'refusé'))
        onglet(page)
        check(cartes(page)[A['id']] == OUI, 'L15 après les restaurations, la carte est toujours « Lancé »')

        # L17 390 et 375 px
        for w_, h_ in ((390, 844), (375, 667)):
            page.set_viewport_size({'width': w_, 'height': h_}); page.wait_for_timeout(200)
            mes = page.evaluate("""() => { const r = (e) => e.getBoundingClientRect();
                const bt = [...document.querySelectorAll('#wod-cartes .wod-carte-actions button')].map(x => { const c = r(x.closest('.wod-carte')), a = r(x);
                    return { t: x.textContent, h: a.height, dedans: a.left >= c.left - 0.5 && a.right <= c.right + 0.5 }; });
                return { bt, deb: document.documentElement.scrollWidth <= window.innerWidth + 1 }; }""")
            textes = sorted({x['t'] for x in mes['bt']})
            check(textes == ['Annuler le lancement', 'Enregistrer mon résultat', 'Lancer'] and all(x['h'] >= 44 and x['dedans'] for x in mes['bt']) and mes['deb'],
                  'L17 %d px : Lancer, Enregistrer, Annuler le lancement d’au moins 44 px, dans la carte, aucun débordement (%s)' % (w_, [(x['t'][:6], x['h']) for x in mes['bt']]))
        page.set_viewport_size({'width': 390, 'height': 844})

        # L16 réinitialisation
        R.settings(page); page.click('#reset-app-btn'); page.wait_for_timeout(200); page.click('#confirm-modal-confirm'); page.wait_for_timeout(1500)
        check(brut(page, LANCE) is None, 'L16 la réinitialisation efface la clé du lancement')
        check(not errors, 'L aucune erreur JavaScript (%s)' % errors[:2])
        ctx.close()

        # L14 sauvegarde en ligne
        ctx, page, errors = R.fresh(b, R.dataset('a', 2))
        poser(page, LANCE, json.dumps({'v': 1, 'sig': sA, 'le': T0})); connecter(page)
        fk = Fake(page, {'POST /rest/v1/backups': [(201, '')], 'VERIFY': [(200, 'echo')]})
        R.settings(page); page.click('#cloud-upload-btn'); page.wait_for_timeout(1200)
        check(fk.sent and fk.sent[-1] and 'wodLance' not in fk.sent[-1], 'L14 la clé du lancement n’est pas dans la sauvegarde en ligne (%d envoi)' % len(fk.sent))
        ctx.close()

        # L18 résultats, regroupement et badges identiques à v244-stable
        d244 = TMP / 'v244'; site_du_tag('v244-stable', d244)
        srv, url244 = servir(d244); serveurs.append(srv)
        vus = {}
        for version, url in (('v244', url244), ('v245', R.URL)):
            ancien = R.URL; R.URL = url
            try: c2, p2, e2 = R.fresh(b, R.dataset('a', 1))
            finally: R.URL = ancien
            p2.evaluate("([k, v]) => localStorage.setItem(k, v)", [CAT, catalogue([A, B, C])]); p2.reload(); p2.wait_for_timeout(400)
            eA, eB = bib(p2, 'empreinte', A), bib(p2, 'empreinte', B)
            jeu = [rec('rp000001', 1, eA, t=700), rec('rp000002', 2, eA, sig=sA, t=650), rec('rp000003', 3, eA, rx=False, t=500), rec('rp000004', 4, eA, rx=False, t=520),
                   rec('rp000005', 5, eB, t=800), rec('rp000006', 6, eB, sig=sB, t=810), rec('rp000007', 7, 'ffff0001', t=300), rec('rp000008', 8, 'ffff0001', t=300)]
            R.jset(p2, CLE, jeu); p2.reload(); p2.wait_for_timeout(400); onglet(p2)
            p2.click('#wod-resultats-btn'); p2.wait_for_timeout(200)
            date = p2.inner_text('#wod-resultats-liste')
            bd = p2.eval_on_selector_all('#wod-resultats-liste .wod-res[data-resultat-id]', "e => e.filter(li => li.querySelector('.is-meilleur')).map(li => li.getAttribute('data-resultat-id'))")
            p2.click('#wod-vue-wod'); p2.wait_for_timeout(150)
            for g in p2.eval_on_selector_all('#wod-resultats-liste button[data-groupe-btn]', 'e => e.map(x => x.getAttribute("data-groupe-btn"))'):
                p2.click('#wod-resultats-liste button[data-groupe-btn="%s"]' % g); p2.wait_for_timeout(120)
            grp = p2.inner_text('#wod-resultats-liste')
            vus[version] = (date, bd, grp, brut(p2, CLE), e2)
            c2.close()
        a4, a5 = vus['v244'], vus['v245']
        check(a4[0] == a5[0] and a4[1] == a5[1] and len(a5[1]) >= 2 and a4[2] == a5[2] and a4[3] == a5[3] and not a4[4] and not a5[4],
              'L18 résultats, regroupement « Par WOD » et badges Meilleur identiques à v244-stable (badges %s)' % a5[1])
    except Exception as e:
        check(False, 'test interrompu : %s : %s' % (type(e).__name__, str(e).splitlines()[0][:160]))
    finally:
        for s in serveurs: s.kill()
        b.close()
R.done()
