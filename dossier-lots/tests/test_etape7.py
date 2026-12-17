"""Étape 7 de la refonte : routines et onglet Exercices retirés de l'interface, données intactes.
 S1 : plus de bouton Exercices, ni de section Mes séances, ni de liste "Depuis une routine" ; "+ Séance vide" reste.
 S2 : Accueil sans cycle mais avec routines : pas de carte de routine, état vide ; six clés ovryk.* inchangées.
 S3 : équivalents de l'ancienne page Exercices : 1RM et Départ dans la fiche, Nouveau cycle (1RM compris),
      retour de la fiche vers Progrès.
 S4 : "Ajouter un exercice" dans Réglages : Lifting seulement, refuse le vide et le doublon.
 S5 : historique : séance sans routine refaite par son mouvement ; sans mouvement possible, pied de page vide
      (aucun message d'erreur) ; séance avec routine existante : comportement inchangé.
Données FABRIQUÉES. Usage : python3 test_etape7.py <dossier de travail>."""
import copy
exec(open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), 'restore_commun.py'), encoding='utf-8').read().split('# ---------- données fabriquées')[0]) if False else None
from restore_commun import *
from playwright.sync_api import sync_playwright

def lifting(eid, name, rm=None):
    e = ex(eid, name); e['oneRepMax'] = rm; return e
def data_base():
    d = dataset('e7', 2, 1)
    d['exercises'] = [lifting('ex-a', 'Back Squat', 100), lifting('ex-b', 'Deadlift', None), lifting('ex-c', 'Push Press', 60)]
    c = copy.deepcopy(CYCLE); c['exercise_id'] = 'ex-a'; c['cycle_actif'] = '1'; c['semaine_actuelle'] = 2; c['one_rm_actuel'] = 100
    d['forceCycles'] = {'ex-a': c}
    d['routines'] = [routine('r-e7', 'Routine e7', 'ex-a')]
    d['routines'][0]['weekdays'] = [1, 2, 3, 4, 5, 6, 7]
    d['sessions'] = []
    s1 = done_session('s-a', 3, 9, 'ex-a'); s1['exercises'][0]['exerciseName'] = 'Back Squat'     # sans routine, mouvement avec cycle
    s2 = done_session('s-b', 5, 9, 'ex-b'); s2['exercises'][0]['exerciseName'] = 'Deadlift'        # sans routine, sans cycle
    s3 = done_session('s-r', 7, 9, 'ex-a'); s3['routineId'] = 'r-e7'; s3['routineName'] = 'Routine e7'  # routine existante
    d['sessions'] = [s1, s2, s3]
    return d
def route_keys(page): return {k: v for k, v in data(page).items()}
def nav(page, t): page.click('.nav-btn[data-target="%s"]' % t); page.wait_for_timeout(300)
def vis(page, sel): return page.is_visible(sel)
def open_history_row(page, text):
    nav(page, 'progression'); page.click('#history-open-btn'); page.wait_for_timeout(300)
    page.evaluate("(t) => { const r = [...document.querySelectorAll('#history-list .history-row')].find(x => x.innerText.indexOf(t) !== -1); r.click(); }", text)
    page.wait_for_timeout(300)
def footer(page): return page.inner_text('#history-detail-footer').strip()
def close_history(page):
    page.evaluate("() => { document.getElementById('history-detail-page').hidden = true; document.getElementById('history-page').hidden = true; }")
def open_fiche(page, name):
    nav(page, 'progression')
    page.evaluate("(n) => { const r = [...document.querySelectorAll('#progression-lifting-list .picker-row')].find(x => x.innerText.indexOf(n) !== -1); r.click(); }", name)
    page.wait_for_timeout(300)

with sync_playwright() as p:
    b = p.chromium.launch()

    ctx, page, errors = fresh(b, data_base()); home(page)
    before = route_keys(page)
    check(not vis(page, '.nav-btn[data-target="exercices"]') and page.locator('#routine-exercises-btn').count() == 0,
          'S1 plus de bouton Exercices (dock ni écran Cycles)')
    nav(page, 'routine')
    check(not vis(page, '#programme-no-day-section') and not vis(page, '#routine-create-btn'), 'S1 Mes séances et Nouvelle routine masqués alors que la routine existe')
    nav(page, 'seance')
    check(not vis(page, '#seance-routine-label') and page.locator('#seance-routine-list').inner_text().strip() == '' and vis(page, '#seance-start-empty-btn'),
          'S1 liste "Depuis une routine" masquée, "+ Séance vide" conservé')
    check(not errors, 'S1 aucune erreur JS : %s' % errors[:1])
    check(route_keys(page) == before, 'S1 six clés ovryk.* identiques après le tour des écrans')
    ctx.close()

    d = data_base(); d['forceCycles'] = {}
    for e_ in d['exercises']: e_['oneRepMax'] = None     # sans 1RM, l'app n'active aucun cycle toute seule
    ctx, page, errors = fresh(b, d); home(page)
    constat('S2 carte=%s prochaine=%s hero=%s' % (vis(page, '#dash-session-card'), vis(page, '#dash-next-session'), vis(page, '#dash-hero')))
    check(not vis(page, '#dash-session-card') and not vis(page, '#dash-next-session') and vis(page, '#dash-hero'),
          'S2 sans cycle mais avec routines : pas de carte de routine, état vide affiché')
    check(len(jget(page, 'ovryk.routines')) == 1 and not errors, 'S2 la routine est toujours dans les données, aucune erreur')
    ctx.close()

    ctx, page, errors = fresh(b, data_base()); home(page)
    open_fiche(page, 'Deadlift')
    check(vis(page, '#progression-exercise-detail-view') and page.locator('#exercise-detail-fiche-extra .exercise-row-orm').count() == 1, 'S3 fiche d\'un Lifting sans cycle : ligne 1RM présente')
    page.click('#exercise-detail-fiche-extra .exercise-row-orm'); page.fill('#exercise-detail-fiche-extra input.exercise-row-orm-input', '140'); page.keyboard.press('Enter'); page.wait_for_timeout(300)
    rm = [e for e in jget(page, 'ovryk.exercises') if e['id'] == 'ex-b'][0].get('oneRepMax')
    check(rm == 140, '1RM saisi dans la fiche enregistré (140, lu : %s)' % rm)
    check(vis(page, '#exercise-detail-startdate-btn'), 'S3 ligne Départ du cycle présente dans la fiche')
    page.click('#exercise-detail-startdate-btn'); page.fill('#exercise-detail-startdate-input', '2099-01-04'); page.keyboard.press('Enter'); page.wait_for_timeout(300)
    start = [e for e in jget(page, 'ovryk.exercises') if e['id'] == 'ex-b'][0].get('forceCycleStartDate')
    check(start == '2099-01-04', 'S3 Départ saisi dans la fiche enregistré (%s)' % start)
    page.click('#exercise-detail-back-btn'); page.wait_for_timeout(300)
    check(vis(page, '#progression-groups-view') and not vis(page, '#view-exercices'), 'S3 retour de la fiche sur Progrès')
    nav(page, 'routine'); page.click('#cycle-new-btn'); page.wait_for_timeout(300)
    names = page.inner_text('#new-cycle-list')
    check(vis(page, '#new-cycle-page') and 'Push Press' in names, 'S3 Nouveau cycle : liste les mouvements avec 1RM (%s)' % names.replace('\n', ' ')[:60])
    check('Exercices' not in page.inner_text('#new-cycle-page'), 'S3 aucun texte de Nouveau cycle ne renvoie à l\'onglet Exercices')
    check(not errors, 'S3 aucune erreur JS : %s' % errors[:1])
    ctx.close()

    ctx, page, errors = fresh(b, data_base()); home(page)
    n0 = len(jget(page, 'ovryk.exercises'))
    page.click('#dash-settings-btn'); page.wait_for_timeout(300)
    check(vis(page, '#exercise-add-open-btn'), 'S4 ligne "Ajouter un exercice" dans Réglages')
    page.click('#exercise-add-open-btn'); page.wait_for_timeout(200)
    page.click('#exercise-add-save-btn'); check(vis(page, '#exercise-add-message') and len(jget(page, 'ovryk.exercises')) == n0, 'S4 nom vide refusé')
    page.fill('#exercise-add-name', 'back squat'); page.click('#exercise-add-save-btn')
    check(vis(page, '#exercise-add-message') and len(jget(page, 'ovryk.exercises')) == n0, 'S4 doublon refusé')
    page.fill('#exercise-add-name', 'Hang Power Snatch'); page.click('#exercise-add-save-btn'); page.wait_for_timeout(300)
    new = [e for e in jget(page, 'ovryk.exercises') if e['name'] == 'Hang Power Snatch']
    check(len(new) == 1 and new[0]['category'] == 'Lifting' and new[0]['equipment'] == 'Barre' and new[0].get('isCustom') and not vis(page, '#exercise-add-page'),
          'S4 exercice Lifting créé (catégorie Lifting, équipement Barre), page refermée')
    check(page.locator('#exercise-add-equipment option').count() == 3, 'S4 équipements proposés limités à 3')
    page.evaluate("() => { document.querySelector('#settings-page, .settings-page') }") if False else None
    page.reload(); page.wait_for_timeout(400); nav(page, 'progression')
    check('Hang Power Snatch' in page.inner_text('#progression-lifting-list'), 'S4 le nouvel exercice apparaît dans Progrès après rechargement')
    check(not errors, 'S4 aucune erreur JS : %s' % errors[:1])
    ctx.close()

    ctx, page, errors = fresh(b, data_base()); home(page)
    # trois séances : on ouvre chacune par son index
    def open_idx(i):
        close_history(page); nav(page, 'progression'); page.click('#history-open-btn'); page.wait_for_timeout(250)
        page.evaluate("(i) => document.querySelectorAll('#history-list .history-row')[i].click()", i); page.wait_for_timeout(300)
        return footer(page)
    seen = {}
    for i in range(3):
        f = open_idx(i); seen[i] = (f, page.locator('#history-redo-movement-btn').count(), page.inner_text('#history-detail-title'))
    mv = [i for i in seen if seen[i][1] == 1]
    none = [i for i in seen if seen[i][0] == '']
    rt = [i for i in seen if 'refaire cette séance' in seen[i][0].lower()]
    check(len(mv) == 1 and len(none) == 1 and len(rt) == 1, 'S5 trois séances : une par le mouvement, une au pied de page vide, une par sa routine (%s)' % {i: seen[i][0][:25] for i in seen})
    check(all('n\'existe plus' not in seen[i][0] and 'pas de routine' not in seen[i][0] for i in seen), 'S5 aucun message d\'erreur dans le pied de page')
    open_idx(mv[0]); page.click('#history-redo-movement-btn'); page.wait_for_timeout(500)
    act = jget(page, 'ovryk.sessions')
    live = [s for s in act if s.get('status') == 'in_progress']
    check(len(live) == 1 and live[0]['exercises'][0]['exerciseId'] == 'ex-a' and vis(page, '#seance-active-view'),
          'S5 "Refaire ce mouvement" démarre une séance du mouvement (cycle en cours) et ouvre l\'écran Séance')
    check(not errors, 'S5 aucune erreur JS : %s' % errors[:1])
    ctx.close()

done()
