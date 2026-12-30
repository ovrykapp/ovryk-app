# LOT 24. Retrait du chrono intégré des WOD

Statut (2026-12-30) : plan approuvé par Ruben, branche locale retrait-chrono depuis main (v240, 3007b62), aucun push, aucune fusion. Livraisons R-1 (v241), R-2 (v242) et R-3 (tests et documentation, sans changement de version) faites en local. Audit Opus demandé par Ruben avant tout push. Point de retour pour rétablir le chrono : tag v240-stable.

## But et décisions de Ruben (2026-12-30)

* Ruben fait le chrono dans une autre application. Accord explicite (règle 9) pour supprimer le chrono intégré des WOD et le code qui ne sert qu'à lui. Les WOD, le catalogue, les filtres, les cartes, l'import et les résultats WOD restent.
* Strictement inchangés : ensureRestTimerAudio, playRestTimerAlert, restTimerAudioCtx, le minuteur de repos et l'EMOM de séance ; ovryk.wodResults, ovryk.wodSettings, ovryk.wodCatalog (hors DB_KEYS) ; exports, sauvegarde en ligne, restauration ; migrateSchema.
* L'empreinte stockée dans chaque résultat ne change pas d'un octet.
* ovryk.wodRun (clé temporaire du chrono, hors DB_KEYS) : plus jamais lue ni écrite ; une clé restée sur le téléphone n'est effacée qu'à la réinitialisation (wipeAppDataAndReload la garde, commentaire « clé du chrono retiré en v242 »). Aucun retrait au démarrage : ce serait une écriture à l'ouverture.
* R-3 ne touche aucun fichier servi : pas de changement de version.

## Ce que le chrono partageait

* empreinte(w) (FNV-1a 32 bits sur JSON.stringify de l'objet du catalogue) et capSecondes(w) : utilisées par metaResultatWod, donc écrites dans chaque résultat. Déplacées dans data/wod-bibliotheque.js (OVRYK_WOD_BIBLIOTHEQUE.empreinte et .capSecondes), corps inchangés. Sans ce déplacement, l'enregistrement de tout résultat aurait été désactivé (metaResultatWod renvoyait null sans le moteur).
* Estimation, tranche de durée, filtres et validation de l'import : déjà dans la bibliothèque, ne dépendaient pas du chrono. Le time cap des cartes (wodTemps) a sa propre copie de la formule, inchangée.

## R-1 (v241) : isoler et protéger ce qui reste

* empreinte et capSecondes copiées dans la bibliothèque ; metaResultatWod les y lit (message d'indisponibilité : « la bibliothèque WOD n'est pas chargée »).
* Point M2 de l'audit de retouches-3 : l'appel de majStockageResultatsWod passe en fin de storageStateChanged, après le minuteur de réessai, dans un try/catch.
* dossier-lots/tests/test_wod_empreinte.js (check.sh : EMPREINTE_OK ; lancer-tests.sh avec le catalogue privé en argument) : valeurs figées calculées avec v240-stable sur 18 WODs fictifs, comparaison directe avec le code de v240-stable (git show) pour l'empreinte, le cap, l'estimation et la tranche, sur les WODs fictifs, le catalogue fictif et, en argument, le catalogue privé (comptes seulement) ; formule du time cap des cartes inchangée.

## R-2 (v242) : retirer le chrono

Retirés de index.html :
* JavaScript : WOD_RUN_KEY, WOD_CHRONO_TICK_MS, WOD_AVIS_MS, wodChrono, wodMoteur, wodTempsTexte, wodTempsMontant, ecrireWodRun, effacerWodRun, wodEcranRepli, demanderEcranWod, relacherVerrouWod, lacherEcranWod (Wake Lock), wodLignesPhase, wodPhaseSuivante, wodDernierAnnulable, rendreChronoWod, tickChronoWod, ouvrirChronoWod, fermerChronoWod, evtChronoWod, refusStartWod, lancerChronoWod, reprendreChronoWod ; écouteurs : clic Start sur #wod-cartes, clics des 5 boutons de l'écran, visibilitychange du chrono, reprise au démarrage ; le bouton Start ou « Chrono indisponible pour ce WOD. » de construireCarteWod ; la classe wod-chrono-actif du body.
* HTML : l'écran #wod-chrono entier (titre, avis, messages écran et stockage, phase, temps, rounds, « Ensuite », lignes, boutons action, Annuler le dernier appui ou Reprendre, Pause, Terminer, Quitter) ; la balise script de data/wod-chrono.js.
* CSS : .wod-start, .wod-chrono-indispo, .wod-start-refus, toutes les règles .wod-chrono*, @keyframes wod-chrono-bat et sa règle prefers-reduced-motion.

Retirés du dépôt : data/wod-chrono.js et son entrée du précache de sw.js (même commit), test_wod_chrono_moteur.js, test_wod_chrono_mutations.py, test_wod_chrono_ecran.py, la ligne CHRONO_OK de check.sh, les 3 suites du chrono de lancer-tests.sh.

Chaque carte n'a plus qu'un bouton : « Enregistrer mon résultat » (règle 10).

Tests : test_wod_sans_chrono.py (S1 à S9 : rien du chrono, onglet WOD identique à v240-stable servi à part, tranches et filtres de durée, un résultat par format avec empreinte, cap et durée de v240, résultats de v240 relus avec le badge Meilleur, ovryk.wodRun ni lue en écriture ni effacée sauf par la réinitialisation, précache, aucune erreur, stockage plein et minuteur de réessai) ; U12 de test_wod_resultats.py réécrit (un seul bouton par carte).

## R-3 : mutations et documentation

* mutations_wod_sans_chrono.py : 3 témoins, 1 contrôle de robustesse (majStockageResultatsWod qui lève une erreur : écriture, réessai et minuteur tiennent grâce au try/catch) et 13 mutations, chacune détectée (empreinte, cap, précache, bouton Start remis, ovryk.wodRun effacée au démarrage ou oubliée par la réinitialisation, empreinte ou cap des résultats calculés autrement, écriture à l'ouverture, point M2).
* Documentation : LOT-20, LOT-22, LOT-23, PLAN.md, tests/LISEZ-MOI.md, CLAUDE.md.

## Limites connues

* Les deux mutations du point M2 sans try/catch sont détectées par une panne générale de l'onglet WOD (l'erreur part dès le démarrage), pas par le seul contrôle S9.
* Non prouvé sans iPhone : passage réel de l'app installée de v240 à v242 (ancien cache supprimé, nouveau service worker installé), affichage des cartes sans Start dans Safari, clé ovryk.wodRun du téléphone ignorée sans erreur, son du minuteur de repos avec Spotify (code non touché).
