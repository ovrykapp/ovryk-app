/* Un Durable Object par appareil : l'abonnement push, une seule alarme (setAlarm) à l'heure finLe, et le
   dernier résultat d'envoi. Atteignable seulement par le Worker, qui a vérifié le jeton. */
import { consume } from './limiter.js';
import { importVapidKeys, sendWebPush } from './webpush.js';
import { MAX_ALARM_MS, NOTIFICATION, DEVICE_LIMITS, RETRY, STALE_ALARM_MS, INACTIVE_PURGE_MS, ACTIVITY_REFRESH_MS } from './config.js';

const JSON_HEADERS = { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' };
function reply(status, body, extra) { return new Response(JSON.stringify(body), { status, headers: Object.assign({}, JSON_HEADERS, extra || {}) }); }

/* journal minimal (wrangler tail) : heures et codes seulement. Jamais de jeton, d'identifiant d'appareil,
   d'abonnement, d'endpoint complet, de clé ni de donnée de séance. */
function log(evt, fields) { console.log(JSON.stringify(Object.assign({ evt: evt }, fields))); }

let keysCache = null;
async function vapidKeys(env) {
  const text = env.VAPID_PRIVATE_KEY;
  if (!keysCache || keysCache.text !== text) keysCache = { text, keys: await importVapidKeys(text) };
  return keysCache.keys;
}

export class Device {
  /* opts (tests seulement) : now, fetch (faux service de push) */
  constructor(state, env, opts = {}) {
    this.state = state;
    this.env = env;
    this.now = opts.now || Date.now;
    this.pushFetch = opts.fetch || ((...a) => fetch(...a));
  }

  async fetch(request) {
    const path = new URL(request.url).pathname;
    const storage = this.state.storage;
    const now = this.now();
    /* débit par appareil : 20 appels par minute, 1000 par jour */
    const m = await consume(storage, 'rl:min', DEVICE_LIMITS.perMinute, 60 * 1000, now);
    const d = m.ok ? await consume(storage, 'rl:jour', DEVICE_LIMITS.perDay, 24 * 3600 * 1000, now) : m;
    if (!d.ok) return reply(429, { erreur: 'trop_de_requetes' }, { 'Retry-After': String(Math.ceil(d.retryAfterMs / 1000)) });

    await this.touch(storage, now);

    if (path === '/subscribe') return this.subscribe(request, storage, now);
    if (path === '/schedule') return this.schedule(request, storage, now);
    if (path === '/cancel') return this.cancel(storage, now);
    if (path === '/delete') return this.remove(storage, now);
    if (path === '/info') return this.info(storage, now);
    return reply(404, { erreur: 'introuvable' });
  }

  /* dernière activité (une écriture par jour au plus) ; l'alarme unique sert au repos ET à la purge à 90 jours */
  async touch(storage, now) {
    const last = await storage.get('actif');
    if (last == null || now - last >= ACTIVITY_REFRESH_MS) {
      await storage.put('actif', now);
      if ((await storage.get('finLe')) == null) await this.armNext(storage, now);   /* sinon l'alarme sert déjà au repos en cours */
    }
  }
  async armNext(storage, now) {
    const finLe = await storage.get('finLe');
    const actif = (await storage.get('actif')) ?? now;
    const purge = actif + INACTIVE_PURGE_MS;
    await storage.setAlarm(finLe != null ? Math.min(finLe, purge) : purge);
  }

  async subscribe(request, storage, now) {
    const body = await request.json();           /* déjà validé par le Worker */
    await storage.put('sub', body.subscription);
    if (await storage.get('cree') == null) await storage.put('cree', now);
    await this.armNext(storage, now);
    return reply(200, { ok: true, serveurMaintenant: now });
  }

  async schedule(request, storage, now) {
    if (await storage.get('sub') == null) return reply(409, { erreur: 'pas_d_abonnement' });
    let body;
    try { body = await request.json(); } catch (e) { return reply(400, { erreur: 'requete_invalide' }); }
    const finLe = body && body.finLe;
    if (typeof finLe !== 'number' || !Number.isFinite(finLe) || Math.floor(finLe) !== finLe) return reply(400, { erreur: 'finLe_invalide' });
    if (finLe <= now) return reply(400, { erreur: 'finLe_passe', serveurMaintenant: now });
    if (finLe - now > MAX_ALARM_MS) return reply(400, { erreur: 'finLe_trop_lointain', maxMs: MAX_ALARM_MS, serveurMaintenant: now });
    await storage.put('finLe', finLe);
    await storage.put('tentatives', 0);
    await storage.setAlarm(finLe);                /* remplace l'alarme précédente (la purge est réarmée après l'envoi) */
    log('planifie', { finLe: finLe, recuLe: now, dansMs: finLe - now });
    return reply(200, { ok: true, finLe, serveurMaintenant: now });
  }

  async cancel(storage, now) {
    const had = (await storage.get('finLe')) != null;
    await storage.delete('finLe');
    await this.armNext(storage, now);             /* il ne reste que la purge d'inactivité */
    log('annule', { avait: had, le: now });
    return reply(200, { ok: true, annule: had, serveurMaintenant: now });
  }

  async remove(storage, now) {
    await storage.deleteAlarm();
    await storage.deleteAll();
    return reply(200, { ok: true, serveurMaintenant: now });
  }

  async info(storage, now) {
    return reply(200, {
      abonne: (await storage.get('sub')) != null,
      alarme: (await storage.get('finLe')) ?? null,
      dernier: (await storage.get('dernier')) ?? null,
      serveurMaintenant: now
    });
  }

  /* appelé par Cloudflare (au moins une fois) : à l'heure finLe (envoi du push) ou à l'échéance de la purge */
  async alarm() {
    const storage = this.state.storage;
    const now = this.now();
    const sub = await storage.get('sub');
    const finLe = await storage.get('finLe');
    if (sub == null || finLe == null) {                           /* pas de repos en attente : purge d'inactivité ou alarme annulée */
      const actif = await storage.get('actif');
      if (actif != null && now >= actif + INACTIVE_PURGE_MS) {
        log('purge', { inactifJours: Math.floor((now - actif) / 86400000) });
        await storage.deleteAlarm();
        await storage.deleteAll();
        return;
      }
      if (sub != null || actif != null) await this.armNext(storage, now);
      return;
    }
    if (now < finLe - 1000) { await storage.setAlarm(finLe); return; }      /* réveil trop tôt : on réarme */
    log('alarme', { finLe: finLe, declencheLe: now, retardMs: now - finLe });
    if (now - finLe > STALE_ALARM_MS) {                           /* trop tard pour être utile */
      await storage.delete('finLe');
      await storage.put('dernier', { statut: 'perime', le: now });
      await this.armNext(storage, now);
      return;
    }
    let status = 0;
    const t0 = this.now();
    let hote = '';
    try { hote = new URL(sub.endpoint).hostname; } catch (e) { hote = ''; }
    try {
      const res = await sendWebPush({
        subscription: sub,
        payload: JSON.stringify(NOTIFICATION),
        keys: await vapidKeys(this.env),
        subject: this.env.VAPID_SUBJECT,
        fetchImpl: this.pushFetch,
        now
      });
      status = res.status;
    } catch (e) {
      status = 0;                                                  /* réseau, délai dépassé ou configuration */
    }
    const t1 = this.now();
    log('push', { statut: status, reponduLe: t1, dureeMs: t1 - t0, depuisFinLeMs: t1 - finLe, service: hote });   /* nom d'hôte seulement */
    if (status >= 200 && status < 300) {
      await storage.delete('finLe');
      await storage.put('dernier', { statut: status, le: now });
      await this.armNext(storage, now);
      return;
    }
    if (status === 404 || status === 410) {                        /* abonnement expiré : on oublie l'appareil */
      await storage.deleteAlarm();
      await storage.deleteAll();
      return;
    }
    const tentatives = (await storage.get('tentatives')) || 0;
    if ((status === 0 || status === 429 || status >= 500) && tentatives < RETRY.max && now - finLe < RETRY.maxLateMs) {
      await storage.put('tentatives', tentatives + 1);
      await storage.setAlarm(now + RETRY.delayMs);
      return;
    }
    await storage.delete('finLe');
    await storage.put('dernier', { statut: status, le: now });
    await this.armNext(storage, now);
  }
}
