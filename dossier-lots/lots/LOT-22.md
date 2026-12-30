# LOT 22. Module WOD, lot B : chrono à phases

**Retiré en v242 (LOT-24, 2026-12-30, décision de Ruben : le chrono se fait dans une autre application).** Ce document décrit un code qui n'existe plus dans l'app : data/wod-chrono.js, l'écran du chrono, le bouton Start, la reprise et ovryk.wodRun. Seules empreinte et capSecondes restent, déplacées dans data/wod-bibliotheque.js, corps inchangés (les résultats WOD les utilisent). Point de retour pour rétablir le chrono : tag v240-stable.

Statut (2026-12-29) : plan approuvé par Ruben, branche locale wod-b depuis main (v229), aucun push. Livraisons B-1 (v230, moteur et tests) et B-2 (v231, écrans) faites en local, auditées par Opus (SÛR POUR PUSH, aucun critique) ; correctif v232 fait en local ; aucun push avant le go de Ruben. Lot à risque (minuteur et clé temporaire). Le lot 21 (A2, Modifier) vient après celui-ci (décision de Ruben).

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

## B-2 (v231) : écrans

* Carte : bouton Start quand le moteur sait chronométrer le WOD, sinon « Chrono indisponible pour ce WOD. » Start refusé avec un message pendant un repos ou un EMOM de séance.
* Écran plein (au-dessus de la barre du bas, sous la fenêtre de confirmation) : titre, message de Start « Ne verrouille pas l’écran. Vérifie l’interrupteur de sonnerie. » pendant 5 s, étiquette de phase, grand temps (monte pour une phase ouverte, descend pour une phase fixe), ligne secondaire (time cap, temps total ou temps restant), compteur de rounds (for time : rounds faits ; AMRAP : Round +1 par série), mouvements de la phase ou de la suivante (« Ensuite », pendant la préparation et les repos), quantités de l'échelle résolues.
* Boutons : Round terminé ou Suite (phase ouverte), Round +1 (AMRAP), Annuler le dernier appui ou Reprendre (après Terminer), Pause et Continuer (for time seulement), Terminer, Quitter avec confirmation (Fermer sans confirmation une fois fini).
* Tick de 100 ms recalculé depuis Date.now ; bips WebAudio planifiés à l'heure exacte (AudioContext partagé du minuteur de repos, débloqué par Start), jamais playRestTimerAlert ni vibration ; bips de plus d'une seconde de retard jamais rejoués (retour au premier plan).
* Repère visuel : couleur d'alerte (--orange-fill) sur les 3 dernières secondes d'une phase fixe ou avant le cap, couleur d'accent (--accent) pendant la première seconde d'une nouvelle phase ; posées par-dessus le fond opaque de la page.
* Écran allumé : Wake Lock demandé au Start et à la reprise, redemandé au retour au premier plan, relâché à la fin, à Quitter et à Fermer ; message de repli s'il est absent, refusé ou relâché écran visible.
* ovryk.wodRun : hors DB_KEYS, écrite au Start et à chaque appui, jamais à l'ouverture de l'onglet ni pendant le tick ; reprise au démarrage et au retour au premier plan (lecture seule, sans bip passé, message « Chrono repris ») ; périmée, abîmée ou d'un autre WOD : ignorée sans écriture ; effacée par Quitter, Fermer et Réinitialiser l'app. Aucun résultat sauvegardé (lot C éventuel).
* Test : test_wod_chrono_ecran.py (horloge simulée, AudioContext, Wake Lock et vibrate espionnés ; bips de chaque type de WOD identiques au moteur, repère visuel, reprise, chrono périmé, refus pendant un repos, export, réinitialisation, 390 et 375 px).

## Correctif v232 (après l'audit Opus, décisions de Ruben du 2026-12-29)

* Règle 1 : un créneau de repos dans un EMOM devient un repos entre les rounds, jamais après le dernier, dans le chrono et dans l'estimation (bibliothèque : reposEntreRounds ; le repos du WOD, s'il existe, prime ; un EMOM d'un seul round n'a pas de repos).
* Règle 2 : every X « fenêtres » : les créneaux de repos qui terminent le dernier round ne sont pas faits, chrono et estimation (bibliothèque : reposFinal).
* Effet sur le catalogue privé (comptes seulement) : 460 WODs valides, chacun a un plan, durée du chrono égale à l'estimation pour les 163 WODs à durée fixe ; 5 WODs changent de durée (2 EMOM, 3 fenêtres), dont 3 changent de tranche de durée dans les filtres.
* Son : bip planifié seulement si l'AudioContext est en état running (jamais de file d'attente qui partirait en rafale) ; réveil propre au chrono des états suspendu et interrompu (Start, appui sur l'écran du chrono, retour au premier plan) ; au Start, premier bip planifié seulement quand resume() est fini ; ensureRestTimerAudio du minuteur de repos inchangé, sauf le rejet de resume() désormais géré.
* Refus de Start (repos ou EMOM de séance) affiché sous le bouton Start de la carte, qui défile jusqu'à lui.
* Écriture de ovryk.wodRun refusée : « Le chrono ne pourra pas reprendre après un rechargement. » sur l'écran du chrono, qui continue en mémoire.
* Promesses rejetées de release() (Wake Lock) et resume() (AudioContext) ignorées.
* Tests : cas fictifs par règle et 4 mutations de plus (moteur et bibliothèque, témoin vert) dans test_wod_chrono_moteur.js et test_wod_chrono_mutations.py ; test_wod_chrono_ecran.py : son suspendu puis interrompu puis repris (premier bip gardé, aucune rafale), refus pendant un EMOM de séance, message sous le bouton, avertissement de stockage.

## v235 : bips du chrono WOD retirés (décision de Ruben, 2026-12-29)

Décision : le chrono WOD n'émet plus aucun son ; Ruben utilise une autre application pour le son. Exception explicite à la règle de ne supprimer aucune fonction existante, accordée pour ce retrait. Branche locale wod-sans-bip.

Retiré :
* index.html (bloc du chrono WOD) : fonctions wodBip (émission d'un bip WebAudio), reveillerAudioWod (création et reprise de l'AudioContext pour le chrono) et planifierBipsWod (planification des bips à chaque tick) ; constantes WOD_BIP_AVANCE_MS et WOD_BIP_RETARD_MS ; champs bipJusqua, bipsPlanifies et audioPret de l'état du chrono ; écouteur pointerdown de l'écran du chrono (réveil du son) ; appel à ensureRestTimerAudio au premier appui après une reprise ; réveil du son au retour au premier plan ; textes « Vérifie l'interrupteur de sonnerie. » (au Start, « Ne verrouille pas l'écran. » est gardé) et « Touche l'écran pour réactiver les bips. » (à la reprise, « Chrono repris. » est gardé).
* data/wod-chrono.js : bipsEntre (et son export) et reel (conversion d'un temps actif en instant réel, utilisée seulement par bipsEntre).
* Tests : test_wod_chrono_moteur.js, les 12 contrôles de la section « bips » et l'ancien « nouvelle phase pendant 1 s » ; test_wod_chrono_mutations.py, la mutation « bip manquant » ; test_wod_chrono_ecran.py, les comparaisons « bips identiques au moteur » (8 formats), « rechargement : aucun bip passé rejoué », « après un appui : bips des 3 dernières secondes joués », « retour au premier plan : aucune rafale de bips » et le bloc son (7 contrôles : son suspendu au Start, premier bip gardé, son interrompu puis repris, rafales).

Gardé et renforcé : temps, phases, rounds, Wake Lock, reprise ; repère visuel, seul signal : 3 dernières secondes avec fond teinté, cadre épais couleur d'action, chiffres qui battent chaque seconde (immobiles si le système demande moins d'animations) et libellé de phase agrandi ; nouvelle phase : écran plein couleur d'action pendant 2 s au lieu d'1 (indicateurs du moteur) ; variables de :root seulement.

Inchangés : ensureRestTimerAudio, playRestTimerAlert, minuteur de repos et EMOM de séance (son et vibration) ; le chrono WOD ne crée, ne reprend ni n'utilise aucun AudioContext et n'appelle jamais navigator.vibrate. Une ancienne clé ovryk.wodRun reste lisible (format inchangé).

Tests ajoutés : moteur, plus de bipsEntre ni de mot lié au son dans le moteur, bornes du repère (3 dernières secondes dès 2,9 s, nouvelle phase jusqu'à 2 s, chaque minute d'EMOM, début du repos après Round terminé, éteint en pause et après Terminer) ; mutations du repère (3 dernières secondes raccourcies, nouvelle phase raccourcie, repère allumé en pause) ; écran, aucun AudioContext créé ni repris, aucun oscillateur, aucune vibration dans chaque format, au Start, aux appuis, à la reprise, au retour au premier plan, et avec l'AudioContext créé par un vrai repos de séance laissé suspendu ; cadre et chiffres qui battent ; repère des 3 dernières secondes sans débordement à 390 et 375 px.

## v233 : « Bips en silencieux » (plan approuvé par Ruben le 2026-12-29 ; audité par Opus, SÛR POUR PUSH ; fusionné et poussé le 2026-12-29, commit de fusion 98b4b56, tag v233-stable) : ABANDONNÉ, retiré en v234

**Abandon (2026-12-29, décision de Ruben), à ne pas retenter.** Sur iPhone, v233 rendait bien les bips audibles en silencieux, mais coupait Spotify, qui ne repartait pas. Étude des sources (documentation Apple AVAudioSession, spécification W3C Audio Session, MDN, code source de WebKit) : WebKit (code source) : le type 'playback' donne la catégorie iOS Playback sans option de mélange ni d'atténuation, elle interrompt Spotify, et WebKit désactive la session sans prévenir les autres apps (setActive:NO sans NotifyOthersOnDeactivation), donc la musique ne repart jamais seule ; les types 'transient', 'ambient' et 'auto' donnent Ambient, coupé par l'interrupteur de sonnerie ('transient-solo' donne SoloAmbient, coupé et qui interrompt) ; un élément audio audible force Playback ; la synthèse vocale est coupée aussi par l'interrupteur (constat de Ruben). Aucune combinaison web (session active seulement pendant chaque bip, types transient ou transient-solo, élément audio silencieux, état de l'AudioContext, synthèse vocale) ne donne des bips audibles en silencieux avec une musique qui reprend seule. Seule voie connue : une app native (playback avec duckOthers, désactivation avec notifyOthersOnDeactivation), jugée disproportionnée. Retrait : git revert de la fusion (commit 5454e26) puis v234 (commit 57e9932, tag v234-stable), fichiers servis identiques à v232-stable à part le numéro de version ; une ancienne clé ovryk.wodRun avec son = 1 reste lisible (champ inconnu ignoré). Bips conservés : ceux de v232. Usage recommandé : interrupteur sur sonnerie pendant le WOD, et mode Concentration pour le silence.

Texte d'origine de la livraison, gardé pour mémoire :

Problème : sur iPhone, les bips WebAudio sont coupés quand l'interrupteur de sonnerie est sur silencieux (un AudioContext seul donne la catégorie « ambient », coupée par l'interrupteur, documentation Apple AVAudioSession).

* Interrupteur « Bips en silencieux » (« Coupe ta musique ») sur l'écran du chrono, visible pendant la préparation seulement, éteint par défaut. Choix en mémoire seulement : faux à chaque lancement de l'app, gardé d'un chrono à l'autre dans la même session de l'app, jamais dans le stockage permanent ni dans les sauvegardes. Le chrono en cours le note dans son journal temporaire ovryk.wodRun (champ facultatif son = 1, hors DB_KEYS) pour le reposer après un rechargement.
* Éteint : comportement strictement identique à v232 (aucune écriture de navigator.audioSession.type, aucun élément audio, aucune URL blob).
* Allumé, niveau 1 (navigator.audioSession existe, Safari 16.4 et suivants d'après MDN) : type = 'playback' posé une fois par activation, seulement quand la reprise de l'AudioContext est finie ; reposé au retour au premier plan.
* Allumé, niveau 2 (API absente) : élément audio silencieux en boucle (WAV PCM 8 bits, mono, 8 kHz, 0,5 s, généré en JavaScript, URL blob), loop, playsInline, non muet, play dans le geste ; relancé au premier appui s'il a été mis en pause (appel, Siri) ; refus de play ignoré.
* Sorties : Terminer, Quitter, Fermer, cap, fin du WOD et interrupteur éteint remettent le type à 'auto' et arrêtent l'élément (pause, source retirée, URL révoquée) ; Reprendre repose le contournement ; rechargement avec reprise : reposé au premier appui sur l'écran du chrono.
* Arrière-plan (noté à l'audit, sans objet depuis le retrait en v234) : le passage en arrière-plan n'est pas une sortie. Le type reste 'playback' et l'élément de repli continue sa boucle ; le type est reposé au retour au premier plan. La musique reste donc coupée tant que le chrono n'est pas quitté (PLAN.md, « v233 : mineurs de l'audit Opus », point 1).
* Inchangés : ensureRestTimerAudio, minuteur de repos, EMOM de séance ; aucune vibration ; aucune écriture au démarrage de l'app.
* Sources vérifiées : MDN (Audio Session API et compatibilité : type depuis Safari 16.4, state et statechange non pris en charge sur Safari iOS), Apple AVAudioSession (playback continue avec l'interrupteur sur silencieux et n'est pas mélangeable par défaut ; ambient est coupé), code source de WebKit (branche main : type 'playback' donne AVAudioSessionCategoryPlayback ; un élément audio non muet de volume non nul compte comme audible). Rien d'officiel ne confirme l'effet sur un iPhone réel : à valider par Ruben.
* Tests : test_wod_chrono_son.py (API simulée présente et absente, éteint, allumé, ordre contexte puis type, toutes les sorties, rechargement, repli, 15 lancements, interruption, refus de play) et test_wod_chrono_son_mutations.py (5 mutations sur une copie du site, témoin vert).
