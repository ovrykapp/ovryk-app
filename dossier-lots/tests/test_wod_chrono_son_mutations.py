#!/usr/bin/env python3
"""v233 : mutations de « Bips en silencieux » (index.html). Chaque mutation est appliquée à une copie temporaire
du site (jamais au fichier suivi), servie sur un port libre ; test_wod_chrono_son.py y est lancé et doit échouer.
Le témoin (copie sans mutation) doit passer. Dernière ligne : « a / a » si tout est détecté et le témoin vert.
Usage : python3 dossier-lots/tests/test_wod_chrono_son_mutations.py"""
import os, shutil, socket, subprocess, sys, tempfile, time

RACINE = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
TEST = os.path.join(RACINE, 'dossier-lots', 'tests', 'test_wod_chrono_son.py')
A_COPIER = ['index.html', 'sw.js', 'manifest.json', 'icon-192.png', 'icon-512.png', 'favicon.png', 'apple-touch-icon.png', 'data', 'assets']

MUTATIONS = [
    ('remise à « auto » oubliée',
     "if (c.typePose) { poserTypeAudioWod('auto'); c.typePose = false; }", ""),
    ('élément qui continue après Terminer (sortie par la fin, le cap ou Terminer non traitée)',
     "      desactiverSonSilencieuxWod(c);   /* Terminer, cap, fin du WOD */\n", ""),
    ('type posé avant le contexte',
     "      (audio || reveillerAudioWod()).then(function () {\n        c.typeEnAttente = false;\n        if (wodChrono === c && c.sonActif) { poserTypeAudioWod('playback'); c.typePose = true; }\n      });",
     "      poserTypeAudioWod('playback'); c.typePose = true; c.typeEnAttente = false;\n      (audio || reveillerAudioWod());"),
    ('API absente non gérée',
     "    try { return !!navigator.audioSession && typeof navigator.audioSession.type === 'string'; } catch (e) { return false; }",
     "    return true;"),
    ('interrupteur éteint qui agit quand même',
     "    if (!c || !c.son || c.fini) return;\n    c.sonActif = true;", "    if (!c || c.fini) return;\n    c.sonActif = true;"),
]


def port_libre():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p


def lancer(html):
    d = tempfile.mkdtemp(prefix='ovryk-son-mut-')
    try:
        for f in A_COPIER:
            src = os.path.join(RACINE, f)
            if os.path.isdir(src): shutil.copytree(src, os.path.join(d, f))
            elif os.path.exists(src): shutil.copy(src, os.path.join(d, f))
        with open(os.path.join(d, 'index.html'), 'w', encoding='utf-8') as h:
            h.write(html)
        port = port_libre()
        srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], cwd=d,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            time.sleep(0.8)
            env = dict(os.environ, OVRYK_URL='http://127.0.0.1:%d/index.html' % port)
            r = subprocess.run([sys.executable, TEST], capture_output=True, text=True, env=env, cwd=RACINE)
            return r.returncode, r.stdout
        finally:
            srv.terminate(); srv.wait()
    finally:
        shutil.rmtree(d, ignore_errors=True)


def main():
    src = open(os.path.join(RACINE, 'index.html'), encoding='utf-8').read()
    ok = total = 1
    rc, out = lancer(src)
    if rc == 0:
        print('ok   témoin : copie sans mutation, tous les contrôles passent')
    else:
        ok -= 1; print('ECHEC témoin : la copie sans mutation échoue\n' + out[-800:])
    for nom, avant, apres in MUTATIONS:
        total += 1
        if src.count(avant) != 1:
            print('ECHEC %s : motif introuvable ou pas unique (%d)' % (nom, src.count(avant))); continue
        rc, out = lancer(src.replace(avant, apres, 1))
        echecs = [l for l in out.splitlines() if l.startswith('ECHEC')]
        if rc != 0 and echecs:
            ok += 1; print('ok   mutation détectée : %s (%d contrôle(s), dont « %s »)' % (nom, len(echecs), echecs[0][7:90]))
        else:
            print('ECHEC mutation non détectée : %s' % nom)
    print('%d / %d' % (ok, total))
    sys.exit(0 if ok == total else 1)


if __name__ == '__main__':
    main()
