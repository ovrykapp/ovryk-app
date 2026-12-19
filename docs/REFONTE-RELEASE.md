# Refonte design, notes de livraison

Branche : `refonte-design` (26 commits depuis `main`, point de départ d0af63a). Versions v179 à v197. Rien n'est fusionné.

## 1. Résumé par étape

| Étape | Contenu | Version |
|---|---|---|
| 1 | Thème global, polices locales, dock à 4 onglets (Accueil, Cycles, Séance, Progrès) | v179 |
| 2 | Accueil par mouvements ("Mes mouvements", carte du jour), séance lancée par mouvement, les cycles sont le programme | v180 |
| 3 | Écran Cycles avec sélecteur de mouvements, "Nouveau cycle" (saisie rapide du 1RM), départs futurs écartés du jour | v181, v182 |
| 4 | Tirage du mouvement suivant en deux temps (famille pondérée par zones musculaires, puis mouvement), "Retirer", liste de secours, champ optionnel `remplace_par` | v183, v184 |
| 5a à 5e | Écran Séance : en-tête et progression, lignes de séries et cercles, anneau de repos (barre du bas seulement quand l'anneau est hors écran), défilement minimal après validation, "Chargement par côté", "Ajuster la charge", "+ Ajouter une série", test de 1RM et "Garder mon 1RM actuel" | v185 à v190 |
| 5f | Séance compacte à 390 x 844 : anneau de 176 px, indices sur une ligne | v191 |
| 6 | Progrès : cartes de 1RM, graphique par cycle, dernières séances, marquage "terminé" et "remplacé par" conservé | v192 |
| 7 | Routines et onglet Exercices retirés de l'interface (données conservées), "Ajouter un exercice" dans Réglages (Lifting seulement), "Départ du cycle" et 1RM dans la fiche du mouvement, relance d'une séance passée par son mouvement, retour de la fiche vers Progrès | v193, v194 |
| Nettoyage | Titre de la page et du manifeste, légende de "Charge de la semaine", filtres Équipement | v195 à v197 |

Ce qui n'a pas changé : le format des clés `ovryk.*`, les calculs de charge et de 1RM, `migrateSchema`, l'export, l'import, la restauration locale et la sauvegarde en ligne. Les routines restent dans les données, l'export et l'import ; seule l'interface est masquée (constante `ROUTINES_UI_VISIBLE = false` dans `index.html`).

## 2. Risques connus

* **Routines inaccessibles.** Aucun écran ne permet plus de les créer, modifier ou supprimer. Une routine existante reste dans les données et dans l'export. Une séance passée faite depuis une routine garde son bouton "Refaire cette séance" ; les autres se refont par leur mouvement.
* **Fonctions de l'ancien onglet Exercices.** Recherche, filtres et liste complète ne sont plus à l'écran. L'ajout d'un exercice est dans Réglages, le 1RM et le départ du cycle dans la fiche du mouvement (Progrès). "Activer des cycles" en lot n'existe plus, seul "Nouveau cycle" (un mouvement à la fois) reste.
* **Tests retirés.** Six tests qui pilotaient les écrans retirés ont été supprimés ensuite (nettoyage groupé, ils restent dans l'historique git ; la note est dans `docs/TESTS-RETIRES.md`) : routines, programme, salle et équivalents, On Air, palier, carte "Au programme". Ils étaient déjà en échec avant l'étape 7. Les fonctions correspondantes ne sont plus couvertes par un test automatique.
* **Données abîmées.** Le chantier "gardes de lecture" reste abandonné : 13 variantes de données abîmées peuvent encore faire planter le démarrage (risque accepté). Une seule garde a été ajoutée, dans `countSessionsForExercise`.
* **Minuteur de repos.** Il n'est pas conservé après un rechargement de la page (comme avant). Mise à jour postérieure à la refonte : depuis v213 il survit au rechargement (clé temporaire `ovryk.restTimer`), et depuis v214 à v216 une alerte facultative écran verrouillé peut le doubler par un push (serveur Cloudflare à part, voir `docs/PUSH.md` et `docs/PUSH-LATENCY.md`).
* **Purge muscu.** Au premier lancement, si l'appareil contient encore des exercices hors Lifting et que la purge n'a pas été faite, une confirmation s'affiche (déjà le cas sur `main`).
* **Mise à jour du cache.** Le service worker change de version à chaque livraison : l'ancienne version peut rester affichée jusqu'au deuxième rechargement.

## 3. Non testé sur iPhone

Tous les tests automatiques tournent sous Chromium (Playwright, 390 x 844). Rien n'a été vérifié dans Safari iOS ni dans l'application installée :

* l'anneau de repos et son `IntersectionObserver` (bascule anneau et barre du bas) ;
* le défilement minimal après validation d'une série, avec le dock et le clavier ;
* le rendu des polices locales et des hauteurs (barre d'état, zone sûre, dock) ;
* le clavier numérique sur les champs de 1RM, de charge et de date de départ ;
* le service worker et la mise à jour du cache sur l'application installée ;
* la feuille de partage (sauvegarde) et la sauvegarde en ligne sur le réseau mobile.

## 4. Vérifications faites

* Syntaxe du script, `verifier-cycles.js`, `smoke.py`, `undef.py`.
* 17 suites : 7 suites de restauration, `test_tirage_fin`, `test_cycles_seance`, `test_cleanup`, `test_cycles_20`, `test_auto_upload`, `test_anneau_repos`, `test_defilement_serie`, `test_progres`, `avant_apres_seance`, `test_etape7`.
* Comparaison avec l'export du 03/12 : après chargement et tour complet des écrans, les six clés `ovryk.*` sont identiques octet pour octet à ce que produit `main` ; cycles C5 (Deadlift) et C6 (Back Squat), 10 séances et 5 routines sont intacts.

## 5. Checklist de déploiement

Avant la bascule :
1. Sur l'app en ligne actuelle, faire "Exporter mes données" et garder le fichier (et "Envoyer une sauvegarde maintenant" si la sauvegarde en ligne est connectée).
2. Terminer la séance en cours, s'il y en a une, avant de publier. Ne pas publier pendant une séance active.
3. Vérifier que `APP_VERSION` (index.html) et `CACHE_VERSION` (sw.js) valent v197.
4. Fusionner la PR (par Ruben), attendre la fin du déploiement.

Après la bascule, sur le téléphone :
1. Ouvrir l'app, la fermer complètement, la rouvrir (2 rechargements) pour que le nouveau service worker prenne la main.
2. Réglages : la version affichée est v197, la date de dernière sauvegarde est inchangée.
3. Accueil : les mouvements en cours (Back Squat en C6, Deadlift en C5) sont là, avec la bonne semaine et le bon 1RM.
4. Progrès : cartes de 1RM, graphique, dernières séances, historique complet (10 séances).
5. Cycles : les deux cycles s'ouvrent, "Nouveau cycle" s'ouvre et se ferme.
6. Séance : démarrer une séance de mouvement, valider une série, voir l'anneau de repos, terminer la séance. Vérifier qu'elle apparaît dans l'historique.
7. Réglages : "Barre et disques", "Ajouter un exercice" (ouvrir puis fermer), export.
8. En cas de problème : réimporter l'export fait avant la bascule (Réglages, Importer mes données).

---

## 6. Texte de la PR (à copier)

**Titre**

Refonte design : accueil par mouvements, séance avec anneau de repos, Progrès, routines masquées

**Description**

Refonte complète de l'interface, en 7 étapes, sans changement du format des données.

Ce qui change pour l'utilisateur :
* Dock à 4 onglets : Accueil, Cycles, Séance, Progrès.
* Accueil par mouvements, avec la carte du jour et le prochain test 1RM.
* Écran Cycles avec sélecteur de mouvements et "Nouveau cycle" ; tirage du mouvement suivant en deux temps (famille pondérée, puis mouvement).
* Séance : en-tête et progression, lignes de séries en cercles, anneau de repos, chargement par côté, "Ajuster la charge", "+ Ajouter une série", test de 1RM avec "Garder mon 1RM actuel".
* Progrès : cartes de 1RM, graphique par cycle, dernières séances.
* Routines et onglet Exercices retirés de l'interface. "Ajouter un exercice" passe dans Réglages (Lifting seulement), le 1RM et le départ du cycle dans la fiche du mouvement. Une séance passée se refait par son mouvement.

Ce qui ne change pas : clés `ovryk.*`, calculs de charge et de 1RM, `migrateSchema`, export, import, restauration. Les routines restent dans les données et l'export.

Vérifications : 17 suites automatiques au vert (dont les 7 de restauration) (Chromium, 390 x 844) ; export du 03/12 chargé puis parcouru : les six clés sont identiques à celles produites par `main`, cycles C5 et C6, 10 séances et 5 routines intacts.

Risques : voir `docs/REFONTE-RELEASE.md` (routines inaccessibles, six tests retirés puis supprimés, voir `docs/TESTS-RETIRES.md`, rien vérifié sur iPhone).

Avant de fusionner : export de l'app en ligne, aucune séance en cours, 2 rechargements sur le téléphone ensuite (checklist dans `docs/REFONTE-RELEASE.md`).
