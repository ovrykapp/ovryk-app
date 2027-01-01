"""LOT-27, D7 (v252) : liste du bas de l'onglet WOD, construite UNIQUEMENT depuis le catalogue privé importé (ici le catalogue
FICTIF des tests, et des copies fabriquées de ses WODs ; aucun vrai catalogue, aucun appel réseau).
  V1  sections dans l'ordre Benchmarks, Compétition, Competitor, puis les WODs sans nom par format (For time, AMRAP, EMOM,
      Every X) ; chaque section compte exactement ses WODs ; toutes les lignes ensemble = la liste filtrée (compte de la barre)
  V2  Benchmarks, Compétition et Competitor ouvertes ; sections par format repliées (details fermé)
  V3  chaque ligne affiche le titre du WOD (règle de la bibliothèque), jamais son identifiant technique
  V4  toucher une ligne place ce WOD en première carte ; le lot garde sa taille, sans doublon ; aucune écriture
      (espion sur setItem et removeItem, remis à zéro après le démarrage : onglet, ouverture d'une section, ligne, Voir plus)
  V5  plus de 30 WODs dans une section : 30 lignes puis « Voir plus (reste) », qui en ajoute 30, jusqu'à la fin (plus de bouton)
  V6  le WOD choisi reste en première carte après un aller-retour d'onglet (lot toujours valide)
  V7  filtres : un format décoché disparaît de la liste (section absente), la liste suit la liste filtrée
  V8  panneau Filtres ouvert : liste masquée ; catalogue absent : liste masquée
  V9  390 et 375 px : lignes et en-têtes d'au moins 44 px, aucun débordement horizontal
  V10 aucune erreur JavaScript
Usage : python3 test_wod_liste.py <dossier de travail>   (site servi sur OVRYK_URL)"""
import json, os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import restore_commun as R
from restore_commun import check

W = R.workdir()
RACINE = Path(__file__).resolve().parents[2]
FIXTURE = json.loads((RACINE / 'dossier-lots' / 'tests' / 'fixtures' / 'catalogue-wod-fictif.json').read_text(encoding='utf-8'))
CAT, SET = 'ovryk.wodCatalog', 'ovryk.wodSettings'
ORDRE = [('nomme', None, 'Benchmarks'), ('competition', None, 'Compétition'), ('competitor', None, 'Competitor'),
         ('wod', 'for_time', 'For time'), ('wod', 'amrap', 'AMRAP'), ('wod', 'emom', 'EMOM'), ('wod', 'every_x', 'Every X')]
ESPION = """(() => { window.__cles = []; const o = Storage.prototype.setItem, r = Storage.prototype.removeItem;
  Storage.prototype.setItem = function (k, v) { (window.__cles = window.__cles || []).push('set:' + k); return o.call(this, k, v); };
  Storage.prototype.removeItem = function (k) { (window.__cles = window.__cles || []).push('del:' + k); return r.call(this, k); }; })()"""

def catalogue(wods): return json.dumps({'version': FIXTURE.get('version', 1), 'wods': wods}, ensure_ascii=False)
def onglet(page, v='wod'): page.click('.nav-btn[data-target="%s"]' % v); page.wait_for_timeout(250)
def poser_cat(page, wods):
    page.evaluate("([k, v]) => localStorage.setItem(k, v)", [CAT, catalogue(wods)]); page.reload(); page.wait_for_timeout(400); onglet(page)
def vider(page): page.evaluate("() => { window.__cles = []; }")
def ecrit(page): return page.evaluate("() => window.__cles || []")
def sections(page):
    return page.evaluate("""() => [...document.querySelectorAll('#wod-catalogue .v2-wod-section')].map(s => ({
        id: s.getAttribute('data-section'), titre: s.querySelector('.v2-wod-section-titre').textContent,
        compte: s.querySelector('.v2-wod-section-compte').textContent, repliable: s.tagName === 'DETAILS', ouvert: s.tagName !== 'DETAILS' || s.open,
        lignes: [...s.querySelectorAll('.v2-wod-ligne')].map(b => [b.getAttribute('data-wod-id'), b.querySelector('.v2-wod-ligne-titre').textContent, b.textContent]),
        plus: (s.querySelector('.v2-wod-plus') || {}).textContent || null }))""")
def premiere(page): return page.evaluate("() => { const c = document.querySelector('#wod-cartes .wod-carte'); return c ? c.getAttribute('data-wod-id') : null; }")
def lot(page): return page.eval_on_selector_all('#wod-cartes .wod-carte', 'e => e.map(x => x.getAttribute("data-wod-id"))')
def titre(page, w): return page.evaluate("(w) => window.OVRYK_WOD_BIBLIOTHEQUE.titre(w)", w)
def visible(page): return page.evaluate("() => { const z = document.getElementById('wod-catalogue'); return !!z && !z.hidden && z.offsetParent !== null; }")

def attendu(wods):
    return [(cat, fmt, nom, [w['id'] for w in wods if w['categorie'] == cat and (fmt is None or w['format'] == fmt)]) for cat, fmt, nom in ORDRE]

with sync_playwright() as p:
    b = p.chromium.launch()
    try:
        ctx, page, errors = R.fresh(b, R.dataset('a', 2), init_script=ESPION)
        page.set_default_timeout(8000)
        tous = FIXTURE['wods']
        poser_cat(page, tous)
        page.reload(); page.wait_for_timeout(400); vider(page); onglet(page)   # le démarrage nettoie des clés de minuteur (hors onglet WOD) : espion remis à zéro après

        # V1 ordre et contenu
        s = sections(page)
        att = [a for a in attendu(tous) if a[3]]
        compte = page.inner_text('#wod-compte')
        check([x['titre'] for x in s] == [a[2] for a in att] and all(x['compte'] == str(len(a[3])) for x, a in zip(s, att))
              and all([l[0] for l in x['lignes']] == a[3][:30] for x, a in zip(s, att)) and str(len(tous)) in compte
              and sum(len(x['lignes']) for x in s) == len(tous),
              'V1 sections %s dans l’ordre, chaque section compte ses WODs, toutes les lignes = la liste filtrée (%s)' % ([x['titre'] for x in s], compte))
        # V2 ouvertes et repliées
        check(all((not x['repliable']) and x['ouvert'] for x in s if x['id'] in ('nomme', 'competition', 'competitor'))
              and all(x['repliable'] and not x['ouvert'] for x in s if x['id'] in ('for_time', 'amrap', 'emom', 'every_x'))
              and any(x['repliable'] for x in s),
              'V2 Benchmarks, Compétition, Competitor ouvertes ; sections par format repliées')
        # V3 titres, jamais l'identifiant
        par_id = {w['id']: w for w in tous}
        lignes = [l for x in s for l in x['lignes']]
        check(lignes and all(l[1] == titre(page, par_id[l[0]]) and l[0] not in l[2] for l in lignes),
              'V3 chaque ligne montre le titre du WOD, jamais son identifiant (%d lignes)' % len(lignes))

        # V4 toucher une ligne
        avant = lot(page)
        page.click('#wod-catalogue details[data-section="for_time"] > summary'); page.wait_for_timeout(150)
        cible = next(l[0] for x in sections(page) if x['id'] == 'for_time' for l in x['lignes'] if l[0] != avant[0])
        page.click('#wod-catalogue .v2-wod-ligne[data-wod-id="%s"]' % cible); page.wait_for_timeout(250)
        apres = lot(page)
        check(premiere(page) == cible and len(apres) == len(avant) and len(set(apres)) == len(apres),
              'V4 ligne touchée : %s en première carte, lot de %d sans doublon (avant %s, après %s)' % (cible, len(apres), avant, apres))
        check(ecrit(page) == [], 'V4 aucune écriture à l’ouverture de l’onglet, à l’ouverture d’une section et au toucher d’une ligne (%s)' % ecrit(page))
        # V6 aller-retour d'onglet
        onglet(page, 'dashboard'); onglet(page)
        check(premiere(page) == cible and lot(page) == apres and ecrit(page) == [], 'V6 après un aller-retour d’onglet, le WOD choisi reste en première carte, aucune écriture')
        # V8 panneau Filtres ouvert
        page.click('#wod-filtres-btn'); page.wait_for_timeout(200)
        masquee = not visible(page)
        page.click('#wod-filtres-fermer'); page.wait_for_timeout(200)
        check(masquee and visible(page), 'V8 liste masquée quand le panneau Filtres est ouvert, revenue à sa fermeture')
        check(not errors, 'V10 aucune erreur JavaScript (%s)' % errors[:2])
        ctx.close()

        # V5 plus de 30 WODs dans une section (copies fabriquées de w0001 ; titres identiques, identifiants neufs)
        ctx, page, errors = R.fresh(b, R.dataset('a', 1), init_script=ESPION)
        page.set_default_timeout(8000)
        base = next(w for w in tous if w['categorie'] == 'wod' and w['format'] == 'for_time')
        copies = [dict(base, id='w%04d' % (500 + i)) for i in range(65)]
        autres = [w for w in tous if not (w['categorie'] == 'wod' and w['format'] == 'for_time')]
        poser_cat(page, autres + copies)
        vider(page)
        sel = '#wod-catalogue details[data-section="for_time"]'
        page.click(sel + ' > summary'); page.wait_for_timeout(150)
        def ft(): return next(x for x in sections(page) if x['id'] == 'for_time')
        a = ft()
        check(a['compte'] == '65' and len(a['lignes']) == 30 and a['plus'] == 'Voir plus (35)',
              'V5 section de 65 : d’abord 30 lignes et « Voir plus (35) » (%d lignes, %s)' % (len(a['lignes']), a['plus']))
        bb = c = a
        if a['plus']:
            page.click(sel + ' .v2-wod-plus'); page.wait_for_timeout(150); bb = ft()
        if bb['plus']:
            page.click(sel + ' .v2-wod-plus'); page.wait_for_timeout(150); c = ft()
        check(len(bb['lignes']) == 60 and bb['plus'] == 'Voir plus (5)' and len(c['lignes']) == 65 and c['plus'] is None and c['ouvert']
              and [l[0] for l in c['lignes']] == [w['id'] for w in copies],
              'V5 puis 60 lignes et « %s », puis 65 sans bouton, dans l’ordre du catalogue' % bb['plus'])
        check(ecrit(page) == [], 'V5 « Voir plus » n’écrit rien (%s)' % ecrit(page))
        # V9 dimensions et débordement
        mesures = []
        for (lw, lh) in ((390, 844), (375, 667)):
            page.set_viewport_size({'width': lw, 'height': lh}); page.wait_for_timeout(150)
            m = page.evaluate("""() => { const h = [...document.querySelectorAll('#wod-catalogue .v2-wod-ligne, #wod-catalogue .v2-wod-section-tete, #wod-catalogue .v2-wod-plus')]
                .filter(e => e.offsetParent !== null).map(e => e.getBoundingClientRect().height);
              return [h.length, Math.min(...h), document.scrollingElement.scrollWidth <= innerWidth]; }""")
            mesures.append(m)
        check(all(m[0] > 0 and m[1] >= 44 and m[2] for m in mesures), 'V9 390 et 375 px : lignes, en-têtes et Voir plus d’au moins 44 px, aucun débordement (%s)' % mesures)
        check(not errors, 'V10 aucune erreur JavaScript avec 65 WODs dans une section (%s)' % errors[:2])
        ctx.close()

        # V7 filtres : format AMRAP décoché ; V8 catalogue absent
        ctx, page, errors = R.fresh(b, R.dataset('a', 1))
        page.set_default_timeout(8000)
        poser_cat(page, tous)
        page.click('#wod-filtres-btn'); page.wait_for_timeout(200)
        page.click('#wod-filtres-groupes .wod-choix[data-champ="formats"][data-valeur="amrap"]'); page.wait_for_timeout(150)
        page.click('#wod-filtres-fermer'); page.wait_for_timeout(200)
        s = sections(page)
        ids = [l[0] for x in s for l in x['lignes']]
        amrap = [w['id'] for w in tous if w['format'] == 'amrap']
        check(amrap and not any(x['id'] == 'amrap' for x in s) and not set(ids) & set(amrap) and set(lot(page)) <= set(ids) and len(ids) == len(tous) - len(amrap),
              'V7 format AMRAP décoché : section absente, aucune ligne AMRAP, les cartes tirées sont dans la liste (%d lignes)' % len(ids))
        page.evaluate("(k) => localStorage.removeItem(k)", CAT); page.reload(); page.wait_for_timeout(400); onglet(page)
        check(not visible(page) and page.is_visible('#wod-vide'), 'V8 catalogue absent : liste masquée, écran d’import affiché')
        check(not errors, 'V10 aucune erreur JavaScript (filtres, catalogue absent) (%s)' % errors[:2])
        ctx.close()
    except Exception as e:
        check(False, 'test interrompu : %s : %s' % (type(e).__name__, str(e).splitlines()[0][:160]))
    finally:
        b.close()
R.done()
