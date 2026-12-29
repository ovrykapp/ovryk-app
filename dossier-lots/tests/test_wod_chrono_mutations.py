#!/usr/bin/env python3
"""Lot 22, B-1 : mutations du moteur du chrono WOD (data/wod-chrono.js).

Chaque mutation est appliquée à une copie temporaire du moteur (jamais au fichier suivi), puis
test_wod_chrono_moteur.js est lancé sur cette copie : il doit échouer. Le témoin (copie sans mutation)
doit passer. Dernière ligne : « a / a » quand toutes les mutations sont détectées et le témoin vert.
Usage : python3 dossier-lots/tests/test_wod_chrono_mutations.py
"""
import os, subprocess, sys, tempfile

RACINE = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
MOTEUR = os.path.join(RACINE, 'data', 'wod-chrono.js')
TEST = os.path.join(RACINE, 'dossier-lots', 'tests', 'test_wod_chrono_moteur.js')

MUTATIONS = [
    ('repos après le dernier round',
     "if (w.repos && total > 1 && r < total - 1) ph('repos'", "if (w.repos && total > 1 && r < total) ph('repos'"),
    ('cap ignoré',
     'var limite = Math.min(ta, tf, capFin, finPlan);', 'var limite = Math.min(ta, tf, finPlan);'),
    ('durée de phase décalée',
     'if (p.duree !== null) fin = t + p.duree * 1000;', 'if (p.duree !== null) fin = t + p.duree * 1000 + 1000;'),
    ('bip manquant',
     'for (var s = 3; s >= 1; s--) if (b[i].fin - s * 1000 > b[i].debut)', 'for (var s = 2; s >= 1; s--) if (b[i].fin - s * 1000 > b[i].debut)'),
    ('empreinte ignorée à la reprise',
     ' || run.empreinte !== empreinte(w)) return null;', ') return null;'),
    ('annulation du dernier appui cassée',
     'if (ANNULABLES.indexOf(out[i][1]) >= 0) { out.splice(i, 1); break; }', 'if (ANNULABLES.indexOf(out[i][1]) >= 0) { break; }'),
]


def lancer(source):
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, 'wod-chrono.js')
        with open(f, 'w', encoding='utf-8') as h:
            h.write(source)
        r = subprocess.run(['node', TEST, '--moteur', f], capture_output=True, text=True, cwd=RACINE)
        return r.returncode, r.stdout


def main():
    src = open(MOTEUR, encoding='utf-8').read()
    ok = total = 0
    total += 1
    rc, out = lancer(src)
    if rc == 0 and 'CHRONO_OK' in out:
        ok += 1; print('ok   témoin : copie sans mutation, tous les contrôles passent')
    else:
        print('ECHEC témoin : la copie sans mutation échoue\n' + out[-600:])
    for nom, avant, apres in MUTATIONS:
        total += 1
        if src.count(avant) != 1:
            print('ECHEC %s : motif introuvable ou pas unique (%d)' % (nom, src.count(avant))); continue
        rc, out = lancer(src.replace(avant, apres, 1))
        echecs = [l for l in out.splitlines() if l.startswith('ECHEC')]
        if rc != 0 and echecs:
            ok += 1; print('ok   mutation détectée : %s (%d contrôle(s), dont « %s »)' % (nom, len(echecs), echecs[0][8:80]))
        else:
            print('ECHEC mutation non détectée : %s' % nom)
    print('%d / %d' % (ok, total))
    sys.exit(0 if ok == total else 1)


if __name__ == '__main__':
    main()
