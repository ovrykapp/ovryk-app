---
description: Contrôles standard d'un lot puis rapport au format fixe, sans fusionner
argument-hint: [exports en arguments, par défaut ceux que Ruben a donnés dans la demande]
---

Livre le lot en cours selon la section « Workflow de livraison » de CLAUDE.md. Tu ne fusionnes jamais ici, sauf le cas de la fusion automatique décrit à l'étape 6.

Exports à utiliser : $ARGUMENTS (si vide, ceux donnés par Ruben plus haut dans la conversation ; s'il n'y en a aucun, demande-les avant de lancer la suite).

1. Vérifie que tu es sur une branche de lot (pas main), que la version est +1 et identique dans index.html (APP_VERSION) et sw.js (CACHE_VERSION), et que les fichiers ont été ajoutés un par un.
2. Lance `bash dossier-lots/tests/check.sh` et `python3 dossier-lots/tests/undef.py`.
3. Lance `./lancer-tests.sh` complet, au premier plan (attente par boucle sur pgrep si besoin, jamais en tâche oubliée), avec les exports en arguments. Une suite qui échoue pour une raison d'infrastructure se relance en entier ; note-le dans l'écart.
4. Vérifie : avant/après à 0 différence ; export du 03/12 identique à main (6 clés, C5 Deadlift semaine 2 et 1RM 130, C6 Back Squat semaine 2 et 1RM 110 inchangés, 10 séances, 5 routines, 256 exercices) ; 37 cycles gelés identiques ; recherche dans `git diff main` de secrets, jetons, clés privées, chemins personnels (`/Users/`) et noms de fichiers d'export : rien ne doit apparaître.
5. Pousse la branche et ouvre la PR avec `gh pr create` (corps terminé par la ligne d'attribution Claude Code), si elle n'existe pas déjà. Ne fusionne pas.
6. Fusion automatique : seulement si TOUT est vrai (a) la demande de Ruben contient « fusion auto autorisée », (b) le lot se limite à l'affichage ou à la documentation, sans aucune donnée, aucun stockage, aucune importation, aucune restauration, aucune sauvegarde, aucun cycle, aucun 1RM, aucune séance, aucun minuteur, (c) tout est vert, (d) la PR est `OPEN MERGEABLE CLEAN`. Dans ce cas, propose la fusion dans le rapport et applique `/fusionner` seulement si Ruben l'a écrit dans la demande ; sinon attends son go. Dans tous les autres cas, n'écris pas « je peux fusionner » : attends le go de Ruben après son export.
7. Rends le rapport, court, dans cet ordre et sans lister tout ce qui passe :
   - **Décisions nécessaires** de Ruben (ou « aucune »)
   - **Ce qui a changé** (quelques lignes)
   - **Écarts**
   - **Non prouvé**
   - **Tests manuels à faire sur iPhone**
   Les contrôles verts tiennent en une ligne (« suite complète : N suites ok »). Un échec est détaillé. Termine par le lien de la PR et `python3 -m http.server 8765`.
