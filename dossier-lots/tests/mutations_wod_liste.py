"""LOT-27, D7 : preuve que test_wod_liste.py sait échouer. Chaque mutation abîme UNE chose de la liste du bas dans une COPIE
des fichiers servis (dossier temporaire, jamais les fichiers du dépôt) et lance test_wod_liste.py, qui doit échouer PAR LE
CONTRÔLE ATTENDU (motif dans une ligne ECHEC), sans plantage. Témoin : la copie NON abîmée doit tout réussir.
Ancres = extraits de code, jamais de numéros de ligne ; une ancre absente ou multiple compte comme un échec du script.
Dernière ligne : « a / a » quand tout est vert.
Usage : python3 dossier-lots/tests/mutations_wod_liste.py   (playwright requis ; aucun serveur à lancer)"""
import os, shutil, socket, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PY = sys.executable
HTML = 'index.html'
APPEL = "afficherListeWod(panneauOuvert ? [] : wods);"

# (nom, [(ancre, remplacement)], motif attendu dans une ligne ECHEC)
MUTATIONS = [
    ('liste jamais construite', [(APPEL, "afficherListeWod([]);")], 'V1'),
    ('Compétition avant Benchmarks',
     [("    { id: 'nomme', titre: 'Benchmarks', categorie: 'nomme' },\n    { id: 'competition', titre: 'Compétition', categorie: 'competition' },\n",
       "    { id: 'competition', titre: 'Compétition', categorie: 'competition' },\n    { id: 'nomme', titre: 'Benchmarks', categorie: 'nomme' },\n")], 'V1'),
    ('sections par format ouvertes', [("      if (repliable && wodListe.ouverts[s.id]) sec.open = true;", "      if (repliable) sec.open = true;")], 'V2'),
    ('identifiant affiché à la place du titre', [("    b.appendChild(wodEl('span', 'v2-wod-ligne-titre', wodBib().titre(w)));", "    b.appendChild(wodEl('span', 'v2-wod-ligne-titre', w.id));")], 'V3'),
    ('ligne touchée sans effet sur les cartes',
     [("    wodEtat.lot = [choisi].concat(wodEtat.lot.filter(function (w) { return w !== choisi; })).slice(0, WOD_TAILLE_LOT);", "    wodEtat.lot = wodEtat.lot.slice();")], 'V4 ligne'),
    ('lot qui grandit au toucher',
     [("    wodEtat.lot = [choisi].concat(wodEtat.lot.filter(function (w) { return w !== choisi; })).slice(0, WOD_TAILLE_LOT);", "    wodEtat.lot = [choisi].concat(wodEtat.lot);")], 'V4 ligne'),
    ('écriture au toucher d’une ligne',
     [("    if (!choisi) return;\n    wodEtat.lot = [choisi]", "    if (!choisi) return;\n    try { localStorage.setItem('ovryk.wodListe', wid); } catch (e9) {}\n    wodEtat.lot = [choisi]")], 'V4 aucune'),
    ('pas de limite de 30 lignes', [("  var WOD_LISTE_PAS = 30;", "  var WOD_LISTE_PAS = 100;")], 'V5'),
    ('liste qui ignore les filtres', [(APPEL, "afficherListeWod(panneauOuvert ? [] : tous);")], 'V7'),
    ('liste visible sous le panneau Filtres', [(APPEL, "afficherListeWod(wods);")], 'V8'),
    ('lignes trop basses pour le doigt', [("    display: flex; flex-direction: column; align-items: flex-start; gap: 2px; width: 100%; min-height: 56px;\n    padding: 9px 16px;",
                                           "    display: flex; flex-direction: column; align-items: flex-start; gap: 0; width: 100%; min-height: 0;\n    padding: 0 16px;")], 'V9'),
]

def port_libre():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p

def copie(dest):
    dest.mkdir(parents=True)
    for f in ('index.html', 'sw.js', 'manifest.json', 'icon-192.png', 'icon-512.png', 'favicon.png', 'apple-touch-icon.png'):
        shutil.copy2(ROOT / f, dest / f)
    for d in ('data', 'assets'):
        shutil.copytree(ROOT / d, dest / d)

def appliquer(texte, edits):
    for ancre, rempl in edits:
        if texte.count(ancre) != 1: return None, ancre
        texte = texte.replace(ancre, rempl)
    return texte, None

def lancer(site, travail):
    port = port_libre()
    srv = subprocess.Popen([PY, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], cwd=str(site), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = 'http://127.0.0.1:%d/index.html' % port
    try:
        for _ in range(50):
            try: urllib.request.urlopen(url, timeout=1).read(1); break
            except Exception: time.sleep(0.1)
        env = dict(os.environ, OVRYK_URL=url)
        try:
            r = subprocess.run([PY, str(HERE / 'test_wod_liste.py'), str(travail / ('d-' + site.name))], cwd=str(HERE), env=env, capture_output=True, text=True, timeout=900)
            return r.returncode, r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            return 124, ''
    finally:
        srv.kill()

def echecs(out): return [l for l in out.splitlines() if l.startswith('ECHEC')]

def main():
    travail = Path(tempfile.mkdtemp(prefix='ovryk-mut-liste-'))
    ok = 0; n = 0
    source = (ROOT / HTML).read_text(encoding='utf-8')
    try:
        print('Témoin (copie non abîmée, tout doit réussir) :')
        n += 1
        site = travail / 'temoin'; copie(site)
        code, out = lancer(site, travail)
        if code == 0 and not echecs(out) and 'Traceback' not in out: ok += 1; print('  ok    liste %s' % (out.strip().splitlines() or ['?'])[-1])
        else: print('  ECHEC liste %s' % (echecs(out) or out.strip().splitlines()[-3:])[:2])
        print('\nMutations (chacune doit être détectée par le contrôle attendu, sans plantage) :')
        for i, (nom, edits, motif) in enumerate(MUTATIONS):
            n += 1
            texte, manque = appliquer(source, edits)
            if texte is None: print('  ECHEC ancre introuvable ou multiple : %s (%s)' % (nom, manque[:60])); continue
            site = travail / ('mut-%d' % i); copie(site)
            (site / HTML).write_text(texte, encoding='utf-8')
            code, out = lancer(site, travail)
            vise = [l for l in echecs(out) if motif in l]
            if code != 0 and vise and 'Traceback' not in out: ok += 1; print('  ok    %s : détectée (%s)' % (nom, vise[0][:110]))
            elif 'Traceback' in out: print('  ECHEC %s : le test plante au lieu d’échouer proprement (%s)' % (nom, out.strip().splitlines()[-1][:100]))
            else: print('  ECHEC %s : NON détectée par le contrôle visé (%s)' % (nom, echecs(out)[:1]))
    finally:
        shutil.rmtree(travail, ignore_errors=True)
    print('\n%d / %d' % (ok, n))
    sys.exit(0 if ok == n else 1)

main()
