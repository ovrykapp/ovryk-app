"""Recalcul de fin de séance (v200) : l'écart se mesure sur TOUTES les séries modifiées et réussies, contre le schéma de BASE.
E1  calcul pur : moyenne des écarts des séries modifiées et réussies ; une série ratée, non faite ou d'échauffement est ignorée.
E2  mesuré contre le schéma de base : avec un ajustement déjà accepté de +2,5 kg, une série à +5 kg du schéma donne +5 kg (pas +2,5).
E3  de bout en bout : +2,5 kg en S3 accepté, puis +2,5 kg de plus en S4 accepté => S5 à +5 kg par rapport au gabarit.
E4  une séance sans série modifiée ne propose rien ; l'ajustement existant reste.
Données FABRIQUÉES (Back Squat, cycle C5, 1RM 100). Usage : python3 test_ecart_cumule.py <dossier de travail>."""
import json, copy
from restore_commun import *
from playwright.sync_api import sync_playwright
F = workdir()

def data_for(week, adj=None, frm=None):
    d = dataset('ec', 1, 1)
    e = ex('ex-bs', 'Back Squat'); e['oneRepMax'] = 100
    c = copy.deepcopy(CYCLE); c.update({'exercise_id': 'ex-bs', 'cycle_actif': 'C5', 'semaine_actuelle': week, 'one_rm_actuel': 100})
    if adj is not None: c['ajustement_pct'] = adj; c['ajustement_depuis_semaine'] = frm
    d['exercises'] = [e]; d['routines'] = []; d['sessions'] = []; d['forceCycles'] = {'ex-bs': c}
    return d
def start(page):
    page.click('.nav-btn[data-target="dashboard"]'); page.wait_for_timeout(300)
    page.click('#today-cta'); page.wait_for_timeout(700)
def validate_all(page):
    for _ in range(12):
        c = page.locator('.live-card.is-open button.live-set-circle.is-current')
        if c.count() == 0: break
        c.first.click(); page.wait_for_timeout(250)
def modify_first(page, label):
    page.locator('button', has_text='Ajuster la charge').first.click(); page.wait_for_timeout(250)
    page.locator('.haltero-charge-step', has_text=label).first.click(); page.wait_for_timeout(300)
def finish_get_prompt(page):
    page.click('#seance-finish-btn'); page.wait_for_timeout(250); page.click('#confirm-modal-confirm'); page.wait_for_timeout(1000)
    return page.inner_text('#confirm-modal-message') if page.is_visible('#confirm-modal-confirm') else ''
def kgs(week_sets, rm=100): return [round(s['percent'] * rm / 100 / 2.5) * 2.5 for s in week_sets]
def week_kgs(page, week, rm=100):
    return page.evaluate("([w]) => { const c = OvrykDB.getForceCycle('ex-bs'); return getCycleWeekAtForTest(c, w); }", [week]) if False else None

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx, page, errors = fresh(b, data_for(3)); page.wait_for_timeout(300)
    def diff(sets, cycle=None):
        sex = {'exerciseId': 'ex-bs', 'oneRepMaxSnapshot': 100, 'cycleIdUsed': 'C5', 'cycleWeekUsed': 3, 'sets': sets}
        return page.evaluate("([sex, c]) => window.__ovrykTest.sessionAdjustDiffKg(sex, c)", [sex, cycle])
    base3 = [s['percent'] for s in __import__('json').loads(page.evaluate("() => JSON.stringify(getCycleWeekAtTest ? 1 : 1)")) ] if False else None
    # semaine 3 de C5 : vagues 3-2-1 à 74, 79, 84 (x2)
    pcts = [74, 79, 84, 74, 79, 84]
    def mk(i, plus, **kw):
        s = {'percent1rm': pcts[i] + plus, 'plannedPercent1rm': pcts[i], 'done': True, 'result': 'ok'}; s.update(kw); return s
    sets = [mk(i, 2.5) for i in range(6)]
    check(diff(sets) == 2.5, 'E1 six séries à +2,5 kg : écart +2,5 kg (%s)' % diff(sets))
    sets2 = [mk(0, 5), mk(1, 5), mk(2, 5), mk(3, 0, plannedPercent1rm=None), mk(4, 0, plannedPercent1rm=None), mk(5, 0, plannedPercent1rm=None)]
    for s in sets2[3:]: s.pop('plannedPercent1rm', None)
    check(diff(sets2) == 5, 'E1 trois séries modifiées à +5 kg, trois intactes : écart +5 kg, pas la moyenne des six (%s)' % diff(sets2))
    sets3 = [mk(0, 5), mk(1, 5), mk(2, 5, result='fail'), mk(3, 5, done=False), mk(4, 0), mk(5, 5, warmup=True)]
    sets3[4]['plannedPercent1rm'] = 79
    check(diff(sets3) == 2.5, 'E1 mélange : ratée, non faite et échauffement ignorés, moyenne (+5, +5, 0) = +3,3 arrondi à +2,5 (%s)' % diff(sets3))
    # E2 : le schéma de base ignore l'ajustement déjà accepté
    cyc_adj = copy.deepcopy(data_for(3, 2.5, 3)['forceCycles']['ex-bs'])
    adj_pcts = [74 + 2.5, 79 + 2.5, 84 + 2.5, 74 + 2.5, 79 + 2.5, 84 + 2.5]
    sets4 = [{'percent1rm': a + 2.5, 'plannedPercent1rm': a, 'done': True, 'result': 'ok'} for a in adj_pcts]
    check(diff(sets4, cyc_adj) == 5, 'E2 ajustement +2,5 déjà accepté, série à +2,5 de plus : écart mesuré contre le schéma de base = +5 kg (%s)' % diff(sets4, cyc_adj))
    check(diff(sets4, None) == 2.5, 'E2 sans cycle lisible : repli sur la charge prévue (+2,5 kg) (%s)' % diff(sets4, None))
    check(not errors, 'E1/E2 aucune erreur JS %s' % errors[:1]); ctx.close()

    # E3 : de bout en bout
    ctx, page, errors = fresh(b, data_for(3)); start(page)
    modify_first(page, '+2,5'); validate_all(page)
    msg = finish_get_prompt(page)
    check('+2,5 kg' in msg, 'E3 S3 : proposition +2,5 kg : "%s"' % msg[:70])
    page.click('#confirm-modal-confirm'); page.wait_for_timeout(500)
    cy = jget(page, 'ovryk.forceCycles')['ex-bs']
    check(abs(cy['ajustement_pct'] - 2.5) < 0.01 and cy['ajustement_depuis_semaine'] == 4, 'E3 S3 : ajustement enregistré +2,5 points à partir de S4 (%s, S%s)' % (cy['ajustement_pct'], cy['ajustement_depuis_semaine']))
    # S4 : nouvelle semaine civile
    page.evaluate("() => { const c = JSON.parse(localStorage.getItem('ovryk.forceCycles')); c['ex-bs'].semaine_actuelle = 4; localStorage.setItem('ovryk.forceCycles', JSON.stringify(c)); const s = JSON.parse(localStorage.getItem('ovryk.sessions')); s.forEach(x => { x.date = x.startedAt = x.completedAt = '2026-01-05T10:00:00.000Z'; }); localStorage.setItem('ovryk.sessions', JSON.stringify(s)); }")
    page.reload(); page.wait_for_timeout(500); page.reload(); page.wait_for_timeout(500)
    start(page)
    pc4 = [s['percent1rm'] for s in [x for x in jget(page, 'ovryk.sessions') if x['status'] == 'in_progress'][0]['exercises'][0]['sets']]
    # C5 S4 de base : 76, 81, 85 ; avec +2,5 kg d'ajustement (2,5 points pour 1RM 100)
    check(pc4[0] == 78.5 and pc4[2] == 87.5, 'E3 S4 : séance au schéma ajusté (%s)' % pc4)
    modify_first(page, '+2,5'); validate_all(page)
    msg = finish_get_prompt(page)
    check('+5 kg' in msg, 'E3 S4 : +2,5 kg de plus => proposition +5 kg par rapport au schéma de base : "%s"' % msg[:70])
    page.click('#confirm-modal-confirm'); page.wait_for_timeout(500)
    cy = jget(page, 'ovryk.forceCycles')['ex-bs']
    check(abs(cy['ajustement_pct'] - 5) < 0.01 and cy['ajustement_depuis_semaine'] == 5, 'E3 S4 : ajustement enregistré +5 points à partir de S5 (%s)' % cy['ajustement_pct'])
    s5 = page.evaluate("() => { const c = OvrykDB.getForceCycle('ex-bs'); return null; }")
    # S5 de base C5 : 78, 83, 87 (x2) ; kg attendus = base + 5
    page.evaluate("() => { const c = JSON.parse(localStorage.getItem('ovryk.forceCycles')); c['ex-bs'].semaine_actuelle = 5; localStorage.setItem('ovryk.forceCycles', JSON.stringify(c)); const s = JSON.parse(localStorage.getItem('ovryk.sessions')); s.forEach(x => { x.date = x.startedAt = x.completedAt = '2026-01-12T10:00:00.000Z'; }); localStorage.setItem('ovryk.sessions', JSON.stringify(s)); }")
    page.reload(); page.wait_for_timeout(500); page.reload(); page.wait_for_timeout(500)
    start(page)
    pc5 = [s['percent1rm'] for s in [x for x in jget(page, 'ovryk.sessions') if x['status'] == 'in_progress'][0]['exercises'][0]['sets']]
    base5 = [78, 83, 87, 78, 83, 87]
    check([round(x * 100) / 100 for x in pc5] == [b_ + 5 for b_ in base5], 'E3 S5 : +5 kg cumulés par rapport au gabarit, pas +2,5 (%s)' % pc5)
    check(not errors, 'E3 aucune erreur JS %s' % errors[:1]); ctx.close()

    # E4 : séance sans modification
    ctx, page, errors = fresh(b, data_for(4, 2.5, 4)); start(page)
    validate_all(page)
    msg = finish_get_prompt(page)
    cy = jget(page, 'ovryk.forceCycles')['ex-bs']
    check('écart' not in msg and abs(cy['ajustement_pct'] - 2.5) < 0.01, 'E4 aucune série modifiée : aucune proposition, ajustement existant conservé (%s)' % cy['ajustement_pct'])
    check(not errors, 'E4 aucune erreur JS %s' % errors[:1]); ctx.close()
done()
