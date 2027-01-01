"""Lot C, C-2 : interface des résultats de WOD (formulaire, liste « Mes résultats », suppression). Catalogue FICTIF seulement
(dossier-lots/tests/fixtures/catalogue-wod-fictif.json) ; données d'app fabriquées par restore_commun. Site servi sur
OVRYK_URL (127.0.0.1:8765 par défaut).
  U1  ouvrir l'onglet WOD, le formulaire et la liste n'écrit rien ; un bouton « Enregistrer mon résultat » par carte
  U2  formulaire de chaque format (for time, AMRAP, EMOM, every X) : score enregistré en entiers, une seule clé écrite
  U3  titre stocké : nom d'un WOD nommé, sinon libellé générique ; aucun mouvement, aucune charge, aucune quantité
  U4  validations : messages clairs, rien n'est écrit
  U5  Rx ou adapté ; note nettoyée (chevrons, tirets longs, retours à la ligne), aucun HTML interprété
  U6  liste : tri par date, meilleur résultat par empreinte et niveau
  U7  suppression avec confirmation, clé retirée au dernier résultat (LOT-25 : bouton Supprimer visé par data-resultat-id,
      Modifier est à côté)
  U8  plafond de 500 résultats : ajout refusé, rien n'est supprimé
  U9  stockage plein (enregistrement puis suppression) : alerte réellement visible dans le panneau, formulaire fermé,
      aucun doublon, résultat marqué « Non enregistré », libellé du bandeau « tes résultats WOD »
  U10 écran vide : « Mes résultats » accessible seulement s'il y a des résultats
  U11 390 et 375 px : aucun débordement (titre de 80 caractères, note de 200)
  U12 chrono intégré retiré (LOT-24, v242) : la carte n'a qu'un bouton, Enregistrer mon résultat ; aucun écran chrono
Usage : python3 test_wod_resultats.py   (serveur local lancé)"""
import json, os, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import restore_commun as R
from restore_commun import check

RACINE = Path(__file__).resolve().parents[2]
FIX = RACINE / 'dossier-lots' / 'tests' / 'fixtures' / 'catalogue-wod-fictif.json'
BASE = json.loads(FIX.read_text(encoding='utf-8'))
PAR_ID = {w['id']: w for w in BASE['wods']}
CAT, CLE = 'ovryk.wodCatalog', 'ovryk.wodResults'
FORMATS = ('For time', 'AMRAP', 'EMOM', 'Every X')

def catalogue(*ids): return {'version': BASE.get('version', 1), 'wods': [PAR_ID[i] for i in ids]}
def poser(page, ids):
    page.evaluate("([k, v]) => localStorage.setItem(k, v)", [CAT, json.dumps(catalogue(*ids), ensure_ascii=False)])
    page.reload(); page.wait_for_timeout(400)
    page.click('.nav-btn[data-target="wod"]'); page.wait_for_timeout(250)
def cle(page): return page.evaluate("(k) => localStorage.getItem(k)", CLE)
def liste(page): v = cle(page); return json.loads(v) if v else []
def texte(page, sel): return (page.text_content(sel) or '').strip()
COURANT = {'wid': None}   # carte visée par ouvrir_form : posée par carte_du_wod (un seul WOD affiché)
def ouvrir_form(page, wid=None):
    # LOT-26 (v245) : lancer d'abord. La carte est désignée par son identifiant (jamais « la première carte
    # du tirage ») ; sans identifiant : la carte du lot d'un seul WOD posée par carte_du_wod, sinon la
    # première carte (U1 seulement : n'importe quelle carte du lot, aucune autre carte n'en dépend).
    R.ouvrir_resultat_wod(page, wid or COURANT['wid'])
def remplir(page, valeurs):
    for sel, v in valeurs.items(): page.fill(sel, str(v))
def enregistrer(page):
    page.click('#wod-f-enregistrer'); page.wait_for_timeout(300)
def erreur(page): return texte(page, '#wod-formulaire-erreur') if page.is_visible('#wod-formulaire-erreur') else ''
def espion(page):
    page.evaluate("""() => { window.__cles = []; const o = Storage.prototype.setItem, r = Storage.prototype.removeItem;
      Storage.prototype.setItem = function (k, v) { window.__cles.push('set:' + k); return o.call(this, k, v); };
      Storage.prototype.removeItem = function (k) { window.__cles.push('del:' + k); return r.call(this, k); }; }""")
def ecritures(page): return page.evaluate("() => window.__cles")
def fermer_liste(page): page.click('#wod-resultats-fermer'); page.wait_for_timeout(150)
def visible_dessus(page, sel):
    """visibilité réelle : l'élément du premier plan au centre de sel est sel lui-même (ou l'un de ses enfants)"""
    return page.evaluate("""(sel) => { const el = document.querySelector(sel); if (!el) return { voit: false, dessus: null, texte: '' };
      const r = el.getBoundingClientRect();
      const ok = !el.hidden && r.width > 0 && r.height > 0 && r.top >= 0 && r.bottom <= innerHeight;
      const top = ok ? document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2) : null;
      return { voit: !!top && (top === el || el.contains(top)), dessus: top ? (top.id || (top.closest('[id]') || {}).id || top.tagName) : null, texte: el.textContent };
    }""", sel)
def mouvements_de(w): return sorted({c['mouvement'] for c in w['creneaux'] if 'mouvement' in c})

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, page, errors = R.fresh(b, R.dataset('a', 2))
    page.set_viewport_size({'width': 390, 'height': 844})
    # un WOD de chaque format : for time sans nom, AMRAP sans nom, EMOM, every X, et trois WODs nommés
    poser(page, ['w0001', 'w0002', 'w0004', 'w0008', 'w0009', 'w0012', 'w0015'])

    # U1 ouverture sans écriture
    avant = R.ls(page)
    espion(page)
    nb_cartes = page.eval_on_selector_all('#wod-cartes .wod-carte', 'e => e.length')
    check(page.eval_on_selector_all('#wod-cartes .wod-lancer-btn', 'e => e.map(x => x.textContent.trim())') == ['Lancer'] * nb_cartes and nb_cartes > 0
          and not page.query_selector('#wod-cartes .wod-resultat-btn'),
          'U1 un bouton « Lancer » sur chacune des %d cartes, « Enregistrer mon résultat » seulement après le lancement (LOT-26)' % nb_cartes)
    check(page.is_visible('#wod-resultats-btn') and texte(page, '#wod-resultats-btn') == 'Résultats', 'U1 bouton « Résultats » dans la barre de l’onglet')
    page.click('#wod-resultats-btn'); page.wait_for_timeout(200)
    check(page.is_visible('#wod-resultats') and page.is_visible('#wod-resultats-vide') and not page.is_visible('#wod-resultats-compte'), 'U1 liste vide : message explicatif')
    fermer_liste(page)
    ouvrir_form(page)
    check(page.is_visible('#wod-formulaire') and page.get_attribute('#wod-f-date', 'max') == page.evaluate('() => new Date().toLocaleDateString("sv")')
          and page.input_value('#wod-f-date') == page.get_attribute('#wod-f-date', 'max'), 'U1 formulaire : date du jour par défaut, pas de date dans le futur')
    check(page.get_attribute('#wod-f-note', 'maxlength') == '200', 'U1 note limitée à 200 caractères')
    page.click('#wod-formulaire-fermer'); page.wait_for_timeout(150)
    sans_lance = {k: v for k, v in R.ls(page).items() if k != 'ovryk.wodLance'}
    check(sans_lance == avant and ecritures(page) == ['set:ovryk.wodLance'],
          'U1 ouvrir l’onglet, la liste et le formulaire n’écrit rien ; seul « Lancer » écrit sa clé (LOT-26) (%s)' % ecritures(page))

    def format_de_la_carte(): return texte(page, '#wod-formulaire-wod')

    def carte_du_wod(wid):
        # LOT-27 : le lancement laissé par un contrôle précédent (U1 lance une carte tirée au hasard) est effacé
        # AVANT l'espion : chaque contrôle part d'une carte non lancée et voit toujours ses trois écritures
        # (lancement, résultat, lancement effacé). Sans cela, U2 échouait quand le tirage de U1 donnait w0001.
        page.evaluate("() => localStorage.removeItem('ovryk.wodLance')")
        COURANT['wid'] = wid
        poser(page, [wid]); espion(page)

    # U2 un enregistrement par format
    # for time sans nom (w0001) : temps
    carte_du_wod('w0001'); ouvrir_form(page)
    check(page.is_visible('#wod-f-min') and page.is_visible('#wod-f-sec') and page.is_visible('#wod-f-cap') and not page.is_visible('#wod-f-reps'), 'U2 for time : minutes, secondes, « Time cap atteint »')
    remplir(page, {'#wod-f-min': 12, '#wod-f-sec': 34}); enregistrer(page)
    k = liste(page)
    check(len(k) == 1 and k[0]['score'] == {'t': 754} and k[0]['format'] == 'for_time' and k[0]['rx'] is True and ecritures(page) == ['set:ovryk.wodLance', 'set:' + CLE, 'del:ovryk.wodLance'],
          'U2 for time 12:34 : score {t: 754}, Rx, une seule clé de données écrite (lancement, résultat, lancement effacé : LOT-26) (%s)' % ecritures(page))
    check(page.is_visible('#wod-resultats') and not page.is_visible('#wod-formulaire') and '12:34' in texte(page, '#wod-resultats-liste'), 'U2 après l’enregistrement : la liste s’ouvre avec le résultat (12:34)')
    fermer_liste(page)
    # for time au cap
    ouvrir_form(page)
    page.click('#wod-f-cap'); page.wait_for_timeout(100)
    check(page.is_visible('#wod-f-reps') and page.is_disabled('#wod-f-min') and page.get_attribute('#wod-f-cap', 'aria-pressed') == 'true', 'U2 time cap atteint : répétitions demandées, temps désactivé')
    remplir(page, {'#wod-f-reps': 40}); enregistrer(page)
    check(any(r['score'] == {'cap': True, 'reps': 40} for r in liste(page)) and 'Time cap, 40 répétitions' in texte(page, '#wod-resultats-liste'), 'U2 time cap : score {cap: true, reps: 40}')
    fermer_liste(page)
    # AMRAP sans nom (w0012)
    carte_du_wod('w0012'); ouvrir_form(page)
    check(page.is_visible('#wod-f-rounds') and page.is_visible('#wod-f-reps') and not page.is_visible('#wod-f-min'), 'U2 AMRAP : rounds et répétitions')
    remplir(page, {'#wod-f-rounds': 5}); enregistrer(page)
    a = liste(page)[0]
    check(a['format'] == 'amrap' and a['score'] == {'rounds': 5, 'reps': 0} and '5 rounds + 0 rép.' in texte(page, '#wod-resultats-liste'), 'U2 AMRAP : répétitions vides = 0 (%s)' % a['score'])
    fermer_liste(page)
    # EMOM (w0008) : terminé, total facultatif
    carte_du_wod('w0008'); ouvrir_form(page)
    check(page.is_visible('#wod-f-fini-oui') and page.get_attribute('#wod-f-fini-oui', 'aria-pressed') == 'true' and page.is_visible('#wod-f-reps'), 'U2 EMOM : « Terminé » par défaut, total de répétitions facultatif')
    enregistrer(page)
    e1 = liste(page)[0]
    check(e1['format'] == 'emom' and e1['score'] == {'fini': True, 'reps': None}, 'U2 EMOM terminé sans total : reps null (%s)' % e1['score'])
    fermer_liste(page)
    # every X (w0009) : non terminé avec total
    carte_du_wod('w0009'); ouvrir_form(page)
    page.click('#wod-f-fini-non'); remplir(page, {'#wod-f-reps': 120}); enregistrer(page)
    e2 = liste(page)[0]
    check(e2['format'] == 'every_x' and e2['score'] == {'fini': False, 'reps': 120} and 'Non terminé, 120 rép.' in texte(page, '#wod-resultats-liste'), 'U2 every X non terminé, 120 répétitions (%s)' % e2['score'])
    fermer_liste(page)

    # U3 titres : nommé = nom ; sans nom = libellé générique ; jamais un mouvement
    tous = []
    for wid in ['w0001', 'w0002', 'w0004', 'w0008', 'w0009', 'w0012', 'w0015']:
        carte_du_wod(wid); ouvrir_form(page)
        w = PAR_ID[wid]
        if w['format'] == 'for_time': remplir(page, {'#wod-f-min': 9, '#wod-f-sec': 5})
        elif w['format'] == 'amrap': remplir(page, {'#wod-f-rounds': 3})
        enregistrer(page)
        r = liste(page)[0]
        tous.append((wid, r))
        fermer_liste(page)
    nommes = {w: r for w, r in tous if PAR_ID[w].get('nom')}
    check(all(r['titre'] == PAR_ID[w]['nom'] for w, r in nommes.items()) and len(nommes) == 3, 'U3 WOD nommé : le titre est le nom (%s)' % [r['titre'] for r in nommes.values()])
    generiques = {w: r for w, r in tous if not PAR_ID[w].get('nom')}
    check(all(re.match(r'^(For time|AMRAP|EMOM|Every X) \d+ min$', r['titre']) for r in generiques.values()) and len(generiques) == 4,
          'U3 WOD sans nom : libellé générique « Format N min » (%s)' % [r['titre'] for r in generiques.values()])
    brut = json.dumps([r for _, r in tous], ensure_ascii=False)
    mvts = {m for w in BASE['wods'] for m in mouvements_de(w)}
    check(not any(m in brut for m in mvts), 'U3 aucun nom de mouvement dans les enregistrements (%s)' % [m for m in mvts if m in brut][:3])
    # sur la carte non nommée, le titre affiché garde « A et B » (inchangé), mais il n'est pas stocké
    poser(page, ['w0001'])
    titre_carte = texte(page, '#wod-cartes .wod-carte h2')
    check(' et ' in titre_carte and titre_carte not in brut, 'U3 la carte non nommée affiche « %s » mais ce titre n’est pas stocké' % titre_carte)
    check(all(not re.search(r'\bkg\b|\d+\s*(reps|rép)', r['titre']) for _, r in tous), 'U3 aucun titre avec charge ou quantité')

    # U4 validations
    carte_du_wod('w0001'); ouvrir_form(page)
    avant_liste = cle(page)
    cas = [('temps vide', {}, 'Indique ton temps'), ('secondes 75', {'#wod-f-min': 1, '#wod-f-sec': 75}, 'secondes doivent être'),
           ('minutes 400', {'#wod-f-min': 400}, 'minutes doivent être')]
    for nom, vals, attendu in cas:
        page.fill('#wod-f-min', ''); page.fill('#wod-f-sec', '')
        remplir(page, vals); enregistrer(page)
        check(attendu in erreur(page) and cle(page) == avant_liste and page.is_visible('#wod-formulaire'), 'U4 for time %s : message clair, rien écrit (%s)' % (nom, erreur(page)))
    page.fill('#wod-f-min', '5'); page.fill('#wod-f-sec', '0')
    for nom, val in (('date vide', ''), ('date dans le futur', page.evaluate('() => { const d = new Date(); d.setDate(d.getDate() + 3); return d.toLocaleDateString("sv"); }')),
                     ('date de demain', page.evaluate('() => { const d = new Date(); d.setDate(d.getDate() + 1); return d.toLocaleDateString("sv"); }'))):
        page.fill('#wod-f-date', val); enregistrer(page)
        check('date valide' in erreur(page) and cle(page) == avant_liste, 'U4 %s : refusée, rien écrit' % nom)
    page.fill('#wod-f-date', page.get_attribute('#wod-f-date', 'max'))
    page.click('#wod-f-cap'); page.fill('#wod-f-reps', ''); enregistrer(page)
    check('répétitions faites' in erreur(page) and cle(page) == avant_liste, 'U4 time cap sans répétitions : refusé, rien écrit')
    page.fill('#wod-f-reps', '10000'); enregistrer(page)
    check('répétitions faites' in erreur(page) and cle(page) == avant_liste, 'U4 répétitions 10000 : refusées')
    page.fill('#wod-f-reps', '1e3'); enregistrer(page)
    check(cle(page) == avant_liste, 'U4 « 1e3 » refusé (entiers décimaux seulement)')
    page.click('#wod-formulaire-fermer'); page.wait_for_timeout(100)
    carte_du_wod('w0012'); ouvrir_form(page)
    avant_liste = cle(page)
    enregistrer(page)
    check('rounds complets' in erreur(page) and cle(page) == avant_liste, 'U4 AMRAP sans rounds : refusé')
    page.fill('#wod-f-rounds', '3'); page.fill('#wod-f-reps', '-4'); enregistrer(page)
    check(cle(page) == avant_liste, 'U4 répétitions négatives : refusées')
    page.click('#wod-formulaire-fermer')

    # U5 Rx ou adapté ; note nettoyée
    carte_du_wod('w0001'); ouvrir_form(page)
    page.click('#wod-f-adapte'); page.wait_for_timeout(100)
    check(page.get_attribute('#wod-f-adapte', 'aria-pressed') == 'true' and page.get_attribute('#wod-f-rx', 'aria-pressed') == 'false', 'U5 niveau « Adapté » sélectionné')
    note_brute = 'Bon rythme \u2014 <img src=x onerror=window.__x=1> fin'
    remplir(page, {'#wod-f-min': 7, '#wod-f-sec': 3, '#wod-f-note': note_brute}); enregistrer(page)
    r5 = liste(page)[0]
    check(r5['rx'] is False and r5['note'] == 'Bon rythme - img src=x onerror=window.__x=1 fin', 'U5 adapté, note nettoyée (tiret long remplacé, chevrons retirés) : %s' % r5['note'])
    check(page.evaluate('() => window.__x === undefined') and page.eval_on_selector_all('#wod-resultats-liste img', 'e => e.length') == 0 and
          'onerror=window.__x=1' in texte(page, '#wod-resultats-liste'), 'U5 la note est du texte : aucun élément HTML créé, rien exécuté')
    fermer_liste(page)
    ouvrir_form(page)
    page.fill('#wod-f-note', 'x' * 200)
    check(texte(page, '#wod-f-note-compte') == '200 / 200', 'U5 compteur de la note : 200 / 200')
    page.click('#wod-formulaire-fermer')

    # U6 liste : tri et meilleur résultat par empreinte et niveau
    poser(page, ['w0001', 'w0003']); COURANT['wid'] = 'w0001'   # U8 et U9 : carte w0001 désignée, jamais la première du tirage
    page.evaluate("(k) => localStorage.removeItem(k)", CLE)
    e_a = json.loads(page.evaluate("(w) => JSON.stringify(window.OVRYK_WOD_BIBLIOTHEQUE.empreinte(w))", PAR_ID['w0001']))
    e_b = json.loads(page.evaluate("(w) => JSON.stringify(window.OVRYK_WOD_BIBLIOTHEQUE.empreinte(w))", PAR_ID['w0003']))
    def rec(i, e, rx, score, date, fmt='for_time'):
        return {'v': 1, 'id': 'rr%04d' % i, 'date': date, 'creeLe': 1767000000000 + i, 'titre': 'For time 12 min', 'format': fmt, 'type': 'rounds', 'duree': 720,
                'cap': 900, 'empreinte': e, 'rx': rx, 'score': score, 'note': ''}
    seed = [rec(1, e_a, True, {'t': 700}, '2026-11-01'), rec(2, e_a, True, {'t': 640}, '2026-11-10'), rec(3, e_a, True, {'t': 640}, '2026-11-20'),
            rec(4, e_a, False, {'t': 500}, '2026-11-12'), rec(5, e_a, False, {'cap': True, 'reps': 99}, '2026-11-13'),
            rec(6, e_b, True, {'cap': True, 'reps': 30}, '2026-11-05'), rec(7, e_b, True, {'cap': True, 'reps': 45}, '2026-11-06'),
            rec(8, e_b, False, {'t': 999}, '2026-11-07')]
    R.jset(page, CLE, seed)
    avant = R.ls(page)
    page.click('#wod-resultats-btn'); page.wait_for_timeout(200)
    dates = page.eval_on_selector_all('#wod-resultats-liste .wod-res', 'e => e.map(x => x.getAttribute("data-resultat-id"))')
    attendu = [r['id'] for r in sorted(seed, key=lambda r: (r['date'], r['creeLe']), reverse=True)]
    check(dates == attendu, 'U6 liste triée par date décroissante')
    meilleurs = page.eval_on_selector_all('#wod-resultats-liste .wod-res', 'e => e.filter(x => x.querySelector(".is-meilleur")).map(x => x.getAttribute("data-resultat-id"))')
    check(sorted(meilleurs) == ['rr0002', 'rr0004', 'rr0007'], 'U6 meilleur par WOD et par niveau : Rx de A (640 s, le plus ancien à égalité), adapté de A (500 s bat un time cap), Rx de B (45 rép. au cap) ; l’adapté seul de B n’a pas de badge (%s)' % meilleurs)
    check('8 résultats' in texte(page, '#wod-resultats-compte') and R.ls(page) == avant, 'U6 compteur, et ouvrir la liste n’écrit rien')
    fermer_liste(page)

    # U7 suppression avec confirmation
    espion(page)
    page.click('#wod-resultats-btn'); page.wait_for_timeout(150)
    page.click('#wod-resultats-liste .wod-res[data-resultat-id="rr0008"] button[data-resultat-id]'); page.wait_for_timeout(200)
    msg = texte(page, '#confirm-modal-message')
    check('Supprimer ce résultat' in msg and '16:39' in msg and page.is_visible('#confirm-modal-overlay'), 'U7 confirmation : titre, date et score rappelés (%s)' % msg)
    page.click('#confirm-modal-cancel'); page.wait_for_timeout(150)
    check(len(liste(page)) == 8 and ecritures(page) == [], 'U7 Annuler : rien supprimé, rien écrit')
    page.click('#wod-resultats-liste .wod-res[data-resultat-id="rr0008"] button[data-resultat-id]'); page.wait_for_timeout(150)
    page.click('#confirm-modal-confirm'); page.wait_for_timeout(250)
    check(len(liste(page)) == 7 and all(r['id'] != 'rr0008' for r in liste(page)) and ecritures(page) == ['set:' + CLE], 'U7 Supprimer : résultat retiré, une seule clé écrite')
    for i in range(1, 8):
        if page.is_visible('#wod-resultats-liste .wod-res button[data-resultat-id]'):
            page.click('#wod-resultats-liste .wod-res button[data-resultat-id]'); page.wait_for_timeout(120); page.click('#confirm-modal-confirm'); page.wait_for_timeout(200)
    check(cle(page) is None and page.is_visible('#wod-resultats-vide'), 'U7 dernier résultat supprimé : la clé est retirée, message « Aucun résultat »')
    fermer_liste(page)

    # U8 plafond de 500
    gros = [rec(i, e_a, True, {'t': 600 + (i % 100)}, '2026-%02d-%02d' % (1 + (i // 28) % 12, 1 + i % 28)) for i in range(1, 501)]
    R.jset(page, CLE, gros); avant_gros = cle(page)
    ouvrir_form(page); remplir(page, {'#wod-f-min': 5, '#wod-f-sec': 0}); enregistrer(page)
    check('500 résultats' in erreur(page) and cle(page) == avant_gros and page.is_visible('#wod-formulaire'), 'U8 plafond : ajout refusé avec un message, rien supprimé ni écrit')
    page.click('#wod-formulaire-fermer')
    page.click('#wod-resultats-btn'); page.wait_for_timeout(200)
    check('Plafond atteint' in texte(page, '#wod-resultats-compte') and '500 résultats' in texte(page, '#wod-resultats-compte'), 'U8 la liste signale le plafond')
    fermer_liste(page)
    page.evaluate("(k) => localStorage.removeItem(k)", CLE)

    # U9 stockage plein
    ouvrir_form(page); remplir(page, {'#wod-f-min': 5, '#wod-f-sec': 1})
    page.evaluate("""() => { window.__plein = true; const o = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) {
        if (window.__plein && k === 'ovryk.wodResults') { const e = new Error('plein'); e.name = 'QuotaExceededError'; throw e; } return o.call(this, k, v); }; }""")
    enregistrer(page)
    page.wait_for_timeout(300)
    check(cle(page) is None and 'Stockage plein' in texte(page, '#wod-message'), 'U9 écriture refusée : rien dans le stockage, message « Stockage plein » (%s)' % texte(page, '#wod-message'))
    banniere = page.evaluate("() => { const b = document.getElementById('storage-banner'); return b && !b.hidden ? b.innerText : ''; }")
    check('enregistrement impossible sur ce téléphone pour tes résultats WOD' in banniere and ' ne est ' not in banniere,
          'U9 stockage plein : bandeau de l’app avec « tes résultats WOD » (%s)' % banniere[:90])
    vu = visible_dessus(page, '#wod-resultats-alerte')
    check(vu['voit'] and 'PAS enregistré' in vu['texte'] and 'perdu' in vu['texte'],
          'U9 alerte réellement visible au premier plan dans « Mes résultats » (dessus : %s, « %s »)' % (vu['dessus'], vu['texte'][:70]))
    check(not page.is_visible('#wod-formulaire') and page.eval_on_selector_all('#wod-resultats-liste .wod-res', 'e => e.length') == 1,
          'U9 formulaire fermé : un second appui ne peut pas créer de doublon (1 résultat affiché)')
    check(page.is_visible('#wod-resultats') and '5:01' in texte(page, '#wod-resultats-liste') and 'Non enregistré' in texte(page, '#wod-resultats-liste'),
          'U9 le résultat reste affiché, marqué « Non enregistré » (jamais présenté comme enregistré)')
    # retouches-3 (v240) : réessai réussi en arrière-plan, « Mes résultats » toujours ouvert
    page.evaluate("() => { window.__plein = false; document.dispatchEvent(new Event('visibilitychange')); }"); page.wait_for_timeout(300)
    ecrit = json.loads(cle(page) or '[]')
    check(len(ecrit) == 1 and ecrit[0]['score'] == {'t': 301}, 'U9 réessai réussi : le résultat est maintenant dans le stockage')
    check(page.is_visible('#wod-resultats') and not page.is_visible('#wod-resultats-alerte') and 'Non enregistré' not in texte(page, '#wod-resultats-liste'),
          'U9 réessai réussi : alerte et pastille « Non enregistré » retirées du panneau ouvert (« %s »)' % texte(page, '#wod-resultats-alerte')[:60])
    check('Stockage plein' not in texte(page, '#wod-message') and not page.evaluate("() => !document.getElementById('storage-banner').hidden"),
          'U9 réessai réussi : message de l’onglet et bandeau de l’app retirés (« %s »)' % texte(page, '#wod-message')[:60])
    fermer_liste(page)
    check('Stockage plein' not in texte(page, '#wod-message'), 'U9 réessai réussi : l’onglet ne parle plus de stockage plein après fermeture du panneau')
    page.evaluate("(k) => localStorage.removeItem(k)", CLE)
    page.reload(); page.wait_for_timeout(400)

    # U9 suppression refusée (stockage plein)
    deux = [{'v': 1, 'id': 'rs%04d' % i, 'date': '2026-11-%02d' % (10 + i), 'creeLe': 1767000000000 + i, 'titre': 'For time 12 min', 'format': 'for_time',
             'type': 'rounds', 'duree': 720, 'cap': 900, 'empreinte': '0a1b2c3d', 'rx': True, 'score': {'t': 600 + i}, 'note': ''} for i in (1, 2)]
    R.jset(page, CLE, deux); avant_sup = cle(page)
    page.reload(); page.wait_for_timeout(400); page.click('.nav-btn[data-target="wod"]'); page.wait_for_timeout(250)
    page.click('#wod-resultats-btn'); page.wait_for_timeout(200)
    check(not page.is_visible('#wod-resultats-alerte'), 'U9 suppression : pas d’alerte avant l’échec')
    page.evaluate("""() => { const o = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) {
        if (k === 'ovryk.wodResults') { const e = new Error('plein'); e.name = 'QuotaExceededError'; throw e; } return o.call(this, k, v); }; }""")
    page.click('#wod-resultats-liste button[data-resultat-id="rs0001"]'); page.wait_for_timeout(200); page.click('#confirm-modal-confirm'); page.wait_for_timeout(300)
    vu = visible_dessus(page, '#wod-resultats-alerte')
    check(vu['voit'] and 'suppression' in vu['texte'] and 'PAS enregistrée' in vu['texte'],
          'U9 suppression refusée : alerte réellement visible au premier plan (dessus : %s, « %s »)' % (vu['dessus'], vu['texte'][:70]))
    check(cle(page) == avant_sup and 'Stockage plein' in texte(page, '#wod-message'), 'U9 suppression refusée : le stockage garde les 2 résultats, message sur l’onglet')
    page.reload(); page.wait_for_timeout(400)
    page.evaluate("(k) => localStorage.removeItem(k)", CLE); page.reload(); page.wait_for_timeout(400)

    # U10 écran vide : « Mes résultats » seulement s'il y a des résultats
    page.evaluate("(k) => localStorage.removeItem(k)", CLE); page.evaluate("(k) => localStorage.removeItem(k)", CAT)
    page.reload(); page.wait_for_timeout(400); page.click('.nav-btn[data-target="wod"]'); page.wait_for_timeout(250)
    check(page.is_visible('#wod-vide') and not page.is_visible('#wod-vide-resultats-btn'), 'U10 écran vide sans résultat : pas de bouton « Mes résultats »')
    R.jset(page, CLE, [rec(1, e_a, True, {'t': 700}, '2026-11-01')])
    page.reload(); page.wait_for_timeout(400); page.click('.nav-btn[data-target="wod"]'); page.wait_for_timeout(250)
    check(page.is_visible('#wod-vide-resultats-btn'), 'U10 écran vide avec un résultat : bouton « Mes résultats » visible (le résultat est autonome)')
    page.click('#wod-vide-resultats-btn'); page.wait_for_timeout(200)
    check(page.is_visible('#wod-resultats') and '11:40' in texte(page, '#wod-resultats-liste'), 'U10 la liste s’ouvre sans catalogue')
    fermer_liste(page)

    # U11 largeurs 390 et 375 px
    long80 = 'T' * 80
    pleins = [dict(rec(i, e_a, bool(i % 2), {'t': 600 + i}, '2026-11-%02d' % (1 + i)), titre=long80, note='n' * 200) for i in range(1, 6)]
    poser(page, ['w0001', 'w0004', 'w0008'])
    R.jset(page, CLE, pleins)
    for (lw, lh) in ((390, 844), (375, 667)):
        page.set_viewport_size({'width': lw, 'height': lh}); page.wait_for_timeout(150)
        barre = page.evaluate("() => { const b = document.querySelector('.wod-barre'); return b.scrollWidth <= b.clientWidth + 1 && document.scrollingElement.scrollWidth <= innerWidth; }")
        check(barre, 'U11 %d px : barre de l’onglet (Résultats, Filtres, Régénérer) sans débordement' % lw)
        page.click('#wod-resultats-btn'); page.wait_for_timeout(200)
        deb = page.evaluate("() => { const e = document.getElementById('wod-resultats'); return e.scrollWidth > e.clientWidth; }")
        dedans = page.evaluate("() => [...document.querySelectorAll('#wod-resultats button, #wod-resultats .wod-res')].every(b => { const r = b.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + 0.5; })")
        check(not deb and dedans, 'U11 %d px : liste sans débordement (titre de 80 caractères, note de 200)' % lw)
        if os.environ.get('OVRYK_CAPTURES'): page.screenshot(path=str(Path(os.environ['OVRYK_CAPTURES']) / ('resultats-liste-%d.png' % lw)))
        fermer_liste(page)
        for i, wid in enumerate(page.eval_on_selector_all('#wod-cartes .wod-carte', 'e => e.map(x => x.getAttribute("data-wod-id"))')):
            R.ouvrir_resultat_wod(page, wid)   # LOT-26 : chaque carte lancée à son tour
            deb = page.evaluate("() => { const e = document.getElementById('wod-formulaire'); return e.scrollWidth > e.clientWidth; }")
            dedans = page.evaluate("() => [...document.querySelectorAll('#wod-formulaire input, #wod-formulaire button')].filter(x => x.offsetParent).every(b => { const r = b.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + 0.5; })")
            check(not deb and dedans, 'U11 %d px : formulaire %d sans débordement' % (lw, i + 1))
            if i == 0 and os.environ.get('OVRYK_CAPTURES'): page.screenshot(path=str(Path(os.environ['OVRYK_CAPTURES']) / ('resultats-formulaire-%d.png' % lw)))
            page.click('#wod-formulaire-fermer'); page.wait_for_timeout(100)
    page.set_viewport_size({'width': 390, 'height': 844})

    # U12 chrono intégré retiré (LOT-24, v242) : un seul bouton par carte, Enregistrer mon résultat
    R.jset(page, CLE, [rec(1, e_a, True, {'t': 700}, '2026-11-01')]); avant_res = cle(page)
    page.evaluate("() => localStorage.removeItem('ovryk.wodLance')")   # LOT-26 : départ sans lancement (U11 lance des cartes)
    poser(page, ['w0004'])
    boutons = page.evaluate("() => [...document.querySelectorAll('#wod-cartes .wod-carte')].map(c => [...c.querySelectorAll('button')].map(b => b.textContent))")
    check(boutons and all(x == ['Lancer'] for x in boutons), 'U12 chaque carte n’a que le bouton Lancer, sans chrono (LOT-26) (%s)' % boutons[:1])
    check(page.evaluate("() => !document.querySelector('.wod-start, #wod-chrono, .wod-chrono-indispo') && typeof window.OVRYK_WOD_CHRONO === 'undefined'"),
          'U12 aucun bouton Start, aucun écran chrono, aucun moteur chargé')
    check(cle(page) == avant_res, 'U12 les résultats ne bougent pas')
    check(not errors, 'U12 aucune erreur JavaScript (%s)' % errors[:2])
    ctx.close()
    b.close()
R.done()
