import test from 'node:test';
import assert from 'node:assert/strict';
import { makeEnv, makeUserAgent, call, subscribe, ORIGIN, b64uEncode } from './helpers.js';
import { clearVapidCache } from '../src/webpush.js';
import { signToken } from '../src/token.js';

const MIN = 60 * 1000;
const DAY = 24 * 3600 * 1000;
/* l'alarme unique sert au repos ET à la purge d'inactivité : on lit ici seulement l'alarme de repos */
async function pending(h, deviceId) {
  const st = h.device(deviceId).storage;
  const a = await st.getAlarm();
  const actif = await st.get('actif');
  return a !== null && actif != null && a === actif + 90 * DAY ? null : a;
}

async function ready(opts) {
  clearVapidCache();
  const h = await makeEnv(opts);
  const ua = await makeUserAgent();
  const r = await subscribe(h, ua);
  assert.equal(r.status, 200, JSON.stringify(r.json));
  return { h, ua, token: r.json.token, deviceId: r.json.token.split('.')[0] };
}
const schedule = (h, token, finLe) => call(h.env, 'POST', '/schedule', { token, body: { finLe } });
const fire = (h, deviceId) => { const d = h.device(deviceId); d.storage.alarm = null; return d.obj.alarm(); };

test('santé : répond sans jeton, indique si les secrets sont configurés', async () => {
  const h = await makeEnv();
  const r = await call(h.env, 'GET', '/health', { origin: null });
  assert.equal(r.status, 200);
  assert.equal(r.json.ok, true);
  assert.equal(r.json.configure, true);
  const vide = await makeEnv({ env: { TOKEN_SECRET: undefined } });
  assert.equal((await call(vide.env, 'GET', '/health', { origin: null })).json.configure, false);
  assert.equal((await call(vide.env, 'POST', '/subscribe', { body: {} })).status, 503);
});

test('abonnement valide : jeton renvoyé, alarme programmée à finLe, push chiffré "Repos terminé" envoyé', async () => {
  const { h, ua, token, deviceId } = await ready();
  const finLe = h.clock.now() + 90 * 1000;
  const r = await schedule(h, token, finLe);
  assert.equal(r.status, 200);
  assert.equal(await pending(h, deviceId), finLe);
  assert.equal(h.push.requests.length, 0, 'rien n\'est envoyé avant l\'heure');
  h.clock.advance(90 * 1000);
  await fire(h, deviceId);
  assert.equal(h.push.requests.length, 1);
  const q = h.push.requests[0];
  assert.equal(q.url, ua.subscription.endpoint);
  assert.equal(q.headers['Content-Encoding'], 'aes128gcm');
  assert.equal(q.headers.Urgency, 'high');
  assert.ok(Number(q.headers.TTL) > 0 && Number(q.headers.TTL) <= 300);
  assert.ok(q.headers.Topic.length <= 32 && /^[A-Za-z0-9_-]+$/.test(q.headers.Topic));
  assert.match(q.headers.Authorization, /^vapid t=[\w-]+\.[\w-]+\.[\w-]+, k=[\w-]+$/);
  const clair = JSON.parse((await ua.decrypt(q.body)).text);
  assert.deepEqual(clair, { title: 'Repos terminé', body: 'C’est reparti pour la série suivante.', tag: 'ovryk-rest-timer' });
  const info = await call(h.env, 'GET', '/status', { token });
  assert.equal(info.json.alarme, null, 'alarme consommée');
});

test('le message est fixe : aucune donnée de l\'app n\'est transmise au service de push', async () => {
  const { h, ua, token, deviceId } = await ready();
  await call(h.env, 'POST', '/schedule', { token, body: { finLe: h.clock.now() + 1000, exercice: 'Back Squat', nom: 'Ruben' } });
  h.clock.advance(1000);
  await fire(h, deviceId);
  const texte = (await ua.decrypt(h.push.requests[0].body)).text;
  assert.ok(!/Squat|Ruben|exercice/.test(texte));
});

test('abonnement expiré (410 ou 404) : l\'appareil est oublié, plus d\'alarme, plus de nouvel essai', async () => {
  for (const statut of [410, 404]) {
    const { h, token, deviceId } = await ready();
    h.push.respond(statut);
    await schedule(h, token, h.clock.now() + 5000);
    h.clock.advance(5000);
    await fire(h, deviceId);
    assert.equal(h.push.requests.length, 1);
    assert.equal(await pending(h, deviceId), null);
    const st = await call(h.env, 'GET', '/status', { token });
    assert.equal(st.json.abonne, false, 'abonnement supprimé après ' + statut);
    const again = await schedule(h, token, h.clock.now() + 5000);
    assert.equal(again.status, 409, 'il faut se réabonner');
  }
});

test('alarme annulée : rien n\'est envoyé, même si l\'alarme se déclenche quand même', async () => {
  const { h, token, deviceId } = await ready();
  await schedule(h, token, h.clock.now() + 30000);
  const c = await call(h.env, 'POST', '/cancel', { token, body: {} });
  assert.equal(c.status, 200);
  assert.equal(c.json.annule, true);
  assert.equal(await pending(h, deviceId), null);
  h.clock.advance(30000);
  await fire(h, deviceId);                       /* livraison "au moins une fois" tardive */
  assert.equal(h.push.requests.length, 0);
});

test('reprogrammer remplace l\'alarme précédente (une seule alarme par appareil)', async () => {
  const { h, token, deviceId } = await ready();
  await schedule(h, token, h.clock.now() + 30000);
  const nouvelle = h.clock.now() + 120000;
  await schedule(h, token, nouvelle);
  assert.equal(await pending(h, deviceId), nouvelle);
  h.clock.advance(30000);
  await fire(h, deviceId);                       /* réveil avant l'heure : réarmé, rien d'envoyé */
  assert.equal(h.push.requests.length, 0);
  assert.equal(await pending(h, deviceId), nouvelle);
});

test('alarme trop lointaine (plus de 60 minutes) ou passée : refusée, rien programmé', async () => {
  const { h, token, deviceId } = await ready();
  const now = h.clock.now();
  const loin = await schedule(h, token, now + 60 * MIN + 1);
  assert.equal(loin.status, 400);
  assert.equal(loin.json.erreur, 'finLe_trop_lointain');
  assert.equal(await pending(h, deviceId), null);
  const limite = await schedule(h, token, now + 60 * MIN);
  assert.equal(limite.status, 200, 'exactement 60 minutes est accepté');
  await call(h.env, 'POST', '/cancel', { token, body: {} });
  for (const mauvais of [now - 1, now, 'demain', null, NaN, 1.5 + now, [now + 1000]]) {
    const r = await schedule(h, token, mauvais);
    assert.equal(r.status, 400, 'refusé : ' + JSON.stringify(mauvais));
  }
  assert.equal(await pending(h, deviceId), null);
});

test('jeton invalide : absent, mal formé, signé avec un autre secret, d\'un autre appareil', async () => {
  const { h, token } = await ready();
  const autre = await ready();
  const faux = await signToken(b64uEncode(crypto.getRandomValues(new Uint8Array(32))), token.split('.')[0]);
  const echange = token.split('.')[0] + '.' + autre.token.split('.')[1];
  for (const t of [undefined, '', 'abc', token + 'x', token.slice(0, -2), faux, echange, 'a'.repeat(22) + '.' + 'b'.repeat(43)]) {
    for (const [m, p] of [['POST', '/schedule'], ['POST', '/cancel'], ['DELETE', '/device'], ['GET', '/status']]) {
      const r = await call(h.env, m, p, { token: t, body: m === 'POST' ? { finLe: h.clock.now() + 1000 } : undefined });
      assert.equal(r.status, 401, m + ' ' + p + ' avec ' + String(t).slice(0, 12));
    }
  }
  assert.equal(h.deviceCount(), 1, 'un jeton faux ne crée aucun objet durable');
  /* le jeton d'un appareil n'agit que sur son propre appareil */
  await schedule(h, autre.token, autre.h.clock.now() + 5000);
  assert.equal(await pending(h, token.split('.')[0]), null);
});

test('origine interdite : refus sur toutes les routes, y compris la prévérification', async () => {
  const { h, token } = await ready();
  for (const origin of ['https://evil.example', 'https://ovrykapp.github.io.evil.example', 'http://ovrykapp.github.io', 'https://ovrykapp.github.io/', 'null', null]) {
    for (const [m, p] of [['POST', '/schedule'], ['POST', '/cancel'], ['POST', '/subscribe'], ['DELETE', '/device'], ['GET', '/public-key'], ['OPTIONS', '/schedule']]) {
      const r = await call(h.env, m, p, { origin, token, body: m === 'POST' ? { finLe: h.clock.now() + 1000 } : undefined });
      assert.equal(r.status, 403, m + ' ' + p + ' depuis ' + origin);
      assert.equal(r.headers.get('Access-Control-Allow-Origin'), null);
    }
  }
  assert.equal(await pending(h, token.split('.')[0]), null);
  const ok = await call(h.env, 'OPTIONS', '/schedule', {});
  assert.equal(ok.status, 204);
  assert.equal(ok.headers.get('Access-Control-Allow-Origin'), ORIGIN);
  assert.match(ok.headers.get('Access-Control-Allow-Headers'), /Authorization/);
  const get = await call(h.env, 'GET', '/status', { token });
  assert.equal(get.headers.get('Access-Control-Allow-Origin'), ORIGIN);
});

test('débit excessif par appareil : 429 avec Retry-After, puis reprise après la fenêtre', async () => {
  const { h, token } = await ready();
  let refuse = null;
  for (let i = 0; i < 40 && !refuse; i++) {
    const r = await call(h.env, 'GET', '/status', { token });
    if (r.status === 429) refuse = r;
  }
  assert.ok(refuse, 'limite atteinte');
  assert.ok(Number(refuse.headers.get('Retry-After')) >= 1);
  assert.equal(refuse.json.erreur, 'trop_de_requetes');
  h.clock.advance(61 * 1000);
  assert.equal((await call(h.env, 'GET', '/status', { token })).status, 200);
});

test('débit excessif sur les abonnements : par adresse, puis global', async () => {
  clearVapidCache();
  const h = await makeEnv();
  const ua = await makeUserAgent();
  let dernier;
  for (let i = 0; i < 11; i++) dernier = await subscribe(h, ua, { ip: '198.51.100.9' });
  assert.equal(dernier.status, 429, 'la 11e demande de la même adresse est refusée');
  assert.equal((await subscribe(h, ua, { ip: '198.51.100.10' })).status, 200, 'une autre adresse passe');
  let refus = 0;
  for (let i = 0; i < 120; i++) {
    const r = await subscribe(h, ua, { ip: '10.0.' + (i >> 8) + '.' + (i & 255) });
    if (r.status === 429) refus++;
  }
  assert.ok(refus > 0, 'plafond global journalier');
});

test('abonnement refusé : service de push inconnu, clés invalides, corps trop gros, JSON invalide', async () => {
  clearVapidCache();
  const h = await makeEnv();
  const bon = (await makeUserAgent()).subscription;
  const essais = [
    [{ subscription: { ...bon, endpoint: 'https://interne.exemple/push' } }, 'service_push_inconnu'],
    [{ subscription: { ...bon, endpoint: 'http://web.push.apple.com/x' } }, 'endpoint_invalide'],
    [{ subscription: { ...bon, endpoint: 'https://web.push.apple.com.evil.example/x' } }, 'service_push_inconnu'],
    [{ subscription: { ...bon, endpoint: 'https://user:pw@web.push.apple.com/x' } }, 'endpoint_invalide'],
    [{ subscription: { ...bon, endpoint: 'https://127.0.0.1/x' } }, 'service_push_inconnu'],
    [{ subscription: { ...bon, keys: { ...bon.keys, auth: 'court' } } }, 'cles_invalides'],
    [{ subscription: { ...bon, keys: { ...bon.keys, p256dh: b64uEncode(new Uint8Array(65).fill(4)) } } }, 'cles_invalides'],
    [{ subscription: { endpoint: bon.endpoint } }, 'cles_absentes'],
    [{}, 'abonnement_absent'],
    [{ subscription: { ...bon, junk: 'x'.repeat(5000) } }, 'corps_trop_gros']
  ];
  for (const [body, raison] of essais) {
    const r = await call(h.env, 'POST', '/subscribe', { body, ip: '203.0.113.' + Math.floor(Math.random() * 200) });
    assert.equal(r.status, 400, raison);
    assert.equal(r.json.erreur, raison);
  }
  assert.equal((await call(h.env, 'POST', '/subscribe', { body: '{pas du json' })).json.erreur, 'json_invalide');
  assert.equal(h.deviceCount(), 0);
});

test('services de push acceptés : Apple, Firefox, Chrome, Windows', async () => {
  clearVapidCache();
  const h = await makeEnv();
  let n = 0;
  for (const ep of ['https://web.push.apple.com/Q1', 'https://fcm.googleapis.com/fcm/send/abc', 'https://updates.push.services.mozilla.com/wpush/v2/abc', 'https://par01.notify.windows.com/?token=x']) {
    const r = await subscribe(h, await makeUserAgent(ep), { ip: '192.0.2.' + (++n) });
    assert.equal(r.status, 200, ep);
  }
});

test('renouvellement : même jeton, abonnement mis à jour, alarme conservée', async () => {
  const { h, token, deviceId } = await ready();
  await schedule(h, token, h.clock.now() + 20000);
  const ua2 = await makeUserAgent('https://web.push.apple.com/Nouveau');
  const r = await call(h.env, 'POST', '/subscribe', { token, body: { subscription: ua2.subscription } });
  assert.equal(r.status, 200);
  assert.equal(r.json.token, token);
  assert.equal(h.deviceCount(), 1);
  h.clock.advance(20000);
  await fire(h, deviceId);
  assert.equal(h.push.requests[0].url, 'https://web.push.apple.com/Nouveau');
  const faux = await call(h.env, 'POST', '/subscribe', { token: token + 'x', body: { subscription: ua2.subscription } });
  assert.equal(faux.status, 401);
});

test('suppression de l\'appareil : abonnement et alarme effacés', async () => {
  const { h, token, deviceId } = await ready();
  await schedule(h, token, h.clock.now() + 20000);
  assert.equal((await call(h.env, 'DELETE', '/device', { token })).status, 200);
  assert.equal(await pending(h, deviceId), null);
  h.clock.advance(20000);
  await fire(h, deviceId);
  assert.equal(h.push.requests.length, 0);
});

test('panne passagère du service de push : au plus 2 nouveaux essais, puis abandon', async () => {
  const { h, token, deviceId } = await ready();
  h.push.respond(503, 503, 503, 503);
  await schedule(h, token, h.clock.now() + 1000);
  h.clock.advance(1000);
  await fire(h, deviceId);
  assert.notEqual(await pending(h, deviceId), null, 'nouvel essai programmé');
  h.clock.advance(3000); await fire(h, deviceId);
  h.clock.advance(3000); await fire(h, deviceId);
  assert.equal(h.push.requests.length, 3);
  assert.equal(await pending(h, deviceId), null, 'abandon, pas de notification périmée');
});

test('panne puis succès : la notification part au deuxième essai', async () => {
  const { h, token, deviceId } = await ready();
  h.push.respond(500, 201);
  await schedule(h, token, h.clock.now() + 1000);
  h.clock.advance(1000); await fire(h, deviceId);
  h.clock.advance(3000); await fire(h, deviceId);
  assert.equal(h.push.requests.length, 2);
  assert.equal(await pending(h, deviceId), null);
});

test('alarme livrée très en retard (plus de 2 minutes) : aucune notification périmée', async () => {
  const { h, token, deviceId } = await ready();
  await schedule(h, token, h.clock.now() + 1000);
  h.clock.advance(1000 + 3 * MIN);
  await fire(h, deviceId);
  assert.equal(h.push.requests.length, 0);
});

test('réseau coupé : traité comme une panne passagère, jamais d\'exception qui relancerait l\'alarme en boucle', async () => {
  const { h, token, deviceId } = await ready();
  h.push.fail = true;
  await schedule(h, token, h.clock.now() + 1000);
  h.clock.advance(1000);
  await assert.doesNotReject(fire(h, deviceId));
});

test('erreur interne : réponse neutre, sans détail', async () => {
  const h = await makeEnv({ env: { VAPID_PRIVATE_KEY: '{"kty":"EC"}' } });
  const r = await call(h.env, 'GET', '/public-key');
  assert.equal(r.status, 500);
  assert.deepEqual(r.json, { erreur: 'interne' });
});

test('clé publique exposée = celle de la clé privée VAPID', async () => {
  const { h } = await ready();
  const r = await call(h.env, 'GET', '/public-key');
  assert.equal(r.status, 200);
  const raw = Buffer.from(r.json.cle, 'base64url');
  assert.equal(raw.length, 65);
  assert.equal(raw[0], 4);
  assert.equal(JSON.stringify(r.json).includes(JSON.parse(h.env.VAPID_PRIVATE_KEY).d), false);
});
