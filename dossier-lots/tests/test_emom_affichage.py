"""Lot EMOM, livraison 1 (affichage seul) : libelles des semaines a depart fixe,
barre « Prochaine serie », C14 absent du choix manuel pour un mouvement technique.
Donnees FABRIQUEES (catalogue par defaut), aucun export, aucun reseau.
Usage : python3 test_emom_affichage.py <index.html>   (fichier local, pas de serveur)"""
import sys, json, tempfile, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else 'index.html').resolve()
TMP = Path(tempfile.mkdtemp(prefix='ovryk-emom-'))
res = []
def check(c, m): res.append(bool(c)); print(('ok     ' if c else 'ECHEC  ') + m)

html = SRC.read_text(encoding='utf-8')
marker = "\n  runMuscuPurgeIfNeeded();\n"
assert html.count(marker) == 1
html = html.replace(marker, "\n  window.__t = { describeIntervalWeek: describeIntervalWeek, getIntervalInfo: getIntervalInfo, programmeRestLabel: programmeRestLabel, restLabelForSet: restLabelForSet, startRestTimer: startRestTimer, stopRestTimer: stopRestTimer, resume: resumeRestTimerFromStorage, setActive: function (v) { activeSession = v; }, openCycleEndPage: openCycleEndPage, cycleLabel: cycleLabel, FORCE_CYCLES: FORCE_CYCLES, INTERVAL_WEEKS: INTERVAL_WEEKS };" + marker)
COPY = TMP / 'index.html'
COPY.write_text(html, encoding='utf-8')
if (SRC.parent / 'assets').exists(): shutil.copytree(SRC.parent / 'assets', TMP / 'assets')

def cycle_entry(ex_id, cycle='C6', rm=100):
    now = '2026-11-30T18:00:00.000Z'
    return {'exercise_id': ex_id, 'cycle_actif': cycle, 'one_rm_actuel': rm, 'semaine_actuelle': 7,
            'historique_1rm': [{'date': now, 'valeur': rm}],
            'historique_cycles': [{'cycle': cycle, 'debut': now, 'fin': now, 'seances': 6, 'seances_prevues': 7, 'reussite_pct': 90, 'one_rm_avant': rm - 5, 'one_rm_apres': rm}],
            'prochain_cycle': 'C7', 'en_attente_de_validation': True, 'semaines_modifiees': {}, 'test_report_used': False, 'decalage_semaines': 0}

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844})
    pg = ctx.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(COPY.as_uri()); pg.wait_for_timeout(400)

    # --- textes de la table, calcules sans lire la phase ---
    T = lambda cid, n: pg.evaluate("([c,n]) => window.__t.describeIntervalWeek(c, window.__t.FORCE_CYCLES[c][n-1])", [cid, n])
    exp = {('C41', 3): 'EMOM : 2 reps toutes les minutes pendant 6 min',
           ('C45', 3): 'EMOM : 1 rep toutes les minutes pendant 8 min',
           ('C50', 2): 'EMOM : 3 reps toutes les minutes pendant 6 min',
           ('C7', 3): 'Départ fixe : 2 reps toutes les 90 s pendant 7 min 30',
           ('C17', 3): 'Départ fixe : 1 rep toutes les 2 min pendant 12 min',
           ('C3', 1): 'EMOM : 2 reps toutes les minutes pendant 8 min'}
    for (cid, n), txt in exp.items(): check(T(cid, n) == txt, '%s S%d : %s' % (cid, n, txt))
    check('charge croissante' in T('C14', 7), 'C14 : escalier signale « charge croissante »')
    check(T('C16', 1).startswith("Bloc EMOM d'échauffement"), "C16 : seul le bloc d'échauffement est dit EMOM")
    check(pg.evaluate("() => window.__t.describeIntervalWeek('C41', window.__t.FORCE_CYCLES['C41'][0])") is None, 'semaine hors table : aucun texte EMOM')
    # toutes les semaines de la table ont un texte, sans emoji ni tiret long
    allt = pg.evaluate("() => { const o = []; Object.keys(window.__t.INTERVAL_WEEKS).forEach(c => Object.keys(window.__t.INTERVAL_WEEKS[c]).forEach(n => o.push(window.__t.describeIntervalWeek(c, window.__t.FORCE_CYCLES[c][n-1]))));  return o; }")
    check(len(allt) == 42 and all(allt) and not any('–' in t or '—' in t for t in allt), '42 semaines à départ fixe, toutes avec un texte sans tiret long')

    # --- ligne du programme ---
    L = lambda cid, n: pg.evaluate("([c,n]) => window.__t.programmeRestLabel(c, window.__t.FORCE_CYCLES[c][n-1])", [cid, n])
    check(L('C41', 3).startswith('EMOM'), 'programme : semaine EMOM sans « Repos 1:00 » trompeur')
    check(L('C41', 1).startswith('Repos'), 'programme : semaine ordinaire garde « Repos ... »')
    check('puis repos' in L('C16', 1), 'programme C16 : le repos de la semaine reste dit apres le bloc')

    # --- barre de repos ---
    before = pg.evaluate("() => localStorage.getItem('ovryk.restTimer')")
    pg.evaluate("() => window.__t.startRestTimer('Back Squat', 90)")
    name = pg.inner_text('#rest-timer-name'); st = json.loads(pg.evaluate("() => localStorage.getItem('ovryk.restTimer')"))
    check(name.lower().startswith('repos'), 'barre ordinaire : « Repos · nom » (%s)' % name)
    check('libelle' not in st, "état du minuteur ordinaire inchangé (pas de champ « libelle »)")
    pg.evaluate("() => window.__t.stopRestTimer()")
    pg.evaluate("() => window.__t.startRestTimer('Snatch', 60, 'Prochaine série')")
    name = pg.inner_text('#rest-timer-name'); st = json.loads(pg.evaluate("() => localStorage.getItem('ovryk.restTimer')"))
    check(name.lower().startswith('prochaine série'), 'barre EMOM : « Prochaine série · nom » (%s)' % name)
    check(st.get('libelle') == 'Prochaine série', 'libellé conservé pour la reprise après rechargement')
    # reprise après rechargement : on simule l'état disque, séance active posée à la main
    def resume(libelle):
        pg.evaluate("() => window.__t.stopRestTimer()")
        pg.evaluate("(l) => { const s = {nom: 'Snatch', total: 60, finLe: Date.now() + 40000, seanceId: null}; if (l !== null) s.libelle = l; localStorage.setItem('ovryk.restTimer', JSON.stringify(s)); window.__t.setActive({id: 'x'}); window.__t.resume(); }", libelle)
        n = pg.inner_text('#rest-timer-name')
        pg.evaluate("() => { window.__t.stopRestTimer(); window.__t.setActive(null); }")
        return n.lower()
    check(resume('Prochaine série').startswith('prochaine série'), 'reprise : le libellé est repris')
    check(resume(12345).startswith('repos'), 'reprise, libellé invalide (nombre) : retombe sur « Repos »')
    check(resume('x' * 80).startswith('repos'), 'reprise, libellé trop long : retombe sur « Repos »')
    check(resume(None).startswith('repos'), 'reprise, ancien état sans libellé : « Repos »')

    # étiquette selon la série
    R = lambda sex, st_: pg.evaluate("([a,b]) => window.__t.restLabelForSet(a, b)", [sex, st_])
    check(R({'cycleIdUsed': 'C41', 'cycleWeekUsed': 3}, {'reps': 2}) == 'Prochaine série', 'semaine EMOM : « Prochaine série »')
    check(R({'cycleIdUsed': 'C41', 'cycleWeekUsed': 1}, {'reps': 2}) == 'Repos', 'semaine ordinaire : « Repos »')
    check(R({'cycleIdUsed': 'C16', 'cycleWeekUsed': 1}, {'reps': 1, 'warmup': True}) == 'Prochaine série', 'C16 : série du bloc EMOM')
    check(R({'cycleIdUsed': 'C16', 'cycleWeekUsed': 1}, {'reps': 2}) == 'Repos', 'C16 : série de travail = repos ordinaire')
    check(R({}, {'reps': 2}) == 'Repos', 'sans cycle : « Repos »')
    ctx.close()

    # --- C14 exclu du choix manuel pour un mouvement technique, pas pour les autres ---
    def chooser(ex_id):
        c2 = b.new_context(viewport={'width': 390, 'height': 844}); q = c2.new_page()
        q.goto(COPY.as_uri()); q.wait_for_timeout(400)
        q.evaluate("""([ex_id, entry]) => {
          const ex = JSON.parse(localStorage.getItem('ovryk.exercises'));
          ex.forEach(e => { if (e.category === 'Lifting') e.oneRepMax = 60; });
          localStorage.setItem('ovryk.exercises', JSON.stringify(ex));
          const o = {}; o[ex_id] = entry; localStorage.setItem('ovryk.forceCycles', JSON.stringify(o));
        }""", [ex_id, cycle_entry(ex_id)])
        q.reload(); q.wait_for_timeout(500)
        q.evaluate("(id) => window.__t.openCycleEndPage(id)", ex_id); q.wait_for_timeout(300)
        rows = q.evaluate("() => Array.from(document.querySelectorAll('.cycle-end-choose-toggle + .exercise-list .picker-row')).map(r => r.textContent)")
        lab = q.evaluate("() => window.__t.cycleLabel('C14')")
        ref = q.evaluate("() => window.__t.cycleLabel('C13')")
        c2.close()
        return rows, lab, ref
    for ex_id, tech in (('ex-power-snatch', True), ('ex-power-clean', True), ('ex-push-jerk', True), ('ex-deadlift', False), ('ex-back-squat', False)):
        rows, lab, ref = chooser(ex_id)
        has14 = any(r.startswith(lab + ' ') or r.startswith(lab + '·') for r in rows)
        has13 = any(r.startswith(ref) for r in rows)
        check(len(rows) > 20 and has13, '%s : liste de choix présente (%d cycles)' % (ex_id, len(rows)))
        check(has14 != tech, '%s : C14 %s' % (ex_id, 'absent (mouvement technique)' if tech else 'toujours proposé'))
    b.close()

check(not errs, 'aucune erreur JavaScript')
print('\n%d contrôle(s) sur %d en échec' % (res.count(False), len(res)))
sys.exit(1 if res.count(False) else 0)
