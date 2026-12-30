"""LOT-25, L-1 : preuve que les contrôles ajoutés en L-1 savent échouer. Chaque mutation abîme UNE chose dans une
COPIE (dossier temporaire, jamais les fichiers du dépôt) et lance le test visé, qui doit échouer PAR LE CONTRÔLE
AJOUTÉ (motif attendu dans une ligne ECHEC), et jamais par un plantage. Témoins : chaque test est d'abord lancé sur
une copie NON abîmée et doit tout réussir. Ancres = extraits de code, jamais de numéros de ligne ; une ancre absente
ou multiple compte comme un échec du script.
  sans_chrono  S10 (vrai cas du point M2 : une autre clé en attente)       test_wod_sans_chrono.py, copie servie
  empreinte    règles d'estimation v232 en valeur absolue ; tag absent    test_wod_empreinte.js
  construction quantité non entière : un seul WOD écarté                  test_wod_construction.py (OVRYK_WOD_OUTIL : copie de l'outil)
  onglet       catalogue illisible : filtres WOD et séance en cours        test_wod_onglet.py, copie servie
  seance       fenêtre du choix du test : ECHEC au lieu d'un plantage     test_cycles_seance.py, copie servie
  recopie      recopie du 1RM validé en échec                              test_recopie_1rm.py, copie de index.html
Robustesse (doit RÉUSSIR) : majStockageResultatsWod qui lève une erreur quand une autre clé est en attente, protégée
par le try/catch du point M2.
Dernière ligne : « a / a » quand tout est vert.
Usage : python3 dossier-lots/tests/mutations_lot25_l1.py   (playwright, node et git requis ; aucun serveur à lancer)"""
import os, re, shutil, socket, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
BIB = 'data/wod-bibliotheque.js'
OUTIL = 'outils/construire-catalogue-wod.js'
PY = sys.executable

APPEL = "try { majStockageResultatsWod(); } catch (e) { /* affichage seulement : rien à faire */ }"
MINUTEUR = "    if (hasPendingWrites() && !storageRetryTimer) {\n      storageRetryTimer = setInterval(flushPendingWrites, 30000);"
LEVE_AUTRE = ("  function majStockageResultatsWod() {\n",
              "  function majStockageResultatsWod() {\n    if (hasPendingWrites() && !wodResultatsEnAttente()) throw new Error('mutation : autre clé en attente');\n")

# (nom, cible, fichier muté, [(ancre, remplacement)], motif attendu dans une ligne ECHEC)
MUTATIONS = [
    ('M2 réel : appel remis avant le minuteur sans try/catch, erreur seulement quand une autre clé attend', 'sans_chrono', 'index.html',
     [LEVE_AUTRE, ("\n    " + APPEL, ""), (MINUTEUR, "    majStockageResultatsWod();\n" + MINUTEUR)], 'S10'),
    ('v232 : repos final des fenêtres plus retiré', 'empreinte', BIB,
     [("    for (var i = w.creneaux.length - 1; i >= 0 && w.creneaux[i].repos !== undefined; i--) t += w.creneaux[i].repos;\n", "")], 'règle v232'),
    ('v232 : repos du WOD plus prioritaire pour un EMOM', 'empreinte', BIB,
     [("    if (w.format === 'emom' && w.repos === undefined) {", "    if (w.format === 'emom') {")], 'règle v232'),
    ('outil : quantités décimales ignorées par la validation WOD par WOD (le défaut M1 reproduit)', 'construction', OUTIL,
     [("    const v = BIB.valider({ version: 1, wods: [propre] });\n    if (!v.ok) {",
       "    const v = BIB.valider({ version: 1, wods: [JSON.parse(JSON.stringify(propre).replace(/(\\d)\\.\\d+/g, '$1'))] });\n    if (!v.ok) {")], 'quantité non entière'),
    ('catalogue illisible : la suppression retire aussi les filtres WOD', 'onglet', 'index.html',
     [("try { localStorage.removeItem(WOD_CATALOG_KEY); } catch (e) { /* rien à faire */ }\n        wodEtat.lot = [];\n        wodEtat.vus = {};\n        var reste",
       "try { localStorage.removeItem(WOD_CATALOG_KEY); localStorage.removeItem('ovryk.wodSettings'); } catch (e) { /* rien à faire */ }\n        wodEtat.lot = [];\n        wodEtat.vus = {};\n        var reste")], 'filtres WOD et séance en cours'),
    ('séance : gardes du choix du test retirées (programme et semaine de test, double garde depuis v161)', 'seance', 'index.html',
     [("    var cycle = getSessionForceCycle(exerciseId);\n    if (cycle && isCycleTestWeekPending(cycle, OvrykDB.getExerciseById(exerciseId))) {\n      var prior",
       "    var cycle = OvrykDB.getForceCycle(exerciseId);\n    if (cycle) {\n      var prior"),
      ("      if (!cycle || !isCycleTestWeekPending(cycle, OvrykDB.getExerciseById(exerciseId))) { next(); return; }",
       "      if (!cycle) { next(); return; }")], 'S2 fin de séance : impossible'),
    ('recopie : try/catch retiré autour de updateExerciseOneRepMax', 'recopie', 'index.html',
     [("      try { ok = OvrykDB.updateExerciseOneRepMax(exerciseIds[i], plan.value) === true; } catch (err) { ok = false; }",
       "      ok = OvrykDB.updateExerciseOneRepMax(exerciseIds[i], plan.value) === true;")], 'W2'),
    ('recopie : échec ignoré (on continue)', 'recopie', 'index.html',
     [("      if (!ok) return exerciseIds[i];\n    }\n    return null;", "      if (!ok) continue;\n    }\n    return null;")], 'W2'),
]
ROBUSTESSE = [('M2 réel : erreur quand une autre clé attend, try/catch en place', 'sans_chrono', 'index.html', [LEVE_AUTRE])]

def port_libre():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p

def copie(dest):
    """fichiers servis, outils et tests nécessaires (jamais .git, backups ni exports)"""
    dest.mkdir(parents=True)
    for f in ('index.html', 'sw.js', 'manifest.json', 'icon-192.png', 'icon-512.png', 'favicon.png', 'apple-touch-icon.png'):
        shutil.copy2(ROOT / f, dest / f)
    for d in ('data', 'assets', 'outils'):
        shutil.copytree(ROOT / d, dest / d)
    shutil.copytree(HERE, dest / 'dossier-lots' / 'tests', ignore=shutil.ignore_patterns('__pycache__', '*.json.tmp'))

def appliquer(texte, edits):
    for ancre, rempl in edits:
        if texte.count(ancre) != 1: return None, ancre
        texte = texte.replace(ancre, rempl)
    return texte, None

def servir(site):
    port = port_libre()
    srv = subprocess.Popen([PY, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], cwd=str(site), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = 'http://127.0.0.1:%d/index.html' % port
    for _ in range(50):
        try: urllib.request.urlopen(url, timeout=1).read(1); break
        except Exception: time.sleep(0.1)
    return srv, url

def lancer(cible, site, travail):
    """(code, sortie) du test visé sur la copie site"""
    t = HERE   # les tests sont lancés depuis le dépôt (ils lisent RACINE pour git show), sauf l'outil copié
    if cible == 'empreinte':
        r = subprocess.run(['node', str(t / 'test_wod_empreinte.js'), '--bibliotheque', str(site / BIB)], capture_output=True, text=True, timeout=300)
        return r.returncode, r.stdout + r.stderr
    if cible == 'construction':
        r = subprocess.run([PY, str(t / 'test_wod_construction.py')], env=dict(os.environ, OVRYK_WOD_OUTIL=str(site / OUTIL)), capture_output=True, text=True, timeout=300)
        return r.returncode, r.stdout + r.stderr
    if cible == 'recopie':
        r = subprocess.run([PY, str(t / 'test_recopie_1rm.py'), str(site / 'index.html')], capture_output=True, text=True, timeout=300)
        return r.returncode, r.stdout + r.stderr
    srv, url = servir(site)
    try:
        env = dict(os.environ, OVRYK_URL=url)
        args = {'sans_chrono': ['test_wod_sans_chrono.py'], 'onglet': ['test_wod_onglet.py'],
                'seance': ['test_cycles_seance.py', str(travail / ('seance-' + site.name))]}[cible]
        try:
            r = subprocess.run([PY, str(t / args[0])] + args[1:], cwd=str(t), env=env, capture_output=True, text=True, timeout=900)
            return r.returncode, r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            return 124, ''
    finally:
        srv.kill()

def echecs(out): return [l for l in out.splitlines() if l.startswith('ECHEC')]
def plante(out): return 'Traceback' in out

def main():
    travail = Path(tempfile.mkdtemp(prefix='ovryk-mut-lot25-'))
    ok = 0; n = 0
    try:
        print('Témoins (copie non abîmée, tout doit réussir) :')
        for cible in ('sans_chrono', 'empreinte', 'construction', 'onglet', 'seance', 'recopie'):
            n += 1
            site = travail / ('temoin-' + cible); copie(site)
            code, out = lancer(cible, site, travail)
            if code == 0 and not echecs(out) and not plante(out): ok += 1; print('  ok    %-12s %s' % (cible, (out.strip().splitlines() or ['?'])[-1][:60]))
            else: print('  ECHEC %-12s %s' % (cible, (echecs(out) or out.strip().splitlines()[-3:])[:2]))
        # tag absent : le test d'empreinte lancé hors de tout dépôt git doit le dire clairement
        n += 1
        hors = travail / 'sans-git'; (hors / 'dossier-lots' / 'tests' / 'fixtures').mkdir(parents=True); (hors / 'data').mkdir()
        shutil.copy2(HERE / 'test_wod_empreinte.js', hors / 'dossier-lots' / 'tests' / 'test_wod_empreinte.js')
        shutil.copy2(HERE / 'fixtures' / 'catalogue-wod-fictif.json', hors / 'dossier-lots' / 'tests' / 'fixtures' / 'catalogue-wod-fictif.json')
        shutil.copy2(ROOT / BIB, hors / BIB); shutil.copy2(ROOT / 'index.html', hors / 'index.html')
        r = subprocess.run(['node', str(hors / 'dossier-lots' / 'tests' / 'test_wod_empreinte.js')], capture_output=True, text=True, timeout=120, cwd=str(hors))
        out = r.stdout + r.stderr
        if r.returncode != 0 and 'tag v240-stable absent de ce dépôt local (lancer : git fetch --tags)' in out and not plante(out):
            ok += 1; print('  ok    tag absent : message clair, test en échec (code %d)' % r.returncode)
        else: print('  ECHEC tag absent : message attendu manquant (%s)' % out.strip().splitlines()[-2:])

        print('\nRobustesse (copie abîmée, doit réussir) :')
        for i, (nom, cible, fichier, edits) in enumerate(ROBUSTESSE):
            n += 1
            site = travail / ('rob-%d' % i); copie(site)
            texte, manque = appliquer((site / fichier).read_text(encoding='utf-8'), edits)
            if texte is None: print('  ECHEC ancre introuvable ou multiple : %s (%s)' % (nom, manque[:50])); continue
            (site / fichier).write_text(texte, encoding='utf-8')
            code, out = lancer(cible, site, travail)
            if code == 0 and not echecs(out) and not plante(out): ok += 1; print('  ok    %s : tout tient (%s)' % (nom, out.strip().splitlines()[-1]))
            else: print('  ECHEC %s : %s' % (nom, (echecs(out) or out.strip().splitlines()[-3:])[:2]))

        print('\nMutations (chacune doit être détectée par le contrôle ajouté, sans plantage) :')
        for i, (nom, cible, fichier, edits, motif) in enumerate(MUTATIONS):
            n += 1
            site = travail / ('mut-%d' % i); copie(site)
            texte, manque = appliquer((site / fichier).read_text(encoding='utf-8'), edits)
            if texte is None: print('  ECHEC ancre introuvable ou multiple : %s (%s)' % (nom, manque[:50])); continue
            (site / fichier).write_text(texte, encoding='utf-8')
            code, out = lancer(cible, site, travail)
            vise = [l for l in echecs(out) if motif in l]
            if code != 0 and vise and not plante(out): ok += 1; print('  ok    %s : détectée (%s)' % (nom, vise[0][:110]))
            elif plante(out): print('  ECHEC %s : le test plante au lieu d’échouer proprement' % nom)
            else: print('  ECHEC %s : NON détectée par le contrôle visé (%s)' % (nom, echecs(out)[:1]))
    finally:
        shutil.rmtree(travail, ignore_errors=True)
    print('\n%d / %d' % (ok, n))
    sys.exit(0 if ok == n else 1)

main()
