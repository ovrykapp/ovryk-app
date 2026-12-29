"""Lot 20, A-3 : chemins de sauvegarde de la clé ovryk.wodSettings (filtres WOD). Données FABRIQUÉES par
restore_commun, sauvegarde en ligne simulée (routes Playwright) : aucun vrai export, aucun appel réseau.
N'utilise pas la bibliothèque WOD (les chemins de sauvegarde n'en dépendent pas), ce qui permet à
mutations_restore.py de lancer ce fichier sur une copie de index.html seule.
  W1 lecture de valeurs abîmées : export jamais bloqué, filtres corrigés champ par champ, clé jamais réécrite
  W2 export sans la clé : identique (aucune section wodSettings, empreinte sur les 6 clés)
  W3 aller-retour : export avec filtres, puis restauration sur un autre appareil fabriqué
  W4 restauration d'un fichier sans la clé : les filtres actuels restent
  W5 fichier avec une clé invalide : import accepté, clé ignorée, filtres actuels gardés
  W6 annulation de la restauration : les filtres d'avant reviennent (même abîmés : la copie reste utilisable)
  W7 copie quotidienne locale non étendue
  W8 sauvegarde en ligne : la clé part dans l'envoi si elle existe, revient à la restauration en ligne
  W9 réinitialisation : la clé est effacée
Usage : python3 test_restore_wod.py <dossier de travail>"""
import json, re, time
from pathlib import Path
from playwright.sync_api import sync_playwright
import restore_commun as R
from restore_commun import check

W = R.workdir()
CLE = 'ovryk.wodSettings'
HOST = 'https://hroxwrcxvhpvlpmxeixw.supabase.co'
DEFAUT = {'v': 1, 'equipment': ['barre', 'halteres', 'kettlebell', 'traction', 'corde', 'course', 'rameur', 'box', 'airbike'],
          'formats': ['for_time', 'amrap', 'emom', 'every_x'], 'durations': ['moins10', '10a15', '15a20', '20a30'],
          'modalities': ['mixed', 'weightlifting', 'gymnastics', 'bodyweight'], 'bodyParts': ['haut', 'bas', 'abdos', 'corps']}
def filtres(**k): d = json.loads(json.dumps(DEFAUT)); d.update(k); return d
X = filtres(formats=['amrap', 'emom'], equipment=['barre', 'traction'])
Y = filtres(durations=['moins10'], bodyParts=['bas'])

def cle(page): return page.evaluate("(k) => localStorage.getItem(k)", CLE)
def exporter(page, nom):
    R.settings(page)
    with page.expect_download() as dl:
        page.click('#dashboard-export-btn')
    p = W / nom; dl.value.save_as(str(p))
    return json.loads(p.read_text(encoding='utf-8')), p
def env_avec(data_dict, wod=None, brut=False):
    d = json.loads(json.dumps(data_dict))
    if wod is not None: d['wodSettings'] = wod
    return R.envelope(d)
def restaurer(page, fichier):
    R.import_file(page, fichier, 800)
    ouvert = R.restore_open(page)
    if ouvert: R.confirm_restore(page)
    R.wait_reload(page)
    return ouvert

class Fake:
    def __init__(self, page, plan):
        self.plan = plan; self.sent = []
        page.route(re.compile(r'https://[^/]*\.supabase\.co/.*'), self.handle)
    def handle(self, route, request):
        key = request.method + ' ' + request.url.replace(HOST, '')
        if key.startswith('GET /rest/v1/backups?id=eq.') and key.endswith('&select=fingerprint,sessions_count'): key = 'VERIFY'
        elif key.startswith('GET /rest/v1/backups?select=id,created_at'): key = 'LIST'
        elif key.startswith('GET /rest/v1/backups?id=eq.'): key = 'DL'
        if key == 'POST /rest/v1/backups':
            try: self.sent.append(json.loads(request.post_data))
            except Exception: self.sent.append(None)
        seq = self.plan.get(key)
        if not seq: route.fulfill(status=599, body='inattendu'); return
        st, body = seq[0]
        if body == 'echo':
            last = self.sent[-1] or {}
            body = [{'fingerprint': last.get('fingerprint'), 'sessions_count': last.get('sessions_count')}]
        route.fulfill(status=st, body=body if isinstance(body, str) else json.dumps(body), headers={'content-type': 'application/json'})
def connecter(page):
    page.evaluate("(s) => localStorage.setItem('ovryk.cloud.auth', JSON.stringify(s))",
                  {'access_token': 'acc-0', 'refresh_token': 'ref-0', 'expires_at': int(time.time()) + 3600,
                   'user': {'id': 'u-1', 'email': 'un@exemple.test'}, 'savedAt': '2026-10-14T10:00:00.000Z'})
    page.reload(); page.wait_for_timeout(300)

A = R.dataset('a', 3)
B = R.dataset('b', 2, first_day=10)
with sync_playwright() as p:
    b = p.chromium.launch()

    # W1 lecture de valeurs abîmées
    cas = [('pas du JSON', 'pas du json {', DEFAUT), ('une liste', '[1,2]', DEFAUT), ('version 2', json.dumps(dict(DEFAUT, v=2)), DEFAUT),
           ('formats vide', json.dumps(filtres(formats=[])), DEFAUT),
           ('valeur inconnue et champ valide', json.dumps(filtres(formats=['zumba'], equipment=['barre'])), filtres(equipment=['barre'])),
           ('champ en texte', json.dumps(filtres(durations='moins10')), DEFAUT)]
    ctx, page, errors = R.fresh(b, A)
    for nom, brut, attendu in cas:
        R.rawset(page, CLE, brut)
        env, _ = exporter(page, 'w1.json')
        check(env['data'].get('wodSettings') == attendu and cle(page) == brut,
              'W1 %s : export non bloqué, filtres corrigés champ par champ, clé non réécrite' % nom)
    check(not errors, 'W1 aucune erreur JavaScript')
    ctx.close()

    # W2 export sans la clé
    ctx, page, errors = R.fresh(b, A)
    env, _ = exporter(page, 'w2.json')
    check(sorted(env['data']) == ['exercises', 'forceCycles', 'meta', 'routines', 'sessions', 'settings'] and cle(page) is None,
          'W2 export sans filtres : 6 sections, aucune section wodSettings, aucune clé créée')
    check(env['summary']['checksum'] == R.fnv(R.js_stringify(env['data'])), 'W2 empreinte calculée sur les 6 sections')
    ctx.close()

    # W3 aller-retour : export avec filtres, restauration ailleurs
    ctx, page, errors = R.fresh(b, A)
    R.jset(page, CLE, X)
    env, chemin = exporter(page, 'w3.json')
    check(env['data'].get('wodSettings') == X and list(env['data'])[-1] == 'wodSettings', 'W3 export : filtres présents, en dernière section')
    ctx.close()
    ctx, page, errors = R.fresh(b, B)
    ouvert = restaurer(page, chemin)
    check(ouvert and json.loads(cle(page) or 'null') == X and R.data(page) != {}, 'W3 restauration sur un autre appareil : filtres repris')
    ctx.close()

    # W4 fichier sans la clé : filtres actuels gardés
    ctx, page, errors = R.fresh(b, A)
    R.jset(page, CLE, X); avant = cle(page)
    f4 = R.write_file(W, 'w4.json', env_avec(B))
    ouvert = restaurer(page, f4)
    check(ouvert and cle(page) == avant and json.loads(R.data(page)['ovryk.sessions']) == B['sessions'], 'W4 fichier sans filtres : données restaurées, filtres actuels gardés')
    ctx.close()

    # W5 fichier avec clé invalide : import accepté, clé ignorée
    ctx, page, errors = R.fresh(b, A)
    R.jset(page, CLE, X); avant = cle(page)
    for nom, mauvais in (('formats vide', filtres(formats=[])), ('version 3', dict(Y, v=3)), ('texte', 'abc'), ('clé inconnue', dict(Y, note='x'))):
        f5 = R.write_file(W, 'w5.json', env_avec(B, mauvais))
        ouvert = restaurer(page, f5)
        check(ouvert and cle(page) == avant, 'W5 filtres invalides (%s) : import accepté, filtres actuels gardés' % nom)
    ctx.close()

    # W6 annulation de la restauration
    ctx, page, errors = R.fresh(b, A)
    R.jset(page, CLE, X); avant = cle(page)
    restaurer(page, R.write_file(W, 'w6.json', env_avec(B, Y)))
    check(json.loads(cle(page)) == Y, 'W6 restauration : filtres du fichier écrits')
    R.settings(page); page.click('#restore-undo-btn'); page.wait_for_timeout(600); R.confirm_restore(page); R.wait_reload(page)
    check(cle(page) == avant, 'W6 annulation : les filtres d’avant reviennent')
    ctx.close()
    ctx, page, errors = R.fresh(b, A)
    R.rawset(page, CLE, 'abîmé {'); avant = cle(page)
    restaurer(page, R.write_file(W, 'w6b.json', env_avec(B, Y)))
    R.settings(page)
    visible = page.is_visible('#restore-undo-btn')
    if visible: page.click('#restore-undo-btn'); page.wait_for_timeout(600); R.confirm_restore(page); R.wait_reload(page)
    check(visible and cle(page) == avant and json.loads(R.data(page)['ovryk.sessions']) == A['sessions'],
          'W6 filtres abîmés avant la restauration : la copie reste utilisable, l’annulation remet tout tel quel')
    ctx.close()

    # W7 copie quotidienne locale non étendue
    ctx, page, errors = R.fresh(b, A)
    R.jset(page, CLE, X)
    page.evaluate("() => { for (const k of Object.keys(localStorage)) if (k.startsWith('ovryk.backup.')) localStorage.removeItem(k); }")
    page.reload(); page.wait_for_timeout(400)
    copies = {k: v for k, v in R.ls(page).items() if k.startswith('ovryk.backup.')}
    check(copies and all('wodSettings' not in v and 'kettlebell' not in v for v in copies.values()), 'W7 copies du jour sans les filtres WOD (%d copies)' % len(copies))
    ctx.close()

    # W8 sauvegarde en ligne : envoi puis restauration
    ctx, page, errors = R.fresh(b, A)
    R.jset(page, CLE, X); connecter(page)
    fk = Fake(page, {'POST /rest/v1/backups': [(201, '')], 'VERIFY': [(200, 'echo')]})
    R.settings(page); page.click('#cloud-upload-btn'); page.wait_for_timeout(1200)
    envoi = fk.sent[-1] if fk.sent else None
    charge = json.loads(envoi['payload']) if envoi and isinstance(envoi.get('payload'), str) else (envoi or {}).get('payload')
    check(charge and charge['data'].get('wodSettings') == X and envoi['fingerprint'] == R.fnv(R.js_stringify(charge['data'])),
          'W8 envoi en ligne : filtres inclus par la même fonction que l’export, empreinte comprise')
    ctx.close()
    ctx, page, errors = R.fresh(b, A)
    R.jset(page, CLE, filtres(formats=['emom'])); connecter(page)
    env8 = env_avec(B, Y)
    ligne = {'id': '11111111-1111-4111-8111-111111111111', 'created_at': '2026-10-12T09:15:00+00:00',
             'sessions_count': env8['summary']['sessionsCompleted'], 'fingerprint': env8['summary']['checksum'], 'last_session': env8['summary']['lastSessionAt']}
    fk = Fake(page, {'LIST': [(200, [ligne])], 'DL': [(200, [{'payload': R.js_stringify(env8), 'fingerprint': env8['summary']['checksum'],
                                                                  'sessions_count': env8['summary']['sessionsCompleted']}])]})
    R.settings(page); page.click('#cloud-list-btn'); page.wait_for_timeout(700)
    page.locator('.cloud-backup-item').nth(0).click(); page.wait_for_timeout(900)
    ouvert = R.restore_open(page)
    if ouvert: R.confirm_restore(page); R.wait_reload(page)
    check(ouvert and json.loads(cle(page) or 'null') == Y, 'W8 restauration en ligne : filtres de la sauvegarde repris')
    ctx.close()

    # W9 réinitialisation
    ctx, page, errors = R.fresh(b, A)
    R.jset(page, CLE, X)
    R.settings(page); page.click('#reset-app-btn'); page.wait_for_timeout(200); page.click('#confirm-modal-confirm')
    R.wait_reload(page, 1500)
    check(cle(page) is None, 'W9 réinitialisation : ovryk.wodSettings effacée')
    ctx.close()
    b.close()
R.done()
