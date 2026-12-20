---
description: Fusionne une PR (numéro en argument), nettoie les branches, vérifie GitHub Pages
argument-hint: <numéro de PR>
---

Fusionne la PR numéro $ARGUMENTS. Cette commande ne se lance que sur le go explicite de Ruben (ou dans le cas de fusion automatique de CLAUDE.md). Si $ARGUMENTS est vide ou n'est pas un nombre, demande le numéro.

1. Lis la PR : `gh pr view $ARGUMENTS --json state,mergeable,mergeStateStatus,headRefName`. Elle doit être `OPEN`, `MERGEABLE` et `CLEAN`. Si l'état est `UNKNOWN`, recommence jusqu'à six fois en attendant quelques secondes. Sinon, arrête-toi et dis pourquoi, sans rien fusionner.
2. Fusionne avec `gh pr merge $ARGUMENTS --merge`. Jamais `--squash`, jamais `--rebase`, jamais force push.
3. Passe sur main, `git pull`, puis supprime la branche de la PR en local (`git branch -d`) et sur origin (`git push origin --delete`), puis `git fetch --prune`. Les tags `archive/charge-semaines` et `archive/secours-charge` ne se touchent pas. Ne supprime aucune autre branche que celle de cette PR.
4. Relis les versions voulues dans `index.html` (APP_VERSION) et `sw.js` (CACHE_VERSION) sur main, puis vérifie que GitHub Pages sert les mêmes : `curl -s "https://ovrykapp.github.io/ovryk-app/index.html?x=N"` et `.../sw.js?x=N`, avec un paramètre qui change à chaque essai, en réessayant jusqu'à six fois toutes les 15 secondes (le déploiement prend un peu de temps). Si Pages ne sert pas la bonne version à la fin, dis-le.
5. Résumé court : PR fusionnée, branches supprimées, versions servies par Pages (index.html et sw.js). Si la PR touchait le Worker, rappelle les commandes de redéploiement que Ruben doit lancer lui-même.
