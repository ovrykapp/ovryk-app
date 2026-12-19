/* Outils de test : faux stockage et faux Durable Objects en mémoire, faux service de push, appareil factice. */
import { Device } from '../src/device.js';
import { Limiter } from '../src/limiter.js';
import worker from '../src/index.js';
import { b64uEncode, b64uDecode, concat } from '../src/b64.js';

export const ORIGIN = 'https://ovrykapp.github.io';
const enc = new TextEncoder();

export class FakeStorage {
  constructor() { this.map = new Map(); this.alarm = null; }
  async get(k) { return this.map.has(k) ? structuredClone(this.map.get(k)) : undefined; }
  async put(k, v) { this.map.set(k, structuredClone(v)); }
  async delete(k) { return this.map.delete(k); }
  async deleteAll() { this.map.clear(); this.alarm = null; }
  async setAlarm(t) { this.alarm = t; }
  async getAlarm() { return this.alarm; }
  async deleteAlarm() { this.alarm = null; }
}
export class Clock { constructor(t = 1800000000000) { this.t = t; } now = () => this.t; advance(ms) { this.t += ms; } }

/* faux service de push : enregistre chaque requête, répond selon une file de statuts (201 par défaut) */
export class FakePushService {
  constructor() { this.requests = []; this.queue = []; this.fail = false; }
  respond(...statuses) { this.queue.push(...statuses); }
  fetch = async (url, init) => {
    if (this.fail) throw new Error('réseau coupé');
    const body = init.body instanceof Uint8Array ? init.body : new Uint8Array(init.body);
    this.requests.push({ url, headers: init.headers, body, method: init.method });
    return new Response(null, { status: this.queue.length ? this.queue.shift() : 201 });
  };
}

export async function makeVapid() {
  const kp = await crypto.subtle.generateKey({ name: 'ECDSA', namedCurve: 'P-256' }, true, ['sign', 'verify']);
  const jwk = await crypto.subtle.exportKey('jwk', kp.privateKey);
  return { jwkText: JSON.stringify({ kty: jwk.kty, crv: jwk.crv, x: jwk.x, y: jwk.y, d: jwk.d }), publicKey: kp.publicKey };
}

export async function makeEnv(extra = {}) {
  const clock = extra.clock || new Clock();
  const push = extra.push || new FakePushService();
  const vapid = extra.vapid || await makeVapid();
  const objs = new Map(), states = new Map();
  function ns(Cls, name) {
    return {
      idFromName: (n) => n,
      get: (id) => {
        const key = name + ':' + id;
        if (!objs.has(key)) {
          const state = new FakeStorageState();
          states.set(key, state);
          objs.set(key, new Cls(state, env, { now: clock.now, fetch: push.fetch }));
        }
        return { fetch: (req) => objs.get(key).fetch(req) };
      }
    };
  }
  const env = {
    ALLOWED_ORIGIN: ORIGIN,
    VAPID_SUBJECT: 'https://ovrykapp.github.io/ovryk-app/',
    TOKEN_SECRET: b64uEncode(crypto.getRandomValues(new Uint8Array(32))),
    VAPID_PRIVATE_KEY: vapid.jwkText
  };
  env.DEVICES = ns(Device, 'dev');
  env.LIMITER = ns(Limiter, 'lim');
  Object.assign(env, extra.env || {});
  return {
    env, clock, push, vapid,
    objAt: (key) => ({ obj: objs.get(key), storage: states.get(key).storage }),
    objKeys: () => [...objs.keys()],
    device: (deviceId) => ({ obj: objs.get('dev:' + deviceId), storage: states.get('dev:' + deviceId).storage }),
    deviceCount: () => [...objs.keys()].filter((k) => k.startsWith('dev:')).length
  };
}
class FakeStorageState { constructor() { this.storage = new FakeStorage(); } }

/* appareil factice : paire de clés du navigateur (p256dh), secret d'authentification, et déchiffrement côté récepteur */
export async function makeUserAgent(endpoint = 'https://web.push.apple.com/AbCdEf123') {
  const kp = await crypto.subtle.generateKey({ name: 'ECDH', namedCurve: 'P-256' }, true, ['deriveBits']);
  const pub = new Uint8Array(await crypto.subtle.exportKey('raw', kp.publicKey));
  const auth = crypto.getRandomValues(new Uint8Array(16));
  return {
    subscription: { endpoint, keys: { p256dh: b64uEncode(pub), auth: b64uEncode(auth) } },
    async decrypt(body) {
      const salt = body.slice(0, 16), rs = new DataView(body.buffer, body.byteOffset + 16, 4).getUint32(0), idlen = body[20];
      const asPublic = body.slice(21, 21 + idlen), cipher = body.slice(21 + idlen);
      const hk = async (s, ikm, info, n) => new Uint8Array(await crypto.subtle.deriveBits({ name: 'HKDF', hash: 'SHA-256', salt: s, info }, await crypto.subtle.importKey('raw', ikm, 'HKDF', false, ['deriveBits']), n * 8));
      const asKey = await crypto.subtle.importKey('raw', asPublic, { name: 'ECDH', namedCurve: 'P-256' }, false, []);
      const ecdh = new Uint8Array(await crypto.subtle.deriveBits({ name: 'ECDH', public: asKey }, kp.privateKey, 256));
      const ikm = await hk(auth, ecdh, concat(enc.encode('WebPush: info\0'), pub, asPublic), 32);
      const cek = await hk(salt, ikm, enc.encode('Content-Encoding: aes128gcm\0'), 16);
      const nonce = await hk(salt, ikm, enc.encode('Content-Encoding: nonce\0'), 12);
      const plain = new Uint8Array(await crypto.subtle.decrypt({ name: 'AES-GCM', iv: nonce }, await crypto.subtle.importKey('raw', cek, 'AES-GCM', false, ['decrypt']), cipher));
      let end = plain.length - 1;
      while (end >= 0 && plain[end] === 0) end--;
      if (plain[end] !== 2) throw new Error('délimiteur de remplissage absent');
      return { text: new TextDecoder().decode(plain.slice(0, end)), rs };
    }
  };
}

export function request(method, path, { origin = ORIGIN, token, body, ip = '203.0.113.7', headers = {} } = {}) {
  const h = Object.assign({}, headers);
  if (origin) h.Origin = origin;
  if (token) h.Authorization = 'Bearer ' + token;
  if (ip) h['CF-Connecting-IP'] = ip;
  if (body !== undefined) h['Content-Type'] = 'application/json';
  return new Request('https://ovryk-push.exemple.workers.dev' + path, { method, headers: h, body: body === undefined ? undefined : (typeof body === 'string' ? body : JSON.stringify(body)) });
}
export async function call(env, method, path, opts) {
  const res = await worker.fetch(request(method, path, opts), env);
  const text = await res.text();
  let json = null; try { json = text ? JSON.parse(text) : null; } catch (e) { /* corps non JSON */ }
  return { status: res.status, json, headers: res.headers };
}
/* abonne un appareil factice et renvoie son jeton */
export async function subscribe(h, ua, opts = {}) {
  const r = await call(h.env, 'POST', '/subscribe', Object.assign({ body: { subscription: ua.subscription } }, opts));
  return r;
}
export { b64uDecode, b64uEncode };
