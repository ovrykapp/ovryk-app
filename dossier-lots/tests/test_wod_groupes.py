"""LOT-25, L-3 (v244) : signature sig écrite à l'enregistrement, regroupement « Par date / Par WOD » de « Mes résultats »,
badge Meilleur par groupe (signature et niveau), et points R1 à R3 de l'audit de L-2. Données FABRIQUÉES (titres
génériques, catalogue fictif), sauvegarde en ligne simulée (routes Playwright), aucun vrai export, aucun appel réseau.
  U1 R1 plafond : 700 caractères sans sig acceptés ; le même avec sig (717) refusé ; 683 utiles avec sig (700) acceptés, 701 refusés
  U2 groupe d'un résultat : sig s'il est écrit ; sinon signature du WOD du catalogue de même empreinte ; sinon l'empreinte ;
     ces lectures n'écrivent rien
  U3 M1 de l'audit : catalogue absent ou illisible, anciens sans sig et nouveau avec sig du même WOD (même empreinte) :
     un seul groupe, un seul badge Meilleur comme en v243, aucun sig ajouté, rien n'est écrit (fonctions et écran)
  U4 cache du catalogue : réimport renuméroté puis retour, relus dans la même page sans rechargement (jamais de table périmée)
  G1 nouveau résultat : sig = signature du WOD, ordre des clés fixe ; ancien résultat modifié : aucun sig ajouté
  G2 R1 dans le formulaire : note trop longue avec sig, refus propre (message « trop long », rien n'est écrit, formulaire ouvert)
  G3 « Par WOD » : un groupe par WOD (ancien sans sig et nouveau avec sig réunis), nombre, meilleurs Rx et adapté,
     résultat seul montré tel quel, empreinte inconnue groupée à part, groupes du plus récent au plus ancien
  G4 rien n'est écrit : ouvrir la liste, changer de vue, ouvrir et fermer un groupe, fermer le panneau
  G5 modifier et supprimer depuis un groupe ouvert : la vue et le groupe restent
  G6 réimport qui renumérote les identifiants : les résultats avec sig restent groupés, les anciens sans sig de même
     empreinte qu'un résultat avec sig les rejoignent (M1), l'ancien sans voisin avec sig retombe sur son empreinte
     (à part, jamais mélangé à tort), badge Meilleur par groupe
  G7 390 et 375 px : bascule, bouton du groupe, Modifier et Supprimer d'au moins 44 px, aucun débordement
  G8 mêmes badges Meilleur qu'en v243 (code de v243-stable lu par git show) quand le catalogue est inchangé : catalogue
     fictif, et catalogue privé si OVRYK_WOD_CATALOGUE est donné (comptes seulement)
  G9 R2 sauvegarde en ligne : l'envoi contient les résultats avec sig, la restauration en ligne les remet octet pour octet
  G10 R2 annulation de la restauration : ligne « 1 résultat modifié depuis serait remplacé par sa version de la copie »
  G11 R2 v242-stable (git show) efface un résultat avec sig à la prochaine écriture ; v243-stable le garde octet pour octet
  G12 R2 et R3 deux modifications de suite pendant un stockage plein : rien n'est écrit, les deux cartes ont la pastille
      « Non enregistré », le réessai écrit les deux, pastilles et alerte retirées
  G13 R1 restauration d'un fichier avec un résultat de 701 caractères avec sig : « 1 résultat ignoré car invalide »
Usage : python3 test_wod_groupes.py <dossier de travail>   (site servi sur OVRYK_URL ; OVRYK_HTML : index.html à copier
pour les contrôles U, par défaut celui du dépôt ; OVRYK_WOD_CATALOGUE : catalogue privé facultatif, jamais copié)"""
import json, os, re, shutil, socket, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import restore_commun as R
from restore_commun import check

W = R.workdir()
RACINE = Path(__file__).resolve().parents[2]
SRC = Path(os.environ.get('OVRYK_HTML') or (RACINE / 'index.html')).resolve()
FIX = RACINE / 'dossier-lots' / 'tests' / 'fixtures' / 'catalogue-wod-fictif.json'
PRIVE = os.environ.get('OVRYK_WOD_CATALOGUE')
CLE = 'ovryk.wodResults'
CAT = 'ovryk.wodCatalog'
HOST = 'https://hroxwrcxvhpvlpmxeixw.supabase.co'
ORDRE = ['v', 'id', 'date', 'creeLe', 'titre', 'format', 'type', 'duree', 'cap', 'empreinte', 'rx', 'score', 'note']
ORDRE_SIG = ['v', 'id', 'date', 'creeLe', 'titre', 'format', 'type', 'duree', 'cap', 'empreinte', 'sig', 'rx', 'score', 'note']
FIXTURE = json.loads(FIX.read_text(encoding='utf-8'))

def rec(rid, i, **k):
    d = {'v': 1, 'id': rid, 'date': '2026-12-%02d' % (1 + i), 'creeLe': 1767000000000 + i, 'titre': 'For time 12 min', 'format': 'for_time',
         'type': 'rounds', 'duree': 720, 'cap': 900, 'empreinte': '0a1b2c3d', 'rx': True, 'score': {'t': 600 + i}, 'note': ''}
    d.update(k); return {key: d[key] for key in ORDRE_SIG if key in d}
def jlen(d): return len(json.dumps(d, separators=(',', ':'), ensure_ascii=False))
def catalogue(wods): return json.dumps({'version': FIXTURE.get('version', 1), 'wods': wods}, ensure_ascii=False)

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
def fresh_sur(b, url, d):
    ancien = R.URL; R.URL = url
    try: return R.fresh(b, d)
    finally: R.URL = ancien

ESPION = """() => { if (window.__espion) return; window.__espion = true; window.__cles = []; const o = Storage.prototype.setItem, r = Storage.prototype.removeItem;
  Storage.prototype.setItem = function (k, v) { window.__cles.push('set:' + k); return o.call(this, k, v); };
  Storage.prototype.removeItem = function (k) { window.__cles.push('del:' + k); return r.call(this, k); }; }"""
def espion(page): page.evaluate(ESPION)
def ecrit(page): return page.evaluate("() => window.__cles || []")
def raz(page): page.evaluate("() => { window.__cles = []; }")
def brut(page): return page.evaluate("(k) => localStorage.getItem(k)", CLE)
def res(page): return json.loads(brut(page) or '[]')
def par_id(page, rid): return [r for r in res(page) if r['id'] == rid][0]
def onglet(page): page.click('.nav-btn[data-target="wod"]'); page.wait_for_timeout(250)
def vue_liste(page):
    onglet(page)
    page.click('#wod-resultats-btn' if page.is_visible('#wod-resultats-btn') else '#wod-vide-resultats-btn'); page.wait_for_timeout(250)
def fermer_liste(page):
    if page.is_visible('#wod-resultats'): page.click('#wod-resultats-fermer'); page.wait_for_timeout(120)
def par_wod(page): page.click('#wod-vue-wod'); page.wait_for_timeout(150)
def par_date(page): page.click('#wod-vue-date'); page.wait_for_timeout(150)
def groupes(page):
    return page.evaluate("""() => [...document.querySelectorAll('#wod-resultats-liste > li')].map(li => li.classList.contains('wod-groupe')
        ? { groupe: li.getAttribute('data-groupe'), texte: li.innerText, ids: [...li.querySelectorAll('.wod-res[data-resultat-id]')].map(x => x.getAttribute('data-resultat-id')) }
        : { seul: li.getAttribute('data-resultat-id') })""")
def basculer_groupe(page, k): page.click('#wod-resultats-liste button[data-groupe-btn="%s"]' % k); page.wait_for_timeout(150)
def badges(page): return sorted(page.eval_on_selector_all('#wod-resultats-liste .wod-res[data-resultat-id]', "e => e.filter(li => li.querySelector('.is-meilleur')).map(li => li.getAttribute('data-resultat-id'))"))
def enregistrer(page): page.click('#wod-f-enregistrer'); page.wait_for_timeout(300)
def erreur(page): return page.inner_text('#wod-formulaire-erreur') if page.is_visible('#wod-formulaire-erreur') else ''
def bib(page, fn, w): return page.evaluate("([f, w]) => window.OVRYK_WOD_BIBLIOTHEQUE[f](w)", [fn, w])
def poser_catalogue(page, wods): page.evaluate("([k, v]) => localStorage.setItem(k, v)", [CAT, catalogue(wods)])
def carte_resultat(page, wod_id, minutes):
    """enregistre un résultat for time depuis la carte du WOD (catalogue d'un seul WOD : la carte est toujours tirée)"""
    onglet(page)
    page.click('.wod-resultat-btn[data-wod-id="%s"]' % wod_id); page.wait_for_timeout(200)
    page.fill('#wod-f-min', str(minutes)); page.fill('#wod-f-sec', '0'); enregistrer(page)
def texte_ecran(page): return page.inner_text('#restore-body') if R.restore_open(page) else ''
def exporter(page, nom):
    R.settings(page)
    with page.expect_download() as dl:
        page.click('#dashboard-export-btn')
    p = W / nom; dl.value.save_as(str(p))
    return json.loads(p.read_text(encoding='utf-8')), p

class Fake:
    def __init__(self, page, plan):
        self.plan = plan; self.sent = []
        page.route(re.compile(r'https://[^/]*\.supabase\.co/.*'), self.handle)
    def handle(self, route, request):
        key = request.method + ' ' + request.url.replace(HOST, '')
        if key.startswith('GET /rest/v1/backups?id=eq.') and key.endswith('&select=fingerprint,sessions_count'): key = 'VERIFY'
        elif key.startswith('GET /rest/v1/backups?select=id,created_at'): key = 'LIST'
        elif key.startswith('GET /rest/v1/backups?id=eq.'): key = 'DL'
        if key == 'POST /rest/v1/backups':
            try: self.sent.append(json.loads(request.post_data))
            except Exception: self.sent.append(None)
        seq = self.plan.get(key)
        if not seq: route.fulfill(status=599, body='inattendu'); return
        st, body = seq[0]
        if body == 'echo':
            last = self.sent[-1] or {}
            body = [{'fingerprint': last.get('fingerprint'), 'sessions_count': last.get('sessions_count')}]
        route.fulfill(status=st, body=body if isinstance(body, str) else json.dumps(body), headers={'content-type': 'application/json'})
def connecter(page):
    page.evaluate("(s) => localStorage.setItem('ovryk.cloud.auth', JSON.stringify(s))",
                  {'access_token': 'acc-0', 'refresh_token': 'ref-0', 'expires_at': int(time.time()) + 3600,
                   'user': {'id': 'u-1', 'email': 'un@exemple.test'}, 'savedAt': '2026-10-14T10:00:00.000Z'})
    page.reload(); page.wait_for_timeout(300)

def plein(page, actif):
    page.evaluate("""(a) => { window.__plein = a; if (window.__pleinPose) return; window.__pleinPose = true; const o = Storage.prototype.setItem;
        Storage.prototype.setItem = function (k, v) { if (window.__plein && k === 'ovryk.wodResults') { const e = new Error('plein'); e.name = 'QuotaExceededError'; throw e; } return o.call(this, k, v); }; }""", actif)

def jeu_badges(page, wods, n_wods):
    """résultats sans sig, plusieurs par WOD (niveaux mêlés, égalités), empreintes calculées par la bibliothèque"""
    out = []; i = 0
    choisis = wods[::max(1, len(wods) // n_wods)][:n_wods]
    for j, w in enumerate(choisis):
        e = bib(page, 'empreinte', w); f = w['format']
        for k in range(1 + (j % 4)):
            i += 1
            if f == 'for_time': sc = {'t': 600 - (k * 7 + j) % 50} if k % 3 else {'cap': True, 'reps': 30 + k}
            elif f == 'amrap': sc = {'rounds': 5 + (k + j) % 3, 'reps': (k * 5) % 9}
            else: sc = {'fini': k % 2 == 0, 'reps': None if k == 1 else 40 + k}
            out.append(rec('rb%05d' % i, i % 27, format=f, type=w['type'] if re.match(r'^[a-z_]{1,20}$', w['type']) else 'autre', empreinte=e, rx=(k + j) % 3 != 0,
                           cap=900 if f == 'for_time' else None, score=sc, creeLe=1767000000000 + i))
    out.append(rec('rinco001', 3, empreinte='ffff0001')); out.append(rec('rinco002', 4, empreinte='ffff0001', score={'t': 500}))
    return out

TMP = Path(tempfile.mkdtemp(prefix='ovryk-l3-'))
serveurs = []
with sync_playwright() as p:
    b = p.chromium.launch()
    try:
        # ---------------- U : copie de index.html avec accès aux fonctions internes (file://) ----------------
        html = SRC.read_text(encoding='utf-8')
        marker = "\n  runMuscuPurgeIfNeeded();\n"
        assert html.count(marker) == 1
        html = html.replace(marker, "\n  window.__t = { norm: normaliserWodResultat, cles: clesGroupesWod, ids: idsMeilleursWod };\n  runMuscuPurgeIfNeeded();\n")
        (TMP / 'u').mkdir(); (TMP / 'u' / 'index.html').write_text(html, encoding='utf-8')
        for d in ('assets', 'data'):
            if (SRC.parent / d).exists(): shutil.copytree(SRC.parent / d, TMP / 'u' / d)
        ctx = b.new_context(viewport={'width': 390, 'height': 844}); pg = ctx.new_page(); u_err = []
        pg.on('pageerror', lambda e: u_err.append(str(e)))
        pg.goto((TMP / 'u' / 'index.html').as_uri()); pg.wait_for_timeout(500)
        norm = lambda r: pg.evaluate("(r) => window.__t.norm(r)", r)
        # U1 plafond : note de guillemets (comptés double) pour atteindre la longueur visée
        def a_longueur(cible, sig):
            base = rec('rlong001', 1, sig=sig, titre='"' * 80) if sig else rec('rlong001', 1, titre='"' * 80)
            for q in range(0, 201):
                for extra in range(0, 201 - q):
                    r = dict(base); r['note'] = 'n' + '"' * q + 'n' * extra if q + extra + 1 <= 200 else None
                    if r['note'] is None: break
                    if jlen(r) == cible: return r
                    if jlen(r) > cible: break
            return None
        r700 = a_longueur(700, None); r700s = dict(r700, sig='a1b2c3d4') if r700 else None
        r700s = {k: r700s[k] for k in ORDRE_SIG if k in r700s} if r700s else None
        s700 = a_longueur(700, 'a1b2c3d4'); s701 = a_longueur(701, 'a1b2c3d4')
        check(r700 and jlen(r700) == 700 and norm(r700) is not None, 'U1 R1 : 700 caractères sans sig acceptés')
        check(r700s and jlen(r700s) == 717 and norm(r700s) is None, 'U1 R1 : le même avec sig (717 caractères) refusé, sans exception')
        check(s700 and jlen(s700) == 700 and norm(s700) is not None and jlen({k: v for k, v in s700.items() if k != 'sig'}) == 683,
              'U1 R1 : avec sig, 700 caractères (683 utiles) acceptés')
        check(s701 and norm(s701) is None, 'U1 R1 : avec sig, 701 caractères refusés')
        # U2 groupe d'un résultat
        A = FIXTURE['wods'][0]; Bw = FIXTURE['wods'][2]
        pg.evaluate("([k, v]) => localStorage.setItem(k, v)", [CAT, catalogue([A, Bw])]); pg.reload(); pg.wait_for_timeout(400)
        eA, sA = bib(pg, 'empreinte', A), bib(pg, 'signature', A)
        avant = pg.evaluate("() => JSON.stringify(Object.assign({}, localStorage))")
        l = [pg.evaluate("(r) => window.__t.norm(r)", r) for r in (rec('ru000001', 1, sig='a1b2c3d4'), rec('ru000002', 2, empreinte=eA), rec('ru000003', 3, empreinte='ffff0001'))]
        cles = pg.evaluate("(l) => { const c = window.__t.cles(l); return Object.assign({}, c); }", l)
        check(cles == {'ru000001': 's:a1b2c3d4', 'ru000002': 's:' + sA, 'ru000003': 'e:ffff0001'},
              'U2 groupe : sig écrit, sinon signature du WOD de même empreinte, sinon empreinte (%s)' % cles)
        check(pg.evaluate("() => JSON.stringify(Object.assign({}, localStorage))") == avant, 'U2 calcul des groupes : aucune écriture')
        # U3 M1 de l'audit : catalogue absent ou illisible, anciens sans sig et nouveau avec sig du même WOD (même empreinte) :
        #    un seul groupe, un seul badge Meilleur par niveau, comme la règle de v243 (empreinte seule) ; rien n'est écrit
        M1 = [rec('rm1old01', 1, empreinte=eA, score={'t': 700}), rec('rm1old02', 2, empreinte=eA, score={'t': 650}),
              rec('rm1new01', 3, empreinte=eA, sig=sA, score={'t': 600})]
        bruts_m1 = [json.dumps(r, separators=(',', ':'), ensure_ascii=False) for r in M1]
        for nom_cat, val in (('absent', None), ('illisible', '{"version":1,"wods":[{"x":1}]}')):
            pg.evaluate("([k, v]) => { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, v); }", [CAT, val])
            avant = pg.evaluate("() => JSON.stringify(Object.assign({}, localStorage))")
            r3 = pg.evaluate("""(l) => { const n = l.map(window.__t.norm), c = window.__t.cles(n);
                return { cles: Object.values(c), v243: Object.keys(window.__t.ids(n, null)).sort(), v244: Object.keys(window.__t.ids(n, c)).sort(),
                         apres: n.map(r => JSON.stringify(r)) }; }""", M1)
            check(r3['cles'] == ['s:' + sA] * 3 and r3['v244'] == r3['v243'] == ['rm1new01'] and r3['apres'] == bruts_m1,
                  'U3 M1 catalogue %s : un seul groupe (%s), un seul badge comme en v243 (%s / %s), aucun sig ajouté' % (nom_cat, sorted(set(r3['cles'])), r3['v244'], r3['v243']))
            check(pg.evaluate("() => JSON.stringify(Object.assign({}, localStorage))") == avant, 'U3 M1 catalogue %s : aucune écriture' % nom_cat)
        # U3 à l'écran, catalogue absent : « Par WOD » montre un seul groupe de 3 résultats, un seul badge Meilleur
        pg.evaluate("(k) => localStorage.removeItem(k)", CAT); R.jset(pg, CLE, M1); pg.reload(); pg.wait_for_timeout(400)
        avant_cle = brut(pg)
        vue_liste(pg); par_wod(pg); gs = groupes(pg)
        if len(gs) == 1 and gs[0].get('groupe'): basculer_groupe(pg, gs[0]['groupe'])
        check(len(gs) == 1 and gs[0].get('groupe') == 's:' + sA and '3 résultats' in gs[0]['texte'] and badges(pg) == ['rm1new01'] and brut(pg) == avant_cle,
              'U3 M1 écran sans catalogue : un seul groupe de 3 résultats, un seul badge Meilleur, clé inchangée (%s, %s)' % ([g.get('groupe') or g.get('seul') for g in gs], badges(pg)))
        fermer_liste(pg)
        # U4 cache du catalogue : un réimport (même page, sans rechargement) est relu ; un ancien résultat sans voisin avec sig
        #    suit le catalogue courant, jamais une table périmée
        seul = [pg.evaluate("(r) => window.__t.norm(r)", rec('ru000002', 2, empreinte=eA))]
        cle_seul = lambda: pg.evaluate("(l) => window.__t.cles(l)['ru000002']", seul)
        poser_catalogue(pg, [A, Bw]); k1 = cle_seul()
        poser_catalogue(pg, [dict(A, id='w0999'), Bw]); k2 = cle_seul()
        poser_catalogue(pg, [A, Bw]); k3 = cle_seul()
        check(k1 == 's:' + sA and k2 == 'e:' + eA and k3 == 's:' + sA,
              'U4 cache : catalogue d’origine, puis réimport renuméroté, puis retour, relus sans rechargement (%s, %s, %s)' % (k1, k2, k3))
        check(not u_err, 'U aucune erreur JavaScript (%s)' % u_err[:1])
        ctx.close()

        # ---------------- G1 à G7 : app servie ----------------
        ctx, page, errors = R.fresh(b, R.dataset('a', 2))
        page.set_default_timeout(8000)
        A = FIXTURE['wods'][0]
        poser_catalogue(page, [A]); page.reload(); page.wait_for_timeout(400)
        eA, sA = bib(page, 'empreinte', A), bib(page, 'signature', A)
        ANCIENS = [rec('rold0001', 1, empreinte=eA, score={'t': 700}), rec('rold0002', 2, empreinte=eA, rx=False, score={'t': 800}),
                   rec('rinco001', 3, empreinte='ffff0001', score={'t': 650}), rec('rinco002', 4, empreinte='ffff0001', score={'t': 640}),
                   rec('rseul001', 5, empreinte='eeee0001', format='amrap', type='amrap', cap=None, score={'rounds': 4, 'reps': 2}, titre='AMRAP 12 min')]
        R.jset(page, CLE, ANCIENS); page.reload(); page.wait_for_timeout(400)
        bruts_anciens = {r['id']: json.dumps(r, separators=(',', ':'), ensure_ascii=False) for r in ANCIENS}

        # G1 nouveau résultat avec sig ; ancien modifié sans sig ajouté
        carte_resultat(page, A['id'], 10)
        neufs = [r for r in res(page) if r['id'] not in bruts_anciens]
        check(len(neufs) == 1 and neufs[0].get('sig') == sA and list(neufs[0].keys()) == ORDRE_SIG and neufs[0]['empreinte'] == eA,
              'G1 nouveau résultat : sig = signature du WOD, ordre des clés fixe (%s)' % (neufs[0].get('sig') if neufs else None))
        NEUF = neufs[0]['id'] if neufs else None
        check(all(json.dumps(r, separators=(',', ':'), ensure_ascii=False) == bruts_anciens[r['id']] for r in res(page) if r['id'] in bruts_anciens),
              'G1 les 5 anciens résultats inchangés octet pour octet (aucun sig ajouté)')
        fermer_liste(page); vue_liste(page)
        page.click('button[data-modifier-id="rold0001"]'); page.wait_for_timeout(200); page.fill('#wod-f-note', 'modifié'); enregistrer(page)
        m = par_id(page, 'rold0001')
        check('sig' not in m and m['note'] == 'modifié' and list(m.keys()) == ORDRE, 'G1 ancien résultat modifié : aucun sig ajouté')

        # G2 R1 dans le formulaire
        fermer_liste(page)
        NOMME = dict(FIXTURE['wods'][2], id='w0777', categorie='nomme', nom='"' * 40)
        poser_catalogue(page, [NOMME]); page.reload(); page.wait_for_timeout(400)
        avant = brut(page); onglet(page)
        page.click('.wod-resultat-btn[data-wod-id="w0777"]'); page.wait_for_timeout(200)
        page.click('#wod-f-cap'); page.wait_for_timeout(100); page.fill('#wod-f-reps', '9999'); page.fill('#wod-f-note', '"' * 200)
        espion(page); raz(page); enregistrer(page)
        check('trop long' in erreur(page) and 'raccourcis la note' in erreur(page) and ecrit(page) == [] and brut(page) == avant and page.is_visible('#wod-formulaire'),
              'G2 R1 : note trop longue avec sig, refus propre, rien n’est écrit, formulaire ouvert (%s)' % erreur(page)[:80])
        page.fill('#wod-f-note', '"' * 120); enregistrer(page)
        long_ok = [r for r in res(page) if r['titre'] == '"' * 40]
        check(len(long_ok) == 1 and long_ok[0].get('sig') and jlen(long_ok[0]) <= 700, 'G2 R1 : note raccourcie, résultat enregistré avec sig (%d caractères)' % (jlen(long_ok[0]) if long_ok else -1))
        LONG = long_ok[0]['id'] if long_ok else None
        fermer_liste(page)
        poser_catalogue(page, [A]); page.reload(); page.wait_for_timeout(400)

        # G3 « Par WOD »
        espion(page); raz(page)
        vue_liste(page)
        check(page.is_visible('#wod-resultats-vue') and page.get_attribute('#wod-vue-date', 'aria-pressed') == 'true', 'G3 bascule « Par date / Par WOD » visible, « Par date » par défaut')
        par_wod(page)
        gs = groupes(page)
        gA = [g for g in gs if g.get('groupe') == 's:' + sA]
        gI = [g for g in gs if g.get('groupe') == 'e:ffff0001']
        seuls = [g['seul'] for g in gs if 'seul' in g]
        check(len(gA) == 1 and '3 résultats' in gA[0]['texte'] and 'Meilleur Rx : 10:00' in gA[0]['texte'] and 'Meilleur adapté : 13:20' in gA[0]['texte'],
              'G3 un groupe pour le WOD : 2 anciens sans sig et le nouveau avec sig, 3 résultats, meilleurs Rx et adapté (%s)' % (gA[0]['texte'][:160] if gA else gs))
        check(len(gI) == 1 and '2 résultats' in gI[0]['texte'] and 'Meilleur Rx : 10:40' in gI[0]['texte'] and 'adapté' not in gI[0]['texte'],
              'G3 empreinte absente du catalogue : groupée à part, sans ligne « adapté » (%s)' % (gI[0]['texte'][:120] if gI else None))
        check(sorted(seuls) == sorted(['rseul001', LONG]), 'G3 résultats seuls montrés tels quels (%s)' % seuls)
        check(gA and gA[0]['ids'] == [] and page.eval_on_selector_all('#wod-resultats-liste .wod-groupe-liste', 'e => e.every(x => x.hidden)'),
              'G3 groupes fermés par défaut')
        ordre = [g.get('groupe') or g.get('seul') for g in gs]
        check(ordre[0] in (LONG, 's:' + sA), 'G3 groupes du plus récent au plus ancien (%s)' % ordre)
        basculer_groupe(page, 's:' + sA)
        gA = [g for g in groupes(page) if g.get('groupe') == 's:' + sA][0]
        check(sorted(gA['ids']) == sorted([NEUF, 'rold0001', 'rold0002']) and page.get_attribute('button[data-groupe-btn="s:%s"]' % sA, 'aria-expanded') == 'true',
              'G3 groupe ouvert : ses 3 résultats, aria-expanded (%s)' % gA['ids'])
        check(badges(page) == sorted([NEUF]), 'G3 badge Meilleur par groupe et niveau : le nouveau (Rx, 10:00), pas l’adapté seul (%s)' % badges(page))
        # G4 rien n'est écrit
        basculer_groupe(page, 's:' + sA); basculer_groupe(page, 'e:ffff0001'); par_date(page); par_wod(page)
        check(ecrit(page) == [], 'G4 ouvrir la liste, changer de vue, ouvrir et fermer des groupes : rien n’est écrit (%s)' % ecrit(page))

        # G5 modifier et supprimer depuis un groupe ouvert
        basculer_groupe(page, 's:' + sA)   # groupes ouverts : celui du WOD et celui de l'empreinte inconnue
        page.click('#wod-resultats-liste button[data-modifier-id="rold0002"]'); page.wait_for_timeout(200)
        page.fill('#wod-f-note', 'dans le groupe'); enregistrer(page)
        gA = [g for g in groupes(page) if g.get('groupe') == 's:' + sA]
        check(par_id(page, 'rold0002')['note'] == 'dans le groupe' and page.get_attribute('#wod-vue-wod', 'aria-pressed') == 'true'
              and gA and 'rold0002' in gA[0]['ids'] and 'dans le groupe' in gA[0]['texte'],
              'G5 modification depuis un groupe : écrite, « Par WOD » et groupe ouvert gardés')
        page.click('#wod-resultats-liste button[data-resultat-id="rinco002"]'); page.wait_for_timeout(200); page.click('#confirm-modal-confirm'); page.wait_for_timeout(300)
        gs = groupes(page)
        check('rinco002' not in [r['id'] for r in res(page)] and 'rinco001' in [g.get('seul') for g in gs] and page.get_attribute('#wod-vue-wod', 'aria-pressed') == 'true',
              'G5 suppression depuis un groupe : le groupe de 2 devient un résultat seul, la vue reste')
        fermer_liste(page); raz(page)
        check(ecrit(page) == [], 'G4 fermer le panneau : rien n’est écrit')

        # G6 réimport qui renumérote
        A2 = dict(A, id='w0042'); Bw = dict(FIXTURE['wods'][2], id='w0001')
        poser_catalogue(page, [A2]); page.reload(); page.wait_for_timeout(400)
        carte_resultat(page, 'w0042', 9)
        nouveau2 = [r for r in res(page) if r.get('sig') == sA and r['id'] != NEUF]
        check(len(nouveau2) == 1 and nouveau2[0]['empreinte'] != eA, 'G6 après renumérotation : nouveau résultat, même sig, empreinte différente')
        N2 = nouveau2[0]['id'] if nouveau2 else None
        poser_catalogue(page, [A2, Bw]); page.reload(); page.wait_for_timeout(400)
        espion(page); raz(page)
        vue_liste(page); par_wod(page)
        gs = groupes(page)
        gS = [g for g in gs if g.get('groupe') == 's:' + sA]
        gE = [g for g in gs if g.get('groupe') == 'e:' + eA]
        gI = [g for g in gs if g.get('seul') == 'rinco001']   # rinco002 supprimé en G5 : rinco001 reste seul, sur son empreinte
        # M1 de l'audit : les 2 anciens sans sig ont l'empreinte du résultat avec sig enregistré avant le réimport (même WOD) :
        # ils rejoignent son groupe, comme en v243 ; les 2 résultats avec sig restent groupés malgré la renumérotation
        check(gS and '4 résultats' in gS[0]['texte'] and 'Meilleur Rx : 9:00' in gS[0]['texte'] and 'Meilleur adapté : 13:20' in gS[0]['texte'] and not gE,
              'G6 les deux résultats avec sig restent groupés malgré la renumérotation, avec les anciens de même empreinte (M1) (%s)' % (gS[0]['texte'][:100] if gS else gs))
        check(len(gI) == 1 and 'rinco001' not in json.dumps(gS),
              'G6 les anciens sans sig ni voisin avec sig retombent sur leur empreinte : groupe à part, jamais mélangés à tort (%s)' % [g.get('groupe') or g.get('seul') for g in gs])
        par_date(page)
        check(N2 in badges(page) and NEUF not in badges(page), 'G6 badge Meilleur par signature : 9:00 bat 10:00 (%s)' % badges(page))
        check(ecrit(page) == [], 'G6 réimport puis lecture : rien n’est écrit (%s)' % ecrit(page))

        # G7 390 et 375 px
        par_wod(page); basculer_groupe(page, 's:' + sA)   # M1 : plus de groupe e:eA (les anciens ont rejoint le groupe signé)
        for w, h in ((390, 844), (375, 667)):
            page.set_viewport_size({'width': w, 'height': h}); page.wait_for_timeout(200)
            mes = page.evaluate("""() => {
                const r = (e) => e.getBoundingClientRect();
                const vue = [...document.querySelectorAll('#wod-resultats-vue button')].map(x => r(x).height);
                const gb = [...document.querySelectorAll('#wod-resultats-liste .wod-groupe-btn')].map(x => ({ h: r(x).height, dedans: r(x).right <= r(x.closest('li')).right + 0.5 }));
                const cartes = [...document.querySelectorAll('#wod-resultats-liste .wod-res[data-resultat-id]')].map(li => {
                    const l = r(li), a = r(li.querySelector('button[data-modifier-id]')), s = r(li.querySelector('button[data-resultat-id]'));
                    return a.left >= l.left - 0.5 && s.right <= l.right + 0.5 && Math.abs(a.top - s.top) < 1 && Math.min(a.height, s.height) >= 44; });
                return { vue, gb, cartes, deb: document.documentElement.scrollWidth <= window.innerWidth + 1,
                         panneau: document.getElementById('wod-resultats').scrollWidth <= document.getElementById('wod-resultats').clientWidth + 1 }; }""")
            check(len(mes['vue']) == 2 and min(mes['vue']) >= 44 and mes['gb'] and all(x['h'] >= 44 and x['dedans'] for x in mes['gb'])
                  and len(mes['cartes']) >= 4 and all(mes['cartes']) and mes['deb'] and mes['panneau'],
                  'G7 %d px : bascule, bouton du groupe, Modifier et Supprimer d’au moins 44 px, aucun débordement (%s)' % (w, {k: mes[k] for k in ('vue', 'gb', 'deb', 'panneau')}))
        page.set_viewport_size({'width': 390, 'height': 844})
        check(not errors, 'G aucune erreur JavaScript (%s)' % errors[:2])
        ctx.close()

        # ---------------- G8 : mêmes badges qu'en v243 ----------------
        d243 = TMP / 'v243'; site_du_tag('v243-stable', d243)
        srv, url243 = servir(d243); serveurs.append(srv)
        jeux = [('catalogue fictif', FIXTURE['wods'], 15)]
        if PRIVE:
            try: jeux.append(('catalogue privé', json.loads(Path(PRIVE).read_text(encoding='utf-8'))['wods'], 60))
            except Exception: check(False, 'G8 catalogue privé illisible')
        for nom, wods, nw in jeux:
            vus = {}
            for version, url in (('v243', url243), ('v244', R.URL)):
                c2, p2, e2 = fresh_sur(b, url, R.dataset('a', 1))
                p2.evaluate("([k, v]) => localStorage.setItem(k, v)", [CAT, catalogue(wods)]); p2.reload(); p2.wait_for_timeout(500)
                jeu = jeu_badges(p2, wods, nw)
                R.jset(p2, CLE, jeu); p2.reload(); p2.wait_for_timeout(400)
                vue_liste(p2)
                vus[version] = (badges(p2), len(jeu), e2)
                c2.close()
            b3, b4 = vus['v243'][0], vus['v244'][0]
            check(b3 == b4 and len(b3) >= 3 and not vus['v243'][2] and not vus['v244'][2],
                  'G8 %s inchangé : mêmes badges Meilleur qu’en v243-stable (%d badges sur %d résultats ; écart %s)' % (nom, len(b4), vus['v244'][1], sorted(set(b3) ^ set(b4))[:4]))

        # ---------------- G9 : sauvegarde en ligne avec sig ----------------
        AVEC = [rec('rcl00001', 1, sig='a1b2c3d4'), rec('rcl00002', 2), rec('rcl00003', 3, sig='0f0f0f0f', rx=False)]
        tri = lambda l: sorted(l, key=lambda r: (r['date'], r['creeLe']), reverse=True)
        ctx, page, errors = R.fresh(b, R.dataset('a', 2))
        R.jset(page, CLE, AVEC); connecter(page)
        fk = Fake(page, {'POST /rest/v1/backups': [(201, '')], 'VERIFY': [(200, 'echo')]})
        R.settings(page); page.click('#cloud-upload-btn'); page.wait_for_timeout(1200)
        envoi = fk.sent[-1] if fk.sent else None
        charge = json.loads(envoi['payload']) if envoi and isinstance(envoi.get('payload'), str) else (envoi or {}).get('payload')
        check(charge and charge['data'].get('wodResults') == tri(AVEC) and envoi['fingerprint'] == R.fnv(R.js_stringify(charge['data'])),
              'G9 R2 envoi en ligne : résultats avec sig inclus tels quels, empreinte comprise')
        ctx.close()
        ctx, page, errors = R.fresh(b, R.dataset('b', 1))
        R.jset(page, CLE, [rec('rautre01', 9)]); connecter(page)
        env = R.envelope(dict(json.loads(json.dumps(R.dataset('a', 2))), wodResults=tri(AVEC)))
        ligne = {'id': '11111111-1111-4111-8111-111111111111', 'created_at': '2026-10-12T09:15:00+00:00',
                 'sessions_count': env['summary']['sessionsCompleted'], 'fingerprint': env['summary']['checksum'], 'last_session': env['summary']['lastSessionAt']}
        Fake(page, {'LIST': [(200, [ligne])], 'DL': [(200, [{'payload': R.js_stringify(env), 'fingerprint': env['summary']['checksum'],
                                                             'sessions_count': env['summary']['sessionsCompleted']}])]})
        R.settings(page); page.click('#cloud-list-btn'); page.wait_for_timeout(700)
        page.locator('.cloud-backup-item').nth(0).click(); page.wait_for_timeout(900)
        ouvert = R.restore_open(page)
        if ouvert:
            page.click('#restore-confirm-btn'); page.wait_for_timeout(250)
            page.click('#confirm-modal-confirm'); page.wait_for_timeout(250)
            page.click('#confirm-modal-confirm'); page.wait_for_timeout(1500); R.wait_reload(page)
        check(ouvert and brut(page) == R.js_stringify(tri(AVEC)), 'G9 R2 restauration en ligne : résultats avec sig remis octet pour octet')
        check(not errors, 'G9 aucune erreur JavaScript (%s)' % errors[:2])
        ctx.close()

        # ---------------- G10 : ligne « modifiés » en mode annulation ----------------
        ctx, page, errors = R.fresh(b, R.dataset('a', 2))
        R.jset(page, CLE, AVEC); page.reload(); page.wait_for_timeout(300)
        _, f = exporter(page, 'l3-g10.json')
        R.import_file(page, str(f), 800)
        if R.restore_open(page):
            page.click('#restore-confirm-btn'); page.wait_for_timeout(250); page.click('#confirm-modal-confirm'); page.wait_for_timeout(1500); R.wait_reload(page)
        vue_liste(page); page.click('button[data-modifier-id="rcl00001"]'); page.wait_for_timeout(200); page.fill('#wod-f-note', 'après'); enregistrer(page); fermer_liste(page)
        R.settings(page)
        ok_btn = page.is_visible('#restore-undo-btn')
        if ok_btn: page.click('#restore-undo-btn'); page.wait_for_timeout(600)
        txt = texte_ecran(page)
        check(ok_btn and '1 résultat modifié depuis serait remplacé par sa version de la copie.' in txt,
              'G10 R2 annulation : « 1 résultat modifié depuis serait remplacé par sa version de la copie. » (%s)' % txt[-140:])
        if R.restore_open(page):
            page.click('#restore-confirm-btn'); page.wait_for_timeout(250)
            msg = page.inner_text('#confirm-modal-message') if page.is_visible('#confirm-modal-overlay') else ''
            check('1 résultat modifié depuis serait remplacé par sa version de la copie.' in msg, 'G10 R2 annulation : la même ligne dans la confirmation (%s)' % msg[:100])
            page.click('#confirm-modal-cancel'); page.wait_for_timeout(200)
        check(par_id(page, 'rcl00001')['note'] == 'après' and par_id(page, 'rcl00001')['sig'] == 'a1b2c3d4', 'G10 annulation refusée : modification et sig gardés')
        ctx.close()

        # ---------------- G11 : v242-stable efface sig, v243-stable le garde ----------------
        TROIS = [rec('rv000001', 1, sig='a1b2c3d4'), rec('rv000002', 2), rec('rv000003', 3)]
        for tag, garde in (('v242-stable', False), ('v243-stable', True)):
            dt = TMP / tag
            if not dt.exists(): site_du_tag(tag, dt)
            if tag == 'v243-stable': url = url243
            else: srv, url = servir(dt); serveurs.append(srv)
            c2, p2, e2 = fresh_sur(b, url, R.dataset('a', 1))
            R.jset(p2, CLE, TROIS); p2.reload(); p2.wait_for_timeout(400)
            vue_liste(p2)
            n_cartes = p2.eval_on_selector_all('#wod-resultats-liste .wod-res', 'e => e.length')
            avant_sig = [r for r in res(p2) if r['id'] == 'rv000001']
            p2.click('#wod-resultats-liste button[data-resultat-id="rv000003"]'); p2.wait_for_timeout(200); p2.click('#confirm-modal-confirm'); p2.wait_for_timeout(300)
            apres = res(p2); ids = [r['id'] for r in apres]
            if garde:
                check(n_cartes == 3 and ids == ['rv000002', 'rv000001'] and [r for r in apres if r['id'] == 'rv000001'] == avant_sig,
                      'G11 R2 %s (git show) : le résultat avec sig est montré et gardé octet pour octet après une suppression (%s)' % (tag, ids))
            else:
                check(n_cartes == 2 and ids == ['rv000002'], 'G11 R2 %s (git show) : résultat avec sig ignoré, puis effacé à la prochaine écriture (%s)' % (tag, ids))
            c2.close()

        # ---------------- G12 : deux modifications de suite pendant un stockage plein ----------------
        ctx, page, errors = R.fresh(b, R.dataset('a', 2))
        R.jset(page, CLE, AVEC); page.reload(); page.wait_for_timeout(300)
        avant = brut(page)
        vue_liste(page); plein(page, True)
        page.click('button[data-modifier-id="rcl00001"]'); page.wait_for_timeout(200); page.fill('#wod-f-note', 'un'); enregistrer(page)
        page.click('button[data-modifier-id="rcl00002"]'); page.wait_for_timeout(200); page.fill('#wod-f-note', 'deux'); enregistrer(page)
        pastilles = sorted(page.eval_on_selector_all('#wod-resultats-liste .wod-res[data-resultat-id]', "e => e.filter(li => li.querySelector('.is-non-enregistre')).map(li => li.getAttribute('data-resultat-id'))"))
        liste_txt = page.inner_text('#wod-resultats-liste')
        check(brut(page) == avant and 'un' in liste_txt.split() and 'deux' in liste_txt.split() and page.is_visible('#wod-resultats-alerte'),
              'G12 R2 deux modifications pendant un stockage plein : rien n’est écrit, les deux affichées, alerte')
        check(pastilles == ['rcl00001', 'rcl00002'], 'G12 R3 : pastille « Non enregistré » sur les deux résultats modifiés (%s)' % pastilles)
        plein(page, False); page.evaluate("() => document.dispatchEvent(new Event('visibilitychange'))"); page.wait_for_timeout(500)
        check(par_id(page, 'rcl00001')['note'] == 'un' and par_id(page, 'rcl00002')['note'] == 'deux' and par_id(page, 'rcl00001')['sig'] == 'a1b2c3d4'
              and par_id(page, 'rcl00003') == [r for r in AVEC if r['id'] == 'rcl00003'][0], 'G12 réessai réussi : les deux modifications écrites, sig et troisième résultat intacts')
        check(not page.is_visible('#wod-resultats-alerte') and page.eval_on_selector_all('#wod-resultats-liste .is-non-enregistre', 'e => e.length') == 0,
              'G12 réessai réussi : alerte et pastilles retirées')
        check(not errors, 'G12 aucune erreur JavaScript (%s)' % errors[:2])
        ctx.close()

        # ---------------- G13 : restauration d'un résultat trop long avec sig ----------------
        ctx, page, errors = R.fresh(b, R.dataset('a', 2))
        d = json.loads(json.dumps(R.dataset('b', 1))); d['wodResults'] = [s701, rec('rok00001', 2, sig='0f0f0f0f')]
        R.import_file(page, R.write_file(W, 'l3-g13.json', R.envelope(d)), 800)
        txt = texte_ecran(page)
        check('1 résultat ignoré car invalide.' in txt, 'G13 R1 restauration : résultat de 701 caractères avec sig ignoré, compté à part (%s)' % [l for l in txt.splitlines() if 'ignor' in l])
        if R.restore_open(page):
            page.click('#restore-confirm-btn'); page.wait_for_timeout(250); page.click('#confirm-modal-confirm'); page.wait_for_timeout(1500); R.wait_reload(page)
        check([r['id'] for r in res(page)] == ['rok00001'], 'G13 seul le résultat valide est écrit')
        ctx.close()
    except Exception as e:
        # une erreur inattendue devient un ECHEC suivi du total, jamais une trace
        check(False, 'test interrompu : %s : %s' % (type(e).__name__, (str(e).splitlines() or [''])[0][:140]))
    finally:
        for s in serveurs: s.kill()
        b.close()
        shutil.rmtree(TMP, ignore_errors=True)
R.done()
