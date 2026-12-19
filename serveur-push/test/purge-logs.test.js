import test from 'node:test';
import assert from 'node:assert/strict';
import { makeEnv, makeUserAgent, call, subscribe } from './helpers.js';
import { clearVapidCache } from '../src/webpush.js';

const DAY = 24 * 3600 * 1000;

async function ready(opts) {
  clearVapidCache();
  const h = await makeEnv(opts);
  const ua = await makeUserAgent();
  const r = await subscribe(h, ua);
  assert.equal(r.status, 200);
  return { h, ua, token: r.json.token, deviceId: r.json.token.split('.')[0] };
}
const fire = (h, deviceId) => { const d = h.device(deviceId); d.storage.alarm = null; return d.obj.alarm(); };
function capture(fn) {
  const lines = [], orig = console.log;
  console.log = (...a) => lines.push(a.join(' '));
  return Promise.resolve().then(fn).then((v) => { console.log = orig; return { v, lines }; }, (e) => { console.log = orig; throw e; });
}

test('en-têtes du push : Urgency high, TTL court positif, Topic valide, aucun en-tête superflu', async () => {
  const { h, token, deviceId } = await ready();
  await call(h.env, 'POST', '/schedule', { token, body: { finLe: h.clock.now() + 1000 } });
  h.clock.advance(1000); await fire(h, deviceId);
  const q = h.push.requests[0];
  assert.equal(q.headers.Urgency, 'high');
  assert.equal(q.headers.TTL, '60');
  assert.ok(Number(q.headers.TTL) > 0, 'Apple refuse un TTL nul (BadTtl)');
  assert.match(q.headers.Topic, /^[A-Za-z0-9_-]{1,32}$/);
  assert.equal(q.headers['Content-Encoding'], 'aes128gcm');
  assert.deepEqual(Object.keys(q.headers).sort(), ['Authorization', 'Content-Encoding', 'Content-Type', 'TTL', 'Topic', 'Urgency']);
});

test('purge : un appareil sans aucun appel pendant 90 jours est supprimé, ni avant ni par erreur', async () => {
  const { h, token, deviceId } = await ready();
  const st = h.device(deviceId).storage;
  assert.equal(await st.getAlarm(), h.clock.now() + 90 * DAY, 'alarme de purge armée à l\'abonnement');
  h.clock.advance(89 * DAY); await fire(h, deviceId);
  assert.equal((await call(h.env, 'GET', '/status', { token })).json.abonne, true, 'encore là à 89 jours');
  h.clock.advance(1 * DAY);
  /* l'appel de statut vient de rafraîchir l'activité (89 jours) : il faut 90 jours après CET appel */
  await fire(h, deviceId);
  assert.equal((await call(h.env, 'GET', '/status', { token })).json.abonne, true, 'activité rafraîchie : pas de purge');
});

test('purge : 90 jours réellement sans appel, tout est effacé et l\'appareil doit se réabonner', async () => {
  const { h, token, deviceId } = await ready();
  const st = h.device(deviceId).storage;
  h.clock.advance(90 * DAY);
  await fire(h, deviceId);
  assert.equal(st.map.size, 0, 'plus aucune donnée (abonnement, compteurs, activité)');
  assert.equal(await st.getAlarm(), null);
  const r = await call(h.env, 'POST', '/schedule', { token, body: { finLe: h.clock.now() + 5000 } });
  assert.equal(r.status, 409, 'le jeton reste valide mais l\'abonnement est à refaire');
  assert.equal((await call(h.env, 'POST', '/subscribe', { token, body: { subscription: (await makeUserAgent()).subscription } })).status, 200, 'réabonnement avec le même jeton');
});

test('activité : réécrite une fois par jour au plus ; un appel rafraîchi repousse la purge', async () => {
  const { h, token, deviceId } = await ready();
  const st = h.device(deviceId).storage;
  const a0 = await st.get('actif');
  h.clock.advance(60 * 1000);
  await call(h.env, 'GET', '/status', { token });
  assert.equal(await st.get('actif'), a0, 'pas de réécriture dans la journée');
  h.clock.advance(60 * DAY);
  await call(h.env, 'GET', '/status', { token });
  const a1 = await st.get('actif');
  assert.equal(a1, h.clock.now(), 'rafraîchie après plus d\'un jour');
  assert.equal(await st.getAlarm(), a1 + 90 * DAY, 'purge repoussée');
  h.clock.advance(30 * DAY);
  await fire(h, deviceId);                               /* échéance initiale passée : rien n'est supprimé */
  assert.equal((await call(h.env, 'GET', '/status', { token })).json.abonne, true);
});

test('purge et repos partagent l\'alarme : le repos passe d\'abord, la purge est réarmée après l\'envoi et après une annulation', async () => {
  const { h, token, deviceId } = await ready();
  const st = h.device(deviceId).storage;
  const finLe = h.clock.now() + 30000;
  await call(h.env, 'POST', '/schedule', { token, body: { finLe } });
  assert.equal(await st.getAlarm(), finLe);
  h.clock.advance(30000); await fire(h, deviceId);
  assert.equal(h.push.requests.length, 1);
  assert.equal(await st.getAlarm(), (await st.get('actif')) + 90 * DAY, 'purge réarmée après l\'envoi');
  await call(h.env, 'POST', '/schedule', { token, body: { finLe: h.clock.now() + 30000 } });
  await call(h.env, 'POST', '/cancel', { token, body: {} });
  assert.equal(await st.getAlarm(), (await st.get('actif')) + 90 * DAY, 'purge réarmée après l\'annulation');
});

test('abonnement refusé par le service de push (410 puis 404) : appareil entièrement supprimé, sans nouvelle alarme', async () => {
  for (const code of [410, 404]) {
    const { h, token, deviceId } = await ready();
    h.push.respond(code);
    await call(h.env, 'POST', '/schedule', { token, body: { finLe: h.clock.now() + 1000 } });
    h.clock.advance(1000); await fire(h, deviceId);
    const st = h.device(deviceId).storage;
    assert.equal(st.map.size, 0); assert.equal(await st.getAlarm(), null);
  }
});

test('compteurs par adresse : effacés une minute après la fin de leur fenêtre', async () => {
  const { h } = await ready();
  const key = h.objKeys().find((k) => k.startsWith('lim:ip:'));
  assert.ok(key, 'compteur créé');
  const lim = h.objAt(key);
  assert.ok(lim.storage.map.size > 0 && (await lim.storage.getAlarm()) > h.clock.now());
  lim.storage.alarm = null; await lim.obj.alarm();
  assert.equal(lim.storage.map.size, 0);
});

test('journal : heures et codes seulement, jamais de jeton, d\'abonnement, d\'endpoint ni de clé', async () => {
  const { h, ua, token, deviceId } = await ready();
  const { lines } = await capture(async () => {
    const finLe = h.clock.now() + 2000;
    await call(h.env, 'POST', '/schedule', { token, body: { finLe } });
    h.clock.advance(2150); await fire(h, deviceId);            /* alarme déclenchée 150 ms en retard */
    await call(h.env, 'POST', '/schedule', { token, body: { finLe: h.clock.now() + 5000 } });
    await call(h.env, 'POST', '/cancel', { token, body: {} });
    h.clock.advance(91 * DAY); await fire(h, deviceId);        /* purge */
  });
  const evts = lines.map((l) => JSON.parse(l));
  const par = (n) => evts.filter((e) => e.evt === n);
  assert.equal(par('planifie').length, 2);
  assert.equal(par('planifie')[0].dansMs, 2000);
  assert.equal(par('alarme')[0].retardMs, 150);
  assert.equal(par('push')[0].statut, 201);
  assert.equal(par('push')[0].service, 'web.push.apple.com');
  assert.equal(typeof par('push')[0].dureeMs, 'number');
  assert.equal(par('annule').length, 1);
  assert.equal(par('purge').length, 1);
  const tout = lines.join('\n');
  const interdit = [token, deviceId, ua.subscription.endpoint, ua.subscription.keys.p256dh, ua.subscription.keys.auth, 'AbCdEf123', 'Bearer', 'vapid', JSON.parse(h.env.VAPID_PRIVATE_KEY).d, h.env.TOKEN_SECRET, 'Repos terminé', 'exercice'];
  for (const x of interdit) assert.ok(!tout.includes(x), 'le journal contient : ' + String(x).slice(0, 12));
  for (const e of evts) assert.ok(Object.keys(e).every((k) => /^(evt|finLe|recuLe|dansMs|declencheLe|retardMs|statut|reponduLe|dureeMs|depuisFinLeMs|service|avait|le|inactifJours)$/.test(k)), 'champ inattendu ' + Object.keys(e));
});
