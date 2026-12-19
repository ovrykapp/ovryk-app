/* Web Push avec WebCrypto seul (aucune bibliothèque) :
   - chiffrement du message, RFC 8291 (aes128gcm, RFC 8188), testé contre le vecteur de l'annexe A du RFC ;
   - jeton VAPID, RFC 8292 (ES256), avec les exigences d'Apple (aud = origine du service, exp au plus 24 h,
     sub = URL ou mailto:, jeton non renouvelé plus d'une fois par heure, clé publique = celle de l'abonnement). */
import { b64uEncode, b64uDecode, concat } from './b64.js';
import { PUSH_TTL_SECONDS, PUSH_TOPIC, PUSH_TIMEOUT_MS } from './config.js';

const enc = new TextEncoder();

async function hkdf(salt, ikm, info, length) {
  const key = await crypto.subtle.importKey('raw', ikm, 'HKDF', false, ['deriveBits']);
  return new Uint8Array(await crypto.subtle.deriveBits({ name: 'HKDF', hash: 'SHA-256', salt, info }, key, length * 8));
}

/* uaPublic : clé p256dh (65 octets), authSecret : 16 octets, plaintext : octets. salt et asKeys sont injectables pour les tests. */
export async function encryptPayload({ uaPublic, authSecret, plaintext, salt, asKeys }) {
  salt = salt || crypto.getRandomValues(new Uint8Array(16));
  asKeys = asKeys || await crypto.subtle.generateKey({ name: 'ECDH', namedCurve: 'P-256' }, true, ['deriveBits']);
  const asPublic = new Uint8Array(await crypto.subtle.exportKey('raw', asKeys.publicKey));
  const uaKey = await crypto.subtle.importKey('raw', uaPublic, { name: 'ECDH', namedCurve: 'P-256' }, false, []);
  const ecdh = new Uint8Array(await crypto.subtle.deriveBits({ name: 'ECDH', public: uaKey }, asKeys.privateKey, 256));
  const keyInfo = concat(enc.encode('WebPush: info\0'), uaPublic, asPublic);
  const ikm = await hkdf(authSecret, ecdh, keyInfo, 32);
  const cek = await hkdf(salt, ikm, enc.encode('Content-Encoding: aes128gcm\0'), 16);
  const nonce = await hkdf(salt, ikm, enc.encode('Content-Encoding: nonce\0'), 12);
  const aes = await crypto.subtle.importKey('raw', cek, 'AES-GCM', false, ['encrypt']);
  const record = concat(plaintext, new Uint8Array([2]));            /* délimiteur de remplissage du dernier enregistrement */
  const cipher = new Uint8Array(await crypto.subtle.encrypt({ name: 'AES-GCM', iv: nonce }, aes, record));
  const header = concat(salt, new Uint8Array([0, 0, 0x10, 0]), new Uint8Array([asPublic.length]), asPublic);   /* taille d'enregistrement 4096 */
  return concat(header, cipher);
}

/* clé privée VAPID : JWK EC P-256 (secret Cloudflare). La clé publique en est déduite (x, y). */
export async function importVapidKeys(jwkText) {
  const jwk = JSON.parse(String(jwkText));
  if (!jwk || jwk.kty !== 'EC' || jwk.crv !== 'P-256' || !jwk.d || !jwk.x || !jwk.y) throw new Error('clé VAPID invalide');
  const privateKey = await crypto.subtle.importKey('jwk', { kty: 'EC', crv: 'P-256', d: jwk.d, x: jwk.x, y: jwk.y }, { name: 'ECDSA', namedCurve: 'P-256' }, false, ['sign']);
  const publicRaw = concat(new Uint8Array([4]), b64uDecode(jwk.x), b64uDecode(jwk.y));
  return { privateKey, publicRaw, publicB64: b64uEncode(publicRaw) };
}

const VAPID_EXP_SECONDS = 12 * 3600;           /* bien moins que le maximum d'un jour accepté par Apple */
const VAPID_REUSE_MS = 6 * 3600 * 1000;        /* Apple : ne pas renouveler le jeton plus d'une fois par heure */
const jwtCache = new Map();

export async function vapidAuthorization({ audience, subject, keys, now }) {
  if (!/^(https:\/\/|mailto:)/i.test(String(subject || ''))) throw new Error('VAPID_SUBJECT doit être une URL https ou un mailto:');
  const id = audience + '|' + subject + '|' + keys.publicB64;
  const hit = jwtCache.get(id);
  if (hit && now - hit.born < VAPID_REUSE_MS && hit.expMs - now > 3600 * 1000) return hit.header;
  const exp = Math.floor(now / 1000) + VAPID_EXP_SECONDS;
  const h = b64uEncode(enc.encode(JSON.stringify({ typ: 'JWT', alg: 'ES256' })));
  const c = b64uEncode(enc.encode(JSON.stringify({ aud: audience, exp, sub: subject })));
  const sig = new Uint8Array(await crypto.subtle.sign({ name: 'ECDSA', hash: 'SHA-256' }, keys.privateKey, enc.encode(h + '.' + c)));   /* r || s, 64 octets */
  const header = 'vapid t=' + h + '.' + c + '.' + b64uEncode(sig) + ', k=' + keys.publicB64;
  jwtCache.set(id, { header, born: now, expMs: exp * 1000 });
  return header;
}
export function clearVapidCache() { jwtCache.clear(); }

/* envoie un push chiffré. Renvoie { status }. fetchImpl et now injectables pour les tests. */
export async function sendWebPush({ subscription, payload, keys, subject, fetchImpl, now, ttl, urgency, topic, asKeys, salt }) {
  const url = new URL(subscription.endpoint);
  const body = await encryptPayload({
    uaPublic: b64uDecode(subscription.keys.p256dh),
    authSecret: b64uDecode(subscription.keys.auth),
    plaintext: enc.encode(payload),
    asKeys, salt
  });
  if (body.length > 4096) throw new Error('message trop gros');
  const authorization = await vapidAuthorization({ audience: url.origin, subject, keys, now });
  const res = await (fetchImpl || fetch)(subscription.endpoint, {
    method: 'POST',
    headers: {
      'Content-Encoding': 'aes128gcm',
      'Content-Type': 'application/octet-stream',
      'TTL': String(ttl == null ? PUSH_TTL_SECONDS : ttl),
      'Urgency': urgency || 'high',
      'Topic': topic || PUSH_TOPIC,
      'Authorization': authorization
    },
    body,
    signal: AbortSignal.timeout(PUSH_TIMEOUT_MS)
  });
  return { status: res.status };
}
