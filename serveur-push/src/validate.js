import { b64uDecode } from './b64.js';
import { isAllowedPushHost } from './config.js';

/* abonnement push du navigateur : { endpoint, keys: { p256dh, auth } } */
export async function validateSubscription(sub) {
  if (!sub || typeof sub !== 'object') return { ok: false, raison: 'abonnement_absent' };
  const { endpoint, keys } = sub;
  if (typeof endpoint !== 'string' || endpoint.length > 2048) return { ok: false, raison: 'endpoint_invalide' };
  let url;
  try { url = new URL(endpoint); } catch (e) { return { ok: false, raison: 'endpoint_invalide' }; }
  if (url.protocol !== 'https:' || url.username || url.password || (url.port && url.port !== '443')) return { ok: false, raison: 'endpoint_invalide' };
  if (!isAllowedPushHost(url.hostname)) return { ok: false, raison: 'service_push_inconnu' };
  if (!keys || typeof keys.p256dh !== 'string' || typeof keys.auth !== 'string') return { ok: false, raison: 'cles_absentes' };
  let p256dh, auth;
  try { p256dh = b64uDecode(keys.p256dh); auth = b64uDecode(keys.auth); } catch (e) { return { ok: false, raison: 'cles_invalides' }; }
  if (p256dh.length !== 65 || p256dh[0] !== 4 || auth.length !== 16) return { ok: false, raison: 'cles_invalides' };
  try {
    await crypto.subtle.importKey('raw', p256dh, { name: 'ECDH', namedCurve: 'P-256' }, false, []);   /* point sur la courbe */
  } catch (e) { return { ok: false, raison: 'cles_invalides' }; }
  return { ok: true, value: { endpoint: url.toString(), keys: { p256dh: keys.p256dh, auth: keys.auth } } };
}
