# LOT 20. Module WOD

Statut (2026-12-29) : livraisons A-1 (v227), A-2 (v228) et A-3 (v229) faites en local sur la branche wod-a, non fusionnées, non poussées. Arrêt pour l'audit Opus et l'export de sécurité de Ruben, avant tout push. Le lot A2 (Modifier) est repoussé après B (décision de Ruben).

Règles de livraison propres à ce lot (décision de Ruben) : branche locale, pas de PR, fusion dans main en local après son go, aucun push à aucun moment sans son accord ; arrêt après A-3 pour l'audit Opus et son export de sécurité.

## Principe : catalogue 100 % privé

Le catalogue est fait des vrais WODs de la programmation de Ruben, mais rien de cette programmation n'entre dans le dépôt ni dans un commit : ni WOD, ni squelette, ni nom de WOD, ni texte. Le dépôt contient seulement :

* data/wod-bibliotheque.js : mouvements génériques (nom exact, famille, matériel, modalité, partie du corps, unité, secondes par unité, charge Rx homme), estimation du temps, validation stricte d'un catalogue (partagée par l'outil et l'import). Précaché par sw.js. Chargé par l'app à partir de A-2.
* outils/construire-catalogue-wod.js : code et table de remplacement, aucune donnée.
* outils/verifier-wod.js (lancé par check.sh, ligne WOD_OK) et outils/anti-recopie-wod.js (reçoit en argument le programme et le catalogue privés).
* dossier-lots/tests/fixtures : un programme et un catalogue fictifs, inventés pour les tests.

Le .gitignore bloque catalogue-wod*.json, *.programme.txt et programmation*.txt, sauf les deux fichiers fictifs.

## Construction du catalogue privé (hors dépôt)

node outils/construire-catalogue-wod.js <programme .txt> <catalogue .json>, lecture et écriture seulement dans le dossier privé WOD du Bureau (les tests utilisent un dossier temporaire du système). Rapport : uniquement des comptes par motif.

* Gardés : entrées WOD, Competitor option (WOD distinct), WODs nommés et de compétition.
* Hors périmètre : pre workout, post workout, skill work, accessoires, séries de force, séances enfants ou ados.
* Écartés : partner, team, synchro, relais ; plusieurs parties ; mouvement hors bibliothèque (le nom est refusé, le WOD compté) ; mouvements qui font écarter le WOD (bench press, sandbag, bear crawl, L-sit, goblet hold, disque, sac ou gilet lesté, charge au poids de corps, med-ball) ; quantité absente ; format non reconnu (progressions ouvertes, tabata) ; plus de 30 minutes estimées ; doublons.
* Le JSON (version 1) ne contient que : noms exacts de mouvements de la bibliothèque, nombres (rounds, minutes, intervalle, horloge, repos, cap, échelle, répétitions, distances, calories, charges en kg Rx homme), format, type, catégorie, et le nom court des WODs nommés ou de compétition. Aucune date, aucun autre texte. Il est validé par la fonction de l'import avant d'être écrit.
* Charges : la valeur homme (la plus haute des deux), en kg (livres et pood convertis). Pas de pourcentage du 1RM. Charge absente de la ligne (décision de Ruben, 2026-12-29), cherchée dans le WOD dans cet ordre : charge déjà écrite pour le même mouvement ; charge homme d'une ligne femme/homme, selon le matériel cité ; charge de la barre quand une note dit « même barre ». Ensuite, tout mouvement chargé à la barre (deadlift, squats, fentes à la barre, push press, etc.) toujours sans charge fait écarter le WOD (motif « charge manquante sur un mouvement lourd »), jamais de repli sur la bibliothèque ; un mouvement aux haltères, au kettlebell ou au poids de corps garde la charge Rx de la bibliothèque.

## Table de remplacement (validée par Ruben le 2026-12-29)

Appliquée à la construction. Un WOD nommé ou de compétition dont un mouvement est remplacé perd son nom.

| Exclu | Remplaçant | Ratio | Charge |
|---|---|---|---|
| Muscle-up (barre ou anneaux) | Traction | 1 pour 3 | |
| HSPU | Pompe | 1 pour 2 | |
| Chest-to-bar | Traction | 1 pour 1 | |
| Toes-to-bar | V-up | 1 pour 1 | |
| Ring dip | Pompe | 1 pour 2 | |
| Ring row | Rowing à l'haltère | 1 pour 1 | 22,5 kg |
| Handstand walk | Pompe | 1 m pour 1 rep, arrondi | |
| Wall ball | Thruster à un haltère | 1 pour 1 | 10 kg |
| Montée de corde | Traction | 1 pour 3 | |
| Back extension | Kettlebell swing | 1 pour 1 | 16 kg |
| GHD sit-up | Sit-up | 1 pour 1 | |
| Hip extension | Kettlebell swing | 1 pour 1 | 16 kg |
| Double-under | Corde à sauter | 1 pour 2 | |
| Sumo deadlift high pull | Kettlebell swing | 1 pour 1 | 24 kg |
| Fente arrière alternée en back rack | Back squat | 2 pas pour 1 | même charge |
| Walking lunge sans charge | Air squat | 1 pas pour 1 | |
| Walking lunge avec charge | Goblet squat | 2 pas pour 1 | charge prévue (haltère ou kettlebell), sinon 24 kg |
| Wall walk | Pompe | 1 pour 3 | |
| Supine toe touch | V-up | 1 pour 1 | |
| Lying leg raise | Hollow rock | 1 pour 1 | |
| Freestanding shoulder tap | Mountain climber | 1 pour 1 | |
| Skin-the-cat | V-up | 1 pour 2 | |
| L-sit pull-up | Traction stricte | 1 pour 1 | |
| Fente arrière en front rack | Front squat | 2 pas pour 1 | même charge |
| Shuttle run | Course | 1 navette pour 15 m, total arrondi à 10 m | |
| AbMat sit-up | Sit-up | 1 pour 1 | |
| Kipping pull-up (ligne marquée kipping seulement) | Traction stricte | 1 pour 1 | |
| Ski erg ou machine au choix | Rameur (mètres ou calories) | 1 pour 1 | |

Cas tranchés : knees-to-elbows gardé ; sit-ups classiques gardés ; les fentes hors table restent si la bibliothèque les a ; burpee par-dessus un obstacle et burpee box jump-over gardés. Une walking lunge en distance (mètres) n'a pas de règle : le WOD est écarté et compté.

## Estimation du temps

Secondes par unité de chaque mouvement, 8 s de transition par créneau, 10 s par round, coefficient 0,97, créneau « max » compté 60 s. AMRAP, EMOM et every X : durée prescrite. Au-delà de 30 minutes, un WOD n'entre pas dans le catalogue.

## Livraisons

* A-1 (v227) : bibliothèque, outil, vérificateur, anti-recopie, fichiers fictifs, tests (test_wod_construction.py, test_wod_validation.py), précache, .gitignore. Aucune interface.
* A-2 (v228) : onglet WOD (5 entrées, Séance au centre, vérifié à 390 et 375 px), écran vide avec « Importer mes WODs », réimporter et supprimer, validation stricte, clé ovryk.wodCatalog hors DB_KEYS (jamais exportée ni restaurée, effacée à la réinitialisation), 5 cartes tirées du catalogue avec formats variés, Régénérer sans répéter tant qu'il en reste, temps estimé en fourchette étiqueté estimation et time cap, textContent seulement.
* A-3 (v229) : filtres et ovryk.wodSettings (matériel, format, durée, modalité, partie du corps), dans DB_KEYS, exportée ; une sauvegarde sans la clé garde les filtres actuels. Puis arrêt pour l'audit Opus.
* A2 : Modifier. B (CADUC depuis v242 (LOT-24 : chrono intégré retiré).) : chrono à phases (for time, AMRAP, EMOM, every X, intervalles), Date.now, bips débloqués au premier appui, écran maintenu allumé avec repli, aucune vibration, ovryk.wodRun hors DB_KEYS.

## Filtres et clé ovryk.wodSettings (A-3)

* Filtres : matériel, format, durée (moins de 10, 10 à 15, 15 à 20, 20 à 30 minutes), modalité, partie du corps. Pas de filtre compétences. Rien de décoché par défaut. Un WOD n'apparaît que si son format et sa tranche de durée sont cochés et si tout son matériel, toutes ses modalités et toutes ses parties du corps le sont. Le dernier choix d'une catégorie reste coché. Chaque appui écrit la clé et relance le tirage ; ouvrir le panneau n'écrit rien. Aucun WOD : message « Aucun WOD ne correspond à tes filtres » et bouton vers les filtres ; moins de 5 : autant de cartes que de WODs.
* Filtrage et tirage : fonctions pures de data/wod-bibliotheque.js (filtrer, tirerLot), testées en Node.
* Clé ovryk.wodSettings, forme { v: 1, equipment, formats, durations, modalities, bodyParts }, facultative, dans DB_KEYS. Lue par lireWodSettings : jamais d'exception, jamais d'écriture, chaque champ invalide retombe sur son défaut (normaliserWodSettings). Listes fixes WOD_FILTRES dans index.html, contrôlées identiques à la bibliothèque par verifier-wod.js.
* Chemins de sauvegarde touchés (index.html) :
  * DB_KEYS : WOD_SETTINGS. Par là, sans autre changement : readRawOvrykState et sameRawState (copies de restauration et annulation), writeRawOvrykState (retour arrière et annulation), wipeAppDataAndReload (réinitialisation).
  * collectAllOvrykData : data.wodSettings seulement si la clé existe (export, partage et sauvegarde en ligne passent par cette fonction ; un export sans filtres reste identique, empreinte comprise).
  * getBackupBlocker : la clé ne bloque jamais un export (valeur abîmée = défauts).
  * getRawStateError : la clé ne rend jamais une copie de restauration inutilisable.
  * validateBackupFile : clé invalide retirée, sans bloquer l'import.
  * applyBackupData : clé écrite seulement si valide ; absente ou invalide, les filtres actuels restent.
  * BACKUP_KEY_LABELS et STORAGE_KEY_LABELS : libellés « filtres WOD » et « tes filtres WOD ».
  * Non touchés : migrateSchema (schemaVersion reste 2), copie quotidienne locale, ovryk.wodCatalog (toujours hors DB_KEYS).
* Tests : test_restore_wod.py (W1 à W9 : lecture abîmée, export avec et sans clé, aller-retour, fichier sans clé, clé invalide, annulation, copie quotidienne, sauvegarde en ligne simulée, réinitialisation), mutation 15 de mutations_restore.py, test_wod_filtres.py (combinaisons impossibles, 2304 combinaisons à un seul choix, 500 combinaisons tirées par graine sur un catalogue synthétique fictif, interface).

## Avancement

* 2026-12-29 : commit local d'une première version (données dérivées de la programmation) purgé avant tout push, puis A-1 refaite selon le principe ci-dessus.
* A-1 faite le 2026-12-29 (v227), branche wod-a.
* A-2 faite le 2026-12-29 (v228) : onglet WOD, import du catalogue (une seule écriture de ovryk.wodCatalog, hors DB_KEYS), cartes, Régénérer. Test test_wod_onglet.py sur le catalogue fictif. Les boutons Start et Modifier arriveront avec B et A2 (aucun bouton sans effet).
* A-3 faite le 2026-12-29 (v229) : filtres et ovryk.wodSettings. Correction au passage : Régénérer tire dans la liste filtrée.
* A-3, compléments validés par Ruben : tout mouvement chargé à la barre entre dans le garde-fou (charge trouvée par les trois règles, sinon le WOD est écarté ; haltères et kettlebells restent légers) ; titre lisible des cartes sans nom, tiré de leurs deux mouvements principaux (« A et B »), jamais l'identifiant. Le lot B est décrit dans LOT-22.md (rounds séparés par un repos).
* Outil, après validation de A-1 : les ratios de remplacement ne portent que sur des répétitions (une station au temps garde sa durée) ; le rapport compte les créneaux dont la charge vient de la bibliothèque faute de charge dans le fichier. Aucune règle pour les fentes en mètres, le bike en mètres et les séries de force : ces WODs restent écartés (décision de Ruben).
* v236 faite le 2026-12-30 (retouches d'affichage de l'onglet WOD, branche wod-retouches, index.html : trois libellés seulement) : filtre de modalité « Mixte » affiché « Cardio » (libellé des filtres uniquement : identifiant mixed, ovryk.wodSettings et validation inchangés ; l'étiquette « Mixte » d'une carte à plusieurs modalités reste) ; sous-titre de l'onglet « Tes WODs importés, tirés dans ton catalogue. » ; confirmation de suppression au singulier pour 1 WOD. Tests : test_wod_filtres.py (libellés et valeurs stockées des modalités), test_wod_onglet.py (sous-titre, étiquette « Mixte » gardée, singulier).
* v240 (retouches-3, 2026-12-30, décisions de Ruben) : validation plus stricte du catalogue (for time « horloge » sans horloge refusé ; quantités entières en reps, s, m et cal ; charges en multiples de 0,5 kg ; EMOM refusé seulement s'il a plus de stations que de minutes). Un catalogue déjà enregistré qui ne passe plus devient « illisible » (rien n'est effacé) : il se réimporte, ou se supprime avec le nouveau bouton « Supprimer le catalogue illisible » (confirmation, seule la clé ovryk.wodCatalog est retirée). Outil : un lien symbolique, même cassé, n'est jamais suivi (refus, code 3). Tests : test_wod_validation.py, mutations_wod_validation.py, test_wod_onglet.py, mutations_wod_interface.py, test_wod_construction.py.
