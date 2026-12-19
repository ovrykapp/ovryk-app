# Serveur de notification de fin de repos (lot 1 de docs/PUSH.md)

Cloudflare Worker et Durable Objects, sans dépendance d'exécution. Ce lot ne change pas l'app (index.html, sw.js et manifest.json sont intacts).

## Ce que fait le serveur

| Route | Rôle |
|---|---|
| GET /health | santé, sans jeton ; indique si les secrets sont rangés |
| GET /public-key | clé publique VAPID (pour PushManager.subscribe) |
| POST /subscribe | enregistre l'abonnement push, renvoie le jeton d'appareil ; avec un jeton, renouvelle |
| POST /schedule `{finLe}` | programme l'alarme à l'heure finLe (ms epoch), remplace la précédente |
| POST /cancel | annule l'alarme |
| DELETE /device | oublie l'appareil |
| GET /status | état de l'appareil (abonné, alarme) |

Garde-fous : CORS limité à `https://ovrykapp.github.io` (403 sinon, y compris la prévérification), jeton d'appareil signé (HMAC) exigé pour programmer, annuler ou supprimer, 20 appels par minute et 1000 par jour par appareil, 10 abonnements par heure et par adresse et 100 par jour au total, alarme à 60 minutes au plus, destinations push limitées à Apple, Firefox, Chrome et Windows, notification fixe (« Repos terminé », étiquette `ovryk-rest-timer`) sans aucune donnée de l'app. Alarme livrée plus de 2 minutes après finLe : rien n'est envoyé. Abonnement refusé en 404 ou 410 : appareil oublié.

En-têtes du push (sources dans `docs/PUSH-LATENCY.md`) : `Urgency: high` (Apple : « pour tenter de livrer immédiatement »), `TTL: 60` (conservation par le service de push, jamais 0 : Apple répond `BadTtl`), `Topic: ovryk-rest-timer` (remplace un message en attente, 32 caractères au plus).

Purge d'inactivité : un appareil sans aucun appel pendant **90 jours** (abonnement, jeton, compteurs) est supprimé par le serveur. L'activité n'est écrite qu'une fois par jour au plus ; l'alarme unique de l'appareil sert au repos en cours et, sinon, à l'échéance de la purge. Après une purge, l'app reçoit 409 à la prochaine programmation et se réabonne seule. Les compteurs de limitation par adresse se suppriment une minute après la fin de leur fenêtre.

Journal (`npx wrangler tail`) : une ligne JSON par événement, heures et codes seulement : `planifie` (finLe, recuLe, dansMs), `annule`, `alarme` (finLe, declencheLe, retardMs), `push` (statut, reponduLe, dureeMs, depuisFinLeMs, nom d'hôte du service), `purge`. Jamais de jeton, d'identifiant d'appareil, d'abonnement, d'endpoint complet ni de donnée de séance.

## Champ sub de VAPID (Apple)

Doc officielle Apple, « Sending web push notifications in web apps and browsers » : le champ `sub` du jeton doit être une URL ou un `mailto:`, sinon Apple répond `BadJwtToken` ; `aud` = origine du service de push, `exp` au plus un jour dans le futur, ne pas renouveler le jeton plus d'une fois par heure, clé publique identique à celle donnée à `PushManager.subscribe`. Ici : `sub = https://ovrykapp.github.io/ovryk-app/` (variable `VAPID_SUBJECT` de wrangler.toml, aucune adresse e-mail), `exp` = 12 h, jeton réutilisé 6 h par service.

## Plafonds de l'offre gratuite Cloudflare (docs Cloudflare, lues le 2026-12-19)

* Durable Objects : 100 000 requêtes par jour (appels HTTP, RPC et déclenchements d'alarme), 13 000 Go-s de durée par jour, remise à zéro à 00:00 UTC. Au-delà, les opérations échouent.
* Stockage SQLite des Durable Objects : 5 millions de lignes lues par jour, 100 000 lignes écrites par jour (chaque setAlarm = 1 ligne écrite, une suppression aussi), 5 Go au total. L'offre gratuite n'accepte que les Durable Objects à stockage SQLite (migration `new_sqlite_classes`, déjà dans wrangler.toml).
* Alarmes : une par objet, rejouées au plus 6 fois avec attente croissante dès 2 s si le code lève une exception (ce serveur n'en lève pas : il gère ses nouveaux essais lui-même). Exécution garantie au moins une fois.
* Workers : 100 000 requêtes par jour, 10 ms de CPU par requête, 50 sous-requêtes par requête.
* Budget estimé : environ 100 repos par jour, 3 à 6 requêtes Durable Object chacun, soit moins de 1 % des plafonds.

Incohérence dans la doc Cloudflare : la FAQ donne 1 Go par objet en gratuit, le tableau 10 Go. Sans effet ici (quelques centaines d'octets par appareil).

## Tests

`cd serveur-push && npm test` : 39 tests, sans réseau ni notification réelle (faux service de push). Ils couvrent : vecteur officiel du RFC 8291 (annexe A), jeton VAPID, abonnement valide, expiré (404 et 410), alarme annulée, trop lointaine ou passée, jeton invalide, origine interdite, débit excessif, destination hors liste, pannes du service de push, et le script de clés (aucune clé privée dans la sortie, les arguments ou un fichier).

## Commandes à taper vous-même, dans l'ordre

Aucune n'a été lancée par Claude : pas de compte créé, pas de `wrangler login`, pas de `wrangler deploy`.

1. `cd "/Users/rubenzerbib/Desktop/PROJET/Ovryk app/serveur-push"` : se placer dans le dossier.
2. `npm install` : installe wrangler (seule dépendance, de développement).
3. `npm test` : doit afficher 39 réussis, 0 échec.
4. `npx wrangler login` : ouvre le navigateur ; connexion à votre compte Cloudflare (gratuit, à créer avant si besoin).
5. `npx wrangler deploy` : publie le Worker et crée les Durable Objects. Affiche l'URL `https://ovryk-push.<votre-sous-domaine>.workers.dev`.
6. `node scripts/generer-cles-vapid.mjs` : génère la clé VAPID et le secret des jetons en mémoire, les range dans les secrets Cloudflare (`VAPID_PRIVATE_KEY`, `TOKEN_SECRET`) sans rien afficher ni écrire, puis affiche et enregistre la clé publique dans `cle-publique-vapid.txt`. Refuse de tourner si ce fichier existe (une nouvelle paire invalide les abonnements) sauf avec `--force`.
7. `curl https://ovryk-push.<votre-sous-domaine>.workers.dev/health` : doit répondre `{"ok":true,"version":"2","configure":true}`.
8. Donnez à Claude l'URL du Worker et le contenu de `cle-publique-vapid.txt` (tous deux publics) pour le lot 2.

Non vérifié : le comportement de `wrangler secret put` avant le premier déploiement ; d'où l'ordre déployer puis ranger les secrets. Après l'étape 6, les secrets s'appliquent aussitôt (nouvelle version déployée par wrangler).

## Redéployer après une modification du serveur

Dans `serveur-push/`, avec la branche à jour (`git checkout push-serveur` ou `main` une fois la PR fusionnée) :

1. `npm test` : doit afficher 39 réussis, 0 échec.
2. `npx wrangler deploy` : publie le nouveau code. Les secrets déjà rangés (`VAPID_PRIVATE_KEY`, `TOKEN_SECRET`) et les abonnements existants sont conservés ; la clé VAPID n'est pas régénérée.
3. `curl https://ovryk-push.ovryk-app.workers.dev/health` : doit répondre `{"ok":true,"version":"2","configure":true}`.
4. `npx wrangler deployments list` : la date du dernier déploiement doit être celle de l'étape 2.

Ne relancez PAS `scripts/generer-cles-vapid.mjs` pour un simple redéploiement : une nouvelle clé VAPID invalide tous les abonnements (le script refuse sans `--force`).

## Mesurer le temps réel d'un envoi

`npx wrangler tail` (connecté au compte), puis « Tester dans 30 secondes » ou un vrai repos. Pour chaque envoi : `retardMs` de la ligne `alarme` (alarme Cloudflare contre finLe), `dureeMs` de la ligne `push` (réponse d'Apple), `depuisFinLeMs` (de finLe à la réponse d'Apple). Le temps CPU de chaque requête s'affiche aussi dans `tail`; comparez-le à la limite de 10 ms de l'offre gratuite (tableau de bord Cloudflare, Workers & Pages, ovryk-push, Metrics, « CPU time », p50 et p99).

## Révoquer

* Un appareil : Réglages > Alerte écran verrouillé > Désactiver (supprime l'abonnement du navigateur et l'appareil côté serveur) ou Réinitialiser. Hors ligne, l'app retente au retour du réseau puis abandonne ; sinon la purge de 90 jours nettoie.
* Tous les appareils d'un coup : changer `TOKEN_SECRET` invalide tous les jetons (les apps se réabonnent seules à la prochaine programmation) : `node scripts/generer-cles-vapid.mjs --force` renouvelle aussi la clé VAPID et donc tous les abonnements ; chaque iPhone doit alors réactiver l'alerte.
* Retirer l'autorisation côté iPhone : Réglages iOS > Ovryk > Notifications. L'app affiche « Bloquée ».

## Supprimer le Worker et le sous-domaine

1. `npx wrangler delete --dry-run` : montre ce qui serait supprimé sans rien supprimer.
2. `npx wrangler delete` : supprime le Worker et les ressources associées (doc Cloudflare : « Delete your Worker and all associated Cloudflare developer platform resources »). Les secrets partent avec lui. L'adresse `ovryk-push.ovryk-app.workers.dev` ne répond plus.
3. Le sous-domaine de compte `ovryk-app.workers.dev` se gère dans le tableau de bord Cloudflare (Workers & Pages) ; je n'ai pas vérifié l'emplacement exact de l'option dans la doc, à confirmer à l'écran.
4. Dans l'app, l'alerte retombe sur « Serveur injoignable » sans effet sur le minuteur ; désactivez-la avant la suppression pour effacer l'abonnement du navigateur proprement.

## Proposition (non implémentée) : avance sur l'alarme

Si la mesure montre un retard stable de N secondes, ajouter une variable `ALARM_LEAD_MS` dans `wrangler.toml` (`[vars]`, défaut `"0"`) : le serveur programmerait l'alarme à `finLe - ALARM_LEAD_MS` (et le contrôle « réveil trop tôt » en tiendrait compte). Un `npx wrangler deploy` suffit pour la changer, sans toucher à l'app. À n'activer qu'après mesure.
