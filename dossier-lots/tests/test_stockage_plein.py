"""Stockage plein (lot « stockage plein ») : une écriture refusée par le navigateur (QuotaExceededError simulé sur setItem)
ne fait plus perdre de données en silence.
S1 démarrage : seules les copies du jour (ovryk.backup.*) échouent : l'app démarre quand même, bandeau clair, données intactes.
S2 série : le stockage est plein pendant la saisie : la séance reste en mémoire (export complet), UN seul bandeau (texte stable
   après plusieurs séries), bouton Exporter maintenant, reprise après libération de la place.
S3 fin de séance : l'écriture de ovryk.sessions échoue : le cycle n'avance PAS ; une fois l'écriture réussie il avance UNE seule fois.
S4 autres chemins (cycles, 1RM/exercices, routines, réglages) via la couche d'écriture : valeur gardée en mémoire et relue, un seul bandeau, reprise.
S5 minuteur de repos : échec silencieux voulu, aucun plantage, le minuteur continue.
S6 import/restauration : échec à chaque position de clé : état d'avant remis octet pour octet, aucune écriture à moitié faite.
S7 Réglages : ligne « Stockage utilisé » (estimation), avertissement au-delà de 3,5 millions de caractères, vérification de l'espace libre.
S8 suppression des copies du jour de plus de 14 jours : ne touche jamais aux clés principales ni aux 14 derniers jours ni aux clés étrangères.
Données FABRIQUÉES. Usage : python3 test_stockage_plein.py <dossier de travail>   (serveur local sur le port 8765)."""
import json, re, shutil, tempfile
from pathlib import Path
from restore_commun import *
from playwright.sync_api import sync_playwright

F = workdir()
# échec simulé : window.__block = liste de préfixes de clés refusées (vide : tout passe) ; __log = écritures refusées
Q = """(function () {
  window.__block = []; window.__once = []; window.__log = [];
  var orig = Storage.prototype.setItem;
  Storage.prototype.setItem = function (k, v) {
    k = String(k);
    var oi = window.__once.indexOf(k);
    if (oi !== -1) { window.__once.splice(oi, 1); window.__log.push(k); var e0 = new Error('QuotaExceededError simulé'); e0.name = 'QuotaExceededError'; throw e0; }
    for (var i = 0; i < window.__block.length; i++) {
      if (k.indexOf(window.__block[i]) === 0) { window.__log.push(k); var e = new Error('QuotaExceededError simulé'); e.name = 'QuotaExceededError'; throw e; }
    }
    return orig.apply(this, arguments);
  };
})();"""
Q_FULL_AT_START = Q.replace("window.__block = [];", "window.__block = ['ovryk.backup.'];")

def cyc_data():
    d = dataset('sp', 1, 1)
    e = ex('ex-fab-l', 'Squat fabriqué'); e['oneRepMax'] = 100
    d['exercises'] = [e]; d['routines'] = []; d['sessions'] = []
    d['forceCycles'] = {'ex-fab-l': dict(CYCLE, exercise_id='ex-fab-l')}
    return d
def week(page):
    v = jget(page, 'ovryk.forceCycles'); return v['ex-fab-l']['semaine_actuelle'] if v and 'ex-fab-l' in v else None
def block(page, prefixes): page.evaluate("(p) => { window.__block = p; }", prefixes)
def block_once(page, keys): page.evaluate("(p) => { window.__once = p; }", keys)
def banner(page):
    return {'visible': page.is_visible('#storage-banner'), 'text': page.inner_text('#storage-banner-text') if page.is_visible('#storage-banner') else '',
            'count': page.evaluate("() => document.querySelectorAll('#storage-banner').length")}
def start_live(page):
    page.click('.nav-btn[data-target="seance"]'); page.wait_for_timeout(250)
    page.click('#seance-start-empty-btn'); page.wait_for_timeout(400)
    page.click('#seance-add-exercise-btn'); page.wait_for_timeout(300)
    page.locator('#seance-exercise-picker .picker-row', has_text='Squat fabriqué').first.click(); page.wait_for_timeout(600)
    if page.is_visible('#confirm-modal-confirm'): page.click('#confirm-modal-confirm'); page.wait_for_timeout(300)
REVEAL = """() => { const m = document.querySelector('main'), row = document.querySelector('.live-card.is-open .haltero-set-row.is-current, .live-card.is-open .muscu-set-row.is-current');
  if (!row) return; const d = document.querySelector('.bottom-nav').getBoundingClientRect().top; const r = row.getBoundingClientRect(); if (r.bottom > d - 8) m.scrollTop += r.bottom - (d - 8); }"""
def validate_set(page):
    page.evaluate(REVEAL); page.wait_for_timeout(150)
    page.evaluate("() => document.querySelector('.live-card.is-open button.live-set-circle.is-current').click()"); page.wait_for_timeout(450)
    if page.is_visible('#rest-timer-skip'): page.click('#rest-timer-skip'); page.wait_for_timeout(150)
def done_sets(raw_sessions):
    n = 0
    for s in (raw_sessions or []):
        for sx in s.get('exercises', []):
            n += sum(1 for st in sx.get('sets', []) if st.get('done') or st.get('completed'))
    return n
def export_via_banner(page):
    with page.expect_download(timeout=5000) as dl:
        page.click('#storage-banner-export')
    return json.loads(Path(dl.value.path()).read_text(encoding='utf-8'))

with sync_playwright() as p:
    b = p.chromium.launch()

    # S1 : démarrage avec les copies du jour impossibles
    d = cyc_data()
    ctx, _net = new_context(b)
    ctx.add_init_script(Q_FULL_AT_START)
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL); pg.evaluate("() => { localStorage.clear(); localStorage.setItem('ovryk.muscuPurge', '{}'); }")
    for k, v in d.items(): pg.evaluate("([k, v]) => localStorage.setItem(k, v)", ['ovryk.' + k, json.dumps(v)])
    pg.reload(); pg.wait_for_timeout(900)
    pg.click('.nav-btn[data-target="seance"]'); pg.wait_for_timeout(400)
    bn = banner(pg)
    check(not errs, 'S1 démarrage plein : aucune erreur JS non rattrapée (%s)' % errs[:1])
    check(pg.is_visible('#seance-start-empty-btn'), 'S1 l\'app démarre et la navigation fonctionne')
    check(bn['visible'] and 'copie de sécurité' in bn['text'] and 'bien enregistrées' in bn['text'] and bn['count'] == 1, 'S1 bandeau unique : copie du jour non faite, données bien enregistrées')
    exs = json.loads(pg.evaluate("() => localStorage.getItem('ovryk.exercises')")); fcs = json.loads(pg.evaluate("() => localStorage.getItem('ovryk.forceCycles')"))
    mine = [e for e in exs if e['id'] == 'ex-fab-l']
    check(len(mine) == 1 and mine[0]['name'] == 'Squat fabriqué' and mine[0]['oneRepMax'] == 100 and fcs['ex-fab-l']['semaine_actuelle'] == 2 and fcs['ex-fab-l']['one_rm_actuel'] == 100, 'S1 données principales intactes (exercice, 1RM, cycle)')
    ctx.close()

    # S2 : série pendant que le stockage est plein
    ctx, page, errors = fresh(b, cyc_data(), init_script=Q); home(page)
    start_live(page)
    validate_set(page)
    saved_before = done_sets(jget(page, 'ovryk.sessions'))
    block(page, ['ovryk.'])
    validate_set(page); t1 = banner(page)
    validate_set(page); t2 = banner(page)
    validate_set(page); t3 = banner(page)
    mem = export_via_banner(page)
    n_mem = done_sets(mem['data']['sessions'])
    check(t1['visible'] and 'enregistrement impossible sur ce téléphone pour tes séances' in t1['text'] and ' ne est ' not in t1['text'] and t1['count'] == 1,
          'S2 bandeau clair dès la première série refusée : ce qui n\'est pas enregistré, pourquoi, quoi faire')
    check(t1['text'] == t2['text'] == t3['text'] and t3['count'] == 1, 'S2 un seul bandeau, texte inchangé après 3 séries (pas de répétition)')
    check(n_mem >= saved_before + 3, 'S2 aucune série perdue : l\'export contient %d séries faites (%d écrites avant le blocage, +3 en mémoire)' % (n_mem, saved_before))
    check(done_sets(jget(page, 'ovryk.sessions')) == saved_before, 'S2 le stockage lui-même n\'a pas reçu les séries refusées (aucune écriture à moitié faite)')
    check(page.evaluate("() => window.__log.length") > 0 and page.is_visible('#storage-banner-export'), 'S2 export toujours possible depuis le bandeau')
    block(page, []); page.click('#storage-banner-retry'); page.wait_for_timeout(300)
    check(done_sets(jget(page, 'ovryk.sessions')) == n_mem and not page.is_visible('#storage-banner'), 'S2 place libérée + Réessayer : tout est écrit (%d séries), bandeau disparu' % n_mem)
    check(not errors, 'S2 aucune erreur JS')
    ctx.close()

    # S3 : fin de séance, écriture de ovryk.sessions refusée
    ctx, page, errors = fresh(b, cyc_data(), init_script=Q); home(page)
    start_live(page); validate_set(page)
    w0 = week(page)
    block(page, ['ovryk.sessions'])
    page.click('#seance-finish-btn'); page.wait_for_timeout(300)
    if page.is_visible('#confirm-modal-confirm'): page.click('#confirm-modal-confirm')
    page.wait_for_timeout(1200)
    for _ in range(3):
        if page.is_visible('#confirm-modal-cancel'): page.click('#confirm-modal-cancel'); page.wait_for_timeout(250)
    w_blocked = week(page)
    stored_status = [s['status'] for s in jget(page, 'ovryk.sessions')]
    check(w_blocked == w0 and stored_status == ['in_progress'], 'S3 séance non écrite : le cycle n\'avance PAS (semaine %s -> %s), la séance stockée reste en cours' % (w0, w_blocked))
    check(banner(page)['visible'], 'S3 bandeau affiché')
    block(page, []); page.click('#storage-banner-retry'); page.wait_for_timeout(500)
    w1 = week(page); st1 = [s['status'] for s in jget(page, 'ovryk.sessions')]
    check(st1 == ['completed'] and w1 == w0 + 1, 'S3 écriture réussie : séance terminée écrite et cycle avancé UNE fois (semaine %s -> %s)' % (w0, w1))
    page.evaluate("() => document.getElementById('storage-banner-retry').click()"); page.wait_for_timeout(300)
    page.click('.nav-btn[data-target="dashboard"]'); page.wait_for_timeout(300)
    check(week(page) == w1, 'S3 aucun second avancement après d\'autres écritures (semaine %s)' % week(page))
    check(not errors, 'S3 aucune erreur JS')
    ctx.close()
    # S3 témoin : écriture normale -> cycle avancé aussitôt, une fois
    ctx, page, errors = fresh(b, cyc_data(), init_script=Q); home(page)
    start_live(page); validate_set(page); w0 = week(page)
    page.click('#seance-finish-btn'); page.wait_for_timeout(300)
    if page.is_visible('#confirm-modal-confirm'): page.click('#confirm-modal-confirm')
    page.wait_for_timeout(1200)
    check(week(page) == w0 + 1, 'S3 témoin sans panne : le cycle avance une fois (semaine %s -> %s)' % (w0, week(page)))
    ctx.close()

    # S5 : minuteur de repos : échec silencieux, rien ne casse
    ctx, page, errors = fresh(b, cyc_data(), init_script=Q); home(page)
    start_live(page); block(page, ['ovryk.restTimer'])
    page.evaluate(REVEAL); page.evaluate("() => document.querySelector('.live-card.is-open button.live-set-circle.is-current').click()"); page.wait_for_timeout(600)
    check(not errors and not page.is_visible('#storage-banner') and page.evaluate("() => window.__log.length") >= 0, 'S5 minuteur : écriture refusée sans plantage ni bandeau (état secondaire)')
    check(done_sets(jget(page, 'ovryk.sessions')) >= 1, 'S5 la série est bien enregistrée malgré le minuteur')
    ctx.close()

    # S6 : import et restauration, échec à chaque position de clé
    PHONE = dataset('tel', 3); INCOMING = dataset('imp', 2, 20)
    FILE = write_file(F, 'import-sp.json', envelope(INCOMING))
    for key in DATA_KEYS:
        ctx, page, errors = fresh(b, PHONE, init_script=Q)
        settings(page); before = data(page)
        import_file(page, FILE)
        block_once(page, [key])
        confirm_restore(page)
        after = data(page)
        check(after == before and MARK not in ls(page) and not errors,
              'S6 restauration, écriture refusée sur %s : état d\'avant identique octet pour octet, aucune marque restante, aucune donnée à moitié écrite' % key)
        check(not page.is_visible('#storage-banner'), 'S6 (%s) pas de bandeau pour une écriture groupée annulée : le message de restauration suffit' % key)
        ctx.close()

    # S4 : chemins par la couche d'écriture (copie de l'app qui expose OvrykDB)
    TMP = Path(tempfile.mkdtemp(prefix='ovryk-sp-'))
    src = Path('index.html').read_text(encoding='utf-8') if Path('index.html').exists() else Path('../../index.html').read_text(encoding='utf-8')
    marker = "\n  runMuscuPurgeIfNeeded();\n"; assert src.count(marker) == 1
    (TMP / 'index.html').write_text(src.replace(marker, "\n  window.__t = { db: OvrykDB, pending: hasPendingWrites, flush: flushPendingWrites };\n  runMuscuPurgeIfNeeded();\n"), encoding='utf-8')
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block', accept_downloads=True)
    ctx.add_init_script(Q)
    page = ctx.new_page(); errs = []; page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto((TMP / 'index.html').as_uri()); page.evaluate("() => { localStorage.clear(); localStorage.setItem('ovryk.muscuPurge', '{}'); }")
    D = cyc_data()
    for k, v in D.items(): page.evaluate("([k, v]) => localStorage.setItem(k, v)", ['ovryk.' + k, json.dumps(v)])
    page.reload(); page.wait_for_timeout(700)
    block(page, ['ovryk.'])
    res = page.evaluate("""() => { const db = window.__t.db; const out = {};
      const fc = db.getForceCycles(); fc['ex-fab-l'].one_rm_actuel = 123; out.cyc = db.saveForceCycles(fc);
      const exs = db.getExercises(); exs[0].oneRepMax = 111; out.exo = db.saveExercises(exs);
      const rs = db.getRoutines(); rs.push({ id: 'r-x', name: 'R', weekdays: [], exercises: [] }); out.rou = db.saveRoutines(rs);
      const st = db.getSettings(); st.restTimerSeconds = 77; out.set = db.saveSettings(st);
      out.read = { cyc: db.getForceCycles()['ex-fab-l'].one_rm_actuel, exo: db.getExercises()[0].oneRepMax, rou: db.getRoutines().length, set: db.getSettings().restTimerSeconds, pending: window.__t.pending() };
      return out; }""")
    check(res['cyc'] is False and res['exo'] is False and res['rou'] is False and res['set'] is False, 'S4 les écritures refusées sont signalées (renvoient false)')
    check(res['read'] == {'cyc': 123, 'exo': 111, 'rou': 1, 'set': 77, 'pending': True}, 'S4 cycles, 1RM, routines, réglages : valeurs gardées en mémoire et relues (%s)' % res['read'])
    bn = banner(page)
    check(bn['visible'] and bn['count'] == 1 and 'cycles' in bn['text'] and '1RM' in bn['text'] and 'routines' in bn['text'] and 'réglages' in bn['text'], 'S4 un seul bandeau qui liste ce qui n\'est pas enregistré')
    check(json.loads(page.evaluate("() => localStorage.getItem('ovryk.forceCycles')"))['ex-fab-l']['one_rm_actuel'] == 100, 'S4 le stockage n\'a rien reçu de partiel')
    block(page, []); page.click('#storage-banner-retry'); page.wait_for_timeout(300)
    check(json.loads(page.evaluate("() => localStorage.getItem('ovryk.forceCycles')"))['ex-fab-l']['one_rm_actuel'] == 123
          and json.loads(page.evaluate("() => localStorage.getItem('ovryk.settings')"))['restTimerSeconds'] == 77 and not page.is_visible('#storage-banner'), 'S4 après libération : tout est écrit, bandeau disparu')
    check(not errs, 'S4 aucune erreur JS')

    # S7 : Réglages, estimation et avertissement
    page.click('.nav-btn[data-target="dashboard"]'); page.wait_for_timeout(200); page.click('#dash-settings-btn'); page.wait_for_timeout(400)
    v0 = page.inner_text('#storage-usage-value'); w0 = page.is_visible('#storage-warning')
    check(v0.startswith('environ ') and v0.endswith(' Ko') and not w0, 'S7 ligne « Stockage utilisé » : %s, pas d\'avertissement sur un petit stockage' % v0)
    check('limite' in page.inner_text('#storage-usage-note') and 'pas garantie' in page.inner_text('#storage-usage-note'), 'S7 la limite n\'est jamais promise (note : estimation, non garantie)')
    page.evaluate("() => localStorage.setItem('ovryk.backup.2099-01-01', new Array(3600001).join('x'))")
    page.click('.nav-btn[data-target="dashboard"]'); page.wait_for_timeout(150); page.click('#dash-settings-btn'); page.wait_for_timeout(400)
    check(page.is_visible('#storage-warning') and 'stockage estimé' in page.inner_text('#storage-warning').lower(), 'S7 au-delà de 3,5 millions de caractères : avertissement affiché')
    page.evaluate("() => localStorage.removeItem('ovryk.backup.2099-01-01')")
    page.click('#storage-probe-btn'); page.wait_for_timeout(200)
    ok_msg = page.inner_text('#dashboard-io-status')
    block(page, ['ovryk.probe']); page.click('#storage-probe-btn'); page.wait_for_timeout(200)
    ko_msg = page.inner_text('#dashboard-io-status'); block(page, [])
    check('Il reste de la place' in ok_msg and 'Moins de 250 Ko' in ko_msg and page.evaluate("() => localStorage.getItem('ovryk.probe')") is None, 'S7 vérification de l\'espace libre : réussie puis refusée, la clé temporaire ne reste jamais')
    ctx.close()

    # S8 : suppression des copies du jour de plus de 14 jours
    from datetime import date, timedelta
    def dk(n): return (date.today() - timedelta(days=n)).isoformat()
    ctx, page, errors = fresh(b, cyc_data(), init_script=Q)
    seed = {}
    for n in (0, 5, 14, 15, 40, 90):
        seed['ovryk.backup.' + dk(n)] = json.dumps({'routines': [], 'exercises': [{'n': n}], 'settings': {}})
        seed['ovryk.backup.forceCycles.' + dk(n)] = json.dumps({'forceCycles': {}})
    seed['ovryk.backup.1999-02-30'] = 'date invalide : jamais touchée'
    seed['ovryk.backup.autre'] = 'clé étrangère : jamais touchée'
    seed['ovryk.autre'] = 'autre clé ovryk : jamais touchée'
    for k, v in seed.items(): rawset(page, k, v)
    page.reload(); page.wait_for_timeout(700)
    principal = data(page)
    settings(page)
    val = page.inner_text('#backup-clean-value')
    check(re.match(r'^6 copies, \d+ Ko$', val) is not None, 'S8 avant : le bouton annonce le nombre et la taille (%s)' % val)
    page.click('#backup-clean-btn'); page.wait_for_timeout(250)
    msg = page.inner_text('#confirm-modal-message') if page.is_visible('#confirm-modal-message') else ''
    check('6 copies' in msg and 'libérés' in msg and 'ne sont pas touchés' in msg, 'S8 confirmation avec le nombre et la taille libérée : %s' % msg[:80])
    page.click('#confirm-modal-cancel'); page.wait_for_timeout(200)
    check(all(k in ls(page) for k in seed), 'S8 Annuler : rien n\'est supprimé')
    page.click('#backup-clean-btn'); page.wait_for_timeout(250); page.click('#confirm-modal-confirm'); page.wait_for_timeout(400)
    left = ls(page)
    gone = [k for k in seed if k not in left]
    expected_gone = sorted(['ovryk.backup.' + dk(n) for n in (15, 40, 90)] + ['ovryk.backup.forceCycles.' + dk(n) for n in (15, 40, 90)])
    check(sorted(gone) == expected_gone, 'S8 supprime exactement les 6 copies de plus de 14 jours, rien d\'autre : %s' % [g[-10:] for g in sorted(gone)])
    check(all(('ovryk.backup.' + dk(n)) in left and ('ovryk.backup.forceCycles.' + dk(n)) in left for n in (0, 5, 14)), 'S8 les copies des 14 derniers jours (0, 5, 14 jours) sont gardées')
    check(data(page) == principal, 'S8 exercices, routines, séances, réglages, cycles et meta : octet pour octet identiques')
    check(left.get('ovryk.backup.1999-02-30') and left.get('ovryk.backup.autre') and left.get('ovryk.autre') , 'S8 date invalide, clés étrangères et autres clés ovryk : jamais touchées')
    check(page.inner_text('#backup-clean-value') == 'Aucune' and page.is_disabled('#backup-clean-btn'), 'S8 ensuite : « Aucune », bouton inactif')
    ctx.close()
    shutil.rmtree(TMP, ignore_errors=True)
done()
