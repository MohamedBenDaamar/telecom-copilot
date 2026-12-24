# État de coordination

Dernière mise à jour : 24 décembre 2026 — M3 terminé — branche `feat/hybrid-retrieval`

## M3 — préparation et implémentation

- Terminé : lecture de `README.md` et `docs/planning/Plan-TelecomCopilot.md`.
- Terminé : `docker compose ps` exécuté avec permission Docker ; backend, frontend, PostgreSQL et Qdrant sont sains.
- Terminé : branche locale créée avant la suite des modifications ; historique local inspecté. Aucun push effectué.
- Terminé : BM25 in-memory, recherche dense + lexicale en parallèle, fusion RRF `k=60`, trace des rangs et réordonnancement des 20 candidats ajoutés.
- Terminé : recette M3, commande reproductible et dépendances ingest documentées.
- Terminé : 19 tests unittest, Ruff check et Ruff format passent localement.
- Terminé : image ingest reconstruite et benchmark Docker réel exécuté avec `BAAI/bge-reranker-base` sur 34 documents et 239 passages ; `M3_RESULT` conservé dans `docs/benchmarks/m3.json`.
- Terminé : preuve enregistrée dans le chapitre français et le registre de recette ; `M3-01` passe à `VALIDÉ` sur cette base.
- Terminé : test d’intégrité du receipt M3 ajouté ; 20 tests unittest passent après ajout.
- Bloqué puis corrigé : le premier benchmark Docker a atteint le conteneur mais Hugging Face a choisi `/.cache`, non inscriptible pour UID 10001. Le cache du reranker est maintenant dirigé vers `source_cache/huggingface`; aucun volume n’a été supprimé ni modifié.
- Bloqué puis corrigé : après téléchargement complet du reranker, l’adaptateur BM25 utilisait directement les payloads renvoyés par `inventory()` au lieu de reconstruire les points avec leur identifiant. Aucun résultat M3 n’a été enregistré pendant cet échec.
- Bloqué puis corrigé : le calcul final du nombre de documents répétait cette confusion de forme dans le script de receipt. Les dix recherches ont été exécutées, mais aucun `M3_RESULT` n’a été produit ; la correction est limitée à l’assemblage du receipt.
- Bloqué puis corrigé : le fingerprint des passages contenait encore cette même hypothèse après le second passage complet. Aucun `M3_RESULT` n’a été produit ; les corrections ne touchent pas au classement.

## Prochaines étapes

1. Vérifier le diff final et l’état des services sans toucher aux volumes.
2. Contrôler l’historique distant avant toute publication Git.
3. Committer M3 ; M4 reste hors périmètre de ce jalon.

M3-01 est `VALIDÉ` avec `docs/benchmarks/m3.json` comme preuve. M4 et les critères suivants restent `OUVERTS`.
