# LOT 22. Module WOD, lot B : chrono à phases

Statut (2026-12-29) : plan approuvé par Ruben, branche locale wod-b depuis main (v229), aucun push. Livraison B-1 (v230, moteur et tests) faite ; B-2 (v231, écrans) en cours. Lot à risque (minuteur et clé temporaire). Le lot 21 (A2, Modifier) vient après celui-ci (décision de Ruben).

## Décisions et ajouts de Ruben (2026-12-29)

* Every X « intervalles » : le repos écrit est ignoré par le chrono, comme par l'estimation.
* Repère visuel : l'écran du chrono change de couleur (variables du thème) sur les 3 dernières secondes de chaque phase et à chaque nouvelle phase, en plus des bips.
* Au Start, message court visible quelques secondes : « Ne verrouille pas l'écran. Vérifie l'interrupteur de sonnerie. »
* Mutations du moteur (repos après le dernier round, cap ignoré, durée de phase décalée, bip manquant, empreinte ignorée à la reprise, annulation du dernier appui cassée), chacune détectée, témoin vert.

## B-1 (v230) : moteur

* data/wod-chrono.js (window.OVRYK_WOD_CHRONO), fonctions pures sans horloge ni stockage : construirePhases, position, bipsEntre, indicateurs, repriseValide, empreinte, capSecondes. Précaché par sw.js, chargé après data/wod-bibliotheque.js.
* Phases : préparation de 10 s, puis travail ou repos, durée fixe ou ouverte (terminée par Round terminé ou Suite). Repos entre deux rounds seulement s'il y a plusieurs rounds et un repos, jamais après le dernier ; échelle sans repos entre les rounds ; créneau de repos à sa place dans le round ; EMOM : station de la minute = minute modulo le nombre de stations, rounds de minutes / rounds minutes ; fenêtres : créneaux au temps fixes, répétitions regroupées en une phase ouverte, maximum compté 60 s. Structure non prise en charge (horloge absente, minutes d'EMOM non divisibles par les rounds) : plan refusé, jamais de NaN.
* Limite : cap d'un for time (cap écrit, horloge, sinon la règle de la carte), durée totale d'un plan fixe ; le repos compte dans le temps et le cap. Pause seulement pour un for time.
* Journal d'un chrono : { v: 1, wodId, empreinte, debut, evts }, codes n, r, f, p, u et « - » (annule le dernier appui n, r ou f, jamais une pause). Reprise refusée si l'empreinte du WOD diffère (réimport), si le journal est abîmé, ou si le départ est plus vieux que préparation + limite + 10 min.
* Bips : 3, 2 et 1 s avant la fin de chaque phase fixe et avant le cap, un bip au début de chaque phase, un bip de fin ; aucun après Terminer ; un seul par instant.
* Tests : test_wod_chrono_moteur.js (check.sh, ligne CHRONO_OK ; avec --catalogue, contrôle sur le catalogue privé en comptes seulement : chaque WOD a un plan, durée des plans fixes égale à l'estimation), test_wod_chrono_mutations.py (6 mutations, témoin).

## Principe (plan approuvé le 2026-12-29)

* Un seul moteur à phases. Chaque WOD du catalogue fournit sa suite de phases : travail ou repos, durée fixe ou ouverte, étiquette.
* Basé sur l'horloge (Date.now, injectable dans les tests), jamais sur un compteur qui dérive ; recalcul à chaque affichage et au retour au premier plan.
* Compte à rebours initial ; bips débloqués au premier appui (Start) ; écran maintenu allumé, message de repli si c'est impossible ; aucune vibration.
* Clé temporaire ovryk.wodRun, hors DB_KEYS : jamais exportée ni restaurée, effacée à la réinitialisation. Un chrono dont le départ est plus vieux que cap + 10 minutes est ignoré à la lecture ; rien n'est écrit à l'ouverture.
* Formats : for time et rounds for time (chrono qui monte, arrêt au cap, reps faites, compteur de rounds), AMRAP (compte à rebours, compteur de rounds), EMOM (bip chaque minute, étiquette de la station de la minute), every X pour N rounds, intervalles avec repos.

## À gérer explicitement : rounds séparés par un repos (note de Ruben, 2026-12-29)

Le catalogue contient des WODs dont les rounds sont séparés par un repos fixe (champ repos du WOD). Le chrono doit insérer une phase de repos entre deux rounds, jamais après le dernier, et compter le repos dans le temps total et le cap :

* EMOM avec repos entre les rounds (type stations_max) : N rounds de S stations d'une minute, repos entre deux rounds. Exemple de forme : 6 rounds de 3 stations, 1 minute de repos entre les rounds, soit 18 minutes de travail et 23 minutes au total.
* AMRAP en séries (rounds > 1) : série, repos, série.
* For time en rounds avec repos : chaque round au chrono, repos fixe entre les rounds, temps total ou temps par round selon le score.
* Every X en fenêtres avec repos.
* Créneaux { repos } à l'intérieur d'un round : phase de repos à sa place dans la suite.

Tests prévus pour ce point : suite de phases exacte (nombre de rounds, aucun repos après le dernier), durée totale égale à l'estimation de la bibliothèque, bips aux bonnes minutes avec une horloge simulée.
