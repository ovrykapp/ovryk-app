/* Point d'entrée du Worker : CORS limité à l'app, jeton d'appareil, limitation de débit, puis le Durable Object. */
import { Device } from './device.js';
import { Limiter } from './limiter.js';
import { VERSION, DEFAULT_ALLOWED_ORIGIN, MAX_BODY_BYTES, SUBSCRIBE_LIMITS } from './config.js';
import { newDeviceToken, signToken, verifyToken, bearerToken } from './token.js';
import { validateSubscription } from './validate.js';
import { importVapidKeys } from './webpush.js';

export { Device, Limiter };

const BASE = { 'Content-Type': 'application/json', 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff' };

function corsHeaders(origin) {
  return {
    'Access-Control-Allow-Origin': origin,
    'Access-Control-Allow-Methods': 'GET, POST, DELETE, OPTIONS',
    'Access-Control-Allow-Headers': 'Authorization, Content-Type',
    'Access-Control-Max-Age': '86400',
    'Vary': 'Origin'
  };
}
function json(status, body, headers) { return new Response(JSON.stringify(body), { status, headers: Object.assign({}, BASE, headers || {}) }); }

async function sha256Hex(text) {
  const d = new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text)));
  return Array.from(d, (b) => b.toString(16).padStart(2, '0')).join('');
}
async function readJson(request) {
  const declared = Number(request.headers.get('Content-Length') || 0);
  if (declared > MAX_BODY_BYTES) return { erreur: 'corps_trop_gros' };
  const text = await request.text();
  if (new TextEncoder().encode(text).length > MAX_BODY_BYTES) return { erreur: 'corps_trop_gros' };
  try { return { value: JSON.parse(text) }; } catch (e) { return { erreur: 'json_invalide' }; }
}
async function hit(env, name, max, windowMs) {
  const stub = env.LIMITER.get(env.LIMITER.idFromName(name));
  const r = await stub.fetch(new Request('https://interne/limite', { method: 'POST', body: JSON.stringify({ max, windowMs }) }));
  return r.json();
}
async function toDevice(env, deviceId, action, bodyText) {
  const stub = env.DEVICES.get(env.DEVICES.idFromName(deviceId));
  return stub.fetch(new Request('https://interne/' + action, { method: 'POST', body: bodyText || '{}', headers: { 'Content-Type': 'application/json' } }));
}
async function relay(res, cors) {
  const headers = Object.assign({}, cors);
  const ra = res.headers.get('Retry-After');
  if (ra) headers['Retry-After'] = ra;
  return json(res.status, await res.json(), headers);
}

export async function handle(request, env) {
  const url = new URL(request.url);
  const path = url.pathname.replace(/\/+$/, '') || '/';
  const allowed = env.ALLOWED_ORIGIN || DEFAULT_ALLOWED_ORIGIN;
  const origin = request.headers.get('Origin');
  const originOk = origin === allowed;
  const cors = originOk ? corsHeaders(origin) : {};

  if (request.method === 'OPTIONS') {
    return originOk ? new Response(null, { status: 204, headers: cors }) : json(403, { erreur: 'origine_interdite' });
  }
  const configured = !!(env.TOKEN_SECRET && env.VAPID_PRIVATE_KEY && env.VAPID_SUBJECT);
  if (path === '/health') {
    if (request.method !== 'GET') return json(405, { erreur: 'methode_interdite' }, cors);
    return json(200, { ok: true, version: VERSION, configure: configured }, cors);
  }
  /* toutes les autres routes : origine exacte exigée (CORS), puis jeton ou limites */
  if (!originOk) return json(403, { erreur: 'origine_interdite' });
  if (!configured) return json(503, { erreur: 'non_configure' }, cors);

  if (path === '/public-key') {
    if (request.method !== 'GET') return json(405, { erreur: 'methode_interdite' }, cors);
    return json(200, { cle: (await importVapidKeys(env.VAPID_PRIVATE_KEY)).publicB64 }, cors);
  }

  if (path === '/subscribe') {
    if (request.method !== 'POST') return json(405, { erreur: 'methode_interdite' }, cors);
    const parsed = await readJson(request);
    if (parsed.erreur) return json(400, { erreur: parsed.erreur }, cors);
    const v = await validateSubscription(parsed.value && parsed.value.subscription);
    if (!v.ok) return json(400, { erreur: v.raison }, cors);
    const presented = bearerToken(request);
    let deviceId = null, token = null;
    if (presented) {                                 /* renouvellement : même appareil, même jeton */
      deviceId = await verifyToken(env.TOKEN_SECRET, presented);
      if (!deviceId) return json(401, { erreur: 'jeton_invalide' }, cors);
      token = presented;
    } else {                                         /* nouvel appareil : débit limité par adresse et global */
      const ip = request.headers.get('CF-Connecting-IP') || 'inconnue';
      const a = await hit(env, 'ip:' + (await sha256Hex(ip)).slice(0, 32), SUBSCRIBE_LIMITS.perIpPerHour, 3600 * 1000);
      const g = a.ok ? await hit(env, 'global', SUBSCRIBE_LIMITS.globalPerDay, 24 * 3600 * 1000) : a;
      if (!g.ok) return json(429, { erreur: 'trop_de_requetes' }, Object.assign({ 'Retry-After': String(Math.ceil((g.retryAfterMs || 1000) / 1000)) }, cors));
      ({ deviceId, token } = await newDeviceToken(env.TOKEN_SECRET));
    }
    const res = await toDevice(env, deviceId, 'subscribe', JSON.stringify({ subscription: v.value }));
    if (res.status !== 200) return relay(res, cors);
    return json(200, { ok: true, token }, cors);
  }

  const routes = { '/schedule': ['POST', 'schedule'], '/cancel': ['POST', 'cancel'], '/device': ['DELETE', 'delete'], '/status': ['GET', 'info'] };
  const route = routes[path];
  if (!route) return json(404, { erreur: 'introuvable' }, cors);
  if (request.method !== route[0]) return json(405, { erreur: 'methode_interdite' }, cors);
  const deviceId = await verifyToken(env.TOKEN_SECRET, bearerToken(request));
  if (!deviceId) return json(401, { erreur: 'jeton_invalide' }, cors);
  let bodyText = '{}';
  if (request.method === 'POST') {
    const parsed = await readJson(request);
    if (parsed.erreur) return json(400, { erreur: parsed.erreur }, cors);
    bodyText = JSON.stringify(parsed.value);
  }
  return relay(await toDevice(env, deviceId, route[1], bodyText), cors);
}

export default {
  async fetch(request, env) {
    try {
      return await handle(request, env);
    } catch (e) {
      console.error('erreur interne', e && e.name);      /* jamais le message ni les données de la requête */
      return json(500, { erreur: 'interne' });
    }
  }
};
