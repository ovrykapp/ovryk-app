#!/bin/bash
# Contrôles rapides de la règle 7 : syntaxe du script de index.html, 12 cycles (verifier-cycles.js), smoke.py.
# À lancer depuis n'importe où ; travaille à la racine du dépôt. Affiche SYNTAX_OK, CYCLES_OK, WOD_OK, CHRONO_OK, EMPREINTE_OK, SMOKE_OK.
# WOD_OK : bibliothèque du module WOD (outils/verifier-wod.js, lot 20), précache compris.
# CHRONO_OK : moteur du chrono WOD (dossier-lots/tests/test_wod_chrono_moteur.js, lot 22).
# EMPREINTE_OK : empreinte et cap des résultats WOD identiques à v240-stable (dossier-lots/tests/test_wod_empreinte.js, LOT-24).
cd "$(dirname "$0")/../.." || exit 1
PY=python3; for c in /usr/bin/python3 python3; do "$c" -c "import playwright" 2>/dev/null && { PY=$c; break; }; done
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
"$PY" - "$TMP/x.js" <<'PYEOF'
import re, sys
s = open('index.html', encoding='utf-8').read()
open(sys.argv[1], 'w').write(max(re.findall(r'<script>(.*?)</script>', s, re.S), key=len))
PYEOF
node --check "$TMP/x.js" && echo "SYNTAX_OK" || { echo "SYNTAX_FAIL"; exit 1; }
node outils/verifier-cycles.js | tail -1 | grep -q "valides" && echo CYCLES_OK || { echo CYCLES_FAIL; exit 1; }
node outils/verifier-wod.js | tail -1 | grep -q "WOD_OK" && echo WOD_OK || { echo WOD_FAIL; node outils/verifier-wod.js | grep ECHEC | head -8; exit 1; }
node dossier-lots/tests/test_wod_chrono_moteur.js | tail -1 | grep -q "CHRONO_OK" && echo CHRONO_OK || { echo CHRONO_FAIL; node dossier-lots/tests/test_wod_chrono_moteur.js | grep ECHEC | head -8; exit 1; }
node dossier-lots/tests/test_wod_empreinte.js | tail -1 | grep -q "EMPREINTE_OK" && echo EMPREINTE_OK || { echo EMPREINTE_FAIL; node dossier-lots/tests/test_wod_empreinte.js | grep ECHEC | head -8; exit 1; }
"$PY" dossier-lots/tests/smoke.py index.html 2>&1 | tail -1 | grep -q "passent" && echo SMOKE_OK || { echo SMOKE_FAIL; "$PY" dossier-lots/tests/smoke.py index.html 2>&1 | tail -8; exit 1; }
