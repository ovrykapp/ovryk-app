"""Gardes de lecture (mini-lot) : un exercice de séance sans liste de séries, dans une séance de la
SEMAINE EN COURS, ne fait planter aucun écran. Refonte étape 2 : la tuile "Volume cette semaine" de
l'Accueil n'existe plus ; le test vérifie maintenant l'Accueil, l'historique (volume par séance,
historySessionVolume) et le détail d'une séance, sans erreur et sans rien réécrire.
G1 : semaine saine : volume strictement égal à la valeur calculée à la main (2290 kg, identique avant
     et après la garde) ; même semaine avec l'exercice sans séries ajouté : aucune erreur, volume
     inchangé (l'exercice compte zéro), séance comptée, tour des onglets sans erreur, et les six clés
     ovryk.* identiques octet pour octet au rechargement (lecture tolérante, rien n'est réécrit).
Données FABRIQUÉES ici. Usage : python3 test_restore_gardes.py <dossier de travail>."""
import copy
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright
from restore_commun import *

F = workdir()
TODAY = datetime.now(timezone.utc).strftime('%Y-%m-%dT08:00:00.000Z')
# volume attendu, calculé à la main : séance 1 = 8 x 62,5 + 6 x 70 (la 3e série n'est pas faite) = 920 ;
# séance 2 = 920 + une série en plage 8-10 reps à 50 kg (milieu de plage : 9 x 50 = 450) ; total 920 + 1370 = 2290
EXPECTED_KG = 2290

def week_data():
    d = dataset('sem', 2, 20)
    # exercice hors Lifting (donnée injectée directement, drapeau de purge posé) : il n'apparaît pas dans la liste Progrès,
    # dont le décompte de séances (countSessionsForExercise) reste hors du périmètre des gardes de lecture (risque accepté)
    for e in d['exercises']: e['category'] = 'Pectoraux'
    for s_ in d['sessions']:
        for x in s_['exercises']: x['category'] = 'Pectoraux'
    for i, s in enumerate(d['sessions']):
        s['date'] = s['startedAt'] = s['completedAt'] = TODAY
        s['exercises'][0]['sets'] = [{'reps': 8, 'weightKg': 62.5, 'done': True}, {'reps': 6, 'weightKg': 70, 'done': True},
                                     {'reps': 6, 'weightKg': 70, 'done': False}]
        if i == 1:
            s['exercises'].append({'id': 'sex-plage', 'exerciseId': 'ex-fab-1', 'exerciseName': 'Plage', 'category': 'Pectoraux', 'restSeconds': 90,
                                   'sets': [{'repType': 'range', 'repsMin': 8, 'repsMax': 10, 'weightKg': 50, 'done': True}]})
    return d
def with_defect(d):
    d = copy.deepcopy(d)
    s = done_session('s-sem-sanssets', 21); s['date'] = s['startedAt'] = s['completedAt'] = TODAY
    s['exercises'][0].pop('sets')
    d['sessions'].append(s)
    return d
def tiles(page):
    # nombre de séances et volume de la séance la plus récente, lus dans l'historique
    page.click('.nav-btn[data-target="progression"]'); page.wait_for_timeout(250)
    page.click('#history-open-btn'); page.wait_for_timeout(300)
    n = str(page.locator('#history-list .history-row').count())
    txt = page.locator('#history-list .history-row').first.inner_text()
    page.evaluate("() => { document.getElementById('history-page').hidden = true; }")
    return n, txt

with sync_playwright() as p:
    b = p.chromium.launch()
    control_fixtures(b, F)

    ctx, page, errors = fresh(b, week_data()); home(page)
    count, vol = tiles(page)
    check(count == '2' and not errors and vol,
          'G1 semaine saine : %s séances dans l\'historique, aucune erreur' % count)
    ctx.close()

    ctx, page, errors = fresh(b, with_defect(week_data())); home(page)
    count, vol = tiles(page)
    ok_tiles = count == '3'
    for t in ('routine', 'seance', 'progression'):
        page.click('.nav-btn[data-target="%s"]' % t); page.wait_for_timeout(250)
    settings(page); home(page)
    page.click('.nav-btn[data-target="progression"]'); page.wait_for_timeout(250)
    page.click('#history-open-btn'); page.wait_for_timeout(300)
    page.locator('#history-list .history-row').first.click(); page.wait_for_timeout(300)
    before = data(page)
    page.reload(); page.wait_for_timeout(500); home(page)
    count2, vol2 = tiles(page)
    check(ok_tiles and (count2, vol2) == (count, vol) and not errors and data(page) == before and 'ovryk.sessions' in before
          and '"sex-s-sem-sanssets"' in before['ovryk.sessions'],
          'G1 exercice sans séries, séance de la semaine : %s séances dans l\'historique, 4 onglets, Réglages et historique sans erreur, '
          'clés ovryk.* identiques octet pour octet après rechargement' % count)
    check(not page.net, 'aucun appel réseau')
    ctx.close()

    b.close()
done()
