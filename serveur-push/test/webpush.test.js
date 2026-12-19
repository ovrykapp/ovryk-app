import test from 'node:test';
import assert from 'node:assert/strict';
import { encryptPayload, importVapidKeys, vapidAuthorization, clearVapidCache } from '../src/webpush.js';
import { b64uDecode, b64uEncode } from '../src/b64.js';
import { makeVapid } from './helpers.js';

/* vecteur de l'annexe A du RFC 8291 */
const clean = (s) => s.replace(/\s+/g, '');
const V = {
  plaintext: 'V2hlbiBJIGdyb3cgdXAsIEkgd2FudCB0byBiZSBhIHdhdGVybWVsb24',
  asPublic: clean('BP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIg Dll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A8'),
  asPrivate: 'yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw',
  uaPublic: clean('BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcx aOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4'),
  salt: 'DGv6ra1nlYgDCS1FRnbzlw',
  auth: 'BTBZMqHH6r4Tts7J_aSIgg',
  header: clean('DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z 9KsN6nGRTbVYI_c7VJSPQTBtkgcy27ml mlMoZIIgDll6e3vCYLocInmYWAmS6Tlz AC8wEqKK6PBru3jl7A8'),
  cipher: clean('8pfeW0KbunFT06SuDKoJH9Ql87S1QUrd irN6GcG7sFz1y1sqLgVi1VhjVkHsUoEs bI_0LpXMuGvnzQ')
};

test('chiffrement : vecteur officiel du RFC 8291 (annexe A), octet pour octet', async () => {
  const pub = b64uDecode(V.asPublic);
  const privateKey = await crypto.subtle.importKey('jwk', { kty: 'EC', crv: 'P-256', d: V.asPrivate, x: b64uEncode(pub.slice(1, 33)), y: b64uEncode(pub.slice(33, 65)) }, { name: 'ECDH', namedCurve: 'P-256' }, true, ['deriveBits']);
  const publicKey = await crypto.subtle.importKey('raw', pub, { name: 'ECDH', namedCurve: 'P-256' }, true, []);
  const out = await encryptPayload({
    uaPublic: b64uDecode(V.uaPublic), authSecret: b64uDecode(V.auth), plaintext: b64uDecode(V.plaintext),
    salt: b64uDecode(V.salt), asKeys: { privateKey, publicKey }
  });
  assert.equal(b64uEncode(out.slice(0, 86)), V.header, 'en-tête de 86 octets');
  assert.equal(b64uEncode(out.slice(86)), V.cipher, 'texte chiffré');
  assert.equal(out.length, 86 + b64uDecode(V.cipher).length);
});

test('jeton VAPID : signature ES256 valide, aud, exp au plus 1 jour, sub URL, clé publique dans l\'en-tête', async () => {
  clearVapidCache();
  const v = await makeVapid();
  const keys = await importVapidKeys(v.jwkText);
  const now = Date.now();
  const h = await vapidAuthorization({ audience: 'https://web.push.apple.com', subject: 'https://ovrykapp.github.io/ovryk-app/', keys, now });
  const m = /^vapid t=([\w-]+)\.([\w-]+)\.([\w-]+), k=([\w-]+)$/.exec(h);
  assert.ok(m, 'format "vapid t=..., k=..."');
  const claims = JSON.parse(new TextDecoder().decode(b64uDecode(m[2])));
  assert.equal(claims.aud, 'https://web.push.apple.com');
  assert.equal(claims.sub, 'https://ovrykapp.github.io/ovryk-app/');
  assert.ok(claims.exp * 1000 > now && claims.exp * 1000 - now <= 24 * 3600 * 1000, 'exp dans le futur et au plus un jour');
  assert.equal(JSON.parse(new TextDecoder().decode(b64uDecode(m[1]))).alg, 'ES256');
  assert.equal(b64uDecode(m[3]).length, 64, 'signature brute r||s');
  assert.equal(m[4], keys.publicB64);
  assert.equal(b64uDecode(m[4]).length, 65);
  const ok = await crypto.subtle.verify({ name: 'ECDSA', hash: 'SHA-256' }, v.publicKey, b64uDecode(m[3]), new TextEncoder().encode(m[1] + '.' + m[2]));
  assert.ok(ok, 'la signature se vérifie avec la clé publique');
});

test('jeton VAPID : réutilisé pendant des heures (Apple : pas plus d\'un renouvellement par heure), renouvelé ensuite', async () => {
  clearVapidCache();
  const keys = await importVapidKeys((await makeVapid()).jwkText);
  const args = { audience: 'https://web.push.apple.com', subject: 'https://ovrykapp.github.io/ovryk-app/', keys };
  const t0 = 1800000000000;
  const a = await vapidAuthorization({ ...args, now: t0 });
  assert.equal(await vapidAuthorization({ ...args, now: t0 + 30 * 60 * 1000 }), a);
  assert.equal(await vapidAuthorization({ ...args, now: t0 + 5 * 3600 * 1000 }), a);
  assert.notEqual(await vapidAuthorization({ ...args, now: t0 + 7 * 3600 * 1000 }), a);
});

test('jeton VAPID : sub invalide refusé (ni URL https ni mailto:)', async () => {
  const keys = await importVapidKeys((await makeVapid()).jwkText);
  await assert.rejects(vapidAuthorization({ audience: 'https://web.push.apple.com', subject: 'moi@exemple.fr', keys, now: Date.now() }));
  await assert.rejects(vapidAuthorization({ audience: 'https://web.push.apple.com', subject: '', keys, now: Date.now() }));
  await assert.doesNotReject(vapidAuthorization({ audience: 'https://web.push.apple.com', subject: 'mailto:moi@exemple.fr', keys, now: Date.now() }));
});

test('clé VAPID invalide refusée', async () => {
  await assert.rejects(importVapidKeys('{"kty":"RSA"}'));
  await assert.rejects(importVapidKeys('pas du json'));
});
