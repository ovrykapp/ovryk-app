"""Lot 20, A-3 : filtres WOD. Données FICTIVES seulement : catalogue fictif des tests et catalogue synthétique
tiré au hasard (graine fixe) dans la bibliothèque de mouvements génériques.
Partie 1 (Node, fonctions pures de data/wod-bibliotheque.js) : combinaisons impossibles, toutes les combinaisons
à un seul choix par catégorie, 500 combinaisons tirées par graine ; chaque WOD gardé respecte tous les filtres
(recontrôle indépendant), chaque tirage rend min(5, n) WODs différents de la liste, sans répétition avant d'avoir
tout vu, et se termine toujours.
Partie 2 (interface, site servi sur 127.0.0.1:8765) : panneau des filtres, une écriture par changement, nouveau
tirage, dernier choix verrouillé, aucun WOD (message et bouton vers les filtres), moins de 5 cartes, filtres
gardés au rechargement, aucune écriture à l'ouverture, Tout cocher.
Usage : python3 test_wod_filtres.py"""
import json, os, subprocess, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import restore_commun as R
from restore_commun import check

RACINE = Path(__file__).resolve().parents[2]
FIX = RACINE / 'dossier-lots' / 'tests' / 'fixtures' / 'catalogue-wod-fictif.json'
CLE = 'ovryk.wodSettings'

JS = r"""
require(process.argv[1]);
const B = globalThis.OVRYK_WOD_BIBLIOTHEQUE;
const fixture = JSON.parse(require('fs').readFileSync(process.argv[2], 'utf8')).wods;
function graine(a) { return function () { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const alea = graine(20261229);
const pick = (t) => t[Math.floor(alea() * t.length)];
const LISTES = { equipment: B.materiel.map(m => m.id), formats: B.formats, durations: ['moins10', '10a15', '15a20', '20a30'], modalities: B.modalites, bodyParts: B.parties };
// catalogue synthétique fictif
const synth = [];
for (let i = 0; synth.length < 400 && i < 5000; i++) {
  const format = pick(B.formats);
  const type = pick(B.types[format]);
  const w = { id: 'w' + String(synth.length + 1).padStart(4, '0'), categorie: 'wod', format, type, creneaux: [] };
  const n = 1 + Math.floor(alea() * 4);
  for (let j = 0; j < n; j++) {
    const m = pick(B.mouvements);
    const c = { mouvement: m.nom, quantite: m.unite === 'm' ? 100 * (1 + Math.floor(alea() * 8)) : m.unite === 's' ? 30 : 3 + Math.floor(alea() * 20), unite: m.unite };
    if (m.rx !== undefined) c.kg = m.rx;
    if (format === 'emom') c.station = j;
    w.creneaux.push(c);
  }
  if (format === 'for_time' && type === 'rounds') w.rounds = 2 + Math.floor(alea() * 5);
  if (format === 'for_time' && type === 'echelle') { w.echelle = [15, 12, 9]; w.creneaux.forEach(c => { if (c.unite === 'reps') c.quantite = 'echelle'; }); if (!w.creneaux.some(c => c.quantite === 'echelle')) continue; }
  if (format === 'for_time' && type === 'horloge') w.horloge = 600;
  if (format === 'amrap' && type === 'amrap') w.minutes = pick([6, 9, 12, 16, 20, 26]);
  if (format === 'amrap' && type === 'horloge_max') { w.horloge = 480; w.creneaux[w.creneaux.length - 1].quantite = 'max'; }
  if (format === 'emom') w.minutes = pick([8, 10, 12, 16, 20, 24]);
  if (format === 'every_x' && type === 'intervalles') { w.intervalle = pick([120, 180, 240]); w.rounds = pick([3, 4, 5, 6]); }
  if (B.valider({ version: 1, wods: [w] }).ok) synth.push(w);
}
const CAT = synth.concat(fixture.map((w, i) => Object.assign({}, w, { id: 'w' + String(5000 + i) })));
let echecs = 0, controles = 0;
const ko = (m) => { echecs++; if (echecs < 10) console.log('ECHEC  ' + m); };
function recontrole(w, f) {
  const mvts = w.creneaux.filter(c => c.mouvement).map(c => B.parNom(c.mouvement));
  return f.formats.includes(w.format) && f.durations.includes(B.tranche(w)) &&
    mvts.every(m => m.materiel.every(x => f.equipment.includes(x)) && f.modalities.includes(m.modalite) && f.bodyParts.includes(m.partie));
}
function essai(f, nom) {
  controles++;
  const t0 = Date.now();
  const r = B.filtrer(CAT, f);
  if (r.some(w => !recontrole(w, f))) ko(nom + ' : un WOD gardé ne respecte pas les filtres');
  const attendus = CAT.filter(w => recontrole(w, f)).length;
  if (attendus !== r.length) ko(nom + ' : ' + r.length + ' gardés au lieu de ' + attendus);
  const etat = { vus: {}, lot: [] };
  const n = r.length, ids = new Set(r.map(w => w.id));
  const vus = new Set();
  const tours = Math.ceil(n / 5);
  for (let k = 0; k < Math.min(tours, 30); k++) {
    const lot = B.tirerLot(r, etat, 5, alea);
    if (lot.length !== Math.min(5, n)) { ko(nom + ' : lot de ' + lot.length + ' pour ' + n); break; }
    if (new Set(lot.map(w => w.id)).size !== lot.length || lot.some(w => !ids.has(w.id))) { ko(nom + ' : lot invalide'); break; }
    if (k < tours - 1 && lot.some(w => vus.has(w.id))) { ko(nom + ' : répétition avant d’avoir tout vu'); break; }
    lot.forEach(w => vus.add(w.id));
  }
  if (n && n <= 150 && vus.size !== n) ko(nom + ' : ' + vus.size + ' vus sur ' + n + ' après ' + tours + ' tirages');
  if (Date.now() - t0 > 500) ko(nom + ' : trop lent');
  return n;
}
const out = { catalogue: CAT.length, formats: {}, impossibles: [], simples: 0, simplesVides: 0, aleatoires: 0 };
CAT.forEach(w => { out.formats[w.format] = (out.formats[w.format] || 0) + 1; });
// combinaisons impossibles
// impossibles par construction : gymnastique et abdos sans barre de traction ; haltérophilie sans barre, haltères
// ni kettlebell ; mixte en haut du corps (aucun mouvement de la bibliothèque)
[{ equipment: ['rameur'], formats: LISTES.formats, durations: LISTES.durations, modalities: ['gymnastics'], bodyParts: ['abdos'] },
 { equipment: ['corde', 'course', 'box'], formats: LISTES.formats, durations: LISTES.durations, modalities: ['weightlifting'], bodyParts: LISTES.bodyParts },
 { equipment: LISTES.equipment, formats: LISTES.formats, durations: LISTES.durations, modalities: ['mixed'], bodyParts: ['haut'] }].forEach((f, i) => {
  const n = essai(f, 'impossible ' + (i + 1));
  out.impossibles.push(n);
  const etat = { vus: {}, lot: [] };
  if (B.tirerLot([], etat, 5, alea).length !== 0) ko('tirage sur une liste vide');
});
// toutes les combinaisons à un seul choix par catégorie
for (const e of LISTES.equipment) for (const fo of LISTES.formats) for (const d of LISTES.durations) for (const mo of LISTES.modalities) for (const bp of LISTES.bodyParts) {
  const n = essai({ equipment: [e], formats: [fo], durations: [d], modalities: [mo], bodyParts: [bp] }, 'un choix ' + [e, fo, d, mo, bp].join('/'));
  out.simples++; if (!n) out.simplesVides++;
}
// 500 combinaisons tirées par graine
const sousListe = (t) => { let s = t.filter(() => alea() < 0.5); if (!s.length) s = [pick(t)]; return s; };
for (let i = 0; i < 500; i++) {
  essai({ equipment: sousListe(LISTES.equipment), formats: sousListe(LISTES.formats), durations: sousListe(LISTES.durations),
          modalities: sousListe(LISTES.modalities), bodyParts: sousListe(LISTES.bodyParts) }, 'aléatoire ' + i);
  out.aleatoires++;
}
// tous les filtres cochés : tout le catalogue
const tout = essai(LISTES, 'tout coché');
out.toutCoche = tout;
out.echecs = echecs; out.controles = controles;
console.log(JSON.stringify(out));
"""

def lot(page): return page.eval_on_selector_all('#wod-cartes .wod-carte', 'e => e.map(x => x.getAttribute("data-wod-id"))')
def cle(page): return page.evaluate("(k) => localStorage.getItem(k)", CLE)
def choix(page, champ, valeur): return '#wod-filtres-groupes .wod-choix[data-champ="%s"][data-valeur="%s"]' % (champ, valeur)

# ---------- partie 1 : logique ----------
r = subprocess.run(['node', '-e', JS, str(RACINE / 'data' / 'wod-bibliotheque.js'), str(FIX)], capture_output=True, text=True, timeout=300)
lignes = r.stdout.strip().splitlines()
for l in lignes[:-1]: print(l)
o = json.loads(lignes[-1]) if lignes else {}
check(o.get('catalogue', 0) >= 300 and len(o.get('formats', {})) == 4, 'catalogue fictif synthétique : %s WODs, 4 formats (%s)' % (o.get('catalogue'), o.get('formats')))
check(o.get('impossibles') == [0, 0, 0], 'combinaisons impossibles : 0 WOD, tirage vide, aucune boucle')
check(o.get('simples') == 2304, 'toutes les combinaisons à un seul choix : 2304 essais (%s sans résultat)' % o.get('simplesVides'))
check(o.get('aleatoires') == 500, '500 combinaisons tirées par graine')
check(o.get('toutCoche') == o.get('catalogue'), 'tout coché : tout le catalogue')
check(o.get('echecs') == 0 and r.returncode == 0, 'filtres et tirages corrects sur %s essais (filtre recontrôlé, lots de min(5, n), sans répétition, sans boucle)' % o.get('controles'))

# ---------- partie 2 : interface ----------
BASE = json.loads(FIX.read_text(encoding='utf-8'))
FORMATS = {w['id']: w['format'] for w in BASE['wods']}
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, page, errors = R.fresh(b, R.dataset('a', 2))
    page.click('.nav-btn[data-target="wod"]'); page.wait_for_timeout(200)
    page.set_input_files('#wod-import-input', str(FIX)); page.wait_for_timeout(400)
    ecritures = []
    page.expose_function('noterEcriture', lambda k: ecritures.append(k))
    page.evaluate("""() => { const o = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) {
        if (k === 'ovryk.wodSettings') window.noterEcriture(k); return o.call(this, k, v); }; }""")
    avant = R.ls(page)
    page.click('#wod-filtres-btn'); page.wait_for_timeout(200)
    check(page.is_visible('#wod-filtres') and not page.is_visible('#wod-cartes') and R.ls(page) == avant and not ecritures,
          'ouvrir les filtres : panneau visible, cartes masquées, aucune écriture')
    titres = page.eval_on_selector_all('#wod-filtres-groupes .wod-groupe h3', 'e => e.map(x => x.textContent)')
    check(titres == ['Matériel', 'Format', 'Durée', 'Modalité', 'Partie du corps'], 'cinq catégories, pas de filtre compétences (%s)' % titres)
    check(page.eval_on_selector_all('#wod-filtres-groupes .wod-choix', 'e => e.length && e.every(x => x.getAttribute("aria-pressed") === "true")'),
          'rien de décoché par défaut')
    page.click(choix(page, 'formats', 'for_time')); page.wait_for_timeout(250)
    k = json.loads(cle(page))
    check(ecritures == [CLE] and k['formats'] == ['amrap', 'emom', 'every_x'] and k['v'] == 1, 'un appui : une écriture, format for time retiré')
    page.click('#wod-filtres-fermer'); page.wait_for_timeout(200)
    l1 = lot(page)
    check(l1 and all(FORMATS[i] != 'for_time' for i in l1), 'nouveau tirage : aucune carte for time (%s)' % [FORMATS[i] for i in l1])
    # moins de 5 cartes
    page.click('#wod-filtres-btn'); page.wait_for_timeout(150)
    page.click(choix(page, 'formats', 'emom')); page.wait_for_timeout(150)
    page.click(choix(page, 'formats', 'every_x')); page.wait_for_timeout(150)
    dernier = choix(page, 'formats', 'amrap')
    check(page.is_disabled(dernier) and page.get_attribute(dernier, 'aria-pressed') == 'true', 'dernier choix de la catégorie : coché et verrouillé')
    n_av = len(ecritures)
    page.click(dernier, force=True); page.wait_for_timeout(150)
    check(json.loads(cle(page))['formats'] == ['amrap'] and len(ecritures) == n_av, 'le dernier choix ne se décoche pas (aucune écriture)')
    page.click('#wod-filtres-fermer'); page.wait_for_timeout(200)
    n_amrap = sum(1 for f in FORMATS.values() if f == 'amrap')
    check(len(lot(page)) == n_amrap < 5 and page.eval_on_selector_all('#wod-points .wod-point', 'e => e.length') == n_amrap
          and ('Seulement %d sur %d' % (n_amrap, len(FORMATS))) in page.inner_text('#wod-compte'),
          'moins de 5 WODs : %d cartes, %d points, message « Seulement »' % (n_amrap, n_amrap))
    # aucun WOD
    page.click('#wod-filtres-btn'); page.wait_for_timeout(150)
    page.click(choix(page, 'durations', '20a30')); page.wait_for_timeout(100)   # coché déjà : décoche
    page.click(choix(page, 'durations', '20a30')); page.wait_for_timeout(100)   # recoche
    for d in ('moins10', '10a15', '15a20'): page.click(choix(page, 'durations', d)); page.wait_for_timeout(100)
    page.click('#wod-filtres-fermer'); page.wait_for_timeout(200)
    check(page.is_visible('#wod-aucun') and page.text_content('#wod-aucun p').strip() == 'Aucun WOD ne correspond à tes filtres.'
          and not lot(page) and page.is_disabled('#wod-regenerer-btn'), 'aucun WOD : message clair, aucune carte, Régénérer inactif')
    page.click('#wod-aucun-filtres'); page.wait_for_timeout(150)
    check(page.is_visible('#wod-filtres'), 'le bouton du message ouvre les filtres')
    # rechargement : filtres gardés, ouverture sans écriture
    page.reload(); page.wait_for_timeout(400)
    avant = R.ls(page)
    page.click('.nav-btn[data-target="wod"]'); page.wait_for_timeout(200); page.click('#wod-filtres-btn'); page.wait_for_timeout(150)
    check(R.ls(page) == avant and page.get_attribute(choix(page, 'durations', '20a30'), 'aria-pressed') == 'true'
          and page.get_attribute(choix(page, 'formats', 'for_time'), 'aria-pressed') == 'false', 'rechargement : filtres gardés, aucune écriture à l’ouverture')
    page.click('#wod-filtres-tout'); page.wait_for_timeout(200)
    check(json.loads(cle(page)) == {'v': 1, 'equipment': ['barre', 'halteres', 'kettlebell', 'traction', 'corde', 'course', 'rameur', 'box', 'airbike'],
          'formats': ['for_time', 'amrap', 'emom', 'every_x'], 'durations': ['moins10', '10a15', '15a20', '20a30'],
          'modalities': ['mixed', 'weightlifting', 'gymnastics', 'bodyweight'], 'bodyParts': ['haut', 'bas', 'abdos', 'corps']}, 'Tout cocher : tous les filtres actifs')
    page.click('#wod-filtres-fermer'); page.wait_for_timeout(200)
    check(len(lot(page)) == 5, 'Tout cocher : de nouveau 5 cartes')
    # v236 : le filtre de modalité s'affiche « Cardio » ; identifiant interne et valeur stockée restent « mixed »
    page.click('#wod-filtres-btn'); page.wait_for_timeout(150)
    mod = page.eval_on_selector_all('#wod-filtres-groupes .wod-choix[data-champ="modalities"]', 'e => e.map(x => [x.getAttribute("data-valeur"), x.textContent.trim()])')
    check(mod == [['mixed', 'Cardio'], ['weightlifting', 'Haltérophilie'], ['gymnastics', 'Gymnastique'], ['bodyweight', 'Poids du corps']],
          'filtre de modalité : « Cardio » affiché, identifiant mixed inchangé (%s)' % mod)
    check('Mixte' not in page.inner_text('#wod-filtres-groupes'), 'filtres : plus aucun libellé « Mixte »')
    page.click(choix(page, 'modalities', 'mixed')); page.wait_for_timeout(200)
    k = cle(page)
    check(json.loads(k)['modalities'] == ['weightlifting', 'gymnastics', 'bodyweight'] and 'Cardio' not in k and 'Mixte' not in k,
          'décocher Cardio : ovryk.wodSettings garde les identifiants, aucun libellé stocké')
    page.click(choix(page, 'modalities', 'mixed')); page.wait_for_timeout(200)
    check(json.loads(cle(page))['modalities'] == ['mixed', 'weightlifting', 'gymnastics', 'bodyweight'], 'recocher Cardio : valeur « mixed » écrite comme avant')
    page.click('#wod-filtres-fermer'); page.wait_for_timeout(200)
    # matériel : un WOD n'apparaît que si TOUT son matériel est coché
    page.click('#wod-filtres-btn'); page.wait_for_timeout(150)
    page.click(choix(page, 'equipment', 'barre')); page.wait_for_timeout(150)
    page.click('#wod-filtres-fermer'); page.wait_for_timeout(200)
    vus = set()
    for _ in range(6):   # plusieurs Régénérer : le tirage reste dans la liste filtrée
        vus |= set(lot(page)); page.click('#wod-regenerer-btn'); page.wait_for_timeout(120)
    vus |= set(lot(page))
    sans_barre = set(page.evaluate("""(wods) => wods.filter(w => window.OVRYK_WOD_BIBLIOTHEQUE.profil(w).materiel.indexOf('barre') < 0).map(w => w.id)""", BASE['wods']))
    check(vus and vus <= sans_barre, 'barre décochée : seuls des WODs sans barre apparaissent (hors liste : %s, sans barre : %s)' % (sorted(vus - sans_barre), sorted(sans_barre)))
    check(not errors, 'aucune erreur JavaScript (%s)' % errors[:2])
    ctx.close()
    b.close()
R.done()
