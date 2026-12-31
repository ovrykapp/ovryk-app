# LOT 27. Refonte du design (design-v2)

Statut (2026-12-31) : plan approuvé par Ruben le 2026-12-31 ; livraisons D0 à D10 enchaînées, chacune sur sa branche locale (design-v2-dN depuis main), fusion en --no-ff dans main, push de main et tag vNNN-stable (D0 : outils seulement, aucune version servie, pas de tag). Pas de PR, pas d'audit Opus pour ce lot (décision de Ruben). Point de retour : v245-stable, puis le tag de chaque livraison.

## But

L'interface devient visuellement celle d'une version de référence d'Ovryk fournie par Ruben (dossier hors du dépôt, jamais copié) : héros plein écran avec photo, panneau qui remonte, verre limité à ce qui flotte, barre d'onglets flottante, une seule teinte d'action orange, bleu pour l'échauffement, orange pour la barre, indigo pour le WOD, listes et séries opaques, clair et sombre. Seul le design est repris : ni le code, ni la clé de données, ni la table de sauvegarde, ni le serveur d'alerte, ni les WODs de la référence n'entrent dans l'app.

L'app garde toutes ses fonctions, ses données, ses clés ovryk.*, sa sauvegarde, sa restauration, son catalogue WOD privé importé (ovryk.wodCatalog reste hors DB_KEYS), ses filtres, Lancer, résultats, modification et regroupement.

## Décisions de Ruben (2026-12-31)

1. Clair et sombre suivent le réglage de l'iPhone (prefers-color-scheme), aucun réglage nouveau. L'app était toujours sombre jusqu'à v245.
2. Photos de la référence reprises (licence Unsplash), crédits du README de la référence affichés dans les Réglages ; un dégradé remplace une photo absente.
3. Écran WOD : héros, carte de verre, bouton « Tirer un WOD au sort », onglets WODs / Résultats ; liste du bas construite UNIQUEMENT depuis le catalogue privé importé : Benchmarks (catégorie nomme), Compétition (competition), Competitor (competitor), puis les WODs sans nom (wod) regroupés par format en sections repliées (30 lignes, puis « Voir plus »). Sections Héros, Maison et Tes WODs de la référence masquées. Aucun WOD de la référence copié.
4. Polices embarquées (assets/fonts, précachées) retirées à la dernière livraison ; police système proche d'Inter (-apple-system, SF Pro, system-ui, Inter si installée), rien d'externe.
5. Écrans ou fonctions présents seulement dans la référence : non repris dans ce lot (fiche WOD plein écran à charges réglables, ajout de WOD, records WOD, matériel dans les Réglages, thème manuel, lentille glissée au doigt, réfraction SVG, sons, sauvegarde de la référence).

## Comptes du catalogue privé (comptes seulement, rien n'est copié)

460 WODs : wod 425 (for time 275, AMRAP 102, every x 31, EMOM 17), nomme 17, competitor 14, competition 4 ; 21 WODs ont un nom. Aucun nom de WOD du catalogue n'est écrit dans le dépôt (anti-recopie).

## Livraisons

* D0 (aucune version) : test_design_v2.py (E1 à E6), mutations_design_v2.py, outils/fonctions-modifiees.py, outils/controle-livraison.sh, ajout à lancer-tests.sh.
* D1 v246 : socle CSS (section SKIN V2 en fin de style : tokens clair et sombre, police système, theme-color clair et sombre, barre d'onglets flottante, boutons, cartes opaques, feuilles et modales de verre, focus, mouvement et transparence réduits).
* D2 v247 : photos (assets/img), composant héros et panneau, cache d'images à part dans sw.js (jamais précachées), crédits.
* D3 v248 Accueil ; D4 v249 Cycles et ses pages ; D5 v250 Séance ; D6 v251 WOD (héros, tirage, onglets) ; D7 v252 WOD (liste du bas) ; D8 v253 Progrès, historique, fiche exercice ; D9 v254 Réglages et pages restantes ; D10 v255 finitions et retrait des polices.

## Garde-fous (conditions de fusion fixées par Ruben)

Suite complète verte sous caffeinate avec les exports et les fichiers WOD en arguments ; toutes les mutations détectées, témoins verts ; check.sh et undef.py propres ; anti-recopie 0 ; séance avant / après à 0 différence ; export du 03/12 identique à v245-stable ; 37 cycles gelés identiques ; aucune fonction de sauvegarde, restauration, export, DB_KEYS, migrateSchema, wipeAppDataAndReload, ni de lecture ou d'écriture des clés ovryk.* modifiée (outils/fonctions-modifiees.py) ; aucune ressource externe ; aucun fichier de la référence, chemin personnel ou nom d'export commité (outils/controle-livraison.sh) ; aucune écriture à l'ouverture d'un écran (E2) ; APP_VERSION égale à CACHE_VERSION ; aucune fonction existante supprimée ; règle 10.

## Écarts connus

* Teintes du mode clair un peu plus foncées que la référence pour tenir 4,5:1 (orange plein #c44600 au lieu de #dd5000, teinte #b84200 au lieu de #d64f00, bleu #0570a8, vert #1a7f37).
