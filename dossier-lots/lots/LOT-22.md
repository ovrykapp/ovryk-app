# LOT 22. Module WOD, lot B : chrono à phases

Statut (2026-12-29) : à faire, après l'audit Opus du lot 20 (A-1 à A-3) et l'export de sécurité de Ruben. Lot à risque (minuteur et clé temporaire). Le lot 21 (A2, Modifier) vient après celui-ci (décision de Ruben).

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
