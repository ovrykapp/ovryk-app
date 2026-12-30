# Ovryk

Application de suivi de musculation et d'haltérophilie. Fichier unique index.html (HTML, CSS puis JavaScript, sans framework), données dans localStorage (clés ovryk.*), application installable (manifest.json, sw.js et les icônes, tous suivis par git à la racine du dépôt).

## À lire avant toute modification

1. dossier-lots/00-LIRE-EN-PREMIER.md puis dossier-lots/METHODE.md.
2. dossier-lots/ETAT-DES-LIEUX.md, MODELE-DE-DONNEES.md, REGLES-METIER.md, DECISIONS-A-PRENDRE.md, ECRANS-A-ADAPTER.md.
3. Le lot demandé : dossier-lots/lots/LOT-NN.md, et ses images dans dossier-lots/maquette/.

L'avancement se suit dans dossier-lots/PLAN.md. État au 2026-12-30 : app en ligne = v240-stable (tag v240-stable, fusion 9ce2f48), CACHE_VERSION v240, tout est poussé (main seulement, les branches wod-a, wod-b, wod-son, wod-sans-bip, wod-retouches, wod-c, retouches-3 restent locales). LOT-24 (retrait du chrono intégré des WOD, LOT-24.md, décision de Ruben du 2026-12-30, il fait le chrono dans une autre application) : R-1 (v241, empreinte et capSecondes déplacées dans data/wod-bibliotheque.js, corps inchangés, utilisées par les résultats ; point M2 fait), R-2 (v242, chrono retiré : data/wod-chrono.js et son entrée du précache, écran, bouton Start, reprise, Wake Lock ; ovryk.wodRun plus jamais lue ni écrite, effacée seulement à la réinitialisation) et R-3 (mutations et documentation) faits en local sur la branche retrait-chrono, ni poussés ni fusionnés ; audit Opus avant tout push ; point de retour pour rétablir le chrono : tag v240-stable. Retouches-3 (v240, PLAN.md section « Retouches-3 ») : livrées, auditées par Opus (SÛR POUR PUSH, aucun important), fusionnées après le « go » de Ruben ; L-1 (outil : liens symboliques refusés, .gitignore, notes de tests) et L-2 (validation du catalogue : horloge du for time, quantités entières, charges au demi-kilo, EMOM refusé seulement avec plus de stations que de minutes ; bouton « Supprimer le catalogue illisible » qui ne retire que ovryk.wodCatalog ; alerte de stockage plein des résultats retirée après un réessai réussi) ; L-3 abandonnée (ligne « Annuler la dernière restauration » : limite connue) ; mineurs M1 à M3 et remarques R1 à R6 dans le backlog de PLAN.md. Lot C (résultats de WOD saisis à la main, LOT-23.md) : terminé, livraisons C-1 v237 (clé ovryk.wodResults dans DB_KEYS, facultative, exportée et sauvegardée en ligne seulement si elle contient un résultat valide, restaurée avec confirmation explicite quand elle remplace des résultats ; migrateSchema non touché ; ovryk.wodCatalog reste hors DB_KEYS), C-2 v238 (bouton « Enregistrer mon résultat » sur chaque carte, formulaire, « Mes résultats », badge Meilleur, suppression avec confirmation, aucun lien avec le chrono) et C-3 v239 (corrections de l'audit Opus : alerte de stockage plein dans le panneau « Mes résultats », date pas après aujourd'hui, invalides et plafond de 500 comptés à part à la restauration, libellé du bandeau stockage plein) ; audité par Opus (SÛR APRÈS CORRECTIONS, corrections faites en v239), fusionné après l'export de test et le « go » de Ruben ; limites connues M1, M4, R1 notées dans LOT-23.md. Lot 20 (module WOD, livraisons A-1 v227, A-2 v228, A-3 v229, LOT-20.md) : terminé, audité par Opus (SÛR POUR PUSH, aucun critique), fusionné et poussé, tag v229-stable ; mineurs de l'audit notés dans PLAN.md (« Lot 20 : mineurs de l'audit Opus »). Lot 22 (chrono des WODs, livraisons B-1 v230, B-2 v231 et correctif v232, LOT-22.md) : terminé, audité par Opus (SÛR POUR PUSH, aucun critique), fusionné et poussé, tag v232-stable ; mineurs de l'audit notés dans PLAN.md (« Lot 22 : mineurs de l'audit Opus »). v233 (bips en silencieux) : ABANDONNÉ le 2026-12-29 (impossible pour une app web sur iPhone sans couper Spotify, voir LOT-22.md, ne pas retenter), retiré par git revert ; v234 servait les fichiers de v232-stable à part le numéro de version. v235 (2026-12-29, décision de Ruben, exception accordée à la règle de ne supprimer aucune fonction) : bips du chrono WOD retirés entièrement (wodBip, reveillerAudioWod, planifierBipsWod, bipsEntre et reel du moteur, message sur l'interrupteur de sonnerie), Ruben utilise une autre application pour le son ; repère visuel renforcé (3 dernières secondes : cadre, chiffres qui battent ; nouvelle phase pendant 2 s) ; le chrono WOD ne touche à aucun AudioContext et ne vibre jamais ; minuteur de repos et EMOM de séance inchangés (son et vibration) ; liste complète dans LOT-22.md. v236 (2026-12-30) : retouches d'affichage de l'onglet WOD (filtre « Cardio » à la place de « Mixte », sous-titre « tirés dans ton catalogue », singulier à 1 WOD, voir LOT-20.md) ; test « chrono périmé : ignoré » à surveiller (PLAN.md), clos en v242 (test retiré avec le chrono). Anti-recopie : fichiers de référence fournis par Ruben, passés en arguments, jamais nommés dans le dépôt. Cycles liés au programme : livraisons 1 (v148) et 2 (v149) et correctif séance (v150) faits, audités, poussés. Lots 00 à 13, 16 et 17 faits (ainsi que la livraison E après le lot 07 et le sélecteur de jours de l'éditeur de routine, deux livraisons hors périmètre initial). Lot 16 (sauvegarde en ligne et nettoyage, livraisons 1 et 2 et correctif D) : terminé, audité, poussé, tag v138-stable. Lot 18 (choix de la salle Indé / On Air et équivalents d'exercices, LOT-18.md) : terminé, audité par Opus (SÛR, aucun bloquant), poussé, tags v142-stable puis v143-stable (livraison 4, pilule de salle sur l'Accueil) et v144-stable (mini-correctif sessionVolume et libellé d'export), décisions prises pendant le lot validées par Ruben. Lot 15 (import CSV Hevy et Strong) : abandonné (décision de Ruben, pas d'historique à importer). Lot 14 : terminé pour l'usage réel (livraisons 1 Réglages et 3 Barre et disques faites ; 2, 4 et 5 abandonnées le 2026-10-16 par Ruben : doublon avec les réglages par exercice, à rouvrir seulement si un besoin réel apparaît en salle, la 4 seulement si un disque est retiré). Prochaine étape : audit Opus du LOT-24 puis export de test et « go » de Ruben avant fusion ; tests manuels du lot C et de v240 sur iPhone par Ruben (onglet WOD avec les 460 WODs, charges au demi-kilo, enregistrement d'un résultat par format, restauration d'un export avec résultats, stockage plein si possible). Test test_anneau_repos.py à surveiller (échec intermittent, PLAN.md). Mis de côté le 2026-10-16 par Ruben, pas urgent (décisions déjà prises, voir « Backlog non planifié » de PLAN.md) : repos des supersets, statistiques en plage. Suite de tests de la restauration locale : faite (dossier-lots/tests/test_restore_*.py et mutations_restore.py, voir LOT-16.md). Chantier « gardes de lecture / écran de secours » : ABANDONNÉ sur décision de Ruben (disproportionné pour une app à usage personnel ; 13 variantes de données abîmées font encore planter le démarrage, risque accepté ; ne le reprendre que si l'app plante réellement sur ses données, ne pas le reproposer). Backlog laissé de côté (ne pas proposer) : calendrier de chaleur, compte à rebours, recherche globale, mesures corporelles, export PDF, flèches de l'éditeur. Ne jamais traiter plus d'un lot à la fois.

## Structure du projet

* index.html : l'application. Section "SKIN MAQUETTE" en fin de style pour le design.
* outils/ : verifier-cycles.js (contrôle des 12 cycles), extraire-cycles.js, generer-docs-cycles.js (écrit docs/CYCLES.md), exporter-cycles-json.js (écrit data/cycles_generiques.json).
* data/cycles_generiques.json et docs/CYCLES.md : fichiers générés depuis index.html. La source de vérité est FORCE_CYCLES dans index.html. Après toute modification des cycles, relancer les deux scripts de génération.
* docs/DESIGN.md : palette, polices, formes.
* sauvegarde/index.original.html : le fichier d'origine, avec les cycles A à E seulement. Ne jamais le modifier.
* dossier-lots/ : plan, règles et lots. dossier-lots/tests/smoke.py : test de fonctionnement.

## Règles

1. Un seul lot à la fois. Lot d'interface pur (affichage, styles, navigation, aucun changement de données, de cycles, de séances ni de règles métier) : plan, code, vérifications puis commit en local, sans attendre de validation. Lot à risque (migrateSchema, cycles, séances, R4, R12, popup de test, séance en cours, export, import, sauvegardes, écriture dans des données existantes) : un seul plan couvrant tout le lot, attendre l'approbation, puis enchaîner toutes les livraisons du lot sans s'arrêter entre elles. En cas de doute, traiter comme à risque. (règle du 2026-10-10)
2. Ne jamais changer le format des clés ovryk.* sans migration idempotente testée avec un vrai export. Ne jamais supprimer ni renommer les identifiants 'A' à 'E' : des cycles en cours les utilisent. Seul le nom affiché change (A = Cycle 13, B = 14, C = 15, D = 16, E = 17).
3. Durée d'un cycle : toujours cycleLength(cycle.cycle_actif), jamais un 6 écrit en dur.
4. Aucune couleur en dur : variables de :root et section SKIN MAQUETTE. Orange = action principale et muscu, bleu = cycles et haltérophilie.
5. Textes affichés en français, sans emoji ni tiret long.
6. Les séances passées ne se réécrivent jamais : le 1RM est figé dans oneRepMaxSnapshot.
7. Après chaque étape : vérifier la syntaxe du script (extraire le script de index.html et lancer node --check), node outils/verifier-cycles.js, puis python dossier-lots/tests/smoke.py index.html.
8. Augmenter la version du cache dans sw.js à chaque livraison (chaque commit, pas seulement en fin de lot).
9. En cas de règle ambiguë sur les données ou les règles métier : poser la question, ne pas choisir. Pas de question à choix multiple pour un détail d'interface : prendre l'option recommandée. Ne demander que si le choix touche aux données, aux règles métier, ou supprime une fonction existante. (règle du 2026-10-10)
10. Garde-fous constants, sur tout lot : aucun champ existant supprimé ou renommé, champs nouveaux optionnels avec valeur par défaut, migrateSchema idempotent avec sauvegarde, aucune valeur existante écrasée, aucun interrupteur ou bouton qui ne fait rien, aucune écriture à l'ouverture d'un écran. Tests sur la copie locale avec l'export de backups/, jamais sur l'app installée. (règle du 2026-10-10)
11. Rapport de fin de lot, court : ce qui a changé, ce qui est testé, ce qui n'est pas prouvé, 6 tests manuels, commande pour servir le site en local. Pas de rapport intermédiaire entre les livraisons d'un même lot sauf blocage. Les états des lieux demandés sont inclus dans ce rapport. (règle du 2026-10-10)
12. Ne jamais pousser (git push) sans accord explicite, même quand le commit local est automatique (règle 1). (règle du 2026-10-10)
13. Bug trouvé hors du lot en cours : le noter dans dossier-lots/PLAN.md et continuer, sauf s'il casse des données existantes — alors s'arrêter et prévenir. (règle du 2026-10-10)
14. Toute nouvelle écriture de routine dans l'éditeur doit partir d'une relecture de la routine au moment de l'écriture, ou appeler syncEditorRoutine après écriture. Sinon la copie partagée routineEditorLive devient périmée et écrase le nom ou les jours (défaut corrigé en v122). Les changements de jours seuls passent par updateRoutineWeekdays et ne touchent jamais updatedAt. (règle du 2026-10-10)

## Workflow de livraison

Règles fixes, valables pour tout lot sans qu'il soit besoin de les répéter. Elles complètent les règles ci-dessus.

1. Une branche et une PR par lot. Jamais de travail direct sur main.
2. Fusion : `gh pr merge N --merge`, jamais squash, jamais force push. Les tags `archive/charge-semaines` et `archive/secours-charge` restent.
3. Fichiers ajoutés un par un avec `git add <fichier>`, jamais `git add -A` ni `git add .`.
4. Version +1 à chaque livraison, identique dans `index.html` (APP_VERSION) et `sw.js` (CACHE_VERSION).
5. Contrôles après chaque étape : `bash dossier-lots/tests/check.sh` (SYNTAX_OK, CYCLES_OK, WOD_OK, EMPREINTE_OK, SMOKE_OK) et `python3 dossier-lots/tests/undef.py` (UNDEF_OK). Avant d'ouvrir la PR : `./lancer-tests.sh` complet, au premier plan, avec les exports de Ruben passés en arguments (jamais écrits dans un fichier du dépôt). Une suite qui échoue pour une raison d'infrastructure (navigateur qui ne démarre pas) se relance en entier et se signale.
6. Les résultats suivants sont exigés dans chaque rapport de lot : avant/après à 0 différence ; export du 03/12 identique à main (6 clés, C5 Deadlift en semaine 2 avec 1RM 130 et C6 Back Squat en semaine 2 avec 1RM 110 inchangés, 10 séances, 5 routines, 256 exercices) ; les 37 cycles gelés identiques à `outils/gel-cycles.json`.
7. Le dépôt est public : aucun secret, aucun jeton, aucune clé privée, aucun chemin personnel ni nom de fichier d'export dans le diff. À vérifier par une recherche dans `git diff main` avant chaque push.
8. Jamais de fusion sans le « go » de Ruben, donné après son propre export de test. Exception unique : la fusion automatique ci-dessous.
9. Le Worker (notifications push) n'est jamais modifié sans donner à Ruben les commandes de redéploiement. Aucun `wrangler login` ni `wrangler deploy` lancé par Claude, aucun compte créé.
10. Fusion automatique : pour un lot limité à l'affichage ou à la documentation, sans aucune donnée, aucun minuteur, aucun stockage, `/livrer` peut proposer la fusion quand tout est vert, mais seulement si la demande de Ruben contient les mots « fusion auto autorisée ». Les lots qui touchent aux données, au stockage, à l'import, à la restauration, aux sauvegardes, aux cycles, aux 1RM, aux séances ou aux minuteurs ne se fusionnent jamais sans le go de Ruben, même si ces mots sont présents.

### Format fixe des rapports

Court, dans cet ordre, sans liste de tout ce qui passe :

1. **Décisions nécessaires** de Ruben (ou « aucune »).
2. **Ce qui a changé**, en quelques lignes.
3. **Écarts** par rapport à la demande ou au plan.
4. **Non prouvé** : ce que les tests ne couvrent pas.
5. **Tests manuels à faire sur iPhone**.

Les contrôles qui passent tiennent en une ligne (« suite complète : N suites ok »). Un échec, lui, est détaillé. Le lien de la PR et la commande pour servir le site (`python3 -m http.server 8765` à la racine du dépôt) terminent le rapport.

### Commandes

* `/livrer` : contrôles standard puis rapport au format fixe, sans fusionner (fichier `.claude/commands/livrer.md`).
* `/fusionner N` : fusion de la PR N après vérification, nettoyage des branches et contrôle de GitHub Pages (fichier `.claude/commands/fusionner.md`).

## Les 17 cycles

* 17 cycles au total : les 12 génériques ('1' à '12') et les anciens A à E, affichés Cycle 13 à Cycle 17 (6 semaines, test inclus en semaine 6). Tous entrent dans le tirage, sans répéter le cycle qui vient de finir. L'affichage 13 à 17, l'extension de verifier-cycles.js à 17 cycles et le tirage parmi les 17 sont à faire au lot 07 (Activation et tirage des cycles), pas avant : les lots 02 et 03 n'y touchent pas.

* Applicables à n'importe quel mouvement, clés '1' à '12' dans FORCE_CYCLES. Le tirage choisit le cycle ; seul l'écran de fin de cycle peut aussi proposer le mouvement suivant (livraison 3), qui remplace le mouvement terminé dans ses routines après confirmation.
* 8 semaines, test 1RM en semaine 8 : cycles 1, 2, 6, 7. 7 semaines, test 1RM séparé en semaine 7 : cycles 3, 4, 5, 8, 9, 10, 11. 6 semaines, test inclus : cycle 12.
* Les vagues du type 3-2-1 sont lues comme 3 reps, 2 reps puis 1 rep.
