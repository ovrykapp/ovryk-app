# Tests retirés à l'étape 7 de la refonte

Mise à jour (nettoyage groupé, point 1.9 du backlog) : les six fichiers ont été supprimés du dépôt (ils restent dans l'historique git, par exemple au commit dbd3e4d). Cette note est conservée ici ; les chemins ci-dessous sont ceux d'avant la suppression.

Ces six tests pilotaient des écrans qui n'existent plus dans l'application (routines, onglet Exercices, muscu, machines On Air, équivalents de salle). Ils étaient déjà en échec ou plantaient avant l'étape 7 : relancés sur le commit 82e2a23 (v192 plus la restauration), `test_cycles_routines` donnait 31 ok et 7 échecs, les cinq autres s'arrêtaient dès le premier écran retiré.

| Fichier | Ce qu'il couvrait | Pourquoi retiré |
|---|---|---|
| test_cycles_routines.py | confirmation de suppression d'une routine, recopie du 1RM (règle A) | passe par la liste des routines, masquée |
| test_cycles_programme.py | cycles hors programme, "Tirer mes cycles" filtré | attend le bouton Exercices du dock et la notion de routine |
| test_gym.py | choix de salle et équivalents (fiche exercice) | passe par l'onglet Exercices ; ligne d'équivalent masquée depuis v170 |
| test_accueil_salle.py | carte "Au programme" de l'Accueil | carte retirée à l'étape 2 |
| test_onair.py | machine On Air d'un créneau de routine | éditeur de routine masqué ; fixtures muscu supprimées par la purge |
| test_palier.py | palier de montée dans les réglages d'un exercice de routine | éditeur de routine masqué ; fixtures muscu |

Le code et les données correspondants sont conservés (routines, `onairExerciseId`, `gymEquivalentId`, `ROUTINES_UI_VISIBLE`). Pour rouvrir ces écrans un jour : remettre `ROUTINES_UI_VISIBLE = true`, rétablir un accès à l'onglet Exercices, puis réécrire les tests sur les écrans réels (les fixtures doivent être en catégorie Lifting et poser `ovryk.muscuPurge`).

Couverture de remplacement pour l'étape 7 : `dossier-lots/tests/test_etape7.py` (routines masquées mais conservées, équivalents des fonctions de l'ancienne page Exercices, ajout d'exercice dans Réglages, relance depuis l'historique).
