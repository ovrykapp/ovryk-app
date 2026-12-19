# Stockage plein (v218)

Toute écriture des données passe par `writeJSON`. Si le navigateur la refuse (stockage plein), la dernière valeur voulue reste en mémoire (`pendingWrites`) : `readJSON` la renvoie, donc l'écran, l'historique et l'export voient la même chose. Elle est réessayée après chaque écriture réussie, toutes les 30 secondes, au retour de l'app et au bouton Réessayer du bandeau.

* Un seul bandeau (`#storage-banner`), texte recalculé, qui dit ce qui n'est pas enregistré et propose Exporter maintenant. Il ne bloque rien.
* Les copies du jour `ovryk.backup.*` sont écrites par `writeDailyBackup` : un échec n'empêche plus le démarrage (avant, l'app ne démarrait plus).
* Fin de séance : `advanceCyclesForFinishedSession` n'est appelée que si la séance est réellement écrite ; sinon l'avance est différée (`deferredCycleAdvances`) et faite une seule fois à l'écriture réussie.
* Import, restauration et purge de la muscu : écriture groupée (`pendingTxn`), jamais gardée en attente ; l'ancien retour arrière reste en place. Refusés tant que des données sont en attente.
* Réglages, Données : « Stockage utilisé (estimation) » (somme des caractères de toutes les clés), avertissement à partir de 3 500 000 caractères, « Vérifier l'espace libre » (écrit puis supprime 250 000 caractères, à l'appui seulement), « Supprimer les sauvegardes du jour de plus de 14 jours » (confirmation, jamais automatique, uniquement `ovryk.backup.<jour>` et `ovryk.backup.forceCycles.<jour>` d'un jour valide).
* Rien ne relit les copies du jour (elles ne servent qu'à un secours manuel) : la restauration et l'annulation utilisent les points de restauration IndexedDB, la migration n'en lit aucune.
* La limite réelle d'un iPhone n'est pas prouvée : l'app ne la promet jamais.

Test : `dossier-lots/tests/test_stockage_plein.py` (49 contrôles, mutations vérifiées).
