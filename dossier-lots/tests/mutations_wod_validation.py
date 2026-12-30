"""Retouches-3 (v240) : mutations des règles de validation du catalogue WOD (data/wod-bibliotheque.js).
Chaque mutation est appliquée à une copie temporaire de la bibliothèque (jamais au fichier suivi), puis
test_wod_validation.py est lancé sur cette copie (variable OVRYK_WOD_BIB) : il doit échouer. Le témoin
(copie sans mutation) doit passer. Les mutations « trop stricte » vérifient que les témoins verts
(22,5 kg, EMOM aux minutes non multiples) protègent ton vrai catalogue.
Dernière ligne : « a / a » quand toutes les mutations sont détectées et le témoin vert.
Usage : python3 dossier-lots/tests/mutations_wod_validation.py"""
import os, shutil, subprocess, sys, tempfile

RACINE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
BIB = os.path.join(RACINE, 'data', 'wod-bibliotheque.js')
TEST = os.path.join(RACINE, 'dossier-lots', 'tests', 'test_wod_validation.py')

MUTATIONS = [
    ('règle horloge du for time retirée',
     "if (w.format === 'for_time' && w.type === 'horloge' && w.horloge === undefined) ko(ou + 'horloge absente');", ''),
    ('quantités non entières de nouveau permises (s, m, cal)',
     'entier(q, LIMITES.quantite[c.unite])',
     "(c.unite === 'reps' ? entier(q, LIMITES.quantite.reps) : nombre(q, LIMITES.quantite[c.unite]))"),
    ('charge hors demi-kilo de nouveau permise',
     ' && Math.floor(c.kg * 2) === c.kg * 2', ''),
    ('règle des stations de l’EMOM retirée',
     'Object.keys(stations).length > w.minutes', 'false'),
    ('trop stricte : autant de stations que de minutes refusé',
     'Object.keys(stations).length > w.minutes', 'Object.keys(stations).length >= w.minutes'),
    ('trop stricte : minutes multiples des stations exigées',
     'Object.keys(stations).length > w.minutes', 'w.minutes % Object.keys(stations).length !== 0'),
    ('trop stricte : charges entières exigées',
     'Math.floor(c.kg * 2) === c.kg * 2', 'Math.floor(c.kg) === c.kg'),
]

def lancer(source):
    d = tempfile.mkdtemp(prefix='ovryk-mut-bib-')
    try:
        f = os.path.join(d, 'wod-bibliotheque.js')
        open(f, 'w', encoding='utf-8').write(source)
        env = dict(os.environ); env['OVRYK_WOD_BIB'] = f
        p = subprocess.run([sys.executable, TEST], capture_output=True, text=True, env=env)
        return p.returncode, p.stdout + p.stderr
    finally:
        shutil.rmtree(d, ignore_errors=True)

def main():
    src = open(BIB, encoding='utf-8').read()
    ok = 0; total = 1 + len(MUTATIONS)
    code, out = lancer(src)
    if code == 0:
        ok += 1; print('ok   témoin : copie sans mutation, tous les contrôles passent')
    else:
        print('ECHEC témoin : la copie sans mutation échoue\n' + out[-600:])
    for nom, motif, remplacement in MUTATIONS:
        if src.count(motif) != 1:
            print('ECHEC motif introuvable ou multiple (%d) : %s' % (src.count(motif), nom)); continue
        code, out = lancer(src.replace(motif, remplacement))
        echecs = [l for l in out.splitlines() if l.startswith('ECHEC')]
        if code != 0 and echecs:
            ok += 1; print('ok   mutation détectée : %s (%d contrôle(s), dont « %s »)' % (nom, len(echecs), echecs[0][7:90]))
        else:
            print('ECHEC mutation non détectée : %s' % nom)
    print()
    print('%d / %d' % (ok, total))
    sys.exit(0 if ok == total else 1)

main()
