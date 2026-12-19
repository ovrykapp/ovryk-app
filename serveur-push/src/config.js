/* Constantes du serveur de notification de fin de repos. Aucune valeur secrète. */
export const VERSION = '2';
export const DEFAULT_ALLOWED_ORIGIN = 'https://ovrykapp.github.io';

/* durée maximale d'une alarme : 60 minutes */
export const MAX_ALARM_MS = 60 * 60 * 1000;
export const MAX_BODY_BYTES = 4096;

/* notification visible fixe : le serveur n'envoie jamais de nom d'exercice ni aucune donnée de l'app */
export const NOTIFICATION = Object.freeze({
  title: 'Repos terminé',
  body: 'C’est reparti pour la série suivante.',
  tag: 'ovryk-rest-timer'
});

/* un repos terminé depuis plus d'une minute n'a plus d'intérêt : TTL court, aucune notification périmée.
   RFC 8030 5.2 : le TTL n'est qu'une durée de conservation par le service de push, il n'accélère rien ;
   Apple exige un nombre positif (BadTtl sinon), donc pas de TTL 0. Voir docs/PUSH-LATENCY.md. */
export const PUSH_TTL_SECONDS = 60;
export const PUSH_TOPIC = 'ovryk-rest-timer';          /* 32 caractères au plus, base64 URL (Apple) */
export const PUSH_TIMEOUT_MS = 10000;
export const STALE_ALARM_MS = 120000;

/* appareils inactifs : supprimés (abonnement, jeton, compteurs) après 90 jours sans aucun appel.
   L'activité n'est réécrite qu'une fois par jour au plus (économie de lignes écrites, offre gratuite). */
export const INACTIVE_PURGE_MS = 90 * 24 * 3600 * 1000;
export const ACTIVITY_REFRESH_MS = 24 * 3600 * 1000;

/* nouvel essai si le service de push répond 429 ou 5xx, ou ne répond pas */
export const RETRY = Object.freeze({ max: 2, delayMs: 3000, maxLateMs: 60000 });

/* limitation de débit */
export const DEVICE_LIMITS = Object.freeze({ perMinute: 20, perDay: 1000 });
export const SUBSCRIBE_LIMITS = Object.freeze({ perIpPerHour: 10, globalPerDay: 100 });

/* seuls les services de push connus sont acceptés comme destination (pas de SSRF) */
export function isAllowedPushHost(host) {
  const h = String(host || '').toLowerCase();
  return h === 'web.push.apple.com' || h.endsWith('.push.apple.com') ||
    h === 'fcm.googleapis.com' ||
    h === 'updates.push.services.mozilla.com' || h.endsWith('.push.services.mozilla.com') ||
    h.endsWith('.notify.windows.com');
}
