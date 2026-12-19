/* Jeton d'appareil sans état : <id>.<HMAC-SHA256(TOKEN_SECRET, id)>. Le Worker le vérifie sans toucher
   au stockage, donc un jeton faux ne crée jamais d'objet durable. */
import { b64uEncode, b64uDecode } from './b64.js';

const enc = new TextEncoder();
const RE = /^([A-Za-z0-9_-]{22})\.([A-Za-z0-9_-]{43})$/;
const PREFIX = 'ovryk-push-device:';

async function hmacKey(secret) {
  return crypto.subtle.importKey('raw', enc.encode(String(secret).trim()), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign', 'verify']);
}
export async function signToken(secret, deviceId) {
  const sig = await crypto.subtle.sign('HMAC', await hmacKey(secret), enc.encode(PREFIX + deviceId));
  return deviceId + '.' + b64uEncode(new Uint8Array(sig));
}
export async function newDeviceToken(secret) {
  const deviceId = b64uEncode(crypto.getRandomValues(new Uint8Array(16)));
  return { deviceId, token: await signToken(secret, deviceId) };
}
/* renvoie l'identifiant d'appareil, ou null si le jeton est absent, mal formé ou faux (comparaison à temps constant) */
export async function verifyToken(secret, token) {
  const m = RE.exec(token || '');
  if (!m) return null;
  let sig;
  try { sig = b64uDecode(m[2]); } catch (e) { return null; }
  const ok = await crypto.subtle.verify('HMAC', await hmacKey(secret), sig, enc.encode(PREFIX + m[1]));
  return ok ? m[1] : null;
}
export function bearerToken(request) {
  const h = request.headers.get('Authorization') || '';
  const m = /^Bearer ([^\s]+)$/.exec(h);
  return m ? m[1] : null;
}
