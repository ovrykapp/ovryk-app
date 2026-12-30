"""Lot 20, A-1 : validation stricte d'un catalogue WOD (fonction partagée par l'import de l'app et l'outil).
Part du catalogue FICTIF de référence (dossier-lots/tests/fixtures/catalogue-wod-fictif.json, inventé) :
il doit être accepté, et chaque altération doit être refusée.
Usage : python3 test_wod_validation.py   (depuis n'importe où)"""
import json, os, subprocess, sys

RACINE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
# OVRYK_WOD_BIB : copie mutée de la bibliothèque (mutations_wod_validation.py), sinon le fichier suivi
BIB = os.environ.get('OVRYK_WOD_BIB') or os.path.join(RACINE, 'data', 'wod-bibliotheque.js')
FIX = os.path.join(RACINE, 'dossier-lots', 'tests', 'fixtures', 'catalogue-wod-fictif.json')
res = []
def check(c, m): res.append(bool(c)); print(('ok     ' if c else 'ECHEC  ') + m)

JS = r"""
require(process.argv[1]);
const B = globalThis.OVRYK_WOD_BIBLIOTHEQUE;
const cas = JSON.parse(require('fs').readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(cas.map(function (c) {
  let obj = null;
  try { obj = JSON.parse(c.texte); } catch (e) { return { ok: false, erreurs: ['JSON illisible'] }; }
  return B.valider(obj, c.texte);
})));
"""
base = json.load(open(FIX, encoding='utf-8'))
def copie(): return json.loads(json.dumps(base))
def premier_mvt(o): return next(c for c in o['wods'][0]['creneaux'] if 'mouvement' in c)

alterations = []
def alt(nom, f=None, texte=None):
    if texte is None:
        o = copie(); f(o); texte = json.dumps(o, ensure_ascii=False)
    alterations.append((nom, texte))

alt('JSON cassé', texte='{"version":1,"wods":[')
alt('pas un objet', texte='[1,2,3]')
alt('version 2', lambda o: o.__setitem__('version', 2))
alt('version absente', lambda o: o.pop('version'))
alt('clé inconnue au premier niveau', lambda o: o.__setitem__('date', '2030-01-01'))
alt('aucun WOD', lambda o: o.__setitem__('wods', []))
alt('trop de WODs (1001)', lambda o: o.__setitem__('wods', [dict(o['wods'][0], id='w%04d' % (i + 1)) for i in range(1001)]))
alt('fichier trop gros (plus de 512 Ko)', texte=json.dumps(base) + ' ' * 524300)
alt('nom trop long (41)', lambda o: o['wods'][1].__setitem__('nom', 'A' * 41))
alt('nom avec balise HTML', lambda o: o['wods'][1].__setitem__('nom', '<img src=x onerror=alert(1)>'))
alt('nom vide', lambda o: o['wods'][1].__setitem__('nom', '  '))
alt('nom sur un WOD sans nom', lambda o: o['wods'][0].__setitem__('nom', 'Libre'))
alt('identifiant invalide', lambda o: o['wods'][0].__setitem__('id', 'x1'))
alt('identifiant en double', lambda o: o['wods'][1].__setitem__('id', 'w0001'))
alt('catégorie inconnue', lambda o: o['wods'][0].__setitem__('categorie', 'secret'))
alt('format inconnu', lambda o: o['wods'][0].__setitem__('format', 'chipper'))
alt('type incohérent avec le format', lambda o: o['wods'][0].__setitem__('type', 'amrap'))
alt('clé inconnue dans un WOD', lambda o: o['wods'][0].__setitem__('note', 'texte libre'))
alt('clé inconnue dans un créneau', lambda o: premier_mvt(o).__setitem__('commentaire', 'texte libre'))
alt('mouvement inconnu', lambda o: premier_mvt(o).__setitem__('mouvement', 'Muscle-up'))
alt('mouvement presque exact (casse)', lambda o: premier_mvt(o).__setitem__('mouvement', 'deadlift'))
alt('mouvement hérité de l’objet', lambda o: premier_mvt(o).__setitem__('mouvement', 'toString'))
alt('rounds hors plage (101)', lambda o: o['wods'][0].__setitem__('rounds', 101))
alt('rounds non entier', lambda o: o['wods'][0].__setitem__('rounds', 2.5))
alt('répétitions hors plage (1001)', lambda o: premier_mvt(o).__setitem__('quantite', 1001))
alt('répétitions négatives', lambda o: premier_mvt(o).__setitem__('quantite', -5))
alt('quantité en texte', lambda o: premier_mvt(o).__setitem__('quantite', 'beaucoup'))
alt('charge hors plage (301 kg)', lambda o: premier_mvt(o).__setitem__('kg', 301))
alt('charge en texte', lambda o: premier_mvt(o).__setitem__('kg', '100'))
alt('charge sur un mouvement sans charge', lambda o: o['wods'][0]['creneaux'][1].__setitem__('kg', 10))
alt('unité incohérente', lambda o: premier_mvt(o).__setitem__('unite', 'cal'))
alt('distance hors plage', lambda o: o['wods'][0]['creneaux'][2].__setitem__('quantite', 20000))
alt('échelle absente', lambda o: o['wods'][1].pop('echelle'))
alt('échelle hors plage', lambda o: o['wods'][1].__setitem__('echelle', [21, 0]))
alt('EMOM sans station', lambda o: next(w for w in o['wods'] if w['format'] == 'emom')['creneaux'][0].pop('station'))
alt('EMOM sans durée', lambda o: next(w for w in o['wods'] if w['format'] == 'emom').pop('minutes'))
alt('every X sans intervalle', lambda o: next(w for w in o['wods'] if w['format'] == 'every_x').pop('intervalle'))
alt('créneaux vides', lambda o: o['wods'][0].__setitem__('creneaux', []))
alt('trop de créneaux (21)', lambda o: o['wods'][0].__setitem__('creneaux', [o['wods'][0]['creneaux'][1]] * 21))
alt('repos hors plage', lambda o: o['wods'][0]['creneaux'].append({'repos': 2000}))
alt('plus de 30 minutes', lambda o: o['wods'][0].__setitem__('rounds', 40))
# retouches-3 (v240)
def emom(o): return next(w for w in o['wods'] if w['format'] == 'emom' and w['type'] == 'stations')
def stations_max(o): return next(w for w in o['wods'] if w['type'] == 'stations_max')
alt('for time horloge sans horloge', lambda o: o['wods'][0].__setitem__('type', 'horloge'))
alt('secondes non entières (30.5 s)', lambda o: stations_max(o)['creneaux'][0].__setitem__('quantite', 30.5))
alt('mètres non entiers (200.5 m)', lambda o: o['wods'][0]['creneaux'][2].__setitem__('quantite', 200.5))
alt('calories non entières (15.5 cal)', lambda o: emom(o)['creneaux'][0].__setitem__('quantite', 15.5))
alt('charge à deux décimales (22.25 kg)', lambda o: premier_mvt(o).__setitem__('kg', 22.25))
alt('charge à une décimale hors demi-kilo (100.1 kg)', lambda o: premier_mvt(o).__setitem__('kg', 100.1))
alt('EMOM avec plus de stations que de minutes (3 stations, 2 min)', lambda o: emom(o).__setitem__('minutes', 2))

# témoins verts : ce qui doit rester accepté
acceptes = []
def ok_(nom, f):
    o = copie(); f(o); acceptes.append((nom, json.dumps(o, ensure_ascii=False)))
ok_('for time horloge avec horloge (10 min)', lambda o: (o['wods'][0].__setitem__('type', 'horloge'), o['wods'][0].__setitem__('horloge', 600)))
ok_('charge au demi-kilo (100.5 kg)', lambda o: premier_mvt(o).__setitem__('kg', 100.5))
ok_('charge au demi-kilo minimale (0.5 kg)', lambda o: premier_mvt(o).__setitem__('kg', 0.5))
ok_('EMOM 10 min à 3 stations (minutes non multiples)', lambda o: emom(o).__setitem__('minutes', 10))
ok_('EMOM 3 min à 3 stations (autant de minutes que de stations)', lambda o: emom(o).__setitem__('minutes', 3))
ok_('secondes entières (45 s)', lambda o: stations_max(o)['creneaux'][0].__setitem__('quantite', 45))

cas = [{'texte': json.dumps(base, ensure_ascii=False)}] + [{'texte': t} for _, t in alterations] + [{'texte': t} for _, t in acceptes]
p = subprocess.run(['node', '-e', JS, BIB], input=json.dumps(cas), capture_output=True, text=True)
r = json.loads(p.stdout)
check(r[0]['ok'], 'le catalogue fictif de référence est accepté (%s)' % r[0]['erreurs'][:2])
for (nom, _), v in zip(alterations, r[1:1 + len(alterations)]):
    check(not v['ok'], 'refusé : %s (%s)' % (nom, (v['erreurs'] or ['?'])[0]))
for (nom, _), v in zip(acceptes, r[1 + len(alterations):]):
    check(v['ok'], 'accepté (témoin) : %s (%s)' % (nom, v['erreurs'][:1]))

print()
print('%d contrôle(s) sur %d en échec' % (res.count(False), len(res)))
sys.exit(1 if res.count(False) else 0)
