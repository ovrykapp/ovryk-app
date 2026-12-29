"""Lot 22, B-2 : écran du chrono WOD. WODs FICTIFS seulement (inventés ici, mouvements de la bibliothèque) ;
données d'app fabriquées par restore_commun. Site servi sur OVRYK_URL (127.0.0.1:8765 par défaut).
Horloge simulée (page.clock) ; AudioContext, Wake Lock et navigator.vibrate remplacés par des espions.
Couvre : Start sur chaque carte, message au Start, une écriture de ovryk.wodRun au Start et à chaque appui,
v235 (bips retirés) : aucun AudioContext créé ni repris, aucun oscillateur, aucune vibration, dans chaque format,
au Start, aux appuis, à la reprise et au retour au premier plan, même avec un AudioContext déjà présent ;
repos entre les rounds et jamais après le dernier, arrêt au cap, Terminer, annulation, pause, repère visuel
renforcé (3 dernières secondes : couleur, cadre, chiffres qui battent ; nouvelle phase pendant 2 s ; 390 et
375 px), écran allumé (accordé, refusé, absent, relâché puis redemandé), reprise après rechargement,
chrono périmé ou d'un autre WOD ignoré sans écriture, Start refusé pendant un repos de séance, Quitter et Fermer,
clé absente de l'export et effacée à la réinitialisation, 390 et 375 px, aucune erreur JavaScript.
Usage : python3 test_wod_chrono_ecran.py   (serveur local lancé)"""
import json, os, sys, tempfile
from pathlib import Path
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
    'roundsRepos': {'id': 'w0001', 'categorie': 'wod', 'format': 'for_time', 'type': 'rounds', 'rounds': 3, 'repos': 60, 'creneaux': [mv('Pompe', 10), mv('Sit-up', 15)]},
    'simple': {'id': 'w0002', 'categorie': 'wod', 'format': 'for_time', 'type': 'simple', 'creneaux': [mv('Burpee', 30), mv('Air squat', 40)]},
    'amrap': {'id': 'w0003', 'categorie': 'wod', 'format': 'amrap', 'type': 'amrap', 'minutes': 3, 'rounds': 2, 'repos': 60, 'creneaux': [mv('Box jump', 8), mv('Sit-up', 12)]},
    'max': {'id': 'w0004', 'categorie': 'wod', 'format': 'amrap', 'type': 'horloge_max', 'horloge': 120, 'creneaux': [mv('Rameur (calories)', 'max', 'cal')]},
    'emom': {'id': 'w0005', 'categorie': 'wod', 'format': 'emom', 'type': 'stations_max', 'minutes': 6, 'rounds': 2, 'repos': 60,
             'creneaux': [mv('Jumping jack', 60, 's', station=0), mv('Mountain climber', 60, 's', station=1), mv('Corde à sauter', 60, 's', station=2)]},
    'intervalles': {'id': 'w0006', 'categorie': 'wod', 'format': 'every_x', 'type': 'intervalles', 'intervalle': 90, 'rounds': 3, 'repos': 60, 'creneaux': [mv('Rameur', 250, 'm'), mv('Pompe', 10)]},
    'fenetres': {'id': 'w0007', 'categorie': 'wod', 'format': 'every_x', 'type': 'fenetres', 'creneaux': [mv('Burpee', 10), mv('Planche', 45, 's'), {'repos': 30}, mv('Sit-up', 'max')]},
    'echelle': {'id': 'w0008', 'categorie': 'wod', 'format': 'for_time', 'type': 'echelle', 'echelle': [9, 6, 3], 'creneaux': [mv('Thruster', 'echelle', kg=43), mv('Traction', 'echelle')]},
}

ESPIONS = """
(() => {
  const mode = (() => { try { return localStorage.getItem('test.wakeLock') || 'ok'; } catch (e) { return 'ok'; } })();
  window.__bips = []; window.__vibrations = 0; window.__wl = { demandes: 0, sentinelles: [] }; window.__vis = 'visible';
  navigator.vibrate = function () { window.__vibrations++; return true; };
  Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => window.__vis });
  /* faux AudioContext pilotable : état de départ window.__etatAudio (running par défaut), reprise immédiate ou
     après window.__repriseDelai ms ; chaque start() est noté avec l'état du contexte à cet instant */
  window.__etatAudio = 'running'; window.__repriseDelai = 0; window.__reprises = 0; window.__ctxCrees = 0;
  class FauxCtx {
    constructor() { window.__ctxCrees++; this.state = window.__etatAudio; this.currentTime = 0; this.destination = {}; window.__ctx = this; }
    resume() { window.__reprises++; const c = this;
      return new Promise(ok => { const fin = () => { c.state = 'running'; ok(); }; if (window.__repriseDelai > 0) setTimeout(fin, window.__repriseDelai); else fin(); }); }
    createOscillator() { const ctx = this; const o = { type: '', frequency: { value: 0 }, connect() {}, stop() {},
      start(t) { window.__bips.push({ at: Date.now() + Math.round(t * 1000), f: o.frequency.value, etat: ctx.state }); } }; return o; }
    createGain() { return { gain: { setValueAtTime() {}, exponentialRampToValueAtTime() {} }, connect() {} }; }
  }
  window.AudioContext = FauxCtx; window.webkitAudioContext = FauxCtx;
  const wl = mode === 'absent' ? undefined : { request() {
    window.__wl.demandes++;
    if (mode === 'refus') return Promise.reject(new Error('refusé'));
    const ecouteurs = []; const s = { released: false, addEventListener(t, f) { if (t === 'release') ecouteurs.push(f); },
      release() { s.released = true; ecouteurs.forEach(f => f()); return Promise.resolve(); } };
    window.__wl.sentinelles.push(s); return Promise.resolve(s); } };
  Object.defineProperty(navigator, 'wakeLock', { configurable: true, get: () => wl });
  /* la transition de couleur suit le temps réel, pas l'horloge simulée : coupée pour lire la couleur finale */
  document.addEventListener('DOMContentLoaded', () => { const st = document.createElement('style'); st.textContent = '#wod-chrono { transition: none !important; }'; document.head.appendChild(st); });
})();
"""

def poser_catalogue(page, w):
    page.evaluate("([k, v]) => localStorage.setItem(k, v)", [CAT, json.dumps({'version': 1, 'wods': [w]}, ensure_ascii=False)])
def ouvrir_wod(page):
    page.click('.nav-btn[data-target="wod"]'); page.clock.run_for(300)
def visible(page, sel): return page.is_visible(sel)
def texte(page, sel): return (page.text_content(sel) or '').strip() if page.is_visible(sel) else ''   # textContent : sans les majuscules du CSS
def run(page): v = page.evaluate("(k) => localStorage.getItem(k)", RUN); return json.loads(v) if v else None
def audio(page): return page.evaluate("() => ({ crees: window.__ctxCrees, reprises: window.__reprises, oscillateurs: window.__bips.length, vibrations: window.__vibrations })")
def plan(page, w): return page.evaluate("(w) => { const p = window.OVRYK_WOD_CHRONO.construirePhases(w); return { limite: p.limite, phases: p.phases.map(x => [x.type, x.duree]) }; }", w)
def demarrer(page, w):
    poser_catalogue(page, w); page.reload(); page.clock.run_for(400); ouvrir_wod(page)
    page.evaluate("() => { window.__bips = []; window.__vibrations = 0; window.__ctxCrees = 0; window.__reprises = 0; }")
    page.click('#wod-cartes .wod-start'); page.clock.run_for(50)
def sans_son(page, nom):
    # v235 : le chrono WOD ne touche à aucun AudioContext (ni création, ni reprise, ni oscillateur) et ne vibre pas
    a = audio(page)
    check(a == {'crees': 0, 'reprises': 0, 'oscillateurs': 0, 'vibrations': 0}, '%s : aucun son, aucun AudioContext créé ni repris, aucune vibration (%s)' % (nom, a))
def fond(page): return page.evaluate("() => { const c = getComputedStyle(document.getElementById('wod-chrono')); return c.backgroundColor + ' | ' + c.boxShadow; }")
def opaque(page): return page.evaluate("() => { const c = getComputedStyle(document.getElementById('wod-chrono')).backgroundImage + getComputedStyle(document.getElementById('wod-chrono')).backgroundColor; return c; }")

with sync_playwright() as p:
    b = p.chromium.launch()
    d = R.dataset('a', 2)
    ctx, page, errors = R.fresh(b, d, clock=True, init_script=ESPIONS)
    page.set_viewport_size({'width': 390, 'height': 844})
    try:
        # ---- carte : bouton Start ; ouvrir l'onglet n'écrit rien ----
        poser_catalogue(page, WODS['simple']); page.reload(); page.clock.run_for(400)
        avant = R.ls(page); ouvrir_wod(page)
        check(R.ls(page) == avant, 'ouvrir l’onglet WOD n’écrit rien')
        check(page.eval_on_selector_all('#wod-cartes .wod-start', 'e => e.map(x => x.textContent.trim())') == ['Start'], 'chaque carte a un bouton Start')
        cap_carte = page.inner_text('#wod-cartes .wod-temps span')
        check(cap_carte == 'Time cap : %d min' % (plan(page, WODS['simple'])['limite'] // 60), 'time cap de la carte égal à la limite du chrono (%s)' % cap_carte)

        # ---- Start : message, écriture, préparation ----
        page.evaluate("() => { window.__ctxCrees = 0; window.__reprises = 0; window.__bips = []; window.__vibrations = 0; }")
        page.evaluate("""() => { window.__ecrituresRun = 0; const o = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) {
            if (k === 'ovryk.wodRun') window.__ecrituresRun++; return o.call(this, k, v); }; }""")
        ecr = lambda: page.evaluate('() => window.__ecrituresRun')
        page.click('#wod-cartes .wod-start'); page.clock.run_for(50)
        check(visible(page, '#wod-chrono'), 'Start : écran du chrono ouvert')
        check(texte(page, '#wod-chrono-avis') == 'Ne verrouille pas l’écran.', 'Start : message « Ne verrouille pas l’écran. » seul, plus de mention de la sonnerie (%s)' % texte(page, '#wod-chrono-avis'))
        check(texte(page, '#wod-chrono-phase').lower() == 'préparation' and texte(page, '#wod-chrono-temps') == '0:10', 'préparation de 10 s affichée')
        r0 = run(page)
        check(r0 and r0['v'] == 1 and r0['wodId'] == 'w0002' and r0['evts'] == [] and ecr() == 1, 'Start : une seule écriture de ovryk.wodRun')
        page.clock.run_for(5200)
        check(not visible(page, '#wod-chrono-avis'), 'message masqué après quelques secondes')
        check(ecr() == 1, 'le tick n’écrit rien (%d écritures)' % ecr())
        check(page.evaluate('() => window.__wl.demandes') == 1 and not visible(page, '#wod-chrono-ecran'), 'écran maintenu allumé : Wake Lock demandé, aucun message de repli')

        # ---- repère visuel ----
        base = fond(page); fond_page = opaque(page)
        page.clock.run_for(2600)   # 7,8 s : 3 dernières secondes de la préparation
        cl = page.evaluate("() => document.getElementById('wod-chrono').className")
        check('is-derniers' in cl and fond(page) != base, 'repère : couleur des 3 dernières secondes (%s)' % cl)
        st = page.evaluate("""() => { const e = document.getElementById('wod-chrono'), t = document.getElementById('wod-chrono-temps'), c = getComputedStyle(e);
            return { cadre: c.boxShadow, anim: getComputedStyle(t).animationName, couleurTemps: getComputedStyle(t).color,
                     accent: getComputedStyle(document.documentElement).getPropertyValue('--accent').trim() }; }""")
        check(st['anim'] == 'wod-chrono-bat' and st['cadre'].count('inset') == 2, 'repère renforcé : cadre épais et chiffres qui battent pendant les 3 dernières secondes (%s)' % st)
        check(opaque(page) == fond_page, 'repère : le fond opaque de l’écran reste en dessous (rien de l’onglet ne transparaît)')
        page.clock.run_for(2500)   # 10,3 s : nouvelle phase
        cl = page.evaluate("() => document.getElementById('wod-chrono').className")
        check('is-nouvelle' in cl and 'is-derniers' not in cl and fond(page) != base and opaque(page) == fond_page, 'repère : couleur d’une nouvelle phase, fond opaque gardé (%s)' % cl)
        page.clock.run_for(1400)   # 11,7 s : toujours la nouvelle phase (2 s depuis v235)
        cl = page.evaluate("() => document.getElementById('wod-chrono').className")
        check('is-nouvelle' in cl, 'repère : nouvelle phase encore marquée à 1,7 s (%s)' % cl)
        page.clock.run_for(600)
        cl = page.evaluate("() => document.getElementById('wod-chrono').className")
        check('is-nouvelle' not in cl and 'is-derniers' not in cl and fond(page) == base, 'repère : couleur normale au milieu d’une phase')
        check(page.evaluate("() => getComputedStyle(document.getElementById('wod-chrono-temps')).animationName") == 'none', 'repère : chiffres immobiles hors des 3 dernières secondes')

        # ---- pause, Terminer, Reprendre ----
        page.click('#wod-chrono-pause'); page.clock.run_for(30000)
        t_pause = texte(page, '#wod-chrono-temps')
        check(texte(page, '#wod-chrono-phase').lower() == 'en pause' and t_pause == '0:02', 'pause : temps arrêté (%s)' % t_pause)
        page.click('#wod-chrono-pause'); page.clock.run_for(3000)
        check(texte(page, '#wod-chrono-temps') == '0:05', 'Continuer : le temps repart sans la pause (%s)' % texte(page, '#wod-chrono-temps'))
        page.click('#wod-chrono-terminer'); page.clock.run_for(5000)
        check(texte(page, '#wod-chrono-phase').lower() == 'terminé' and texte(page, '#wod-chrono-temps') == '0:05' and texte(page, '#wod-chrono-quitter') == 'Fermer',
              'Terminer : temps figé, bouton Fermer')
        check(texte(page, '#wod-chrono-annuler') == 'Reprendre', 'après Terminer : Reprendre proposé')
        page.click('#wod-chrono-annuler'); page.clock.run_for(1000)
        check(texte(page, '#wod-chrono-phase').lower() != 'terminé' and texte(page, '#wod-chrono-temps') == '0:11', 'Reprendre : le chrono continue sans perte (%s)' % texte(page, '#wod-chrono-temps'))
        check(ecr() == 1 + 4, 'une écriture par appui : Start, Pause, Continuer, Terminer, Reprendre (%d)' % ecr())
        page.mouse.click(5, 300); page.clock.run_for(200)   # appui sur l'écran du chrono
        sans_son(page, 'Start, pause, Terminer, Reprendre, appui sur l’écran')

        # ---- Quitter avec confirmation ----
        page.click('#wod-chrono-quitter'); page.clock.run_for(200)
        check(visible(page, '#confirm-modal-overlay') and 'Quitter le chrono' in page.inner_text('#confirm-modal-message'), 'Quitter : confirmation')
        page.click('#confirm-modal-cancel'); page.clock.run_for(200)
        check(visible(page, '#wod-chrono') and run(page) is not None, 'Quitter puis Continuer : chrono gardé')
        page.click('#wod-chrono-quitter'); page.clock.run_for(200); page.click('#confirm-modal-confirm'); page.clock.run_for(200)
        check(not visible(page, '#wod-chrono') and run(page) is None, 'Quitter confirmé : écran fermé, ovryk.wodRun effacée')
        sent = page.evaluate('() => window.__wl.sentinelles.map(s => s.released)')
        check(sent and all(sent), 'Quitter : écran allumé relâché')

        # ---- for time en rounds avec repos : appuis, repos entre les rounds, jamais après le dernier ----
        demarrer(page, WODS['roundsRepos'])
        page.clock.run_for(10 * S + 40 * S)
        check(texte(page, '#wod-chrono-action') == 'Round terminé' and texte(page, '#wod-chrono-rounds') == 'Rounds faits : 0 sur 3', 'for time : Round terminé, compteur de rounds')
        page.click('#wod-chrono-action'); page.clock.run_for(1500)   # milieu d'une seconde : lecture loin de la frontière du tick de 100 ms
        check(texte(page, '#wod-chrono-phase').lower() == 'repos' and texte(page, '#wod-chrono-temps') == '0:59' and not visible(page, '#wod-chrono-action'),
              'repos de 60 s après le round 1 (%s)' % texte(page, '#wod-chrono-temps'))
        check(texte(page, '#wod-chrono-ensuite') == 'Ensuite' and texte(page, '#wod-chrono-lignes').startswith('10 Pompe'), 'pendant le repos : mouvements du round suivant')
        page.click('#wod-chrono-annuler'); page.clock.run_for(500)
        check(texte(page, '#wod-chrono-rounds') == 'Rounds faits : 0 sur 3' and texte(page, '#wod-chrono-action') == 'Round terminé', 'annuler le dernier appui : le round 1 reprend')
        page.click('#wod-chrono-action'); page.clock.run_for(60 * S + 30 * S)
        page.click('#wod-chrono-action'); page.clock.run_for(60 * S + 30 * S)
        check(texte(page, '#wod-chrono-rounds') == 'Rounds faits : 2 sur 3', 'deux rounds faits')
        page.click('#wod-chrono-action'); page.clock.run_for(5000)
        check(texte(page, '#wod-chrono-phase').lower() == 'terminé' and texte(page, '#wod-chrono-rounds') == 'Rounds faits : 3 sur 3', 'dernier round : terminé, aucun repos après le dernier round')
        temps_fin = texte(page, '#wod-chrono-temps'); page.clock.run_for(20000)
        check(texte(page, '#wod-chrono-temps') == temps_fin, 'temps figé après le dernier round (%s)' % temps_fin)
        check(page.evaluate('() => window.__wl.sentinelles.slice(-1)[0].released'), 'fin : écran allumé relâché')
        sans_son(page, 'for time en rounds avec repos')
        page.click('#wod-chrono-quitter'); page.clock.run_for(200)
        check(not visible(page, '#wod-chrono') and not visible(page, '#confirm-modal-overlay') and run(page) is None, 'Fermer après la fin : sans confirmation, clé effacée')

        # ---- arrêt au cap ----
        demarrer(page, WODS['simple'])
        lim = plan(page, WODS['simple'])['limite']
        page.clock.run_for((10 + lim + 30) * S)
        check(texte(page, '#wod-chrono-phase').lower() == 'time cap atteint' and texte(page, '#wod-chrono-temps') == '%d:00' % (lim // 60), 'for time : arrêt au cap, temps figé au cap')
        sans_son(page, 'for time sans appui (cap)')
        page.click('#wod-chrono-quitter'); page.clock.run_for(200)

        # ---- formats à durée fixe : aucun son, aucune vibration ----
        for nom in ['amrap', 'max', 'emom', 'intervalles', 'echelle', 'fenetres']:
            w = WODS[nom]; pl = plan(page, w)
            demarrer(page, w)
            if nom == 'amrap':
                page.clock.run_for(10 * S + 30 * S)
                check(texte(page, '#wod-chrono-action') == 'Round +1', 'AMRAP : bouton Round +1')
                for _ in range(3): page.click('#wod-chrono-action'); page.clock.run_for(20 * S)
                check(texte(page, '#wod-chrono-rounds') == 'Rounds : 3', 'AMRAP : 3 rounds comptés (%s)' % texte(page, '#wod-chrono-rounds'))
                page.clock.run_for(3 * 60 * S - 90 * S + 5 * S)
                check(texte(page, '#wod-chrono-phase').lower() == 'repos', 'AMRAP en séries : repos entre les séries')
                page.clock.run_for(3 * 60 * S + 60 * S)
                check(texte(page, '#wod-chrono-phase').lower() == 'terminé' and texte(page, '#wod-chrono-rounds') == 'Série 1 : 3', 'AMRAP : fin après la dernière série, sans repos final (%s)' % texte(page, '#wod-chrono-rounds'))
            elif nom == 'emom':
                page.clock.run_for(10 * S + 2 * 60 * S + 10 * S)
                check(texte(page, '#wod-chrono-phase').lower() == 'minute 3 sur 6' and 'Corde à sauter' in texte(page, '#wod-chrono-lignes'), 'EMOM : minute 3, station 3 (%s)' % texte(page, '#wod-chrono-phase'))
                page.clock.run_for(60 * S)
                check(texte(page, '#wod-chrono-phase').lower() == 'repos', 'EMOM : repos d’une minute entre les rounds')
                page.clock.run_for(60 * S)
                check(texte(page, '#wod-chrono-phase').lower() == 'minute 4 sur 6', 'EMOM : round 2 après le repos')
                page.clock.run_for(4 * 60 * S)
                check(texte(page, '#wod-chrono-phase').lower() == 'terminé', 'EMOM : fin sans repos après le dernier round')
            elif nom == 'echelle':
                page.clock.run_for(10 * S + 30 * S)
                check(texte(page, '#wod-chrono-lignes').startswith('9 Thruster'), 'échelle : quantité du round 1 (%s)' % texte(page, '#wod-chrono-lignes')[:30])
                page.click('#wod-chrono-action'); page.clock.run_for(500)
                check(texte(page, '#wod-chrono-lignes').startswith('6 Thruster') and texte(page, '#wod-chrono-phase').lower() == 'round 2 sur 3', 'échelle : round 2 sans repos, 6 répétitions')
                page.click('#wod-chrono-action'); page.clock.run_for(20 * S); page.click('#wod-chrono-action'); page.clock.run_for(2000)
                check(texte(page, '#wod-chrono-phase').lower() == 'terminé', 'échelle : terminé')
            elif nom == 'fenetres':
                page.clock.run_for(10 * S + 15 * S)
                check(texte(page, '#wod-chrono-action') == 'Suite' and texte(page, '#wod-chrono-sous').startswith('Time cap'), 'fenêtres : phase ouverte, bouton Suite')
                page.click('#wod-chrono-action'); page.clock.run_for(1500)
                check(texte(page, '#wod-chrono-temps') == '0:44', 'fenêtres : 45 s au temps après Suite (%s)' % texte(page, '#wod-chrono-temps'))
                page.clock.run_for(45 * S + 30 * S + 60 * S + 2 * S)
                check(texte(page, '#wod-chrono-phase').lower() == 'terminé', 'fenêtres : terminé après le maximum de 60 s')
            else:
                total = sum(x[1] for x in pl['phases'])
                page.clock.run_for((10 + total + 3) * S)
                check(texte(page, '#wod-chrono-phase').lower() == 'terminé' and texte(page, '#wod-chrono-temps') == '%d:%02d' % (total // 60, total % 60),
                      '%s : terminé après %d s' % (nom, total))
            sans_son(page, nom)
            page.click('#wod-chrono-quitter'); page.clock.run_for(200)
            if visible(page, '#confirm-modal-overlay'): page.click('#confirm-modal-confirm'); page.clock.run_for(200)

        # ---- reprise après rechargement, sans son, sans écriture ----
        demarrer(page, WODS['amrap'])
        page.clock.run_for(10 * S + 30 * S); page.click('#wod-chrono-action'); page.clock.run_for(30 * S)
        avant = R.ls(page)
        page.reload(); page.clock.run_for(600)
        reste = page.evaluate("""() => { const r = JSON.parse(localStorage.getItem('ovryk.wodRun')); const w = JSON.parse(localStorage.getItem('ovryk.wodCatalog')).wods[0];
            const C = window.OVRYK_WOD_CHRONO; return C.position(C.construirePhases(w), r, Date.now()).restePhase; }""")
        m, sec = (texte(page, '#wod-chrono-temps') or '0:0').split(':'); aff = int(m) * 60 + int(sec)
        check(visible(page, '#wod-chrono') and abs(aff - reste / 1000) <= 1, 'rechargement : chrono repris au temps du moteur (%s, %.1f s restantes)' % (texte(page, '#wod-chrono-temps'), reste / 1000))
        check(texte(page, '#wod-chrono-rounds') == 'Rounds : 1', 'rechargement : rounds comptés gardés')
        check('Chrono repris' in texte(page, '#wod-chrono-avis'), 'rechargement : message de reprise')
        check('Chrono repris.' == texte(page, '#wod-chrono-avis'), 'rechargement : message de reprise sans mention des bips (%s)' % texte(page, '#wod-chrono-avis'))
        sans_son(page, 'rechargement')
        check(R.ls(page) == avant, 'rechargement : rien n’est écrit')
        page.mouse.click(5, 5); page.clock.run_for(int(reste) - 2000)
        check('is-derniers' in page.evaluate("() => document.getElementById('wod-chrono').className"), 'après la reprise : repère des 3 dernières secondes affiché')
        page.clock.run_for(2500)
        sans_son(page, 'reprise puis appui sur l’écran')
        # arrière-plan : JavaScript suspendu 90 s puis retour
        # comme un vrai navigateur : l'écran allumé est relâché quand l'app passe en arrière-plan
        page.evaluate("() => { window.__bips = []; window.__vis = 'hidden'; window.__wl.sentinelles.forEach(s => s.released || s.release()); document.dispatchEvent(new Event('visibilitychange')); }")
        page.clock.fast_forward(90 * S)
        page.evaluate("() => { window.__vis = 'visible'; document.dispatchEvent(new Event('visibilitychange')); }"); page.clock.run_for(300)
        sans_son(page, 'retour au premier plan après 90 s')
        check(page.evaluate('() => window.__wl.demandes') >= 2, 'retour au premier plan : écran allumé redemandé')
        page.click('#wod-chrono-quitter'); page.clock.run_for(200); page.click('#confirm-modal-confirm'); page.clock.run_for(200)

        # ---- chrono périmé, ou d'un autre WOD : ignoré, sans écriture ----
        poser_catalogue(page, WODS['amrap'])
        emp = page.evaluate("(w) => window.OVRYK_WOD_CHRONO.empreinte(w)", WODS['amrap'])
        lim = plan(page, WODS['amrap'])['limite']
        now = page.evaluate('() => Date.now()')
        for nom, r in [('périmé', {'v': 1, 'wodId': 'w0003', 'empreinte': emp, 'debut': now - (10 + lim + 600 + 5) * S, 'evts': []}),
                       ('autre empreinte', {'v': 1, 'wodId': 'w0003', 'empreinte': '00000000', 'debut': now - 20 * S, 'evts': []}),
                       ('abîmé', '{"v":1,')]:
            page.evaluate("([k, v]) => localStorage.setItem(k, v)", [RUN, r if isinstance(r, str) else json.dumps(r)])
            avant = R.ls(page)
            page.reload(); page.clock.run_for(600); ouvrir_wod(page)
            check(not visible(page, '#wod-chrono') and R.ls(page) == avant and not errors, 'chrono %s : ignoré, rien n’est écrit' % nom)
        page.evaluate("(k) => localStorage.removeItem(k)", RUN)

        # ---- écran allumé refusé, puis absent : message de repli ----
        for mode in ['refus', 'absent']:
            page.evaluate("(m) => localStorage.setItem('test.wakeLock', m)", mode)
            demarrer(page, WODS['max'])
            page.clock.run_for(200)
            check(visible(page, '#wod-chrono-ecran') and 'verrouillage automatique' in texte(page, '#wod-chrono-ecran'), 'écran allumé %s : message de repli' % mode)
            page.click('#wod-chrono-quitter'); page.clock.run_for(200); page.click('#confirm-modal-confirm'); page.clock.run_for(200)
        page.evaluate("() => localStorage.removeItem('test.wakeLock')")
        demarrer(page, WODS['max']); page.clock.run_for(200)
        page.evaluate("() => window.__wl.sentinelles.slice(-1)[0].release()"); page.clock.run_for(200)
        check(visible(page, '#wod-chrono-ecran'), 'écran allumé relâché écran visible : message de repli')
        page.evaluate("() => { window.__vis = 'visible'; document.dispatchEvent(new Event('visibilitychange')); }"); page.clock.run_for(200)
        check(not visible(page, '#wod-chrono-ecran'), 'retour au premier plan : écran allumé réacquis, message retiré')

        page.click('#wod-chrono-quitter'); page.clock.run_for(200); page.click('#confirm-modal-confirm'); page.clock.run_for(200)

        # ---- v235 : l'AudioContext du minuteur de repos (créé par un vrai repos) n'est ni repris ni utilisé par le chrono ----
        d3 = R.dataset('c', 1); d3['sessions'].append(R.live_session('live-3'))
        page.evaluate("() => { localStorage.clear(); localStorage.setItem('ovryk.muscuPurge', '{}'); }")
        for k, v in d3.items(): R.jset(page, 'ovryk.' + k, v)
        page.reload(); page.clock.run_for(400)   # même préparation que plus bas : deux démarrages
        now = page.evaluate('() => Date.now()')
        R.jset(page, 'ovryk.restTimer', {'nom': 'Mouvement fabriqué', 'total': 60, 'finLe': now + 4 * S, 'seanceId': 'live-3'})
        poser_catalogue(page, WODS['emom']); page.reload(); page.clock.run_for(400)
        page.mouse.click(5, 5); page.clock.run_for(300)   # appui : le minuteur de repos repris crée son AudioContext
        check(page.evaluate('() => window.__ctxCrees') == 1, 'repos de séance repris : AudioContext créé par le minuteur de repos')
        page.clock.run_for(12 * S)   # fin du repos (son du minuteur de repos, hors chrono)
        page.evaluate("() => { window.__ctxExterne = window.__ctx; window.__ctx.state = 'suspended'; window.__ctxCrees = 0; window.__reprises = 0; window.__bips = []; window.__vibrations = 0; }")
        ouvrir_wod(page)
        page.click('#wod-cartes .wod-start'); page.clock.run_for(15 * S)
        check(visible(page, '#wod-chrono'), 'après la fin du repos : chrono lancé')
        page.mouse.click(10, 300); page.clock.run_for(300)
        page.evaluate("() => { window.__vis = 'hidden'; document.dispatchEvent(new Event('visibilitychange')); }"); page.clock.run_for(5 * S)
        page.evaluate("() => { window.__vis = 'visible'; document.dispatchEvent(new Event('visibilitychange')); }"); page.clock.run_for(60 * S)
        sans_son(page, 'AudioContext du minuteur de repos déjà présent')
        check(page.evaluate("() => window.__ctxExterne.state") == 'suspended', 'AudioContext du minuteur de repos : laissé suspendu, jamais repris par le chrono')
        # repère des 3 dernières secondes à 390 et 375 px : libellé agrandi, chiffres qui battent, rien ne déborde
        page.clock.run_for(60 * S - (page.evaluate('() => Date.now()') - run(page)['debut'] - 10 * S) % (60 * S) - 2500)
        check('is-derniers' in page.evaluate("() => document.getElementById('wod-chrono').className"), 'EMOM : 3 dernières secondes d’une minute marquées')
        for (lw, lh) in ((390, 844), (375, 667)):
            page.set_viewport_size({'width': lw, 'height': lh}); page.clock.run_for(100)
            deb = page.evaluate("() => { const e = document.getElementById('wod-chrono'); return e.scrollWidth > e.clientWidth || document.scrollingElement.scrollWidth > innerWidth; }")
            ph = page.evaluate("() => { const r = document.getElementById('wod-chrono-phase').getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth; }")
            check(not deb and ph, '%d px : repère des 3 dernières secondes sans débordement' % lw)
        page.set_viewport_size({'width': 390, 'height': 844})
        page.click('#wod-chrono-quitter'); page.clock.run_for(200); page.click('#confirm-modal-confirm'); page.clock.run_for(200)
        page.evaluate("() => { window.__etatAudio = 'running'; }")

        # ---- écriture de ovryk.wodRun refusée : avertissement, le chrono continue ----
        poser_catalogue(page, WODS['amrap']); page.reload(); page.clock.run_for(400); ouvrir_wod(page)
        page.evaluate("""() => { const o = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) {
            if (k === 'ovryk.wodRun') throw new DOMException('plein', 'QuotaExceededError'); return o.call(this, k, v); }; }""")
        page.click('#wod-cartes .wod-start'); page.clock.run_for(15 * S)
        check(visible(page, '#wod-chrono') and texte(page, '#wod-chrono-stockage') == 'Le chrono ne pourra pas reprendre après un rechargement.' and run(page) is None,
              'stockage plein au Start : avertissement sur l’écran du chrono, le chrono tourne')
        check(texte(page, '#wod-chrono-phase').lower().startswith('amrap'), 'stockage plein : le chrono continue en mémoire')
        page.reload(); page.clock.run_for(400)

        # ---- largeur 390 et 375 px ----
        poser_catalogue(page, WODS['max']); page.reload(); page.clock.run_for(400); ouvrir_wod(page)
        page.click('#wod-cartes .wod-start'); page.clock.run_for(200)
        for (lw, lh) in ((390, 844), (375, 667)):
            page.set_viewport_size({'width': lw, 'height': lh}); page.clock.run_for(200)
            deb = page.evaluate("() => { const e = document.getElementById('wod-chrono'); return e.scrollWidth > e.clientWidth || document.scrollingElement.scrollWidth > innerWidth; }")
            boutons = page.evaluate("() => [...document.querySelectorAll('#wod-chrono button')].filter(b => !b.hidden).every(b => { const r = b.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + 0.5; })")
            check(not deb and boutons, '%d px : aucun débordement, boutons dans l’écran' % lw)
        page.set_viewport_size({'width': 390, 'height': 844})
        page.click('#wod-chrono-quitter'); page.clock.run_for(200); page.click('#confirm-modal-confirm'); page.clock.run_for(200)

        # ---- clé absente de l'export, effacée à la réinitialisation ----
        demarrer(page, WODS['max'])
        page.click('#wod-chrono-terminer'); page.clock.run_for(200); page.click('#wod-chrono-quitter'); page.clock.run_for(200)
        demarrer(page, WODS['max'])
        check(run(page) is not None, 'chrono en cours avant l’export')
        page.evaluate("() => document.getElementById('wod-chrono').hidden = true")   # accès aux Réglages derrière l'écran du chrono (test seulement)
        R.settings(page)
        with page.expect_download() as dl:
            page.click('#dashboard-export-btn')
        export_txt = Path(dl.value.path()).read_text(encoding='utf-8')
        check('wodRun' not in export_txt and 'wodCatalog' not in export_txt, 'export : aucune trace du chrono ni du catalogue')
        page.click('#reset-app-btn'); page.clock.run_for(200); page.click('#confirm-modal-confirm')
        R.wait_reload(page, 300); page.clock.run_for(800)
        check(run(page) is None, 'réinitialisation : ovryk.wodRun effacée')

        # ---- Start refusé pendant un repos de séance ----
        d2 = R.dataset('b', 1); d2['sessions'].append(R.live_session('live-1'))
        # même préparation que R.fresh après une réinitialisation : drapeau de purge, deux démarrages
        page.evaluate("() => { localStorage.clear(); localStorage.setItem('ovryk.muscuPurge', '{}'); }")
        for k, v in d2.items(): R.jset(page, 'ovryk.' + k, v)
        page.reload(); page.clock.run_for(400)
        now = page.evaluate('() => Date.now()')
        R.jset(page, 'ovryk.restTimer', {'nom': 'Mouvement fabriqué', 'total': 120, 'finLe': now + 100 * S, 'seanceId': 'live-1'})
        poser_catalogue(page, WODS['max'])
        page.reload(); page.clock.run_for(600); ouvrir_wod(page)
        page.click('#wod-cartes .wod-start'); page.clock.run_for(200)
        refus = texte(page, '#wod-cartes .wod-carte .wod-start-refus')
        check(not visible(page, '#wod-chrono') and 'repos ou un EMOM de séance' in refus and run(page) is None,
              'Start refusé pendant un repos de séance, message sous le bouton Start (%s)' % refus)
        pos = page.evaluate("() => { const b = document.querySelector('.wod-start').getBoundingClientRect(), m = document.querySelector('.wod-start-refus').getBoundingClientRect(); return [b.bottom <= m.top + 1, m.top >= 0, m.bottom <= innerHeight]; }")
        check(all(pos), 'message de refus juste sous le bouton et visible à l’écran (%s)' % pos)
        page.click('#wod-cartes .wod-start'); page.clock.run_for(200)
        check(page.eval_on_selector_all('.wod-start-refus', 'e => e.length') == 1, 'deuxième appui : un seul message de refus')

        # ---- Start refusé pendant un EMOM de séance ----
        page.evaluate("() => localStorage.removeItem('ovryk.restTimer')")
        now = page.evaluate('() => Date.now()')
        R.jset(page, 'ovryk.emom', {'seanceId': 'live-1', 'nom': 'Mouvement fabriqué', 'secondes': 60, 'minutes': 10, 'debutLe': now + 5 * S})
        page.reload(); page.clock.run_for(600)
        check(page.evaluate("() => localStorage.getItem('ovryk.emom') !== null"), 'EMOM de séance repris après le rechargement')
        ouvrir_wod(page)
        page.click('#wod-cartes .wod-start'); page.clock.run_for(200)
        refus = texte(page, '#wod-cartes .wod-carte .wod-start-refus')
        check(not visible(page, '#wod-chrono') and 'repos ou un EMOM de séance' in refus and run(page) is None,
              'Start refusé pendant un EMOM de séance (%s)' % refus)
        check(page.evaluate("() => localStorage.getItem('ovryk.emom') !== null"), 'refus : l’EMOM de séance continue, sa clé est intacte')
        check(not errors, 'aucune erreur JavaScript (%s)' % errors[:2])
    finally:
        ctx.close()
    b.close()
R.done()
