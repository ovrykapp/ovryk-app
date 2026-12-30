"""LOT-25, L-1 (constat 2 du second audit des cycles liés au programme, 2026-10-17) : recopie du 1RM validé
(writeValidatedOneRMs, règle A) quand une écriture échoue. Jusqu'ici, le try/catch autour de
OvrykDB.updateExerciseOneRepMax n'était jamais exercé et le cas « première recopie réussie, seconde en échec »
n'était pas testé.
  W1 témoin : deux cycles testés, les deux 1RM validés sont recopiés, rien d'autre ne bouge
  W2 la seconde recopie lève une exception : identifiant du second renvoyé, aucune erreur JavaScript, premier 1RM
     recopié, second intact, cycles intacts octet pour octet, aucune écriture mise en attente
  W3 la seconde écriture est refusée par le stockage : même résultat (refus attrapé par writeJSON)
  W4 la première recopie lève une exception : identifiant du premier renvoyé, le second n'est même pas tenté
Données fabriquées (bibliothèque d'exercices par défaut), aucune donnée réelle.
Usage : python3 test_recopie_1rm.py <index.html>   (copie de test avec accès aux fonctions internes ; serveur inutile)"""
import sys, json, tempfile, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else 'index.html').resolve()
TMP = Path(tempfile.mkdtemp(prefix='ovryk-recopie-'))
html = SRC.read_text(encoding='utf-8')
marker = "\n  runMuscuPurgeIfNeeded();\n"
assert html.count(marker) == 1
html = html.replace(marker, "\n  window.__t = { writeValidated: writeValidatedOneRMs, pending: function () { return Object.keys(pendingWrites); } };\n  runMuscuPurgeIfNeeded();\n")
COPY = TMP / 'index.html'; COPY.write_text(html, encoding='utf-8')
if (SRC.parent / 'assets').exists(): shutil.copytree(SRC.parent / 'assets', TMP / 'assets')
if (SRC.parent / 'data').exists(): shutil.copytree(SRC.parent / 'data', TMP / 'data')
res = []
def check(c, m): res.append(bool(c)); print(('ok     ' if c else 'ECHEC  ') + m)

A, B = 'ex-hang-power-clean', 'ex-power-clean'
def cy(eid, start, now):
    return {'exercise_id': eid, 'cycle_actif': 'C25', 'one_rm_actuel': now, 'semaine_actuelle': 7,
            'historique_1rm': [{'date': '2026-11-30T18:00:00.000Z', 'valeur': start}],
            'historique_cycles': [{'cycle': 'C25', 'one_rm_avant': start, 'one_rm_apres': now}], 'prochain_cycle': None,
            'en_attente_de_validation': True, 'semaines_modifiees': {}, 'test_report_used': False, 'decalage_semaines': 0}
CYCLES = {A: cy(A, 70, 77.5), B: cy(B, 80, 85)}

def load(b):
    ctx = b.new_context(viewport={'width': 390, 'height': 844})
    pg = ctx.new_page(); pg.errors = []
    pg.on('pageerror', lambda e: pg.errors.append(str(e)))
    pg.goto(COPY.as_uri()); pg.wait_for_timeout(400)
    pg.evaluate("""(cycles) => {
      const ex = JSON.parse(localStorage.getItem('ovryk.exercises'));
      ex.forEach(e => { if (e.category === 'Lifting') { e.oneRepMax = null; delete e.oneRepMaxEstimated; } });
      ex.find(e => e.id === 'ex-hang-power-clean').oneRepMax = 70;
      ex.find(e => e.id === 'ex-power-clean').oneRepMax = 80;
      localStorage.setItem('ovryk.exercises', JSON.stringify(ex));
      localStorage.setItem('ovryk.forceCycles', JSON.stringify(cycles));
    }""", CYCLES)
    pg.reload(); pg.wait_for_timeout(500)
    return pg
def rm(pg, i): return pg.evaluate("(i) => JSON.parse(localStorage.getItem('ovryk.exercises')).find(e => e.id === i).oneRepMax", i)
def cycles(pg): return pg.evaluate("() => localStorage.getItem('ovryk.forceCycles')")
def ecrire(pg):
    """résultat de writeValidatedOneRMs, ou « EXCEPTION … » si elle lève (le test échoue proprement, sans plantage)"""
    return pg.evaluate("() => { try { return window.__t.writeValidated(['ex-hang-power-clean', 'ex-power-clean']); } catch (e) { return 'EXCEPTION ' + e.message; } }")
def appels(pg): return pg.evaluate("() => window.__appels || []")

LEVE = """(cible) => { window.__appels = []; const o = window.OvrykDB.updateExerciseOneRepMax;
  window.OvrykDB.updateExerciseOneRepMax = function (id) { window.__appels.push(id);
    if (id === cible) throw new Error('recopie impossible (test)'); return o.apply(this, arguments); }; }"""
REFUSE_2E = """() => { window.__appels = []; let n = 0; const o = Storage.prototype.setItem;
  Storage.prototype.setItem = function (k, v) { if (k === 'ovryk.exercises' && ++n === 2) { const e = new Error('plein'); e.name = 'QuotaExceededError'; throw e; }
    return o.call(this, k, v); }; }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    try:
        # W1 témoin
        pg = load(b); fc = cycles(pg)
        r = ecrire(pg)
        check(r is None and rm(pg, A) == 77.5 and rm(pg, B) == 85 and cycles(pg) == fc and not pg.errors,
              'W1 témoin : deux 1RM validés recopiés (77,5 et 85), cycles intacts (%s, %s)' % (r, pg.errors[:1]))
        pg.context.close()

        # W2 seconde recopie en exception
        pg = load(b); fc = cycles(pg); pg.evaluate(LEVE, B)
        r = ecrire(pg)
        check(r == B and not pg.errors, 'W2 seconde recopie en exception : identifiant du second renvoyé, aucune erreur JavaScript (%s, %s)' % (r, pg.errors[:1]))
        check(rm(pg, A) == 77.5 and rm(pg, B) == 80 and cycles(pg) == fc and appels(pg) == [A, B],
              'W2 premier 1RM recopié, second intact (80), cycles intacts octet pour octet')
        check(pg.evaluate("() => window.__t.pending()") == [], 'W2 aucune écriture mise en attente')
        pg.context.close()

        # W3 seconde écriture refusée par le stockage
        pg = load(b); fc = cycles(pg); pg.evaluate(REFUSE_2E)
        r = ecrire(pg)
        check(r == B and not pg.errors, 'W3 seconde écriture refusée : identifiant du second renvoyé, aucune erreur JavaScript (%s, %s)' % (r, pg.errors[:1]))
        check(rm(pg, A) == 77.5 and rm(pg, B) == 80 and cycles(pg) == fc, 'W3 premier 1RM recopié, second intact, cycles intacts')
        check(pg.evaluate("() => window.__t.pending()") == [], 'W3 refus dans la transaction : aucune écriture mise en attente')
        pg.context.close()

        # W4 première recopie en exception
        pg = load(b); fc = cycles(pg); pg.evaluate(LEVE, A)
        r = ecrire(pg)
        check(r == A and appels(pg) == [A] and rm(pg, A) == 70 and rm(pg, B) == 80 and cycles(pg) == fc and not pg.errors,
              'W4 première recopie en exception : identifiant du premier renvoyé, second jamais tenté, rien écrit (%s, %s)' % (r, appels(pg)))
        pg.context.close()
    finally:
        b.close()
        shutil.rmtree(TMP, ignore_errors=True)

print()
print('%d/%d' % (res.count(True), len(res)))
sys.exit(1 if res.count(False) else 0)
