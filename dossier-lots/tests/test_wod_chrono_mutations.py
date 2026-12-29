#!/usr/bin/env python3
"""Lot 22, B-1 : mutations du moteur du chrono WOD (data/wod-chrono.js).

Chaque mutation est appliquée à une copie temporaire du moteur ou de la bibliothèque (jamais au fichier suivi), puis
test_wod_chrono_moteur.js est lancé sur cette copie : il doit échouer. Le témoin (copie sans mutation)
doit passer. Dernière ligne : « a / a » quand toutes les mutations sont détectées et le témoin vert.
Usage : python3 dossier-lots/tests/test_wod_chrono_mutations.py
"""
import os, subprocess, sys, tempfile

RACINE = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
MOTEUR = os.path.join(RACINE, 'data', 'wod-chrono.js')
TEST = os.path.join(RACINE, 'dossier-lots', 'tests', 'test_wod_chrono_moteur.js')

BIB = os.path.join(RACINE, 'data', 'wod-bibliotheque.js')
# (nom, motif, remplacement[, fichier]) ; fichier 'bib' : la mutation porte sur la bibliothèque (estimation)
MUTATIONS = [
    ('repos après le dernier round',
     "if (v && total > 1 && r < total - 1) ph('repos', v,", "if (v && total > 1 && r < total) ph('repos', v,"),
    ('cap ignoré',
     'var limite = Math.min(ta, tf, capFin, finPlan);', 'var limite = Math.min(ta, tf, finPlan);'),
    ('durée de phase décalée',
     'if (p.duree !== null) fin = t + p.duree * 1000;', 'if (p.duree !== null) fin = t + p.duree * 1000 + 1000;'),
    # v235 : bips retirés, la mutation « bip manquant » disparaît ; le repère visuel est muté à sa place
    ('repère des 3 dernières secondes raccourci',
     'pos.restePhase <= 3000 && pos.restePhase > 0', 'pos.restePhase <= 2000 && pos.restePhase > 0'),
    ('repère de nouvelle phase raccourci à 1 s',
     'pos.dansPhase < 2000', 'pos.dansPhase < 1000'),
    ('repère allumé pendant la pause',
     "if (pos.etat === 'fin' || pos.etat === 'cap' || pos.etat === 'pause') return", "if (pos.etat === 'fin' || pos.etat === 'cap') return"),
    ('empreinte ignorée à la reprise',
     ' || run.empreinte !== empreinte(w)) return null;', ') return null;'),
    ('annulation du dernier appui cassée',
     'if (ANNULABLES.indexOf(out[i][1]) >= 0) { out.splice(i, 1); break; }', 'if (ANNULABLES.indexOf(out[i][1]) >= 0) { break; }'),
    # correctif v232, règle 1 (chrono puis estimation) et règle 2 (chrono puis estimation)
    ('EMOM : créneau de repos ignoré par le chrono',
     'reposEntre(r, total, bib().reposEntreRounds(w));', 'reposEntre(r, total);'),
    ('EMOM : créneau de repos ignoré par l’estimation',
     "if (w.format === 'emom') return w.minutes * 60 + reposEntreRounds(w) * Math.max(0, r - 1);",
     "if (w.format === 'emom') return w.minutes * 60 + (w.repos || 0) * Math.max(0, r - 1);", 'bib'),
    ('fenêtres : repos final du dernier round gardé par le chrono',
     'if (r === total - 1 && i > dernierMvt) return;', ''),
    ('fenêtres : repos final du dernier round gardé par l’estimation',
     'return somme() * r - reposFinal(w) + (w.repos || 0) * (r - 1);', 'return somme() * r + (w.repos || 0) * (r - 1);', 'bib'),
]


def lancer(source, bib=None):
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, 'wod-chrono.js')
        with open(f, 'w', encoding='utf-8') as h:
            h.write(source)
        cmd = ['node', TEST, '--moteur', f]
        if bib is not None:
            fb = os.path.join(d, 'wod-bibliotheque.js')
            with open(fb, 'w', encoding='utf-8') as h:
                h.write(bib)
            cmd += ['--bibliotheque', fb]
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=RACINE)
        return r.returncode, r.stdout


def main():
    src = open(MOTEUR, encoding='utf-8').read()
    bsrc = open(BIB, encoding='utf-8').read()
    ok = total = 0
    total += 1
    rc, out = lancer(src, bsrc)
    if rc == 0 and 'CHRONO_OK' in out:
        ok += 1; print('ok   témoin : copies sans mutation (moteur et bibliothèque), tous les contrôles passent')
    else:
        print('ECHEC témoin : la copie sans mutation échoue\n' + out[-600:])
    for m in MUTATIONS:
        nom, avant, apres = m[0], m[1], m[2]
        cible = bsrc if len(m) > 3 and m[3] == 'bib' else src
        total += 1
        if cible.count(avant) != 1:
            print('ECHEC %s : motif introuvable ou pas unique (%d)' % (nom, cible.count(avant))); continue
        if cible is bsrc: rc, out = lancer(src, bsrc.replace(avant, apres, 1))
        else: rc, out = lancer(src.replace(avant, apres, 1), bsrc)
        echecs = [l for l in out.splitlines() if l.startswith('ECHEC')]
        if rc != 0 and echecs:
            ok += 1; print('ok   mutation détectée : %s (%d contrôle(s), dont « %s »)' % (nom, len(echecs), echecs[0][8:80]))
        else:
            print('ECHEC mutation non détectée : %s' % nom)
    print('%d / %d' % (ok, total))
    sys.exit(0 if ok == total else 1)


if __name__ == '__main__':
    main()
