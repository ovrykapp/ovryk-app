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
