# 4. Recherche hybride et réordonnancement

## 4.1 Protocole

Le jalon M3 reprend l’alias `sms_current` publié à M2, soit 34 documents et 239 passages de 256 caractères. Pour chaque question, Qdrant recherche les 20 passages les plus proches avec l’encodeur `Xenova/multilingual-e5-small`. En parallèle, BM25 classe les mêmes titres, sections et contenus (`k1=1,5`, `b=0,75`). Les deux listes sont fusionnées par identifiant stable avec Reciprocal Rank Fusion et `k=60`. Enfin, `BAAI/bge-reranker-base` réordonne les 20 candidats et cinq passages sont conservés.

Les questions de développement restent hors index. Le relevé conserve les identifiants, les scores et les rangs dense et BM25, le score RRF, puis les cinq scores du cross-encoder. La preuve reproductible est [docs/benchmarks/m3.json](../../benchmarks/m3.json), avec le protocole dans [docs/testing/M3.md](../../testing/M3.md).

## 4.2 Résultats mesurés

| Mode | Rappel documentaire à 5 | MRR à 5 |
|---|---:|---:|
| Dense seul | 0,90 | 0,82 |
| BM25 + RRF | 1,00 | 0,95 |
| RRF + réordonnancement | 0,90 | 1,00 |

La fusion retrouve les deux fiches de Q06 et place 30001 en première position pour Q09. Le réordonnancement donne le meilleur MRR, mais perd une source attendue sur Q03 (30005) et sur Q06 (30022) : les cinq résultats de Q06 ne contiennent plus que des passages de 30023. Il ne faut donc pas présenter le cross-encoder comme un gain uniforme sur ce jeu de dix questions.

Les médianes / p95 sont de 7,585 / 9,373 ms pour l’encodage, 4,477 / 11,430 ms pour la recherche parallèle et la fusion, 1 629,329 / 2 037,539 ms pour le réordonnancement et 1 641,466 / 2 051,621 ms pour le total. Le modèle était chargé avant la mesure. Le coût du cross-encoder domine et dépasse le repère de 800 ms sur le parcours complet. Cette mesure a été réalisée dans le conteneur ingest Docker local ARM64 et ne remplace pas l’évaluation humaine prévue en M4.

## 4.3 Limites et décision

M3-01 est validé sur le corpus réel et les dix questions fixées par M2. La fusion est retenue comme base de la suite, tandis que le réordonnancement reste mesuré et explicite dans les traces. Les scores des trois moteurs ne sont pas comparables entre eux ; seule la position dans chaque liste est utilisée. La fidélité des réponses, les 15 triplets relus et la génération restent à traiter dans M4.
