# Audit de l'app et backlog

Audit fait le 2026-12-19 sur `main` (a4d495a plus la fusion de la PR #7, 5a6e419, v205). Rien n'a été modifié dans l'app : ce fichier est le seul changement de la branche `backlog`.

Méthode : lecture du code, comptages sur `index.html` (22 400 lignes : environ 15 500 de JavaScript, 5 800 de CSS, le reste en HTML) et relecture des tests. Les chiffres sont des ordres de grandeur issus de comptages automatiques, pas d'une relecture ligne à ligne. Je n'ai rien mesuré sur un iPhone réel (rendu, contrastes, taille de texte système).

Légende. Effort : petit (moins d'une demi-journée), moyen (une livraison), gros (un lot avec plan et approbation). Risque : risque pour vos données (clés `ovryk.*`, séances, cycles). Recommandation : faire, attendre (pas maintenant, ou une décision d'abord), abandonner.

## 1. Points connus

| # | Point | En une ligne | Effort | Risque données | Intérêt pour vous | Recommandation |
|---|---|---|---|---|---|---|
| 1.1 | EMOM sans vrai départ chaque minute | Une semaine EMOM démarre un repos de 60 s après chaque série validée, au lieu d'un départ à chaque minute pile (C25 S3, C28 S4, C30 S2, C34 S3, plus les cycles C3, C7, C14 et C17). | moyen | nul si on ne touche qu'à l'affichage ; l'écriture des séries ne change pas | moyen à fort pour ces quatre semaines | faire, après 1.3 (même minuteur) |
| 1.2 | Pause, tempo et tenue seulement dans la phase | Le texte de la phase (« pause 2 s sous les genoux ») s'affiche bien en séance, mais aucune série ne porte l'information. | petit à moyen | nul (champ optionnel dans le gabarit du cycle, rien dans les séances passées) | faible : la consigne est déjà lisible en séance | attendre |
| 1.3 | Minuteur de repos perdu au rechargement | `restTimerEndAt` n'existe qu'en mémoire : si iOS recharge la page ou tue l'app en arrière-plan, le compte à rebours disparaît. | petit | faible : une clé de plus, à ajouter à la liste effacée par Réinitialiser | fort en salle | faire |
| 1.4 | Le tirage du mouvement suivant ignore l'historique | `pickNextMovementFromPool` pondère par zones musculaires occupées par les cycles en cours, jamais par la date de la dernière séance : un mouvement fait la semaine dernière peut ressortir. | petit à moyen | nul (lecture seule des séances) | moyen | faire, après avoir tranché la règle (règle 9 : par exemple exclure ou alléger un mouvement fait dans les N derniers jours) |
| 1.5 | « Activer des cycles » en lot supprimé | Il reste du code prévu pour plusieurs mouvements d'un coup (`cyclesDrawnBatch`, « Relancer tout », sélection) qui sert maintenant à un seul mouvement. | petit pour nettoyer, gros pour réintroduire | faible | faible : chaque fin de cycle propose déjà le suivant | abandonner la réintroduction, nettoyer avec 2.1 |
| 1.6 | Code mort des routines | `ROUTINES_UI_VISIBLE = false` : 55 fonctions `*Routine*` (environ 1 080 lignes), plus de 1 000 mentions de « routine » dans le JavaScript et 146 dans le HTML et le CSS, sans écran d'entrée (mais certaines servent encore en coulisse, voir risque) ; les données et l'export des routines sont conservés. | gros | élevé : `launchRoutineSession` et `buildSessionFromRoutine` servent encore à relancer une séance depuis l'historique et à l'accueil, et l'export, l'import et la restauration portent les routines | nul tant que l'écran reste masqué | attendre ; si on tranche, un lot dédié avec plan (supprimer ou rouvrir, pas rester entre les deux) |
| 1.7 | Anciennes sauvegardes `ovryk.backup.*` | `migrateSchema` écrit chaque jour `ovryk.backup.<date>` (routines, exercices, réglages) et `ovryk.backup.forceCycles.<date>` ; aucune n'est jamais élaguée ni purgée de la muscu, seul Réinitialiser les efface. Elles s'accumulent dans `localStorage` (quota d'environ 5 Mo sur iOS) et gardent les exercices de muscu supprimés des écrans. | petit | moyen : on supprime des filets de sécurité | moyen (place, données résiduelles) | faire, voir « Comment purger » ci-dessous |
| 1.8 | Contrôle de cohérence des 1RM | Aucun contrôle : Push Press 35 sous Strict Press 55, Clean Pull 45 sous Power Clean 75, Power Snatch 45 au dessus de Squat Snatch 41, etc. donnent des kilos faux dans tous les cycles. | petit à moyen | nul si c'est un avertissement qui ne change aucune donnée | fort : les cycles par famille (C21 à C36) calculent tout à partir du 1RM | faire, règles à valider avec vous |
| 1.9 | Six tests retirés (`dossier-lots/tests/retires/`) | Ils pilotaient des écrans qui n'existent plus ; ils sont déjà en échec ou plantent, et restent dans l'historique git. | petit | nul | faible | faire : supprimer les six fichiers, garder la note `LISEZ-MOI.md` (ou la déplacer dans `docs/`) |

### Détails utiles

**1.1 EMOM.** Le chrono actuel est le minuteur de repos de la série (60 s). Un vrai EMOM demande un cycle « minute en cours, rep due, prochaine minute dans X s » qui se relance seul. À faire avec 1.3, sinon un rechargement casse la minute en cours.

**1.3 Minuteur.** Stocker `{ nom, total, finLe }` dans une clé `ovryk.restTimer` à chaque `startRestTimer`, la supprimer dans `stopRestTimer`, la relire au démarrage si la fin est dans le futur. Ajouter la clé à `wipeAppDataAndReload`.

**1.4 Tirage.** Règle à poser avant de coder (donnée métier) : exclusion stricte (par exemple 7 jours) ou simple baisse de poids dans `computeMovementDrawTable`. Jamais d'écriture : la date de dernière séance se lit dans `ovryk.sessions`.

**1.7 Comment purger proprement.**
1. Compter d'abord : dans la console de l'app, `Object.keys(localStorage).filter(function (k) { return k.indexOf('ovryk.backup.') === 0; }).length`.
2. Élagage automatique au démarrage, après la sauvegarde du jour : garder la copie du jour, les 14 dernières et la plus ancienne, supprimer le reste. Jamais avant que la copie du jour existe.
3. Les copies gardées contiennent encore les anciens exercices de muscu. Les purger comme le reste n'a pas de sens (c'est un filet) : après 14 jours elles disparaissent d'elles-mêmes.
4. Un bouton « Supprimer les anciennes copies » dans Réglages, avec confirmation, pour la première purge.
5. Hors périmètre : les points de restauration IndexedDB (autre mécanisme, déjà géré par le lot 16).
Touche aux sauvegardes : à traiter comme un lot à risque (un plan, votre accord, puis tout d'un bloc).

**1.8 Cohérence des 1RM.** Relations à valider avant de coder, chacune est un avertissement discret (fiche du mouvement et écran « Nouveau cycle »), jamais un blocage ni une correction :
- Push Press au moins égal à Strict Press.
- Push Jerk et Split Jerk au moins égaux à Push Press.
- Squat Clean au moins égal à Power Clean ; Squat Snatch au moins égal à Power Snatch.
- Clean Pull au moins égal à Power Clean (un tirage se charge plus qu'un épaulé).
- Clean & Jerk et Power Clean & Jerk au plus égaux au plus faible de l'épaulé et du jeté correspondants.
Ce sont des règles de pratique courante, pas des lois : à ajuster selon votre morphologie.

## 2. Autres défauts trouvés

| # | Défaut | En une ligne | Effort | Risque données | Recommandation |
|---|---|---|---|---|---|
| 2.1 | Fonctions jamais appelées | 16 fonctions n'apparaissent qu'à leur définition, environ 285 lignes : `buildPlateCalcPanel` (97 lignes, remplacée par « Chargement par côté »), `buildLiveObjectiveCard`, `setCyclesSelectedId`, `buildGymSwitch`, `getDeloadCyclesForWeek`, `getRoutineCycleLinks`, `buildCycleProgressBar`, `buildCycleLinkButton`, `computeNextRoutine`, `getLastRecordedGym`, `scheduleLiveRender`, `cancelScheduledLiveRender`, `isSameLocalDay`, `formatDurationHM`, `formatGymReplacedCount`, `countRoutineGymReplacements`. | petit | faible | faire, en un commit, avec la batterie complète |
| 2.2 | Textes périmés dans l'interface | « l'app tire un cycle parmi les 17 » à 3 endroits visibles (écran « Nouveau cycle ») alors que le tirage est dans C1 à C20, ou dans la famille du mouvement depuis v202. | petit | nul | faire (mérite d'être groupé avec 2.1) |
| 2.3 | Textes de muscu restés | 138 mentions de « muscu » dans le JavaScript (code conservé) ; côté visible : le filtre « Muscu » de l'historique, la légende « Muscu » du graphique de charge, « Créer une séance muscu » (écran de routines masqué). À vérifier sur l'écran : ils ne devraient pas apparaître avec une seule catégorie visible. | petit | nul | faire (relecture écran par écran, puis masquer ce qui reste) |
| 2.4 | Couleurs en dur | 17 règles CSS utilisent encore des `rgba(...)` ou des hex (fond de carte, pointillés des reps, bordures) alors que la règle 4 impose les variables de `:root`. | petit | nul | attendre (à reprendre quand on touche ces écrans) |
| 2.5 | Fonctions trop longues | 8 fonctions dépassent 100 lignes ; les plus longues : `openCycleEndPage` (environ 360), `buildRoutineExerciseBlock` (265, routines), `buildSetRow` (200), `openCycleDetailPage` (140). | gros | moyen (les écrans de fin de cycle et de séance sont à risque) | attendre : découper seulement quand on modifie la fonction, avec le test correspondant |
| 2.6 | Un seul fichier de 22 400 lignes | HTML, CSS et JavaScript ensemble, 712 fonctions : lourd à lire et à relire, mais c'est le choix de départ (une seule app installable, aucun outil de build). | gros | élevé | abandonner (décision d'architecture, à rouvrir seulement si la maintenance devient bloquante) |
| 2.7 | Lancement des tests | 24 scripts avec des arguments différents (dossier de captures, export, ancien `index.html`), serveur local à lancer à la main sur le port 8765, `test_cycles_20` qui attend l'export du 10/10 alors que les autres prennent celui du 03/12. | petit | nul | faire : un script `lancer-tests.sh` qui sert le site, passe les bons arguments et affiche un récapitulatif |
| 2.8 | Deux classements de mouvements | `MOVEMENT_FAMILIES` (tirage du mouvement suivant) et `CYCLE_FAMILIES` (cycles) classent Clean Pull, Overhead Squat et les jetés différemment. Voulu, mais facile à confondre. | petit | nul | attendre ; ajouter une note de commentaire à côté des deux listes |
| 2.9 | Dossier `dossier-lots/CLAUDE.racine-ancien.md` | Ancien fichier d'instructions de 12 Ko qui double `CLAUDE.md`. | petit | nul | faire (supprimer ou archiver) |
| 2.10 | Gestion d'erreur | Les lectures `localStorage` passent par `readJSON`/`writeJSON` (bon point). Une écriture refusée (stockage plein) renvoie `false` : 6 des 7 appels utilisent ce retour, mais je n'ai trouvé qu'une mention de « quota » et aucun message à l'écran qui explique pourquoi une séance ne s'enregistre pas. 15 `catch` ignorent l'erreur sur place. | moyen | faible | attendre ; le point 1.7 réduit le risque de stockage plein |
| 2.11 | Injection par les noms saisis | 178 affectations `innerHTML` pour 97 appels à `escapeHTML`. Je n'ai pas relu chaque cas : le risque réel est faible (données locales, usage personnel), mais chaque `innerHTML` qui contient un nom d'exercice ou une note doit passer par `escapeHTML`. | moyen | nul | faire en relecture ciblée (recherche de `innerHTML` près de `name` et `notes`) |

### Accessibilité sur iPhone

| # | Constat | Effort | Recommandation |
|---|---|---|---|
| 2.12 | En app installée, le zoom est bloqué : `user-scalable=no`, `maximum-scale=1` et les gestes de pincement sont annulés. Utile pour éviter un zoom involontaire en salle, mais impossible d'agrandir un texte. | petit | attendre : c'est un choix de confort, à garder ou non selon vos yeux |
| 2.13 | Quatre champs de saisie ont une police sous 16 px (chargement, reps, une zone de texte) : iOS zoome l'écran au toucher quand le zoom n'est pas bloqué. | petit | faire |
| 2.14 | Taille du texte système (Dynamic Type) non prise en compte : les tailles sont en pixels fixes. | gros | abandonner |
| 2.15 | 49 `aria-label` et 16 `role`, aucune image à décrire. Les boutons à icône seule, les barres de progression et le minuteur ne sont pas tous nommés pour VoiceOver. À vérifier avec VoiceOver sur un iPhone. | moyen | attendre |
| 2.16 | `prefers-reduced-motion` n'est géré qu'à 3 endroits. | petit | attendre |
| 2.17 | Cibles tactiles : 56 règles à 44 px ou plus (bon point), non mesuré sur l'ensemble des boutons. | petit | attendre |

## 3. Top 3 à faire en premier

1. **Minuteur de repos qui survit au rechargement (1.3).** Petit, très utile en salle, et c'est le préalable d'un vrai EMOM (1.1).
2. **Avertissement de cohérence des 1RM (1.8).** Les nouveaux cycles C21 à C36 transforment chaque 1RM en kilos : un 1RM faux donne des charges fausses sur toute la semaine. Lecture seule, aucune donnée modifiée. À valider avec vous : la liste des relations.
3. **Élagage des anciennes sauvegardes `ovryk.backup.*` (1.7).** Libère le stockage et supprime les restes de muscu. Lot à risque : un plan, votre accord, puis tout d'un bloc.

À grouper en un seul passage de nettoyage, sans risque, quand vous voulez : 2.1 (code mort), 2.2 (textes « parmi les 17 »), 2.7 (script de tests), 2.9 (ancien fichier) et la suppression des six tests de 1.9.

## Notes de nettoyage

* test_controle_1rm.py construit le chemin de l'export en dur (backups/, sans argument possible), contrairement aux autres tests : à passer en argument si on y touche.
