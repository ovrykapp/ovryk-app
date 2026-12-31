"""Lot design-v2 : preuve que test_design_v2.py sait échouer. Chaque mutation abîme UNE chose dans une COPIE des fichiers
servis (dossier temporaire, jamais les fichiers du dépôt) et lance test_design_v2.py, qui doit échouer PAR LE CONTRÔLE
ATTENDU (motif dans une ligne ECHEC), sans plantage. Témoin : test_design_v2.py sur une copie NON abîmée doit tout réussir.
Ancres = extraits de code pris dans des fonctions que la refonte ne touche pas, jamais de numéros de ligne ; une ancre
absente ou multiple compte comme un échec du script. Dernière ligne : « a / a » quand tout est vert.
Usage : python3 dossier-lots/tests/mutations_design_v2.py   (playwright et le tag v245-stable requis ; aucun serveur à lancer)"""
import os, shutil, socket, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PY = sys.executable
HTML = 'index.html'

# (nom, [(ancre, remplacement)], motif attendu dans une ligne ECHEC, référence à parcourir ?)
MUTATIONS = [
    ('écriture à l’ouverture de Barre et disques',
     [("  function openBarPlatesPage() {\n    var bar = getBarWeightKg();", "  function openBarPlatesPage() {\n    try { localStorage.setItem('ovryk.settings', localStorage.getItem('ovryk.settings') || '{}'); } catch (e9) {}\n    var bar = getBarWeightKg();")], 'E2', False),
    ('effacement à l’ouverture de l’historique',
     [("  function openHistoryPage() {", "  function openHistoryPage() {\n    try { localStorage.removeItem('ovryk.inexistante'); } catch (e9) {}")], 'E2', False),
    ('feuille de style externe',
     [('<link rel="manifest" href="manifest.json">', '<link rel="manifest" href="manifest.json">\n<link rel="stylesheet" href="https://example.invalid/x.css">')], 'E6', False),
    ('bouton Exporter masqué dans les Réglages',
     [('<button type="button" id="dashboard-export-btn" class="settings-row is-button">', '<button type="button" id="dashboard-export-btn" class="settings-row is-button" hidden>')], 'E3 reglages', True),
    ('page plus large que l’écran',
     [("  * { box-sizing: border-box; }\n", "  * { box-sizing: border-box; }\n  body::after { content: ''; display: block; width: 900px; height: 1px; }\n")], 'E5', False),
    ('erreur JavaScript à l’ouverture de l’historique',
     [("  function openHistoryPage() {", "  function openHistoryPage() {\n    if (document.body) window.nexistePas.x = 1;")], 'E4', False),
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

def lancer(site, travail, avec_ref):
    port = port_libre()
    srv = subprocess.Popen([PY, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], cwd=str(site), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = 'http://127.0.0.1:%d/index.html' % port
    try:
        for _ in range(50):
            try: urllib.request.urlopen(url, timeout=1).read(1); break
            except Exception: time.sleep(0.1)
        env = dict(os.environ, OVRYK_URL=url)
        env.pop('OVRYK_CAPTURES', None)
        if not avec_ref: env['OVRYK_SANS_REF'] = '1'
        try:
            r = subprocess.run([PY, str(HERE / 'test_design_v2.py'), str(travail / ('d-' + site.name))], cwd=str(HERE), env=env, capture_output=True, text=True, timeout=1200)
            return r.returncode, r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            return 124, ''
    finally:
        srv.kill()

def echecs(out): return [l for l in out.splitlines() if l.startswith('ECHEC')]

def main():
    travail = Path(tempfile.mkdtemp(prefix='ovryk-mut-design-'))
    ok = 0; n = 0
    source = (ROOT / HTML).read_text(encoding='utf-8')
    try:
        print('Témoin (copie non abîmée, tout doit réussir, référence comprise) :')
        n += 1
        site = travail / 'temoin'; copie(site)
        code, out = lancer(site, travail, True)
        if code == 0 and not echecs(out) and 'Traceback' not in out: ok += 1; print('  ok    design %s' % (out.strip().splitlines() or ['?'])[-1])
        else: print('  ECHEC design %s' % (echecs(out) or out.strip().splitlines()[-3:])[:2])
        print('\nMutations (chacune doit être détectée par le contrôle attendu, sans plantage) :')
        for i, (nom, edits, motif, avec_ref) in enumerate(MUTATIONS):
            n += 1
            texte, manque = appliquer(source, edits)
            if texte is None: print('  ECHEC ancre introuvable ou multiple : %s (%s)' % (nom, manque[:60])); continue
            site = travail / ('mut-%d' % i); copie(site)
            (site / HTML).write_text(texte, encoding='utf-8')
            code, out = lancer(site, travail, avec_ref)
            vise = [l for l in echecs(out) if motif in l]
            if code != 0 and vise and 'Traceback' not in out: ok += 1; print('  ok    %s : détectée (%s)' % (nom, vise[0][:110]))
            elif 'Traceback' in out: print('  ECHEC %s : le test plante au lieu d’échouer proprement (%s)' % (nom, out.strip().splitlines()[-1][:100]))
            else: print('  ECHEC %s : NON détectée par le contrôle visé (%s)' % (nom, echecs(out)[:1]))
    finally:
        shutil.rmtree(travail, ignore_errors=True)
    print('\n%d / %d' % (ok, n))
    sys.exit(0 if ok == n else 1)

main()
