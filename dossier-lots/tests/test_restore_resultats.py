"""Lot C, C-1 : chemins de sauvegarde de la clé ovryk.wodResults (résultats de WOD saisis à la main). Données
FABRIQUÉES par restore_commun (titres génériques, aucun texte de WOD réel), sauvegarde en ligne simulée (routes
Playwright) : aucun vrai export, aucun appel réseau. N'utilise pas la bibliothèque WOD, ce qui permet à
mutations_restore.py de lancer ce fichier sur une copie de index.html seule.
  R1 lecture de valeurs hostiles : export jamais bloqué, enregistrements invalides ignorés un à un, clé jamais réécrite
  R2 export sans la clé : identique (6 sections, aucune section wodResults, empreinte sur les 6 clés, résumé sans champ en plus)
  R3 aller-retour : export avec résultats, puis restauration sur un autre appareil fabriqué
  R4 restauration d'un fichier sans la clé : les résultats actuels restent
  R5 fichier avec une clé invalide : import accepté, clé ignorée, résultats actuels gardés, note affichée
  R6 fichier avec des enregistrements invalides : valides écrits, « N résultats ignorés car invalides » affiché ;
     au-delà du plafond de 500 : « N résultats au-delà du plafond de 500 » compté à part
  R7 deux côtés avec des résultats : avertissement, confirmation explicite avec le nombre, annulation sans effet, remplacement
  R8 mêmes résultats des deux côtés : aucune confirmation supplémentaire
  R9 annulation de la restauration : les résultats d'avant reviennent (confirmation explicite aussi)
  R10 annulation vers un téléphone sans résultats : la clé est retirée
  R11 copie quotidienne locale non étendue
  R12 sauvegarde en ligne : la clé part dans l'envoi, revient à la restauration en ligne
  R13 réinitialisation : la clé est effacée
  R14 copie de restauration à clé abîmée : reste utilisable
Usage : python3 test_restore_resultats.py <dossier de travail>"""
import json, re, time
from pathlib import Path
from playwright.sync_api import sync_playwright
import restore_commun as R
from restore_commun import check

W = R.workdir()
CLE = 'ovryk.wodResults'
HOST = 'https://hroxwrcxvhpvlpmxeixw.supabase.co'

def rec(i=1, **k):
    d = {'v': 1, 'id': 'r%05d' % i, 'date': '2026-12-%02d' % (1 + i % 28), 'creeLe': 1767000000000 + i, 'titre': 'For time 12 min', 'format': 'for_time',
         'type': 'simple', 'duree': 720, 'cap': 900, 'empreinte': '0a1b2c3d', 'rx': True, 'score': {'t': 600 + i}, 'note': ''}
    d.update(k); return d
def trie(l): return sorted(l, key=lambda r: (r['date'], r['creeLe']), reverse=True)
def cle(page): return page.evaluate("(k) => localStorage.getItem(k)", CLE)
def exporter(page, nom):
    R.settings(page)
    with page.expect_download() as dl:
        page.click('#dashboard-export-btn')
    p = W / nom; dl.value.save_as(str(p))
    return json.loads(p.read_text(encoding='utf-8')), p
def env_avec(data_dict, res=None, brut=None):
    d = json.loads(json.dumps(data_dict))
    if res is not None: d['wodResults'] = res
    return R.envelope(d)
def ouvrir(page, fichier):
    R.import_file(page, fichier, 800)
    return R.restore_open(page)
def confirmer(page, avec_resultats=False):
    """bouton de l'écran ; confirmation explicite des résultats si elle est attendue ; dernière confirmation ; rechargement."""
    page.click('#restore-confirm-btn'); page.wait_for_timeout(250)
    if avec_resultats:
        page.click('#confirm-modal-confirm'); page.wait_for_timeout(250)
    page.click('#confirm-modal-confirm'); page.wait_for_timeout(1500)
    R.wait_reload(page)
def restaurer(page, fichier, avec_resultats=False):
    ouvert = ouvrir(page, fichier)
    if ouvert: confirmer(page, avec_resultats)
    return ouvert
def texte_ecran(page): return page.inner_text('#restore-body') if R.restore_open(page) else ''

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
X = [rec(1), rec(2, format='amrap', type='amrap', score={'rounds': 5, 'reps': 12}, rx=False, titre='AMRAP 10 min'), rec(3, format='emom', type='stations_max', score={'fini': True, 'reps': None}, cap=None)]
Y = [rec(11, date='2026-11-02'), rec(12, date='2026-11-03', score={'cap': True, 'reps': 40}, note='Retour de blessure')]

# ---- batch de cas : valides aux bornes, puis hostiles (chaque enregistrement a son identifiant) ----
VALIDES = [
    ('bornes hautes', rec(101, titre='T' * 80, note='n' * 200, score={'t': 21600}, duree=21600, cap=21600, date='2100-12-31')),
    ('bornes basses', rec(102, score={'t': 1}, duree=0, cap=1, date='2020-01-01', creeLe=0)),
    ('identifiant « constructor »', rec(103, id='constructor')),
    ('cap absent et note absente', {k: v for k, v in rec(104).items() if k not in ('cap', 'note')}),
    ('AMRAP aux bornes', rec(105, format='amrap', type='amrap', score={'rounds': 999, 'reps': 9999})),
    ('EMOM terminé sans reps', rec(106, format='emom', score={'fini': False})),
    ('every X avec reps', rec(107, format='every_x', type='intervalles', score={'fini': True, 'reps': 0})),
    ('for time au cap, 0 rép.', rec(108, score={'cap': True, 'reps': 0})),
]
def h(n, **k): return rec(200 + n, **k)
HOSTILES = [
    ('v: 2', h(1, v=2)), ('v: texte', h(2, v='1')), ('id trop court', h(3, id='abc')), ('id majuscules', h(4, id='ABCDEFGH')), ('id avec tiret', h(5, id='ab-cdefgh')),
    ('id trop long', h(6, id='a' * 25)), ('id nombre', h(7, id=123456)), ('id __proto__', h(8, id='__proto__')),
    ('date 30 février', h(9, date='2026-02-30')), ('date avant 2020', h(10, date='2019-12-31')), ('date après 2100', h(11, date='2101-01-01')),
    ('date sans zéros', h(12, date='2026-1-1')), ('date nombre', h(13, date=20261201)), ('date vide', h(14, date='')),
    ('creeLe négatif', h(15, creeLe=-1)), ('creeLe flottant', h(16, creeLe=1.5)), ('creeLe énorme', h(17, creeLe=1e308)), ('creeLe texte', h(18, creeLe='123')),
    ('titre vide', h(19, titre='')), ('titre 81 caractères', h(20, titre='T' * 81)), ('titre avec chevron', h(21, titre='<b>x</b>')),
    ('titre avec retour ligne', h(22, titre='a\nb')), ('titre avec espace en bordure', h(23, titre=' x')), ('titre avec tiret long', h(24, titre='a \u2014 b')),
    ('titre nombre', h(25, titre=5)),
    ('format inconnu', h(26, format='zumba')), ('format nombre', h(27, format=1)),
    ('type majuscule', h(28, type='Rounds')), ('type trop long', h(29, type='a' * 21)), ('type vide', h(30, type='')),
    ('duree négative', h(31, duree=-1)), ('duree 21601', h(32, duree=21601)), ('duree flottante', h(33, duree=1.5)), ('duree texte', h(34, duree='720')),
    ('cap 0', h(35, cap=0)), ('cap texte', h(36, cap='900')), ('cap 21601', h(37, cap=21601)),
    ('empreinte majuscules', h(38, empreinte='0A1B2C3D')), ('empreinte 7 caractères', h(39, empreinte='0a1b2c3')), ('empreinte nombre', h(40, empreinte=12345678)),
    ('rx texte', h(41, rx='oui')), ('rx nombre', h(42, rx=1)),
    ('note 201 caractères', h(43, note='n' * 201)), ('note avec retour ligne', h(44, note='a\nb')), ('note nombre', h(45, note=5)),
    ('score absent', {k: v for k, v in h(46).items() if k != 'score'}), ('score texte', h(47, score='12')), ('score liste', h(48, score=[600])),
    ('for time t = 0', h(49, score={'t': 0})), ('for time t = 21601', h(50, score={'t': 21601})), ('for time t flottant', h(51, score={'t': 12.5})),
    ('for time t texte', h(52, score={'t': '600'})), ('for time t et cap', h(53, score={'t': 600, 'cap': True, 'reps': 5})),
    ('for time cap faux', h(54, score={'cap': False, 'reps': 5})), ('for time cap sans reps', h(55, score={'cap': True})),
    ('for time reps négatives', h(56, score={'cap': True, 'reps': -1})), ('for time reps 10000', h(57, score={'cap': True, 'reps': 10000})),
    ('for time score d’AMRAP', h(58, score={'rounds': 5, 'reps': 12})),
    ('AMRAP rounds 1000', h(59, format='amrap', score={'rounds': 1000, 'reps': 0})), ('AMRAP rounds négatifs', h(60, format='amrap', score={'rounds': -1, 'reps': 0})),
    ('AMRAP sans reps', h(61, format='amrap', score={'rounds': 3})), ('AMRAP flottant', h(62, format='amrap', score={'rounds': 3.5, 'reps': 1})),
    ('AMRAP score de for time', h(63, format='amrap', score={'t': 600})),
    ('EMOM fini texte', h(64, format='emom', score={'fini': 'oui'})), ('EMOM sans fini', h(65, format='emom', score={'reps': 10})),
    ('EMOM reps négatives', h(66, format='emom', score={'fini': True, 'reps': -5})), ('every X reps flottantes', h(67, format='every_x', score={'fini': True, 'reps': 1.5})),
    ('score avec champ en trop', h(68, score={'t': 600, 'x': 1})), ('champ en trop', h(69, x=1)), ('champ « note » imbriqué', h(70, note={'a': 1})),
    ('valeur énorme', h(71, score={'t': 1e308})), ('NaN encodé', h(72, duree=None)),
]
DOUBLON = [rec(301, score={'t': 111}), rec(301, score={'t': 222})]   # même identifiant : le premier est gardé
PROTO = json.dumps(rec(400)).replace('{', '{"__proto__": {"rx": false}, ', 1)   # clé __proto__ en propre (texte JSON brut)

def brut_batch():
    items = [json.dumps(r) for _, r in VALIDES] + [json.dumps(r) for _, r in HOSTILES] + [json.dumps(r) for r in DOUBLON] + [PROTO]
    items += ['1', '"texte"', 'null', '[]', '{}', 'true']
    return '[' + ', '.join(items) + ']'
ATTENDUS_IDS = {r['id'] for _, r in VALIDES} | {'r00301'}
N_INVALIDES = len(HOSTILES) + 1 + 1 + 6   # hostiles, doublon, __proto__, six éléments qui ne sont pas des objets

with sync_playwright() as p:
    b = p.chromium.launch()

    # R1 lecture de valeurs hostiles
    ctx, page, errors = R.fresh(b, A)
    page.evaluate("""() => { window.__ecritures = 0; const o = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) {
        if (k === 'ovryk.wodResults') window.__ecritures++; return o.call(this, k, v); }; }""")
    for nom, brut in [('pas du JSON', 'pas du json {'), ('objet', '{"a":1}'), ('texte', '"abc"'), ('nombre', '5'), ('null', 'null'), ('liste vide', '[]'),
                      ('liste de n’importe quoi', '[1,"a",null,[],{},true]')]:
        R.rawset(page, CLE, brut)
        env, _ = exporter(page, 'r1.json')
        check('wodResults' not in env['data'] and cle(page) == brut and sorted(env['data']) == ['exercises', 'forceCycles', 'meta', 'routines', 'sessions', 'settings'],
              'R1 %s : export non bloqué, aucune section wodResults, clé non réécrite' % nom)
    brut = brut_batch(); R.rawset(page, CLE, brut)
    page.evaluate('() => { window.__ecritures = 0; }')   # seules les écritures de l'app comptent à partir d'ici
    env, _ = exporter(page, 'r1b.json')
    exportes = env['data'].get('wodResults', [])
    ids = {r['id'] for r in exportes}
    check(ids == ATTENDUS_IDS and len(exportes) == len(ATTENDUS_IDS), 'R1 %d cas hostiles écartés, %d cas valides aux bornes gardés, doublon : un seul (écart : en trop %s, manquants %s)' %
          (len(HOSTILES), len(VALIDES) + 1, sorted(ids - ATTENDUS_IDS)[:5], sorted(ATTENDUS_IDS - ids)[:5]))
    check([r['id'] for r in exportes] == [r['id'] for r in trie(exportes)], 'R1 enregistrements exportés triés par date décroissante')
    garde = [r for r in exportes if r['id'] == 'r00301']
    check(garde and garde[0]['score'] == {'t': 111}, 'R1 doublon d’identifiant : le premier enregistrement est gardé')
    check(all(list(r.keys()) == ['v', 'id', 'date', 'creeLe', 'titre', 'format', 'type', 'duree', 'cap', 'empreinte', 'rx', 'score', 'note'] for r in exportes)
          and next(r for r in exportes if r['id'] == 'r00104')['cap'] is None and next(r for r in exportes if r['id'] == 'r00104')['note'] == '',
          'R1 enregistrements exportés complets et dans l’ordre fixe (cap et note absents remplis par défaut)')
    check(cle(page) == brut and page.evaluate('() => window.__ecritures') == 0, 'R1 la lecture et l’export n’ont jamais réécrit la clé (aucune écriture de l’app)')
    gros = [rec(i, date='2026-%02d-%02d' % (1 + (i // 28) % 12, 1 + i % 28), creeLe=1767000000000 + i) for i in range(1, 511)]
    R.rawset(page, CLE, json.dumps(gros))
    env, _ = exporter(page, 'r1c.json')
    garde510 = env['data'].get('wodResults', [])
    attendu500 = trie(gros)[:500]
    check(len(garde510) == 500 and [r['id'] for r in garde510] == [r['id'] for r in attendu500], 'R1 plafond de 500 : les 500 plus récents sont gardés (%d)' % len(garde510))
    check(not errors, 'R1 aucune erreur JavaScript (%s)' % errors[:2])
    ctx.close()

    # R2 export sans la clé
    ctx, page, errors = R.fresh(b, A)
    env, _ = exporter(page, 'r2.json')
    check(sorted(env['data']) == ['exercises', 'forceCycles', 'meta', 'routines', 'sessions', 'settings'] and cle(page) is None,
          'R2 export sans résultats : 6 sections, aucune section wodResults, aucune clé créée')
    check(env['summary']['checksum'] == R.fnv(R.js_stringify(env['data'])) and 'wodResults' not in env['summary'], 'R2 empreinte sur les 6 sections, résumé sans champ en plus')
    ctx.close()

    # R3 aller-retour
    ctx, page, errors = R.fresh(b, A)
    R.jset(page, CLE, X)
    env, chemin = exporter(page, 'r3.json')
    check(env['data'].get('wodResults') == trie(X) and list(env['data'])[-1] == 'wodResults' and env['summary'].get('wodResults') == 3
          and env['summary']['checksum'] == R.fnv(R.js_stringify(env['data'])), 'R3 export : résultats présents en dernière section, résumé et empreinte à jour')
    ctx.close()
    ctx, page, errors = R.fresh(b, B)
    ouvert = restaurer(page, chemin)
    check(ouvert and json.loads(cle(page) or 'null') == trie(X) and R.data(page) != {}, 'R3 restauration sur un autre appareil : résultats repris')
    ctx.close()

    # R4 fichier sans la clé : résultats actuels gardés, aucune confirmation supplémentaire
    ctx, page, errors = R.fresh(b, A)
    R.jset(page, CLE, X); avant = cle(page)
    f4 = R.write_file(W, 'r4.json', env_avec(B))
    ouvert = ouvrir(page, f4)
    ecran = texte_ecran(page)
    check(ouvert and 'ignorés' not in ecran and 'seront remplacés par' not in ecran, 'R4 fichier sans résultats : aucun avertissement sur les résultats')
    confirmer(page)
    check(cle(page) == avant and json.loads(R.data(page)['ovryk.sessions']) == B['sessions'], 'R4 fichier sans résultats : données restaurées, résultats actuels gardés')
    ctx.close()

    # R5 clé invalide : import accepté, résultats actuels gardés
    ctx, page, errors = R.fresh(b, A)
    R.jset(page, CLE, X); avant = cle(page)
    for nom, mauvais, attendu in (('texte', 'abc', 'illisibles'), ('objet', {'a': 1}, 'illisibles'), ('liste vide', [], None),
                                  ('liste de n’importe quoi', [1, None, 'x', {}], '4 résultats ignorés car invalides. Tes résultats actuels restent.'),
                                  ('que des enregistrements invalides', [rec(61, v=2), rec(62, titre='')], '2 résultats ignorés car invalides. Tes résultats actuels restent.')):
        f5 = R.write_file(W, 'r5.json', env_avec(B, mauvais))
        ouvert = ouvrir(page, f5)
        ecran = texte_ecran(page)
        ok_note = (attendu in ecran and 'plafond' not in ecran) if attendu else ('ignorés' not in ecran and 'illisibles' not in ecran)
        check(ouvert and ok_note and 'seront remplacés par' not in ecran, 'R5 clé invalide (%s) : écran ouvert, note correcte (%s)' % (nom, attendu))
        confirmer(page)
        check(cle(page) == avant, 'R5 clé invalide (%s) : import accepté, résultats actuels gardés' % nom)
    ctx.close()

    # R6 enregistrements invalides dans un fichier valide
    ctx, page, errors = R.fresh(b, A)
    melange = [rec(21), rec(22, titre=''), rec(23), rec(24, date='2026-02-30'), rec(21, score={'t': 5})]
    ouvert = ouvrir(page, R.write_file(W, 'r6.json', env_avec(B, melange)))
    ecran = texte_ecran(page)
    check(ouvert and '3 résultats ignorés car invalides' in ecran, 'R6 écran : « 3 résultats ignorés car invalides » (%s)' % [l for l in ecran.splitlines() if 'ignor' in l])
    check(re.search(r'Résultats WOD\s+0\s+2', ecran) is not None, 'R6 tableau : 0 résultat sur le téléphone, 2 dans la sauvegarde')
    confirmer(page)
    k6 = json.loads(cle(page) or 'null')
    check(k6 is not None and [r['id'] for r in k6] == [r['id'] for r in trie([rec(21), rec(23)])], 'R6 seuls les enregistrements valides sont écrits')
    ctx.close()
    ctx, page, errors = R.fresh(b, A)
    ouvert = ouvrir(page, R.write_file(W, 'r6c.json', env_avec(B, [r for _, r in VALIDES] + [r for _, r in HOSTILES] + DOUBLON)))
    check(ouvert and ('%d résultats ignorés car invalides' % (len(HOSTILES) + 1)) in texte_ecran(page),
          'R6 fichier avec %d cas hostiles et un doublon : « %d résultats ignorés car invalides »' % (len(HOSTILES), len(HOSTILES) + 1))
    ctx.close()
    ctx, page, errors = R.fresh(b, A)
    ouvrir(page, R.write_file(W, 'r6b.json', env_avec(B, [rec(31), rec(32, rx='oui')])))
    ecran = texte_ecran(page)
    check('1 résultat ignoré car invalide.' in ecran and 'Tes résultats actuels restent' not in ecran and 'plafond' not in ecran,
          'R6 singulier : « 1 résultat ignoré car invalide », sans « restent » (il y a des valides) ni plafond')
    ctx.close()
    # R6 plafond : invalides et au-delà de 500 comptés à part
    def centaine(n, depart):
        return [rec(depart + i, date='2026-%02d-%02d' % (1 + (i // 28) % 12, 1 + i % 28), creeLe=1767000000000 + depart + i) for i in range(n)]
    for nom, liste_f, attendus, absents, n_ecrits in (
            ('510 valides', centaine(510, 1000), ['10 résultats au-delà du plafond de 500 : ignorés'], ['car invalide'], 500),
            ('501 valides', centaine(501, 2000), ['1 résultat au-delà du plafond de 500 : ignoré'], ['car invalide'], 500),
            ('505 valides et 2 invalides', centaine(505, 3000) + [rec(3900, v=2), rec(3901, titre='')],
             ['2 résultats ignorés car invalides.', '5 résultats au-delà du plafond de 500 : ignorés'], ['Tes résultats actuels restent'], 500)):
        ctx, page, errors = R.fresh(b, A)
        ouvert = ouvrir(page, R.write_file(W, 'r6p.json', env_avec(B, liste_f)))
        ecran = texte_ecran(page)
        check(ouvert and all(t in ecran for t in attendus) and not any(t in ecran for t in absents),
              'R6 plafond (%s) : %s (%s)' % (nom, ' et '.join('« %s »' % t for t in attendus), [l for l in ecran.splitlines() if 'ignor' in l]))
        confirmer(page)
        check(len(json.loads(cle(page) or '[]')) == n_ecrits, 'R6 plafond (%s) : %d résultats écrits' % (nom, n_ecrits))
        ctx.close()

    # R7 deux côtés avec des résultats
    ctx, page, errors = R.fresh(b, A)
    local = [rec(41), rec(42), rec(2)]
    R.jset(page, CLE, local); avant = cle(page)
    fichier = R.write_file(W, 'r7.json', env_avec(B, X))
    ouvert = ouvrir(page, fichier)
    ecran = texte_ecran(page)
    check(ouvert and 'tes 3 résultats WOD de ce téléphone seront remplacés par 3 résultats de la sauvegarde' in ecran and '2 ne sont pas dans la sauvegarde' in ecran
          and re.search(r'Résultats WOD\s+3\s+3', ecran) is not None, 'R7 écran : avertissement avec les nombres (%s)' % [l for l in ecran.splitlines() if 'WOD' in l])
    page.click('#restore-confirm-btn'); page.wait_for_timeout(250)
    msg = page.inner_text('#confirm-modal-message'); bouton = page.text_content('#confirm-modal-confirm').strip()   # textContent : sans les majuscules du CSS
    check('Remplacer tes 3 résultats WOD de ce téléphone par 3 résultats de la sauvegarde' in msg and '2 ne sont pas dans la sauvegarde' in msg and bouton == 'Remplacer mes résultats WOD',
          'R7 confirmation explicite avec le nombre de résultats remplacés (%s | %s)' % (msg, bouton))
    page.click('#confirm-modal-cancel'); page.wait_for_timeout(300)
    check(cle(page) == avant and R.restore_open(page) and not page.is_visible('#confirm-modal-overlay'), 'R7 Annuler : rien n’est remplacé, l’écran reste ouvert')
    page.click('#restore-confirm-btn'); page.wait_for_timeout(250); page.click('#confirm-modal-confirm'); page.wait_for_timeout(250)
    check('Dernière confirmation' in page.inner_text('#confirm-modal-message') and cle(page) == avant, 'R7 après la confirmation des résultats : la dernière confirmation suit, rien n’est encore écrit')
    page.click('#confirm-modal-confirm'); page.wait_for_timeout(1500); R.wait_reload(page)
    check(json.loads(cle(page)) == trie(X) and json.loads(R.data(page)['ovryk.sessions']) == B['sessions'], 'R7 après les deux confirmations : résultats remplacés par ceux de la sauvegarde')
    # R9 annulation : les résultats d'avant reviennent
    R.settings(page); page.click('#restore-undo-btn'); page.wait_for_timeout(600)
    ecran = texte_ecran(page)
    check('seront remplacés par 3 résultats de la copie' in ecran and '3 ne sont pas dans la copie' not in ecran, 'R9 écran d’annulation : avertissement sur les résultats (%s)' % [l for l in ecran.splitlines() if 'WOD' in l])
    confirmer(page, avec_resultats=True)
    check(json.loads(cle(page)) == json.loads(avant), 'R9 annulation : les résultats d’avant reviennent à l’identique')
    ctx.close()

    # R8 mêmes résultats des deux côtés : aucune confirmation supplémentaire
    ctx, page, errors = R.fresh(b, A)
    R.jset(page, CLE, X)
    ouvert = ouvrir(page, R.write_file(W, 'r8.json', env_avec(B, X)))
    check(ouvert and 'seront remplacés par' not in texte_ecran(page), 'R8 mêmes résultats : aucun avertissement')
    page.click('#restore-confirm-btn'); page.wait_for_timeout(250)
    check('Dernière confirmation' in page.inner_text('#confirm-modal-message'), 'R8 mêmes résultats : la première confirmation est la dernière (pas d’étape en plus)')
    page.click('#confirm-modal-confirm'); page.wait_for_timeout(1500); R.wait_reload(page)
    check(json.loads(cle(page)) == trie(X), 'R8 résultats identiques gardés')
    ctx.close()

    # R10 annulation vers un téléphone sans résultats : la clé est retirée
    ctx, page, errors = R.fresh(b, A)
    check(cle(page) is None, 'R10 départ sans résultats')
    restaurer(page, R.write_file(W, 'r10.json', env_avec(B, X)))
    check(json.loads(cle(page) or 'null') == trie(X), 'R10 restauration : résultats du fichier écrits sans confirmation en plus (rien à remplacer)')
    R.settings(page); page.click('#restore-undo-btn'); page.wait_for_timeout(600)
    ecran = texte_ecran(page)
    check('seront remplacés par 0 résultat de la copie' in ecran, 'R10 écran d’annulation : les résultats saisis depuis seront remplacés (%s)' % [l for l in ecran.splitlines() if 'WOD' in l])
    confirmer(page, avec_resultats=True)
    check(cle(page) is None, 'R10 annulation vers un téléphone sans résultats : la clé est retirée')
    ctx.close()

    # R11 copie quotidienne locale non étendue
    ctx, page, errors = R.fresh(b, A)
    R.jset(page, CLE, X)
    page.evaluate("() => { for (const k of Object.keys(localStorage)) if (k.startsWith('ovryk.backup.')) localStorage.removeItem(k); }")
    page.reload(); page.wait_for_timeout(400)
    copies = {k: v for k, v in R.ls(page).items() if k.startswith('ovryk.backup.')}
    check(copies and all('wodResults' not in v and 'For time 12 min' not in v for v in copies.values()), 'R11 copies du jour sans les résultats WOD (%d copies)' % len(copies))
    ctx.close()

    # R12 sauvegarde en ligne
    ctx, page, errors = R.fresh(b, A)
    R.jset(page, CLE, X); connecter(page)
    fk = Fake(page, {'POST /rest/v1/backups': [(201, '')], 'VERIFY': [(200, 'echo')]})
    R.settings(page); page.click('#cloud-upload-btn'); page.wait_for_timeout(1200)
    envoi = fk.sent[-1] if fk.sent else None
    charge = json.loads(envoi['payload']) if envoi and isinstance(envoi.get('payload'), str) else (envoi or {}).get('payload')
    check(charge and charge['data'].get('wodResults') == trie(X) and envoi['fingerprint'] == R.fnv(R.js_stringify(charge['data'])),
          'R12 envoi en ligne : résultats inclus par la même fonction que l’export, empreinte comprise')
    ctx.close()
    ctx, page, errors = R.fresh(b, A)
    R.jset(page, CLE, [rec(51)]); connecter(page)
    env12 = env_avec(B, Y)
    ligne = {'id': '11111111-1111-4111-8111-111111111111', 'created_at': '2026-10-12T09:15:00+00:00',
             'sessions_count': env12['summary']['sessionsCompleted'], 'fingerprint': env12['summary']['checksum'], 'last_session': env12['summary']['lastSessionAt']}
    fk = Fake(page, {'LIST': [(200, [ligne])], 'DL': [(200, [{'payload': R.js_stringify(env12), 'fingerprint': env12['summary']['checksum'],
                                                                  'sessions_count': env12['summary']['sessionsCompleted']}])]})
    R.settings(page); page.click('#cloud-list-btn'); page.wait_for_timeout(700)
    page.locator('.cloud-backup-item').nth(0).click(); page.wait_for_timeout(900)
    ouvert = R.restore_open(page)
    check(ouvert and 'seront remplacés par 2 résultats de la sauvegarde' in texte_ecran(page), 'R12 restauration en ligne : même écran, même avertissement')
    if ouvert: confirmer(page, avec_resultats=True)
    check(ouvert and json.loads(cle(page) or 'null') == trie(Y), 'R12 restauration en ligne : résultats de la sauvegarde repris')
    ctx.close()

    # R13 réinitialisation
    ctx, page, errors = R.fresh(b, A)
    R.jset(page, CLE, X)
    R.settings(page); page.click('#reset-app-btn'); page.wait_for_timeout(200); page.click('#confirm-modal-confirm')
    R.wait_reload(page, 1500)
    check(cle(page) is None, 'R13 réinitialisation : ovryk.wodResults effacée')
    ctx.close()

    # R14 copie de restauration dont la clé est abîmée : reste utilisable
    ctx, page, errors = R.fresh(b, A)
    R.rawset(page, CLE, 'abîmé {'); avant = cle(page)
    restaurer(page, R.write_file(W, 'r14.json', env_avec(B, Y)))
    R.settings(page)
    visible = page.is_visible('#restore-undo-btn')
    if visible:
        page.click('#restore-undo-btn'); page.wait_for_timeout(600)
        confirmer(page, avec_resultats=R.restore_open(page) and 'seront remplacés' in texte_ecran(page))
    check(visible and cle(page) == avant and json.loads(R.data(page)['ovryk.sessions']) == A['sessions'],
          'R14 résultats abîmés avant la restauration : la copie reste utilisable, l’annulation remet tout tel quel')
    check(not errors, 'R14 aucune erreur JavaScript (%s)' % errors[:2])
    ctx.close()
    b.close()
R.done()
