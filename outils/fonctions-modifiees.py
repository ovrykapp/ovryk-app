"""Lot design-v2 : liste les fonctions JavaScript de index.html modifiées, ajoutées ou disparues par rapport à un tag
(v245-stable par défaut), et refuse toute modification d'une fonction sensible (sauvegarde, restauration, export, import,
DB_KEYS, migrateSchema, wipeAppDataAndReload, lecture et écriture des clés ovryk.*).
Méthode : diff ligne à ligne du plus long <script> ; chaque ligne changée est rattachée à la déclaration de fonction qui la
précède (function nom(, nom: function, var nom = function). Une ligne changée hors fonction est rattachée à « (hors fonction) ».
Fonctions disparues : noms déclarés dans la référence et absents maintenant.
Usage : python3 outils/fonctions-modifiees.py [tag]   Dernière ligne : FONCTIONS_OK ou FONCTIONS_FAIL."""
import difflib, re, subprocess, sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
TAG = sys.argv[1] if len(sys.argv) > 1 else 'v245-stable'
DECL = re.compile(r'^\s*(?:async\s+)?function\s+([A-Za-z0-9_$]+)\s*\(|^\s*(?:var|let|const)\s+([A-Za-z0-9_$]+)\s*=\s*function\b|^\s*([A-Za-z0-9_$]+)\s*:\s*function\b')
SENSIBLE = re.compile(r'export|restor|backup|cloud|migrat|wipe|readJSON|writeJSON|^lire|^ecrire|^save|^load|storage|upload|import|copie|snapshot|DB_KEY|persist|DailyBackup|hashBackup|validateBackup|applyBackup', re.I)
# fonctions d'affichage lues seulement, autorisées malgré leur nom (aucune n'écrit) : liste vide au départ, à justifier une par une
AUTORISEES = set()

def script(texte):
    return max(re.findall(r'<script>(.*?)</script>', texte, re.S), key=len).split('\n')

def noms(lignes):
    out = []
    for l in lignes:
        m = DECL.match(l)
        if m: out.append(next(g for g in m.groups() if g))
    return out

def rattacher(lignes, idx):
    for i in range(idx, -1, -1):
        m = DECL.match(lignes[i])
        if m: return next(g for g in m.groups() if g)
    return '(hors fonction)'

ref_txt = subprocess.run(['git', 'show', TAG + ':index.html'], cwd=str(RACINE), capture_output=True, text=True, check=True).stdout
cur_txt = (RACINE / 'index.html').read_text(encoding='utf-8')
a, b = script(ref_txt), script(cur_txt)
modif, ajout = set(), set()
na, nb = set(noms(a)), set(noms(b))
for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
    if tag == 'equal': continue
    for i in range(i1, i2): modif.add(rattacher(a, i))
    for j in range(j1, j2): modif.add(rattacher(b, j))
ajout = nb - na
disparues = sorted(na - nb)
modifiees = sorted(n for n in modif if n not in ajout)
print('Référence : %s' % TAG)
print('Fonctions ajoutées (%d) : %s' % (len(ajout), ', '.join(sorted(ajout)) or 'aucune'))
print('Fonctions modifiées (%d) : %s' % (len(modifiees), ', '.join(modifiees) or 'aucune'))
print('Fonctions disparues (%d) : %s' % (len(disparues), ', '.join(disparues) or 'aucune'))
interdites = sorted(n for n in modifiees + disparues if n != '(hors fonction)' and SENSIBLE.search(n) and n not in AUTORISEES)
dbk = [l for l in difflib.unified_diff(a, b, lineterm='', n=0) if l[:1] in '+-' and not l.startswith(('+++', '---')) and ('DB_KEYS' in l or 'migrateSchema' in l or 'wipeAppDataAndReload' in l)]
if interdites: print('Fonctions sensibles touchées : ' + ', '.join(interdites))
if dbk: print('Lignes DB_KEYS / migrateSchema / wipeAppDataAndReload touchées : %d' % len(dbk))
if disparues: print('Fonction existante supprimée : interdit sans accord de Ruben')
print('FONCTIONS_OK' if not interdites and not dbk and not disparues else 'FONCTIONS_FAIL')
sys.exit(0 if not interdites and not dbk and not disparues else 1)
