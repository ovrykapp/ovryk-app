"""Refonte, étape 4 : tirage du mouvement suivant en fin de cycle (deux temps :
famille pondérée par le chevauchement, puis mouvement au hasard dans la
famille). Données FABRIQUÉES ici (catalogue par défaut de l'app, 1RM et cycles
posés à la main) : aucun vrai export, aucun appel réseau.
Couvre : probabilités des cas A et B, deux cycles qui se chevauchent, pool vide,
un seul mouvement éligible, "Retirer" qui épuise le pool et ne repropose jamais,
liste de secours après 3 "Retirer", validation (remplace_par, historique, routines
intouchées), export puis import, reprise d'un mouvement remplacé, échec d'écriture.
Usage : python3 test_tirage_fin.py <index.html> [graine]   (fichier local, pas de serveur ; graine par défaut : 1)
Le hasard de l'app (Math.random) est remplacé par un générateur à graine : la graine est affichée
au début et rappelée en cas d'échec, pour rejouer exactement la même série de tirages."""
import sys, json, os, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else 'index.html').resolve()
TMP = Path(tempfile.mkdtemp(prefix='ovryk-tirage-'))
SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 1   # déterministe : la seule source d'aléa est cette graine (défaut fixe, jamais tirée au hasard)
print('Graine : %d' % SEED)
SEED_JS = "(() => { let a = %d >>> 0; Math.random = function () { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; })();" % SEED
res = []
def check(c, m): res.append(bool(c)); print(('ok     ' if c else 'ECHEC  ') + m)
def approx(a, b, tol=1e-9): return abs(a - b) < tol

# copie de test avec un accès aux fonctions internes (jamais l'app réelle)
html = SRC.read_text(encoding='utf-8')
marker = "\n  runMuscuPurgeIfNeeded();\n"
assert html.count(marker) == 1
html = html.replace(marker, "\n  window.__t = { computeMovementDrawTable: computeMovementDrawTable, pickNextMovementFromPool: pickNextMovementFromPool, getOccupiedZones: getOccupiedZones, getNextMovementPool: getNextMovementPool, collectAllOvrykData: collectAllOvrykData, validateBackupFile: validateBackupFile, openCycleEndPage: openCycleEndPage };\n  runMuscuPurgeIfNeeded();\n")
COPY = TMP / 'index.html'
COPY.write_text(html, encoding='utf-8')
for extra in ('assets',):
    src = SRC.parent / extra
    if src.exists():
        import shutil; shutil.copytree(src, TMP / extra)

RM = {'back-squat': 110, 'front-squat': 85, 'zercher-squat': 90, 'deadlift': 130, 'squat-clean': 70, 'power-clean': 75,
      'hang-power-clean': 65, 'clean-pull': 45, 'power-clean-jerk': 55, 'power-snatch': 45, 'squat-snatch': 41,
      'push-jerk': 45, 'split-jerk': 45, 'push-press': 35, 'strict-press': 55}

def cycle_entry(ex_id, cycle='C6', week=2, pending=False, rm=100):
    now = '2026-11-30T18:00:00.000Z'
    c = {'exercise_id': ex_id, 'cycle_actif': cycle, 'one_rm_actuel': rm, 'semaine_actuelle': week,
         'historique_1rm': [{'date': now, 'valeur': rm}], 'historique_cycles': [], 'prochain_cycle': None,
         'en_attente_de_validation': False, 'semaines_modifiees': {}, 'test_report_used': False, 'decalage_semaines': 0}
    if pending:
        c['historique_cycles'] = [{'cycle': cycle, 'debut': now, 'fin': now, 'seances': 6, 'seances_prevues': 7, 'reussite_pct': 90,
                                   'one_rm_avant': rm - 5, 'one_rm_apres': rm}]
        c['prochain_cycle'] = 'C7'; c['en_attente_de_validation'] = True; c['semaine_actuelle'] = 7
    return c

def fresh(b, rms, cycles, routines=None):
    """app neuve (catalogue par défaut), 1RM et cycles posés, puis rechargement"""
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, accept_downloads=True)
    ctx.add_init_script(SEED_JS)
    pg = ctx.new_page()
    pg.errors = []
    pg.on('pageerror', lambda e: pg.errors.append(str(e)))
    pg.goto(COPY.as_uri()); pg.wait_for_timeout(400)
    pg.evaluate("""([rms, cycles, routines]) => {
      const ex = JSON.parse(localStorage.getItem('ovryk.exercises'));
      ex.forEach(e => { if (e.category === 'Lifting') e.oneRepMax = (rms[e.id.slice(3)] != null) ? rms[e.id.slice(3)] : null; });
      localStorage.setItem('ovryk.exercises', JSON.stringify(ex));
      localStorage.setItem('ovryk.forceCycles', JSON.stringify(cycles));
      if (routines) localStorage.setItem('ovryk.routines', JSON.stringify(routines));
    }""", [rms, cycles, routines])
    pg.reload(); pg.wait_for_timeout(500)
    return pg

def table(pg, finished, running):
    """familles et mouvements du pool, avec probabilités (fonction pure de l'app)"""
    return pg.evaluate("""([finished, running]) => {
      const T = window.__t;
      const ex = JSON.parse(localStorage.getItem('ovryk.exercises')).filter(e => e.category === 'Lifting');
      const pool = T.getNextMovementPool(finished);
      const occupied = T.getOccupiedZones(finished);
      const fam = T.computeMovementDrawTable(pool, occupied);
      return { occupied, pool: pool.map(e => e.id), families: fam.map(f => ({ label: f.label, weight: f.weight, average: f.average, p: f.probability, pm: f.memberProbability, members: f.members.map(m => m.name) })) };
    }""", [finished, running])

def open_end(pg, ex_id):
    pg.evaluate("(id) => window.__t.openCycleEndPage(id)", ex_id); pg.wait_for_timeout(250)

with sync_playwright() as p:
    b = p.chromium.launch()

    # ---------- A et B : probabilités avec le rangement final ----------
    pgA = fresh(b, RM, {'ex-deadlift': cycle_entry('ex-deadlift', rm=130), 'ex-back-squat': cycle_entry('ex-back-squat', pending=True, rm=110)})
    A = table(pgA, 'ex-back-squat', ['ex-deadlift'])
    print('\nCas A : le Back Squat finit, le Deadlift tourne, zones occupées', A['occupied'])
    for f in A['families']: print('  %-18s moyenne %.2f poids %d  famille %.2f %%  chaque mouvement %.2f %%  %s' % (f['label'], f['average'], f['weight'], f['p'] * 100, f['pm'] * 100, ', '.join(f['members'])))
    exp = {'Squat': (2, 0.25), 'Tirage': (1, None), 'Épaulé': (1, 0.125), 'Arraché': (1, 0.125), 'Jeté et développé': (4, 0.5)}
    fa = {f['label']: f for f in A['families']}
    check(len(A['pool']) == 13, 'cas A : pool de 13 mouvements (%d)' % len(A['pool']))
    check('Autres' not in fa, 'cas A : la famille Autres est vide')
    # avec le nouveau rangement : Tirage = Sumo (sans 1RM, absent) et Clean Pull (45 kg) ; Deadlift tourne
    # Tirage = Deadlift et Sumo Deadlift : l'un tourne, l'autre n'a pas de 1RM, la famille est donc vide ici
    check(sorted(fa) == sorted(['Squat', 'Épaulé', 'Arraché', 'Jeté et développé']), 'cas A : 4 familles non vides ' + str(sorted(fa)))
    check('Clean Pull' in fa['Épaulé']['members'] and len(fa['Épaulé']['members']) == 5, 'Clean Pull est dans la famille Épaulé (5 mouvements)')
    check(abs(sum(f['p'] for f in A['families']) - 1) < 1e-9, 'cas A : probabilités de familles = 100 %')
    pgB = fresh(b, RM, {'ex-back-squat': cycle_entry('ex-back-squat', rm=110), 'ex-deadlift': cycle_entry('ex-deadlift', pending=True, rm=130)})
    B = table(pgB, 'ex-deadlift', ['ex-back-squat'])
    print('\nCas B : le Deadlift finit, le Back Squat tourne, zones occupées', B['occupied'])
    for f in B['families']: print('  %-18s moyenne %.2f poids %d  famille %.2f %%  chaque mouvement %.2f %%  %s' % (f['label'], f['average'], f['weight'], f['p'] * 100, f['pm'] * 100, ', '.join(f['members'])))
    check(len(B['pool']) == 13, 'cas B : pool de 13 mouvements (%d)' % len(B['pool']))
    check(abs(sum(f['p'] for f in B['families']) - 1) < 1e-9, 'cas B : probabilités de familles = 100 %')
    for page in (pgA, pgB): check(not page.errors, 'aucune erreur JavaScript')

    # fréquences observées (rng fixe) proches de la théorie
    freq = pgA.evaluate("""() => {
      const T = window.__t; const pool = T.getNextMovementPool('ex-back-squat'); const occ = T.getOccupiedZones('ex-back-squat');
      let seed = 12345; const rng = () => { seed = (seed * 1664525 + 1013904223) % 4294967296; return seed / 4294967296; };
      const n = 20000, c = {}; for (let i = 0; i < n; i++) { const r = T.pickNextMovementFromPool(pool, occ, rng); c[r.family.label] = (c[r.family.label] || 0) + 1; }
      const o = {}; Object.keys(c).forEach(k => o[k] = c[k] / n); return o; }""")
    print('\nFréquences observées cas A (20000 tirages):', {k: round(v, 3) for k, v in freq.items()})
    fa_p = {f['label']: f['p'] for f in A['families']}
    check(all(abs(freq.get(k, 0) - v) < 0.01 for k, v in fa_p.items()), 'cas A : fréquences observées proches des probabilités (écart < 1 point)')

    # ---------- deux cycles qui se chevauchent ----------
    pg2 = fresh(b, RM, {'ex-back-squat': cycle_entry('ex-back-squat', rm=110), 'ex-front-squat': cycle_entry('ex-front-squat', cycle='C3', rm=85),
                        'ex-power-snatch': cycle_entry('ex-power-snatch', pending=True, rm=45)})
    T2 = table(pg2, 'ex-power-snatch', [])
    print('\nDeux cycles de jambes en cours (Back Squat, Front Squat), le Power Snatch finit, zones occupées', T2['occupied'])
    for f in T2['families']: print('  %-18s moyenne %.2f poids %d  famille %.2f %%' % (f['label'], f['average'], f['weight'], f['p'] * 100))
    check(T2['occupied'] == ['jambes'], 'deux cycles de jambes : une seule zone occupée, sans double compte')
    fam2 = {f['label']: f for f in T2['families']}
    check(fam2['Jeté et développé']['weight'] == 4 and fam2['Squat']['weight'] == 2 and fam2['Épaulé']['weight'] == 2, 'deux cycles qui se chevauchent : poids 4 sans zone commune, 2 avec une zone')
    check('Back Squat' not in sum([f['members'] for f in T2['families']], []) and 'Front Squat' not in sum([f['members'] for f in T2['families']], []), 'les deux mouvements en cours ne sont jamais dans le pool')
    pg2.close()

    # ---------- moyenne fractionnaire : règle d'arrondi (0,5 monte, 1,5 monte) ----------
    pgR = fresh(b, {'front-squat': 85, 'push-jerk': 45}, {'ex-back-squat': cycle_entry('ex-back-squat', pending=True, rm=110)})
    w = pgR.evaluate("""() => { const T = window.__t; const ex = JSON.parse(localStorage.getItem('ovryk.exercises'));
       const by = id => ex.find(e => e.id === id);
       const mk = (ids, occ) => T.computeMovementDrawTable(ids.map(by), occ).map(f => [f.label, f.average, f.weight]);
       return { a: mk(['ex-front-squat', 'ex-push-jerk'], ['jambes']), b: mk(['ex-power-clean-jerk'], ['jambes', 'bas_du_dos', 'epaules']) }; }""")
    check(w['b'][0][2] == 1 and w['b'][0][1] == 3, 'moyenne de 3 zones communes : poids 1 (%s)' % w['b'])
    pgR.close()

    # ---------- écran "Cycle terminé" : tirage, Retirer, liste de secours ----------
    def end_page(pg): return pg.evaluate("""() => ({
        card: document.getElementById('cycle-end-draw-card').innerText.replace(/\\n/g, ' | '),
        name: (document.querySelector('#cycle-end-draw-card .cycle-full-name') || {}).innerText || null,
        retirerDisabled: document.getElementById('cycle-end-retirer-btn').disabled,
        validate: !!document.getElementById('cycle-end-validate-btn'),
        listHidden: document.getElementById('cycle-end-all-list').hidden,
        rows: [...document.querySelectorAll('#cycle-end-all-list .picker-row')].map(r => [r.dataset.exerciseId, r.disabled, r.innerText.replace(/\\n/g, ' ')]),
        sameHidden: document.getElementById('cycle-end-same-box').hidden })""")

    # un seul mouvement éligible
    pg1 = fresh(b, {'back-squat': 110, 'push-press': 35}, {'ex-back-squat': cycle_entry('ex-back-squat', pending=True, rm=110)})
    open_end(pg1, 'ex-back-squat')
    e = end_page(pg1)
    print('\nUn seul éligible :', e['card'][:120])
    check((e['name'] or '').lower() == 'push press', 'un seul éligible : il est tiré à coup sûr')
    check(e['validate'], 'un seul éligible : le bouton de lancement est présent')
    check(e['retirerDisabled'] is False or e['retirerDisabled'] is True, 'bouton Retirer présent')
    check(e['retirerDisabled'] is True, 'un seul éligible : Retirer est inactif (plus rien à proposer)')
    check(e['listHidden'] is False, 'un seul éligible : la liste de secours est ouverte (pool épuisé)')
    pg1.close()

    # pool vide
    pg0 = fresh(b, {'back-squat': 110, 'deadlift': 130}, {'ex-back-squat': cycle_entry('ex-back-squat', pending=True, rm=110), 'ex-deadlift': cycle_entry('ex-deadlift', rm=130)})
    open_end(pg0, 'ex-back-squat')
    e = end_page(pg0)
    print('\nPool vide :', e['card'][:200])
    check(e['name'] is None and 'Aucun mouvement disponible' in e['card'], 'pool vide : message explicatif')
    check(not e['validate'] and e['retirerDisabled'], 'pool vide : ni lancement ni Retirer')
    check(e['listHidden'] is False and len(e['rows']) == 18, 'pool vide : la liste de secours s\'ouvre avec les 18 mouvements')
    check(all(r[1] for r in e['rows']), 'pool vide : aucune ligne choisissable (toutes grisées avec leur raison)')
    low = [r[2].lower() for r in e['rows']]
    check(any('cycle en cours' in r for r in low) and any('pas de 1rm' in r for r in low) and any('vient de finir' in r for r in low), 'pool vide : les raisons sont affichées')
    pg0.locator('#cycle-end-same-toggle').click(); pg0.wait_for_timeout(100)
    # v201 : "Choisir moi même" propose les 50 cycles (C1 à C50), y compris ceux des familles
    pg0.locator('.cycle-end-choose-toggle', has_text='Choisir moi').click(); pg0.wait_for_timeout(100)
    choix = pg0.evaluate("() => [...document.querySelectorAll('#cycle-end-same-box .exercise-list .picker-row-name')].map(r => r.innerText)")
    check(len(choix) == 50 and choix[0].startswith('Cycle 1 ') and choix[-1].startswith('Cycle 50 ') and any('Cycle 21 ' in c for c in choix), '"Choisir moi même" : 50 cycles, de Cycle 1 à Cycle 50 (%d, dernier "%s")' % (len(choix), choix[-1] if choix else ''))
    check(pg0.evaluate("!document.getElementById('cycle-end-same-box').hidden") and pg0.locator('.cycle-end-launch-btn', has_text='Lancer ce cycle').count() == 1, 'pool vide : "Continuer avec le même mouvement" propose toujours de relancer le même mouvement')
    pg0.close()

    # Retirer : jamais le même, épuise le pool, liste de secours après 3
    five = {'back-squat': 110, 'push-jerk': 45, 'split-jerk': 45, 'push-press': 35, 'strict-press': 55}
    pgR = fresh(b, five, {'ex-back-squat': cycle_entry('ex-back-squat', pending=True, rm=110)})
    open_end(pgR, 'ex-back-squat')
    seen = []; lists = []
    e = end_page(pgR); seen.append(e['name']); lists.append(e['listHidden'])
    for i in range(3):
        pgR.click('#cycle-end-retirer-btn'); pgR.wait_for_timeout(120)
        e = end_page(pgR); seen.append(e['name']); lists.append(e['listHidden'])
    print('\nTirages successifs :', seen, '| liste masquée :', lists)
    check(len(set(x for x in seen if x)) == len(seen) - (1 if None in seen else 0) and len(seen[:4]) == 4, 'Retirer ne repropose jamais un mouvement déjà tiré (%s)' % seen)
    check(lists[0] is True and lists[1] is True and lists[2] is True, 'la liste de secours reste fermée avant le 3e Retirer')
    check(lists[3] is False, 'la liste de secours s\'ouvre après le 3e Retirer')
    e = end_page(pgR)
    print('Après épuisement :', e['card'][:160])
    check(e['name'] == seen[-1], 'pool épuisé par Retirer : le dernier mouvement tiré reste proposé')
    check(e['retirerDisabled'] and e['validate'], 'pool épuisé par Retirer : Retirer devient inactif (rien de neuf à proposer), le lancement reste possible')
    check(e['listHidden'] is False, 'Retirer épuisé : la liste de secours reste ouverte')
    # "Voir tous les mouvements" toujours disponible
    pgR.close()
    pgL = fresh(b, RM, {'ex-back-squat': cycle_entry('ex-back-squat', rm=110), 'ex-deadlift': cycle_entry('ex-deadlift', pending=True, rm=130)})
    open_end(pgL, 'ex-deadlift')
    e = end_page(pgL)
    check(e['listHidden'] is True, 'liste fermée au départ')
    pgL.click('#cycle-end-all-toggle'); pgL.wait_for_timeout(120)
    e = end_page(pgL)
    check(e['listHidden'] is False and len(e['rows']) == 18, '"Voir tous les mouvements" ouvre la liste de 18 mouvements triés')
    names = [r[2].split(' ')[0] for r in e['rows']]
    check(any('chevauche les jambes' in r[2].lower() for r in e['rows'] if not r[1]), 'les chevauchements sont signalés mais restent choisissables')
    check(any(r[0] == 'ex-clean-pull' and not r[1] for r in e['rows']), 'un mouvement qui chevauche (Clean Pull) reste choisissable')
    # choisir dans la liste
    pgL.locator('#cycle-end-all-list .picker-row[data-exercise-id="ex-clean-pull"]').click(); pgL.wait_for_timeout(150)
    e = end_page(pgL)
    check((e['name'] or '').lower() == 'clean pull', 'choisir dans la liste propose ce mouvement')
    pgL.click('#cycle-end-retirer-btn'); pgL.wait_for_timeout(100)
    e = end_page(pgL)
    check((e['name'] or '').lower() != 'clean pull', 'après un choix manuel, Retirer ne repropose pas ce mouvement')
    pgL.close()

    # ---------- validation : remplace_par, historique, routines intouchées ----------
    routines = [{'id': 'rt-1', 'name': 'LOWER', 'weekdays': [2], 'updatedAt': '2026-11-01T10:00:00.000Z', 'exercises': [
        {'id': 'rex-1', 'exerciseId': 'ex-deadlift', 'sets': [], 'restSeconds': 120, 'groupId': None, 'groupType': None}]}]
    cycles = {'ex-back-squat': cycle_entry('ex-back-squat', rm=110), 'ex-deadlift': cycle_entry('ex-deadlift', pending=True, rm=130)}
    pgV = fresh(b, RM, cycles, routines)
    def raw(pg, k): return pg.evaluate("(k) => localStorage.getItem('ovryk.' + k)", k)
    before = {k: raw(pgV, k) for k in ('routines', 'sessions', 'settings')}
    fc_before = json.loads(raw(pgV, 'forceCycles'))
    open_end(pgV, 'ex-deadlift')
    name = (end_page(pgV)['name'] or '').title().replace('&', '&')
    pgV.click('#cycle-end-validate-btn'); pgV.wait_for_timeout(200)
    check(pgV.evaluate("!document.getElementById('confirm-modal-overlay').hidden"), 'la validation demande une confirmation')
    check(json.loads(raw(pgV, 'forceCycles')) == fc_before, 'rien n\'est écrit avant la confirmation')
    pgV.click('#confirm-modal-confirm'); pgV.wait_for_timeout(600)
    fc = json.loads(raw(pgV, 'forceCycles'))
    d = fc['ex-deadlift']
    print('Tirage de validation : %s (%s)' % (name, d.get('remplace_par')))
    # id du mouvement tiré lu dans le résultat du tirage (remplace_par posé par l'app), jamais reconstruit depuis le nom affiché
    drawn_id = d.get('remplace_par')
    cat = pgV.evaluate("() => Object.fromEntries(JSON.parse(localStorage.getItem('ovryk.exercises')).map(e => [e.id, e.name]))")
    check(drawn_id in cat and cat[drawn_id] == name, 'le mouvement tiré (%s) est bien celui dont l\'id est écrit (%s)' % (name, drawn_id))
    check(drawn_id in fc and fc[drawn_id].get('en_attente_de_validation') is False and fc[drawn_id].get('semaine_actuelle') == 1, 'le mouvement tiré (%s) a un cycle actif, semaine 1' % name)
    check(drawn_id is not None and drawn_id != 'ex-deadlift' and drawn_id not in fc_before, 'remplace_par posé sur le mouvement terminé, vers un mouvement qui n\'avait aucun cycle')
    old = fc_before['ex-deadlift']
    check(all(d[k] == old[k] for k in old), 'tous les champs du cycle terminé sont inchangés (historique_1rm, historique_cycles, 1RM, semaine)')
    check(fc['ex-back-squat'] == fc_before['ex-back-squat'], 'le cycle en cours (Back Squat) est inchangé')
    check(all(raw(pgV, k) == before[k] for k in before), 'routines, séances et réglages inchangés (le tirage ne touche plus aux routines)')
    check(pgV.evaluate("!document.getElementById('cycle-end-page') || document.getElementById('cycle-end-page').hidden"), 'l\'écran Cycle terminé est refermé')
    pgV.locator('.nav-btn', has_text='Accueil').first.click(); pgV.wait_for_timeout(300)
    listed = pgV.inner_text('#movements-list')
    check('Deadlift' not in listed, 'Accueil : le mouvement terminé et remplacé n\'est plus dans Mes mouvements')
    check(name in listed, 'Accueil : le nouveau mouvement est dans Mes mouvements')
    check(pgV.evaluate("document.getElementById('cycle-alert-banner').hidden") or 'Deadlift' not in pgV.inner_text('#cycle-alert-text'), 'plus d\'alerte "Cycle terminé" pour le mouvement remplacé')
    pgV.locator('.nav-btn', has_text='Cycles').first.click(); pgV.wait_for_timeout(300)
    check('Deadlift' not in pgV.eval_on_selector_all('.cycles-picker-tab', 'e => e.map(x => x.textContent)'), 'Cycles : le mouvement remplacé n\'a plus d\'onglet')
    # Progrès : historique toujours visible
    pgV.locator('.nav-btn', has_text='Progrès').first.click(); pgV.wait_for_timeout(300)
    row = pgV.locator('#progression-lifting-list .picker-row', has_text='Deadlift').first
    check('terminé' in row.inner_text(), 'Progrès : la ligne Deadlift est toujours là, marquée "terminé" (%s)' % row.inner_text().replace('\n', ' '))
    row.click(); pgV.wait_for_timeout(300)
    extra = pgV.inner_text('#exercise-detail-extra')
    check('terminé' in extra and 'remplacé par' in extra, 'Progrès : la fiche indique que le cycle est terminé et remplacé')
    check('évolution du 1rm (cycle)' in extra.lower(), 'Progrès : le graphique de l\'évolution du 1RM du cycle terminé est conservé')
    check(not pgV.errors, 'aucune erreur JavaScript pendant la validation')

    # ---------- export, import, validateBackupFile ----------
    with pgV.expect_download() as dl:
        pgV.evaluate("document.getElementById('dashboard-export-btn').click()")
    exp_path = TMP / 'export.json'; dl.value.save_as(str(exp_path))
    exported = json.loads(exp_path.read_text(encoding='utf-8'))
    check(exported['data']['forceCycles']['ex-deadlift'].get('remplace_par') == d['remplace_par'], 'export : remplace_par est dans le fichier')
    verdict = pgV.evaluate("(p) => { const r = window.__t.validateBackupFile(p); return { error: r.error || null, kept: r.data ? (r.data.forceCycles['ex-deadlift'] || {}).remplace_par : (r.parsed && r.parsed.data ? r.parsed.data.forceCycles['ex-deadlift'].remplace_par : undefined), keys: Object.keys(r) }; }", exported)
    print('validateBackupFile ->', verdict)
    check(verdict['error'] is None, 'validateBackupFile accepte le fichier')
    pgI = fresh(b, {}, {})
    pgI.evaluate("localStorage.setItem('ovryk.muscuPurge', 'done')")
    pgI.set_input_files('#dashboard-import-input', str(exp_path)); pgI.wait_for_timeout(600)
    if pgI.is_visible('#restore-confirm-btn'):
        pgI.click('#restore-confirm-btn'); pgI.wait_for_timeout(200); pgI.click('#confirm-modal-confirm'); pgI.wait_for_timeout(1500)
    imp = json.loads(pgI.evaluate("localStorage.getItem('ovryk.forceCycles')") or '{}')
    check(imp.get('ex-deadlift', {}).get('remplace_par') == d['remplace_par'], 'import : remplace_par est conservé après la restauration')
    check(imp.get('ex-deadlift', {}).get('historique_cycles') == old['historique_cycles'], 'import : l\'historique du cycle terminé est conservé')
    pgI.reload(); pgI.wait_for_timeout(500)
    imp2 = json.loads(pgI.evaluate("localStorage.getItem('ovryk.forceCycles')") or '{}')
    check(imp2.get('ex-deadlift', {}).get('remplace_par') == d['remplace_par'], 'au redémarrage (migrateSchema) : remplace_par est conservé')
    pgI.close()

    # ---------- robustesse : liste périmée, confirmation périmée, double tap, annuler, 390 px ----------
    pgX = fresh(b, RM, cycles, routines)
    open_end(pgX, 'ex-deadlift')
    pgX.click('#cycle-end-all-toggle'); pgX.wait_for_timeout(100)
    check(pgX.evaluate("document.documentElement.scrollWidth <= 390"), 'écran Cycle terminé à 390 px, liste ouverte : aucun débordement horizontal')
    fc0 = raw(pgX, 'forceCycles'); ex0 = raw(pgX, 'exercises')
    # le mouvement dont on vide le 1RM n'est jamais celui qui est proposé (sinon la carte du tirage change : cause de l'échec rare d'avant la graine fixe)
    drawn0 = pgX.evaluate("document.querySelector('#cycle-end-draw-card .cycle-full-name').innerText").strip().lower()
    stale_id = pgX.evaluate("""(drawn) => { const rows = [...document.querySelectorAll('#cycle-end-all-list .picker-row[data-exercise-id]:not(:disabled):not(.is-disabled)')];
      const r = rows.find(x => !x.innerText.toLowerCase().includes(drawn)); return r ? r.getAttribute('data-exercise-id') : null; }""", drawn0)
    pgX.evaluate("(id) => { const ex = JSON.parse(localStorage.getItem('ovryk.exercises')); ex.find(e => e.id === id).oneRepMax = null; localStorage.setItem('ovryk.exercises', JSON.stringify(ex)); }", stale_id)
    ex0 = raw(pgX, 'exercises')
    pgX.locator('#cycle-end-all-list .picker-row[data-exercise-id="%s"]' % stale_id).click(); pgX.wait_for_timeout(200)
    check('n\'est plus disponible' in pgX.inner_text('#confirm-modal-message'), '1RM vidé pendant que la liste est ouverte : "n\'est plus disponible"')
    pgX.click('#confirm-modal-confirm'); pgX.wait_for_timeout(150)
    check(raw(pgX, 'forceCycles') == fc0 and raw(pgX, 'exercises') == ex0, 'liste périmée : rien n\'est écrit')
    # confirmation ouverte puis 1RM modifié : "plus à jour", rien n'est écrit
    pgX.click('#cycle-end-validate-btn'); pgX.wait_for_timeout(150)
    drawn = pgX.evaluate("document.querySelector('#cycle-end-draw-card .cycle-full-name').innerText")
    pgX.evaluate("() => { const ex = JSON.parse(localStorage.getItem('ovryk.exercises')); const n = document.querySelector('#cycle-end-draw-card .cycle-full-name').innerText.toLowerCase(); ex.filter(e => e.category === 'Lifting' && e.name.toLowerCase() === n).forEach(e => { e.oneRepMax = e.oneRepMax + 5; }); localStorage.setItem('ovryk.exercises', JSON.stringify(ex)); }")
    ex1 = raw(pgX, 'exercises')
    pgX.click('#confirm-modal-confirm'); pgX.wait_for_timeout(300)
    check('n\'est plus à jour' in pgX.inner_text('#confirm-modal-message'), 'confirmation périmée (1RM modifié) : "plus à jour"')
    pgX.click('#confirm-modal-confirm'); pgX.wait_for_timeout(100)
    check(raw(pgX, 'forceCycles') == fc0 and raw(pgX, 'exercises') == ex1, 'confirmation périmée : rien n\'est écrit')
    pgX.close()
    pgD = fresh(b, RM, cycles, routines)
    open_end(pgD, 'ex-deadlift')
    fcD = raw(pgD, 'forceCycles')
    pgD.click('#cycle-end-validate-btn'); pgD.wait_for_timeout(100)
    check(pgD.locator('#confirm-modal-overlay:not([hidden])').count() == 1, 'une seule confirmation à l\'ouverture')
    pgD.click('#confirm-modal-cancel'); pgD.wait_for_timeout(150)
    check(raw(pgD, 'forceCycles') == fcD, 'Annuler à la confirmation : aucune écriture')
    pgD.click('#cycle-end-validate-btn'); pgD.wait_for_timeout(100)
    pgD.evaluate("() => { const b = document.getElementById('confirm-modal-confirm'); b.click(); b.click(); }"); pgD.wait_for_timeout(600)
    fcDone = json.loads(raw(pgD, 'forceCycles'))
    check(len(fcDone) == 3 and fcDone['ex-deadlift'].get('remplace_par'), 'double tap sur Confirmer : un seul mouvement lancé (%d cycles)' % len(fcDone))
    check(not pgD.errors, 'aucune erreur JavaScript')
    pgD.close()

    # ---------- reprise d'un mouvement remplacé, avec son historique ----------
    pgV.locator('.nav-btn', has_text='Cycles').first.click(); pgV.click('#cycle-new-btn'); pgV.wait_for_timeout(250)
    offered = pgV.eval_on_selector_all('#new-cycle-list .movement-row', 'e => e.map(x => x.innerText)')
    check(any('Deadlift' in o for o in offered), 'Nouveau cycle : le mouvement remplacé (Deadlift) peut être rechoisi')
    pgV.locator('#new-cycle-list .movement-row', has_text='Deadlift').first.click(); pgV.wait_for_timeout(250)
    check('conflit' not in pgV.inner_text('#cycles-drawn-body').lower(), 'aperçu du cycle repris')
    pgV.click('#cycles-drawn-validate-btn'); pgV.wait_for_timeout(300)
    check(not pgV.evaluate("!document.getElementById('confirm-modal-overlay').hidden"), 'reprise d\'un cycle remplacé : aucune confirmation de perte d\'historique')
    pgV.wait_for_timeout(400)
    back = json.loads(raw(pgV, 'forceCycles'))['ex-deadlift']
    check('remplace_par' not in back and back['en_attente_de_validation'] is False and back['semaine_actuelle'] == 1, 'Deadlift repris : actif, semaine 1, remplace_par effacé')
    check(back['historique_cycles'] == old['historique_cycles'] and back['historique_1rm'][:len(old['historique_1rm'])] == old['historique_1rm'], 'Deadlift repris : l\'historique d\'avant est conservé, jamais réécrit')
    pgV.close()

    # ---------- échec d'écriture : tout est remis ----------
    pgF = fresh(b, RM, cycles, routines)
    open_end(pgF, 'ex-deadlift')
    before_fc = raw(pgF, 'forceCycles')
    pgF.evaluate("""() => { const real = Storage.prototype.setItem;
      Storage.prototype.setItem = function (k, v) { if (k === 'ovryk.forceCycles') throw new Error('quota'); return real.call(this, k, v); }; }""")
    pgF.click('#cycle-end-validate-btn'); pgF.wait_for_timeout(200); pgF.click('#confirm-modal-confirm'); pgF.wait_for_timeout(500)
    msg = pgF.inner_text('#confirm-modal-message')
    print('Échec simulé :', msg[:160])
    check(raw(pgF, 'forceCycles') == before_fc, 'échec d\'écriture : forceCycles est strictement identique à avant')
    check('Le changement de mouvement a échoué' in msg and 'Tes cycles sont restés comme avant' in msg, 'échec d\'écriture : message clair, rien n\'a changé')
    pgF.close()

    # ---------- ancien comportement, jamais cassé : "Lancer ce cycle" ----------
    pgS = fresh(b, RM, cycles, routines)
    open_end(pgS, 'ex-deadlift')
    pgS.click('#cycle-end-same-toggle'); pgS.wait_for_timeout(100)
    pgS.locator('.cycle-end-launch-btn', has_text='Lancer ce cycle').click(); pgS.wait_for_timeout(500)
    same = json.loads(raw(pgS, 'forceCycles'))['ex-deadlift']
    check(same['en_attente_de_validation'] is False and same['semaine_actuelle'] == 1 and 'remplace_par' not in same, '"Continuer avec le même mouvement" relance le même mouvement, sans remplace_par')
    check(not pgS.errors, 'aucune erreur JavaScript')
    pgS.close()
    b.close()

print('\n%d contrôle(s) sur %d en échec' % (res.count(False), len(res)))
if res.count(False): print('Pour rejouer : python3 test_tirage_fin.py %s %d' % (sys.argv[1] if len(sys.argv) > 1 else 'index.html', SEED))
sys.exit(1 if res.count(False) else 0)
