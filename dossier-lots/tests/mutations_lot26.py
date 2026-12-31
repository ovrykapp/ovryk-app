"""LOT-26 (v245) : preuve que test_wod_lance.py sait échouer. Chaque mutation abîme UNE chose dans une COPIE des fichiers
servis (dossier temporaire, jamais les fichiers du dépôt) et lance test_wod_lance.py, qui doit échouer PAR LE CONTRÔLE
ATTENDU (motif dans une ligne ECHEC), sans plantage. Témoins : test_wod_lance.py et test_wod_resultats.py sont d'abord
lancés sur une copie NON abîmée et doivent tout réussir. Ancres = extraits de code, jamais de numéros de ligne ; une ancre
absente ou multiple compte comme un échec du script. Dernière ligne : « a / a » quand tout est vert.
Usage : python3 dossier-lots/tests/mutations_lot26.py   (playwright et le tag v244-stable requis ; aucun serveur à lancer)"""
import os, shutil, socket, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PY = sys.executable
HTML = 'index.html'

# (nom, test visé, fichier, [(ancre, remplacement)], motif attendu dans une ligne ECHEC)
MUTATIONS = [
    ('réinitialisation : ligne de la clé retirée', 'lance', HTML,
     [("    localStorage.removeItem('ovryk.wodLance');\n", "")], 'L16'),
    ('lecture : horodatage non contrôlé', 'lance', HTML,
     [("      if (!wodEntier(o.le, 1577836800000, 4102444800000)) return null;   /* de 2020 à 2100, entier */\n", "")], 'L1 25 valeurs hostiles'),
    ('lecture : clés en trop ou manquantes acceptées', 'lance', HTML,
     [("      if (cles.length !== WOD_LANCE_CLES.length || !cles.every(function (k) { return WOD_LANCE_CLES.indexOf(k) >= 0; })) return null;\n", "")], 'L1 25 valeurs hostiles'),
    ('lecture : signature mal formée acceptée', 'lance', HTML,
     [("      if (o.v !== 1 || typeof o.sig !== 'string' || !/^[0-9a-f]{8}$/.test(o.sig)) return null;", "      if (o.v !== 1) return null;")], 'L1 clé abîmée'),
    ('lecture : exception sur une clé abîmée', 'lance', HTML,
     [("      return { sig: o.sig, le: o.le };\n    } catch (e) { return null; }", "      return { sig: o.sig, le: o.le };\n    } catch (e) { throw e; }")], 'L1 25 valeurs hostiles'),
    ('Enregistrer visible sans lancement', 'lance', HTML,
     [("    if (wodEstLance(w, lance)) {\n      zone.appendChild(wodEl('span', 'wod-lance-etat', 'Lancé'));", "    if (true) {\n      zone.appendChild(wodEl('span', 'wod-lance-etat', 'Lancé'));")], 'L2 sans lancement'),
    ('écriture à l’ouverture de l’onglet', 'lance', HTML,
     [("    remplirActionsCarteWod(zone, w, lireLancementWod());\n", "    remplirActionsCarteWod(zone, w, lireLancementWod()); try { localStorage.setItem('ovryk.wodSettings', localStorage.getItem('ovryk.wodSettings') || '{}'); } catch (e2) {}\n")], 'L2 chargement'),
    ('clé avec l’identifiant du WOD au lieu de sa signature', 'lance', HTML,
     [("      else localStorage.setItem(WOD_LANCE_KEY, JSON.stringify({ v: 1, sig: sig, le: Date.now() }));", "      else localStorage.setItem(WOD_LANCE_KEY, JSON.stringify({ v: 1, sig: sig, le: Date.now(), id: 'w0001' }));")], 'L3 « Lancer »'),
    ('signature remplacée par l’empreinte (renumérotation)', 'lance', HTML,
     [("    var s = signatureWod(w);\n    return !!s && s === lance.sig;", "    var s = wodBib().empreinte(w);\n    return !!s && s === lance.sig;"),
      ("    var sig = signatureWod(w);\n    if (!sig) { wodMessage('Lancement indisponible", "    var sig = wodBib().empreinte(w);\n    if (!sig) { wodMessage('Lancement indisponible")], 'L10'),
    ('second lancement sans confirmation', 'lance', HTML,
     [("    if (lance) showConfirmModal('Remplacer le WOD lancé par celui-ci ?', faire, null, 'Remplacer', 'Annuler');\n    else faire();", "    faire();")], 'L5 second lancement'),
    ('Annuler le lancement sans effet', 'lance', HTML,
     [("      if (!ecrireLancementWod(null)) wodMessage('Le lancement", "      if (false) wodMessage('Le lancement")], 'L6'),
    ('lancement jamais effacé après un résultat', 'lance', HTML,
     [("      if (lance && m.sig && lance.sig === m.sig) ecrireLancementWod(null);", "      void lance;")], 'L7'),
    ('lancement effacé même si l’écriture du résultat échoue', 'lance', HTML,
     [("    if (ok) {\n      var lance = lireLancementWod();", "    if (true) {\n      var lance = lireLancementWod();")], 'L8 stockage plein'),
    ('échec d’écriture du lancement passé sous silence', 'lance', HTML,
     [("      return true;\n    } catch (e) { return false; }\n  }\n  /* le WOD w est-il", "      return true;\n    } catch (e) { return true; }\n  }\n  /* le WOD w est-il")], 'L9'),
    ('bouton Enregistrer périmé : formulaire ouvert sans lancement', 'lance', HTML,
     [("    if (w && wodEstLance(w, lireLancementWod())) ouvrirFormulaireResultatWod", "    if (true) ouvrirFormulaireResultatWod")], 'L19'),
    ('boutons de la carte à 30 px', 'lance', HTML,
     [("  .wod-carte-actions .wod-bouton-sec { width: 100%; min-height: 44px; }", "  .wod-carte-actions .wod-bouton-sec { width: 100%; min-height: 30px; height: 30px; }")], 'L17'),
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
        env = dict(os.environ, OVRYK_URL=url)
        args = {'lance': ['test_wod_lance.py', str(travail / ('l-' + site.name))],
                'resultats': ['test_wod_resultats.py']}[cible]
        try:
            r = subprocess.run([PY, str(HERE / args[0])] + args[1:], cwd=str(HERE), env=env, capture_output=True, text=True, timeout=900)
            return r.returncode, r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            return 124, ''
    finally:
        srv.kill()

def echecs(out): return [l for l in out.splitlines() if l.startswith('ECHEC')]

def main():
    travail = Path(tempfile.mkdtemp(prefix='ovryk-mut-lot26-'))
    ok = 0; n = 0
    sources = {HTML: (ROOT / HTML).read_text(encoding='utf-8')}
    try:
        print('Témoins (copie non abîmée, tout doit réussir) :')
        for cible in ('lance', 'resultats'):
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
