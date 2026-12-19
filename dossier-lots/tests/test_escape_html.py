"""Point 2.11 : les textes saisis par l'utilisateur (nom d'exercice, nom de routine, notes de séance) s'affichent tels quels,
échappés exactement une fois : ni « &amp;amp; » (double échappement), ni balise interprétée (aucun échappement).
Le texte de test contient & < > " ' et aussi les suites « &amp; » et « <b class="inj"> » écrites à la main : si l'app échappe
une fois, l'écran montre exactement ce texte ; deux fois, « &amp;amp; » apparaît ; zéro fois, une balise <b> est créée.
Données FABRIQUÉES. Usage : python3 test_escape_html.py <index.html>   (depuis la racine du dépôt)"""
import sys, json
from restore_commun import *
from playwright.sync_api import sync_playwright

NASTY = 'A&B <b class="inj">x</b> "q" \'z\' &amp; &lt;'

def data_base():
    d = dataset('esc', 2, 1)
    e = ex('ex-nasty', NASTY)
    d['exercises'] = [e]
    d['routines'] = [routine('r-nasty', NASTY, 'ex-nasty')]
    ss = []
    for i, day in enumerate((3, 4)):
        s = done_session('s-nasty-%d' % i, day, 9, 'ex-nasty')
        s['notes'] = NASTY
        s['routineName'] = NASTY
        s['exercises'][0]['exerciseName'] = NASTY
        ss.append(s)
    d['sessions'] = ss
    return d

def screen_text(page):
    return page.evaluate("() => document.body.innerText")

def injected(page):
    return page.evaluate("() => document.querySelectorAll('b.inj').length")

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, page, errors = fresh(b, data_base()); home(page)

    # Accueil (dernière séance / résumé) : le texte peut ne pas y figurer, on contrôle seulement l'absence de défaut
    t = screen_text(page)
    check('&amp;amp;' not in t and injected(page) == 0, 'accueil : ni double échappement ni balise injectée')

    # Historique : liste puis détail d'une séance
    page.click('.nav-btn[data-target="progression"]'); page.wait_for_timeout(350)
    page.click('#history-open-btn'); page.wait_for_timeout(400)
    t = screen_text(page)
    check(NASTY in t, 'historique : nom de l\'exercice affiché tel quel')
    check('&amp;amp;' not in t and injected(page) == 0, 'historique : pas de double échappement, aucune balise')
    page.locator('#history-list .history-row, #history-list [class*="history-row"]').first.click(); page.wait_for_timeout(450)
    t = screen_text(page)
    check(NASTY in t, 'détail de séance : nom d\'exercice et notes affichés tels quels')
    check('&amp;amp;' not in t and injected(page) == 0, 'détail de séance : pas de double échappement, aucune balise')

    # Sélecteur d'exercices de la séance
    page.click('#history-detail-back-btn'); page.wait_for_timeout(300)
    page.click('#history-back-btn'); page.wait_for_timeout(300)
    home(page)
    page.click('.nav-btn[data-target="seance"]'); page.wait_for_timeout(300)
    page.click('#seance-start-empty-btn'); page.wait_for_timeout(400)
    page.click('#seance-add-exercise-btn'); page.wait_for_timeout(300)
    t = page.inner_text('#seance-exercise-picker')
    check(NASTY in t, 'sélecteur d\'exercice : nom affiché tel quel')
    check('&amp;amp;' not in t and injected(page) == 0, 'sélecteur : pas de double échappement, aucune balise')
    page.locator('#seance-exercise-picker .picker-row', has_text='A&B').first.click(); page.wait_for_timeout(500)
    if page.is_visible('#confirm-modal-confirm'): page.click('#confirm-modal-confirm'); page.wait_for_timeout(300)
    t = screen_text(page)
    # ce titre est affiché en majuscules par le style (text-transform) : on compare sans tenir compte de la casse
    check(NASTY.lower() in t.lower(), 'séance en cours : nom de l\'exercice affiché tel quel (à la casse près)')
    check('&amp;amp;' not in t and injected(page) == 0, 'séance en cours : pas de double échappement, aucune balise')

    # Les données stockées ne sont jamais modifiées par l'affichage
    st = jget(page, 'ovryk.exercises')
    check(any(e['id'] == 'ex-nasty' and e['name'] == NASTY for e in st), 'donnée stockée : le nom reste exactement le texte saisi')
    check(not errors, 'aucune erreur JS : %s' % errors[:1])
    ctx.close()
done()
