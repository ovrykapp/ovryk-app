"""LOT-25, L-2 (v243) : modifier un résultat WOD, lecture tolérante du champ sig, ligne « modifiés » à la restauration,
texte B3. Données FABRIQUÉES (titres génériques, catalogue fictif), aucun vrai export, aucun appel réseau.
  U1 sig lu et gardé : valeur valide conservée, ordre des clés fixe, enregistrement sans sig identique octet pour octet
  U2 sig hostile (majuscules, 7 ou 9 caractères, nombre, null, vide, liste, objet) : enregistrement ignoré
  U3 résultats modifiés depuis : même identifiant, contenu différent ; jamais compté pour un absent ou un nouveau
  U4 B3 : « données abîmées : routines » (accord juste quel que soit le genre du libellé)
  M1 liste : un bouton Modifier par résultat, ouvrir la liste et le formulaire n'écrit rien
  M2 formulaire prérempli par format (for time au temps, au time cap, AMRAP, EMOM non terminé, every X), titre
     « Modifier mon résultat », Fermer revient à la liste sans rien écrire
  M3 modification : seule la clé ovryk.wodResults est écrite, une fois ; date, score, niveau et note changent ; id, creeLe,
     titre, format, type, durée, cap, empreinte et sig restent identiques
  M4 rien de changé : rien n'est écrit ; time cap remplacé par un temps ; EMOM passé à terminé
  M5 saisies refusées (date future, secondes à 60) : message, rien n'est écrit
  M6 résultat disparu entre l'ouverture et l'enregistrement : message, rien n'est écrit
  M7 stockage plein : alerte « ta modification n'est PAS enregistrée », réessai réussi, alerte retirée
  M8 390 et 375 px : Modifier et Supprimer côte à côte, 44 px de haut au moins, aucun débordement
  M9 nouveau résultat enregistré depuis une carte : sig = signature du WOD (v244, L-3 ; L-2 ne l'écrivait pas), anciens sans sig ajouté
  M10 aller-retour d'export avec sig : restauré à l'identique sur un autre appareil fabriqué ; ancienne sauvegarde sans
      sig : restaurée à l'identique, sans sig ajouté
  M11 restauration : ligne « N résultats modifiés depuis seraient remplacés », dans l'écran et dans la confirmation ;
      aucune ligne sans modification
Usage : python3 test_wod_modifier.py <dossier de travail>   (site servi sur OVRYK_URL ; OVRYK_HTML : index.html à copier
pour les contrôles U, par défaut celui du dépôt)"""
import json, os, re, shutil, sys, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import restore_commun as R
from restore_commun import check

W = R.workdir()
RACINE = Path(__file__).resolve().parents[2]
SRC = Path(os.environ.get('OVRYK_HTML') or (RACINE / 'index.html')).resolve()
FIX = RACINE / 'dossier-lots' / 'tests' / 'fixtures' / 'catalogue-wod-fictif.json'
CLE = 'ovryk.wodResults'
ORDRE = ['v', 'id', 'date', 'creeLe', 'titre', 'format', 'type', 'duree', 'cap', 'empreinte', 'rx', 'score', 'note']
ORDRE_SIG = ['v', 'id', 'date', 'creeLe', 'titre', 'format', 'type', 'duree', 'cap', 'empreinte', 'sig', 'rx', 'score', 'note']

def rec(rid, i, **k):
    d = {'v': 1, 'id': rid, 'date': '2026-12-%02d' % (1 + i), 'creeLe': 1767000000000 + i, 'titre': 'For time 12 min', 'format': 'for_time',
         'type': 'rounds', 'duree': 720, 'cap': 900, 'empreinte': '0a1b2c3d', 'rx': True, 'score': {'t': 600 + i}, 'note': ''}
    d.update(k); return d
def ordonne(d, ordre): return {k: d[k] for k in ordre if k in d}

# ---------- U : copie de index.html avec accès aux fonctions internes (file://) ----------
TMP = Path(tempfile.mkdtemp(prefix='ovryk-l2-'))
html = SRC.read_text(encoding='utf-8')
marker = "\n  runMuscuPurgeIfNeeded();\n"
assert html.count(marker) == 1
html = html.replace(marker, "\n  window.__t = { norm: normaliserWodResultat, changes: getChangedWodResultIds, raw: getRawStateError };\n  runMuscuPurgeIfNeeded();\n")
(TMP / 'index.html').write_text(html, encoding='utf-8')
for d in ('assets', 'data'):
    if (SRC.parent / d).exists(): shutil.copytree(SRC.parent / d, TMP / d)

def vue_liste(page):
    page.click('.nav-btn[data-target="wod"]'); page.wait_for_timeout(250)
    bouton = '#wod-resultats-btn' if page.is_visible('#wod-resultats-btn') else '#wod-vide-resultats-btn'
    page.click(bouton); page.wait_for_timeout(250)
ESPION = """() => { window.__cles = []; const o = Storage.prototype.setItem, r = Storage.prototype.removeItem;
  Storage.prototype.setItem = function (k, v) { window.__cles.push('set:' + k); return o.call(this, k, v); };
  Storage.prototype.removeItem = function (k) { window.__cles.push('del:' + k); return r.call(this, k); }; }"""
def espion(page): page.evaluate(ESPION)
def ecrit(page): return page.evaluate("() => window.__cles || []")
def raz(page): page.evaluate("() => { window.__cles = []; }")
def res(page): return json.loads(page.evaluate("(k) => localStorage.getItem(k)", CLE) or '[]')
def par_id(page, rid): return [r for r in res(page) if r['id'] == rid][0]
def modifier(page, rid): page.click('button[data-modifier-id="%s"]' % rid); page.wait_for_timeout(200)
def val(page, sel): return page.input_value(sel)
def presse(page, sel): return page.get_attribute(sel, 'aria-pressed') == 'true'
def enregistrer(page): page.click('#wod-f-enregistrer'); page.wait_for_timeout(300)
def erreur(page): return page.inner_text('#wod-formulaire-erreur') if page.is_visible('#wod-formulaire-erreur') else ''
def exporter(page, nom):
    R.settings(page)
    with page.expect_download() as dl:
        page.click('#dashboard-export-btn')
    p = W / nom; dl.value.save_as(str(p))
    return json.loads(p.read_text(encoding='utf-8')), p
def texte_ecran(page): return page.inner_text('#restore-body') if R.restore_open(page) else ''

S1 = rec('rsig0001', 1, sig='a1b2c3d4', note='première')
S2 = rec('rcap0002', 2, score={'cap': True, 'reps': 42}, rx=False)
S3 = rec('ramr0003', 3, format='amrap', type='amrap', cap=None, score={'rounds': 7, 'reps': 12}, titre='AMRAP 12 min')
S4 = rec('remo0004', 4, format='emom', type='stations', cap=None, score={'fini': False, 'reps': None}, titre='EMOM 10 min')
S5 = rec('revx0005', 5, format='every_x', type='intervalles', cap=None, score={'fini': True, 'reps': 30}, titre='Every X 15 min')
SEED = [S1, S2, S3, S4, S5]

with sync_playwright() as p:
    b = p.chromium.launch()
    try:
        # ---------------- U1 à U4 ----------------
        ctx = b.new_context(viewport={'width': 390, 'height': 844}); pg = ctx.new_page(); u_err = []
        pg.on('pageerror', lambda e: u_err.append(str(e)))
        pg.goto((TMP / 'index.html').as_uri()); pg.wait_for_timeout(500)
        n1 = pg.evaluate("(r) => window.__t.norm(r)", S1)
        check(n1 is not None and list(n1.keys()) == ORDRE_SIG and n1['sig'] == 'a1b2c3d4', 'U1 sig valide gardé, ordre des clés fixe (%s)' % (list(n1.keys()) if n1 else None))
        sans = rec('rsans001', 6)
        n2 = pg.evaluate("(r) => JSON.stringify(window.__t.norm(r))", sans)
        check(n2 == json.dumps(ordonne(sans, ORDRE), separators=(',', ':'), ensure_ascii=False) and '"sig"' not in n2,
              'U1 enregistrement sans sig : identique octet pour octet, aucun sig ajouté')
        hostiles = ['A1B2C3D4', 'a1b2c3d', 'a1b2c3d4e', 12345678, None, '', ['a1b2c3d4'], {'x': 1}, 'g1b2c3d4', ' a1b2c3d']
        refus = pg.evaluate("(l) => l.map(s => { const r = %s; r.sig = s; return window.__t.norm(r) === null; })" % json.dumps(rec('rhost001', 7)), hostiles)
        check(all(refus), 'U2 %d valeurs hostiles de sig : enregistrement ignoré (%s)' % (len(hostiles), [h for h, ok in zip(hostiles, refus) if not ok]))
        a = [rec('rid00001', 1), rec('rid00002', 2), rec('rid00003', 3)]
        bb = [rec('rid00001', 1), rec('rid00002', 2, note='changée'), rec('rid00004', 4)]
        ch = pg.evaluate("([a, b]) => window.__t.changes(a.map(window.__t.norm), b.map(window.__t.norm))", [a, bb])
        check(ch == ['rid00002'], 'U3 modifiés depuis : seulement le même identifiant au contenu différent, ni absent ni nouveau (%s)' % ch)
        check(pg.evaluate("(a) => window.__t.changes(a, a).length", [pg.evaluate("(r) => window.__t.norm(r)", x) for x in a]) == 0, 'U3 listes identiques : aucun modifié')
        check(pg.evaluate("() => window.__t.raw({ 'ovryk.routines': 5 })") == 'données abîmées : routines' and
              pg.evaluate("() => window.__t.raw({ 'ovryk.sessions': 5 })") == 'données abîmées : séances' and
              'sont abîmés' not in html, 'U4 B3 : « données abîmées : routines », plus aucun « sont abîmés »')
        check(not u_err, 'U aucune erreur JavaScript (%s)' % u_err[:1])
        ctx.close()

        # ---------------- M1 à M8 : app servie ----------------
        ctx, page, errors = R.fresh(b, R.dataset('a', 2))
        page.set_default_timeout(8000)   # un formulaire fermé à tort échoue vite
        R.jset(page, CLE, SEED); page.reload(); page.wait_for_timeout(400)
        brut0 = page.evaluate("(k) => localStorage.getItem(k)", CLE)
        espion(page)
        vue_liste(page)
        mods = page.eval_on_selector_all('#wod-resultats-liste button[data-modifier-id]', 'e => e.map(x => x.textContent)')
        check(mods == ['Modifier'] * 5 and page.eval_on_selector_all('#wod-resultats-liste button[data-resultat-id]', 'e => e.length') == 5,
              'M1 un bouton Modifier et un bouton Supprimer par résultat (%s)' % mods)
        check(ecrit(page) == [], 'M1 ouvrir la liste n’écrit rien (%s)' % ecrit(page))

        # M2 préremplissage par format
        modifier(page, S1['id'])
        check(page.is_visible('#wod-formulaire') and not page.is_visible('#wod-resultats') and page.inner_text('#wod-formulaire-titre') == 'Modifier mon résultat'
              and page.inner_text('#wod-formulaire-wod') == S1['titre'], 'M2 formulaire de modification ouvert à la place de la liste, titre « Modifier mon résultat »')
        check(val(page, '#wod-f-date') == S1['date'] and val(page, '#wod-f-min') == '10' and val(page, '#wod-f-sec') == '1'
              and presse(page, '#wod-f-rx') and val(page, '#wod-f-note') == 'première', 'M2 for time au temps : date, 10:01, Rx, note préremplis')
        page.click('#wod-formulaire-fermer'); page.wait_for_timeout(200)
        check(page.is_visible('#wod-resultats') and not page.is_visible('#wod-formulaire'), 'M2 Fermer revient à la liste')
        modifier(page, S2['id'])
        check(presse(page, '#wod-f-cap') and page.is_visible('#wod-f-reps-zone') and val(page, '#wod-f-reps') == '42' and presse(page, '#wod-f-adapte')
              and page.is_disabled('#wod-f-min'), 'M2 for time au time cap : Time cap atteint, 42 répétitions, Adapté')
        page.click('#wod-formulaire-fermer'); page.wait_for_timeout(150)
        modifier(page, S3['id'])
        check(val(page, '#wod-f-rounds') == '7' and val(page, '#wod-f-reps') == '12', 'M2 AMRAP : 7 rounds et 12 répétitions')
        page.click('#wod-formulaire-fermer'); page.wait_for_timeout(150)
        modifier(page, S4['id'])
        check(presse(page, '#wod-f-fini-non') and not presse(page, '#wod-f-fini-oui') and val(page, '#wod-f-reps') == '', 'M2 EMOM : Non terminé, total vide')
        page.click('#wod-formulaire-fermer'); page.wait_for_timeout(150)
        modifier(page, S5['id'])
        check(presse(page, '#wod-f-fini-oui') and val(page, '#wod-f-reps') == '30', 'M2 every X : Terminé, 30 répétitions')
        page.click('#wod-formulaire-fermer'); page.wait_for_timeout(150)
        check(ecrit(page) == [] and page.evaluate("(k) => localStorage.getItem(k)", CLE) == brut0, 'M2 ouvrir et fermer cinq formulaires n’écrit rien')

        # M3 modification
        modifier(page, S1['id'])
        page.fill('#wod-f-date', '2026-12-20'); page.fill('#wod-f-min', '9'); page.fill('#wod-f-sec', '58')
        page.click('#wod-f-adapte'); page.fill('#wod-f-note', 'plus vite')
        raz(page); enregistrer(page)
        apres = par_id(page, S1['id'])
        check(ecrit(page) == ['set:' + CLE], 'M3 une seule écriture, seulement ovryk.wodResults (%s)' % ecrit(page))
        check(apres['date'] == '2026-12-20' and apres['score'] == {'t': 598} and apres['rx'] is False and apres['note'] == 'plus vite',
              'M3 date, score, niveau et note modifiés (%s)' % {k: apres[k] for k in ('date', 'score', 'rx', 'note')})
        figes = ['id', 'creeLe', 'titre', 'format', 'type', 'duree', 'cap', 'empreinte', 'sig', 'v']
        check(all(apres.get(k) == S1[k] for k in figes) and list(apres.keys()) == ORDRE_SIG, 'M3 id, creeLe, titre, format, type, durée, cap, empreinte et sig identiques')
        autres = [r for r in res(page) if r['id'] != S1['id']]
        check(sorted(json.dumps(r, sort_keys=True) for r in autres) == sorted(json.dumps(ordonne(r, ORDRE), sort_keys=True) for r in SEED[1:]),
              'M3 les 4 autres résultats inchangés')
        check(page.is_visible('#wod-resultats') and 'plus vite' in page.inner_text('#wod-resultats-liste'), 'M3 retour à la liste, modification affichée')

        # M4 rien de changé ; time cap remplacé ; EMOM terminé
        modifier(page, S3['id']); raz(page); enregistrer(page)
        check(ecrit(page) == [] and page.is_visible('#wod-resultats'), 'M4 rien de changé : rien n’est écrit, retour à la liste')
        modifier(page, S2['id']); page.click('#wod-f-cap'); page.fill('#wod-f-min', '14'); page.fill('#wod-f-sec', '0'); enregistrer(page)
        check(par_id(page, S2['id'])['score'] == {'t': 840}, 'M4 time cap remplacé par un temps de 14:00')
        modifier(page, S4['id']); page.click('#wod-f-fini-oui'); page.fill('#wod-f-reps', '50'); enregistrer(page)
        check(par_id(page, S4['id'])['score'] == {'fini': True, 'reps': 50}, 'M4 EMOM passé à terminé, 50 répétitions')

        # M5 saisies refusées
        avant = page.evaluate("(k) => localStorage.getItem(k)", CLE)
        modifier(page, S5['id']); page.fill('#wod-f-date', '2099-01-01'); raz(page); enregistrer(page)
        check('date valide' in erreur(page) and ecrit(page) == [] and page.is_visible('#wod-formulaire'), 'M5 date future refusée, rien n’est écrit (%s)' % erreur(page))
        page.fill('#wod-f-date', S5['date']); page.click('#wod-formulaire-fermer'); page.wait_for_timeout(150)
        modifier(page, S1['id']); page.fill('#wod-f-sec', '60'); raz(page); enregistrer(page)
        check('secondes' in erreur(page) and ecrit(page) == [] and page.evaluate("(k) => localStorage.getItem(k)", CLE) == avant, 'M5 secondes à 60 refusées, rien n’est écrit')
        page.click('#wod-formulaire-fermer'); page.wait_for_timeout(150)

        # M6 résultat disparu entre l'ouverture et l'enregistrement
        modifier(page, S5['id']); page.fill('#wod-f-reps', '31')
        page.evaluate("([k, id]) => localStorage.setItem(k, JSON.stringify(JSON.parse(localStorage.getItem(k)).filter(r => r.id !== id)))", [CLE, S5['id']])
        sans5 = page.evaluate("(k) => localStorage.getItem(k)", CLE); raz(page); enregistrer(page)
        check('n’est plus sur ce téléphone' in erreur(page) and ecrit(page) == [] and page.evaluate("(k) => localStorage.getItem(k)", CLE) == sans5,
              'M6 résultat disparu : message, rien n’est écrit (%s)' % erreur(page)[:60])
        page.click('#wod-formulaire-fermer'); page.wait_for_timeout(150)

        # M7 stockage plein
        page.evaluate("""() => { window.__plein = true; const o = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) {
            if (window.__plein && k === 'ovryk.wodResults') { const e = new Error('plein'); e.name = 'QuotaExceededError'; throw e; } return o.call(this, k, v); }; }""")
        avant = page.evaluate("(k) => localStorage.getItem(k)", CLE)
        modifier(page, S1['id']); page.fill('#wod-f-note', 'stockage plein'); enregistrer(page)
        check(page.evaluate("(k) => localStorage.getItem(k)", CLE) == avant and page.is_visible('#wod-resultats-alerte')
              and 'ta modification n’est PAS enregistrée' in page.inner_text('#wod-resultats-alerte') and 'stockage plein' in page.inner_text('#wod-resultats-liste'),
              'M7 stockage plein : rien écrit, alerte « ta modification n’est PAS enregistrée », modification affichée')
        check('Stockage plein : ta modification' in (page.text_content('#wod-message') or ''), 'M7 message de l’onglet : « Stockage plein : ta modification … »')
        page.evaluate("() => { window.__plein = false; document.dispatchEvent(new Event('visibilitychange')); }"); page.wait_for_timeout(400)
        check(par_id(page, S1['id'])['note'] == 'stockage plein' and not page.is_visible('#wod-resultats-alerte'), 'M7 réessai réussi : modification écrite, alerte retirée')
        check('ta modification' not in (page.text_content('#wod-message') or ''), 'M7 réessai réussi : message de l’onglet retiré')

        # M8 390 et 375 px
        for w, h in ((390, 844), (375, 667)):
            page.set_viewport_size({'width': w, 'height': h}); page.wait_for_timeout(200)
            m = page.evaluate("""() => [...document.querySelectorAll('#wod-resultats-liste .wod-res')].map(li => {
                const l = li.getBoundingClientRect(), a = li.querySelector('button[data-modifier-id]').getBoundingClientRect(), s = li.querySelector('button[data-resultat-id]').getBoundingClientRect();
                return { dedans: a.left >= l.left - 0.5 && s.right <= l.right + 0.5, ligne: Math.abs(a.top - s.top) < 1 && a.right <= s.left, haut: Math.min(a.height, s.height) }; })""")
            deb = page.evaluate("() => document.documentElement.scrollWidth <= window.innerWidth + 1")
            check(m and all(x['dedans'] and x['ligne'] and x['haut'] >= 44 for x in m) and deb,
                  'M8 %d px : Modifier et Supprimer côte à côte, au moins 44 px, aucun débordement (%s)' % (w, m[:1]))
        page.set_viewport_size({'width': 390, 'height': 844})
        check(not errors, 'M aucune erreur JavaScript (%s)' % errors[:2])

        # M9 nouveau résultat depuis une carte : jamais de sig
        page.click('#wod-resultats-fermer'); page.wait_for_timeout(100)
        cat = json.loads(FIX.read_text(encoding='utf-8'))
        page.evaluate("(v) => localStorage.setItem('ovryk.wodCatalog', v)", json.dumps({'version': cat.get('version', 1), 'wods': [cat['wods'][0]]}, ensure_ascii=False))
        page.reload(); page.wait_for_timeout(400); page.click('.nav-btn[data-target="wod"]'); page.wait_for_timeout(250)
        ids0 = {r['id'] for r in res(page)}
        page.click('.wod-resultat-btn'); page.wait_for_timeout(200); page.fill('#wod-f-min', '11'); page.fill('#wod-f-sec', '0'); enregistrer(page)
        neufs = [r for r in res(page) if r['id'] not in ids0]
        if page.is_visible('#wod-resultats'): page.click('#wod-resultats-fermer'); page.wait_for_timeout(100)
        sig_w = page.evaluate("(w) => window.OVRYK_WOD_BIBLIOTHEQUE.signature(w)", cat['wods'][0])
        check(len(neufs) == 1 and neufs[0].get('sig') == sig_w and list(neufs[0].keys()) == ORDRE_SIG and all(r.get('sig') == x.get('sig') for r in res(page) for x in SEED if x['id'] == r['id']),
              'M9 nouveau résultat (v244, L-3) : sig égal à la signature du WOD, ordre des clés fixe ; aucun sig ajouté aux anciens (%s)' % (neufs[0].get('sig') if neufs else None))

        # M10 aller-retour d'export avec sig, puis ancienne sauvegarde sans sig
        data_exp, fichier = exporter(page, 'l2-export-sig.json')
        exportes = data_exp['data']['wodResults']
        check(any(r.get('sig') == 'a1b2c3d4' for r in exportes) and exportes == res(page), 'M10 export : sig présent, résultats exportés égaux à la clé')
        ctx2, page2, err2 = R.fresh(b, R.dataset('b', 1))
        R.import_file(page2, str(fichier), 800)
        if R.restore_open(page2):
            page2.click('#restore-confirm-btn'); page2.wait_for_timeout(250); page2.click('#confirm-modal-confirm'); page2.wait_for_timeout(1500); R.wait_reload(page2)
        check(res(page2) == exportes and not err2, 'M10 restauration sur un autre appareil fabriqué : résultats avec sig identiques octet pour octet')
        vieux = [ordonne(rec('rvieux01', 1), ORDRE), ordonne(rec('rvieux02', 2, rx=False), ORDRE)]
        d = json.loads(fichier.read_text(encoding='utf-8'))['data']; d['wodResults'] = vieux
        vf = R.write_file(W, 'l2-ancienne.json', R.envelope(d))
        R.import_file(page2, vf, 800)
        if R.restore_open(page2):
            page2.click('#restore-confirm-btn'); page2.wait_for_timeout(250)
            if page2.is_visible('#confirm-modal-overlay'): page2.click('#confirm-modal-confirm'); page2.wait_for_timeout(250)
            page2.click('#confirm-modal-confirm'); page2.wait_for_timeout(1500); R.wait_reload(page2)
        brut2 = page2.evaluate("(k) => localStorage.getItem(k)", CLE)
        check(json.loads(brut2) == sorted(vieux, key=lambda r: (r['date'], r['creeLe']), reverse=True) and '"sig"' not in brut2,
              'M10 ancienne sauvegarde sans sig : restaurée à l’identique, aucun sig ajouté')
        ctx2.close()

        # M11 ligne « modifiés depuis » à la restauration
        vue_liste(page); modifier(page, S3['id']); page.fill('#wod-f-reps', '13'); enregistrer(page)
        if page.is_visible('#wod-resultats'): page.click('#wod-resultats-fermer'); page.wait_for_timeout(100)
        R.import_file(page, str(fichier), 800)
        txt = texte_ecran(page)
        check('1 résultat modifié depuis serait remplacé par sa version de la sauvegarde.' in txt and 'leur version' not in txt,
              'M11 écran de restauration, singulier : « 1 résultat modifié depuis serait remplacé par sa version de la sauvegarde. » (%s)' % txt[-160:])
        page.click('#restore-confirm-btn'); page.wait_for_timeout(250)
        msg = page.inner_text('#confirm-modal-message') if page.is_visible('#confirm-modal-overlay') else ''
        check('1 résultat modifié depuis serait remplacé par sa version de la sauvegarde.' in msg, 'M11 confirmation des résultats : la même ligne (%s)' % msg[:120])
        page.click('#confirm-modal-cancel'); page.wait_for_timeout(200)
        page.reload(); page.wait_for_timeout(400)
        # pluriel : un second résultat modifié depuis l'export
        vue_liste(page); modifier(page, S1['id']); page.fill('#wod-f-note', 'pluriel'); enregistrer(page)
        if page.is_visible('#wod-resultats'): page.click('#wod-resultats-fermer'); page.wait_for_timeout(100)
        R.import_file(page, str(fichier), 800)
        txt = texte_ecran(page)
        check('2 résultats modifiés depuis seraient remplacés par leur version de la sauvegarde.' in txt and 'sa version' not in txt,
              'M11 écran de restauration, pluriel : « 2 résultats modifiés depuis seraient remplacés par leur version de la sauvegarde. » (%s)' % txt[-160:])
        page.click('#restore-confirm-btn'); page.wait_for_timeout(250)
        msg = page.inner_text('#confirm-modal-message') if page.is_visible('#confirm-modal-overlay') else ''
        check('2 résultats modifiés depuis seraient remplacés par leur version de la sauvegarde.' in msg, 'M11 confirmation des résultats, pluriel (%s)' % msg[:120])
        page.click('#confirm-modal-cancel'); page.wait_for_timeout(200)
        page.reload(); page.wait_for_timeout(400)
        data_eq, f_eq = exporter(page, 'l2-export-egal.json')
        R.import_file(page, str(f_eq), 800)
        check('modifié depuis' not in texte_ecran(page) and 'modifiés depuis' not in texte_ecran(page), 'M11 aucune modification depuis : aucune ligne')
        check(not errors, 'M11 aucune erreur JavaScript (%s)' % errors[:2])
        ctx.close()
    except Exception as e:
        # une erreur inattendue (formulaire fermé à tort, champ absent) devient un ECHEC suivi du total, jamais une trace
        check(False, 'test interrompu : %s : %s' % (type(e).__name__, (str(e).splitlines() or [''])[0][:120]))
    finally:
        b.close()
        shutil.rmtree(TMP, ignore_errors=True)
R.done()
