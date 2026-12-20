# Étude des tailles de police (lot « mise en page », étape 2)

Étude seulement : aucune échelle n'est appliquée. Mesures faites sur la version v222, à 390 et 375 px, par `getComputedStyle` des éléments texte visibles (les tailles sont identiques aux deux largeurs). Données : export du 03/12.

## 1. Tailles réellement utilisées, par page (px, nombre d'éléments, rôle dominant)

| Page | Tailles relevées |
|---|---|
| Accueil | 11 (5, étiquettes) · 12 (1) · 13 (2, pastilles) · 14 (5, sous-textes) · 15 (17, tableau de charges) · 17 (2, boutons, titre de liste) · 34 (titre) · 44 (charge du jour) |
| Cycles | 11 (7, étiquettes) · 13 (8, détails) · 14 (4, onglets) · 15 (13, titres de semaine) · 17 (1) · 18 (7, charges) · 34 (titre) |
| Progrès | 11 (34, méta de ligne) · 12 (1) · 13 (21) · 13,3 (2, tag de cycle) · 14 (20, noms de ligne) · 15 (4, séances récentes) · 17 (3) · 18 (4) · 24 (15, valeurs 1RM) · 34 |
| Fiche mouvement | 10 (3, tags) · 11 (7) · 12 (7, titres de graphique) · 13 (9, dates) · 34 (2) · 36 (valeur du héros) |
| Réglages | 11 (13, étiquettes) · 12 (6, notes) · 13 (2) · 14 (9, valeurs) · 15 (12, libellés) · 16 (2, champs) · 34 |
| Séance (vide) | 11 · 13 · 34 |
| Séance (en cours) | 11 (8) · 13 (3) · 15 (8, kg de série) · 16 (8, indices, minuteur) · 18 (3, boutons du haut) · 20 (8, nom de série, nom de séance, compteur) · 22 (1) · 37 (nom du mouvement, clamp) · 38 (anneau de repos) |
| Sélecteur d'exercice | 11 (24) · 12 (2, filtres) · 13 · 14 (19, noms) · 16 (4, champ de recherche) · 18 · 20 |
| Fin de cycle | 10 (4) · 11 (15) · 12 (87, barres d'empilement) · 13 (17) · 14 (12) · 15 (13) · 16 · 17 · 18 (7) · 34 |

Dans le CSS : 456 déclarations `font-size`, 24 valeurs différentes (10, 11, 12, 13, 14, 15, 16, 17, 18, 20, 22, 24, 26, 28, 30, 32, 34, 36, 38, 44, 48, 62 et deux `clamp`). Les plus fréquentes : 12 px (84), 13 px (76), 11 px (72), 14 px (56), 10 px (34), 15 px (30), 16 px (26).

## 2. Incohérences (deux tailles proches pour le même rôle)

1. **Nom de ligne dans une liste** : 14 px (liste du sélecteur, liste de Progrès, mouvements de l'Accueil) contre 15 px (séances récentes de Progrès, libellés des Réglages, tableau de charges).
2. **Note ou sous-texte** : 12 px (notes des Réglages, délai du test à l'Accueil) contre 13 px (détails de cycle, noms des cartes de 1RM, dates de l'historique) ; 13,3 px sur le tag de cycle (valeur par défaut d'un bouton non surchargée).
3. **Étiquette en petites capitales** : 10 px (tags de la fiche, tags des cycles) contre 11 px (partout ailleurs).
4. **Valeur chiffrée** : 16 px (indices de la séance), 17 px (champ de série), 18 px (kg des séances récentes, charges de cycle), 20 px (nom de série en séance).
5. **Titres de section** : h2 à 17 px sur l'Accueil et Progrès, 16 px (nom de cycle) et 18 px ailleurs.
6. **Titres de page** : 34 px partout, sauf l'historique (32 px, 24 px en détail) et la valeur du héros de la fiche (36 px, plus grande que le titre de la page).
7. **Séance** : le nom de la séance et le nom d'une série ont la même taille (20 px) alors que leurs rôles diffèrent ; à 375 px, « SÉANCE LIBRE » passe sur deux lignes.
8. **Pas de variables** : aucune variable de taille dans `:root` ; chaque règle écrit sa valeur.

## 3. Échelle proposée : 6 niveaux en variables CSS

À mettre dans `:root` :

```
--fs-xs: 11px;   /* étiquettes en capitales, méta, tags */
--fs-sm: 13px;   /* notes, sous-textes, dates, détails */
--fs-md: 15px;   /* corps, noms de ligne, libellés */
--fs-lg: 18px;   /* valeurs (kg, 1RM de ligne), boutons du haut, titres de section */
--fs-xl: 24px;   /* valeurs de carte, titre de détail */
--fs-2xl: 34px;  /* titres de page, valeur du héros */
--fs-input: 16px; /* champs de saisie, jamais en dessous (évite le zoom d'iOS) */
```

Les très grandes valeurs d'affichage (charge du jour 44 px, anneau de repos 38 px, nom du mouvement en séance en `clamp`) restent hors échelle : ce sont des chiffres de démonstration, pas du texte courant.

Correspondance proposée : 10 et 11 → xs ; 12, 13 et 13,3 → sm ; 14, 15 et 16 (hors champs) → md ; 17, 18 et 20 → lg ; 22 et 24 → xl ; 32, 34 et 36 → 2xl.

Écarts visibles à attendre : 14 → 15 (+1) pour les noms de liste, 12 → 13 (+1) pour les notes, 10 → 11, 16 (indices de séance) → 15, 20 → 18 (nom de série, nom de séance) : c'est ce dernier qui règle le retour à la ligne de « SÉANCE LIBRE » à 375 px. Les lignes les plus chargées (sélecteur, fin de cycle, tableau de séries) sont à revérifier une par une à 375 px à l'étape 3.

## 4. Autres contrôles demandés

* **Champs de saisie** : les 16 champs de texte et de recherche présents au chargement sont à 16 px ; aucun `input`, `textarea` ni `select` n'a de règle CSS en dessous de 16 px. Exceptions sans effet : le champ d'import de fichier (13,3 px, caché, ne déclenche pas de zoom). Les 21 champs créés par le script n'ont pas été tous vérifiés individuellement : le champ de série vaut 17 px. À contrôler à l'étape 3.
* **Couleurs** : hors des blocs `:root`, il reste 13 couleurs hexadécimales et 27 `rgb()` ou `rgba()` en dur dans le CSS (ex. `#FF5A26`, `#8EBBFF`, `#FFFFFF`). Ils sont à convertir en variables à l'étape 3, page par page. Non fait ici.
* **Largeur** : aucun débordement horizontal à 390 et 375 px sur les 9 écrans mesurés (`scrollWidth` égal à la largeur de l'écran, aucun élément hors cadre hors des défilements horizontaux voulus). Largeurs fixes à surveiller à 375 px : 132 px, 112 px et 108 px (champs de séries).
