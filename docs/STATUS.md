# État de coordination

Dernière mise à jour : 24 décembre 2026 — correction M3 terminée, CI vérifiée, plan M4 préparé — branche `publication/m3-hybrid-retrieval`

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
- Terminé : branche de sauvegarde `backup/m3-before-review` créée sur le receipt M3 original avant correction.
- Terminé : le chapitre 3 ne duplique plus les résultats M3 ; le chapitre 4 documente explicitement les pertes de 30005 en Q03 et de 30022 en Q06.
- Terminé : `docs/benchmarks/m3.json` conserve les durées de réordonnancement par question ; médiane 1 629,329 ms, p95 2 037,539 ms.
- Terminé : le test M3 recalcule les métriques dense/RRF/reranked, tous les MRR et tous les scores RRF à partir des rangs sauvegardés.
- Terminé : build Docker ingest propre sans cache réussi ; `.dockerignore` inclut explicitement `!scripts/hybrid_test.py`.
- Terminé : plan M4 préparé dans `docs/planning/Plan-M4.md`.
- Terminé : branche de publication créée depuis `origin/main`, puis commits M3 cherry-pickés ; aucun push ni merge effectué.
- Terminé : pytest CI `20 passed`, Ruff, scope et catalogue passent sur la branche de publication.
- Terminé : job de persistance isolé `PASS: both markers survived container replacement`.
- Terminé : smoke read-only `/health`, `/ready`, `/api/v1/examples` et `docker compose ps` passent ; les quatre services restent sains.
- Limite volontaire : les jobs CI qui arrêtent puis suppriment les volumes du projet de développement n’ont pas été lancés, afin de préserver les volumes et données demandés. Le benchmark M3 réel et le build propre ont déjà été exécutés séparément.
- Bloqué puis corrigé : le premier benchmark Docker a atteint le conteneur mais Hugging Face a choisi `/.cache`, non inscriptible pour UID 10001. Le cache du reranker est maintenant dirigé vers `source_cache/huggingface`; aucun volume n’a été supprimé ni modifié.
- Bloqué puis corrigé : après téléchargement complet du reranker, l’adaptateur BM25 utilisait directement les payloads renvoyés par `inventory()` au lieu de reconstruire les points avec leur identifiant. Aucun résultat M3 n’a été enregistré pendant cet échec.
- Bloqué puis corrigé : le calcul final du nombre de documents répétait cette confusion de forme dans le script de receipt. Les dix recherches ont été exécutées, mais aucun `M3_RESULT` n’a été produit ; la correction est limitée à l’assemblage du receipt.
- Bloqué puis corrigé : le fingerprint des passages contenait encore cette même hypothèse après le second passage complet. Aucun `M3_RESULT` n’a été produit ; les corrections ne touchent pas au classement.

## Prochaines étapes

1. Faire relire la branche de publication et décider d’un merge ; aucun merge automatique n’est effectué.
2. Obtenir une décision avant de commencer l’implémentation M4.

M3-01 est `VALIDÉ` avec `docs/benchmarks/m3.json` comme preuve. M4 et les critères suivants restent `OUVERTS`.
