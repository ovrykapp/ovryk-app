# Lot 23 (lot C) : résultats de WOD

Statut : livraisons C-1 (v237, données et sauvegardes) et C-2 (v238, interface) faites en local sur la branche wod-c. Aucun push, aucune fusion : audit Opus d'abord, puis l'export de test de Ruben, puis son « go ».

But : Ruben fait le chrono dans une autre application ; Ovryk sert à choisir le WOD et à enregistrer le résultat saisi à la main. Le chrono intégré reste inchangé (aucun préremplissage depuis le chrono, décision de Ruben). Lot à risque (écriture dans les données, export, restauration, sauvegarde en ligne) : plan approuvé le 2026-12-30.

Décisions de Ruben : pas de préremplissage depuis le chrono ; pas de modification d'un résultat (enregistrer, lister, supprimer avec confirmation) ; le titre stocké ne contient ni mouvement ni charge ; la restauration demande une confirmation explicite quand elle remplace des résultats existants, avec leur nombre, et affiche « N résultats ignorés car invalides » ; pas de graphique.

## Clé ovryk.wodResults

* Tableau d'enregistrements, dans DB_KEYS, facultative. Absente tant qu'aucun résultat n'est enregistré ; retirée (jamais écrite à []) quand le dernier est supprimé. Exportée seulement si elle contient au moins un résultat valide : un export sans résultat reste identique à celui d'avant, résumé et empreinte compris. migrateSchema n'est pas touché, schemaVersion reste 2. ovryk.wodCatalog reste hors DB_KEYS.
* Un enregistrement est autonome (le catalogue n'est pas sauvegardé, les identifiants wNNNN peuvent changer à un réimport) : `{ v: 1, id, date, creeLe, titre, format, type, duree, cap, empreinte, rx, score, note }`, clés dans cet ordre.
  * id : `[a-z0-9]{6,24}`, unique. date : AAAA-MM-JJ, vraie date de 2020 à 2100 (la borne « pas après demain » ne se contrôle qu'à la saisie, pour qu'une horloge déréglée ne fasse jamais disparaître un résultat à la lecture). creeLe : entier en ms.
  * titre : 1 à 80 caractères, sans chevron, sans caractère de contrôle, sans tiret long, sans espace en bordure. Contenu : le nom du WOD pour un WOD nommé (catégorie nomme ou competition, nom de 40 caractères au plus validé à l'import), sinon un libellé générique « For time 12 min » (format et durée estimée arrondie à la minute). Jamais les mouvements, jamais une charge, jamais une quantité : les deux mouvements principaux affichés sur une carte non nommée ne sont PAS stockés.
  * format : for_time, amrap, emom ou every_x. type : `[a-z_]{1,20}` (rounds, horloge_max, intervalles, etc.). duree : secondes estimées, 0 à 21600. cap : secondes (for time seulement) ou null. empreinte : 8 caractères hexadécimaux (empreinte de structure du chrono). rx : booléen (true = Rx, false = adapté). note : 200 caractères au plus, sans retour à la ligne, affichée en textContent.
  * score, entiers seulement, selon le format : for time `{ t }` (1 à 21600 s) ou `{ cap: true, reps }` (0 à 9999) ; AMRAP `{ rounds, reps }` (0 à 999, 0 à 9999) ; EMOM et every X `{ fini, reps }` (fini booléen, reps 0 à 9999 ou null). Une forme inconnue ou un champ en trop rend l'enregistrement invalide.
* Plafonds : 500 résultats (au-delà, les 500 plus récents sont gardés à la lecture ; à la saisie l'ajout est refusé, rien n'est supprimé automatiquement), 700 caractères de JSON par enregistrement (garde de défense : les bornes ci-dessus le rendent inatteignable).
* Lecture : lireWodResultats / lireWodResultatsInfos (index.html), jamais d'exception, jamais d'écriture, tient compte des écritures en attente (stockage plein). Un enregistrement invalide, en double ou au-delà du plafond est ignoré et compté. Trié par date décroissante puis heure de saisie.

## Chemins de sauvegarde modifiés (C-1, index.html)

* DB_KEYS : WOD_RESULTS. Par là, sans autre changement : readRawOvrykState et sameRawState (copies de restauration et annulation), writeRawOvrykState (annulation et retour arrière), wipeAppDataAndReload (réinitialisation).
* collectAllOvrykData : data.wodResults seulement s'il y a au moins un résultat valide (export, partage et sauvegarde en ligne passent par cette fonction). summarizeOvrykData : champ wodResults seulement s'il y en a.
* getBackupBlocker, getRawStateError : la clé ne bloque jamais un export ni une copie de restauration.
* validateBackupFile : enregistrements invalides retirés un à un et comptés (wodResultsIgnores) ; clé sans aucun enregistrement valide, ou qui n'est pas un tableau, retirée (-1 pour « illisible ») ; jamais bloquant. Le contrôle d'empreinte du fichier reste fait avant.
* applyBackupData : clé écrite seulement si valide et non vide ; absente ou invalide, les résultats actuels restent (jamais d'effacement).
* openRestoreFromParsed et openRestorePageFromPoint : le résultat entrant (fichier ou copie) est mis dans l'état de l'écran de restauration. renderRestorePage : ligne « Résultats WOD » du tableau seulement si un côté en a, avertissement quand ils seront remplacés, « N résultats ignorés car invalides ». confirmRestore : avant la dernière confirmation, confirmation explicite « Remplacer tes N résultats WOD de ce téléphone par M résultats de la sauvegarde ? » seulement si des résultats du téléphone vont être remplacés par une liste différente (confirmRestoreSuite : ancien corps de confirmRestore, inchangé).
* Nouvelles fonctions : normaliserWodResultat, normaliserWodResultats, normaliserWodScore, wodDateValide, wodTexteSur, wodEntier, wodResultatsBrut, lireWodResultats, lireWodResultatsInfos, wodResultatsExiste, ecrireWodResultats, getMissingWodResultIds, parseRawWodResults, getRestoreWodInfo.
* BACKUP_KEY_LABELS et STORAGE_KEY_LABELS : « résultats WOD » et « tes résultats WOD ».
* Non touchés : migrateSchema, copie quotidienne locale, purgeMuscuFromData (copie les clés inconnues), le Worker.

Quand les deux côtés ont des résultats : le fichier valide remplace ceux du téléphone, avec avertissement, confirmation explicite et copie d'annulation (pas de fusion : restaurer, c'est revenir à l'état du fichier, comme pour les séances ; une fusion créerait des conflits d'édition et rendrait l'annulation ambiguë).

Tests C-1 : test_restore_resultats.py (R1 à R14 : 72 cas hostiles ou aux bornes, plafond, doublons, __proto__, export sans la clé identique, aller-retour, fichier sans clé, clé invalide, enregistrements invalides comptés, deux côtés avec confirmation explicite, annulation de la restauration, copie quotidienne, sauvegarde en ligne simulée, réinitialisation, copie abîmée), mutations 16 et 17 de mutations_restore.py.
