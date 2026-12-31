# Test de fonctionnement

## Installation, une seule fois

    pip install playwright
    playwright install chromium

## Lancer le test

Depuis la racine du projet (le dossier dossier-lots est posé à côté de index.html) :

    python dossier-lots/tests/smoke.py index.html

Le test ouvre l'application à la taille d'un téléphone, charge des cycles d'exemple (un cycle en semaine 3 sur 8, un en test, un ancien cycle A), ouvre chaque onglet, démarre une séance vide et signale toute erreur. Les captures sont écrites dans tests/captures : regarde les à chaque lot.

## Ce que le test ne vérifie pas

Il ne remplace pas les critères d'acceptation des lots. Il sert à détecter une régression générale. Après chaque lot, passe aussi les critères du lot à la main, avec ton export réel.

## Jeu de données

donnees-exemple.json contient des cycles d'exemple. Si tu changes les identifiants d'exercices, adapte le fichier.

## Suite de la restauration locale (test_restore_*)

Données fabriquées dans les tests uniquement : jamais d'export réel ni de fichier de backups/. Aucun appel réseau (les polices de l'app sont coupées). Aucune dépendance à git. Les outils communs sont dans restore_commun.py.

Servir le site depuis la racine du projet, puis lancer chaque fichier avec un dossier de travail hors du dépôt :

    python3 -m http.server 8765 --bind 127.0.0.1
    python3 dossier-lots/tests/test_restore_refus.py /tmp/ovryk-tests/refus

Un autre site peut être visé avec la variable OVRYK_URL (c'est ce que fait mutations_restore.py). Chaque fichier commence par un contrôle de l'empreinte : celle des tests doit être égale à celle d'un export produit par l'app sur des données fabriquées, sinon la suite s'arrête.

* test_restore_refus.py : les 17 variantes refusées à l'import (getBackupCrashError), les refus de format, les fichiers acceptés. Les lignes CONSTAT (variante injectée directement : plantage au démarrage ou non) ne comptent pas dans le résultat.
* test_restore_ecriture.py : écriture partielle (stockage plein simulé : retour arrière réussi, en échec, ou sur une clé jamais modifiée), IndexedDB muette (abandon à 10 s, horloge simulée, réponse tardive supprimée), copie relue différente, copie impossible.
* test_restore_annulation.py : bandeau de restauration interrompue (retour complet, copie introuvable, Ignorer), libellés Annuler et Rétablir sur un parcours réel, échec d'une annulation, séance en cours, séances perdues comptées par identifiant, 5 copies au plus, abandons, Réglages sans écriture.
* test_restore_reinit.py : Réinitialiser l'app (base de copies, données, marque et copies quotidiennes supprimées, préfixe exact, clés leurres intactes) et base bloquée par un second onglet (suspension à 5 s sur horloge figée, Annuler ou Réinitialiser quand même).
* test_restore_export.py : export et partage refusés pour chacune des 6 clés illisibles, ligne Partager selon le navigateur, partage réussi (fichier valide, lastExportAt noté seulement après le succès, aller-retour par réimport), partage annulé ou en erreur, protection du stockage (partage et navigator.storage simulés).
* test_restore_gardes.py : lecture tolérante d'un exercice de séance sans liste de séries (volume sain inchangé, Accueil sans erreur, 6 clés ovryk.* identiques octet pour octet).
* test_restore_cloud.py : restauration depuis la sauvegarde en ligne, Supabase simulé par des routes Playwright (52 selon LOT-16). Attention : il se termine avec le code de sortie 0 même en cas d'échec (pas de sys.exit). Lire le total « N/52 » en dernière ligne, ne pas se fier au code de sortie.
* Avant de modifier la restauration locale : relancer les 7 fichiers test_restore_*.py (le total de test_restore_cloud.py doit être 52/52), puis mutations_restore.py (environ 12 minutes, dossier de travail hors du dépôt) qui doit afficher 14/14 mutations détectées.

## Module WOD : retrait du chrono (LOT-24, v241 et v242)

* test_wod_empreinte.js (Node, check.sh : EMPREINTE_OK) : empreinte et cap des résultats WOD identiques à v240-stable (valeurs figées, comparaison directe par git show ; --catalogue <fichier> en argument : catalogue privé, comptes seulement).
* test_wod_sans_chrono.py (S1 à S9) : plus rien du chrono, onglet WOD identique à v240-stable servi à part sur un port libre, résultats par format, ovryk.wodRun effacée seulement par la réinitialisation, stockage plein et minuteur de réessai (point M2).
* mutations_wod_sans_chrono.py : 3 témoins, 1 contrôle de robustesse et 13 mutations sur des copies temporaires (environ 8 minutes). Dernière ligne « 17 / 17 ».
* Les tests du chrono (test_wod_chrono_moteur.js, test_wod_chrono_mutations.py, test_wod_chrono_ecran.py) sont retirés avec lui en v242.

## Module WOD : mutations (retouches-3, v240)

* mutations_wod_validation.py : applique 7 mutations à une copie temporaire de data/wod-bibliotheque.js (règles retirées, et règles rendues trop strictes : charges entières, minutes multiples des stations, autant de stations que de minutes) et lance test_wod_validation.py sur cette copie (variable OVRYK_WOD_BIB). Témoin sans mutation vert ; attendu « 8 / 8 ».
* mutations_wod_interface.py : 7 mutations d'une copie de index.html (avec data/, port libre) pour le bouton « Supprimer le catalogue illisible » (test_wod_onglet.py) et l'alerte de stockage plein des résultats après un réessai réussi (U9 de test_wod_resultats.py). Témoins verts ; attendu « 9 / 9 », environ 6 minutes. Les deux scripts tournent dans lancer-tests.sh.

## LOT-25, L-1 : contrôles ajoutés

* test_recopie_1rm.py <index.html> (copie de test avec accès aux fonctions internes, serveur inutile) : recopie du 1RM validé quand une écriture échoue (W1 à W4).
* test_wod_sans_chrono.py S10 : une autre clé que les résultats (filtres WOD) refusée par un stockage plein, le minuteur de réessai démarre.
* test_wod_empreinte.js : 6 estimations v232 en valeur absolue ; message clair si le tag v240-stable manque (git fetch --tags).
* test_wod_construction.py : une quantité non entière fait écarter ce seul WOD. OVRYK_WOD_OUTIL=<copie de l'outil> pour les mutations.
* test_wod_onglet.py : suppression du catalogue illisible avec filtres WOD et séance en cours présents.
* test_cycles_seance.py : ECHEC au lieu d'un plantage si la fenêtre du choix du test s'ouvre ; OVRYK_URL réglable.
* mutations_lot25_l1.py : 6 témoins, tag absent, 1 robustesse, 8 mutations (environ 10 minutes). Dernière ligne « 16 / 16 ».

## LOT-25, L-2 (v243) : modifier un résultat

* test_wod_modifier.py <dossier de travail> (site servi sur OVRYK_URL ; OVRYK_HTML : index.html copié pour les contrôles U) : U1 à U4 (sig lu et gardé, valeurs hostiles, modifiés depuis, texte B3), M1 à M11 (liste, préremplissage par format, modification, rien de changé, saisies refusées, résultat disparu, stockage plein, 390 et 375 px, aucun sig écrit, export et ancienne sauvegarde, ligne « modifiés » à la restauration).
* mutations_lot25_l2.py : 3 témoins (test_wod_modifier, test_wod_resultats, test_restore_resultats) et 15 mutations de index.html. Dernière ligne « 18 / 18 ».
* test_wod_modifier.py, M9 depuis v244 (L-3) : un nouveau résultat porte sig, égal à la signature du WOD ; aucun sig ajouté aux anciens.

## LOT-25, L-3 (v244) : signature, regroupement, badge par groupe

* test_wod_signature.js [--bibliotheque <fichier>] [--catalogue <catalogue privé>] : S1 valeurs figées, S2 définition refaite à part, S3 ordre des clés, S4 identifiant, nom et catégorie sans effet (renumérotation), S5 changements de structure, S6 valeurs hostiles (jamais d'exception), S7 empreinte inchangée, S8 catalogue privé (comptes seulement). Dernières lignes « 0 échec(s) sur N contrôles » et SIGNATURE_OK.
* test_wod_groupes.py <dossier de travail> (OVRYK_URL, OVRYK_HTML ; OVRYK_WOD_CATALOGUE : catalogue privé facultatif, comptes seulement) : U1 plafond R1 (700 sans sig, 683 utiles avec sig), U2 groupe d'un résultat, U3 M1 (catalogue absent ou illisible : ancien sans sig et nouveau avec sig du même WOD dans un seul groupe, un seul badge comme en v243), U4 cache du catalogue relu après un réimport, G1 sig écrit seulement dans un nouveau résultat, G2 refus propre d'une note trop longue, G3 « Par WOD », G4 aucune écriture à l'ouverture de la liste ou d'un groupe, G5 modifier et supprimer dans un groupe, G6 réimport qui renumérote, G7 390 et 375 px, G8 mêmes badges qu'en v243-stable (git show), G9 sauvegarde en ligne avec sig, G10 ligne « modifiés » en mode annulation, G11 v242-stable efface sig et v243-stable le garde (git show), G12 deux modifications pendant un stockage plein (pastilles R3), G13 restauration d'un résultat trop long. Tags v242-stable et v243-stable requis.
* mutations_lot25_l3.py : 3 témoins (test_wod_groupes, test_wod_signature, test_wod_modifier) et 20 mutations de index.html et de data/wod-bibliotheque.js (dont M1 et le cache périmé). Dernière ligne « 23 / 23 ».
* mutations_wod_sans_chrono.py : deux ancres allongées ou mises à jour en v244 (la signature reprend la boucle FNV de l'empreinte ; une virgule après l'empreinte dans metaResultatWod), mêmes mutations. test_wod_sans_chrono.py, S2 : la bascule « Par date / Par WOD » (panneau « Mes résultats », caché) est retirée avant la comparaison avec v240.

## LOT-26 (v245) : lancement d'un WOD

* test_wod_lance.py <dossier de travail> (site servi sur OVRYK_URL ; tag v244-stable requis) : L1 valeurs hostiles sur ovryk.wodLance, L2 sans lancement (pas de bouton Enregistrer, rien n'est écrit à l'ouverture), L3 Lancer, L4 rechargement, L5 second lancement avec confirmation, L6 Annuler le lancement, L7 résultat enregistré, L8 stockage plein à l'enregistrement, L9 stockage plein au lancement, L10 réimport qui renumérote, L11 catalogue absent ou illisible, L12 même signature, L13 export, L14 sauvegarde en ligne, L15 restauration, L16 réinitialisation, L17 390 et 375 px, L18 identique à v244-stable, L19 bouton périmé.
* mutations_lot26.py : 2 témoins (test_wod_lance, test_wod_resultats) et 16 mutations de index.html. Dernière ligne « 18 / 18 ».
* restore_commun.py : lancer_wod(page, id) et ouvrir_resultat_wod(page, id), pour les tests qui enregistrent un résultat depuis une carte.
