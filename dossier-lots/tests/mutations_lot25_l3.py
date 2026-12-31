"""LOT-25, L-3 (v244) : preuve que test_wod_groupes.py, test_wod_signature.js et test_wod_modifier.py savent échouer.
Chaque mutation abîme UNE chose dans une COPIE des fichiers servis (dossier temporaire, jamais les fichiers du dépôt)
et lance le test visé, qui doit échouer PAR LE CONTRÔLE ATTENDU (motif dans une ligne ECHEC), sans plantage. Témoins :
chaque test est d'abord lancé sur une copie NON abîmée et doit tout réussir. Ancres = extraits de code, jamais de
numéros de ligne ; une ancre absente ou multiple compte comme un échec du script.
Dernière ligne : « a / a » quand tout est vert.
Usage : python3 dossier-lots/tests/mutations_lot25_l3.py   (playwright et les tags v242-stable, v243-stable requis ;
aucun serveur à lancer)"""
import os, shutil, socket, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PY = sys.executable
HTML, BIB = 'index.html', 'data/wod-bibliotheque.js'

# (nom, test visé, fichier, [(ancre, remplacement)], motif attendu dans une ligne ECHEC)
MUTATIONS = [
    ('signature : le nom compte', 'signature', BIB,
     [("  var SIG_SANS = { id: true, nom: true, categorie: true };", "  var SIG_SANS = { id: true, categorie: true };")], 'S4 nom changé'),
    ('signature : clés non triées', 'signature', BIB,
     [("      var ks = Object.keys(v).sort(), parts = [];", "      var ks = Object.keys(v), parts = [];")], 'S3 clés dans l’ordre inverse'),
    ('signature : calcul changé (autre départ du hash)', 'signature', BIB,
     [("      var s = texteCanonique(w, 0), h = 0x811c9dc5;", "      var s = texteCanonique(w, 0), h = 0x811c9dc4;")], 'S1 signature figée'),
    ('signature : exception sur une valeur hostile', 'signature', BIB,
     [("      return /^[0-9a-f]{8}$/.test(r) ? r : null;\n    } catch (e) { return null; }", "      return /^[0-9a-f]{8}$/.test(r) ? r : null;\n    } catch (e) { throw e; }")], 'S6'),
    ('sig jamais écrit à l’enregistrement', 'groupes', HTML,
     [("    if (m.sig !== undefined) brut.sig = m.sig;", "    void 0;")], 'G1 nouveau résultat'),
    ('sig ajouté à un ancien résultat modifié', 'groupes', HTML,
     [("    brut.date = date; brut.score = sc.score; brut.rx = f.rx;", "    brut.date = date; brut.score = sc.score; brut.rx = f.rx; if (!brut.sig) brut.sig = 'deadbeef';")], 'G1 ancien résultat modifié'),
    ('écriture à l’ouverture de la liste', 'groupes', HTML,
     [("    var cles = clesGroupesWod(liste);\n", "    var cles = clesGroupesWod(liste); if (liste.length) ecrireWodResultats(liste);\n")], 'G4'),
    ('écriture à l’ouverture d’un groupe', 'groupes', HTML,
     [("      if (wodGroupesOuverts[k] === true) delete wodGroupesOuverts[k]; else wodGroupesOuverts[k] = true;",
       "      if (wodGroupesOuverts[k] === true) delete wodGroupesOuverts[k]; else wodGroupesOuverts[k] = true; try { localStorage.setItem('ovryk.wodSettings', localStorage.getItem('ovryk.wodSettings') || '{}'); } catch (e2) {}")], 'G4'),
    ('groupes par empreinte seulement (sig ignoré)', 'groupes', HTML,
     [("      var s = r.sig || propres[r.empreinte] || table[r.empreinte];", "      var s = table[r.empreinte];")], 'G6 les deux résultats avec sig'),   # ancre mise à jour avec M1
    ('anciens résultats : pas de recherche dans le catalogue', 'groupes', HTML,
     [("        if (s && table[e] === undefined) table[e] = s;", "        void s;")], 'U2 groupe'),   # M1 : G3 réunit désormais par le voisin avec sig
    ('M1 : anciens sans sig, pas de recherche parmi les résultats avec sig', 'groupes', HTML,
     [("      var s = r.sig || propres[r.empreinte] || table[r.empreinte];", "      var s = r.sig || table[r.empreinte];")], 'U3 M1 catalogue absent'),
    ('cache du catalogue jamais renouvelé après un réimport', 'groupes', HTML,
     [("    if (wodSigCache.de === lu && wodSigCache.table) return wodSigCache.table;", "    if (wodSigCache.table) return wodSigCache.table;")], 'U4 cache'),
    ('badge Meilleur par empreinte (groupes ignorés)', 'groupes', HTML,
     [("      var k = (cles ? cles[r.id] : r.empreinte) + '|' + (r.rx ? 'rx' : 'adapte');", "      var k = r.empreinte + '|' + (r.rx ? 'rx' : 'adapte');")], 'G6 badge Meilleur'),
    ('badge Meilleur même pour un résultat seul', 'groupes', HTML,
     [("    Object.keys(groupes).forEach(function (k) { if (groupes[k].n >= 2) ids[groupes[k].meilleur.id] = true; });",
       "    Object.keys(groupes).forEach(function (k) { if (groupes[k].n >= 1) ids[groupes[k].meilleur.id] = true; });")], 'G8'),
    ('groupe : ligne « Meilleur adapté » absente', 'groupes', HTML,
     [("      [['rx', 'Meilleur Rx'], ['adapte', 'Meilleur adapté']].forEach(function (n) {", "      [['rx', 'Meilleur Rx']].forEach(function (n) {")], 'G3 un groupe pour le WOD'),
    ('bouton du groupe à 40 px', 'groupes', HTML,
     [("  .wod-res .wod-bouton-sec.wod-groupe-btn { align-self: stretch; min-height: 44px; }", "  .wod-res .wod-bouton-sec.wod-groupe-btn { align-self: stretch; }")], 'G7'),
    ('R1 : refus sans le message « trop long »', 'groupes', HTML,
     [("    if (brut.note && normaliserWodResultat(essai)) {", "    if (false) {")], 'G2 R1'),
    ('R1 : plafond de 700 caractères retiré', 'groupes', HTML,
     [("      if (JSON.stringify(out).length > WOD_RESULTAT_OCTETS) return null;\n", "")], 'U1 R1'),
    ('R3 : pastille seulement pour un identifiant absent', 'groupes', HTML,
     [("      if (ecrits && ecrits[r.id] !== JSON.stringify(r)) puces.appendChild", "      if (ecrits && !ecrits[r.id]) puces.appendChild")], 'G12 R3'),
    ('M9 : sig écrit sans être celui du WOD', 'modifier', HTML,
     [("      sig: signatureWod(w)\n", "      sig: '0badc0de'\n")], 'M9'),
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
    if cible == 'signature':
        try:
            r = subprocess.run(['node', str(HERE / 'test_wod_signature.js'), '--bibliotheque', str(site / BIB)], cwd=str(HERE), capture_output=True, text=True, timeout=120)
            return r.returncode, r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            return 124, ''
    port = port_libre()
    srv = subprocess.Popen([PY, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], cwd=str(site), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = 'http://127.0.0.1:%d/index.html' % port
    try:
        for _ in range(50):
            try: urllib.request.urlopen(url, timeout=1).read(1); break
            except Exception: time.sleep(0.1)
        env = dict(os.environ, OVRYK_URL=url, OVRYK_HTML=str(site / 'index.html'))
        env.pop('OVRYK_WOD_CATALOGUE', None)   # catalogue fictif seulement
        args = {'groupes': ['test_wod_groupes.py', str(travail / ('g-' + site.name))],
                'modifier': ['test_wod_modifier.py', str(travail / ('w-' + site.name))]}[cible]
        try:
            r = subprocess.run([PY, str(HERE / args[0])] + args[1:], cwd=str(HERE), env=env, capture_output=True, text=True, timeout=900)
            return r.returncode, r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            return 124, ''
    finally:
        srv.kill()

def echecs(out): return [l for l in out.splitlines() if l.startswith('ECHEC')]

def main():
    travail = Path(tempfile.mkdtemp(prefix='ovryk-mut-lot25-l3-'))
    ok = 0; n = 0
    sources = {HTML: (ROOT / HTML).read_text(encoding='utf-8'), BIB: (ROOT / BIB).read_text(encoding='utf-8')}
    try:
        print('Témoins (copie non abîmée, tout doit réussir) :')
        for cible in ('groupes', 'signature', 'modifier'):
            n += 1
            site = travail / ('temoin-' + cible); copie(site)
            code, out = lancer(cible, site, travail)
            if code == 0 and not echecs(out) and 'Traceback' not in out: ok += 1; print('  ok    %-10s %s' % (cible, (out.strip().splitlines() or ['?'])[-1]))
            else: print('  ECHEC %-10s %s' % (cible, (echecs(out) or out.strip().splitlines()[-3:])[:2]))
        print('\nMutations (chacune doit être détectée par le contrôle attendu, sans plantage) :')
        for i, (nom, cible, fichier, edits, motif) in enumerate(MUTATIONS):
            n += 1
            texte, manque = appliquer(sources[fichier], edits)
            if texte is None: print('  ECHEC ancre introuvable ou multiple : %s (%s)' % (nom, manque[:60])); continue
            site = travail / ('mut-%d' % i); copie(site)
            (site / fichier).write_text(texte, encoding='utf-8')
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
