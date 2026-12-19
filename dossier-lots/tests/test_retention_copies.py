"""Rétention automatique des copies du jour : au premier démarrage du jour, les copies ovryk.backup.<jour> et
ovryk.backup.forceCycles.<jour> de plus de 14 jours sont supprimées (les âges 0 à 14 sont gardés), avec la même fonction que le bouton de Réglages.
R1 copies de 30 jours : il reste les 15 plus récentes (30 clés), clés principales intactes, date invalide et clés étrangères ignorées.
R2 une seule fois par jour : au second démarrage du même jour, rien n'est relancé.
R3 removeItem qui échoue : le démarrage n'est pas empêché, aucun message, aucune erreur JS.
R4 setItem ET removeItem qui échouent (stockage plein) : le démarrage n'est pas empêché.
Données FABRIQUÉES. Usage : python3 test_retention_copies.py <dossier de travail>   (serveur local sur le port 8765)."""
from datetime import date, timedelta
from restore_commun import *
from playwright.sync_api import sync_playwright

F = workdir()
def dk(n): return (date.today() - timedelta(days=n)).isoformat()
def copies(page): return sorted(k for k in ls(page) if k.startswith('ovryk.backup.'))
def seed(page, ages):
    for n in ages:
        rawset(page, 'ovryk.backup.' + dk(n), json.dumps({'routines': [], 'exercises': [{'n': n}], 'settings': {}}))
        rawset(page, 'ovryk.backup.forceCycles.' + dk(n), json.dumps({'forceCycles': {}}))
FOREIGN = {'ovryk.backup.1999-02-30': 'date invalide', 'ovryk.backup.autre': 'clé étrangère', 'ovryk.backup.': 'préfixe seul',
           'ovryk.backup.2020-01-01.copie': 'suffixe en trop', 'ovryk.autre': 'autre clé ovryk', 'ovrykbackup.2020-01-01': 'faux préfixe'}
FAIL_REMOVE = "(function(){ var r = Storage.prototype.removeItem; Storage.prototype.removeItem = function (k) { if (String(k).indexOf('ovryk.backup.') === 0) { var e = new Error('simulé'); e.name = 'NoModificationAllowedError'; throw e; } return r.apply(this, arguments); }; })();"
FAIL_SET = "(function(){ var o = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) { if (String(k).indexOf('ovryk.backup.') === 0) { var e = new Error('QuotaExceededError simulé'); e.name = 'QuotaExceededError'; throw e; } return o.apply(this, arguments); }; })();"

def cyc():
    d = dataset('rc', 1, 1); e = ex('ex-fab-l', 'Squat fabriqué'); e['oneRepMax'] = 100
    d['exercises'] = [e]; d['routines'] = []; d['sessions'] = []; d['forceCycles'] = {'ex-fab-l': dict(CYCLE, exercise_id='ex-fab-l')}
    return d

with sync_playwright() as p:
    b = p.chromium.launch()

    # R1 : 30 jours de copies
    ctx, page, errors = fresh(b, cyc())
    for k in list(copies(page)): page.evaluate("(k) => localStorage.removeItem(k)", k)   # repart de zéro : le prochain démarrage est « le premier du jour »
    snap = data(page)
    seed(page, range(1, 31))
    for k, v in FOREIGN.items(): rawset(page, k, v)
    page.reload(); page.wait_for_timeout(700)
    left = copies(page)
    expected = sorted(['ovryk.backup.' + dk(n) for n in range(0, 15)] + ['ovryk.backup.forceCycles.' + dk(n) for n in range(0, 15)])
    kept_foreign = [k for k in FOREIGN if k in ls(page)]
    check(sorted(k for k in left if k not in FOREIGN) == expected,
          'R1 30 jours de copies : il reste exactement les 15 plus récentes (âges 0 à 14, deux clés chacune), la copie du jour a été recréée')
    check(len([k for k in left if k not in FOREIGN]) == 30, 'R1 30 clés de copie restantes (%d)' % len([k for k in left if k not in FOREIGN]))
    check(sorted(kept_foreign) == sorted(FOREIGN), 'R1 date invalide, préfixe seul, suffixe en trop, clés étrangères : toutes ignorées (%d sur %d gardées)' % (len(kept_foreign), len(FOREIGN)))
    check(data(page) == snap, 'R1 exercices, routines, séances, réglages, cycles et meta : octet pour octet identiques')
    check(not errors and not page.is_visible('#storage-banner'), 'R1 aucune erreur JS, aucun message affiché')

    # R2 : une seule fois par jour
    seed(page, [40, 41])
    page.reload(); page.wait_for_timeout(600)
    check(all(('ovryk.backup.' + dk(n)) in ls(page) for n in (40, 41)), 'R2 second démarrage du même jour : la rétention ne se relance pas (copies de 40 et 41 jours encore là)')
    ctx.close()

    # R3 : removeItem qui échoue
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block'); ctx.add_init_script(FAIL_REMOVE)
    page = ctx.new_page(); errs = []; page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(URL); page.evaluate("() => { localStorage.clear(); localStorage.setItem('ovryk.muscuPurge', '{}'); }")
    for k, v in cyc().items(): jset(page, 'ovryk.' + k, v)
    seed(page, range(1, 31))
    page.reload(); page.wait_for_timeout(800)
    page.click('.nav-btn[data-target="seance"]'); page.wait_for_timeout(400)
    check(not errs and page.is_visible('#seance-start-empty-btn') and not page.is_visible('#storage-banner'),
          'R3 removeItem refusé : l\'app démarre, navigation fonctionnelle, aucune erreur JS, aucun message (%s)' % errs[:1])
    check(len(copies(page)) >= 60, 'R3 les copies restent (suppression impossible, ignorée sans bruit)')
    ctx.close()

    # R4 : setItem ET removeItem refusés
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block'); ctx.add_init_script(FAIL_REMOVE + FAIL_SET)
    page = ctx.new_page(); errs = []; page.on('pageerror', lambda e: errs.append(str(e)))
    page.goto(URL); page.evaluate("() => { localStorage.clear(); localStorage.setItem('ovryk.muscuPurge', '{}'); }")
    for k, v in cyc().items(): jset(page, 'ovryk.' + k, v)
    page.reload(); page.wait_for_timeout(800)
    page.click('.nav-btn[data-target="seance"]'); page.wait_for_timeout(400)
    check(not errs and page.is_visible('#seance-start-empty-btn'), 'R4 stockage plein et suppression impossible : l\'app démarre quand même (%s)' % errs[:1])
    ctx.close()
done()
