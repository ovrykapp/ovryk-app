# LOT 26. Lancement d'un WOD avant l'enregistrement du résultat

Statut (2026-12-31) : demande de Ruben, sans plan (une seule livraison, v245), branche locale lot-26 depuis main (v244, b1c5cc1) ; livré : fusionné (b0d7790), poussé, tag v245-stable. Point de retour : tag v244-stable (la clé ovryk.wodLance y reste ignorée, sans effet ; elle n'est alors effacée que par la réinitialisation de v245 ou plus récent).

## Fonction

* Chaque carte WOD a un bouton « Lancer » (aucun chrono, aucun son, aucun écran de chrono). Une fois lancé, la carte affiche « Lancé », « Enregistrer mon résultat » et « Annuler le lancement ». Sans lancement, pas de bouton Enregistrer.
* Modifier, supprimer ou consulter « Mes résultats » n'exige aucun lancement. Le formulaire et les résultats déjà enregistrés ne changent pas.

## Décisions de Ruben (2026-12-31)

1. Clé temporaire ovryk.wodLance HORS DB_KEYS : jamais exportée, jamais envoyée en ligne, jamais restaurée ; effacée par wipeAppDataAndReload (une ligne removeItem et son commentaire, rien d'autre). Contenu { v: 1, sig, le } : la signature du WOD (signature(w)), jamais son identifiant (renuméroté à chaque import), et l'heure du lancement en millisecondes. Validée strictement à la lecture (exactement ces trois clés, v = 1, sig de 8 caractères hexadécimaux minuscules, le entier de 2020 à 2100, texte d'au plus 200 caractères) ; jamais d'exception ; jamais d'écriture à la lecture (une clé abîmée reste telle quelle et vaut « rien de lancé »).
2. Un seul WOD lancé à la fois : en lancer un autre demande « Remplacer le WOD lancé par celui-ci ? » (Remplacer / Annuler). La confirmation est demandée dès qu'un lancement valide existe, même si son WOD n'est plus dans le catalogue affiché.
3. Pas d'expiration.
4. Réimport du catalogue : la signature retrouve le WOD (même après renumérotation). Catalogue absent, illisible ou WOD disparu : aucune carte « Lancé », clé intacte, aucune erreur. Deux WODs de même signature : les deux apparaissent lancés.
5. À l'enregistrement d'un résultat, le lancement n'est effacé que si l'écriture du résultat a réussi (stockage plein : il reste, le résultat reste enregistrable depuis la carte).
6. Écrire la clé échoue (stockage plein) : message « Stockage plein : le WOD n'est pas lancé, rien n'a été enregistré sur ce téléphone… », la carte relit la clé et n'affiche pas « Lancé » à tort. Rien n'est mis en attente ni réessayé (la clé ne passe pas par writeJSON ni pendingWrites).

## Code (index.html)

* Nouvelles fonctions : lireLancementWod, ecrireLancementWod, wodEstLance, wodCatalogueParId, effacerMessageLancementWod, lancerWod, annulerLancementWod, remplirActionsCarteWod, majLancementCartesWod.
* Modifiées : construireCarteWod (zone d'actions au lieu du seul bouton Enregistrer), enregistrerResultatWod (efface le lancement après une écriture réussie, met les cartes à jour), le gestionnaire de clic de #wod-cartes (Lancer, Annuler, Enregistrer seulement pour le WOD lancé ; un bouton périmé redessine la carte), wipeAppDataAndReload (une ligne et son commentaire). Styles : .wod-carte-actions, .wod-lance-etat, .wod-lancer-btn (orange, action principale), boutons d'au moins 44 px.
* Non touchés : DB_KEYS, migrateSchema, export, sauvegarde en ligne, restauration, ovryk.wodCatalog, ovryk.wodSettings, formulaire, modification, suppression, regroupement et badges.
* Les actions d'une carte sont redessinées en place (majLancementCartesWod) : le lot tiré n'est pas refait et le carrousel ne revient pas à la première carte.

## Tests

* test_wod_lance.py (L1 à L19, voir sa docstring) et mutations_lot26.py (2 témoins, 16 mutations, dont la ligne de wipeAppDataAndReload retirée).
* Tests existants adaptés au lancement préalable (assistant R.lancer_wod / R.ouvrir_resultat_wod de restore_commun.py) : test_wod_resultats.py (U1 : « Lancer » sur chaque carte, seul « Lancer » écrit sa clé ; U2 : écritures exactes lancement, résultat, lancement effacé ; U11 ; U12 : la carte n'a que « Lancer »), test_wod_groupes.py, test_wod_modifier.py (M9), test_wod_sans_chrono.py (S1 : « Lancer » ; S2 retire la zone d'actions, nouvelle, avant de comparer l'onglet à v240 ; S4, S5 lancé avant l'espion, S9). Une ancre de mutations_wod_sans_chrono.py mise à jour (zone d'actions).
* Export de référence comparé à v244-stable (REF_HTML), badges et regroupement comparés à v244-stable (L18).
