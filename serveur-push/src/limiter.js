/* Limitation de débit à fenêtre fixe, persistante (stockage du Durable Object). */
export async function consume(storage, name, max, windowMs, now) {
  const w = await storage.get(name);
  if (!w || now - w.start >= windowMs || w.start > now) {
    await storage.put(name, { start: now, count: 1 });
    return { ok: true };
  }
  if (w.count >= max) return { ok: false, retryAfterMs: Math.max(1, w.start + windowMs - now) };
  w.count += 1;
  await storage.put(name, w);
  return { ok: true };
}

/* Un objet Limiter par clé (par exemple "ip:<hachage>" ou "global") : POST { max, windowMs } */
export class Limiter {
  constructor(state, env, opts = {}) {
    this.state = state;
    this.now = opts.now || Date.now;
  }
  async fetch(request) {
    let body;
    try { body = await request.json(); } catch (e) { return new Response('{"erreur":"requete_invalide"}', { status: 400 }); }
    const max = Number(body && body.max), windowMs = Number(body && body.windowMs);
    if (!(max >= 1) || !(windowMs >= 1000)) return new Response('{"erreur":"requete_invalide"}', { status: 400 });
    const r = await consume(this.state.storage, 'w', max, windowMs, this.now());
    return new Response(JSON.stringify(r), { status: 200, headers: { 'Content-Type': 'application/json' } });
  }
}
