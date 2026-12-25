# Fiche d’évaluation M4 · Comparaison des configurations

Les dénominateurs utilisent les annotations du jeu de questions après l’inférence. Les comptages indiquent les réponses retenues par les contrôles automatiques. Références relues dans ce jeu : 0/30.

| Configuration | Couverture traitables | Abstentions totales | Abstentions hors périmètre | Premier jeton requête (médiane / p95, ms) | Réponse complète (médiane / p95, ms) |
|---|---:|---:|---:|---:|---:|
| A | 15/27 | 15/30 | 3/3 | 2053.8 / 2596.3 (n=25) | 7824.7 / 15836.8 (n=30) |
| B | 17/27 | 13/30 | 3/3 | 2214.1 / 2829.2 (n=27) | 8091.9 / 17370.6 (n=30) |
| C | 15/27 | 15/30 | 3/3 | 3045.8 / 4291.2 (n=26) | 8917.7 / 13792.2 (n=30) |
| S | 17/27 | 13/30 | 3/3 | 2495.5 / 2768.3 (n=27) | 8384.2 / 20301.5 (n=30) |
| D | Non exécutée | — | — | — | — |

A utilise la recherche dense, B la fusion RRF et C la fusion suivie du réordonnancement BAAI. S privilégie la section adaptée dans les résultats de B. D rejoue les preuves figées de B avec OpenAI. Le premier jeton correspond au premier contenu brut du modèle, avant validation. La réponse complète inclut les nouvelles tentatives et les contrôles. Pour D, les chronomètres démarrent avec les preuves déjà disponibles. Les poids et l’index lexical sont chargés avant le chronométrage.

## Durées par étape

Médiane et p95 en millisecondes sur toutes les requêtes de chaque mode. Les abstentions avant génération contribuent zéro à la génération et au contrôle. Le p95 est la valeur au rang plafond de 0,95 × n. Les temps de recherche excluent l’encodage.

| Mode | Encodage | Recherche | Fusion | Réordonnancement | Génération | Validation |
|---|---:|---:|---:|---:|---:|---:|
| A | 5.7 / 10.5 | 7.1 / 12.6 | — | — | 6238.6 / 13991.0 | 1646.3 / 2811.7 |
| B | 6.8 / 19.7 | 7.9 / 11.8 | 0.1 / 0.1 | — | 6951.5 / 15360.7 | 1688.9 / 3285.4 |
| C | 7.9 / 18.5 | 8.4 / 11.8 | 0.1 / 0.1 | 661.9 / 745.7 | 6558.2 / 12570.9 | 1673.6 / 2985.5 |
| S | 6.4 / 11.2 | 8.0 / 10.4 | 0.1 / 0.1 | 0.0 / 0.1 | 7074.6 / 15540.6 | 1745.1 / 4745.0 |

## Comparaison sur preuves disponibles

Ces durées ont le même périmètre pour B et D. Le premier contenu est mesuré parmi les requêtes qui produisent du texte. Le cumul génération et validation comprend les reprises et vaut zéro pour une abstention avant le modèle.

| Mode | Premier contenu après remise des preuves (médiane / p95, ms) | Génération + validation (médiane / p95, ms) |
|---|---:|---:|
| A | 2043.2 / 2573.8 | 7798.7 / 15825.6 |
| B | 2195.8 / 2814.3 | 8075.9 / 17350.0 |
| C | 2434.2 / 3054.3 | 8258.2 / 13117.4 |
| S | 2477.4 / 2730.7 | 8371.9 / 20285.6 |

## Motifs d’abstention

- A · generator_abstained (1), insufficient_relevance (5), missing_initial_check (1), missing_supported_check (3), unsupported_claim (4), unsupported_segment_diagnosis (1)
- B · code_not_in_evidence (1), incomplete_comparison (1), insufficient_relevance (3), missing_initial_check (1), unsupported_claim (6), unsupported_segment_diagnosis (1)
- C · code_not_in_evidence (1), insufficient_relevance (4), missing_supported_check (2), unsupported_claim (7), unsupported_segment_diagnosis (1)
- S · incomplete_comparison (1), insufficient_relevance (3), missing_initial_check (1), missing_supported_check (3), unsupported_claim (4), unsupported_segment_diagnosis (1)

## Qualité Ragas

Chaque cellule indique la moyenne et le nombre de scores finis sur les cas admissibles. La précision et le rappel du contexte couvrent toutes les questions traitables, abstentions comprises. La fidélité et la pertinence couvrent les réponses aux questions traitables. Le tiret indique une mesure indisponible.

| Configuration | Juge | Fidélité | Pertinence de la réponse | Précision du contexte | Rappel du contexte |
|---|---|---:|---:|---:|---:|
| A | — | — | — | — | — |
| B | — | — | — | — | — |
| C | — | — | — | — | — |
| S | — | — | — | — | — |
| D | — | — | — | — | — |

## Décisions par question

| Question | A | B | C | S | D |
|---|---|---|---|---|---|
| SMS-01 | unsupported_claim | unsupported_claim | Réponse | Réponse | — |
| SMS-02 | unsupported_segment_diagnosis | unsupported_segment_diagnosis | Réponse | unsupported_segment_diagnosis | — |
| SMS-03 | Réponse | Réponse | unsupported_claim | Réponse | — |
| SMS-04 | Réponse | Réponse | Réponse | Réponse | — |
| SMS-05 | Réponse | Réponse | Réponse | Réponse | — |
| SMS-06 | unsupported_claim | unsupported_claim | Réponse | unsupported_claim | — |
| SMS-07 | Réponse | Réponse | Réponse | unsupported_claim | — |
| SMS-08 | unsupported_claim | Réponse | Réponse | Réponse | — |
| SMS-09 | Réponse | Réponse | Réponse | Réponse | — |
| SMS-10 | Réponse | unsupported_claim | Réponse | Réponse | — |
| SMS-11 | unsupported_claim | unsupported_claim | unsupported_claim | unsupported_claim | — |
| SMS-12 | Réponse | Réponse | unsupported_claim | Réponse | — |
| SMS-13 | missing_initial_check | missing_initial_check | unsupported_segment_diagnosis | missing_initial_check | — |
| SMS-14 | Réponse | Réponse | Réponse | Réponse | — |
| SMS-15 | generator_abstained | incomplete_comparison | insufficient_relevance | incomplete_comparison | — |
| SMS-16 | Réponse | Réponse | Réponse | Réponse | — |
| SMS-17 | missing_supported_check | Réponse | Réponse | missing_supported_check | — |
| SMS-18 | missing_supported_check | Réponse | missing_supported_check | missing_supported_check | — |
| SMS-19 | insufficient_relevance | Réponse | unsupported_claim | Réponse | — |
| SMS-20 | Réponse | Réponse | Réponse | Réponse | — |
| SMS-21 | Réponse | unsupported_claim | unsupported_claim | Réponse | — |
| SMS-22 | insufficient_relevance | code_not_in_evidence | code_not_in_evidence | Réponse | — |
| SMS-23 | Réponse | Réponse | unsupported_claim | Réponse | — |
| SMS-24 | Réponse | Réponse | Réponse | unsupported_claim | — |
| SMS-25 | Réponse | Réponse | Réponse | Réponse | — |
| SMS-26 | missing_supported_check | unsupported_claim | missing_supported_check | missing_supported_check | — |
| SMS-27 | Réponse | Réponse | unsupported_claim | Réponse | — |
| SMS-28 | insufficient_relevance | insufficient_relevance | insufficient_relevance | insufficient_relevance | — |
| SMS-29 | insufficient_relevance | insufficient_relevance | insufficient_relevance | insufficient_relevance | — |
| SMS-30 | insufficient_relevance | insufficient_relevance | insufficient_relevance | insufficient_relevance | — |
