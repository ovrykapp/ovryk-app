# Étude : un vrai EMOM dans Ovryk

Étude seulement, aucune modification de index.html ni de sw.js, pas de changement de version. Elle part de main (v219). Les chiffres viennent d'un dénombrement fait par script sur FORCE_CYCLES (outils/extraire-cycles.js).

Un vrai EMOM, c'est : à chaque minute pile, on fait N reps, le reste de la minute est le repos, pendant X minutes. Le départ de chaque série est fixé par l'horloge, pas par la fin de la série précédente.

## 1. Inventaire

### 1.1 Les semaines concernées, et pourquoi « 11 » ne se retrouve pas tel quel

Le chiffre de 11 correspond au décompte du backlog (point 1.1) : 7 semaines des cycles par famille, plus 4 cycles entiers (C3, C7, C14, C17). En semaines, le total est bien plus grand. Dénombrement exact :

| Groupe | Semaines | Nature |
|---|---|---|
| Cycles par famille C21 à C50 | 7 | EMOM pur : 1 minute, repos 60 s |
| C3 (EMOM léger) | 6 (S1 à S6) | EMOM pur, 2 reps puis 1 rep |
| C14 (Escalier EMOM) | 7 (S1 à S7) | EMOM pur, 1 rep, pourcentage qui monte à chaque minute |
| Anciens cycles génériques '3' S4 et '9' S5 | 2 | EMOM pur |
| C16 (bloc EMOM d'échauffement) | 7 (S1 à S7) | Hors chronométrage : voir 1.4 |
| C7 (« E90s », toutes les 90 s) | 6 | Intervalle de 90 s, pas une minute |
| C17 (« E2min », toutes les 2 min) | 7 | Intervalle de 2 min |
| Total des semaines dont la phase contient « EMOM » | 29 | |
| Total des semaines marquées timed | 36 | EMOM pur 22, E90s 6 et E2min 7, plus '4' S4 (30 s) |

Les 7 semaines des cycles par famille, qui sont celles du backlog et de votre liste :

| Cycle | Famille | Semaine | Phase | Séries x reps | Pourcentage | Reps au total |
|---|---|---|---|---|---|---|
| C25 | épaulé | S3 | EMOM 8 min, 1 rep à 75 % | 8 x 1 | 75 | 8 |
| C28 | arraché | S4 | EMOM 6 min, 1 rep à 80 % | 6 x 1 | 80 | 6 |
| C30 | développé | S2 | EMOM 8 min, 2 reps à 68 % | 8 x 2 | 68 | 16 |
| C34 | arraché | S3 | EMOM 8 min, 1 rep à 75 % | 8 x 1 | 75 | 8 |
| C41 | épaulé | S3 | EMOM 6 min, 2 reps à 72 % | 6 x 2 | 72 | 12 |
| C45 | jeté | S3 | EMOM 8 min, 1 rep à 74 % | 8 x 1 | 74 | 8 |
| C50 | développé | S2 | EMOM 6 min, 3 reps à 70 % | 6 x 3 | 70 | 18 |

Les autres semaines EMOM (C3, C14, anciens cycles) sont dans docs/CYCLES.md. Les plus lourdes : C14 S7 (escalier de 76 à 90 % sur 8 minutes, 1 rep par minute) et '9' S5 (12 minutes, 2 reps à 80 %).

### 1.2 Comment l'EMOM est représenté aujourd'hui dans les données

Dans le gabarit de cycle (FORCE_CYCLES, dans le code, jamais dans les données de l'utilisateur) :

* un texte : la phase, par exemple « EMOM 6 min, 2 reps à 72 % » ;
* un drapeau : `timed: true` ;
* un repos : `restSeconds: 60` ;
* une liste plate de séries `{ reps, percent }`, une par minute (le nombre de minutes est le nombre de séries).

Il n'existe aucun champ « intervalle », « minutes » ni « reps par minute ». Le nombre de minutes et les reps par minute ne sont lisibles que dans le texte de la phase ou en comptant les séries. outils/verifier-cycles.js impose seulement la cohérence (phase qui commence par EMOM si et seulement si `timed`, et repos de 60 s).

Dans les séances : une séance copie `restSeconds` (60) dans chaque exercice, et chaque série est une série normale (reps, charge, done). Aucune trace de l'EMOM n'est écrite dans la séance, sauf `cycleIdUsed` et `cycleWeekUsed`, qui permettent de retrouver le gabarit.

À noter pour tout futur champ : getCycleWeekAt recopie la semaine champ par champ (week, phase, sets, restSeconds, timed, isTestWeek, deload). Un nouveau champ de gabarit doit y être ajouté, sinon il disparaît à la lecture.

### 1.3 Ce que l'écran de séance affiche et ce que fait le minuteur

* Programme et fiche du mouvement : une ligne « Chronométrée » à la place de « Repos 1:00 » (`timed`).
* Carte de séance en cours : un rappel « C41, S3 : EMOM 6 min, 2 reps à 72 % » (la phase), puis, par exercice, un décompte qui part à la validation de chaque série. La ligne « Repos automatique 1:00 » n'apparaît qu'en mode compteur (4 reps ou plus), donc jamais pour une semaine EMOM (3 reps au plus). Les séries s'affichent comme les autres.
* Validation d'une série : le minuteur de repos démarre à 60 s après la validation (startRestTimer(restSeconds)). Une barre « Repos · nom » décompte, un signal sonore et la notification retentissent à zéro. La notification écran verrouillé (Web Push) est programmée sur cette fin de repos. Rien ne compte les minutes, rien ne sait quelle minute est en cours, rien ne se déclenche au début de la minute suivante.

### 1.4 Ce qui est ambigu ou faux pour un vrai EMOM

1. **Le départ de la série suivante dérive.** Le repos de 60 s part à la validation de la série. Une série prend 10 à 25 s, donc la série suivante part après 70 à 85 s. Une EMOM de 8 minutes dure environ 9 min 30 à 11 min : la densité est de 20 % inférieure à ce que la phase annonce, et la dérive grandit à chaque série.
2. **Le repos affiché en EMOM est trompeur.** (Correction : la ligne « Repos automatique 1:00 » ne s'affiche qu'en mode compteur, 4 reps ou plus, jamais en EMOM ; le trompeur est le « Repos 1:00 » du programme et de la barre de décompte.) Dans un EMOM, le repos est le reste de la minute (par exemple 45 s après une série de 15 s). Le libellé laisse croire qu'il y a 60 s de repos pur.
3. **Le cas des 2 minutes** (C17 « E2min », C7 « E90s »). Le repos de 120 s (ou 90 s) démarre aussi à la validation : l'intervalle réel est 120 s plus le temps de la série, jamais 120 s. Même défaut qu'au point 1, en plus visible.
4. **C16, bloc EMOM d'échauffement.** La phase dit « EMOM 6x1 à 60 % » mais la semaine n'est pas chronométrée (`timed: false`) et le repos est celui de la semaine (90 à 150 s par série). Les 6 reps d'échauffement se font donc avec 90 à 150 s de repos, ce qui n'est pas un EMOM. La contrainte de cohérence du vérificateur ne s'applique pas à C16 (cycle de 8 semaines du tirage historique).
5. **Rien ne marque le début et la fin de l'EMOM.** Pas de « Départ », pas de « minute 3 sur 8 », pas de signal à chaque minute, pas de notion de minute manquée.
6. **Le minuteur de repos ne survit à un rechargement que pour la durée restante** (clé ovryk.restTimer). C'est suffisant pour un repos, pas pour un EMOM, qui a besoin de l'heure de départ de l'EMOM entière.

## 2. Options

### Option (a) : affichage clair, sans nouveau minuteur

Texte dérivé du gabarit, sans nouveau champ : « EMOM : 2 reps toutes les minutes pendant 6 min » (reps de la première série, nombre de séries, restSeconds comme intervalle). On remplace « Chronométrée » et « Repos automatique 1:00 » par ce texte pour les semaines `timed`. Le minuteur de repos existant reste tel quel.

* Travail : petit (une demi-journée à une journée avec les tests d'affichage).
* Risque : très faible. Pas de logique de séance touchée.
* Données : aucune. Tout se calcule à partir de `timed`, de `sets` et de `restSeconds`. Rien dans les séances, donc rien à voir avec l'export, l'import, validateBackupFile, la restauration, la sauvegarde en ligne, migrateSchema ni la fusion de doublons.
* Limite : la dérive (1.4, point 1) reste. L'écran dit la vérité sur ce qu'il faut faire, mais le minuteur continue de compter 60 s après la validation. Il faut aussi corriger le libellé du minuteur pour ces semaines (« Prochaine série » plutôt que « Repos »), ce qui touche un texte déjà testé par les tests du minuteur.

### Option (b) : minuteur par intervalle dans l'app

Un bouton « Démarrer l'EMOM » sur la carte de l'exercice, pour les semaines `timed` dont l'intervalle est fixe. Au départ, l'app note l'heure de départ (horodatage absolu, comme `finLe`) et en déduit à tout instant : minute en cours, temps restant avant la minute suivante, minutes faites. Signal sonore (et flash) au début de chaque minute pendant que la page est visible. La carte affiche « Minute 3 sur 8 » et la prochaine série à faire. Le repos après validation n'est plus 60 s, c'est le temps jusqu'au prochain début de minute.

* Travail : moyen à important (deux à trois jours avec les tests : horloge simulée, rechargement, signal une seule fois par minute, minute manquée, fin d'EMOM, abandon de séance).
* Risque : moyen. Il touche la séance en cours et le minuteur de repos, qui est une zone sensible (push, notification de fin de repos). Les tests de minuteur, d'anneau et de push devront être étendus.
* Données : une nouvelle clé hors des six clés de données, par exemple `ovryk.emom` (séance, exercice, heure de départ, intervalle, nombre de minutes), sur le modèle de `ovryk.restTimer` : jamais exportée, importée, restaurée, ni migrée ; à ajouter à la liste effacée par « Réinitialiser l'app » (la restauration ne la touche pas). Rien dans les séances : l'export, l'import, validateBackupFile, la restauration, la sauvegarde en ligne, migrateSchema et la fusion de doublons ne changent pas.
* Variante avec trace dans l'historique (non recommandée en première livraison) : un champ optionnel par exercice de séance, par exemple `emom: { departLe, minutes, minutesFaites }`, pour afficher « EMOM tenu 8 sur 8 ». Ce champ passerait par l'export, l'import, la restauration et la sauvegarde en ligne. validateBackupFile et les contrôles de démarrage ne vérifient que la forme des listes, donc un champ optionnel ne devrait pas être rejeté, mais cela se démontre par un test, pas par la lecture du code. migrateSchema n'aurait rien à compléter (champ absent = pas d'EMOM). La fusion de doublons ne touche que les identifiants d'exercices.

### Option (c) : (b) plus écran toujours allumé

Même chose que (b), plus un verrou d'écran (`navigator.wakeLock`) pendant l'EMOM, pour que l'iPhone ne se verrouille pas entre deux minutes. Aujourd'hui l'app n'utilise pas wakeLock (aucune occurrence dans index.html).

* Travail : (b) plus une demi-journée.
* Risque : moyen. La prise en charge du wake lock dans une application installée sur l'écran d'accueil de l'iPhone n'est pas prouvée ici : je ne peux pas la tester sans iPhone. À vérifier avec un essai réel avant de s'y fier. Consomme de la batterie.
* Données : identiques à (b).

## 3. Écran verrouillé

Ce qui est établi (docs/PUSH.md, PUSH-LATENCY.md) : écran verrouillé, iOS suspend la page en quelques secondes, les minuteurs JavaScript s'arrêtent, et le Web Push est le seul moyen d'afficher une notification à l'heure. Le serveur n'a qu'une alarme par appareil (un Durable Object, une alarme partagée avec la purge de 90 jours). Un push par minute (6 à 12 alarmes) n'est donc pas possible tel quel. Il n'existe pas d'alarme locale programmée à l'avance dans Safari.

| Option | Écran allumé | Écran verrouillé |
|---|---|---|
| (a) | Rien de nouveau : le minuteur de repos existant, avec sa dérive. | Idem : le push de fin de repos part 60 s après la validation, donc décalé comme le reste. |
| (b) | Signal sonore et flash à chaque minute. Remarque : l'API de vibration n'existe pas sur iPhone, le signal est donc sonore et visuel seulement. | Pas de signal minute par minute tant que la page dort. En revanche, l'alarme unique existante peut être reprogrammée à chaque validation sur le prochain début de minute (au lieu de maintenant plus 60 s) : si l'écran se verrouille entre deux séries, un push arrive à l'heure pour la minute suivante, l'utilisateur déverrouille, valide, et l'alarme repart. Aucune modification du Worker. Limite : si on oublie de valider une série, plus aucun push ne part pour la suite. |
| (c) | Comme (b), et l'écran ne se verrouille pas (si le wake lock tient). | Sans objet tant que le verrou tient ; sinon comme (b). |

Je ne propose aucune modification du Worker. Un push à chaque minute exigerait un Worker capable de garder une liste d'alarmes ; c'est une décision à part, à prendre seulement si l'option (b) avec l'alarme unique ne suffit pas à l'usage. Les limites d'Apple sur les rafales de notifications ne sont pas établies ici.

## 4. Garde-fous techniques

Ce que prévoient aujourd'hui les contrôles (outils/verifier-cycles.js) :

* Cycles génériques C1 à C20 : 90 % et 3 reps au plus hors test.
* Cycles par famille C21 à C50 : 95 % et 8 reps au plus, repos parmi 60, 75, 90, 120, 150, 180 s, EMOM seulement à 60 s.
* C37 à C50 (v211), mouvements techniques (épaulé, arraché, jeté) : 90 % et 5 reps par série au plus, 10 séries au plus par semaine, 6 séries à plus de 80 % au plus, et la consigne « rep en réserve » obligatoire dans l'explication du cycle.

Les semaines EMOM les respectent toutes :

* Les 7 semaines par famille sont à 68 à 80 % et 1 à 3 reps par minute, 6 à 8 séries, donc sous 90 %, sous 5 reps, sous 10 séries et à 6 séries au plus à plus de 80 % (aucune ne dépasse 80 %).
* Les deux semaines techniques sous le contrôle v211 sont C41 S3 (72 %, 2 reps, 6 séries) et C45 S3 (74 %, 1 rep, 8 séries). C25, C28 et C34 sont techniques mais antérieurs à v211 : ils ne sont soumis qu'au plafond général (95 %, 8 reps), qu'ils respectent aussi.
* C14 (escalier EMOM) va jusqu'à 90 % à S7, au plafond des cycles génériques. Il est applicable à n'importe quel mouvement, y compris technique : 8 singles de 76 à 90 % en 8 minutes sur un arraché ou un jeté.

Ce que les plafonds ne couvrent pas : la densité et la durée. Aucun contrôle ne limite le nombre de minutes, le nombre total de reps (de 6 à 18 par semaine ici, 16 en C3 S1 à S3 et 24 dans '9' S5), ni la fatigue qui s'accumule : une série à 75 % qui est propre à la minute 1 ne l'est pas forcément à la minute 8. Aujourd'hui, la dérive de 1.4 (point 1) joue paradoxalement en faveur de la technique, puisqu'elle ajoute 10 à 25 s de repos par série. Un vrai EMOM supprime cette marge : il faudrait garder la consigne « rep en réserve », ne pas dépasser le plafond de 10 séries par semaine sur les mouvements techniques, et considérer C14 comme un cas à part (limiter à un mouvement non technique, ou plafonner à 85 % si le mouvement est technique). C'est une règle métier : à décider avec vous avant tout code.

## 5. Recommandation

Faire (a) puis (b) en deux livraisons d'un même lot, et garder (c) pour plus tard.

1. **Livraison 1, option (a)**, avec la correction des libellés du minuteur pour les semaines `timed` (« Prochaine série », intervalle réel) et la correction de C16 (bloc d'échauffement présenté pour ce qu'il est, sans « Repos 2 min »). Elle ne touche aucune donnée et rend l'écran honnête tout de suite.
2. **Livraison 2, option (b) sans trace dans l'historique** : clé `ovryk.emom` hors des six clés de données, départ explicite, minute en cours, signal à chaque minute écran allumé, alarme unique reprogrammée sur le prochain début de minute (aucun changement de Worker). La trace d'historique (« EMOM tenu 8 sur 8 ») reste une extension éventuelle, à décider après avoir utilisé (b) en salle.
3. **Option (c)** seulement après un essai réel du wake lock sur votre iPhone.

Raison : (b) est la seule option qui donne un vrai EMOM, et elle n'ajoute aucune donnée de séance ni aucun changement serveur. Le risque porte sur la séance en cours et sur le minuteur de repos, qui est la partie à bien tester (horloge simulée, rechargement, un seul signal par minute, abandon de séance).

Décisions à prendre avant de coder :

1. Quelle option : (a) seule, (a) puis (b), ou (c) ?
2. Pour C14, escalier EMOM jusqu'à 90 % applicable à un mouvement technique : on garde, on plafonne à 85 % pour les mouvements techniques, ou on l'exclut des mouvements techniques ? (règle métier)
3. Les semaines C7 « E90s » et C17 « E2min » sont-elles traitées comme un EMOM à intervalle de 90 s et 2 min ? (Elles ont le même défaut de dérive.)
4. Garde-t-on la trace « EMOM tenu » dans l'historique pour plus tard, ou jamais ?
