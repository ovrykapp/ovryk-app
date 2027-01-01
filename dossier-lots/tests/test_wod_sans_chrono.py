"""LOT-24 (retrait du chrono), R-2 (v242) : le chrono intégré des WOD est retiré, rien d'autre ne change.
Compare le site testé (OVRYK_URL, par défaut le serveur local du dépôt) avec v240-stable, servi à part sur un port
libre depuis git show (index.html et data/, dans un dossier temporaire). Données fictives seulement.
  S1 plus rien du chrono : aucun bouton Start, aucun écran, aucun moteur chargé ni demandé au réseau, aucun Wake Lock
  S2 onglet WOD identique à v240 (cartes, estimation, time cap, en-tête, panneau des filtres), sans le bouton Start
     ni « Chrono indisponible » : WOD par WOD, puis le catalogue fictif entier avec le même tirage (Math.random fixé)
  S3 tranche de durée et résultat des filtres de durée identiques à v240
  S4 un résultat enregistré par format : empreinte, cap et durée égaux aux valeurs du code de v240-stable
  S5 résultats de v240 (empreintes de v240) relus à l'identique, badge Meilleur compris ; liste et formulaire sans écriture
  S6 ovryk.wodRun d'un ancien chrono : ni lue en écriture, ni réécrite, ni effacée au démarrage, à l'onglet WOD, au retour
     au premier plan ; effacée seulement par la réinitialisation
  S7 sw.js ne précache plus data/wod-chrono.js ; le fichier n'existe plus ; APP_VERSION égale CACHE_VERSION
  S8 aucune erreur JavaScript ni erreur de console sur le site testé
  S9 point M2 : résultat refusé par un stockage plein, le minuteur de réessai (30 s) démarre, sans erreur JavaScript ;
     le réessai réussit (mutations : majStockageResultatsWod qui lève une erreur ne doit jamais empêcher le réessai)
  S10 (LOT-25) vrai cas du point M2 : une autre clé (filtres WOD) refusée, le minuteur démarre, le réessai réussit
Usage : python3 test_wod_sans_chrono.py   (serveur local lancé ; git et node requis)"""
import json, os, re, shutil, socket, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import restore_commun as R
from restore_commun import check

RACINE = Path(__file__).resolve().parents[2]
REF_TAG = 'v240-stable'
FIX = RACINE / 'dossier-lots' / 'tests' / 'fixtures' / 'catalogue-wod-fictif.json'
BASE = json.loads(FIX.read_text(encoding='utf-8'))
PAR_ID = {w['id']: w for w in BASE['wods']}
IDS = [w['id'] for w in BASE['wods']]
CAT, CLE, RUN = 'ovryk.wodCatalog', 'ovryk.wodResults', 'ovryk.wodRun'

def git_show(f): return subprocess.run(['git', 'show', REF_TAG + ':' + f], cwd=str(RACINE), capture_output=True, check=True).stdout

# valeurs de référence calculées par le code de v240-stable (contexte Node séparé)
NODE = r"""
const vm = require('vm'), fs = require('fs');
const ctx = vm.createContext({});
vm.runInContext(fs.readFileSync(process.argv[1], 'utf8'), ctx);
vm.runInContext(fs.readFileSync(process.argv[2], 'utf8'), ctx);
const B = vm.runInContext('OVRYK_WOD_BIBLIOTHEQUE', ctx), C = vm.runInContext('OVRYK_WOD_CHRONO', ctx);
const cat = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const out = {};
cat.wods.forEach(function (w) { out[w.id] = { empreinte: C.empreinte(w), cap: w.format === 'for_time' ? C.capSecondes(w) : null,
  duree: Math.round(B.estimer(w)), tranche: B.tranche(w) }; });
console.log(JSON.stringify(out));
"""
TRAVAIL = Path(tempfile.mkdtemp(prefix='ovryk-sans-chrono-'))
SITE_REF = TRAVAIL / 'site-v240'
(SITE_REF / 'data').mkdir(parents=True)
for f in ('index.html', 'data/wod-bibliotheque.js', 'data/wod-chrono.js'): (SITE_REF / f).write_bytes(git_show(f))
REF = json.loads(subprocess.run(['node', '-e', NODE, str(SITE_REF / 'data/wod-bibliotheque.js'), str(SITE_REF / 'data/wod-chrono.js'), str(FIX)],
                                capture_output=True, text=True, check=True).stdout)

def port_libre():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p
PORT = port_libre()
SRV = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=str(SITE_REF),
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
URL_REF = 'http://127.0.0.1:%d/index.html' % PORT
for _ in range(50):
    try: urllib.request.urlopen(URL_REF, timeout=1).read(1); break
    except Exception: time.sleep(0.1)

# tirage reproductible : Math.random fixé (même graine sur les deux sites) ; espion des écritures dès le chargement
INIT = """(() => { let a = 20261230; Math.random = function () { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a);
  t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  window.__cles = []; const o = Storage.prototype.setItem, r = Storage.prototype.removeItem;
  Storage.prototype.setItem = function (k, v) { window.__cles.push('set:' + k); return o.call(this, k, v); };
  Storage.prototype.removeItem = function (k) { window.__cles.push('del:' + k); return r.call(this, k); };
  window.__wakeLock = 0; window.__inter = []; const si = window.setInterval;
  window.setInterval = function (f, d) { window.__inter.push(d); return si.apply(window, arguments); };
  try { if (navigator.wakeLock) { const q = navigator.wakeLock.request.bind(navigator.wakeLock);
    navigator.wakeLock.request = function () { window.__wakeLock++; return q.apply(null, arguments); }; } } catch (e) {} })();"""

def ouvrir(b, url):
    ctx = b.new_context(service_workers='block')
    ctx.add_init_script(INIT)
    page = ctx.new_page(); errs = []; cons = []; demandes = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    page.on('console', lambda m: cons.append(m.text) if m.type == 'error' else None)
    page.on('request', lambda q: demandes.append(q.url))
    page.goto(url); page.evaluate("() => { localStorage.clear(); localStorage.setItem('ovryk.muscuPurge', '{}'); }")
    for k, v in R.dataset('a', 2).items(): R.jset(page, 'ovryk.' + k, v)
    page.reload(); page.wait_for_timeout(300)
    return ctx, page, errs, cons, demandes

def poser(page, ids):
    page.evaluate("([k, v]) => localStorage.setItem(k, v)", [CAT, json.dumps({'version': BASE.get('version', 1), 'wods': [PAR_ID[i] for i in ids]}, ensure_ascii=False)])
    page.reload(); page.wait_for_timeout(350)
    page.click('.nav-btn[data-target="wod"]'); page.wait_for_timeout(250)

VUE = """() => { const v = document.getElementById('view-wod').cloneNode(true);
  v.querySelectorAll('.wod-start, .wod-chrono-indispo, .wod-start-refus').forEach(e => e.remove());
  v.querySelectorAll('#wod-resultats-vue').forEach(e => e.remove());   /* LOT-25, L-3 (v244) : bascule de « Mes résultats », panneau caché */
  v.querySelectorAll('.wod-carte-actions, .wod-carte > .wod-resultat-btn').forEach(e => e.remove());   /* LOT-26 (v245) : actions de la carte (Lancer) nouvelles, contrôlées par test_wod_lance.py */
  /* LOT-27, D6 (v251) : bouton du tirage renommé (« Régénérer » puis « Tirer un WOD au sort ») et déplacé en tête de la
     carte de verre, pastille « WODs » (simple libellé de l'onglet actif) : le bouton reste exigé des deux côtés (repère
     « [tirage:n] » ajouté en fin de texte, n = nombre de boutons), seuls son libellé et sa place ne sont plus comparés */
  const tirage = v.querySelectorAll('#wod-regenerer-btn').length;
  v.querySelectorAll('#wod-regenerer-btn, .v2-wod-seg-actif').forEach(e => e.remove());
  v.appendChild(document.createTextNode(' [tirage:' + tirage + ']'));
  v.querySelectorAll('#wod-catalogue').forEach(e => e.remove());   /* LOT-27, D7 (v252) : liste du bas nouvelle, contrôlée par test_wod_liste.py */
  const cartes = [...v.querySelectorAll('.wod-carte')].map(c => [c.getAttribute('data-wod-id'),
    [...c.children].map(x => x.tagName + '.' + x.className + ':' + x.textContent)]);
  return { cartes: cartes, texte: v.textContent.replace(/\\s+/g, ' ').trim() }; }"""

def vue(page): return page.evaluate(VUE)
def cle(page, k): return page.evaluate("(k) => localStorage.getItem(k)", k)
def ecritures(page): return page.evaluate("() => window.__cles")
def raz_espion(page): page.evaluate("() => { window.__cles = []; }")
def texte(page, sel): return (page.text_content(sel) or '').strip()

try:
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx_r, ref, errs_r, _, _ = ouvrir(b, URL_REF)
        ctx, page, errs, cons, demandes = ouvrir(b, R.URL)
        page.set_viewport_size({'width': 390, 'height': 844}); ref.set_viewport_size({'width': 390, 'height': 844})

        # S7 fichiers servis
        sw = (RACINE / 'sw.js').read_text(encoding='utf-8')
        html = (RACINE / 'index.html').read_text(encoding='utf-8')
        check('wod-chrono' not in sw and not (RACINE / 'data' / 'wod-chrono.js').exists(), 'S7 sw.js ne précache plus data/wod-chrono.js, le fichier est retiré')
        precache = re.findall(r"'\./([^']+)'", re.search(r'var PRECACHE_URLS = \[([\s\S]*?)\];', sw).group(1))
        check(all((RACINE / f).is_file() for f in precache), 'S7 chaque fichier précaché existe (%d fichiers)' % len(precache))
        va = re.search(r"var APP_VERSION = '([^']+)'", html).group(1); vc = re.search(r"var CACHE_VERSION = '([^']+)'", sw).group(1)
        check(va == vc, 'S7 APP_VERSION égale CACHE_VERSION (%s / %s)' % (va, vc))
        check(not re.search(r'wodRun|WOD_RUN', html.replace("localStorage.removeItem('ovryk.wodRun');", '')), 'S7 ovryk.wodRun n’apparaît plus que dans la réinitialisation')

        # S2 WOD par WOD, puis S1 sur chaque carte
        diff = []; boutons_ok = True; nb_ref_start = 0
        for wid in IDS:
            poser(page, [wid]); poser(ref, [wid])
            a, r = vue(page), vue(ref)
            if a != r: diff.append(wid)
            nb_ref_start += ref.eval_on_selector_all('#wod-cartes .wod-start, #wod-cartes .wod-chrono-indispo', 'e => e.length')
            bt = page.eval_on_selector_all('#wod-cartes .wod-carte button', 'e => e.map(x => x.textContent)')
            boutons_ok = boutons_ok and bt == ['Lancer']   # LOT-26 (v245)
        check(not diff, 'S2 onglet WOD identique à v240 pour chacun des %d WODs fictifs, sans Start (différences : %s)' % (len(IDS), diff))
        check(nb_ref_start == len(IDS), 'S2 témoin : v240 avait bien Start ou « Chrono indisponible » sur chaque carte (%d / %d)' % (nb_ref_start, len(IDS)))
        check(boutons_ok, 'S1 chaque carte n’a qu’un bouton : Lancer (LOT-26 ; Enregistrer mon résultat après le lancement)')
        poser(page, IDS); poser(ref, IDS)
        a, r = vue(page), vue(ref)
        check(a == r and len(a['cartes']) > 0, 'S2 catalogue fictif entier, même tirage : onglet identique à v240 (%d cartes)' % len(a['cartes']))
        check(page.evaluate("() => !document.querySelector('#wod-chrono, .wod-start, .wod-chrono-indispo, script[src*=\"wod-chrono\"]') && typeof window.OVRYK_WOD_CHRONO === 'undefined'"),
              'S1 aucun écran chrono, aucun bouton Start, aucun moteur chargé')
        check(not any('wod-chrono' in u for u in demandes), 'S1 data/wod-chrono.js jamais demandé au réseau')

        # S3 tranches et filtres de durée
        tr = page.evaluate("(ws) => ws.map(w => window.OVRYK_WOD_BIBLIOTHEQUE.tranche(w))", BASE['wods'])
        check(tr == [REF[w]['tranche'] for w in IDS], 'S3 tranche de durée identique à v240 pour les %d WODs' % len(IDS))
        page.click('#wod-filtres-btn'); ref.click('#wod-filtres-btn'); page.wait_for_timeout(150); ref.wait_for_timeout(150)
        f_ok = True
        for choix in page.eval_on_selector_all('#wod-filtres-groupes .wod-choix[data-champ="duree"]', 'e => e.map(x => x.getAttribute("data-valeur"))'):
            sel = '#wod-filtres-groupes .wod-choix[data-champ="duree"][data-valeur="%s"]' % choix
            for pg in (page, ref):
                if not pg.is_disabled(sel): pg.click(sel); pg.wait_for_timeout(120)
            f_ok = f_ok and vue(page) == vue(ref)
        check(f_ok, 'S3 chaque filtre de durée donne le même onglet qu’en v240')
        page.click('#wod-filtres-fermer'); page.wait_for_timeout(100)

        # S4 un résultat par format : empreinte, cap, durée = code de v240-stable
        page.evaluate("(k) => localStorage.removeItem(k)", CLE)
        faits = []
        for wid, champs in (('w0001', {'#wod-f-min': 12, '#wod-f-sec': 34}), ('w0002', {'#wod-f-min': 7, '#wod-f-sec': 0}),
                            ('w0004', {'#wod-f-rounds': 5}), ('w0008', {}), ('w0009', {}), ('w0014', {'#wod-f-min': 9, '#wod-f-sec': 5})):
            poser(page, [wid]); R.ouvrir_resultat_wod(page, wid)   # LOT-26 (v245) : lancer d'abord
            for s_, v in champs.items(): page.fill(s_, str(v))
            page.click('#wod-f-enregistrer'); page.wait_for_timeout(300)
            r0 = [r for r in json.loads(cle(page, CLE) or '[]') if r['empreinte'] == REF[wid]['empreinte']]
            faits.append((wid, PAR_ID[wid]['format'], len(r0) == 1 and r0[0]['cap'] == REF[wid]['cap'] and r0[0]['duree'] == REF[wid]['duree']))
            page.click('#wod-resultats-fermer'); page.wait_for_timeout(120)
        check(all(x[2] for x in faits) and {x[1] for x in faits} == {'for_time', 'amrap', 'emom', 'every_x'},
              'S4 résultat enregistré par format : empreinte, cap et durée égaux à v240-stable (%s)' % faits)

        # S5 résultats écrits par v240 (empreintes de v240) : relus à l'identique, badge Meilleur
        e1 = REF['w0001']['empreinte']
        def rec(i, rx, t): return {'v': 1, 'id': 'rv%04d' % i, 'date': '2026-12-%02d' % (10 + i), 'creeLe': 1767000000000 + i, 'titre': 'For time 12 min',
                                   'format': 'for_time', 'type': 'rounds', 'duree': REF['w0001']['duree'], 'cap': REF['w0001']['cap'], 'empreinte': e1, 'rx': rx, 'score': {'t': t}, 'note': ''}
        seed = [rec(1, True, 700), rec(2, True, 650), rec(3, False, 500)]
        R.jset(page, CLE, seed); brut = cle(page, CLE)
        poser(page, ['w0001']); R.lancer_wod(page, 'w0001'); raz_espion(page)   # LOT-26 : lancé avant l'espion (le lancement écrit sa clé)
        page.click('#wod-resultats-btn'); page.wait_for_timeout(200)
        meilleurs = page.eval_on_selector_all('#wod-resultats-liste .wod-res', 'e => e.filter(x => x.querySelector(".is-meilleur")).map(x => x.getAttribute("data-resultat-id"))')
        check(meilleurs == ['rv0002'] and '3 résultats' in texte(page, '#wod-resultats-compte'), 'S5 résultats de v240 relus, badge Meilleur sur le meilleur Rx (%s)' % meilleurs)
        page.click('#wod-resultats-fermer'); page.wait_for_timeout(100)
        page.click('.wod-resultat-btn'); page.wait_for_timeout(200)
        check(page.is_visible('#wod-formulaire') and page.is_visible('#wod-f-min') and page.is_visible('#wod-f-enregistrer'), 'S5 le formulaire de résultat s’ouvre (for time : minutes, Enregistrer)')
        page.click('#wod-formulaire-fermer'); page.wait_for_timeout(100)
        check(cle(page, CLE) == brut and ecritures(page) == [], 'S5 ouvrir la liste et le formulaire n’écrit rien (%s)' % ecritures(page))

        # S6 ancien chrono resté sur le téléphone
        run = json.dumps({'v': 1, 'wodId': 'w0001', 'empreinte': e1, 'debut': int(time.time() * 1000) - 5000, 'evts': []})
        page.evaluate("([k, v]) => localStorage.setItem(k, v)", [RUN, run])
        page.reload(); page.wait_for_timeout(400)
        demarrage = [x for x in ecritures(page) if RUN in x]
        page.click('.nav-btn[data-target="wod"]'); page.wait_for_timeout(250)
        page.evaluate("() => document.dispatchEvent(new Event('visibilitychange'))"); page.wait_for_timeout(250)
        page.evaluate("() => window.dispatchEvent(new Event('pageshow'))"); page.wait_for_timeout(150)
        check(cle(page, RUN) == run and not demarrage and not [x for x in ecritures(page) if RUN in x],
              'S6 ovryk.wodRun ni réécrite ni effacée au démarrage, à l’onglet WOD ni au retour au premier plan')
        check(page.evaluate("() => !document.querySelector('#wod-chrono') && window.__wakeLock === 0"), 'S6 aucun écran chrono rouvert, aucun Wake Lock demandé')
        R.settings(page); page.click('#reset-app-btn'); page.wait_for_timeout(200); page.click('#confirm-modal-confirm'); page.wait_for_timeout(1500)
        check(cle(page, RUN) is None, 'S6 la réinitialisation efface ovryk.wodRun')

        # S9 point M2 : stockage plein à l'enregistrement d'un résultat
        page.evaluate("() => { window.__inter = []; }")
        poser(page, ['w0001']); page.evaluate("(k) => localStorage.removeItem(k)", CLE)
        R.ouvrir_resultat_wod(page, 'w0001')   # LOT-26 : lancer d'abord
        page.fill('#wod-f-min', '5'); page.fill('#wod-f-sec', '1')
        page.evaluate("""() => { window.__inter = []; window.__plein = true; const o = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) {
            if (window.__plein && k === 'ovryk.wodResults') { const e = new Error('plein'); e.name = 'QuotaExceededError'; throw e; } return o.call(this, k, v); }; }""")
        n_err = len(errs)
        page.click('#wod-f-enregistrer'); page.wait_for_timeout(400)
        check(cle(page, CLE) is None and 30000 in page.evaluate("() => window.__inter") and len(errs) == n_err,
              'S9 stockage plein : rien écrit, minuteur de réessai de 30 s démarré, aucune erreur JavaScript (%s)' % (errs[n_err:n_err + 1],))
        page.evaluate("() => { window.__plein = false; document.dispatchEvent(new Event('visibilitychange')); }"); page.wait_for_timeout(400)
        ecrit = json.loads(cle(page, CLE) or '[]')
        check(len(ecrit) == 1 and ecrit[0]['score'] == {'t': 301} and len(errs) == n_err, 'S9 réessai réussi : résultat écrit, aucune erreur JavaScript')
        check(not page.is_visible('#wod-resultats-alerte'), 'S9 affichage : alerte de stockage plein retirée après le réessai')
        if page.is_visible('#wod-resultats'): page.click('#wod-resultats-fermer'); page.wait_for_timeout(100)

        # S10 (LOT-25, L-1, mineur M1 de l'audit du LOT-24) : vrai cas du point M2, une AUTRE clé que les résultats
        # (les filtres WOD) est refusée par un stockage plein : le minuteur de réessai démarre quand même
        poser(page, ['w0001'])
        page.evaluate("""() => { window.__inter = []; window.__pleinF = true; const o = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) {
            if (window.__pleinF && k === 'ovryk.wodSettings') { const e = new Error('plein'); e.name = 'QuotaExceededError'; throw e; } return o.call(this, k, v); }; }""")
        avant_f = cle(page, 'ovryk.wodSettings'); n_err = len(errs)
        page.click('#wod-filtres-btn'); page.wait_for_timeout(150)
        page.click('#wod-filtres-groupes .wod-choix[data-champ="formats"]'); page.wait_for_timeout(300)
        check(cle(page, 'ovryk.wodSettings') == avant_f and 30000 in page.evaluate("() => window.__inter") and len(errs) == n_err,
              'S10 filtres WOD refusés par un stockage plein : minuteur de réessai de 30 s démarré, aucune erreur JavaScript (%s)' % (errs[n_err:n_err + 1],))
        page.evaluate("() => { window.__pleinF = false; document.dispatchEvent(new Event('visibilitychange')); }"); page.wait_for_timeout(400)
        check(cle(page, 'ovryk.wodSettings') not in (None, avant_f) and len(errs) == n_err, 'S10 réessai réussi : filtres WOD écrits, aucune erreur JavaScript')
        if page.is_visible('#wod-filtres-fermer'): page.click('#wod-filtres-fermer'); page.wait_for_timeout(100)

        # S8
        check(not errs, 'S8 aucune erreur JavaScript (%s)' % errs[:2])
        cons = [c for c in cons if not re.match(r'OvrykDB: failed to write ovryk\.(wodResults|wodSettings) QuotaExceededError: plein', c)]   # S9, S10 : refus simulés, attendus
        check(not cons, 'S8 aucune erreur de console, hors refus simulé de S9 (%s)' % cons[:2])
        check(not errs_r, 'S8 témoin v240 sans erreur JavaScript (%s)' % errs_r[:2])
        ctx.close(); ctx_r.close(); b.close()
finally:
    SRV.kill()
    shutil.rmtree(TRAVAIL, ignore_errors=True)
R.done()
