"""v233 : « Bips en silencieux » du chrono WOD. WODs FICTIFS seulement ; données d'app fabriquées par
restore_commun. Site servi sur OVRYK_URL (127.0.0.1:8765 par défaut). Horloge simulée (page.clock).
Espions injectés : navigator.audioSession (présent ou absent), AudioContext (suspendu puis repris), création
d'éléments audio, URL blob, play et pause, navigator.vibrate, promesses rejetées non gérées.
Couvre : interrupteur visible pendant la préparation seulement, éteint par défaut ; éteint = aucun appel à
audioSession ni élément audio ; allumé = type 'playback' posé après la création et la reprise du contexte ;
remise à 'auto' sur tous les chemins de sortie (Terminer, Quitter, Fermer, cap, fin, interrupteur éteint),
Reprendre le repose ; choix gardé en mémoire dans la session de l'app, perdu au rechargement ; reprise après
rechargement : reposé au premier appui seulement ; repli par élément audio silencieux (WAV généré, URL blob,
loop, playsInline, non muet, play dans le geste, arrêt et URL révoquée à chaque sortie, une seule ressource
après 15 lancements, relance après une interruption, refus de play sans erreur) ; aucune vibration.
Usage : python3 test_wod_chrono_son.py   (serveur local lancé)"""
import json, os, sys
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import restore_commun as R
from restore_commun import check

CAT = 'ovryk.wodCatalog'
RUN = 'ovryk.wodRun'
S = 1000

def mv(m, q, u='reps', **k):
    d = {'mouvement': m, 'quantite': q, 'unite': u}; d.update(k); return d
WODS = {
    'amrap': {'id': 'w0001', 'categorie': 'wod', 'format': 'amrap', 'type': 'amrap', 'minutes': 3, 'creneaux': [mv('Burpee', 8), mv('Air squat', 12)]},
    'max': {'id': 'w0002', 'categorie': 'wod', 'format': 'amrap', 'type': 'horloge_max', 'horloge': 60, 'creneaux': [mv('Rameur (calories)', 'max', 'cal')]},
    'cap': {'id': 'w0003', 'categorie': 'wod', 'format': 'for_time', 'type': 'simple', 'cap': 60, 'creneaux': [mv('Burpee', 50)]},
}

ESPIONS = """
(() => {
  const mode = (() => { try { return localStorage.getItem('test.audioSession') || 'present'; } catch (e) { return 'present'; } })();
  window.__seq = []; window.__as = []; window.__audioCrees = 0; window.__urls = { crees: [], revoquees: [] };
  window.__play = []; window.__pause = 0; window.__vibrations = 0; window.__rejets = 0; window.__blobTypes = [];
  window.addEventListener('unhandledrejection', () => { window.__rejets++; });
  navigator.vibrate = function () { window.__vibrations++; return true; };
  class FauxCtx {
    constructor() { this.state = 'suspended'; this.currentTime = 0; this.destination = {}; window.__seq.push('ctx'); window.__ctx = this; }
    resume() { const c = this; const d = +(localStorage.getItem('test.repriseDelai') || 50);
      return new Promise(ok => setTimeout(() => { c.state = 'running'; window.__seq.push('resume'); ok(); }, d)); }
    createOscillator() { return { type: '', frequency: { value: 0 }, connect() {}, stop() {}, start() {} }; }
    createGain() { return { gain: { setValueAtTime() {}, exponentialRampToValueAtTime() {} }, connect() {} }; }
  }
  window.AudioContext = FauxCtx; window.webkitAudioContext = FauxCtx;
  if (mode === 'present') {
    let t = 'auto';
    const as = { get type() { return t; }, set type(v) { t = v; window.__as.push(v); window.__seq.push('type:' + v); } };
    Object.defineProperty(navigator, 'audioSession', { configurable: true, get: () => as });
  }
  const ce = Document.prototype.createElement;
  Document.prototype.createElement = function (n, o) { const e = ce.call(this, n, o); if (String(n).toLowerCase() === 'audio') window.__audioCrees++; return e; };
  const cou = URL.createObjectURL.bind(URL), rou = URL.revokeObjectURL.bind(URL);
  URL.createObjectURL = function (b) { const u = cou(b); window.__urls.crees.push(u); window.__blobTypes.push(b && b.type); return u; };
  URL.revokeObjectURL = function (u) { window.__urls.revoquees.push(u); return rou(u); };
  const pl = HTMLMediaElement.prototype.play, pa = HTMLMediaElement.prototype.pause;
  HTMLMediaElement.prototype.play = function () {
    window.__play.push({ geste: navigator.userActivation ? navigator.userActivation.isActive : null, loop: this.loop, muted: this.muted,
      playsInline: this.playsInline, src: this.src });
    window.__dernierAudio = this;
    if (localStorage.getItem('test.playRefus') === '1') return Promise.reject(new DOMException('refusé', 'NotAllowedError'));
    return pl.call(this);
  };
  HTMLMediaElement.prototype.pause = function () { window.__pause++; return pa.call(this); };
})();
"""

def poser_catalogue(page, w):
    page.evaluate("([k, v]) => localStorage.setItem(k, v)", [CAT, json.dumps({'version': 1, 'wods': [w]}, ensure_ascii=False)])
def ev(page, js): return page.evaluate(js)
def visible(page, sel): return page.is_visible(sel)
def run(page): v = page.evaluate("(k) => localStorage.getItem(k)", RUN); return json.loads(v) if v else None
def demarrer(page, w, recharger=True):
    poser_catalogue(page, w)
    if recharger: page.reload(); page.clock.run_for(400)
    page.click('.nav-btn[data-target="wod"]'); page.clock.run_for(300)
    page.click('#wod-cartes .wod-start'); page.clock.run_for(200)
def quitter(page):
    page.click('#wod-chrono-quitter'); page.clock.run_for(200)
    if visible(page, '#confirm-modal-overlay'): page.click('#confirm-modal-confirm'); page.clock.run_for(200)
def interrupteur(page): page.click('#wod-chrono-son'); page.clock.run_for(200)
def coche(page): return page.get_attribute('#wod-chrono-son', 'aria-checked')
def nouveau(b, mode='present'):
    ctx, page, errors = R.fresh(b, R.dataset('a', 2), clock=True, init_script=ESPIONS)
    page.set_viewport_size({'width': 390, 'height': 844})
    if mode != 'present':
        page.evaluate("(m) => localStorage.setItem('test.audioSession', m)", mode); page.reload(); page.clock.run_for(400)
    return ctx, page, errors

with sync_playwright() as p:
    b = p.chromium.launch()

    # ======== API présente ========
    ctx, page, errors = nouveau(b)
    try:
        # ---- interrupteur éteint : strictement v232 ----
        demarrer(page, WODS['max'])
        check(visible(page, '#wod-chrono-son-ligne') and coche(page) == 'false'
              and page.text_content('#wod-chrono-son-titre').strip() == 'Bips en silencieux'
              and 'Coupe ta musique' in page.text_content('#wod-chrono-son-ligne'),
              'préparation : interrupteur « Bips en silencieux », « Coupe ta musique », éteint par défaut')
        check(page.get_attribute('#wod-chrono-son', 'role') == 'switch', 'interrupteur annoncé comme un interrupteur (role switch)')
        page.clock.run_for(11 * S)
        check(not visible(page, '#wod-chrono-son-ligne'), 'interrupteur masqué après la préparation')
        page.clock.run_for(60 * S)
        check(page.text_content('#wod-chrono-phase').strip().lower() == 'terminé', 'éteint : WOD fini normalement')
        quitter(page)
        demarrer(page, WODS['amrap'])
        page.clock.run_for(15 * S); page.click('#wod-chrono-terminer'); page.clock.run_for(300)
        page.click('#wod-chrono-annuler'); page.clock.run_for(300); quitter(page)
        page.mouse.click(5, 5); page.clock.run_for(200)
        check(ev(page, '() => window.__as.length') == 0 and ev(page, '() => window.__audioCrees') == 0 and ev(page, '() => window.__urls.crees.length') == 0
              and ev(page, '() => window.__play.length') == 0,
              'éteint : aucun appel à audioSession, aucun élément audio, aucune URL, aucun play (Start, fin, Terminer, Reprendre, Quitter)')
        check(run(page) is None, 'éteint : clé du chrono effacée à Quitter')

        # ---- allumé pendant la préparation : 'playback' après la création et la reprise du contexte ----
        # page rechargée : le contexte est créé par Start, l'interrupteur est allumé avant la fin de sa reprise
        poser_catalogue(page, WODS['amrap'])
        ev(page, "() => localStorage.setItem('test.repriseDelai', '5000')")   # reprise du son lente : 5 s
        page.reload(); page.clock.run_for(400)
        page.click('.nav-btn[data-target="wod"]'); page.clock.run_for(300)
        page.click('#wod-cartes .wod-start'); page.clock.run_for(200); page.click('#wod-chrono-son'); page.clock.run_for(200)
        check(ev(page, '() => window.__as') == [] and ev(page, '() => window.__ctx.state') == 'suspended', 'allumé avant la fin de la reprise du son : type pas encore posé')
        page.clock.run_for(5200)
        ev(page, "() => localStorage.removeItem('test.repriseDelai')")
        seq = ev(page, '() => window.__seq')
        check(coche(page) == 'true' and ev(page, '() => window.__as') == ['playback'], 'allumé : type « playback » posé (%s)' % seq)
        check('type:playback' in seq and 'ctx' in seq and 'resume' in seq and seq.index('ctx') < seq.index('resume') < seq.index('type:playback'),
              'allumé : type posé seulement après la reprise du son (%s)' % seq)
        check(run(page).get('son') == 1 and ev(page, '() => window.__audioCrees') == 0, 'allumé : noté dans le chrono en cours, aucun élément audio quand l’API existe')
        page.clock.run_for(15 * S)
        page.click('#wod-chrono-terminer'); page.clock.run_for(300)
        check(ev(page, '() => window.__as') == ['playback', 'auto'], 'Terminer : remise à « auto »')
        page.click('#wod-chrono-annuler'); page.clock.run_for(300)
        check(ev(page, '() => window.__as') == ['playback', 'auto', 'playback'], 'Reprendre : « playback » reposé')
        quitter(page)
        check(ev(page, '() => window.__as') == ['playback', 'auto', 'playback', 'auto'], 'Quitter : remise à « auto »')

        # ---- choix gardé en mémoire : fin du WOD, puis Fermer ----
        ev(page, '() => { window.__as = []; }')
        demarrer(page, WODS['max'], recharger=False)
        check(coche(page) == 'true' and ev(page, '() => window.__as') == ['playback'], 'choix gardé dans la session : posé dès Start, sans toucher l’interrupteur')
        page.clock.run_for(75 * S)
        check(ev(page, '() => window.__as') == ['playback', 'auto'], 'fin du WOD : remise à « auto »')
        quitter(page)
        check(ev(page, '() => window.__as') == ['playback', 'auto'], 'Fermer après la fin : aucun appel de plus')
        # ---- cap ----
        ev(page, '() => { window.__as = []; }')
        demarrer(page, WODS['cap'], recharger=False)
        page.clock.run_for(75 * S)
        check(page.text_content('#wod-chrono-phase').strip().lower() == 'time cap atteint' and ev(page, '() => window.__as') == ['playback', 'auto'],
              'cap atteint : remise à « auto »')
        quitter(page)
        # ---- interrupteur éteint pendant la préparation ----
        ev(page, '() => { window.__as = []; }')
        demarrer(page, WODS['amrap'], recharger=False)
        interrupteur(page)
        check(coche(page) == 'false' and ev(page, '() => window.__as') == ['playback', 'auto'] and 'son' not in run(page),
              'interrupteur éteint en préparation : remise à « auto », retiré du chrono en cours')
        quitter(page)
        ev(page, '() => { window.__as = []; }')
        demarrer(page, WODS['max'], recharger=False)
        check(coche(page) == 'false' and ev(page, '() => window.__as') == [], 'choix éteint gardé : rien au Start suivant')
        quitter(page)

        # ---- rechargement : choix perdu pour l'app, reposé au premier appui pour le chrono en cours ----
        demarrer(page, WODS['amrap'], recharger=False)
        interrupteur(page); page.clock.run_for(20 * S)
        avant = R.ls(page)
        page.reload(); page.clock.run_for(600)
        check(visible(page, '#wod-chrono') and ev(page, '() => window.__as') == [] and R.ls(page) == avant,
              'rechargement : chrono repris, aucun appel à audioSession avant un appui, rien d’écrit')
        page.mouse.click(10, 300); page.clock.run_for(200)
        seq = ev(page, '() => window.__seq')
        check(ev(page, '() => window.__as') == ['playback'] and seq.index('resume') < seq.index('type:playback'),
              'premier appui après le rechargement : « playback » reposé après la reprise du son (%s)' % seq)
        page.mouse.click(10, 300); page.clock.run_for(200)
        check(ev(page, '() => window.__as') == ['playback'], 'appui suivant : rien de plus (type posé une fois par activation)')
        ev(page, "() => document.dispatchEvent(new Event('visibilitychange'))"); page.clock.run_for(200)
        check(ev(page, '() => window.__as') == ['playback', 'playback'], 'retour au premier plan : type reposé, sans remise à « auto »')
        quitter(page)
        check(ev(page, '() => window.__as')[-1] == 'auto', 'Quitter après la reprise : remise à « auto »')
        ev(page, '() => { window.__as = []; }')
        demarrer(page, WODS['max'], recharger=False)
        check(coche(page) == 'false' and ev(page, '() => window.__as') == [], 'après un rechargement : interrupteur éteint par défaut')
        quitter(page)
        check(ev(page, '() => window.__vibrations') == 0 and ev(page, '() => window.__rejets') == 0, 'API présente : aucune vibration, aucune promesse rejetée non gérée')
        check(not errors, 'API présente : aucune erreur JavaScript (%s)' % errors[:2])
    finally:
        ctx.close()

    # ======== API absente : repli par élément audio silencieux ========
    ctx, page, errors = nouveau(b, 'absent')
    try:
        check(ev(page, "() => !('audioSession' in navigator)"), 'repli : API absente dans ce contexte')
        demarrer(page, WODS['amrap'], recharger=False)
        check(ev(page, '() => window.__audioCrees') == 0, 'repli, éteint : aucun élément audio')
        interrupteur(page)
        pl = ev(page, '() => window.__play')
        check(ev(page, '() => window.__audioCrees') == 1 and len(pl) == 1, 'repli, allumé : un élément audio, un play')
        check(pl and pl[0]['geste'] is True and pl[0]['loop'] and not pl[0]['muted'] and pl[0]['playsInline'] and pl[0]['src'].startswith('blob:'),
              'repli : play dans le geste, en boucle, non muet, playsInline, source blob (%s)' % (pl[:1],))
        check(ev(page, '() => window.__blobTypes') == ['audio/wav'], 'repli : fichier WAV généré, aucune ressource externe')
        wav = ev(page, """async () => { const b = await (await fetch(window.__urls.crees[0])).arrayBuffer(); const o = new Uint8Array(b);
            const t = (a, n) => String.fromCharCode(...o.slice(a, a + n)); const u16 = a => o[a] | (o[a + 1] << 8); const u32 = a => (u16(a) + u16(a + 2) * 65536);
            return { riff: t(0, 4), wave: t(8, 4), fmt: t(12, 4), pcm: u16(20), canaux: u16(22), freq: u32(24), bits: u16(34), data: t(36, 4), n: u32(40), taille: o.length,
                     silence: o.slice(44).every(x => x === 128) }; }""")
        check(wav['riff'] == 'RIFF' and wav['wave'] == 'WAVE' and wav['fmt'] == 'fmt ' and wav['pcm'] == 1 and wav['canaux'] == 1 and wav['freq'] == 8000
              and wav['bits'] == 8 and wav['data'] == 'data' and wav['n'] == 4000 and wav['taille'] == 4044 and wav['silence'],
              'repli : WAV PCM 8 bits mono 8 kHz de 0,5 s, uniquement du silence (%s)' % wav)
        page.clock.run_for(15 * S)
        page.mouse.click(10, 300); page.clock.run_for(200)
        check(len(ev(page, '() => window.__play')) == 1, 'élément qui joue : un appui ne relance rien')
        ev(page, '() => HTMLMediaElement.prototype.pause.call(window.__dernierAudio)')   # interruption (appel, Siri)
        page.mouse.click(10, 300); page.clock.run_for(200)
        check(len(ev(page, '() => window.__play')) == 2, 'élément mis en pause par une interruption : relancé au premier appui')
        page.click('#wod-chrono-terminer'); page.clock.run_for(300)
        u = ev(page, '() => window.__urls')
        check(u['revoquees'] == u['crees'][:1] and ev(page, '() => window.__dernierAudio.paused && !window.__dernierAudio.getAttribute("src")'),
              'Terminer : élément arrêté, source retirée, URL révoquée')
        page.click('#wod-chrono-annuler'); page.clock.run_for(300)
        check(ev(page, '() => window.__audioCrees') == 2 and ev(page, '() => window.__play.slice(-1)[0].geste') is True, 'Reprendre : nouvel élément, play dans l’appui')
        quitter(page)
        u = ev(page, '() => window.__urls')
        check(sorted(u['revoquees']) == sorted(u['crees']) and len(u['crees']) == 2, 'Quitter : URL révoquée, aucune ressource laissée')
        # ---- 15 lancements, choix allumé gardé ----
        for i in range(15):
            demarrer(page, WODS['max'], recharger=False)
            page.clock.run_for(2 * S)
            quitter(page)
        u = ev(page, '() => window.__urls')
        check(len(u['crees']) == 17 and sorted(u['revoquees']) == sorted(u['crees']) and ev(page, '() => window.__audioCrees') == 17,
              '15 lancements : une ressource par lancement, toutes libérées (%d créées, %d révoquées)' % (len(u['crees']), len(u['revoquees'])))
        # ---- fin du WOD et cap ----
        n = len(ev(page, '() => window.__urls.revoquees'))
        demarrer(page, WODS['max'], recharger=False); page.clock.run_for(75 * S)
        check(len(ev(page, '() => window.__urls.revoquees')) == n + 1, 'repli : fin du WOD, URL révoquée')
        quitter(page)
        demarrer(page, WODS['cap'], recharger=False); page.clock.run_for(75 * S)
        check(len(ev(page, '() => window.__urls.revoquees')) == n + 2, 'repli : cap atteint, URL révoquée')
        quitter(page)
        # ---- play refusé : aucune erreur, un essai par appui ----
        ev(page, "() => localStorage.setItem('test.playRefus', '1')")
        demarrer(page, WODS['amrap'], recharger=False)
        k = len(ev(page, '() => window.__play'))
        page.mouse.click(10, 300); page.clock.run_for(200)
        page.mouse.click(10, 300); page.clock.run_for(200)
        check(len(ev(page, '() => window.__play')) == k + 2 and ev(page, '() => window.__rejets') == 0,
              'play refusé : aucune promesse rejetée non gérée, un nouvel essai par appui')
        quitter(page)
        ev(page, "() => localStorage.removeItem('test.playRefus')")
        check(ev(page, '() => window.__vibrations') == 0, 'repli : aucune vibration')
        check(not errors, 'repli : aucune erreur JavaScript (%s)' % errors[:2])
    finally:
        ctx.close()
    b.close()
R.done()
