#!/bin/bash
# Lot design-v2 : contrôles d'une livraison avant fusion, en plus de lancer-tests.sh.
#   1. APP_VERSION (index.html) égale à CACHE_VERSION (sw.js)
#   2. fonctions JS modifiées contre le tag de référence, aucune fonction sensible touchée (outils/fonctions-modifiees.py)
#   3. diff contre main propre : aucun chemin personnel, nom d'export, fichier privé ni trace de la référence externe
# Usage : bash outils/controle-livraison.sh [tag de référence]   Dernière ligne : LIVRAISON_OK ou LIVRAISON_FAIL.
cd "$(dirname "$0")/.." || exit 1
TAG="${1:-v245-stable}"; KO=0
PY=python3; for c in /usr/bin/python3 python3; do "$c" -c "import sys" 2>/dev/null && { PY=$c; break; }; done
A=$(grep -o "var APP_VERSION = '[^']*'" index.html | cut -d"'" -f2); C=$(grep -o "var CACHE_VERSION = '[^']*'" sw.js | cut -d"'" -f2)
if [ -n "$A" ] && [ "$A" = "$C" ]; then echo "versions : $A / $C"; else echo "ECHEC versions : $A / $C"; KO=1; fi
"$PY" outils/fonctions-modifiees.py "$TAG" || KO=1
# motifs interdits dans les lignes ajoutées (le dépôt est public)
MOTIFS='/Users/|/home/|rubenzerbib|ovryk-export-|catalogue-wod\.json|sugarwod|programmation-|plateau-v1|plateau_backups|Ovryk design|hroxwrcxvhpvlpmxeixw\.supabase\.co/rest/v1/plateau|BEGIN [A-Z ]*PRIVATE KEY|service_role'
TROUVE=$(git diff main --unified=0 -- . ':(exclude)outils/controle-livraison.sh' | grep '^+' | grep -v '^+++' | grep -E "$MOTIFS")
if [ -n "$TROUVE" ]; then echo "ECHEC diff : motif interdit"; echo "$TROUVE" | head -5 | cut -c1-160; KO=1; else echo "diff contre main : aucun motif interdit"; fi
# aucun fichier de la référence externe ajouté (noms de ses fichiers de code)
NOUV=$(git diff main --name-only --diff-filter=A)
if echo "$NOUV" | grep -E '(^|/)(app|wod|reglages|socle|data|style)\.(js|css)$|supabase\.sql$' >/dev/null; then echo "ECHEC fichier ajouté au nom d'un fichier de la référence"; KO=1; else echo "fichiers ajoutés : $(echo $NOUV | wc -w | tr -d ' ')"; fi
[ $KO -eq 0 ] && echo LIVRAISON_OK || echo LIVRAISON_FAIL
exit $KO
