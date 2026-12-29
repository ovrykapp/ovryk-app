# Ovryk

Application de suivi de musculation et d'haltérophilie. Fichier unique index.html (HTML, CSS puis JavaScript, sans framework), données dans localStorage (clés ovryk.*), application installable (manifest.json, sw.js et les icônes, tous suivis par git à la racine du dépôt).

## À lire avant toute modification

1. dossier-lots/00-LIRE-EN-PREMIER.md puis dossier-lots/METHODE.md.
2. dossier-lots/ETAT-DES-LIEUX.md, MODELE-DE-DONNEES.md, REGLES-METIER.md, DECISIONS-A-PRENDRE.md, ECRANS-A-ADAPTER.md.
3. Le lot demandé : dossier-lots/lots/LOT-NN.md, et ses images dans dossier-lots/maquette/.

L'avancement se suit dans dossier-lots/PLAN.md. État au 2026-12-29 : app en ligne = v233-stable (commit de fusion 98b4b56), CACHE_VERSION v233, tout est poussé (main seulement, les branches wod-a, wod-b et wod-son restent locales). Lot 20 (module WOD, livraisons A-1 v227, A-2 v228, A-3 v229, LOT-20.md) : terminé, audité par Opus (SÛR POUR PUSH, aucun critique), fusionné et poussé, tag v229-stable ; mineurs de l'audit notés dans PLAN.md (« Lot 20 : mineurs de l'audit Opus »). Lot 22 (chrono des WODs, livraisons B-1 v230, B-2 v231 et correctif v232, LOT-22.md) : terminé, audité par Opus (SÛR POUR PUSH, aucun critique), fusionné et poussé, tag v232-stable ; mineurs de l'audit notés dans PLAN.md (« Lot 22 : mineurs de l'audit Opus »). v233 (bips du chrono en mode silencieux de l'iPhone, interrupteur « Bips en silencieux » sur l'écran du chrono, LOT-22.md) : audité par Opus (SÛR POUR PUSH, aucun critique ni important), fusionné et poussé, tag v233-stable ; mineurs notés dans PLAN.md (« v233 : mineurs de l'audit Opus »). Anti-recopie : fichiers de référence fournis par Ruben, passés en arguments, jamais nommés dans le dépôt. Cycles liés au programme : livraisons 1 (v148) et 2 (v149) et correctif séance (v150) faits, audités, poussés. Lots 00 à 13, 16 et 17 faits (ainsi que la livraison E après le lot 07 et le sélecteur de jours de l'éditeur de routine, deux livraisons hors périmètre initial). Lot 16 (sauvegarde en ligne et nettoyage, livraisons 1 et 2 et correctif D) : terminé, audité, poussé, tag v138-stable. Lot 18 (choix de la salle Indé / On Air et équivalents d'exercices, LOT-18.md) : terminé, audité par Opus (SÛR, aucun bloquant), poussé, tags v142-stable puis v143-stable (livraison 4, pilule de salle sur l'Accueil) et v144-stable (mini-correctif sessionVolume et libellé d'export), décisions prises pendant le lot validées par Ruben. Lot 15 (import CSV Hevy et Strong) : abandonné (décision de Ruben, pas d'historique à importer). Lot 14 : terminé pour l'usage réel (livraisons 1 Réglages et 3 Barre et disques faites ; 2, 4 et 5 abandonnées le 2026-10-16 par Ruben : doublon avec les réglages par exercice, à rouvrir seulement si un besoin réel apparaît en salle, la 4 seulement si un disque est retiré). Prochaine étape : validation iPhone des bips en silencieux (interrupteur de sonnerie sur silencieux, musique coupée puis rendue à la sortie, appel ou Siri pendant le WOD), puis lot C (résultats) ou retouches d'affichage, au choix de Ruben. Mis de côté le 2026-10-16 par Ruben, pas urgent (décisions déjà prises, voir « Backlog non planifié » de PLAN.md) : repos des supersets, statistiques en plage. Suite de tests de la restauration locale : faite (dossier-lots/tests/test_restore_*.py et mutations_restore.py, voir LOT-16.md). Chantier « gardes de lecture / écran de secours » : ABANDONNÉ sur décision de Ruben (disproportionné pour une app à usage personnel ; 13 variantes de données abîmées font encore planter le démarrage, risque accepté ; ne le reprendre que si l'app plante réellement sur ses données, ne pas le reproposer). Backlog laissé de côté (ne pas proposer) : calendrier de chaleur, compte à rebours, recherche globale, mesures corporelles, export PDF, flèches de l'éditeur. Ne jamais traiter plus d'un lot à la fois.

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

## Les 17 cycles

* 17 cycles au total : les 12 génériques ('1' à '12') et les anciens A à E, affichés Cycle 13 à Cycle 17 (6 semaines, test inclus en semaine 6). Tous entrent dans le tirage, sans répéter le cycle qui vient de finir. L'affichage 13 à 17, l'extension de verifier-cycles.js à 17 cycles et le tirage parmi les 17 sont à faire au lot 07 (Activation et tirage des cycles), pas avant : les lots 02 et 03 n'y touchent pas.

* Applicables à n'importe quel mouvement, clés '1' à '12' dans FORCE_CYCLES. Le tirage choisit le cycle ; seul l'écran de fin de cycle peut aussi proposer le mouvement suivant (livraison 3), qui remplace le mouvement terminé dans ses routines après confirmation.
* 8 semaines, test 1RM en semaine 8 : cycles 1, 2, 6, 7. 7 semaines, test 1RM séparé en semaine 7 : cycles 3, 4, 5, 8, 9, 10, 11. 6 semaines, test inclus : cycle 12.
* Les vagues du type 3-2-1 sont lues comme 3 reps, 2 reps puis 1 rep.
