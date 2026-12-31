"""Lot design-v2 : garde-fous de la refonte visuelle, valables à chaque livraison (D0 à D10).
Données : export passé en argument (lu, jamais copié), sinon données fabriquées ; catalogue WOD FICTIF des fixtures.
  E1  aucune requête hors du site local (polices comprises), sur chaque écran, à 390 et 375 px, en clair et en sombre
  E2  aucune écriture (setItem / removeItem) à l'ouverture de chaque écran (espion posé une fois l'app chargée)
  E3  inventaire : chaque élément d'action visible de v245-stable (bouton, lien, champ) l'est encore sur le même écran
      (repéré par son id, sinon par sa classe et son texte), à 390 px en clair
  E4  aucune erreur JavaScript
  E5  aucun débordement horizontal de la page (390 et 375 px)
Captures (facultatives) : OVRYK_CAPTURES=<dossier> écrit une capture par écran, largeur et thème.
Référence : le tag OVRYK_REF_TAG (v245-stable par défaut), extrait par git archive et servi sur un port libre.
Usage : python3 test_design_v2.py <dossier de travail> [export .json]   (site servi sur OVRYK_URL)"""
import json, os, socket, subprocess, sys, tarfile, io, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import restore_commun as R
from restore_commun import check

W = R.workdir()
EXPORT = sys.argv[2] if len(sys.argv) > 2 else None
RACINE = Path(__file__).resolve().parents[2]
FIX = json.loads((RACINE / 'dossier-lots' / 'tests' / 'fixtures' / 'catalogue-wod-fictif.json').read_text(encoding='utf-8'))
REF_TAG = os.environ.get('OVRYK_REF_TAG', 'v245-stable')
CAPTURES = os.environ.get('OVRYK_CAPTURES')
SANS_REF = os.environ.get('OVRYK_SANS_REF') == '1'   # mutations : la référence ne change pas, inutile de la reparcourir

ESPION = """() => { if (window.__espion) return; window.__espion = true; window.__ecr = []; const o = Storage.prototype.setItem, r = Storage.prototype.removeItem, c = Storage.prototype.clear;
  Storage.prototype.setItem = function (k, v) { window.__ecr.push('set:' + k); return o.call(this, k, v); };
  Storage.prototype.removeItem = function (k) { window.__ecr.push('del:' + k); return r.call(this, k); };
  Storage.prototype.clear = function () { window.__ecr.push('clear'); return c.call(this); }; }"""

INVENTAIRE = """() => {
  const vis = (e) => { const r = e.getBoundingClientRect(); if (r.width < 1 || r.height < 1) return false;
    for (let x = e; x; x = x.parentElement) { const s = getComputedStyle(x); if (s.display === 'none' || s.visibility === 'hidden') return false; if (x.hidden) return false; } return true; };
  const cle = (e) => e.id ? '#' + e.id : e.tagName.toLowerCase() + '.' + [...e.classList].filter(c => !/^(is-|active$)/.test(c)).sort().join('.') + ' « ' + (e.textContent || e.value || e.getAttribute('aria-label') || '').replace(/\\s+/g, ' ').trim().slice(0, 40) + ' »';
  return [...new Set([...document.querySelectorAll('button, a[href], input:not([type=hidden]), select, textarea, [role=button], [role=tab]')].filter(vis).map(cle))].sort(); }"""

def donnees():
    if EXPORT:
        return json.load(open(EXPORT, encoding='utf-8'))['data']
    return R.dataset('d', 4)

def ouvrir(page, sel, attente=350):
    """clique sel s'il est visible ; renvoie False sinon"""
    if not page.query_selector(sel) or not page.is_visible(sel): return False
    page.click(sel); page.wait_for_timeout(attente); return True

def onglet(c):
    return lambda p: ouvrir(p, '.nav-btn[data-target="%s"]' % c)
def suite_de(*etapes):
    def f(p):
        for e in etapes:
            if not e(p): return False
        return True
    return f
clic = lambda s: (lambda p: ouvrir(p, s))

# (nom, étapes pour y arriver depuis l'accueil ; l'écriture n'est contrôlée que pendant la DERNIÈRE étape)
ECRANS = [
    ('accueil', [onglet('dashboard')]),
    ('cycles', [onglet('routine')]),
    ('seance', [onglet('seance')]),
    ('wod', [onglet('wod')]),
    ('progres', [onglet('progression')]),
    ('reglages', [onglet('dashboard'), clic('#dash-settings-btn')]),
    ('barre-et-disques', [onglet('dashboard'), clic('#dash-settings-btn'), clic('#bar-plates-open-btn')]),
    ('ajout-exercice', [onglet('dashboard'), clic('#dash-settings-btn'), clic('#exercise-add-open-btn')]),
    ('historique', [onglet('progression'), clic('#history-open-btn')]),
    ('historique-detail', [onglet('progression'), clic('#history-open-btn'), clic('#history-list .history-row, .history-row')]),
    ('cycle-detail', [onglet('routine'), clic('#cycles-detail-btn')]),
    ('charge-semaine', [onglet('routine'), clic('#programme-week-load-btn')]),
    ('nouveau-cycle', [onglet('routine'), clic('#cycle-new-btn')]),
    ('wod-filtres', [onglet('wod'), clic('#wod-filtres-btn')]),
    ('wod-resultats', [onglet('wod'), clic('#wod-resultats-btn')]),
]

def preparer(ctx_page, d):
    page = ctx_page
    page.goto(R.URL); page.evaluate("() => { localStorage.clear(); localStorage.setItem('ovryk.muscuPurge', '{}'); }")
    for k, v in d.items(): R.jset(page, 'ovryk.' + k, v)
    page.evaluate("v => localStorage.setItem('ovryk.wodCatalog', v)", json.dumps(FIX, ensure_ascii=False))
    page.reload(); page.wait_for_timeout(400); page.reload(); page.wait_for_timeout(500)

def contexte(b, url_base, largeur, theme, net):
    ctx = b.new_context(viewport={'width': largeur, 'height': 844}, device_scale_factor=2, color_scheme=theme, service_workers='block')
    def garde(route):
        u = route.request.url
        if u.startswith('http://127.0.0.1') or u.startswith('blob:') or u.startswith('data:'): route.continue_()
        else: net.append(u); route.abort()
    ctx.route('**/*', garde)
    return ctx

def tour(b, url, largeur, theme, d, inventaire=False, captures=None, prefixe=''):
    """parcourt chaque écran depuis un démarrage propre ; renvoie {écran: (atteint, écritures, inventaire, débordement)}, net, erreurs"""
    net, erreurs, res = [], [], {}
    ctx = contexte(b, url, largeur, theme, net)
    page = ctx.new_page(); page.on('pageerror', lambda e: erreurs.append(str(e)[:160]))
    old = R.URL; R.URL = url
    try:
        preparer(page, d)
        for nom, etapes in ECRANS:
            page.reload(); page.wait_for_timeout(450)
            page.evaluate(ESPION)
            ok = True
            for i, e in enumerate(etapes):
                if i == len(etapes) - 1: page.evaluate("() => { window.__ecr = []; }")
                if not e(page): ok = False; break
            page.wait_for_timeout(250)
            ecr = page.evaluate("() => window.__ecr || []") if ok else []
            inv = page.evaluate(INVENTAIRE) if (ok and inventaire) else []
            deb = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth") if ok else 0
            if ok and captures:
                page.screenshot(path=str(Path(captures) / ('%s%s-%d-%s.png' % (prefixe, nom, largeur, theme))))
            res[nom] = (ok, ecr, inv, deb)
    finally:
        R.URL = old
        ctx.close()
    return res, net, erreurs

def port_libre():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p

def site_reference():
    """extrait REF_TAG (git archive) dans le dossier de travail et le sert ; renvoie (url, serveur)"""
    dest = W / ('ref-' + REF_TAG)
    if not (dest / 'index.html').exists():
        dest.mkdir(parents=True, exist_ok=True)
        arch = subprocess.run(['git', 'archive', REF_TAG], cwd=str(RACINE), capture_output=True, check=True).stdout
        with tarfile.open(fileobj=io.BytesIO(arch)) as t:
            # archive de notre propre dépôt ; on refuse quand même tout chemin absolu, remontant ou lien (Python 3.9 sans filter=)
            sures = [m for m in t.getmembers() if (m.isfile() or m.isdir()) and not m.name.startswith('/') and '..' not in m.name.split('/')]
            t.extractall(str(dest), members=sures)
    port = port_libre()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], cwd=str(dest), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = 'http://127.0.0.1:%d/index.html' % port
    for _ in range(50):
        try: urllib.request.urlopen(url, timeout=1).read(1); break
        except Exception: time.sleep(0.1)
    return url, srv

def statique():
    """E6 : aucune ressource externe déclarée dans les fichiers servis (feuille, script, image, police, @import, url())"""
    import re
    html = urllib.request.urlopen(R.URL, timeout=5).read().decode('utf-8')
    sw = urllib.request.urlopen(R.URL.replace('index.html', 'sw.js'), timeout=5).read().decode('utf-8')
    man = urllib.request.urlopen(R.URL.replace('index.html', 'manifest.json'), timeout=5).read().decode('utf-8')
    motifs = [r'<link[^>]+href\s*=\s*["\']?(?:https?:)?//', r'<script[^>]+src\s*=\s*["\']?(?:https?:)?//', r'<img[^>]+src\s*=\s*["\']?(?:https?:)?//',
              r'url\(\s*["\']?(?:https?:)?//', r'@import', r'fonts\.googleapis|fonts\.gstatic']
    trouves = [m for m in motifs for t in (html, sw, man) if re.search(m, t, re.I)]
    check(not trouves, 'E6 aucune ressource externe déclarée dans index.html, sw.js, manifest.json%s' % ('' if not trouves else ' : ' + ', '.join(trouves)))
    rouv = re.findall(r"""['"](https?://[^'"]+)['"]""", sw)
    check(all('supabase.co' in u or 'workers.dev' in u for u in rouv), 'E6 sw.js : seules les adresses existantes de sauvegarde et de notification (jamais mises en cache)')

d = donnees()
statique()
if CAPTURES: Path(CAPTURES).mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    principal = None
    for largeur in (390, 375):
        for theme in ('light', 'dark'):
            inv = (largeur == 390 and theme == 'light')
            res, net, err = tour(b, R.URL, largeur, theme, d, inventaire=inv, captures=CAPTURES, prefixe='app-')
            if inv: principal = res
            lieu = '%d px, %s' % (largeur, 'clair' if theme == 'light' else 'sombre')
            check(not net, 'E1 %s : aucune requête externe (%d)%s' % (lieu, len(net), '' if not net else ' : ' + ', '.join(sorted(set(net))[:3])))
            atteints = [n for n, r in res.items() if r[0]]
            ecrits = {n: r[1] for n, r in res.items() if r[1]}
            check(not ecrits, 'E2 %s : aucune écriture à l’ouverture de %d écrans%s' % (lieu, len(atteints), '' if not ecrits else ' : ' + json.dumps(ecrits, ensure_ascii=False)[:300]))
            check(not err, 'E4 %s : aucune erreur JavaScript%s' % (lieu, '' if not err else ' : ' + '; '.join(err[:2])))
            deb = {n: r[3] for n, r in res.items() if r[0] and r[3] > 0}
            check(not deb, 'E5 %s : aucun débordement horizontal%s' % (lieu, '' if not deb else ' : ' + json.dumps(deb)))
    # E2 témoin : l'espion voit bien une écriture
    net = []; ctx = contexte(b, R.URL, 390, 'light', net); page = ctx.new_page(); R_old = R.URL
    preparer(page, d); page.evaluate(ESPION); page.evaluate("() => { window.__ecr = []; localStorage.setItem('ovryk.temoin', '1'); localStorage.removeItem('ovryk.temoin'); }")
    check(page.evaluate("() => window.__ecr") == ['set:ovryk.temoin', 'del:ovryk.temoin'], 'E2 témoin : l’espion voit une écriture et un effacement')
    ctx.close()
    # écrans attendus atteints (sinon le contrôle ne prouve rien)
    manquants = [n for n, r in principal.items() if not r[0]]
    obligatoires = ['accueil', 'cycles', 'seance', 'wod', 'progres', 'reglages', 'barre-et-disques', 'historique', 'wod-filtres', 'wod-resultats']
    check(not [n for n in obligatoires if n in manquants], 'écrans obligatoires atteints (%d sur %d au total ; non atteints : %s)' % (len(principal) - len(manquants), len(principal), ', '.join(manquants) or 'aucun'))
    # E3 inventaire contre la référence
    if SANS_REF:
        print('CONSTAT E3 : référence non reparcourue (OVRYK_SANS_REF=1)')
    else:
        url, srv = site_reference()
        try:
            ref, net, err = tour(b, url, 390, 'light', d, inventaire=True, captures=CAPTURES, prefixe='ref-')
        finally:
            srv.terminate()
        for nom, r in ref.items():
            if not r[0]: continue
            if not principal[nom][0]:
                check(False, 'E3 %s : écran atteint sur %s mais plus maintenant' % (nom, REF_TAG)); continue
            manque = sorted(set(r[2]) - set(principal[nom][2]))
            check(not manque, 'E3 %s : %d éléments d’action de %s toujours présents%s' % (nom, len(r[2]), REF_TAG, '' if not manque else ' ; manquent : ' + ' | '.join(manque[:6])))
    b.close()
R.done()
