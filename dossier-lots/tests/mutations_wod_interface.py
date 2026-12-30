"""Retouches-3 (v240) : preuve que test_wod_onglet.py (B4, catalogue illisible) et test_wod_resultats.py
(B5, alerte de stockage plein après un réessai réussi) savent échouer. Chaque mutation abîme UNE garde dans une
COPIE de index.html (dossier temporaire avec data/, jamais le fichier du dépôt), sert cette copie sur un port
libre, lance le test visé avec OVRYK_URL et exige au moins un échec. Témoins : chaque test est d'abord lancé
sur une copie NON abîmée et doit tout réussir. Ancres = extraits de code, jamais de numéros de ligne.
Dernière ligne : « a / a » quand les témoins sont verts et toutes les mutations détectées.
Usage : python3 dossier-lots/tests/mutations_wod_interface.py   (playwright requis, aucun serveur à lancer)"""
import os, re, shutil, socket, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# (nom, test visé, ancre, remplacement)
MUTATIONS = [
    ('B4 bouton jamais affiché', 'onglet',
     "document.getElementById('wod-supprimer-illisible-btn').hidden = lu.etat !== 'illisible';",
     "document.getElementById('wod-supprimer-illisible-btn').hidden = true;"),
    ('B4 bouton toujours affiché', 'onglet',
     "document.getElementById('wod-supprimer-illisible-btn').hidden = lu.etat !== 'illisible';",
     "document.getElementById('wod-supprimer-illisible-btn').hidden = false;"),
    ('B4 suppression trop large (résultats WOD retirés aussi)', 'onglet',
     "try { localStorage.removeItem(WOD_CATALOG_KEY); } catch (e) { /* rien à faire */ }\n        wodEtat.lot = [];\n        wodEtat.vus = {};\n        var reste",
     "try { localStorage.removeItem(WOD_CATALOG_KEY); localStorage.removeItem('ovryk.wodResults'); } catch (e) { /* rien à faire */ }\n        wodEtat.lot = [];\n        wodEtat.vus = {};\n        var reste"),
    ('B4 suppression sans confirmation', 'onglet',
     "showConfirmModal('Supprimer le catalogue illisible de ce téléphone ? Tes résultats WOD et ton fichier sur l’ordinateur ne sont pas touchés.',\n      function () {",
     "(function (f) { f(); })(\n      function () {"),
    ('B5 rafraîchissement retiré de storageStateChanged', 'resultats',
     "try { majStockageResultatsWod(); } catch (e) { /* affichage seulement : rien à faire */ }", ''),
    ('B5 message de l’onglet jamais retiré', 'resultats',
     "/.test(wodEtat.message.texte)) wodMessage(null);", "/.test(wodEtat.message.texte)) void 0;"),
    ('B5 panneau jamais redessiné', 'resultats',
     "document.querySelector('#wod-resultats-liste .is-non-enregistre'))) afficherResultatsWod(false);",
     "document.querySelector('#wod-resultats-liste .is-non-enregistre'))) void 0;"),
]

def port_libre():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p

def lancer(cible, html, travail, etiquette):
    site = travail / ('site-' + etiquette); site.mkdir(parents=True)
    (site / 'index.html').write_text(html, encoding='utf-8')
    shutil.copytree(ROOT / 'data', site / 'data')
    port = port_libre()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], cwd=str(site),
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = 'http://127.0.0.1:%d/index.html' % port
    try:
        for _ in range(50):
            try: urllib.request.urlopen(url, timeout=1).read(1); break
            except Exception: time.sleep(0.1)
        try:
            r = subprocess.run([sys.executable, str(HERE / ('test_wod_%s.py' % cible))], cwd=str(HERE),
                               env=dict(os.environ, OVRYK_URL=url), capture_output=True, text=True, timeout=900)
            code, out = r.returncode, r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            code, out = 124, ''
    finally:
        srv.kill()
    echecs = [l for l in out.splitlines() if l.startswith('ECHEC')]
    total = [l for l in out.splitlines() if re.match(r'^\d+/\d+$', l.strip())]
    return code, echecs, (total[-1] if total else '(pas de total)')

def main():
    source = (ROOT / 'index.html').read_text(encoding='utf-8')
    travail = Path(tempfile.mkdtemp(prefix='ovryk-mut-wod-'))
    ok = 0; n = 0
    try:
        print('Témoins (copie non abîmée, tout doit réussir) :')
        for cible in sorted({m[1] for m in MUTATIONS}):
            n += 1
            code, echecs, total = lancer(cible, source, travail, 'temoin-' + cible)
            if code == 0 and not echecs: ok += 1; print('  ok    %-10s %s' % (cible, total))
            else: print('  ECHEC %-10s %s %s' % (cible, total, echecs[:2]))
        print('\nMutations :')
        for i, (nom, cible, ancre, rempl) in enumerate(MUTATIONS):
            n += 1
            if source.count(ancre) != 1:
                print('  ECHEC ancre introuvable ou multiple (%d) : %s' % (source.count(ancre), nom)); continue
            code, echecs, total = lancer(cible, source.replace(ancre, rempl), travail, 'mut-%d' % i)
            if code != 0 and echecs:
                ok += 1; print('  ok    détectée : %s (%s, %d échec(s), dont « %s »)' % (nom, total, len(echecs), echecs[0][7:85]))
            else:
                print('  ECHEC non détectée : %s (%s)' % (nom, total))
    finally:
        shutil.rmtree(travail, ignore_errors=True)
    print()
    print('%d / %d' % (ok, n))
    sys.exit(0 if ok == n else 1)

main()
