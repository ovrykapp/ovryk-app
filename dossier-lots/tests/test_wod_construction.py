"""Lot 20, A-1 : outil de construction du catalogue WOD, sur le programme FICTIF des tests.
Données inventées (dossier-lots/tests/fixtures/wod-fictif.programme.txt) : aucune programmation réelle.
Couvre : périmètre (pre, post, skill, force, accessoire), partner, plusieurs parties, mouvement inconnu
refusé, mouvement exclu, doublon, plus de 30 min, table de remplacement (ratio et charge), perte du nom,
liste blanche des clés, aucune date ni texte libre, écriture et lecture refusées hors du dossier autorisé,
catalogue identique au catalogue fictif de référence, validé par la fonction de l'import.
Usage : python3 test_wod_construction.py   (depuis n'importe où)"""
import json, os, re, shutil, subprocess, sys, tempfile

RACINE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUTIL = os.environ.get('OVRYK_WOD_OUTIL') or os.path.join(RACINE, 'outils', 'construire-catalogue-wod.js')   # LOT-25 : copie mutée (mutations)
FIX = os.path.join(RACINE, 'dossier-lots', 'tests', 'fixtures')
res = []
def check(c, m): res.append(bool(c)); print(('ok     ' if c else 'ECHEC  ') + m)

def lancer(entree, sortie, env_dossier):
    env = dict(os.environ)
    if env_dossier is None: env.pop('OVRYK_WOD_DOSSIER', None)
    else: env['OVRYK_WOD_DOSSIER'] = env_dossier
    p = subprocess.run(['node', OUTIL, entree, sortie], capture_output=True, text=True, env=env)
    return p.returncode, p.stdout + p.stderr

tmp = tempfile.mkdtemp(prefix='ovryk-wod-')
try:
    prog = os.path.join(tmp, 'wod-fictif.programme.txt')
    shutil.copy(os.path.join(FIX, 'wod-fictif.programme.txt'), prog)
    sortie = os.path.join(tmp, 'catalogue-wod-test.json')
    code, out = lancer(prog, sortie, tmp)
    check(code == 0 and os.path.exists(sortie), 'construction sur le programme fictif (code %d)' % code)
    texte = open(sortie, encoding='utf-8').read()
    cat = json.loads(texte)
    W = cat['wods']

    # rapport : uniquement des comptes
    check('entrées du fichier : 28' in out and 'WODs gardés : 15' in out, 'rapport : 28 entrées, 15 WODs gardés')
    check('"pre ou post workout":2' in out and '"skill work":1' in out and '"série de force":1' in out and '"accessoire":1' in out,
          'hors périmètre : pre et post, skill, force, accessoire')
    for motif in ('partner, team, synchro ou relais', 'plusieurs parties', 'mouvement hors bibliothèque',
                  'mouvement exclu : bench press', 'doublon', 'plus de 30 minutes'):
        check('"%s":1' % motif in out, 'écarté et compté : ' + motif)
    check('zorbing' not in out and 'Salle Imaginaire' not in out and 'commentaire' not in out, 'le rapport ne contient aucun texte du programme')
    check('perdent leur nom : 1' in out, 'rapport : 1 WOD nommé perd son nom')

    # liste blanche des clés et aucune chaîne libre
    CLES_W = {'id', 'nom', 'categorie', 'format', 'type', 'rounds', 'minutes', 'intervalle', 'horloge', 'repos', 'cap', 'echelle', 'creneaux'}
    CLES_C = {'mouvement', 'quantite', 'unite', 'kg', 'station', 'repos'}
    check(set(cat.keys()) == {'version', 'wods'} and cat['version'] == 1, 'premier niveau : version 1 et wods seulement')
    check(all(set(w) <= CLES_W for w in W) and all(set(c) <= CLES_C for w in W for c in w['creneaux']), 'liste blanche des clés respectée')
    biblio = subprocess.run(['node', '-e', "require(process.argv[1]);process.stdout.write(JSON.stringify(globalThis.OVRYK_WOD_BIBLIOTHEQUE.mouvements.map(m=>m.nom)))",
                             os.path.join(RACINE, 'data', 'wod-bibliotheque.js')], capture_output=True, text=True).stdout
    noms_bib = set(json.loads(biblio))
    chaines = []
    def collecte(o, cle=None):
        if isinstance(o, dict): [collecte(v, k) for k, v in o.items()]
        elif isinstance(o, list): [collecte(v, cle) for v in o]
        elif isinstance(o, str): chaines.append((cle, o))
    collecte(cat)
    autorise = {'categorie': {'wod', 'competitor', 'nomme', 'competition'}, 'format': {'for_time', 'amrap', 'emom', 'every_x'},
                'unite': {'reps', 'm', 'cal', 's'}, 'quantite': {'max', 'echelle'}}
    libres = [(k, v) for k, v in chaines if not (k == 'id' and re.match(r'^w\d{4}$', v)) and not (k == 'mouvement' and v in noms_bib)
              and not (k in autorise and v in autorise[k]) and not (k == 'type') and not (k == 'nom')]
    check(not libres, 'aucune chaîne hors liste blanche (%s)' % libres[:3])
    check(all(c['mouvement'] in noms_bib for w in W for c in w['creneaux'] if 'mouvement' in c), 'tous les mouvements existent exactement dans la bibliothèque')
    check(not re.search(r'\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4}', texte), 'aucune date')
    check('Imaginaire' not in texte and 'Programmation' not in texte and 'commentaire' not in texte and 'partner' not in texte.lower(), 'aucun texte libre du programme')
    noms = sorted(w['nom'] for w in W if 'nom' in w)
    check(noms == ['Essai Alpha', 'Essai Charlie', 'Open 99.1'], 'noms gardés : nommés sans remplacement et compétition (%s)' % noms)
    check(not any(w.get('nom') == 'Essai Bravo' for w in W), 'un WOD nommé dont un mouvement est remplacé perd son nom')

    def wod(pred): return next((w for w in W if pred(w)), None)
    def cr(w, nom): return [c for c in w['creneaux'] if c.get('mouvement') == nom]
    bravo = wod(lambda w: w['type'] == 'rounds' and w.get('rounds') == 3 and cr(w, 'Power clean'))
    check(bravo and cr(bravo, 'Traction')[0]['quantite'] == 6 and bravo['categorie'] == 'wod', 'muscle-up : 2 deviennent 6 tractions')
    w5 = wod(lambda w: cr(w, 'Thruster à un haltère'))
    check(w5 and cr(w5, 'Thruster à un haltère')[0] == {'mouvement': 'Thruster à un haltère', 'quantite': 20, 'unite': 'reps', 'kg': 10}, 'wall ball : thruster à un haltère de 10 kg, 1 pour 1')
    check(w5 and cr(w5, 'Air squat')[0]['quantite'] == 12, 'walking lunge sans charge : air squat, 1 pas pour 1')
    check(w5 and cr(w5, 'Goblet squat')[0] == {'mouvement': 'Goblet squat', 'quantite': 5, 'unite': 'reps', 'kg': 22.5}, 'walking lunge avec charge : goblet squat, 2 pas pour 1, charge prévue')
    w7 = wod(lambda w: cr(w, 'Corde à sauter'))
    check(w7 and cr(w7, 'Course')[0]['quantite'] == 120 and cr(w7, 'Course')[0]['unite'] == 'm', 'shuttle run : 8 navettes deviennent 120 m de course')
    check(w7 and cr(w7, 'Corde à sauter')[0]['quantite'] == 100, 'double-under : 50 deviennent 100 sauts')
    check(w7 and [c['quantite'] for c in cr(w7, 'Pompe')] == [20, 15], 'HSPU 10 donnent 20 pompes, wall walk 5 donnent 15 pompes')
    w8 = wod(lambda w: w['format'] == 'emom' and w['type'] == 'stations')
    check(w8 and w8['minutes'] == 12 and cr(w8, 'V-up') and cr(w8, 'Genoux aux coudes') and all('station' in c for c in w8['creneaux']),
          'EMOM : toes-to-bar devient V-up, knees-to-elbows gardé, stations numérotées')
    check(w8 and cr(w8, 'Rameur (calories)')[0]['quantite'] == 15, 'calories : la valeur homme (la plus haute) est gardée')
    w9 = wod(lambda w: w['format'] == 'every_x')
    check(w9 and w9['intervalle'] == 120 and w9['rounds'] == 6 and cr(w9, 'Rameur')[0]['quantite'] == 500, 'every X : ski erg devient rameur, intervalle 2:00, 6 rounds')
    check(w9 and cr(w9, 'Traction stricte') and cr(w9, 'Traction'), 'kipping : traction stricte seulement sur la ligne marquée kipping')
    w11 = wod(lambda w: w['format'] == 'emom' and w['type'] == 'stations_max')
    check(w11 and cr(w11, 'Corde à sauter')[0]['quantite'] == 60 and cr(w11, 'Corde à sauter')[0]['unite'] == 's' and w11['minutes'] == 6 and w11.get('repos') == 60,
          'station au temps : 1:00 de double-unders reste 60 s de corde (le ratio ne porte que sur des répétitions)')
    # charges absentes : trois règles de lecture, garde-fou des mouvements lourds, repli léger
    check('{"même mouvement":1,"ligne femme/homme":1,"même barre":2}' in out, 'rapport : charges retrouvées par règle (1, 1 et 2 créneaux)')
    check('mouvements légers) : {"Kettlebell swing":1}' in out, 'rapport : seul un mouvement léger garde la charge de la bibliothèque')
    r1 = wod(lambda w: w['type'] == 'simple' and len(cr(w, 'Power clean')) == 2)
    check(r1 and [c['kg'] for c in cr(r1, 'Power clean')] == [65, 65], 'règle 1 : la charge écrite pour le même mouvement est reprise (65 kg)')
    r2 = wod(lambda w: w['format'] == 'amrap' and w.get('minutes') == 9)
    check(r2 and cr(r2, 'Deadlift')[0]['kg'] == 90 and 'kg' not in cr(r2, 'Box jump')[0], 'règle 2 : charge homme de la ligne femme/homme (90 kg)')
    r3 = wod(lambda w: w['format'] == 'every_x' and w.get('intervalle') == 150)
    check(r3 and [cr(r3, n)[0]['kg'] for n in ('Deadlift', 'Hang power clean', 'Push jerk')] == [80, 80, 80], 'règle 3 : « même barre » donne 80 kg aux trois mouvements')
    check(not wod(lambda w: cr(w, 'Front squat') and cr(w, 'Burpee') and w.get('rounds') == 3), 'garde-fou : un front squat sans charge fait écarter le WOD')
    check(not wod(lambda w: cr(w, 'Fente en front rack')) and '"charge manquante sur un mouvement lourd":2' in out,
          'garde-fou : une fente à la barre sans charge fait aussi écarter le WOD (2 WODs écartés par ce motif)')
    leger = wod(lambda w: cr(w, 'Kettlebell swing') and cr(w, 'Sit-up') and w['type'] == 'simple')
    check(leger and cr(leger, 'Kettlebell swing')[0]['kg'] == 24, 'repli permis pour un mouvement léger : kettlebell de la bibliothèque (24 kg)')
    alpha = wod(lambda w: w.get('nom') == 'Essai Alpha')
    check(alpha and alpha['echelle'] == [21, 15, 9] and cr(alpha, 'Thruster')[0]['kg'] == 43, 'échelle 21-15-9 et charge Rx homme en kg')
    check(sum(1 for w in W if w['format'] == 'for_time' and w.get('rounds') == 4 and cr(w, 'Deadlift')) == 1, 'doublon supprimé (un seul exemplaire)')

    # validation par la fonction de l'import et catalogue de référence
    v = subprocess.run(['node', '-e', "require(process.argv[1]);const B=globalThis.OVRYK_WOD_BIBLIOTHEQUE;const t=require('fs').readFileSync(process.argv[2],'utf8');process.stdout.write(JSON.stringify(B.valider(JSON.parse(t),t)))",
                        os.path.join(RACINE, 'data', 'wod-bibliotheque.js'), sortie], capture_output=True, text=True).stdout
    check(json.loads(v)['ok'], 'catalogue accepté par la validation de l’import')
    check(texte == open(os.path.join(FIX, 'catalogue-wod-fictif.json'), encoding='utf-8').read(), 'identique au catalogue fictif de référence')

    # écriture et lecture refusées hors du dossier autorisé
    dans_depot = os.path.join(RACINE, 'catalogue-wod-interdit.json')
    code, out = lancer(prog, dans_depot, tmp)
    check(code == 3 and not os.path.exists(dans_depot), 'écriture refusée dans le dépôt')
    code, out = lancer(prog, os.path.join(tmp, 'sous', 'x.json'), tmp)
    check(code != 0, 'écriture refusée dans un sous-dossier')
    code, out = lancer(prog, os.path.join(tmp, 'catalogue.txt'), tmp)
    check(code == 3 and not os.path.exists(os.path.join(tmp, 'catalogue.txt')), 'sortie refusée si ce n’est pas un .json')
    code, out = lancer(os.path.join(FIX, 'wod-fictif.programme.txt'), os.path.join(tmp, 'y.json'), tmp)
    check(code == 3 and not os.path.exists(os.path.join(tmp, 'y.json')), 'lecture refusée hors du dossier autorisé')
    code, out = lancer(prog, os.path.join(tmp, 'z.json'), RACINE)
    check(code == 2 and not os.path.exists(os.path.join(tmp, 'z.json')), 'dossier de test refusé s’il n’est pas sous le dossier temporaire')

    # retouches-3 : liens symboliques jamais suivis (cible hors du dossier autorisé, dans un autre dossier temporaire)
    # LOT-25, L-1 (mineur M1 de retouches-3, ne se reproduit pas) : une quantité non entière dans UN WOD fait écarter
    # ce seul WOD (« hors limites », validation WOD par WOD), jamais refuser toute la construction
    src = open(prog, encoding='utf-8').read()
    check(src.count('10 burpees') == 1, 'programme fictif : une seule ligne « 10 burpees » (ancre du contrôle)')
    prog_dec = os.path.join(tmp, 'wod-fictif-decimal.programme.txt')
    open(prog_dec, 'w', encoding='utf-8').write(src.replace('10 burpees', '10.5 burpees'))
    sortie_dec = os.path.join(tmp, 'catalogue-decimal.json')
    code, out_dec = lancer(prog_dec, sortie_dec, tmp)
    check(code == 0 and os.path.exists(sortie_dec), 'quantité non entière dans un WOD : construction acceptée, catalogue écrit (code %d)' % code)
    if code == 0 and os.path.exists(sortie_dec):
        dec = json.load(open(sortie_dec, encoding='utf-8'))['wods']
        sans_id = lambda w: json.dumps({k: v for k, v in w.items() if k != 'id'}, sort_keys=True, ensure_ascii=False)
        base = [sans_id(w) for w in W]
        restants = [sans_id(w) for w in dec]
        check('WODs gardés : 14' in out_dec and '"hors limites":1' in out_dec, 'quantité non entière : ce seul WOD écarté et compté « hors limites »')
        check(len(restants) == len(base) - 1 and all(r in base for r in restants), 'quantité non entière : les 14 autres WODs identiques au catalogue sans défaut')
        check(not any(isinstance(c.get('quantite'), float) for w in dec for c in w['creneaux']), 'quantité non entière : aucune quantité décimale dans le catalogue écrit')
    dehors = tempfile.mkdtemp(prefix='ovryk-wod-dehors-')
    try:
        cible = os.path.join(dehors, 'cible.json')
        lien = os.path.join(tmp, 'lien-casse.json')
        os.symlink(cible, lien)
        code, out = lancer(prog, lien, tmp)
        check(code == 3 and not os.path.exists(cible), 'sortie en lien symbolique cassé : refus (code %d), rien écrit hors du dossier' % code)
        cible2 = os.path.join(dehors, 'existant.json')
        open(cible2, 'w').write('{}')
        lien2 = os.path.join(tmp, 'lien-valide.json')
        os.symlink(cible2, lien2)
        code, out = lancer(prog, lien2, tmp)
        check(code == 3 and open(cible2).read() == '{}', 'sortie en lien symbolique vers un fichier existant : refus, fichier intact')
        lien3 = os.path.join(tmp, 'lien-programme.txt')
        os.symlink(prog, lien3)
        sortie3 = os.path.join(tmp, 'catalogue-lien.json')
        code, out = lancer(lien3, sortie3, tmp)
        check(code == 3 and not os.path.exists(sortie3), 'programme en lien symbolique : refus, rien écrit')
        sortie4 = os.path.join(tmp, 'catalogue-temoin.json')
        code, out = lancer(prog, sortie4, tmp)
        check(code == 0 and os.path.exists(sortie4), 'témoin : fichiers ordinaires toujours acceptés (code %d)' % code)
    finally:
        shutil.rmtree(dehors, ignore_errors=True)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print()
print('%d contrôle(s) sur %d en échec' % (res.count(False), len(res)))
sys.exit(1 if res.count(False) else 0)
