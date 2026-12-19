"""Comparaison avant / après de l'écran Séance (refonte étape 5, rendu seulement).
Rejoue sur l'export réel du 03/12 (copie locale, jamais l'app installée) les séances Back Squat et Deadlift
lancées par mouvement, valide toutes les séries, termine, puis relève : séries (reps, pourcentage, charge, résultat),
semaine et cycle utilisés, 1RM figé, clés ovryk.* des cycles après la séance. Deux variantes : séance normale
et semaine de test (Back Squat en semaine de test : séries de montée et formulaire de test présents).
Usage : python3 avant_apres_seance.py <index.html avant> <index.html après> [export.json]
Le cycle tiré pour le mouvement suivant n'est pas comparé (voir sans_cycle_tire) : il est contrôlé dans la réserve attendue.
Code de sortie 0 si les deux relevés sont identiques."""
import sys, json, copy
from datetime import datetime, timezone
from pathlib import Path
from playwright.sync_api import sync_playwright

A = Path(sys.argv[1]).resolve(); B = Path(sys.argv[2]).resolve()
EXPORT = Path(sys.argv[3] if len(sys.argv) > 3 else 'backups/ovryk-export-2026-12-03.json')
DATA = json.load(open(EXPORT))['data']
DATA_KEYS = ['exercises', 'routines', 'sessions', 'settings', 'forceCycles', 'meta']

def launch(b, html, data):
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
    ctx.add_init_script("(() => { let a = 20261217; Math.random = function () { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; })();")
    page = ctx.new_page(); errs = []; page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(html.as_uri()); page.evaluate("() => { localStorage.clear(); localStorage.setItem('ovryk.muscuPurge', '{}'); }")
    for k in DATA_KEYS:
        if k in data: page.evaluate("([k, v]) => localStorage.setItem(k, v)", ['ovryk.' + k, json.dumps(data[k])])
    page.reload(); page.wait_for_timeout(500); page.reload(); page.wait_for_timeout(500)
    return ctx, page, errs

def sets_of(sx):
    rm = sx.get('oneRepMaxSnapshot')
    return [{'reps': s.get('reps'), 'pct': s.get('percent1rm'), 'kg': s.get('weightKg', s.get('weight', round(rm * s['percent1rm'] / 100, 2) if rm and s.get('percent1rm') else None)), 'done': s.get('done'), 'result': s.get('result'),
             'repsDone': s.get('repsDone')} for s in sx['sets']]

def snap_raw(page):
    l = [s for s in json.loads(page.evaluate("() => localStorage.getItem('ovryk.sessions')")) if s['status'] == 'in_progress']
    return l[0]['exercises'] if l else []

def snap_session(sess):
    return [{'name': x['exerciseName'], 'cycleIdUsed': x.get('cycleIdUsed'), 'cycleWeekUsed': x.get('cycleWeekUsed'),
             'snapshot': x.get('oneRepMaxSnapshot'), 'rest': x.get('restSeconds'), 'sets': sets_of(x)} for x in sess['exercises']]

def run(html, move, test_week):
    out = {}
    d = copy.deepcopy(DATA)
    if move == 'Deadlift':
        # le Deadlift passe en tête de la carte du jour : une séance Back Squat terminée à l'instant est ajoutée à la copie
        bs = [x for x in d['sessions'] if x.get('status') == 'completed' and any(e['exerciseId'] == 'ex-back-squat' for e in x['exercises'])][-1]
        bs = copy.deepcopy(bs); now = datetime.now(timezone.utc).isoformat()
        bs['id'] = 'fab-bs-maintenant'; bs['date'] = now; bs['completedAt'] = now; bs['startedAt'] = now
        d['sessions'].append(bs)
    if test_week:
        from_id = 'ex-back-squat'
        d['forceCycles'][from_id]['semaine_actuelle'] = 7   # semaine de test du cycle C6 (7 semaines)
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx, page, errs = launch(b, html, d)
        page.click('.nav-btn[data-target="dashboard"]'); page.wait_for_timeout(300)
        cta_text = page.inner_text('#today-card')
        out['carte_du_jour_nomme'] = move.lower() in cta_text.lower()
        page.click('#today-cta'); page.wait_for_timeout(900)
        # une éventuelle fenêtre de choix de test : on garde le chemin par défaut (Faire le test)
        choice = page.is_visible('#cycle-test-choice-modal-overlay')
        out['choix_test_affiche'] = choice
        if choice:
            page.locator('#cycle-test-choice-modal-overlay button').first.click(); page.wait_for_timeout(500)
        live = [s for s in json.loads(page.evaluate("() => localStorage.getItem('ovryk.sessions')")) if s['status'] == 'in_progress']
        out['au_lancement'] = snap_session(live[0]) if live else None
        out['formulaire_test'] = page.locator('.cycle-test-form').count()
        out['boutons'] = {'ajuster': page.locator('button', has_text='Ajuster la charge').count(),
                          'ajouter': page.locator('button', has_text='Ajouter une série').count(),
                          'garder_1rm': page.locator('button', has_text='Garder mon 1RM actuel').count()}
        out['chargement_par_cote'] = page.locator('text=Chargement par côté').count()
        if not test_week:
            for _ in range(40):
                circles = page.locator('.live-card.is-open button.live-set-circle.is-current')
                if circles.count() == 0: break
                circles.first.click(); page.wait_for_timeout(250)
                if page.is_visible('#confirm-modal-confirm'): break
            out['apres_validation'] = [[x.get('done') for x in e['sets']] for e in snap_raw(page)]
            page.click('#seance-finish-btn'); page.wait_for_timeout(300)
            if page.is_visible('#confirm-modal-confirm'):
                page.click('#confirm-modal-confirm'); page.wait_for_timeout(1000)
            ls = {k: page.evaluate("(k) => localStorage.getItem(k)", 'ovryk.' + k) for k in DATA_KEYS}
            done = [s for s in json.loads(ls['sessions']) if s['status'] == 'completed']
            prev = [s for s in d['sessions'] if s['status'] == 'completed']
            new = [s for s in done if s['id'] not in {x['id'] for x in prev}]
            out['seance_terminee'] = snap_session(new[-1]) if new else None
            fc = json.loads(ls['forceCycles'])
            out['cycles_apres'] = {k: {'cycle': v['cycle_actif'], 'semaine': v['semaine_actuelle'], '1rm': v['one_rm_actuel'],
                                       'attente': v.get('en_attente_de_validation')} for k, v in fc.items()}
            out['routines_identiques'] = json.loads(ls['routines']) == DATA['routines']
        out['erreurs_js'] = errs
        ctx.close(); b.close()
    return out

def run_ajust(html):
    """Back Squat : Ajuster la charge (+2,5 kg puis un pourcentage), + Ajouter une série, toutes les séries validées, fin de séance.
    Les clics passent par le DOM (texte des boutons) pour ne pas dépendre de la mise en page."""
    out = {}
    with sync_playwright() as p:
        b = p.chromium.launch(); ctx, page, errs = launch(b, html, copy.deepcopy(DATA))
        page.click('.nav-btn[data-target="dashboard"]'); page.wait_for_timeout(300)
        page.click('#today-cta'); page.wait_for_timeout(900)
        jsclick = "(t) => { const b = [...document.querySelectorAll('.live-card.is-open button')].find(x => x.textContent.trim().toLowerCase().includes(t)); if (b) b.click(); return !!b; }"
        out['ouvre_ajuster'] = page.evaluate(jsclick, 'ajuster la charge'); page.wait_for_timeout(300)
        out['plus_2_5'] = page.evaluate(jsclick, '+2,5'); page.wait_for_timeout(300)
        out['pourcentages'] = page.locator('.haltero-percent-pill').count()
        out['apres_ajust'] = snap_session(json.loads(page.evaluate("() => localStorage.getItem('ovryk.sessions')")) and [s for s in json.loads(page.evaluate("() => localStorage.getItem('ovryk.sessions')")) if s['status'] == 'in_progress'][0])
        out['ajoute'] = page.evaluate(jsclick, 'ajouter une série'); page.wait_for_timeout(300)
        out['nb_series'] = len(snap_raw(page)[0]['sets'])
        out['chargement_par_cote'] = page.locator('text=Chargement par côté').count()
        for _ in range(40):
            if not page.evaluate("() => { const c = document.querySelector('.live-card.is-open button.live-set-circle.is-current'); if (c) c.click(); return !!c; }"): break
            page.wait_for_timeout(200)
        out['apres_validation'] = [[x.get('done') for x in e['sets']] for e in snap_raw(page)]
        page.click('#seance-finish-btn'); page.wait_for_timeout(300)
        if page.is_visible('#confirm-modal-confirm'): page.click('#confirm-modal-confirm'); page.wait_for_timeout(1000)
        ss = json.loads(page.evaluate("() => localStorage.getItem('ovryk.sessions')"))
        ids = {x['id'] for x in DATA['sessions']}
        new = [x for x in ss if x['id'] not in ids and x['status'] == 'completed']
        out['seance_terminee'] = snap_session(new[-1]) if new else None
        out['cycles_apres'] = {k: [v['cycle_actif'], v['semaine_actuelle'], v['one_rm_actuel']] for k, v in json.loads(page.evaluate("() => localStorage.getItem('ovryk.forceCycles')")).items()}
        out['erreurs_js'] = errs
        ctx.close(); b.close()
    return out

def run_test1rm(html, mode):
    """Back Squat en semaine de test : une tentative réussie, puis Valider mon 1RM (nouveau 1RM saisi) ou Garder mon 1RM actuel.
    Relevé : cycle, 1RM, historique du 1RM, cycle en attente, page de fin de cycle ouverte, mouvement tiré (graine fixe), séance terminée."""
    out = {}
    d = copy.deepcopy(DATA); d['forceCycles']['ex-back-squat']['semaine_actuelle'] = 7
    with sync_playwright() as p:
        b = p.chromium.launch(); ctx, page, errs = launch(b, html, d)
        page.click('.nav-btn[data-target="dashboard"]'); page.wait_for_timeout(300)
        page.click('#today-cta'); page.wait_for_timeout(900)
        if page.is_visible('#cycle-test-choice-modal-overlay'): page.locator('#cycle-test-choice-modal-overlay button').first.click(); page.wait_for_timeout(500)
        jsclick = "(t) => { const b = [...document.querySelectorAll('.live-card.is-open button')].find(x => x.textContent.trim().toLowerCase().includes(t) && !x.disabled); if (b) b.click(); return !!b; }"
        if mode == 'valider':
            out['ajoute'] = page.evaluate(jsclick, 'ajouter une tentative'); page.wait_for_timeout(300)
            out['reussie'] = page.evaluate(jsclick, 'réussie'); page.wait_for_timeout(300)
            page.evaluate("() => { const i = document.querySelector('.cycle-test-form .cycle-test-field-row input'); i.value = '115'; i.dispatchEvent(new Event('input', {bubbles: true})); i.dispatchEvent(new Event('change', {bubbles: true})); }")
            page.wait_for_timeout(200)
            out['valide'] = page.evaluate(jsclick, 'valider mon 1rm')
        else:
            out['garde'] = page.evaluate(jsclick, 'garder mon 1rm actuel')
        page.wait_for_timeout(1200)
        if page.is_visible('#confirm-modal-confirm'):
            out['confirmation'] = page.inner_text('#confirm-modal-message')[:160]
            page.click('#confirm-modal-confirm'); page.wait_for_timeout(1000)
        out['page_fin_cycle'] = page.is_visible('#cycle-end-page')
        out['carte_tirage'] = page.inner_text('#cycle-end-draw-card')[:80] if page.is_visible('#cycle-end-draw-card') else None
        fc = json.loads(page.evaluate("() => localStorage.getItem('ovryk.forceCycles')"))['ex-back-squat']
        out['cycle'] = {k: fc.get(k) for k in ['cycle_actif', 'semaine_actuelle', 'one_rm_actuel', 'en_attente_de_validation', 'prochain_cycle']}
        out['historique_1rm'] = [h['valeur'] for h in fc['historique_1rm']][-2:]
        ex = [e for e in json.loads(page.evaluate("() => localStorage.getItem('ovryk.exercises')")) if e['id'] == 'ex-back-squat'][0]
        out['1rm_exercice'] = ex.get('oneRepMax')
        out['erreurs_js'] = errs
        ctx.close(); b.close()
    return out

def sans_cycle_tire(r):
    """Le MOUVEMENT tiré (graine fixe) se compare ; le CYCLE tiré pour lui ne le peut pas : depuis v202 un mouvement d'une famille
    (Squat, Tirage, Épaulé, Arraché, Jeté, Développé) tire dans les cycles de sa famille (C21 à C36), avant dans C1 à C20, donc même graine
    et réserve différente. On retire donc du relevé le cycle tiré (prochain_cycle et la ligne cycle de la carte) et on le contrôle à part."""
    c = json.loads(json.dumps(r))
    tire = c['cycle'].pop('prochain_cycle', None)
    if c.get('carte_tirage'): c['carte_tirage'] = '\n'.join(c['carte_tirage'].split('\n')[:2])
    return c, tire
FAMILLE_SQUAT = ['C21', 'C22', 'C31']; ANCIEN = ['C%d' % i for i in range(1, 21)]
def reserve(html):
    import re
    m = re.search(r"APP_VERSION = 'v(\d+)'", Path(html).read_text(encoding='utf-8'))
    return FAMILLE_SQUAT if m and int(m.group(1)) >= 202 else ANCIEN

bad = 0
for mode in ('valider', 'garder'):
    ra = run_test1rm(A, mode); rb = run_test1rm(B, mode)
    ra_full, rb_full = ra, rb
    ra, tire_a = sans_cycle_tire(ra); rb, tire_b = sans_cycle_tire(rb)
    ok_pool = tire_a in reserve(A) and tire_b in reserve(B)
    print(('ok     ' if ok_pool else 'ECHEC  ') + 'Test 1RM, %s : cycle tiré pour le mouvement suivant (Zercher Squat, famille Squat) : %s, %s (réserve attendue : C21, C22, C31 depuis v202, sinon C1 à C20)' % (mode, tire_a, tire_b))
    if not ok_pool: bad += 1
    same = json.dumps(ra, sort_keys=True) == json.dumps(rb, sort_keys=True)
    print(('ok     ' if same else 'ECHEC  ') + 'Test 1RM, %s : relevés identiques avant et après (1RM %s, cycle en attente %s, page de fin %s)' % (mode, ra['cycle']['one_rm_actuel'], ra['cycle']['en_attente_de_validation'], ra['page_fin_cycle']))
    if not same:
        bad += 1
        for k in ra:
            if json.dumps(ra[k], sort_keys=True) != json.dumps(rb.get(k), sort_keys=True):
                print('   différence sur', k, '\n   avant :', json.dumps(ra[k])[:300], '\n   après :', json.dumps(rb.get(k))[:300])
    print('   %s' % json.dumps({k: ra[k] for k in ('cycle', 'historique_1rm', '1rm_exercice', 'carte_tirage')}, ensure_ascii=False)[:300])
ra = run_ajust(A); rb = run_ajust(B)
same = json.dumps(ra, sort_keys=True) == json.dumps(rb, sort_keys=True)
print(('ok     ' if same else 'ECHEC  ') + 'Back Squat avec Ajuster la charge et + Ajouter une série : %d séries, relevés identiques avant et après' % ra['nb_series'])
if not same:
    bad += 1
    for k in ra:
        if json.dumps(ra[k], sort_keys=True) != json.dumps(rb.get(k), sort_keys=True):
            print('   différence sur', k, '\n   avant :', json.dumps(ra[k])[:300], '\n   après :', json.dumps(rb.get(k))[:300])
print('   ajusté : %s ; boutons trouvés : %s %s %s' % ([x['kg'] for x in (ra['seance_terminee'] or [{'sets': []}])[0]['sets']], ra['ouvre_ajuster'], ra['plus_2_5'], ra['ajoute']))
for label, move, tw in [('Back Squat normal', 'Back Squat', False), ('Deadlift normal', 'Deadlift', False), ('Back Squat semaine de test', 'Back Squat', True)]:
    ra = run(A, move, tw); rb = run(B, move, tw)
    same = json.dumps(ra, sort_keys=True) == json.dumps(rb, sort_keys=True)
    n = len((ra.get('au_lancement') or [{}])[0].get('sets', []))
    print(('ok     ' if same else 'ECHEC  ') + '%s : %d séries au lancement, relevés identiques avant et après' % (label, n))
    if not same:
        bad += 1
        for k in ra:
            if json.dumps(ra[k], sort_keys=True) != json.dumps(rb.get(k), sort_keys=True):
                print('   différence sur', k, '\n   avant :', json.dumps(ra[k])[:300], '\n   après :', json.dumps(rb.get(k))[:300])
    if label.endswith('normal'):
        print('   séance terminée : %s' % (json.dumps([[s['kg'] for s in x['sets']] for x in (ra.get('seance_terminee') or [])])[:200]))
        print('   cycles après : %s' % json.dumps(ra.get('cycles_apres')))
    else:
        print('   test : formulaire %d, Garder mon 1RM %d' % (ra['formulaire_test'], ra['boutons']['garder_1rm']))
print('%d différence(s)' % bad)
sys.exit(1 if bad else 0)
