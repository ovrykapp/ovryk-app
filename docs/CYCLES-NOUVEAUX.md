# Les 14 nouveaux cycles C37 à C50 : tableaux à valider

Document de travail, **aucun code n'est écrit**. Rien n'est intégré tant que ces tableaux ne sont pas validés. Générés puis contrôlés par un script de travail ; les kilos viennent de `ovryk-export-2026-12-03.json`.

## Cahier des charges appliqué

* Même structure que C21 à C36 : 7 semaines. S1 à S5 montée, S6 allégée, S7 test 1RM séparé (identique pour tous : 5 à 40 %, 3 à 60 %, 1 à 75, 85, 92, 97 et 100 %, repos 180 s).
* Le pourcentage max de travail monte strictement de S1 à S5. S6 allégée à 65 % au plus et plus légère que S5. Pas de montée automatique de charge. Pas plus de 8 reps par série, pas plus de 95 % (voir ci dessous pour les mouvements techniques).
* Chaque semaine d'un cycle a un stimulus différent : la suite des reps et la forme des pourcentages ne se répètent jamais d'une semaine à l'autre du même cycle.
* Aucun cycle identique à un cycle existant de sa famille (comparé semaine par semaine) ni à un autre nouveau.
* **Mouvements techniques (épaulé, arraché, jeté)** : aucune série au dessus de 90 %, au plus 5 reps par série, aucune série à l'échec, toujours une rep en réserve (écrit dans l'explication du cycle).
* **Repos** : n'invente rien. Chaque semaine reprend le repos d'une semaine déjà validée de C21 à C36 (cycle et semaine cités dans la colonne « Repos repris de »), choisie pour la même famille, le même type de séries et un pourcentage voisin. Le script vérifie que la valeur citée est bien celle de l'app.
* **R9** : je lis la règle R9 de `REGLES-METIER.md` (charge de la semaine : pas de chevauchement de zone). Un cycle ne pilote qu'une séance par semaine pour son mouvement (R12), donc je borne la charge de chaque semaine : au plus 10 séries de travail, dont jamais plus de 6 à plus de 80 %. **À confirmer : si R9 désigne autre chose pour vous, dites le moi.**
* Kilos : arrondis au 2,5 kg le plus proche (grille de base de l'app, `computeWeightFromPercent`), sans « Disques du jour ». Un 1RM marqué **(!)** est en contradiction avec un autre mouvement (voir `docs/CYCLES-KILOS.md`) : ses charges ne sont pas fiables.

## Récapitulatif

| Cycle | Nom | Type | Famille | Mouvements (1RM de l'export) |
|---|---|---|---|---|
| C37 | Squat D, escalier et top set | Mixte | Squat | Back Squat 110 kg, Front Squat 85 kg, Zercher Squat 90 kg, Overhead Squat (sans 1RM) |
| C38 | Squat E, clusters puis singles | Intensité | Squat | Back Squat 110 kg, Front Squat 85 kg, Zercher Squat 90 kg, Overhead Squat (sans 1RM) |
| C39 | Tirage D, départ arrêté et dégressif | Mixte | Tirage | Deadlift 130 kg, Sumo Deadlift (sans 1RM), Clean Pull 45 kg |
| C40 | Tirage E, volume et pics | Volume | Tirage | Deadlift 130 kg, Sumo Deadlift (sans 1RM), Clean Pull 45 kg |
| C41 | Épaulé D, genou, EMOM et singles | Technique | Épaulé | Squat Clean 70 kg, Power Clean 75 kg, Hang Power Clean 65 kg, Clean & Jerk (sans 1RM), Power Clean & Jerk 55 kg |
| C42 | Épaulé E, vagues et singles | Mixte | Épaulé | Squat Clean 70 kg, Power Clean 75 kg, Hang Power Clean 65 kg, Clean & Jerk (sans 1RM), Power Clean & Jerk 55 kg |
| C43 | Arraché D, tenue, vagues et singles | Technique | Arraché | Power Snatch 45 kg, Squat Snatch 41 kg |
| C44 | Arraché E, complexes et singles | Technique | Arraché | Power Snatch 45 kg, Squat Snatch 41 kg |
| C45 | Jeté C, dip lent, EMOM et singles | Technique | Jeté | Push Jerk 45 kg, Split Jerk 45 kg |
| C46 | Jeté D, tenue et pyramide | Mixte | Jeté | Push Jerk 45 kg, Split Jerk 45 kg |
| C47 | Jeté E, dégressif et singles | Mixte | Jeté | Push Jerk 45 kg, Split Jerk 45 kg |
| C48 | Développé C, volume et dégressif | Volume | Développé | Push Press 35 kg, Strict Press 55 kg |
| C49 | Développé D, pause, clusters et singles | Technique | Développé | Push Press 35 kg, Strict Press 55 kg |
| C50 | Développé E, EMOM, force et singles | Intensité | Développé | Push Press 35 kg, Strict Press 55 kg |

Par famille après intégration : Squat 5 (C21, C22, C31, C37, C38), Tirage 5 (C23, C24, C32, C39, C40), Épaulé 5 (C25, C26, C33, C41, C42), Arraché 5 (C27, C28, C34, C43, C44), Jeté 5 (C29, C35, C45, C46, C47), Développé 5 (C30, C36, C48, C49, C50).

## Cycle 37 (C37) : Squat D, escalier et top set (Mixte, famille squat, 6 semaines + test)

Cinq semaines qui changent de format : séries de 6 en tempo lent, escalier 5, 5, 3, 3, séries de 3 avec pause en bas, un top set de 2 suivi de séries de 3 plus légères, puis deux singles lourds avec des doubles. Le pourcentage max monte chaque semaine.

| Semaine | Phase | Séries (reps à % du 1RM) | Repos | Repos repris de |
|---|---|---|---|---|
| 1 | 4x6 à 62 %, tempo 3 s en descente | 4 x 6 à 62 % | 120 s | C31 S1 |
| 2 | Escalier 5, 5, 3, 3 à 62, 66, 70, 70 % | 5 à 62 %, 5 à 66 %, 2 x 3 à 70 % | 120 s | C31 S2 |
| 3 | 5x3 à 77 %, pause 2 s en bas | 5 x 3 à 77 % | 150 s | C21 S3 |
| 4 | Top set 2 à 85 % puis 4x3 à 75 % | 2 à 85 %, 4 x 3 à 75 % | 180 s | C31 S4 |
| 5 | Singles à 88 et 91 % puis 3x2 à 82 % | 1 à 88 %, 1 à 91 %, 3 x 2 à 82 % | 180 s | C21 S5 |
| 6 | Allégée 3x4 à 62 % | 3 x 4 à 62 % | 90 s | C31 S6 |
| 7 | Test 1RM séparé | 5 à 40 %, 3 à 60 %, 1 à 75 %, 1 à 85 %, 1 à 92 %, 1 à 97 %, 1 à 100 % | 180 s | tous les cycles |

Kilos avec vos 1RM :

| Semaine | Back Squat 110 kg | Front Squat 85 kg | Zercher Squat 90 kg |
|---|---|---|---|
| 1 | 4 x 6 à 67,5 kg | 4 x 6 à 52,5 kg | 4 x 6 à 55 kg |
| 2 | 5 à 67,5 kg, 5 à 72,5 kg, 2 x 3 à 77,5 kg | 5 à 52,5 kg, 5 à 55 kg, 2 x 3 à 60 kg | 5 à 55 kg, 5 à 60 kg, 2 x 3 à 62,5 kg |
| 3 | 5 x 3 à 85 kg | 5 x 3 à 65 kg | 5 x 3 à 70 kg |
| 4 | 2 à 92,5 kg, 4 x 3 à 82,5 kg | 2 à 72,5 kg, 4 x 3 à 65 kg | 2 à 77,5 kg, 4 x 3 à 67,5 kg |
| 5 | 1 à 97,5 kg, 1 à 100 kg, 3 x 2 à 90 kg | 1 à 75 kg, 1 à 77,5 kg, 3 x 2 à 70 kg | 1 à 80 kg, 1 à 82,5 kg, 3 x 2 à 75 kg |
| 6 | 3 x 4 à 67,5 kg | 3 x 4 à 52,5 kg | 3 x 4 à 55 kg |

Contrôles : % max de S1 à S5 62, 70, 77, 85, 91 %, S6 62 % ; 4, 4, 5, 5, 5, 3 séries par semaine ; 5 structures différentes.

## Cycle 38 (C38) : Squat E, clusters puis singles (Intensité, famille squat, 6 semaines + test)

Séries de 4 en volume, clusters de 3 reps, pyramide descendante (la charge baisse quand les reps montent), singles puis triples, et un pic de trois singles lourds suivi d'une série longue.

| Semaine | Phase | Séries (reps à % du 1RM) | Repos | Repos repris de |
|---|---|---|---|---|
| 1 | 6x4 à 62 % | 6 x 4 à 62 % | 120 s | C31 S1 |
| 2 | 4 clusters de 3 reps à 72 % (15 s entre les reps) | 4 x 3 à 72 % | 150 s | C22 S4 |
| 3 | Pyramide descendante 2, 3, 4, 5 à 80, 76, 72, 68 % | 2 à 80 %, 3 à 76 %, 4 à 72 %, 5 à 68 % | 150 s | C21 S3 |
| 4 | Singles à 80, 84, 87 % puis 3x3 à 75 % | 1 à 80 %, 1 à 84 %, 1 à 87 %, 3 x 3 à 75 % | 180 s | C31 S4 |
| 5 | Singles à 85, 90, 92 % puis 1x4 à 75 % | 1 à 85 %, 1 à 90 %, 1 à 92 %, 4 à 75 % | 180 s | C21 S5 |
| 6 | Allégée 3x4 à 60 % | 3 x 4 à 60 % | 90 s | C31 S6 |
| 7 | Test 1RM séparé | 5 à 40 %, 3 à 60 %, 1 à 75 %, 1 à 85 %, 1 à 92 %, 1 à 97 %, 1 à 100 % | 180 s | tous les cycles |

Kilos avec vos 1RM :

| Semaine | Back Squat 110 kg | Front Squat 85 kg | Zercher Squat 90 kg |
|---|---|---|---|
| 1 | 6 x 4 à 67,5 kg | 6 x 4 à 52,5 kg | 6 x 4 à 55 kg |
| 2 | 4 x 3 à 80 kg | 4 x 3 à 60 kg | 4 x 3 à 65 kg |
| 3 | 2 à 87,5 kg, 3 à 82,5 kg, 4 à 80 kg, 5 à 75 kg | 2 à 67,5 kg, 3 à 65 kg, 4 à 60 kg, 5 à 57,5 kg | 2 à 72,5 kg, 3 à 67,5 kg, 4 à 65 kg, 5 à 60 kg |
| 4 | 1 à 87,5 kg, 1 à 92,5 kg, 1 à 95 kg, 3 x 3 à 82,5 kg | 1 à 67,5 kg, 1 à 72,5 kg, 1 à 75 kg, 3 x 3 à 65 kg | 1 à 72,5 kg, 1 à 75 kg, 1 à 77,5 kg, 3 x 3 à 67,5 kg |
| 5 | 1 à 92,5 kg, 1 à 100 kg, 1 à 100 kg, 4 à 82,5 kg | 1 à 72,5 kg, 1 à 77,5 kg, 1 à 77,5 kg, 4 à 65 kg | 1 à 77,5 kg, 1 à 80 kg, 1 à 82,5 kg, 4 à 67,5 kg |
| 6 | 3 x 4 à 65 kg | 3 x 4 à 50 kg | 3 x 4 à 55 kg |

Contrôles : % max de S1 à S5 62, 72, 80, 87, 92 %, S6 60 % ; 6, 4, 4, 6, 4, 3 séries par semaine ; 5 structures différentes.

## Cycle 39 (C39) : Tirage D, départ arrêté et dégressif (Mixte, famille tirage, 6 semaines + test)

Séries de 6 avec départ arrêté au sol, série lourde suivie de séries dégressives, six singles à départ arrêté, deux vagues, puis trois singles lourds avec des triples plus légers.

| Semaine | Phase | Séries (reps à % du 1RM) | Repos | Repos repris de |
|---|---|---|---|---|
| 1 | 3x6 à 62 %, départ arrêté au sol | 3 x 6 à 62 % | 90 s | C24 S1 |
| 2 | 1x5 à 70 % puis 3x5 à 62 % | 5 à 70 %, 3 x 5 à 62 % | 120 s | C23 S2 |
| 3 | 6x1 à 77 %, départ arrêté au sol | 6 x 1 à 77 % | 150 s | C24 S3 |
| 4 | 2 vagues 3, 2 à 72, 80 % puis 76, 84 % | 3 à 72 %, 2 à 80 %, 3 à 76 %, 2 à 84 % | 180 s | C23 S4 |
| 5 | Singles à 85, 88, 91 % puis 2x3 à 78 % | 1 à 85 %, 1 à 88 %, 1 à 91 %, 2 x 3 à 78 % | 180 s | C32 S5 |
| 6 | Allégée 3x4 à 60 % | 3 x 4 à 60 % | 120 s | C23 S6 |
| 7 | Test 1RM séparé | 5 à 40 %, 3 à 60 %, 1 à 75 %, 1 à 85 %, 1 à 92 %, 1 à 97 %, 1 à 100 % | 180 s | tous les cycles |

Kilos avec vos 1RM :

| Semaine | Deadlift 130 kg | Clean Pull 45 kg (!) |
|---|---|---|
| 1 | 3 x 6 à 80 kg | 3 x 6 à 27,5 kg |
| 2 | 5 à 90 kg, 3 x 5 à 80 kg | 5 à 32,5 kg, 3 x 5 à 27,5 kg |
| 3 | 6 x 1 à 100 kg | 6 x 1 à 35 kg |
| 4 | 3 à 92,5 kg, 2 à 105 kg, 3 à 100 kg, 2 à 110 kg | 3 à 32,5 kg, 2 à 35 kg, 3 à 35 kg, 2 à 37,5 kg |
| 5 | 1 à 110 kg, 1 à 115 kg, 1 à 117,5 kg, 2 x 3 à 102,5 kg | 1 à 37,5 kg, 1 à 40 kg, 1 à 40 kg, 2 x 3 à 35 kg |
| 6 | 3 x 4 à 77,5 kg | 3 x 4 à 27,5 kg |

Contrôles : % max de S1 à S5 62, 70, 77, 84, 91 %, S6 60 % ; 3, 4, 6, 4, 5, 3 séries par semaine ; 5 structures différentes.

## Cycle 40 (C40) : Tirage E, volume et pics (Volume, famille tirage, 6 semaines + test)

Du volume en séries de 8 puis de 4, une pyramide montante, des doubles lourds suivis d'une série longue, et un single à 90 % avec des doubles.

| Semaine | Phase | Séries (reps à % du 1RM) | Repos | Repos repris de |
|---|---|---|---|---|
| 1 | 4x8 à 60 % | 4 x 8 à 60 % | 90 s | C24 S1 |
| 2 | 6x4 à 68 % | 6 x 4 à 68 % | 120 s | C32 S2 |
| 3 | Pyramide 6, 5, 4, 3 à 64, 68, 72, 76 % | 6 à 64 %, 5 à 68 %, 4 à 72 %, 3 à 76 % | 150 s | C21 S3 |
| 4 | 5x2 à 83 % puis 1x6 à 65 % | 5 x 2 à 83 %, 6 à 65 % | 180 s | C24 S4 |
| 5 | 1 à 90 % puis 4x2 à 80 % | 1 à 90 %, 4 x 2 à 80 % | 180 s | C23 S5 |
| 6 | Allégée 3x5 à 60 % | 3 x 5 à 60 % | 120 s | C23 S6 |
| 7 | Test 1RM séparé | 5 à 40 %, 3 à 60 %, 1 à 75 %, 1 à 85 %, 1 à 92 %, 1 à 97 %, 1 à 100 % | 180 s | tous les cycles |

Kilos avec vos 1RM :

| Semaine | Deadlift 130 kg | Clean Pull 45 kg (!) |
|---|---|---|
| 1 | 4 x 8 à 77,5 kg | 4 x 8 à 27,5 kg |
| 2 | 6 x 4 à 87,5 kg | 6 x 4 à 30 kg |
| 3 | 6 à 82,5 kg, 5 à 87,5 kg, 4 à 92,5 kg, 3 à 100 kg | 6 à 30 kg, 5 à 30 kg, 4 à 32,5 kg, 3 à 35 kg |
| 4 | 5 x 2 à 107,5 kg, 6 à 85 kg | 5 x 2 à 37,5 kg, 6 à 30 kg |
| 5 | 1 à 117,5 kg, 4 x 2 à 105 kg | 1 à 40 kg, 4 x 2 à 35 kg |
| 6 | 3 x 5 à 77,5 kg | 3 x 5 à 27,5 kg |

Contrôles : % max de S1 à S5 60, 68, 76, 83, 90 %, S6 60 % ; 4, 6, 4, 6, 5, 3 séries par semaine ; 5 structures différentes.

## Cycle 41 (C41) : Épaulé D, genou, EMOM et singles (Technique, famille epaule, 6 semaines + test)

Départ au dessus du genou, escalier de doubles, EMOM de doubles, cinq singles avec pause, puis quatre singles croissants. Toujours une rep en réserve, jamais à l'échec.

| Semaine | Phase | Séries (reps à % du 1RM) | Repos | Repos repris de |
|---|---|---|---|---|
| 1 | 4x3 à 60 %, départ au dessus du genou | 4 x 3 à 60 % | 90 s | C25 S1 |
| 2 | Escalier 3, 2, 2, 2 à 62, 66, 68, 68 % | 3 à 62 %, 2 à 66 %, 2 x 2 à 68 % | 90 s | C25 S2 |
| 3 | EMOM 6 min, 2 reps à 72 % | 6 x 2 à 72 % | 60 s | C25 S3 |
| 4 | 5x1 à 80 %, pause 2 s au dessus du genou | 5 x 1 à 80 % | 120 s | C33 S3 |
| 5 | Singles à 78, 83, 86, 88 % puis 1x2 à 80 % | 1 à 78 %, 1 à 83 %, 1 à 86 %, 1 à 88 %, 2 à 80 % | 150 s | C25 S5 |
| 6 | Allégée 3x3 à 58 % | 3 x 3 à 58 % | 90 s | C26 S6 |
| 7 | Test 1RM séparé | 5 à 40 %, 3 à 60 %, 1 à 75 %, 1 à 85 %, 1 à 92 %, 1 à 97 %, 1 à 100 % | 180 s | tous les cycles |

Kilos avec vos 1RM :

| Semaine | Squat Clean 70 kg (!) | Power Clean 75 kg (!) | Hang Power Clean 65 kg | Power Clean & Jerk 55 kg (!) |
|---|---|---|---|---|
| 1 | 4 x 3 à 42,5 kg | 4 x 3 à 45 kg | 4 x 3 à 40 kg | 4 x 3 à 32,5 kg |
| 2 | 3 à 42,5 kg, 2 à 45 kg, 2 x 2 à 47,5 kg | 3 à 47,5 kg, 2 à 50 kg, 2 x 2 à 50 kg | 3 à 40 kg, 2 à 42,5 kg, 2 x 2 à 45 kg | 3 à 35 kg, 2 à 37,5 kg, 2 x 2 à 37,5 kg |
| 3 | 6 x 2 à 50 kg | 6 x 2 à 55 kg | 6 x 2 à 47,5 kg | 6 x 2 à 40 kg |
| 4 | 5 x 1 à 55 kg | 5 x 1 à 60 kg | 5 x 1 à 52,5 kg | 5 x 1 à 45 kg |
| 5 | 1 à 55 kg, 1 à 57,5 kg, 1 à 60 kg, 1 à 62,5 kg, 2 à 55 kg | 1 à 57,5 kg, 1 à 62,5 kg, 1 à 65 kg, 1 à 65 kg, 2 à 60 kg | 1 à 50 kg, 1 à 55 kg, 1 à 55 kg, 1 à 57,5 kg, 2 à 52,5 kg | 1 à 42,5 kg, 1 à 45 kg, 1 à 47,5 kg, 1 à 47,5 kg, 2 à 45 kg |
| 6 | 3 x 3 à 40 kg | 3 x 3 à 42,5 kg | 3 x 3 à 37,5 kg | 3 x 3 à 32,5 kg |

Contrôles : % max de S1 à S5 60, 68, 72, 80, 88 %, S6 58 % ; 4, 4, 6, 5, 5, 3 séries par semaine ; 5 structures différentes.

## Cycle 42 (C42) : Épaulé E, vagues et singles (Mixte, famille epaule, 6 semaines + test)

Séries de 4 avec tirage lent, trois vagues 3, 2, cinq doubles, un double suivi de trois singles, et trois singles croissants avec des doubles. Jamais plus de 90 %, toujours une rep en réserve.

| Semaine | Phase | Séries (reps à % du 1RM) | Repos | Repos repris de |
|---|---|---|---|---|
| 1 | 3x4 à 60 %, tirage lent | 3 x 4 à 60 % | 90 s | C26 S1 |
| 2 | 3 vagues 3, 2 à 66, 70 % | 3 x 3 à 66 %, 3 x 2 à 70 % | 120 s | C26 S2 |
| 3 | 5x2 à 76 % | 5 x 2 à 76 % | 120 s | C33 S3 |
| 4 | 1x2 à 82 % puis 3x1 à 78 % | 2 à 82 %, 3 x 1 à 78 % | 120 s | C26 S4 |
| 5 | Singles à 82, 86, 90 % puis 3x2 à 75 % | 1 à 82 %, 1 à 86 %, 1 à 90 %, 3 x 2 à 75 % | 150 s | C26 S5 |
| 6 | Allégée 4x2 à 60 % | 4 x 2 à 60 % | 90 s | C25 S6 |
| 7 | Test 1RM séparé | 5 à 40 %, 3 à 60 %, 1 à 75 %, 1 à 85 %, 1 à 92 %, 1 à 97 %, 1 à 100 % | 180 s | tous les cycles |

Kilos avec vos 1RM :

| Semaine | Squat Clean 70 kg (!) | Power Clean 75 kg (!) | Hang Power Clean 65 kg | Power Clean & Jerk 55 kg (!) |
|---|---|---|---|---|
| 1 | 3 x 4 à 42,5 kg | 3 x 4 à 45 kg | 3 x 4 à 40 kg | 3 x 4 à 32,5 kg |
| 2 | 3 x 3 à 45 kg, 3 x 2 à 50 kg | 3 x 3 à 50 kg, 3 x 2 à 52,5 kg | 3 x 3 à 42,5 kg, 3 x 2 à 45 kg | 3 x 3 à 37,5 kg, 3 x 2 à 37,5 kg |
| 3 | 5 x 2 à 52,5 kg | 5 x 2 à 57,5 kg | 5 x 2 à 50 kg | 5 x 2 à 42,5 kg |
| 4 | 2 à 57,5 kg, 3 x 1 à 55 kg | 2 à 62,5 kg, 3 x 1 à 57,5 kg | 2 à 52,5 kg, 3 x 1 à 50 kg | 2 à 45 kg, 3 x 1 à 42,5 kg |
| 5 | 1 à 57,5 kg, 1 à 60 kg, 1 à 62,5 kg, 3 x 2 à 52,5 kg | 1 à 62,5 kg, 1 à 65 kg, 1 à 67,5 kg, 3 x 2 à 57,5 kg | 1 à 52,5 kg, 1 à 55 kg, 1 à 57,5 kg, 3 x 2 à 50 kg | 1 à 45 kg, 1 à 47,5 kg, 1 à 50 kg, 3 x 2 à 42,5 kg |
| 6 | 4 x 2 à 42,5 kg | 4 x 2 à 45 kg | 4 x 2 à 40 kg | 4 x 2 à 32,5 kg |

Contrôles : % max de S1 à S5 60, 70, 76, 82, 90 %, S6 60 % ; 3, 6, 5, 4, 6, 4 séries par semaine ; 5 structures différentes.

## Cycle 43 (C43) : Arraché D, tenue, vagues et singles (Technique, famille arrache, 6 semaines + test)

Doubles avec tenue à la réception, triples depuis le genou, deux vagues 2, 1, 1, singles croissants avec des doubles, puis six singles. Jamais plus de 90 %, toujours une rep en réserve.

| Semaine | Phase | Séries (reps à % du 1RM) | Repos | Repos repris de |
|---|---|---|---|---|
| 1 | 6x2 à 56 %, tenue 3 s à la réception | 6 x 2 à 56 % | 90 s | C28 S1 |
| 2 | 4x3 à 64 %, départ au dessus du genou | 4 x 3 à 64 % | 90 s | C34 S2 |
| 3 | 2 vagues 2, 1, 1 à 66, 70, 74 % | 2 x 2 à 66 %, 2 x 1 à 70 %, 2 x 1 à 74 % | 120 s | C27 S3 |
| 4 | Singles à 72, 76, 80 % puis 2x2 à 70 % | 1 à 72 %, 1 à 76 %, 1 à 80 %, 2 x 2 à 70 % | 120 s | C27 S4 |
| 5 | Singles à 80, 84, 88 % puis 3x1 à 82 % | 1 à 80 %, 1 à 84 %, 1 à 88 %, 3 x 1 à 82 % | 150 s | C27 S5 |
| 6 | Allégée 3x2 à 58 % | 3 x 2 à 58 % | 90 s | C28 S6 |
| 7 | Test 1RM séparé | 5 à 40 %, 3 à 60 %, 1 à 75 %, 1 à 85 %, 1 à 92 %, 1 à 97 %, 1 à 100 % | 180 s | tous les cycles |

Kilos avec vos 1RM :

| Semaine | Power Snatch 45 kg (!) | Squat Snatch 41 kg (!) |
|---|---|---|
| 1 | 6 x 2 à 25 kg | 6 x 2 à 22,5 kg |
| 2 | 4 x 3 à 30 kg | 4 x 3 à 25 kg |
| 3 | 2 x 2 à 30 kg, 2 x 1 à 32,5 kg, 2 x 1 à 32,5 kg | 2 x 2 à 27,5 kg, 2 x 1 à 27,5 kg, 2 x 1 à 30 kg |
| 4 | 1 à 32,5 kg, 1 à 35 kg, 1 à 35 kg, 2 x 2 à 32,5 kg | 1 à 30 kg, 1 à 30 kg, 1 à 32,5 kg, 2 x 2 à 27,5 kg |
| 5 | 1 à 35 kg, 1 à 37,5 kg, 1 à 40 kg, 3 x 1 à 37,5 kg | 1 à 32,5 kg, 1 à 35 kg, 1 à 35 kg, 3 x 1 à 32,5 kg |
| 6 | 3 x 2 à 25 kg | 3 x 2 à 25 kg |

Contrôles : % max de S1 à S5 56, 64, 74, 80, 88 %, S6 58 % ; 6, 4, 6, 5, 6, 3 séries par semaine ; 5 structures différentes.

## Cycle 44 (C44) : Arraché E, complexes et singles (Technique, famille arrache, 6 semaines + test)

Complexes tirage puis arraché, triples depuis le dessous du genou, six singles avec tenue, doubles puis singles, et trois singles croissants avec des doubles. Jamais plus de 90 %, toujours une rep en réserve.

| Semaine | Phase | Séries (reps à % du 1RM) | Repos | Repos repris de |
|---|---|---|---|---|
| 1 | 5 complexes (1 tirage + 1 arraché, 2 reps) à 58 % | 5 x 2 à 58 % | 90 s | C26 S1 |
| 2 | 3x3 à 64 %, départ sous le genou | 3 x 3 à 64 % | 90 s | C34 S2 |
| 3 | 6x1 à 72 %, tenue 2 s à la réception | 6 x 1 à 72 % | 75 s | C27 S2 |
| 4 | 3x2 à 76 % puis 2x1 à 80 % | 3 x 2 à 76 %, 2 x 1 à 80 % | 120 s | C28 S3 |
| 5 | Singles à 80, 85, 88 % puis 2x2 à 78 % | 1 à 80 %, 1 à 85 %, 1 à 88 %, 2 x 2 à 78 % | 150 s | C28 S5 |
| 6 | Allégée 3x3 à 56 % | 3 x 3 à 56 % | 90 s | C28 S6 |
| 7 | Test 1RM séparé | 5 à 40 %, 3 à 60 %, 1 à 75 %, 1 à 85 %, 1 à 92 %, 1 à 97 %, 1 à 100 % | 180 s | tous les cycles |

Kilos avec vos 1RM :

| Semaine | Power Snatch 45 kg (!) | Squat Snatch 41 kg (!) |
|---|---|---|
| 1 | 5 x 2 à 25 kg | 5 x 2 à 25 kg |
| 2 | 3 x 3 à 30 kg | 3 x 3 à 25 kg |
| 3 | 6 x 1 à 32,5 kg | 6 x 1 à 30 kg |
| 4 | 3 x 2 à 35 kg, 2 x 1 à 35 kg | 3 x 2 à 30 kg, 2 x 1 à 32,5 kg |
| 5 | 1 à 35 kg, 1 à 37,5 kg, 1 à 40 kg, 2 x 2 à 35 kg | 1 à 32,5 kg, 1 à 35 kg, 1 à 35 kg, 2 x 2 à 32,5 kg |
| 6 | 3 x 3 à 25 kg | 3 x 3 à 22,5 kg |

Contrôles : % max de S1 à S5 58, 64, 72, 80, 88 %, S6 56 % ; 5, 3, 6, 5, 5, 3 séries par semaine ; 5 structures différentes.

## Cycle 45 (C45) : Jeté C, dip lent, EMOM et singles (Technique, famille jete, 6 semaines + test)

Séries de 4 avec dip lent, escalier, EMOM de singles, doubles puis singles, et singles croissants avec des doubles. Jamais plus de 90 %, toujours une rep en réserve.

| Semaine | Phase | Séries (reps à % du 1RM) | Repos | Repos repris de |
|---|---|---|---|---|
| 1 | 4x4 à 60 %, dip lent 2 s | 4 x 4 à 60 % | 90 s | C29 S1 |
| 2 | Escalier 3, 3, 2, 2 à 62, 66, 68, 68 % | 3 à 62 %, 3 à 66 %, 2 x 2 à 68 % | 90 s | C29 S2 |
| 3 | EMOM 8 min, 1 rep à 74 % | 8 x 1 à 74 % | 60 s | C34 S3 |
| 4 | 4x2 à 76 % puis 2x1 à 80 % | 4 x 2 à 76 %, 2 x 1 à 80 % | 120 s | C35 S4 |
| 5 | Singles à 82, 86, 88 % puis 2x2 à 78 % | 1 à 82 %, 1 à 86 %, 1 à 88 %, 2 x 2 à 78 % | 150 s | C35 S5 |
| 6 | Allégée 3x3 à 58 % | 3 x 3 à 58 % | 90 s | C29 S6 |
| 7 | Test 1RM séparé | 5 à 40 %, 3 à 60 %, 1 à 75 %, 1 à 85 %, 1 à 92 %, 1 à 97 %, 1 à 100 % | 180 s | tous les cycles |

Kilos avec vos 1RM :

| Semaine | Push Jerk 45 kg (!) | Split Jerk 45 kg (!) |
|---|---|---|
| 1 | 4 x 4 à 27,5 kg | 4 x 4 à 27,5 kg |
| 2 | 3 à 27,5 kg, 3 à 30 kg, 2 x 2 à 30 kg | 3 à 27,5 kg, 3 à 30 kg, 2 x 2 à 30 kg |
| 3 | 8 x 1 à 32,5 kg | 8 x 1 à 32,5 kg |
| 4 | 4 x 2 à 35 kg, 2 x 1 à 35 kg | 4 x 2 à 35 kg, 2 x 1 à 35 kg |
| 5 | 1 à 37,5 kg, 1 à 37,5 kg, 1 à 40 kg, 2 x 2 à 35 kg | 1 à 37,5 kg, 1 à 37,5 kg, 1 à 40 kg, 2 x 2 à 35 kg |
| 6 | 3 x 3 à 25 kg | 3 x 3 à 25 kg |

Contrôles : % max de S1 à S5 60, 68, 74, 80, 88 %, S6 58 % ; 4, 4, 8, 6, 5, 3 séries par semaine ; 5 structures différentes.

## Cycle 46 (C46) : Jeté D, tenue et pyramide (Mixte, famille jete, 6 semaines + test)

Triples en volume, doubles avec tenue au dessus de la tête, pyramide courte, trois vagues 2, 1, puis un single à 90 % avec des singles plus légers. Toujours une rep en réserve.

| Semaine | Phase | Séries (reps à % du 1RM) | Repos | Repos repris de |
|---|---|---|---|---|
| 1 | 3x5 à 62 % | 3 x 5 à 62 % | 90 s | C29 S1 |
| 2 | 5x2 à 70 %, tenue 3 s au dessus de la tête | 5 x 2 à 70 % | 90 s | C29 S2 |
| 3 | Pyramide 3, 2, 1, 1 à 66, 72, 76, 76 % | 3 à 66 %, 2 à 72 %, 2 x 1 à 76 % | 120 s | C29 S3 |
| 4 | 3 vagues 2, 1 à 74, 82 % | 3 x 2 à 74 %, 3 x 1 à 82 % | 150 s | C29 S4 |
| 5 | 1 à 90 % puis 4x1 à 80 % | 1 à 90 %, 4 x 1 à 80 % | 180 s | C29 S5 |
| 6 | Allégée 4x2 à 58 % | 4 x 2 à 58 % | 90 s | C35 S6 |
| 7 | Test 1RM séparé | 5 à 40 %, 3 à 60 %, 1 à 75 %, 1 à 85 %, 1 à 92 %, 1 à 97 %, 1 à 100 % | 180 s | tous les cycles |

Kilos avec vos 1RM :

| Semaine | Push Jerk 45 kg (!) | Split Jerk 45 kg (!) |
|---|---|---|
| 1 | 3 x 5 à 27,5 kg | 3 x 5 à 27,5 kg |
| 2 | 5 x 2 à 32,5 kg | 5 x 2 à 32,5 kg |
| 3 | 3 à 30 kg, 2 à 32,5 kg, 2 x 1 à 35 kg | 3 à 30 kg, 2 à 32,5 kg, 2 x 1 à 35 kg |
| 4 | 3 x 2 à 32,5 kg, 3 x 1 à 37,5 kg | 3 x 2 à 32,5 kg, 3 x 1 à 37,5 kg |
| 5 | 1 à 40 kg, 4 x 1 à 35 kg | 1 à 40 kg, 4 x 1 à 35 kg |
| 6 | 4 x 2 à 25 kg | 4 x 2 à 25 kg |

Contrôles : % max de S1 à S5 62, 70, 76, 82, 90 %, S6 58 % ; 3, 5, 4, 6, 5, 4 séries par semaine ; 5 structures différentes.

## Cycle 47 (C47) : Jeté E, dégressif et singles (Mixte, famille jete, 6 semaines + test)

Séries de 4, triples dégressifs, doubles suivis de singles, cinq singles, puis des singles croissants avec des doubles. Jamais plus de 90 %, toujours une rep en réserve.

| Semaine | Phase | Séries (reps à % du 1RM) | Repos | Repos repris de |
|---|---|---|---|---|
| 1 | 3x4 à 58 % | 3 x 4 à 58 % | 90 s | C29 S1 |
| 2 | Dégressif 3 à 66, 64, 62 % | 3 à 66 %, 3 à 64 %, 3 à 62 % | 90 s | C29 S2 |
| 3 | 4x2 à 72 % puis 2x1 à 68 % | 4 x 2 à 72 %, 2 x 1 à 68 % | 120 s | C35 S3 |
| 4 | 5x1 à 80 % | 5 x 1 à 80 % | 120 s | C35 S4 |
| 5 | Singles à 78, 83, 87 % puis 2x2 à 80 % | 1 à 78 %, 1 à 83 %, 1 à 87 %, 2 x 2 à 80 % | 150 s | C35 S5 |
| 6 | Allégée 3x2 à 58 % | 3 x 2 à 58 % | 90 s | C35 S6 |
| 7 | Test 1RM séparé | 5 à 40 %, 3 à 60 %, 1 à 75 %, 1 à 85 %, 1 à 92 %, 1 à 97 %, 1 à 100 % | 180 s | tous les cycles |

Kilos avec vos 1RM :

| Semaine | Push Jerk 45 kg (!) | Split Jerk 45 kg (!) |
|---|---|---|
| 1 | 3 x 4 à 25 kg | 3 x 4 à 25 kg |
| 2 | 3 à 30 kg, 3 à 30 kg, 3 à 27,5 kg | 3 à 30 kg, 3 à 30 kg, 3 à 27,5 kg |
| 3 | 4 x 2 à 32,5 kg, 2 x 1 à 30 kg | 4 x 2 à 32,5 kg, 2 x 1 à 30 kg |
| 4 | 5 x 1 à 35 kg | 5 x 1 à 35 kg |
| 5 | 1 à 35 kg, 1 à 37,5 kg, 1 à 40 kg, 2 x 2 à 35 kg | 1 à 35 kg, 1 à 37,5 kg, 1 à 40 kg, 2 x 2 à 35 kg |
| 6 | 3 x 2 à 25 kg | 3 x 2 à 25 kg |

Contrôles : % max de S1 à S5 58, 66, 72, 80, 87 %, S6 58 % ; 3, 3, 6, 5, 5, 3 séries par semaine ; 5 structures différentes.

## Cycle 48 (C48) : Développé C, volume et dégressif (Volume, famille developpe, 6 semaines + test)

Du volume en séries de 8 puis de 5, une pyramide montante, des triples lourds suivis d'une série longue, et un single à 88 % avec des doubles.

| Semaine | Phase | Séries (reps à % du 1RM) | Repos | Repos repris de |
|---|---|---|---|---|
| 1 | 5x8 à 58 % | 5 x 8 à 58 % | 90 s | C36 S1 |
| 2 | 6x5 à 66 % | 6 x 5 à 66 % | 120 s | C36 S2 |
| 3 | Pyramide 6, 5, 4, 3 à 62, 66, 70, 74 % | 6 à 62 %, 5 à 66 %, 4 à 70 %, 3 à 74 % | 120 s | C36 S3 |
| 4 | 4x3 à 80 % puis 1x8 à 62 % | 4 x 3 à 80 %, 8 à 62 % | 150 s | C36 S4 |
| 5 | 1 à 88 % puis 4x2 à 80 % | 1 à 88 %, 4 x 2 à 80 % | 180 s | C36 S5 |
| 6 | Allégée 3x6 à 58 % | 3 x 6 à 58 % | 90 s | C36 S6 |
| 7 | Test 1RM séparé | 5 à 40 %, 3 à 60 %, 1 à 75 %, 1 à 85 %, 1 à 92 %, 1 à 97 %, 1 à 100 % | 180 s | tous les cycles |

Kilos avec vos 1RM :

| Semaine | Push Press 35 kg (!) | Strict Press 55 kg (!) |
|---|---|---|
| 1 | 5 x 8 à 20 kg | 5 x 8 à 32,5 kg |
| 2 | 6 x 5 à 22,5 kg | 6 x 5 à 37,5 kg |
| 3 | 6 à 22,5 kg, 5 à 22,5 kg, 4 à 25 kg, 3 à 25 kg | 6 à 35 kg, 5 à 37,5 kg, 4 à 37,5 kg, 3 à 40 kg |
| 4 | 4 x 3 à 27,5 kg, 8 à 22,5 kg | 4 x 3 à 45 kg, 8 à 35 kg |
| 5 | 1 à 30 kg, 4 x 2 à 27,5 kg | 1 à 47,5 kg, 4 x 2 à 45 kg |
| 6 | 3 x 6 à 20 kg | 3 x 6 à 32,5 kg |

Contrôles : % max de S1 à S5 58, 66, 74, 80, 88 %, S6 58 % ; 5, 6, 4, 5, 5, 3 séries par semaine ; 5 structures différentes.

## Cycle 49 (C49) : Développé D, pause, clusters et singles (Technique, famille developpe, 6 semaines + test)

Séries de 5 avec pause en bas, triples en tempo lent, clusters de doubles, deux vagues 3, 2, 1, et trois singles lourds avec des triples plus légers.

| Semaine | Phase | Séries (reps à % du 1RM) | Repos | Repos repris de |
|---|---|---|---|---|
| 1 | 5x5 à 60 %, pause 1 s en bas | 5 x 5 à 60 % | 90 s | C36 S1 |
| 2 | 6x3 à 68 %, tempo 3 s en descente | 6 x 3 à 68 % | 120 s | C36 S2 |
| 3 | 5 clusters de 2 reps à 75 % (10 s entre les reps) | 5 x 2 à 75 % | 120 s | C36 S3 |
| 4 | 2 vagues 3, 2, 1 à 72, 78, 82 % | 2 x 3 à 72 %, 2 x 2 à 78 %, 2 x 1 à 82 % | 120 s | C30 S4 |
| 5 | Singles à 84, 88, 90 % puis 2x3 à 76 % | 1 à 84 %, 1 à 88 %, 1 à 90 %, 2 x 3 à 76 % | 150 s | C30 S5 |
| 6 | Allégée 4x3 à 58 % | 4 x 3 à 58 % | 90 s | C30 S6 |
| 7 | Test 1RM séparé | 5 à 40 %, 3 à 60 %, 1 à 75 %, 1 à 85 %, 1 à 92 %, 1 à 97 %, 1 à 100 % | 180 s | tous les cycles |

Kilos avec vos 1RM :

| Semaine | Push Press 35 kg (!) | Strict Press 55 kg (!) |
|---|---|---|
| 1 | 5 x 5 à 20 kg | 5 x 5 à 32,5 kg |
| 2 | 6 x 3 à 25 kg | 6 x 3 à 37,5 kg |
| 3 | 5 x 2 à 27,5 kg | 5 x 2 à 42,5 kg |
| 4 | 2 x 3 à 25 kg, 2 x 2 à 27,5 kg, 2 x 1 à 27,5 kg | 2 x 3 à 40 kg, 2 x 2 à 42,5 kg, 2 x 1 à 45 kg |
| 5 | 1 à 30 kg, 1 à 30 kg, 1 à 32,5 kg, 2 x 3 à 27,5 kg | 1 à 45 kg, 1 à 47,5 kg, 1 à 50 kg, 2 x 3 à 42,5 kg |
| 6 | 4 x 3 à 20 kg | 4 x 3 à 32,5 kg |

Contrôles : % max de S1 à S5 60, 68, 75, 82, 90 %, S6 58 % ; 5, 6, 5, 6, 5, 4 séries par semaine ; 5 structures différentes.

## Cycle 50 (C50) : Développé E, EMOM, force et singles (Intensité, famille developpe, 6 semaines + test)

Séries de 6, EMOM de triples, six doubles, triples lourds suivis d'une série de 5, et trois singles lourds avec des triples plus légers.

| Semaine | Phase | Séries (reps à % du 1RM) | Repos | Repos repris de |
|---|---|---|---|---|
| 1 | 3x6 à 62 % | 3 x 6 à 62 % | 90 s | C36 S1 |
| 2 | EMOM 6 min, 3 reps à 70 % | 6 x 3 à 70 % | 60 s | C30 S2 |
| 3 | 6x2 à 78 % | 6 x 2 à 78 % | 120 s | C36 S3 |
| 4 | 3x2 à 85 % puis 1x5 à 70 % | 3 x 2 à 85 %, 5 à 70 % | 150 s | C36 S4 |
| 5 | Singles à 85, 88, 90 % puis 3x3 à 78 % | 1 à 85 %, 1 à 88 %, 1 à 90 %, 3 x 3 à 78 % | 150 s | C30 S5 |
| 6 | Allégée 3x4 à 60 % | 3 x 4 à 60 % | 90 s | C30 S6 |
| 7 | Test 1RM séparé | 5 à 40 %, 3 à 60 %, 1 à 75 %, 1 à 85 %, 1 à 92 %, 1 à 97 %, 1 à 100 % | 180 s | tous les cycles |

Kilos avec vos 1RM :

| Semaine | Push Press 35 kg (!) | Strict Press 55 kg (!) |
|---|---|---|
| 1 | 3 x 6 à 22,5 kg | 3 x 6 à 35 kg |
| 2 | 6 x 3 à 25 kg | 6 x 3 à 37,5 kg |
| 3 | 6 x 2 à 27,5 kg | 6 x 2 à 42,5 kg |
| 4 | 3 x 2 à 30 kg, 5 à 25 kg | 3 x 2 à 47,5 kg, 5 à 37,5 kg |
| 5 | 1 à 30 kg, 1 à 30 kg, 1 à 32,5 kg, 3 x 3 à 27,5 kg | 1 à 47,5 kg, 1 à 47,5 kg, 1 à 50 kg, 3 x 3 à 42,5 kg |
| 6 | 3 x 4 à 20 kg | 3 x 4 à 32,5 kg |

Contrôles : % max de S1 à S5 62, 70, 78, 85, 90 %, S6 60 % ; 3, 6, 6, 4, 6, 3 séries par semaine ; 5 structures différentes.

## Contrôles automatiques

Les 14 cycles passent tous les contrôles : % max strictement croissant, 5 structures différentes par cycle, S6 allégée à 65 % au plus, reps et pourcentages dans les bornes (techniques : 90 % et 5 reps au plus), au plus 10 séries par semaine, repos identiques à la semaine citée, aucun cycle identique à un autre de sa famille, aucun tiret long ou moyen.

## Après votre validation (étape 2, non faite)

Intégration dans `FORCE_CYCLES`, `CYCLE_META`, `CYCLE_FAMILIES`, liste « Choisir moi même » à 50 cycles, gel des 37 anciens cycles inchangé (`outils/gel-cycles.json`), régénération de `docs/CYCLES.md`, `data/cycles_generiques.json`, `docs/CYCLES-KILOS.md`, extension de `verifier-cycles.js` et tests de tirage par famille.
