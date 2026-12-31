# LOT 25. Backlog restant et résultats WOD (modifier, regrouper, graphique)

Statut (2026-12-30) : plan approuvé par Ruben, branche locale lot-25 depuis main (v242, 49222ba). L-1 faite. Point de retour : tag v242-stable tant qu'aucun résultat ne porte le champ sig ; ensuite, seulement le tag posé sur L-2 (v243, lecture tolérante) ou plus récent (voir « Retour en arrière »).

## Décisions de Ruben (2026-12-30)

* Image par exercice : sans objet (aucune mention dans le dépôt).
* Reconnaître un même WOD : option 3, signature stable sig (hash FNV-1a 32 bits, 8 caractères hexadécimaux, du WOD du catalogue sans id, nom ni catégorie, clés triées). Aucun mouvement ni charge stocké dans un résultat.
* Lecture tolérante de sig livrée AVANT toute écriture de sig.
* Regroupement avant le graphique.
* C4 (getValidatedOneRMKeepPlan après une reprise de cycle) : laissé tel quel.
* B2 (libellé de describeCycleForRemoval) et B5 (message de Réinitialiser bloqué) : écartés, notés dans PLAN.md.
* Les points « ne vaut pas la correction » du plan sont écartés (PLAN.md, section « LOT-25 : état du backlog »).

## Découpage

* L-1 (aucun fichier servi, pas de changement de version) : groupe A, tests, outils et documentation.
* L-2 (v243) : modifier un résultat (date, score, Rx ou adapté, note ; id, creeLe, titre, format, type, durée, cap, empreinte figés) ; lecture tolérante de sig (accepté, jamais écrit) ; ligne « N résultats modifiés depuis seraient remplacés » à la restauration ; B1 (commentaire de capSecondes) ; B3 (texte « abîmés » de la restauration).
* L-3 (v244) : signature(w) dans data/wod-bibliotheque.js, sig écrit à l'enregistrement, regroupement « Par date / Par WOD », badge Meilleur par groupe. Anciens résultats jamais réécrits : leur groupe est déduit à l'affichage (WOD du catalogue de même empreinte), sinon leur empreinte.
* L-4 (v245) : graphique de progression en SVG, lecture seule ; B4 (point doublon du graphique du 1RM) seulement si ce graphique existe encore.

## Retour en arrière

v242 (et toute version sans la lecture tolérante) rejette un résultat qui porte un champ inconnu, puis le retire de la liste à la prochaine écriture (LOT-23, M1). Après L-3, ne jamais revenir sous la version de L-2 : exporter avant chaque push.

## L-1 (faite le 2026-12-30)

* A1 (LOT-24 M1) : S10 dans test_wod_sans_chrono.py, vrai cas du point M2 (les filtres WOD refusés par un stockage plein : le minuteur de réessai démarre, le réessai réussit). Mutation : majStockageResultatsWod qui lève une erreur seulement quand une autre clé attend, appel remis avant le minuteur sans try/catch, détectée par S10 ; robustesse : même erreur avec le try/catch en place, tout tient.
* A2 (LOT-24 M2) : 6 estimations v232 en valeur absolue dans test_wod_empreinte.js (EMOM 15 min, 6 min, 4:30 ; fenêtres 5:15, 5:00, 16 min), 2 mutations de la bibliothèque détectées.
* A3 (LOT-24 R3) : test_wod_empreinte.js dit « tag v240-stable absent de ce dépôt local (lancer : git fetch --tags) » ; prouvé en le lançant hors de tout dépôt git.
* A4 (retouches-3 M1) : le défaut ne se reproduit pas (validation WOD par WOD depuis A-1). Contrôle dans test_wod_construction.py (« 10.5 burpees » : ce seul WOD écarté « hors limites », les 14 autres identiques) ; mutation qui reproduit le défaut (quantités décimales ignorées par la validation WOD par WOD) : construction refusée, détectée.
* A5 (retouches-3 M3) : test_wod_onglet.py, catalogue illisible avec filtres WOD non par défaut et séance en cours : les deux restent identiques octet pour octet ; mutation (la suppression retire aussi les filtres) détectée.
* A6 : test_cycles_seance.py échoue proprement (ECHEC) au lieu de planter quand la fenêtre du choix du test couvre la séance ; adresse réglable par OVRYK_URL. Depuis v161 la garde est double (cycle du programme et semaine de test : un cycle remplacé est en attente de validation) : la mutation retire les deux.
* A7 (constat 2 du second audit des cycles liés au programme) : test_recopie_1rm.py, W1 à W4 (témoin, exception sur la seconde recopie, refus du stockage sur la seconde écriture, exception sur la première) ; 2 mutations détectées (try/catch retiré, échec ignoré).
* A9 : notes caduques fermées dans PLAN.md.
* mutations_lot25_l1.py : 6 témoins, tag absent, 1 robustesse, 8 mutations, chacune détectée par le contrôle ajouté et sans plantage du test. lancer-tests.sh : suites « recopie du 1RM en échec » et « LOT-25 : mutations de L-1 ».

## L-2 (v243, faite en local le 2026-12-30, ni poussée ni fusionnée, audit Opus avant tout push)

* Modifier un résultat : bouton « Modifier » à côté de « Supprimer » dans « Mes résultats » (44 px, côte à côte à 390 et 375 px). Le formulaire existant s'ouvre prérempli (titre « Modifier mon résultat »), à la place de la liste ; Fermer y revient. Modifiables : date (au plus tard aujourd'hui), score (champs du format), Rx ou adapté, note. Figés : id, creeLe, titre, format, type, durée, cap, empreinte, sig. Écriture (modifierResultatWod) : liste relue au moment d'enregistrer ; résultat disparu : message, rien n'est écrit ; rien de changé : rien n'est écrit ; sinon une seule clé écrite, ovryk.wodResults ; stockage plein : alerte « ta modification n'est PAS enregistrée » et message de l'onglet, retirés après un réessai réussi (motif de majStockageResultatsWod étendu). Aucun nouveau champ pour la modification (pas de date de modification).
* Lecture tolérante de sig : 'sig' ajouté à WOD_RES_CLES ; normaliserWodResultat le garde s'il vaut 8 caractères hexadécimaux en minuscules, rend l'enregistrement invalide sinon, et ne l'ajoute jamais (un enregistrement sans sig reste identique octet pour octet). Aucune ligne de L-2 n'écrit sig. v reste à 1.
* Restauration : getRestoreWodInfo compte aussi les résultats modifiés depuis (getChangedWodResultIds : même identifiant, contenu différent). Ligne « N résultats modifiés depuis seraient remplacés par leur version de la sauvegarde (ou de la copie). » dans l'écran de restauration et dans la confirmation explicite des résultats.
* B1 : commentaire de capSecondes corrigé (data/wod-bibliotheque.js). B3 : getRawStateError dit « données abîmées : routines » (accord juste quel que soit le libellé).
* Tests : test_wod_modifier.py (U1 à U4 sur une copie avec accès aux fonctions internes, M1 à M11 dans l'app servie) ; test_wod_resultats.py U7 vise le bouton Supprimer par data-resultat-id (Modifier est à côté) ; mutations_lot25_l2.py (3 témoins, 15 mutations).
* Limite connue : après un stockage plein pendant une modification, la pastille « Non enregistré » n'apparaît pas sur ce résultat (son identifiant est déjà dans la clé, dans son ancienne version) ; l'alerte du panneau et le message de l'onglet, eux, apparaissent. Corrigée en L-3 (R3).

## L-3 (v244, livrée le 2026-12-31 : auditée par Opus, SÛR POUR PUSH, M1 corrigé, fusionnée 6375936, poussée, tag v244-stable)

* signature(w) dans data/wod-bibliotheque.js : FNV-1a 32 bits (même boucle que l'empreinte, qui n'est pas touchée) d'un texte canonique du WOD sans id, nom ni catégorie, clés triées à chaque niveau (l'ordre des créneaux et de l'échelle compte). Ne lève jamais d'exception : null si le WOD n'est pas un objet ou ne se lit pas (objet cyclique, plus de 20 niveaux, getter qui lève). Valeurs figées dans test_wod_signature.js.
* sig écrit à l'enregistrement d'un nouveau résultat seulement (metaResultatWod, enregistrerResultatWod), et seulement s'il se calcule : jamais de sig null, jamais ajouté à un ancien résultat (la modification copie les champs de l'ancien). Aucun mouvement ni charge stocké : sig est un hash.
* Groupe d'un résultat (clesGroupesWod) : sig s'il est écrit ; sinon, pour un ancien résultat, le sig d'un autre résultat de même empreinte (M1 de l'audit, même empreinte = même WOD : sans catalogue, un ancien et un nouveau résultat du même WOD restent dans un seul groupe, comme en v243), puis la signature du WOD du catalogue actuel de même empreinte, calculée à l'affichage (cache en mémoire seulement, renouvelé à chaque réimport) ; sinon l'empreinte. Rien n'est jamais écrit pour cela, aucun sig n'est ajouté à un ancien résultat.
* Badge Meilleur par (groupe, niveau) (meilleursParGroupeWod, idsMeilleursWod) ; même règle qu'avant (au moins deux résultats, à égalité le plus ancien). Catalogue inchangé : mêmes badges qu'en v243 (prouvé sur le catalogue fictif et sur le catalogue privé, 460 signatures distinctes). Deux WODs de même structure mais de noms différents forment un seul groupe (voulu par la définition de sig) ; aucun cas dans le catalogue privé.
* « Mes résultats » : bascule « Par date / Par WOD » (en mémoire, jamais écrite). « Par WOD » : groupes du plus récent au plus ancien ; un groupe d'au moins 2 résultats montre son nombre, son meilleur Rx et son meilleur adapté (score et date), et s'ouvre (« Voir les N résultats ») sur ses résultats, avec Modifier et Supprimer ; un résultat seul est montré tel quel.
* R1 : plafond de 700 caractères par résultat inchangé (683 utiles avec sig). Un résultat refusé à cause de sa note (guillemets et barres obliques comptent double) a un message propre (« trop long… raccourcis la note »), rien n'est écrit, le formulaire reste ouvert. À la restauration, il est compté dans « ignorés car invalides ».
* R3 (audit de L-2) : la pastille « Non enregistré » compare aussi le contenu écrit, une modification pas encore écrite l'a donc aussi (affichage seulement).
* Aucune fonction de sauvegarde, de restauration, d'export ni de sauvegarde en ligne n'est modifiée : elles lisent sig par normaliserWodResultat (inchangé depuis v243). migrateSchema et DB_KEYS non touchés ; ovryk.wodCatalog reste hors DB_KEYS.
* Tests : test_wod_signature.js, test_wod_groupes.py (U1 à U4, G1 à G13 ; U3 et U4 ajoutés avec M1), M9 de test_wod_modifier.py (sig désormais écrit), mutations_lot25_l3.py (3 témoins, 20 mutations) ; deux ancres de mutations_wod_sans_chrono.py mises à jour ; S2 de test_wod_sans_chrono.py retire la bascule « Par date / Par WOD » (panneau caché, nouvelle en v244) avant de comparer l'onglet à v240, comme il retire déjà Start.
* Audit Opus de L-3 : SÛR POUR PUSH, aucun important ; M1 (même WOD en deux groupes sans catalogue) corrigé en v244 avant la fusion, avec U3, U4 et deux mutations ; remarques R1 à R5 dans PLAN.md.
* Retour en arrière : à partir de v244, seulement v243-stable ou plus récent (v242 efface les résultats avec sig à la prochaine écriture, prouvé par G11).

