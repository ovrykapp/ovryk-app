"""LOT-24 (retrait du chrono), R-3 : preuve que les tests du lot savent échouer. Chaque mutation abîme UNE chose
dans une COPIE (dossier temporaire, jamais les fichiers du dépôt) et lance le test visé, qui doit échouer.
Témoins : chaque test est d'abord lancé sur une copie NON abîmée et doit tout réussir. Ancres = extraits de code,
jamais de numéros de ligne ; une ancre absente ou multiple compte comme un échec du script.
  empreinte  node test_wod_empreinte.js --bibliotheque <copie de data/wod-bibliotheque.js>
  precache   node outils/verifier-wod.js dans une copie des fichiers servis et des outils
  navigateur test_wod_sans_chrono.py sur une copie de index.html (avec data/) servie sur un port libre
Robustesse (doit RÉUSSIR) : majStockageResultatsWod qui lève une erreur, protégée par le try/catch du point M2.
Dernière ligne : « a / a » quand les témoins et la robustesse sont verts et toutes les mutations détectées.
Usage : python3 dossier-lots/tests/mutations_wod_sans_chrono.py   (playwright, node et git requis ; aucun serveur à lancer)"""
import os, re, shutil, socket, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
BIB = 'data/wod-bibliotheque.js'
APPEL = "try { majStockageResultatsWod(); } catch (e) { /* affichage seulement : rien à faire */ }"
LEVE = ("  function majStockageResultatsWod() {\n",
        "  function majStockageResultatsWod() {\n    throw new Error('mutation : majStockageResultatsWod');\n")
MINUTEUR = "    if (hasPendingWrites() && !storageRetryTimer) {\n      storageRetryTimer = setInterval(flushPendingWrites, 30000);"

# (nom, cible, fichier, [(ancre, remplacement), ...])
MUTATIONS = [
    ('empreinte : graine FNV changée', 'empreinte', BIB, [("var s = JSON.stringify(w), h = 0x811c9dc5;", "var s = JSON.stringify(w), h = 0x811c9dc4;")]),
    ('empreinte : un décalage changé', 'empreinte', BIB, [("var s = JSON.stringify(w), h = 0x811c9dc5;\n    for (var i = 0; i < s.length; i++) {\n      h ^= s.charCodeAt(i);\n      h = (h + ((h << 1) + (h << 4) + (h << 7) + (h << 8) + (h << 24))) >>> 0;",
       "var s = JSON.stringify(w), h = 0x811c9dc5;\n    for (var i = 0; i < s.length; i++) {\n      h ^= s.charCodeAt(i);\n      h = (h + ((h << 1) + (h << 4) + (h << 7) + (h << 8) + (h << 23))) >>> 0;")]),   # LOT-25, L-3 : ancre allongée (la signature reprend la même boucle)
    ('empreinte : retirée de la bibliothèque', 'empreinte', BIB, [("    empreinte: empreinte,\n", "")]),
    ('cap : arrondi changé', 'empreinte', BIB, [("    var e = estimer(w);\n    return Math.max(300, Math.ceil(e * 1.25 / 300) * 300);",
                                                 "    var e = estimer(w);\n    return Math.max(300, Math.round(e * 1.25 / 300) * 300);")]),
    ('précache : data/wod-chrono.js remis sans le fichier', 'precache', 'sw.js', [("  './data/wod-bibliotheque.js'\n];", "  './data/wod-bibliotheque.js',\n  './data/wod-chrono.js'\n];")]),   # LOT-27, D10 (v255) : wod-bibliotheque.js est la dernière entrée depuis le retrait des polices
    ('carte : bouton Start remis', 'navigateur', 'index.html', [("    carte.appendChild(zone);\n",
        "    carte.appendChild(zone);\n    var st = wodEl('button', 'btn-primary wod-start', 'Start'); st.type = 'button'; carte.appendChild(st);\n")]),   # LOT-26 (v245) : ancre de la zone d'actions
    ('ovryk.wodRun effacée au démarrage', 'navigateur', 'index.html', [("  setActiveView(initialTarget);\n",
        "  setActiveView(initialTarget);\n  try { localStorage.removeItem('ovryk.wodRun'); } catch (e) {}\n")]),
    ('ovryk.wodRun oubliée par la réinitialisation', 'navigateur', 'index.html', [("    localStorage.removeItem('ovryk.wodRun');\n", "")]),
    ('résultat : empreinte calculée sur autre chose', 'navigateur', 'index.html', [("      empreinte: bib.empreinte(w),\n", "      empreinte: bib.empreinte({ id: w.id, creneaux: w.creneaux }),\n")]),   # LOT-25, L-3 : sig suit l'empreinte
    ('résultat : cap calculé autrement', 'navigateur', 'index.html', [("var cap = w.format === 'for_time' ? bib.capSecondes(w) : null;",
        "var cap = w.format === 'for_time' ? Math.round(bib.estimer(w) * 1.25) : null;")]),
    ('écriture à l’ouverture de « Mes résultats »', 'navigateur', 'index.html', [("  function afficherResultatsWod(echec) {\n",
        "  function afficherResultatsWod(echec) {\n    try { localStorage.setItem('ovryk.wodSettings', localStorage.getItem('ovryk.wodSettings') || '{}'); } catch (e) {}\n")]),
    ('M2 : erreur de l’onglet WOD sans try/catch', 'navigateur', 'index.html', [LEVE, (APPEL, "majStockageResultatsWod();")]),
    ('M2 : appel remis avant le minuteur, sans try/catch', 'navigateur', 'index.html', [LEVE, ("\n    " + APPEL, ""),
        (MINUTEUR, "    majStockageResultatsWod();\n" + MINUTEUR)]),
]
ROBUSTESSE = [('M2 : erreur de l’onglet WOD, try/catch en place', 'navigateur', 'index.html', [LEVE])]

def port_libre():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p

def copie_site(dest):
    """fichiers servis et outils nécessaires (jamais .git, backups ni exports)"""
    dest.mkdir(parents=True)
    for f in ('index.html', 'sw.js', 'manifest.json', 'icon-192.png', 'icon-512.png', 'favicon.png', 'apple-touch-icon.png'):
        shutil.copy2(ROOT / f, dest / f)
    for d in ('data', 'assets', 'outils', 'dossier-lots/tests/fixtures'):
        shutil.copytree(ROOT / d, dest / d)

def appliquer(texte, edits):
    for ancre, rempl in edits:
        if texte.count(ancre) != 1: return None, ancre
        texte = texte.replace(ancre, rempl)
    return texte, None

def lancer(cible, fichier, texte, travail, etiquette, garder_echecs=False):
    site = travail / etiquette
    copie_site(site)
    if fichier: (site / fichier).write_text(texte, encoding='utf-8')
    if cible == 'empreinte':
        r = subprocess.run(['node', str(HERE / 'test_wod_empreinte.js'), '--bibliotheque', str(site / BIB)], capture_output=True, text=True, timeout=300)
        out = r.stdout + r.stderr
        return r.returncode, 'EMPREINTE_OK' in out and r.returncode == 0, (out.strip().splitlines() or ['?'])[-2:]
    if cible == 'precache':
        r = subprocess.run(['node', str(site / 'outils' / 'verifier-wod.js')], capture_output=True, text=True, timeout=300)
        out = r.stdout + r.stderr
        return r.returncode, 'WOD_OK' in out and r.returncode == 0, [l for l in out.splitlines() if 'ECHEC' in l][:1] or out.strip().splitlines()[-1:]
    port = port_libre()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], cwd=str(site),
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = 'http://127.0.0.1:%d/index.html' % port
    try:
        for _ in range(50):
            try: urllib.request.urlopen(url, timeout=1).read(1); break
            except Exception: time.sleep(0.1)
        try:
            r = subprocess.run([sys.executable, str(HERE / 'test_wod_sans_chrono.py')], cwd=str(HERE),
                               env=dict(os.environ, OVRYK_URL=url), capture_output=True, text=True, timeout=900)
            code, out = r.returncode, r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            code, out = 124, ''
    finally:
        srv.kill()
    echecs = [l for l in out.splitlines() if l.startswith('ECHEC')]
    total = [l.strip() for l in out.splitlines() if re.match(r'^\d+/\d+$', l.strip())]
    if garder_echecs: return code, False, (echecs if echecs or total else ['(pas de total)'])
    return code, code == 0 and not echecs, (echecs[:1] or total[-1:] or ['(pas de total)'])

def main():
    sources = {f: (ROOT / f).read_text(encoding='utf-8') for f in ('index.html', 'sw.js', BIB)}
    travail = Path(tempfile.mkdtemp(prefix='ovryk-mut-sans-chrono-'))
    ok = 0; n = 0
    try:
        print('Témoins (copie non abîmée, tout doit réussir) :')
        for cible in ('empreinte', 'precache', 'navigateur'):
            n += 1
            code, vert, info = lancer(cible, None, None, travail, 'temoin-' + cible)
            if vert: ok += 1; print('  ok    %-10s %s' % (cible, info))
            else: print('  ECHEC %-10s %s' % (cible, info))
        print('\nRobustesse (copie abîmée, doit réussir) :')
        for i, (nom, cible, fichier, edits) in enumerate(ROBUSTESSE):
            n += 1
            texte, manque = appliquer(sources[fichier], edits)
            if texte is None: print('  ECHEC ancre introuvable ou multiple : %s (%s)' % (nom, manque[:50])); continue
            code, vert, info = lancer(cible, fichier, texte, travail, 'rob-%d' % i, garder_echecs=True)
            # seul l'affichage de l'onglet WOD (alerte retirée par majStockageResultatsWod) peut manquer ; écriture, réessai,
            # minuteur et absence d'erreur JavaScript doivent tenir
            reste = [l for l in info if l == '(pas de total)' or (l.startswith('ECHEC') and 'S9 affichage' not in l)]
            if not reste: ok += 1; print('  ok    %s : écriture, réessai et minuteur tiennent, aucune erreur JavaScript (%s)' % (nom, info[:1] or 'aucun échec'))
            else: print('  ECHEC %s : le test échoue (%s)' % (nom, info))
        print('\nMutations (chacune doit être détectée) :')
        for i, (nom, cible, fichier, edits) in enumerate(MUTATIONS):
            n += 1
            texte, manque = appliquer(sources[fichier], edits)
            if texte is None: print('  ECHEC ancre introuvable ou multiple : %s (%s)' % (nom, manque[:50])); continue
            code, vert, info = lancer(cible, fichier, texte, travail, 'mut-%d' % i)
            if not vert: ok += 1; print('  ok    %s : détectée (%s)' % (nom, info[0][:110] if info else ''))
            else: print('  ECHEC %s : NON détectée' % nom)
    finally:
        shutil.rmtree(travail, ignore_errors=True)
    print('\n%d / %d' % (ok, n))
    sys.exit(0 if ok == n else 1)

main()
