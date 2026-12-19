# Étude de faisabilité : notification de fin de repos, iPhone verrouillé

Étude seule. Aucun fichier de l'app n'est modifié, aucun compte n'est créé, aucune clé n'est touchée. Branche `etude-push`, état du code : `main` en v207.

Légende des niveaux : petit, moyen, gros. Quand une information n'a pas pu être vérifiée dans une source officielle, c'est écrit « à vérifier ».

## 1. Inventaire de l'existant

### 1.1 Comment la notification actuelle est envoyée

- Mécanisme : `ServiceWorkerRegistration.showNotification`, appelé depuis la page (pas depuis `sw.js`). Fonction `sendRestTimerNotification` dans `index.html` (vers la ligne 17505) : titre « Repos terminé », corps « C'est reparti » plus le nom de l'exercice, `tag: 'ovryk-rest-timer'`, icône 192, vibration.
- Elle ne part que si `document.visibilityState` n'est pas `visible`, que l'interrupteur « Repos terminé » est actif (`getNotificationPrefs().repos`) et que la permission vaut `granted`.
- Elle est déclenchée par `finishRestTimer`, lui même appelé par le `setInterval` de 250 ms du minuteur (`tickRestTimer`). Le minuteur compte à partir de `restTimerEndAt = Date.now() + secondes * 1000` (c'est la « finLe » de la demande).
- Conséquence : tout repose sur du JavaScript qui tourne. Écran verrouillé, iOS suspend la page en quelques secondes, le `setInterval` s'arrête et rien n'est envoyé. La notification déjà vue sur l'iPhone correspond à la courte fenêtre où la page est cachée mais pas encore suspendue. Au retour au premier plan, `visibilitychange` relance un tick, qui rattrape la fin du repos (son et vibration), sans notification.
- Le son (Web Audio) et la vibration ne servent que page visible.

### 1.2 Où la permission est demandée

- Dans `startRestTimer`, au premier repos, si la permission vaut `default` (`Notification.requestPermission()`, dans le geste du tap sur la coche de série, ce qu'iOS exige).
- Dans Réglages, au passage de l'interrupteur « Repos terminé » à actif (`renderProfileNotificationsCard`). Si la permission est `denied`, une phrase renvoie vers Réglages iOS.
- Il n'existe aucun abonnement push : `pushManager.subscribe` n'est appelé nulle part.

### 1.3 Hébergement

- GitHub Pages, branche `main`, racine : `https://ovrykapp.github.io/ovryk-app/` (HTTPS imposé). Vérifié avec `gh api repos/ovrykapp/ovryk-app/pages`.
- Pages envoie `Cache-Control: max-age=600` (déjà géré dans `sw.js`, installation avec `cache: 'reload'`).
- Un projet Supabase existe déjà (sauvegarde en ligne, lot 16). Il ne sert que pour les sauvegardes.

### 1.4 État de `sw.js` et du manifest

- `sw.js` : cache d'abord pour la coquille (`PRECACHE_URLS`), version de cache `v207`, `skipWaiting` et `clients.claim`. Un seul gestionnaire d'événement lié aux notifications : `notificationclick` (met la fenêtre au premier plan). Aucun gestionnaire `push`, aucun `pushsubscriptionchange`. Le gestionnaire `fetch` laisse passer sans cache les appels `*.supabase.co` et tout ce qui n'est pas GET, donc un appel POST vers un autre domaine ne serait pas intercepté.
- `manifest.json` : `display: standalone`, `start_url ./index.html`, `scope ./`, icônes 192 et 512 (dont une maskable), langue `fr`. C'est la condition d'iOS pour le push des applications de l'écran d'accueil.
- `index.html` : balises `apple-mobile-web-app-capable`, titre, `apple-touch-icon` présentes.
- L'enregistrement du service worker se fait au chargement (`navigator.serviceWorker.register('sw.js')`).

## 2. Ce qu'impose iOS (vérifié, avec sources)

- Le Web Push existe sur iPhone depuis iOS 16.4, pour une application ajoutée à l'écran d'accueil. La demande de permission doit venir d'un geste direct de l'utilisateur ([WebKit, Web Push for Web Apps on iOS and iPadOS](https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/)).
- Les données d'une application d'écran d'accueil sont séparées de celles de Safari ; l'abonnement lui appartient. Si l'utilisateur refuse, iOS ne repropose pas la fenêtre ([OneSignal, Web push for iOS](https://documentation.onesignal.com/docs/web-push-for-ios)).
- Ta permission est déjà accordée et l'app est installée : les deux prérequis les plus pénibles sont remplis.
- Les notifications silencieuses n'existent pas sur iOS : chaque push reçu doit afficher une notification, sinon Safari finit par révoquer l'abonnement. À vérifier dans la doc WebKit avant de coder le lot 2, mais la conception ci dessous le respecte de toute façon (on affiche toujours).
- Les modes Concentration, le mode économie d'énergie et les réglages iOS peuvent retarder ou masquer une notification : aucune garantie à la seconde. La précision réelle de livraison sur ton iPhone n'est pas mesurable sans essai (c'est le point d'arrêt du lot 2).

## 3. Les options

| Option | Effort | Coût | Risque pour tes données | Fiabilité iPhone verrouillé | Hors ligne |
|---|---|---|---|---|---|
| a) Web Push + Cloudflare Worker et Durable Object | moyen (4 lots) | 0 euro (offre gratuite, à vérifier à la création du compte) | nul si l'abonnement vit dans une clé à part | bonne : alarme exacte côté serveur, livraison par Apple, quelques secondes de retard possibles | inchangé, repli sur la notification locale |
| b1) Web Push + Supabase (Edge Function et `pg_cron`) | moyen à gros | 0 euro, pas de nouveau compte | faible mais couplé au projet des sauvegardes | moyenne : interrogation toutes les N secondes, projet gratuit mis en pause après inactivité | inchangé |
| b2) ntfy.sh (application ntfy sur l'iPhone, message programmé) | petit (1 lot) | 0 euro | nul | bonne en principe, annulation à vérifier | inchangé, mais une deuxième application |
| b3) Astuces sans serveur | petit | 0 euro | nul | voir 3.4 : aucune fiable pour « verrouillé » | inchangé |

### 3.1 Option a : Web Push avec un Cloudflare Worker gratuit

- Le Worker n'est que le réveil : il garde l'abonnement et l'heure de fin, puis envoie le push à l'heure dite.
- Un Durable Object par appareil porte une seule alarme (`setAlarm`). Une alarme est précise à la seconde près côté serveur, remplaçable (ajustement du repos de plus ou moins 15 s) et annulable (`deleteAlarm`). Les Durable Objects à stockage SQLite, alarmes comprises, sont disponibles sur l'offre gratuite ([Cloudflare, notes de version Durable Objects](https://developers.cloudflare.com/durable-objects/release-notes/)). Les plafonds quotidiens de l'offre gratuite sont à relire au moment de créer le compte : l'usage prévu (quelques appels par repos) est très en dessous de toute limite raisonnable.
- Le chiffrement du message (RFC 8291) et la signature VAPID doivent tourner avec WebCrypto dans le Worker : des bibliothèques existent et annoncent la compatibilité avec Cloudflare Workers, par exemple [web-push-neo](https://github.com/ryoppippi/web-push-neo) et [@block65/webcrypto-web-push](https://www.npmjs.com/package/@block65/webcrypto-web-push). Le choix de la bibliothèque est à arrêter au lot 1 (sans dépendance lourde, auditable).
- Point d'attention : le service de push d'Apple exige une revendication `sub` (contact) dans le jeton VAPID. À vérifier dans la RFC 8292 et la doc Apple. Je recommande d'y mettre l'adresse de l'app (`https://ovrykapp.github.io/ovryk-app/`) plutôt qu'une adresse e-mail personnelle.
- Faiblesses : un compte et un déploiement à maintenir hors de GitHub ; le Worker est un point de panne de plus (mais optionnel, voir 4.5) ; le délai de livraison dépend d'Apple.

### 3.2 Option b1 : Supabase

- Avantage : le compte existe déjà. Une fonction Edge enverrait le push, planifiée par `pg_cron` et `pg_net`.
- Inconvénients : pas d'alarme au moment exact (il faut sonder toutes les quelques secondes, donc des secondes de retard et une charge inutile) ; le projet gratuit se met en pause après une période d'inactivité (l'app l'indique déjà dans ses messages de sauvegarde), ce qui couperait les notifications sans prévenir ; mêle un service de confort au projet qui porte les sauvegardes, avec des politiques de sécurité à ne pas casser. Non recommandé.

### 3.3 Option b2 : ntfy.sh

- Principe : l'app envoie une requête `POST` vers `https://ntfy.sh/<sujet secret>` avec un en-tête de délai ; le serveur ntfy garde le message et le livre à l'heure, vers l'application ntfy de l'iPhone. Aucune ligne de serveur à écrire ni de compte à créer. Le délai programmé (minimum 10 secondes, maximum 3 jours par défaut) et l'annulation d'un message programmé par `DELETE` sont décrits par des sources secondaires ([ntfy, publication](https://docs.ntfy.sh/publish)) : à vérifier dans la doc officielle avant de s'y fier.
- Inconvénients : il faut installer une deuxième application sur l'iPhone ; la notification vient de « ntfy », pas d'Ovryk ; le sujet secret fait office de mot de passe (n'importe qui qui le connaît peut t'envoyer des alertes) ; un tiers voit le sujet et l'heure ; deux sources de notification à dédoublonner. Bonne solution de dépannage, moins propre que a.

### 3.4 Option b3 : astuces sans serveur, sont elles fiables ?

- API de notifications programmées du navigateur (`showTrigger`) : expérience abandonnée, absente de WebKit. Inutilisable sur iPhone.
- Boucle audio silencieuse pour garder la page vivante : hack non documenté par Apple, qui consomme de la batterie et que iOS peut interrompre à tout moment. Non fiable, à écarter.
- Verrouillage d'écran empêché par `navigator.wakeLock` : empêche le verrouillage automatique pendant la séance, donc le problème « verrouillé » ne se pose plus tant que l'écran reste allumé. Sans serveur, quasi sans risque, mais coûte de la batterie et ne couvre pas le cas où tu verrouilles toi même ; son comportement dans une application d'écran d'accueil iOS est à tester sur ton iPhone. Utile en complément, pas en remplacement.
- Raccourcis iOS : lancer un minuteur du système depuis la PWA oblige à quitter l'app. Pas fluide.
- Conclusion : aucune astuce sans serveur ne remplace un vrai push pour l'écran verrouillé.

## 4. Option a en détail

### 4.1 Schéma

```
iPhone (PWA)                        Cloudflare                      Apple
-----------                        ----------                      -----
Réglages : activer
  pushManager.subscribe(clé publique VAPID)
  POST /subscribe  {abonnement}  ->  Worker -> Durable Object
                                     (crée appareil, renvoie un
                                      jeton d'appareil)
  jeton gardé dans la clé locale
  ovryk.push (hors des 6 clés de données)

Début de repos (startRestTimer)
  POST /schedule {jeton, finLe}  ->  setAlarm(finLe)
Ajustement du repos  (+/- 15 s)
  POST /schedule {jeton, finLe'} ->  setAlarm(finLe')   (remplace)
Repos arrêté, séance terminée,
page visible à la fin
  POST /cancel {jeton}           ->  deleteAlarm()

À finLe : alarme du Durable Object
                                     envoie le push chiffré     ->  web.push.apple.com
                                                                     |
sw.js : événement `push`  <---------------------------------------- APNs
  showNotification('Repos terminé', tag 'ovryk-rest-timer')
```

### 4.2 Ce que tu dois créer toi même (jamais dans le chat)

1. Un compte Cloudflare gratuit (e-mail, mot de passe, double authentification).
2. L'outil `wrangler` sur ton Mac et la connexion par `wrangler login` (ouvre le navigateur, rien à coller).
3. Une paire de clés VAPID, générée sur ton Mac avec un script que je fournirai (le script écrit la clé privée directement dans un coffre de secrets Cloudflare avec `wrangler secret put`, sans l'afficher). Seule la clé publique est copiée dans l'app : elle est publique par construction.
4. L'adresse du Worker (du type `ovryk-push.<ton-sous-domaine>.workers.dev`), qui sera écrite dans l'app.

Je n'ai besoin de voir aucun secret. Je n'écris pas de commande qui prenne une clé en argument visible.

### 4.3 Ce qui transite par le serveur

- L'abonnement push (adresse du service de push, deux clés de chiffrement), un jeton d'appareil aléatoire, l'heure de fin (un horodatage), et le message fixe envoyé à Apple. C'est tout.
- Ne transitent jamais : séances, exercices, 1RM, cycles, noms de mouvements, sauvegardes. Le texte de la notification est choisi par `sw.js`, pas par le serveur, donc il ne contient pas le nom de l'exercice (petite perte par rapport à la notification locale actuelle, qui l'affiche).
- Protection : un abonnement n'est utilisable que par le serveur qui détient la clé privée VAPID liée à la clé publique avec laquelle il a été créé. Le jeton d'appareil empêche un tiers de programmer des alertes sur ton abonnement. Le Worker n'accepte que les appels venant de `https://ovrykapp.github.io` (CORS) et que des adresses de service de push connues.

### 4.4 Risque pour tes données

- L'abonnement et le jeton vivent dans une seule clé `ovryk.push`, en dehors des six clés `DB_KEYS` : jamais exportée, jamais restaurée, jamais migrée (comme `ovryk.cloud.auth`). Aucun champ existant n'est touché, `migrateSchema` ne change pas.
- À prévoir : « Réinitialiser l'app » et « Se déconnecter » effacent aussi cette clé et révoquent l'abonnement.
- Seule vraie zone de risque : `sw.js` et le code du minuteur (séance en cours). Les lots 2 et suivants sont donc des lots à risque au sens de la règle 1 : un plan, ton accord, puis tous les lots enchaînés avec les points d'arrêt ci dessous.

### 4.5 Serveur ou réseau indisponible

- Chaque appel au Worker a un délai court (environ 3 s, `AbortController`), n'est jamais attendu par l'interface et ses erreurs sont ignorées. Le minuteur, le son, la vibration et la notification locale actuelle fonctionnent exactement comme aujourd'hui.
- Hors ligne : aucune planification, aucun message d'erreur bloquant ; au pire, pas de notification écran verrouillé pour ce repos (c'est la situation actuelle).
- Un état discret dans Réglages peut afficher « dernière planification : réussie ou échouée » pour que tu saches si le dispositif a marché, sans rien afficher en séance.

### 4.6 Éviter les doublons

- Même `tag` partout : la notification locale et la notification issue du push portent le tag `ovryk-rest-timer`. Sur iOS, une notification avec un tag déjà affiché remplace la précédente, au lieu de s'empiler.
- Page éveillée et visible à la fin du repos : l'app joue le son et la vibration comme aujourd'hui. On ne peut pas annuler l'alarme dès le début du repos, car l'écran pourrait se verrouiller ensuite. Règle retenue : l'alarme reste armée pendant tout le repos, et si la page est encore visible quelques secondes avant la fin (par exemple finLe moins 3 s), elle envoie `/cancel` pour éviter le push. Si l'annulation arrive trop tard, le push affiche quand même une notification : un seul bandeau, grâce au tag.
- Le gestionnaire `push` de `sw.js` affiche toujours une notification (exigence d'iOS) : il ne la supprime jamais.
- La notification locale actuelle reste en repli. Si une planification a réussi, la page peut sauter l'envoi local (les deux portent le même tag, donc le risque est faible dans tous les cas).

### 4.7 Révocation

- Réglages, interrupteur « Repos terminé, écran verrouillé » : à l'arrêt, `subscription.unsubscribe()`, `DELETE /device`, effacement de `ovryk.push`.
- Le Worker supprime lui même l'appareil sur réponse 404 ou 410 d'Apple (abonnement mort), et au bout d'une longue inactivité.
- Si iOS retire la permission, l'app le voit au prochain lancement (`Notification.permission`) et désactive l'option.
- Si l'abonnement change (`pushsubscriptionchange`) ou expire, l'app se réabonne à l'ouverture et met à jour le Worker.

## 5. Plan en lots, avec points d'arrêt

Lot 1, serveur seul, aucun fichier de l'app modifié. Effort moyen.
- Worker et Durable Object (`/subscribe`, `/schedule`, `/cancel`, `/device`), chiffrement et signature VAPID, nettoyage 404 et 410, CORS, jeton, limites.
- Tests automatiques du Worker en local (simulateur), sans compte.
- Point d'arrêt : revue du code et de la surface exposée. Tu crées le compte, les secrets et déploies (étapes en 4.2).

Lot 2, app minimale et test sur iPhone. Effort moyen, lot à risque (`sw.js`).
- `sw.js` : gestionnaire `push` et `pushsubscriptionchange`, version de cache incrémentée.
- Réglages : interrupteur et bouton « Tester dans 30 secondes » (aucun lien avec le minuteur ni les séances). Clé `ovryk.push`.
- Point d'arrêt décisif : test iPhone verrouillé. Critères d'arrêt définitifs : la notification n'arrive pas, ou arrive de façon trop irrégulière (plus de 10 secondes de retard au quotidien). Dans ce cas on arrête là, sans avoir touché au minuteur, et on bascule sur b2 (ntfy) ou sur le verrouillage d'écran empêché.

Lot 3, branchement au minuteur. Effort moyen, lot à risque (séance en cours).
- `startRestTimer`, ajustement, arrêt, fin de séance, page visible à finLe : planification, remplacement, annulation, anti doublon (4.6).
- Tests : minuteur existant inchangé (suite complète, dont `test_anneau_repos`), simulation d'un serveur lent, absent, en erreur.
- Point d'arrêt : une semaine d'usage réel en salle.

Lot 4, révocation et finitions. Effort petit.
- Désactivation, réinitialisation, déconnexion, gestion 404, 410, permission retirée, état discret dans Réglages, documentation du dispositif (fichier de procédure de panne).
- Point d'arrêt : fusion.

Chaque lot : branche dédiée, version +1, suite complète des tests, PR, pas de fusion avant ton export, comme d'habitude.

## 6. Recommandation

Option a, Cloudflare Worker avec Durable Object, en prenant le lot 1 puis le lot 2 comme décision go ou no go avant tout branchement au minuteur.

Raisons : c'est le seul chemin qui donne une vraie notification « Ovryk », à l'heure, écran verrouillé, sans application tierce, sans coût, sans toucher aux données, et avec la notification locale actuelle comme filet. L'incertitude qui reste est la ponctualité réelle d'Apple sur ton iPhone : elle se mesure au lot 2, avant d'avoir risqué quoi que ce soit dans la séance.

Plan B si le lot 2 déçoit : ntfy (option b2), en un lot, ou simplement empêcher le verrouillage de l'écran pendant la séance.

Premier lot à coder : le lot 1 (serveur seul). Il n'exige de toi que la création du compte Cloudflare et le déploiement, et il peut être revu sans toucher à l'app.

## 7. État de réalisation (mis à jour au lot 4)

* Lot 1 (serveur, PR #17) : Worker et Durable Objects, CORS limité à `https://ovrykapp.github.io`, jeton d'appareil, limitation de débit, alarme de 60 minutes au plus, `sub` VAPID en URL https (exigence d'Apple), plus, au lot 4 : purge des appareils inactifs depuis 90 jours, TTL de 60 s, journal minimal, version 2.
* Lot 2 (v214) : section Réglages « Alerte écran verrouillé », test de 30 secondes, gestionnaire push de `sw.js`, clé `ovryk.push` à part.
* Lot 3 (v215) : le minuteur programme et annule l'alarme du serveur, annulation de dernière minute contre le doublon.
* Lot 4 (v216) : révocation différée (`ovryk.pushRevoke`, trois essais puis abandon), états « À réactiver » et « Bloquée » cohérents après réinstallation, changement de permission iOS ou abonnement invalidé, diagnostic du retard (`docs/PUSH-LATENCY.md`).
* Révocation : Désactiver (app et serveur, retenté hors ligne), Réinitialiser, 404 ou 410 d'Apple (appareil supprimé côté serveur), purge à 90 jours d'inactivité. Procédures de redéploiement, de révocation générale et de suppression du Worker : `serveur-push/LISEZ-MOI.md`.
* Panne ou arrêt du service : l'app fonctionne comme avant (notification locale, son et vibration à l'écran), l'état de Réglages passe à « Serveur injoignable » sans message intrusif.

## Sources

- [WebKit, Web Push for Web Apps on iOS and iPadOS](https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/)
- [OneSignal, Web push for iOS](https://documentation.onesignal.com/docs/web-push-for-ios)
- [Cloudflare, notes de version Durable Objects](https://developers.cloudflare.com/durable-objects/release-notes/)
- [web-push-neo](https://github.com/ryoppippi/web-push-neo) et [@block65/webcrypto-web-push](https://www.npmjs.com/package/@block65/webcrypto-web-push)
- [RFC 8291, chiffrement des messages Web Push](https://rfc-editor.org/rfc/rfc8291)
- [ntfy, publication de messages](https://docs.ntfy.sh/publish) (délai et annulation à vérifier)
