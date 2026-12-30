"""Lot 20, A-2 : onglet WOD. Catalogue FICTIF seulement (dossier-lots/tests/fixtures/catalogue-wod-fictif.json,
inventé) ; données d'app fabriquées par restore_commun. Site servi sur OVRYK_URL (127.0.0.1:8765 par défaut).
Couvre : barre du bas à 5 entrées (Séance au centre, 390 et 375 px, avec et sans séance en cours), écran vide,
aucune écriture à l'ouverture, import valide (une seule écriture), 5 cartes aux formats variés, Régénérer sans
répéter tant qu'il en reste, textContent, réimport avec confirmation (annuler ne change rien), fichiers refusés,
stockage plein (ancien catalogue intact), suppression avec confirmation, clé absente de l'export et jamais
restaurée, effacée à la réinitialisation, bibliothèque absente sans erreur.
Usage : python3 test_wod_onglet.py   (serveur local lancé)"""
import json, os, re, shutil, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import restore_commun as R
from restore_commun import check

RACINE = Path(__file__).resolve().parents[2]
FIX = RACINE / 'dossier-lots' / 'tests' / 'fixtures' / 'catalogue-wod-fictif.json'
BASE = json.loads(FIX.read_text(encoding='utf-8'))
CLE = 'ovryk.wodCatalog'
N = len(BASE['wods'])
TMP = Path(tempfile.mkdtemp(prefix='ovryk-wod-onglet-'))

def fichier(nom, contenu):
    p = TMP / nom
    p.write_text(contenu if isinstance(contenu, str) else json.dumps(contenu, ensure_ascii=False), encoding='utf-8')
    return str(p)
def wod_tab(page): page.click('.nav-btn[data-target="wod"]'); page.wait_for_timeout(250)
def importer(page, chemin, attendre=400):
    page.set_input_files('#wod-import-input', chemin); page.wait_for_timeout(attendre)
def message(page): return page.inner_text('#wod-message') if page.is_visible('#wod-message') else ''
def cle(page): return page.evaluate("(k) => localStorage.getItem(k)", CLE)
def lot(page): return page.eval_on_selector_all('#wod-cartes .wod-carte', 'e => e.map(x => x.getAttribute("data-wod-id"))')
def formats_du_lot(page):
    par_id = {w['id']: w['format'] for w in json.loads(cle(page))['wods']}
    return [par_id[i] for i in lot(page)]
def nav_mesures(page):
    return page.evaluate("""() => {
      const nav = document.getElementById('bottom-nav').getBoundingClientRect();
      const b = [...document.querySelectorAll('#bottom-nav .nav-btn')].map(x => {
        const r = x.getBoundingClientRect(); const s = x.querySelector('span');
        return { cible: x.dataset.target, g: r.left, d: r.right, l: r.width, vis: getComputedStyle(x).display !== 'none',
                 coupe: s ? s.scrollWidth > s.clientWidth + 1 : false };
      });
      return { g: nav.left, d: nav.right, l: nav.width, vw: innerWidth, boutons: b, debord: document.scrollingElement.scrollWidth > innerWidth };
    }""")
def verifier_nav(page, ou):
    m = nav_mesures(page)
    b = m['boutons']
    check([x['cible'] for x in b] == ['dashboard', 'routine', 'seance', 'wod', 'progression'], ou + ' : 5 entrées dans l’ordre, WOD après Séance')
    check(all(x['vis'] and x['g'] >= m['g'] - 0.5 and x['d'] <= m['d'] + 0.5 for x in b), ou + ' : les 5 boutons tiennent dans la barre')
    check(max(x['l'] for x in b) - min(x['l'] for x in b) < 1.5, ou + ' : largeurs égales (%s)' % [round(x['l']) for x in b])
    centre = (b[2]['g'] + b[2]['d']) / 2
    check(abs(centre - (m['g'] + m['d']) / 2) < 2, ou + ' : Séance au centre de la barre (écart %.1f px)' % abs(centre - (m['g'] + m['d']) / 2))
    check(not any(x['coupe'] for x in b), ou + ' : aucun libellé coupé')
    check(m['d'] <= m['vw'] and not m['debord'], ou + ' : aucun débordement horizontal')

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, page, errors = R.fresh(b, R.dataset('a', 2))
    try:
        # ---- barre du bas : 390 et 375 px, sans puis avec séance en cours ----
        for (w, h) in ((390, 844), (375, 667)):
            page.set_viewport_size({'width': w, 'height': h}); page.wait_for_timeout(150)
            R.home(page); verifier_nav(page, '%d px, Accueil' % w)
        page.set_viewport_size({'width': 390, 'height': 844})
        page.click('.nav-btn[data-target="seance"]'); page.wait_for_timeout(250)
        page.click('#seance-start-empty-btn'); page.wait_for_timeout(400)
        for (w, h) in ((390, 844), (375, 667)):
            page.set_viewport_size({'width': w, 'height': h}); page.wait_for_timeout(200)
            page.click('.nav-btn[data-target="seance"]'); page.wait_for_timeout(200)
            verifier_nav(page, '%d px, séance en cours' % w)
            wod_tab(page); verifier_nav(page, '%d px, onglet WOD pendant une séance' % w)
        page.set_viewport_size({'width': 390, 'height': 844})

        # ---- écran vide, aucune écriture à l'ouverture ----
        avant = R.ls(page)
        R.home(page); wod_tab(page)
        check(R.ls(page) == avant, 'ouvrir l’onglet WOD n’écrit rien')
        check(page.is_visible('#wod-vide') and page.text_content('#wod-importer-btn').strip() == 'Importer mes WODs' and not page.is_visible('#wod-liste'),
              'écran vide : bouton « Importer mes WODs »')
        check(page.get_attribute('#wod-import-input', 'accept') == 'application/json,.json', 'sélecteur de fichier limité au .json')

        # ---- import valide : une seule écriture, 5 cartes aux formats variés ----
        ecritures = []
        page.expose_function('noterEcriture', lambda k: ecritures.append(k))
        page.evaluate("""() => { const o = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) {
            if (k === 'ovryk.wodCatalog') window.noterEcriture(k); return o.call(this, k, v); }; }""")
        importer(page, str(FIX))
        check(cle(page) == json.dumps(BASE, ensure_ascii=False, separators=(',', ':')), 'import valide : la clé contient le catalogue')
        check(ecritures == [CLE], 'une seule écriture de ovryk.wodCatalog (%d)' % len(ecritures))
        check(message(page) == '%d WODs importés.' % N and page.is_visible('#wod-liste'), 'message : %d WODs importés' % N)
        l1 = lot(page)
        check(len(l1) == 5 and len(set(l1)) == 5, '5 cartes, toutes différentes')
        check(page.eval_on_selector_all('#wod-points .wod-point', 'e => e.length') == 5, '5 points d’indicateur')
        check(len(set(formats_du_lot(page))) == 4, 'formats variés : les 4 formats du catalogue fictif sont dans le lot (%s)' % formats_du_lot(page))
        # titres lisibles : nom court, sinon « A et B » tiré des mouvements du WOD, jamais l'identifiant
        par_id = {w['id']: w for w in BASE['wods']}
        titres = page.eval_on_selector_all('#wod-cartes .wod-carte', 'e => e.map(c => [c.getAttribute("data-wod-id"), c.querySelector("h2").textContent])')
        def titre_ok(i, t):
            w = par_id[i]
            if w.get('nom'): return t == w['nom']
            mv = [c['mouvement'] for c in w['creneaux'] if 'mouvement' in c]
            parts = t.split(' et ')
            return not re.search(r'\bw\d{4}\b', t) and len(parts) == min(2, len(set(mv))) and all(x in mv for x in parts) and len(set(parts)) == len(parts)
        check(titres and all(titre_ok(i, t) for i, t in titres), 'titres lisibles : nom court ou deux mouvements principaux, jamais l’identifiant (%s)' % [t for _, t in titres])
        check(page.eval_on_selector_all('#wod-cartes .wod-carte', 'e => e.every(c => c.querySelector(".wod-entete"))'), 'chaque carte garde son en-tête (format, rounds) sous le titre')
        carte = page.inner_text('#wod-cartes .wod-carte')
        check('Estimation' in carte and 'Time cap' in carte, 'carte : temps marqué « estimation » et time cap')
        check(page.eval_on_selector_all('#wod-cartes .wod-carte', 'e => e.every(c => c.querySelector("h2") && c.querySelector(".wod-lignes li") && c.querySelector(".wod-etiquette"))'),
              'chaque carte : nom ou en-tête, format, lignes du WOD')
        check(page.evaluate("document.querySelector('#wod-cartes').scrollWidth > document.querySelector('#wod-cartes').clientWidth") and
              page.evaluate("getComputedStyle(document.querySelector('#wod-cartes')).scrollSnapType").startswith('x'), 'cartes à balayer horizontalement (scroll-snap)')
        check(not page.evaluate("document.scrollingElement.scrollWidth > innerWidth"), 'aucun débordement de la page à 390 px')
        page.set_viewport_size({'width': 375, 'height': 667}); page.wait_for_timeout(150)
        check(not page.evaluate("document.scrollingElement.scrollWidth > innerWidth"), 'aucun débordement de la page à 375 px')
        page.set_viewport_size({'width': 390, 'height': 844})
        # revenir sur l'onglet garde le lot (mémoire de session) et n'écrit rien
        avant = R.ls(page); R.home(page); wod_tab(page)
        check(lot(page) == l1 and R.ls(page) == avant, 'revenir sur l’onglet garde le lot et n’écrit rien')

        # ---- Régénérer sans répéter tant qu'il en reste ----
        avant = R.ls(page)
        page.click('#wod-regenerer-btn'); page.wait_for_timeout(150); l2 = lot(page)
        check(len(l2) == 5 and not set(l2) & set(l1), 'Régénérer : 5 nouvelles cartes, aucune déjà vue')
        vus = set(l1) | set(l2); precedent = l2
        while len(vus) < N:
            page.click('#wod-regenerer-btn'); page.wait_for_timeout(150); l3 = lot(page)
            reste = set(w['id'] for w in BASE['wods']) - vus
            check(len(l3) == 5 and (reste <= set(l3) if len(reste) < 5 else not set(l3) & vus) and not set(l3) & set(precedent),
                  'Régénérer : les cartes jamais vues d’abord (%d restantes), jamais le lot affiché' % len(reste))
            vus |= set(l3); precedent = l3
        page.click('#wod-regenerer-btn'); page.wait_for_timeout(150); l4 = lot(page)
        check(len(l4) == 5 and len(set(l4)) == 5 and not set(l4) & set(precedent), 'tout a été vu : nouveau tour, sans reprendre le lot affiché')
        check(R.ls(page) == avant, 'Régénérer n’écrit rien (mémoire de session seulement)')

        # ---- réimport : confirmation, Annuler ne change rien ----
        petit = {'version': 1, 'wods': [dict(BASE['wods'][1], nom='Essai &amp; Co <b>x</b>'.replace('<b>x</b>', 'x'))] + BASE['wods'][2:4]}
        avant_cle = cle(page)
        importer(page, fichier('catalogue-wod-petit.json', petit))
        check(page.is_visible('#confirm-modal-overlay') and ('Remplacer tes %d WODs par les 3 du fichier' % N) in page.inner_text('#confirm-modal-message'),
              'réimport : confirmation avant de remplacer')
        page.click('#confirm-modal-cancel'); page.wait_for_timeout(200)
        check(cle(page) == avant_cle, 'Annuler : catalogue inchangé')
        importer(page, fichier('catalogue-wod-petit.json', petit))
        page.click('#confirm-modal-confirm'); page.wait_for_timeout(300)
        check(json.loads(cle(page)) == petit and len(lot(page)) == 3, 'Confirmer : 3 WODs, 3 cartes')
        noms = page.eval_on_selector_all('#wod-cartes h2', 'e => e.map(x => x.textContent)')
        check('Essai &amp; Co x' in noms and page.evaluate("!document.querySelector('#wod-cartes b')"), 'nom affiché tel quel (textContent, rien n’est interprété)')

        # ---- fichiers refusés : rien n'est écrit ----
        avant_cle = cle(page)
        mauvais = [('JSON cassé', '{"version":1,'), ('version 2', dict(BASE, version=2)),
                   ('mouvement inconnu', {'version': 1, 'wods': [dict(BASE['wods'][0], creneaux=[{'mouvement': 'Muscle-up', 'quantite': 5, 'unite': 'reps'}])]}),
                   ('nom avec balise', {'version': 1, 'wods': [dict(BASE['wods'][1], nom='<img src=x onerror=alert(1)>')]}),
                   ('fichier trop gros', json.dumps(BASE) + ' ' * 530000)]
        for nom, contenu in mauvais:
            importer(page, fichier('catalogue-wod-mauvais.json', contenu))
            check(cle(page) == avant_cle and 'rien n’a été importé' in message(page) and not page.is_visible('#confirm-modal-overlay'),
                  'refusé sans écriture : %s (%s)' % (nom, message(page)[:60]))

        # ---- stockage plein : l'ancien catalogue reste intact ----
        page.evaluate("""() => { const o = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) {
            if (k === 'ovryk.wodCatalog') { const e = new Error('plein'); e.name = 'QuotaExceededError'; throw e; } return o.call(this, k, v); }; }""")
        importer(page, str(FIX)); page.click('#confirm-modal-confirm'); page.wait_for_timeout(300)
        check(cle(page) == avant_cle and 'intact' in message(page), 'stockage plein : ancien catalogue intact et message (%s)' % message(page)[:70])
        page.reload(); page.wait_for_timeout(400); wod_tab(page)

        # ---- clé hors export et jamais restaurée ----
        importer(page, str(FIX)); page.click('#confirm-modal-confirm'); page.wait_for_timeout(300)
        cat = cle(page)
        R.settings(page)
        with page.expect_download() as dl:
            page.click('#dashboard-export-btn')
        export_txt = Path(dl.value.path()).read_text(encoding='utf-8')
        check('wodCatalog' not in export_txt and 'Essai Alpha' not in export_txt and 'Thruster à un haltère' not in export_txt, 'export : aucune trace du catalogue WOD')
        html = (RACINE / 'index.html').read_text(encoding='utf-8')
        bloc = re.search(r'var DB_KEYS = \{(.*?)\};', html, re.S).group(1)
        check("'ovryk.wodCatalog'" not in bloc and "'ovryk.wodSettings'" in bloc, 'ovryk.wodCatalog hors DB_KEYS (sauvegarde en ligne, copies et restauration ne la voient pas)')
        autre = R.dataset('b', 3)
        chemin = R.write_file(TMP, 'sauvegarde.json', R.envelope(autre))
        R.import_file(page, chemin, 800)
        if R.restore_open(page): R.confirm_restore(page)
        R.wait_reload(page)
        check(R.data(page) != {} and cle(page) == cat, 'après une restauration : catalogue WOD ni restauré ni effacé')

        # ---- suppression avec confirmation ----
        wod_tab(page)
        page.click('#wod-supprimer-btn'); page.wait_for_timeout(200)
        check(page.is_visible('#confirm-modal-overlay') and ('Supprimer ton catalogue de %d WODs' % N) in page.inner_text('#confirm-modal-message'), 'supprimer : confirmation')
        page.click('#confirm-modal-cancel'); page.wait_for_timeout(150)
        check(cle(page) == cat, 'Annuler : catalogue gardé')
        page.click('#wod-supprimer-btn'); page.wait_for_timeout(150); page.click('#confirm-modal-confirm'); page.wait_for_timeout(250)
        check(cle(page) is None and page.is_visible('#wod-vide'), 'Supprimer : clé retirée, écran vide')

        # ---- v236 : sous-titre, pluriel de la confirmation, étiquette « Mixte » d'une carte multi-modalités ----
        un_wod = {'version': BASE.get('version', 1), 'wods': [w for w in BASE['wods'] if w['id'] == 'w0001']}
        importer(page, fichier('un-wod.json', un_wod))
        check(len(lot(page)) == 1, 'catalogue d’un seul WOD importé (%s)' % lot(page))
        check(page.eval_on_selector_all('#wod-cartes .wod-etiquette', 'e => e.map(x => x.textContent.trim())').count('Mixte') == 1,
              'carte multi-modalités : l’étiquette « Mixte » reste')
        check('Tes WODs importés, tirés dans ton catalogue.' in page.inner_text('#view-wod .view-header') and 'tirés au hasard' not in page.inner_text('#view-wod .view-header'),
              'sous-titre de l’onglet : « Tes WODs importés, tirés dans ton catalogue. »')
        page.click('#wod-supprimer-btn'); page.wait_for_timeout(200)
        msg = page.inner_text('#confirm-modal-message')
        check('Supprimer ton catalogue de 1 WOD de ce téléphone ?' in msg and '1 WODs' not in msg, 'catalogue de 1 WOD : singulier dans la confirmation (%s)' % msg)
        page.click('#confirm-modal-confirm'); page.wait_for_timeout(250)
        check(cle(page) is None, 'catalogue d’un WOD supprimé')

        # ---- retouches-3 (v240) : catalogue illisible, bouton de suppression ----
        check(not page.is_visible('#wod-supprimer-illisible-btn'), 'catalogue absent : pas de bouton « Supprimer le catalogue illisible »')
        trop_strict = {'version': 1, 'wods': [dict(BASE['wods'][0], type='horloge')]}   # for time horloge sans horloge, refusé depuis v240
        # LOT-25, L-1 (mineur M3 de retouches-3) : filtres WOD non par défaut et séance en cours présents, pour prouver
        # que la suppression du catalogue illisible ne touche ni l'un ni l'autre
        FILTRES = json.dumps({'v': 1, 'equipment': ['barre'], 'formats': ['amrap'], 'durations': ['moins10', '10a15'],
                              'modalities': ['gymnastics'], 'bodyParts': ['haut']})
        def en_cours(etat): return any(s.get('status') == 'in_progress' for s in json.loads(etat.get('ovryk.sessions') or '[]'))
        if not en_cours(R.ls(page)):
            page.click('.nav-btn[data-target="seance"]'); page.wait_for_timeout(250)
            page.click('#seance-start-empty-btn'); page.wait_for_timeout(400)
        for nom, brut in (('abîmé', '{"version":1,"wods":['), ('refusé par la validation v240', json.dumps(trop_strict))):
            page.evaluate("([k, v, f]) => { localStorage.setItem(k, v); localStorage.setItem('ovryk.wodResults', 'temoin-intouche'); localStorage.setItem('ovryk.wodSettings', f); }", [CLE, brut, FILTRES])
            page.reload(); page.wait_for_timeout(400)
            avant = R.ls(page)
            check(avant.get('ovryk.wodSettings') == FILTRES and en_cours(avant), 'catalogue %s : témoins présents (filtres WOD non par défaut, séance en cours)' % nom)
            wod_tab(page)
            check(R.ls(page) == avant, 'catalogue %s : ouvrir l’onglet n’écrit rien' % nom)
            check(page.is_visible('#wod-supprimer-illisible-btn') and page.is_visible('#wod-importer-btn') and 'illisible' in message(page),
                  'catalogue %s : bouton « Supprimer le catalogue illisible » et message (%s)' % (nom, message(page)))
            page.click('#wod-supprimer-illisible-btn'); page.wait_for_timeout(200)
            msg = page.inner_text('#confirm-modal-message') if page.is_visible('#confirm-modal-overlay') else ''
            check('Supprimer le catalogue illisible de ce téléphone ?' in msg and R.ls(page) == avant, 'catalogue %s : confirmation, rien écrit avant (%s)' % (nom, msg[:60]))
            page.click('#confirm-modal-cancel'); page.wait_for_timeout(150)
            check(R.ls(page) == avant and page.is_visible('#wod-supprimer-illisible-btn'), 'catalogue %s : Annuler ne change rien' % nom)
            page.click('#wod-supprimer-illisible-btn'); page.wait_for_timeout(150); page.click('#confirm-modal-confirm'); page.wait_for_timeout(250)
            apres = R.ls(page); attendu = {k: v for k, v in avant.items() if k != CLE}
            check(apres == attendu and CLE in avant, 'catalogue %s : Supprimer retire seulement ovryk.wodCatalog (%d clés gardées à l’identique, résultats WOD compris)' % (nom, len(attendu)))
            check(apres.get('ovryk.wodSettings') == FILTRES and apres.get('ovryk.sessions') == avant.get('ovryk.sessions'),
                  'catalogue %s : filtres WOD et séance en cours inchangés octet pour octet' % nom)
            check(not page.is_visible('#wod-supprimer-illisible-btn') and page.is_visible('#wod-vide') and 'Catalogue illisible supprimé.' in message(page),
                  'catalogue %s : bouton masqué, écran vide, « Catalogue illisible supprimé. »' % nom)
        page.evaluate("() => localStorage.removeItem('ovryk.wodResults')"); page.reload(); page.wait_for_timeout(400); wod_tab(page)
        importer(page, str(FIX))
        check(cle(page) is not None and not page.is_visible('#wod-supprimer-illisible-btn'), 'catalogue valide : pas de bouton « Supprimer le catalogue illisible »')
        page.click('#wod-supprimer-btn'); page.wait_for_timeout(150); page.click('#confirm-modal-confirm'); page.wait_for_timeout(250)
        check(cle(page) is None, 'catalogue valide supprimé par le bouton habituel')

        # ---- réinitialisation : la clé est effacée ----
        importer(page, str(FIX))
        check(cle(page) is not None, 'catalogue réimporté avant la réinitialisation')
        R.settings(page)
        page.click('#reset-app-btn'); page.wait_for_timeout(200); page.click('#confirm-modal-confirm')
        R.wait_reload(page, 1500)
        check(cle(page) is None, 'réinitialisation : ovryk.wodCatalog effacée')
        check(not errors, 'aucune erreur JavaScript (%s)' % errors[:2])
    finally:
        ctx.close()

    # ---- bibliothèque absente : l'onglet le dit, sans erreur ----
    copie = TMP / 'sans-bib'; copie.mkdir()
    shutil.copy(RACINE / 'index.html', copie / 'index.html')
    ctx2 = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
    pg = ctx2.new_page(); err2 = []; pg.on('pageerror', lambda e: err2.append(str(e)))
    pg.goto((copie / 'index.html').as_uri()); pg.evaluate("() => { localStorage.clear(); localStorage.setItem('ovryk.muscuPurge', '{}'); }")
    pg.reload(); pg.wait_for_timeout(400)
    pg.click('.nav-btn[data-target="wod"]'); pg.wait_for_timeout(200)
    check('bibliothèque WOD' in pg.inner_text('#wod-message') and not pg.is_visible('#wod-vide') and not err2, 'bibliothèque absente : message, aucune erreur JavaScript')
    pg.click('.nav-btn[data-target="dashboard"]'); pg.wait_for_timeout(200)
    check(pg.is_visible('#view-dashboard') and not err2, 'bibliothèque absente : le reste de l’app fonctionne')
    ctx2.close()
    b.close()
shutil.rmtree(TMP, ignore_errors=True)
R.done()
