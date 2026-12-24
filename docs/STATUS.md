# État de coordination

Dernière mise à jour : 24 décembre 2026 — M4 implémenté partiellement et mesuré en Docker, branche `feat/m4-grounded-generation`

## M3 — publié et fusionné

- `publication/m3-hybrid-retrieval` a été créé depuis `origin/main`, avec les commits M3 cherry-pickés sans réécriture.
- La branche a été poussée puis fusionnée normalement dans `main` par le commit `58720316a4bf394fb77f296c0ccc10b67d66abec`.
- GitHub Actions `51675726586` et le contrôle post-merge `51676363970` sont terminés avec les cinq jobs en succès : retrieval, integration, scope, storage et api.
- La branche `backup/m3-before-review` conserve le receipt M3 original avant correction ; `backup/publication-m3` conserve la publication.
- Le chapitre 3 ne duplique plus M3 ; le chapitre 4 documente les pertes de sources 30005 en Q03 et 30022 en Q06, les durées par question et les agrégats.
- `docs/benchmarks/m3.json` reste inchangé par M4 et demeure la preuve M3. Les tests M3 recalculent les métriques, les rangs RRF et les scores à partir du receipt.
- Le build Docker ingest sans cache et le benchmark M3 réel ont été exécutés sur les 34 documents et 239 passages existants. Aucun volume de développement n’a été supprimé.

## M4 — implémentation indépendante en cours

- Terminé : branche `feat/m4-grounded-generation` créée après synchronisation non destructive de `main`. Le commit local `c1a70d2` relie les deux histoires indépendantes et conserve `backup/main-before-m4-sync`.
- Terminé : les 15 questions de `data/benchmark_candidates.json` sont le paquet de relecture préparatoire. Il contient 15 cas, dont 3 multi-sources ; `human_reviewed` reste `false` pour les 15 cas. Aucun fichier `data/benchmark_golden.json` n’a été fabriqué.
- Terminé : `app/generation.py` fournit le contrat de génération fondée, les citations `[C#]`, les extraits de preuve, le rejet des citations inconnues, le rejet des codes absents du contexte et l’abstention explicite.
- Terminé : `scripts/m4_grounded_eval.py` exécute la recherche hybride sur la collection réelle et enregistre les contextes, citations, réponses et durées.
- Terminé : `scripts/m4_retrieval_compare.py` compare dense, RRF et reranking avec rangs complets et temps par question ; il produit `docs/benchmarks/m4_retrieval_draft.json` sans toucher à M3.
- Terminé : `scripts/ragas_eval.py` et `requirements.m4.txt` sont présents. Le runner refuse de calculer Ragas tant que les 15 cas ne sont pas humainement relus et que les traces ne sont pas complètes.
- Terminé : `docs/benchmarks/m4_grounded_draft.json` conserve la trace Docker de génération extractive fondée : 15/15 réponses ont été produites avec citations sur 239 passages. Ce résultat est un smoke test de garde-fous, pas une validation humaine ni un score de qualité.
- Terminé : build Docker ingest propre après ajout explicite de `app/generation.py`, des scripts M4 et de `data/benchmark_candidates.json` au contexte autorisé. `docker compose ps` reste sain pour backend, frontend, PostgreSQL et Qdrant.
- Terminé : 26 tests pytest, Ruff check/format et `scripts/check_scope.py` passent localement. Le scope rapporte 15 questions candidates et 0 relue.

### Mesures M4 Docker — brouillon non relu

Receipt : `docs/benchmarks/m4_retrieval_draft.json`, collection `sms_current`, 34 documents, 239 passages, `BAAI/bge-reranker-base`, 15 questions candidates.

- Dense : recall@5 `1.000`, MRR@5 `0.933`.
- RRF : recall@5 `1.000`, MRR@5 `0.933`.
- Reranked : recall@5 `0.967`, MRR@5 `1.000`.
- Latence médiane / p95 : encodage `3.229 / 8.956 ms`, dense `1.943 / 4.488 ms`, BM25 `0.281 / 0.485 ms`, fusion `0.025 / 0.031 ms`, reranking `902.865 / 1 085.802 ms`, total `909.750 / 1 090.818 ms`.
- Le repère de 800 ms n’est pas atteint pour la réponse complète dans cette mesure ; le reranking domine. Ce relevé n’est pas comparable à une validation du jeu d’or, car les sources attendues sont encore candidates.

## Blocages et prochaines étapes

- Bloqué pour `M4-01` et les scores Ragas : relecture humaine des 15 questions, des sources exactes et des réponses de référence manquante. Aucune validation humaine n’est revendiquée.
- Ouvert pour `M4-02` : figer les versions de l’environnement Ragas, produire des traces avec le jeu relu, puis mesurer fidélité, pertinence, précision et rappel du contexte.
- Ouvert pour `M4-03` : conserver les exemples de preuve manquante et le cas multi-sources après relecture ; tester le modèle Transformer local en plus du chemin extractif sûr.
- Ouvert pour la latence : évaluer la réduction contrôlée des candidats, la mise en cache des requêtes et le choix du reranker sur le même jeu, avec répétitions et échecs conservés. Ne pas déclarer 800 ms atteint avant mesure.
- Prochaine action : soumettre `data/benchmark_candidates.json` à la relecture humaine, puis seulement créer `data/benchmark_golden.json` et lancer Ragas.

M3-01 est `VALIDÉ` avec `docs/benchmarks/m3.json` et la CI comme preuves. M4-01, M4-02 et M4-03 restent `OUVERTS`.
