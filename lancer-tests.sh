#!/bin/bash
# Lance TOUS les tests actuels d'Ovryk, au premier plan, et s'arrête au premier échec.
# Usage : ./lancer-tests.sh <export de référence .json> <export ancien .json>   (depuis n'importe où)
#   Lot 20 (WOD) : 3e et 4e arguments facultatifs, le programme privé .txt et le catalogue privé .json : ajoute la
#   suite anti-recopie (outils/anti-recopie-wod.js). Ces fichiers sont lus en argument, jamais copiés dans le dépôt.
#   Les deux exports sont des fichiers personnels (jamais versionnés) : ils sont passés en arguments, aucun nom n'est écrit ici.
#   REF_HTML=chemin/index.html ./lancer-tests.sh   (version de référence ; par défaut index.html de la branche main)
# Prérequis : python3 avec playwright (chromium), node, git et deux exports Ovryk. Rien n'est écrit dans l'app installée :
#   les tests tournent sur des copies locales ; le serveur de test (port 8765) est démarré ici s'il ne tourne pas et arrêté à la fin.
cd "$(dirname "$0")" || exit 1
T=dossier-lots/tests
E1="$1"
E0="$2"
WOD_TXT="$3"
WOD_JSON="$4"
PY=""; for c in /usr/bin/python3 python3; do "$c" -c "import playwright" 2>/dev/null && { PY=$c; break; }; done
[ -n "$PY" ] || { echo "python3 avec playwright introuvable"; exit 1; }
[ -f "$E1" ] && [ -f "$E0" ] || { echo "Usage : ./lancer-tests.sh <export de référence .json> <export ancien .json>"; exit 1; }

WORK=$(mktemp -d); LOG="$WORK/logs"; OUT="$WORK/captures"; mkdir -p "$LOG" "$OUT"
SRV_PID=""
cleanup() { [ -n "$SRV_PID" ] && kill "$SRV_PID" 2>/dev/null; rm -rf "$WORK"; }
trap cleanup EXIT
if [ -n "$REF_HTML" ]; then REF="$REF_HTML"; else REF="$WORK/reference-main.html"; git show main:index.html > "$REF" 2>/dev/null || { echo "git show main:index.html impossible"; exit 1; }; fi
if ! curl -s -o /dev/null http://127.0.0.1:8765/index.html; then
  "$PY" -m http.server 8765 --bind 127.0.0.1 >/dev/null 2>&1 & SRV_PID=$!
  for i in 1 2 3 4 5 6 7 8 9 10; do curl -s -o /dev/null http://127.0.0.1:8765/index.html && break; sleep 0.5; done
fi

N=0; RESUME=()
# juge : succès si code 0 ET une ligne de bilan « tout réussi » (a/a, 0 échec(s), 0 contrôle(s) en échec, 0 différence(s))
bilan() {
  awk '
    /^[[:space:]]*[0-9]+[[:space:]]*\/[[:space:]]*[0-9]+[[:space:]]*$/ { split($0, a, "/"); gsub(/[[:space:]]/, "", a[1]); gsub(/[[:space:]]/, "", a[2]); if (a[1] == a[2] && a[2] > 0) { r = a[1] " / " a[2]; ok = 1 } else { ok = 0 } }
    /0 échec\(s\) sur [0-9]+ contrôles/ { match($0, /sur [0-9]+/); r = "0 échec sur " substr($0, RSTART + 4, RLENGTH - 4); ok = 1 }
    /^0 contrôle\(s\) sur [0-9]+ en échec/ { match($0, /sur [0-9]+/); r = "0 échec sur " substr($0, RSTART + 4, RLENGTH - 4); ok = 1 }
    /^0 différence\(s\)/ { r = "0 différence"; ok = 1 }
    END { if (ok) print r; else exit 1 }' "$1"
}
suite() {   # suite <nom> <commande...>
  local nom="$1"; shift; N=$((N + 1)); local f="$LOG/$N.log" t0=$SECONDS
  printf '%-34s ' "$nom"
  "$@" > "$f" 2>&1; local rc=$?
  local res; res=$(bilan "$f"); local okb=$?
  if [ $rc -eq 0 ] && [ $okb -eq 0 ]; then RESUME+=("ok   $nom : $res ($((SECONDS - t0)) s)"); echo "ok  $res ($((SECONDS - t0)) s)"; return 0; fi
  echo "ÉCHEC (code $rc)"; echo "----- fin de la sortie de $nom -----"; tail -25 "$f"; echo "-----"
  RESUME+=("ÉCHEC $nom"); resume; exit 1
}
resume() { echo; echo "===== Résumé ====="; printf '%s\n' "${RESUME[@]}"; }
custom() {  # custom <nom> <motif attendu> <motif interdit> <commande...>
  local nom="$1" want="$2" bad="$3"; shift 3; N=$((N + 1)); local f="$LOG/$N.log" t0=$SECONDS
  printf '%-34s ' "$nom"
  "$@" > "$f" 2>&1; local rc=$?
  if [ $rc -eq 0 ] && grep -q -e "$want" "$f" && ! grep -q -e "$bad" "$f"; then RESUME+=("ok   $nom ($((SECONDS - t0)) s)"); echo "ok ($((SECONDS - t0)) s)"; return 0; fi
  echo "ÉCHEC (code $rc)"; echo "----- sortie de $nom -----"; tail -25 "$f"; echo "-----"
  RESUME+=("ÉCHEC $nom"); resume; exit 1
}

echo "Référence : $REF"; echo

# contrôles statiques et rapides
custom "check.sh (syntaxe, cycles, smoke)" "SMOKE_OK" "FAIL" bash $T/check.sh
custom "undef.py (références)" "UNDEF_OK" "UNDEF_FAIL" $PY $T/undef.py

# restauration locale (147 contrôles)
for t in refus ecriture annulation reinit export gardes cloud wod resultats; do suite "restauration : $t" $PY $T/test_restore_$t.py "$OUT"; done

# cycles
for t in cycles_seance cleanup auto_upload disques_jour ecart_cumule; do suite "$t" $PY $T/test_$t.py "$OUT"; done
suite "cycles famille" $PY $T/test_cycles_famille.py "$OUT" "$E1"
suite "cycles 20" $PY $T/test_cycles_20.py "$OUT" "$E0"
suite "cycles C37 à C50" $PY $T/test_cycles_c37_c50.py index.html
suite "cycles C37 à C50 contre main" $PY $T/test_cycles_c37_c50.py index.html "$REF"

# 1RM
suite "estimation du 1RM" $PY $T/test_estimation_1rm.py index.html
suite "calibrage du 1RM" $PY $T/test_calibrage_1rm.py index.html
suite "contrôle des 1RM" $PY $T/test_controle_1rm.py index.html
# LOT-25, L-1 : recopie du 1RM validé quand une écriture échoue (constat 2 du second audit des cycles)
suite "recopie du 1RM en échec" $PY $T/test_recopie_1rm.py index.html

# module WOD (lot 20) : outil de construction et validation de l'import, sur données fictives
suite "WOD : construction" $PY $T/test_wod_construction.py
suite "WOD : validation de l'import" $PY $T/test_wod_validation.py
suite "WOD : onglet et import" $PY $T/test_wod_onglet.py
suite "WOD : filtres" $PY $T/test_wod_filtres.py
suite "WOD : résultats" $PY $T/test_wod_resultats.py
# LOT-25, L-2 (v243) : modifier un résultat, lecture tolérante de sig, ligne « modifiés » à la restauration, texte B3
suite "WOD : modifier un résultat" $PY $T/test_wod_modifier.py "$OUT"
# LOT-25, L-3 (v244) : signature sig, regroupement « Par date / Par WOD », badge par groupe, R1 à R3 de l'audit de L-2 ;
# badges comparés à v243-stable (git show), aussi sur le catalogue privé s'il est fourni (comptes seulement)
if [ -n "$WOD_JSON" ]; then suite "WOD : signature" node $T/test_wod_signature.js --catalogue "$WOD_JSON"
else suite "WOD : signature" node $T/test_wod_signature.js; fi
suite "WOD : groupes et signature" env OVRYK_WOD_CATALOGUE="$WOD_JSON" $PY $T/test_wod_groupes.py "$OUT"
# LOT-26 (v245) : lancement d'un WOD (clé ovryk.wodLance hors DB_KEYS), Enregistrer seulement après Lancer
suite "WOD : lancement" $PY $T/test_wod_lance.py "$OUT"
# retouches-3 (v240) : mutations de la validation du catalogue et de l'interface (catalogue illisible, stockage plein)
suite "WOD : mutations de la validation" $PY $T/mutations_wod_validation.py
suite "WOD : mutations de l'interface" $PY $T/mutations_wod_interface.py
# LOT-24 : empreinte et cap des résultats WOD identiques à v240-stable ; catalogue privé en argument si fourni (comptes seulement)
if [ -n "$WOD_JSON" ]; then suite "WOD : empreinte et cap (v240)" node $T/test_wod_empreinte.js --catalogue "$WOD_JSON"
else suite "WOD : empreinte et cap (v240)" node $T/test_wod_empreinte.js; fi
# LOT-24 (v242) : chrono intégré retiré (point de retour v240-stable) ; rien n'en reste, empreinte et cap inchangés
suite "WOD : sans chrono" $PY $T/test_wod_sans_chrono.py
suite "WOD : mutations sans chrono" $PY $T/mutations_wod_sans_chrono.py
# LOT-27, D7 (v252) : liste du bas de l'onglet WOD (catalogue privé filtré, lecture seule) et preuve que le test sait échouer
suite "WOD : liste du catalogue" $PY $T/test_wod_liste.py "$OUT"
suite "WOD : mutations de la liste" $PY $T/mutations_wod_liste.py
# LOT-25, L-1 : les contrôles ajoutés en L-1 savent échouer (témoins, robustesse, mutations)
suite "LOT-25 : mutations de L-1" $PY $T/mutations_lot25_l1.py
suite "LOT-25 : mutations de L-2" $PY $T/mutations_lot25_l2.py
suite "LOT-25 : mutations de L-3" $PY $T/mutations_lot25_l3.py
suite "LOT-26 : mutations du lancement" $PY $T/mutations_lot26.py
if [ -n "$WOD_TXT" ] && [ -n "$WOD_JSON" ]; then
  custom "WOD : anti-recopie" "ANTI_RECOPIE_OK" "ANTI_RECOPIE_FAIL" node outils/anti-recopie-wod.js "$WOD_TXT" "$WOD_JSON"
fi

# tirage
for t in historique chemins fin; do suite "tirage : $t" $PY $T/test_tirage_$t.py index.html; done

# minuteur, anneau, défilement, séance
suite "minuteur de repos" $PY $T/test_minuteur_repos.py index.html
suite "anneau de repos" $PY $T/test_anneau_repos.py index.html
suite "défilement de série" $PY $T/test_defilement_serie.py index.html
suite "étape 7" $PY $T/test_etape7.py index.html
suite "ajuster sans cycle" $PY $T/test_ajuster_sans_cycle.py index.html

# push
suite "push lot 2 (app minimale)" $PY $T/test_push_lot2.py index.html
suite "push lot 3 (minuteur)" $PY $T/test_push_minuteur.py index.html
suite "push lot 4 (finitions)" $PY $T/test_push_finitions.py index.html

# échappement des textes saisis (point 2.11)
suite "échappement HTML" $PY $T/test_escape_html.py index.html

# stockage plein (écritures refusées, bandeau, cycle différé, nettoyage des copies du jour)
suite "stockage plein" $PY $T/test_stockage_plein.py "$OUT"
suite "rétention des copies du jour" $PY $T/test_retention_copies.py "$OUT"
suite "EMOM, affichage" $PY $T/test_emom_affichage.py index.html
suite "EMOM, minuteur" $PY $T/test_emom_minuteur.py index.html

# comparaisons avec la référence
suite "progrès (avant / après)" $PY $T/test_progres.py index.html "$REF" "$E1"
suite "séance (avant / après)" $PY $T/avant_apres_seance.py "$REF" index.html "$E1"
custom "export de référence identique à main" "erreurs JS main/refonte: \[\] \[\]" "False" $PY $T/compare_export.py "$REF" index.html "$E1"

# LOT-27 (design v2) : aucune requête externe, zéro écriture à l'ouverture des écrans, boutons de v245-stable présents,
# aucune erreur JS, aucun débordement (390 et 375 px, clair et sombre) ; mutations ; contrôle du diff de la livraison
suite "design v2" $PY $T/test_design_v2.py "$OUT" "$E1"
suite "design v2 : mutations" $PY $T/mutations_design_v2.py
custom "contrôle de livraison" "LIVRAISON_OK" "LIVRAISON_FAIL" bash outils/controle-livraison.sh

resume; echo; echo "Tous les tests passent ($N suites)."
