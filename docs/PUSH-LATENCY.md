# Notification de fin de repos : diagnostic du retard (environ 10 s écran verrouillé)

Contexte : le push de fin de repos arrive environ 10 secondes après la fin affichée par le minuteur, iPhone verrouillé. Ce document sépare ce qui est sourcé, ce qui a été corrigé, ce qui est mesurable et ce qui reste à mesurer. Rien ici n'est une mesure : aucune mesure n'a pu être faite sans accès à votre compte et à votre iPhone.

## 1. Les en-têtes, avec les sources

Sources : Apple, « Sending web push notifications in web apps and browsers » (https://developer.apple.com/documentation/usernotifications/sending-web-push-notifications-in-web-apps-and-browsers) ; RFC 8030, « Generic Event Delivery Using HTTP Push », sections 5.2 à 5.4 (https://www.rfc-editor.org/rfc/rfc8030).

| En-tête | Ce que disent les sources | Avant | Maintenant |
|---|---|---|---|
| Urgency | Apple : « Indication of whether to send the notification immediately or prioritize the recipient's device power considerations for delivery […] To attempt to deliver the notification immediately, specify `high`. » RFC 8030 5.3 : sans l'en-tête la valeur par défaut est `normal` ; `high` est l'exemple « time-sensitive alert » (état de l'appareil : batterie faible comprise). | `high` | `high` (inchangé : c'est le seul en-tête dont la source dit qu'il influe sur la vitesse) |
| TTL | RFC 8030 5.2 : durée de conservation par le service de push si l'appareil n'est pas joignable ; obligatoire (400 sinon) ; « delivery of messages after they have ceased to be relevant is wasteful ». Un TTL nul = livré tout de suite si l'appareil est joignable, sinon jamais. Apple : `BadTtl` si l'en-tête manque ou « isn't a positive number » (donc 0 est refusé par Apple). Le TTL n'accélère pas la livraison, il borne le retard toléré. | 120 s | **60 s** : une notification de repos reçue plus d'une minute après la fin est inutile. Pas de 0 (refusé par Apple). |
| Topic | Apple : identifiant optionnel que le service utilise pour fusionner des notifications ; 32 caractères au plus (alphabet Base64 URL). RFC 8030 5.4 : un message avec le même Topic remplace un message en attente. Aucune source ne lui attribue un effet sur la vitesse. | `ovryk-rest-timer` (16 caractères) | inchangé |
| Content-Encoding | `aes128gcm` (RFC 8291), vérifié par le vecteur de test officiel. | présent | inchangé |

Conclusion sourcée : les en-têtes n'expliquent pas 10 secondes. Urgency `high` était déjà envoyé. Le TTL passé à 60 s n'a pour effet que de supprimer une notification vraiment périmée (appareil injoignable). Je n'ai trouvé aucune source qui promette une latence garantie : Apple dit « attempt to deliver […] immediately », pas « en moins de N secondes ».

## 2. Journal ajouté au Worker (pour mesurer, pas pour deviner)

`npx wrangler tail` pendant un repos ou un « Tester dans 30 secondes » affiche, en JSON, sans jeton ni endpoint complet :

* `planifie` : `finLe` (heure de fin reçue), `recuLe` (heure du serveur à la réception), `dansMs` (= finLe moins l'heure du serveur).
* `alarme` : `declencheLe` et `retardMs` (= heure de déclenchement de l'alarme Cloudflare moins finLe).
* `push` : `statut` (201 attendu), `dureeMs` (temps de la requête vers Apple), `depuisFinLeMs` (de finLe à la réponse d'Apple).

Lecture : le retard total perçu se décompose en trois parts, que ces lignes séparent.

1. Écart d'horloge entre l'iPhone et le serveur : `dansMs` du test de 30 secondes doit valoir environ 30000 moins le temps réseau (quelques centaines de ms). Un `dansMs` de 20000 ou 40000 veut dire que l'horloge de l'iPhone est décalée de 10 s : c'est alors le côté app, pas Apple.
2. Alarme Cloudflare : `retardMs` de la ligne `alarme`. Je n'ai pas de source officielle sur la précision des alarmes, c'est précisément ce que la mesure donnera.
3. Apple vers l'iPhone : tout ce qui reste (heure d'arrivée sur l'iPhone moins `depuisFinLeMs`), non observable côté serveur.

## 3. Ce que l'app peut-elle expliquer ? (analyse de code, sans correction)

Question posée : l'annulation de dernière minute puis la reprogrammation expliquent-elles un retard sur un vrai repos par rapport au test de 30 secondes ?

Constat, d'après `index.html` (fonctions `restPush*`) :

* **Écran verrouillé pendant tout le repos (le cas qui vous concerne) : non.** L'annulation de dernière minute ne part que si la page est visible à moins de 4 s de la fin. Si l'écran est verrouillé, la page est cachée : aucune annulation, aucune reprogrammation. Le chemin est identique à celui du test : une seule programmation au démarrage du repos (ou à chaque ±15 s).
* **Écran allumé puis verrouillé dans les 4 dernières secondes : possible mais pas dans votre cas.** L'annulation part, puis au passage en arrière-plan l'alarme est reprogrammée avec le même finLe. Le serveur repose alors l'alarme à l'heure absolue finLe (`setAlarm(finLe)`), donc la reprogrammation ne décale pas l'heure ; elle peut seulement être perdue si l'iPhone suspend la page avant l'envoi (cas de perte, pas de retard).
* **Différence réelle entre le test et un repos :** le test calcule finLe au toucher, le repos au démarrage, 60 à 180 s avant. Dans les deux cas finLe est l'heure de l'iPhone (`Date.now()` côté app), pas celle du serveur : si les deux horloges diffèrent de 10 s, le push semble en retard (ou en avance) de 10 s dans les deux cas, test compris. Le test de 30 secondes ne distingue donc pas un retard Apple d'un écart d'horloge.
* **Rien dans l'app ne retarde l'envoi** : le gestionnaire push de `sw.js` appelle `showNotification` immédiatement, sans attendre.

Hypothèses classées, aucune prouvée : (1) écart d'horloge iPhone et serveur ; (2) latence d'Apple ou du mode d'économie d'énergie de l'iPhone ; (3) précision de l'alarme Cloudflare. La mesure de la section 2 les départage en un seul essai.

Correction possible côté app, non faite sans votre accord : envoyer au serveur une durée (« dans 90 s ») plutôt qu'une heure absolue, ou corriger finLe avec le décalage mesuré à la première réponse du serveur. Cela supprimerait l'hypothèse 1.

## 4. Avance sur l'alarme (non implémentée, comme demandé)

Si la mesure montre un retard stable de N secondes, on ajoute côté serveur une variable `ALARM_LEAD_MS` dans `wrangler.toml` (`[vars]`, défaut `"0"`) : l'alarme serait posée à `finLe - ALARM_LEAD_MS`, et le garde-fou « réveil trop tôt » de `alarm()` utiliserait la même avance. Un `npx wrangler deploy` suffit pour la changer ; l'app n'est pas touchée. Inconvénient : une notification qui arrive avant la fin affichée si le retard réel est plus faible un jour donné ; d'où la mesure d'abord et une valeur modeste (2 à 3 s).

## 5. Procédure de mesure

1. Redéployer le Worker (voir `serveur-push/LISEZ-MOI.md`) et vérifier `version 2` sur `/health`.
2. Terminal 1 : `cd serveur-push && npx wrangler tail`.
3. iPhone verrouillé : « Tester dans 30 secondes », noter l'heure d'arrivée sur l'écran verrouillé (chronomètre), puis 3 vrais repos de 60 s.
4. Relever pour chaque essai `dansMs`, `retardMs`, `dureeMs`, `depuisFinLeMs` et l'heure d'arrivée réelle ; en déduire la part de chaque étape.
