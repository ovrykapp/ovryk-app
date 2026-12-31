"""LOT-25, L-2 (v243) : preuve que test_wod_modifier.py (et les suites existantes des résultats) savent échouer.
Chaque mutation abîme UNE chose dans une COPIE de index.html (dossier temporaire, jamais les fichiers du dépôt) et lance
le test visé, qui doit échouer PAR LE CONTRÔLE ATTENDU (motif dans une ligne ECHEC), sans plantage. Témoins : chaque
test est d'abord lancé sur une copie NON abîmée et doit tout réussir. Ancres = extraits de code, jamais de numéros de
ligne ; une ancre absente ou multiple compte comme un échec du script.
Dernière ligne : « a / a » quand tout est vert.
Usage : python3 dossier-lots/tests/mutations_lot25_l2.py   (playwright requis ; aucun serveur à lancer)"""
import os, shutil, socket, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PY = sys.executable

# (nom, test visé, [(ancre, remplacement)], motif attendu dans une ligne ECHEC)
MUTATIONS = [
    ('sig refusé (clé absente de la liste des champs permis)', 'modifier',
     [("'empreinte', 'sig', 'rx', 'score', 'note'];", "'empreinte', 'rx', 'score', 'note'];")], 'U1 sig valide'),
    ('sig accepté sans contrôle de forme', 'modifier',
     [("      if (r.sig !== undefined && (typeof r.sig !== 'string' || !/^[0-9a-f]{8}$/.test(r.sig))) return null;\n", "")], 'U2'),
    ('sig perdu à la normalisation (lu mais pas gardé)', 'modifier',
     [("      if (r.sig !== undefined) out.sig = r.sig;", "      void 0;")], 'U1 sig valide'),
    ('sig ajouté aux enregistrements qui n’en ont pas', 'modifier',
     [("      if (r.sig !== undefined) out.sig = r.sig;", "      out.sig = r.sig !== undefined ? r.sig : '00000000';")], 'U1 enregistrement sans sig'),
    ('modification : écriture même sans changement', 'modifier',
     [("    if (JSON.stringify(rec) === JSON.stringify(ancien)) { fermerFormulaireResultatWod(); return; }\n", "")], 'M4 rien de changé'),
    ('modification : creeLe réécrit', 'modifier',
     [("    brut.date = date; brut.score = sc.score; brut.rx = f.rx;", "    brut.date = date; brut.score = sc.score; brut.rx = f.rx; brut.creeLe = Date.now();")], 'M3 id, creeLe'),
    ('modification : date future acceptée', 'modifier',
     [("    if (!wodDateValide(date) || date > wodAujourdhui(0)) { formulaireErreurWod('Choisis une date valide, au plus tard aujourd’hui.'); return; }\n    var sc = lireScoreFormulaireWod(f.meta.format);",
       "    if (!wodDateValide(date)) { formulaireErreurWod('Choisis une date valide, au plus tard aujourd’hui.'); return; }\n    var sc = lireScoreFormulaireWod(f.meta.format);")], 'M5 date future'),
    ('modification : résultat disparu recréé', 'modifier',
     [("    var ancien = infos.resultats.filter(function (x) { return x.id === f.editId; })[0];\n    if (!ancien) {",
       "    var ancien = infos.resultats.filter(function (x) { return x.id === f.editId; })[0] || f.copie;\n    if (!ancien) {"),
      ("    wodForm = { meta: { titre: r.titre, format: r.format }, rx: r.rx, fini: true, cap: false, editId: r.id };",
       "    wodForm = { meta: { titre: r.titre, format: r.format }, rx: r.rx, fini: true, cap: false, editId: r.id, copie: r };")], 'M6'),
    ('écriture à l’ouverture du formulaire de modification', 'modifier',
     [("    document.getElementById('wod-formulaire-titre').textContent = 'Modifier mon résultat';",
       "    document.getElementById('wod-formulaire-titre').textContent = 'Modifier mon résultat'; try { localStorage.setItem('ovryk.wodSettings', localStorage.getItem('ovryk.wodSettings') || '{}'); } catch (e) {}")], 'M2 ouvrir et fermer'),
    ('stockage plein : aucune alerte dans le panneau', 'modifier',
     [("      wodAlerteResultats = 'Stockage plein : ta modification n’est PAS enregistrée", "      void 'Stockage plein : ta modification n’est PAS enregistrée")], 'M7 stockage plein'),
    ('stockage plein : message de l’onglet jamais retiré après le réessai', 'modifier',
     [("(ton résultat|la suppression|ta modification)/", "(ton résultat|la suppression)/")], 'M7 réessai réussi : message'),
    ('restauration : modifiés jamais comptés', 'modifier',
     [("      return r && r.id && parId[r.id] !== undefined && parId[r.id] !== JSON.stringify(r);", "      return false;")], 'M11 écran'),
    ('restauration : ligne absente de la confirmation', 'modifier',
     [("        (infoWod.modifies > 0 ? ' ' + texteWodModifies(infoWod.modifies, st) : '') +\n", "")], 'M11 confirmation'),
    ('B3 : ancien texte « sont abîmés »', 'modifier',
     [("return 'données abîmées : ' + BACKUP_KEY_LABELS[key];", "return 'les ' + BACKUP_KEY_LABELS[key] + ' de la copie sont abîmés';")], 'U4'),
    ('boutons de la liste à 40 px', 'modifier',
     [("  .wod-res .wod-res-actions .wod-bouton-sec { flex: 1 1 0; min-height: 44px; }", "  .wod-res .wod-res-actions .wod-bouton-sec { flex: 1 1 0; }")], 'M8'),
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

def lancer(cible, site, travail):
    port = port_libre()
    srv = subprocess.Popen([PY, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], cwd=str(site), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = 'http://127.0.0.1:%d/index.html' % port
    try:
        for _ in range(50):
            try: urllib.request.urlopen(url, timeout=1).read(1); break
            except Exception: time.sleep(0.1)
        env = dict(os.environ, OVRYK_URL=url, OVRYK_HTML=str(site / 'index.html'))
        args = {'modifier': ['test_wod_modifier.py', str(travail / ('w-' + site.name))],
                'resultats': ['test_wod_resultats.py'],
                'restore': ['test_restore_resultats.py', str(travail / ('r-' + site.name))]}[cible]
        try:
            r = subprocess.run([PY, str(HERE / args[0])] + args[1:], cwd=str(HERE), env=env, capture_output=True, text=True, timeout=900)
            return r.returncode, r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            return 124, ''
    finally:
        srv.kill()

def echecs(out): return [l for l in out.splitlines() if l.startswith('ECHEC')]

def main():
    travail = Path(tempfile.mkdtemp(prefix='ovryk-mut-lot25-l2-'))
    ok = 0; n = 0
    source = (ROOT / 'index.html').read_text(encoding='utf-8')
    try:
        print('Témoins (copie non abîmée, tout doit réussir) :')
        for cible in ('modifier', 'resultats', 'restore'):
            n += 1
            site = travail / ('temoin-' + cible); copie(site)
            code, out = lancer(cible, site, travail)
            if code == 0 and not echecs(out) and 'Traceback' not in out: ok += 1; print('  ok    %-10s %s' % (cible, (out.strip().splitlines() or ['?'])[-1]))
            else: print('  ECHEC %-10s %s' % (cible, (echecs(out) or out.strip().splitlines()[-3:])[:2]))
        print('\nMutations (chacune doit être détectée par le contrôle attendu, sans plantage) :')
        for i, (nom, cible, edits, motif) in enumerate(MUTATIONS):
            n += 1
            texte, manque = appliquer(source, edits)
            if texte is None: print('  ECHEC ancre introuvable ou multiple : %s (%s)' % (nom, manque[:60])); continue
            site = travail / ('mut-%d' % i); copie(site)
            (site / 'index.html').write_text(texte, encoding='utf-8')
            code, out = lancer(cible, site, travail)
            vise = [l for l in echecs(out) if motif in l]
            if code != 0 and vise and 'Traceback' not in out: ok += 1; print('  ok    %s : détectée (%s)' % (nom, vise[0][:110]))
            elif 'Traceback' in out: print('  ECHEC %s : le test plante au lieu d’échouer proprement (%s)' % (nom, out.strip().splitlines()[-1][:100]))
            else: print('  ECHEC %s : NON détectée par le contrôle visé (%s)' % (nom, echecs(out)[:1]))
    finally:
        shutil.rmtree(travail, ignore_errors=True)
    print('\n%d / %d' % (ok, n))
    sys.exit(0 if ok == n else 1)

main()
