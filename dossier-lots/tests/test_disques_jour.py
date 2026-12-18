"""Disques du jour : arrondi des charges de la SÉANCE EN COURS aux disques disponibles.
D1  sans réglage : charges d'avant (grille de 2,5 kg), aucun champ nouveau dans les données.
D2  arrondi sans 1,25 / sans 2,5 / sans les deux, sur Back Squat C6 et Deadlift C5, toutes les semaines de montée :
    chaque charge affichée = résultat d'une implémentation indépendante (plus proche faisable, égalité vers le bas,
    à 85 % ou plus jamais au-dessus de la cible) ; les % de la séance, les cycles et Réglages ne bougent pas.
D3  Chargement par côté : avec le réglage, jamais "il manque" ; sans réglage, avec 1,25.
D4  Ajuster la charge : pas du jour (+5 sans 1,25), séries suivantes décalées du même écart.
D5  série validée : charge figée (chargeKg) ; changer le réglage ensuite ne la bouge pas ; dé-validation : champ effacé.
D6  rechargement de la page : le réglage est conservé ; repère "Arrondi sans 1,25 kg" visible.
D7  fin de séance : séance non modifiée = aucune proposition d'écart ; série modifiée = écart mesuré contre la charge PRÉVUE.
D8  nouvelle séance : le réglage repart à zéro.
D9  export, import (validateBackupFile) et sauvegarde en ligne : les champs optionnels traversent ; un export sans ces champs reste identique.
Données FABRIQUÉES. Usage : python3 test_disques_jour.py <dossier de travail>."""
import json, copy, math
from restore_commun import *
from playwright.sync_api import sync_playwright

F = workdir()
BAR = 20.0; PLATES = [25, 20, 15, 10, 5, 2.5, 1.25]
def r_half_up(x): return math.floor(x + 0.5)
def raw_kg(rm, pct): return r_half_up(rm * pct / 100 / 2.5) * 2.5
def feasible(bar, plates):
    reach = {0}
    for w in plates:
        u = int(round(w * 100))
        reach |= {x + k for x in list(reach) for k in range(0, 25001, u)} if False else set()
    # somme de disques, nombre illimité, en centièmes de kg
    MAXU = 25000; ok = [False] * (MAXU + 1); ok[0] = True
    for w in plates:
        u = int(round(w * 100))
        for i in range(u, MAXU + 1):
            if ok[i - u]: ok[i] = True
    return [round(bar + 2 * i / 100.0, 2) for i in range(MAXU + 1) if ok[i]]
def ref_day(rm, pct, sans, modified=False, planned_pct=None):
    plates = [w for w in PLATES if w not in sans]
    loads = feasible(BAR, plates)
    kg = raw_kg(rm, pct)
    if modified: kg = round(rm * pct) / 100.0
    below = max(l for l in loads if l <= kg + 1e-6)
    if abs(below - kg) < 1e-6: return below
    above = min(l for l in loads if l > kg + 1e-6)
    if not modified and pct >= 85: return below
    return below if (kg - below) <= (above - kg) + 1e-9 else above
def fmt(x): return ('%g' % x).replace('.', ',')

def cyc(eid, cid, week, rm):
    c = copy.deepcopy(CYCLE); c.update({'exercise_id': eid, 'cycle_actif': cid, 'semaine_actuelle': week, 'one_rm_actuel': rm}); return c
def data_for(eid, name, cid, week, rm):
    d = dataset('dj', 1, 1)
    e = ex(eid, name); e['oneRepMax'] = rm
    d['exercises'] = [e]; d['routines'] = []; d['sessions'] = []; d['forceCycles'] = {eid: cyc(eid, cid, week, rm)}
    return d
def start(page):
    page.click('.nav-btn[data-target="dashboard"]'); page.wait_for_timeout(300)
    page.click('#today-cta'); page.wait_for_timeout(700)
def live(page):
    l = [s for s in jget(page, 'ovryk.sessions') if s['status'] == 'in_progress']
    return l[0] if l else None
def labels(page):
    out = []
    for t in page.locator('.live-card.is-open .haltero-set-kg').all_inner_texts():
        out.append(t.split('kg')[0].strip().replace('.', ','))
    return out
def apply_day(page, no125=False, no25=False):
    page.click('#day-plates-chip'); page.wait_for_timeout(250)
    if no125: page.click('#day-plates-no-125')
    if no25: page.click('#day-plates-no-25')
    page.click('#day-plates-apply-btn'); page.wait_for_timeout(350)
def pcts(page): return [s['percent1rm'] for s in live(page)['exercises'][0]['sets']]
def finish(page):
    page.click('#seance-finish-btn'); page.wait_for_timeout(250)
    page.click('#confirm-modal-confirm'); page.wait_for_timeout(900)
def validate_all(page):
    for _ in range(12):
        c = page.locator('.live-card.is-open button.live-set-circle.is-current')
        if c.count() == 0: break
        c.first.click(); page.wait_for_timeout(250)

CONFIGS = [('sans 1,25', [1.25]), ('sans 2,5', [2.5]), ('sans 1,25 ni 2,5', [1.25, 2.5])]

with sync_playwright() as p:
    b = p.chromium.launch()

    # ---- D1 : sans réglage
    ctx, page, errors = fresh(b, data_for('ex-bs', 'Back Squat', 'C6', 3, 110)); start(page)
    check(labels(page) == ['62,5', '65', '67,5', '70', '72,5'], 'D1 sans réglage : %s (grille de 2,5 kg d\'avant)' % labels(page))
    raw = json.dumps(jget(page, 'ovryk.sessions'))
    check('chargeKg' not in raw and 'disquesDuJour' not in raw, 'D1 aucun champ nouveau dans la séance sans réglage')
    check(page.inner_text('#day-plates-chip').strip() == 'Disques du jour', 'D1 repère : lien "Disques du jour" seul')
    check(not errors, 'D1 aucune erreur JS : %s' % errors[:1]); ctx.close()

    # ---- D2 : toutes les semaines de montée, 3 réglages, 2 mouvements
    bad = []; n = 0
    for (eid, name, cid, rm, weeks) in (('ex-bs', 'Back Squat', 'C6', 110, range(1, 7)), ('ex-dl', 'Deadlift', 'C5', 135, range(1, 7))):
        for week in weeks:
            for (cname, sans) in CONFIGS:
                ctx, page, errors = fresh(b, data_for(eid, name, cid, week, rm)); start(page)
                before_p = pcts(page); before_cyc = jget(page, 'ovryk.forceCycles'); before_set = jget(page, 'ovryk.settings')
                apply_day(page, 1.25 in sans, 2.5 in sans)
                got = labels(page); exp = [fmt(ref_day(rm, pc, sans)) for pc in before_p]
                n += 1
                if got != exp or pcts(page) != before_p or jget(page, 'ovryk.forceCycles') != before_cyc or jget(page, 'ovryk.settings') != before_set or errors:
                    bad.append((name, week, cname, got, exp))
                ctx.close()
    check(not bad, 'D2 %d séries de réglages (2 mouvements x 6 semaines x 3 réglages) : charges conformes à la référence, %% / cycles / Réglages inchangés %s' % (n, bad[:2]))

    # ---- D3 : Chargement par côté
    ctx, page, errors = fresh(b, data_for('ex-bs', 'Back Squat', 'C6', 3, 110)); start(page)
    t0 = page.locator('.live-plate-summary').first.inner_text()
    apply_day(page, True, False)
    t1 = page.locator('.live-plate-summary').first.inner_text()
    check('1,25' in t0, 'D3 avant (62,5 kg) : le disque de 1,25 est utilisé (%s)' % t0.replace('\n', ' '))
    all_ok = True
    for k in range(5):
        t = page.locator('.live-plate-summary').first.inner_text()
        if 'manque' in t or '1,25' in t: all_ok = False
        c = page.locator('.live-card.is-open button.live-set-circle.is-current')
        if c.count(): c.first.click(); page.wait_for_timeout(250)
    check(all_ok and 'manque' not in t1, 'D3 sans 1,25 : aucune carte "par côté" avec "il manque" ni disque de 1,25 (%s)' % t1.replace('\n', ' '))
    ctx.close()
    ctx, page, errors = fresh(b, data_for('ex-bs', 'Back Squat', 'C6', 3, 110)); start(page)
    validate_one = lambda: (page.locator('.live-card.is-open button.live-set-circle.is-current').first.click(), page.wait_for_timeout(250))
    validate_one(); validate_one(); validate_one()   # série 4 = 70 kg, 5 = 72,5 kg : 1,25 par côté
    validate_one()
    t = page.locator('.live-plate-summary').first.inner_text()
    check('1,25' in t, 'D3 sans réglage, série à 72,5 kg : le disque de 1,25 est utilisé (%s)' % t.replace('\n', ' '))
    ctx.close()

    # ---- D4 : Ajuster la charge au pas du jour
    ctx, page, errors = fresh(b, data_for('ex-bs', 'Back Squat', 'C6', 3, 110)); start(page)
    apply_day(page, True, False)
    page.locator('button', has_text='Ajuster la charge').first.click(); page.wait_for_timeout(250)
    check(page.locator('.haltero-charge-step', has_text='+5').count() == 1, 'D4 bouton "+5" (et non "+2,5") sans disque de 1,25')
    page.locator('.haltero-charge-step', has_text='+5').first.click(); page.wait_for_timeout(300)
    got = labels(page)
    check(got == ['65', '70', '70', '75', '75'], 'D4 +5 sur la série 1 : séries suivantes décalées du même écart : %s (attendu 65 70 70 75 75)' % got)
    s0 = live(page)['exercises'][0]['sets'][0]
    check(abs(s0['percent1rm'] - 65 / 110 * 100) < 0.01 and s0.get('plannedPercent1rm') is not None, 'D4 %% exact enregistré, %% prévu gardé (%s, prévu %s)' % (s0['percent1rm'], s0.get('plannedPercent1rm')))
    ctx.close()

    # ---- D5 / D6 : validation figée, rechargement
    ctx, page, errors = fresh(b, data_for('ex-bs', 'Back Squat', 'C6', 3, 110)); start(page)
    apply_day(page, True, False)
    page.locator('.live-card.is-open button.live-set-circle.is-current').first.click(); page.wait_for_timeout(300)
    s = live(page)['exercises'][0]['sets']
    check(s[0].get('done') and s[0].get('chargeKg') == 60 and s[1].get('chargeKg') is None, 'D5 série 1 validée : chargeKg = 60 (écrit seulement à la validation) : %s' % [x.get('chargeKg') for x in s])
    page.reload(); page.wait_for_timeout(500); page.click('.nav-btn[data-target="seance"]'); page.wait_for_timeout(300)
    check(page.inner_text('#day-plates-chip').strip() == 'Arrondi sans 1,25 kg', 'D6 après rechargement : repère "%s"' % page.inner_text('#day-plates-chip').strip())
    page.click('#day-plates-chip'); page.wait_for_timeout(250); page.click('#day-plates-no-125'); page.click('#day-plates-apply-btn'); page.wait_for_timeout(350)
    got = labels(page)
    check(got == ['60', '65', '67,5', '70', '72,5'], 'D5 réglage retiré : série 1 reste à 60 (faite), les autres reviennent à la grille de 2,5 : %s' % got)
    check(live(page)['exercises'][0].get('disquesDuJour') is None and live(page).get('disquesDuJour') is None, 'D5 champs du réglage retirés de la séance')
    page.click('#day-plates-chip'); page.wait_for_timeout(250); page.click('#day-plates-no-125'); page.click('#day-plates-apply-btn'); page.wait_for_timeout(350)
    page.locator('.live-card.is-open .live-set-circle.is-done').first.click(); page.wait_for_timeout(300)
    check(live(page)['exercises'][0]['sets'][0].get('chargeKg') is None and not live(page)['exercises'][0]['sets'][0].get('done'), 'D5 dé-validation : chargeKg effacé')
    check(not errors, 'D5/D6 aucune erreur JS : %s' % errors[:1]); ctx.close()

    # ---- D7 : fin de séance
    def run_session(modify):
        ctx, page, errors = fresh(b, data_for('ex-bs', 'Back Squat', 'C6', 3, 110)); start(page)
        apply_day(page, True, False)
        if modify:
            page.locator('button', has_text='Ajuster la charge').first.click(); page.wait_for_timeout(250)
            page.locator('.haltero-charge-step', has_text='+5').first.click(); page.wait_for_timeout(300)
        validate_all(page)
        page.click('#seance-finish-btn'); page.wait_for_timeout(250); page.click('#confirm-modal-confirm'); page.wait_for_timeout(1000)
        msg = page.inner_text('#confirm-modal-message') if page.is_visible('#confirm-modal-confirm') else ''
        adj = None
        if 'écart' in msg:
            page.click('#confirm-modal-cancel'); page.wait_for_timeout(300)
        res = (msg, jget(page, 'ovryk.forceCycles')['ex-bs'].get('ajustement_pct'), errors[:], jget(page, 'ovryk.sessions'))
        ctx.close(); return res
    msg0, adj0, err0, sess0 = run_session(False)
    check('écart' not in msg0 and adj0 is None and not err0, 'D7 séance sans modification, sans petits disques : aucune proposition d\'écart (%s)' % msg0[:60])
    msg1, adj1, err1, sess1 = run_session(True)
    check('+2,5 kg' in msg1 and not err1, 'D7 série modifiée : écart mesuré contre la charge PRÉVUE (72,5 prévu, 75 fait) : "%s"' % msg1[:80])
    check('chargeKg' in json.dumps(sess0) and 'disquesDuJour' in json.dumps(sess0), 'D7 la séance terminée garde chargeKg et disquesDuJour')

    # ---- D8 : nouvelle séance
    ctx, page, errors = fresh(b, data_for('ex-bs', 'Back Squat', 'C6', 3, 110)); start(page)
    apply_day(page, True, False); validate_all(page); finish(page)
    if page.is_visible('#confirm-modal-confirm'): page.click('#confirm-modal-cancel'); page.wait_for_timeout(300)
    page.evaluate("() => { const c = JSON.parse(localStorage.getItem('ovryk.forceCycles')); c['ex-bs'].semaine_actuelle = 3; localStorage.setItem('ovryk.forceCycles', JSON.stringify(c)); }")
    page.evaluate("() => { const s = JSON.parse(localStorage.getItem('ovryk.sessions')); s.forEach(x => { x.date = x.startedAt = x.completedAt = '2026-01-05T10:00:00.000Z'; }); localStorage.setItem('ovryk.sessions', JSON.stringify(s)); }")
    page.reload(); page.wait_for_timeout(500); page.reload(); page.wait_for_timeout(500)
    start(page)
    lv = live(page)
    check(lv is not None and lv.get('disquesDuJour') is None and lv['exercises'][0].get('disquesDuJour') is None and page.inner_text('#day-plates-chip').strip() == 'Disques du jour',
          'D8 nouvelle séance : réglage remis à zéro, repère "Disques du jour"')
    check(len(jget(page, 'ovryk.sessions')) == 2, 'D8 la séance précédente garde son réglage : %s' % [bool(x.get('disquesDuJour')) for x in jget(page, 'ovryk.sessions')])
    ctx.close()

    # ---- D9 : export, import, restauration
    ctx, page, errors = fresh(b, data_for('ex-bs', 'Back Squat', 'C6', 3, 110)); start(page)
    apply_day(page, True, False); validate_all(page); finish(page)
    if page.is_visible('#confirm-modal-confirm'): page.click('#confirm-modal-cancel'); page.wait_for_timeout(300)
    d = {k: jget(page, 'ovryk.' + k) for k in ('exercises', 'routines', 'sessions', 'settings', 'forceCycles', 'meta')}
    sess_src = [x for x in d['sessions'] if x['status'] == 'completed']
    has = 'chargeKg' in json.dumps(sess_src) and 'disquesDuJour' in json.dumps(sess_src)
    ctx.close()
    check(has, 'D9 séance fabriquée par l\'app avec chargeKg et disquesDuJour')
    folder = F / 'd9'; folder.mkdir(exist_ok=True)
    env = envelope(d); path = write_file(folder, 'avec-champs.json', json.dumps(env, ensure_ascii=False)) or (folder / 'avec-champs.json')
    ctx, page, errors = fresh(b, None); home(page)
    import_file(page, folder / 'avec-champs.json', 700)
    check(restore_open(page), 'D9 import : l\'écran de vérification s\'ouvre (validateBackupFile accepte les champs)')
    confirm_restore(page); wait_reload(page)
    after = jget(page, 'ovryk.sessions')
    check(after == d['sessions'], 'D9 après import : séances identiques, champs optionnels compris')
    # ré-export : contenu identique (un export sans les champs reste identique octet pour octet)
    d2 = copy.deepcopy(d)
    for sx in d2['sessions']:
        sx.pop('disquesDuJour', None)
        for e in sx['exercises']:
            e.pop('disquesDuJour', None)
            for st in e['sets']: st.pop('chargeKg', None)
    env2 = envelope(d2); write_file(folder, 'sans-champs.json', json.dumps(env2, ensure_ascii=False))
    ctx.close()
    ctx, page, errors = fresh(b, None); home(page)
    import_file(page, folder / 'sans-champs.json', 700); confirm_restore(page); wait_reload(page)
    after2 = jget(page, 'ovryk.sessions')
    check(after2 == d2['sessions'] and 'chargeKg' not in json.dumps(after2) and 'disquesDuJour' not in json.dumps(after2),
          'D9 export sans ces champs : importé identique, aucun champ ajouté')
    check(not errors, 'D9 aucune erreur JS : %s' % errors[:1]); ctx.close()
done()
