# État de coordination

25 décembre 2026 · Reprise M4 sur `feat/m4-grounded-generation`

Le banc précédent consultait la cible `answerable` avant la génération. Ses trois abstentions hors périmètre sont invalides comme mesure de détection. Les fichiers historiques restent disponibles pour reproduire ce défaut.

Le contrôle Docker final a rejoué 30 questions avec le fichier candidat puis 31 avec uniquement les identifiants et les questions. Les 30 prédictions communes sont identiques, passages et citations compris. Sur les 27 cas proposés comme traitables, 23 ont reçu un extrait et quatre ont déclenché une abstention. Les trois hors périmètre ainsi que le témoin météo par SMS ont reçu cinq passages et déclenché une abstention. Les résultats sont conservés dans `docs/benchmarks/m4_extractive_verified.json` et `m4_questions_only_verified.json`.

La table française reprend les références proposées et toutes les URL, avec accès aux sections complètes. Les 30 décisions de relecture sont en attente. Les tests de régression vérifient la table et l’indépendance des prédictions. La suite locale compte 62 tests réussis, avec un test MLX exécuté séparément sur le Mac. Le contrôle de périmètre et le catalogue passent.

Le Mac dispose d’une puce Apple M4 et de 16 Gio de mémoire unifiée. Le premier essai MLX de Qwen2.5-3B-Instruct quantifié sur quatre bits a accepté une réponse sur 30. Le texte libre a notamment inversé une réserve sur SMS-04, puis le contrôle a rejeté la réponse. Le parcours contrôlé rattache chaque phrase au passage choisi par le modèle. La première passe française a donné deux réponses retenues avec Qwen2.5-3B et 21 avec Qwen3-4B sur 27 questions traitables. L’inspection de SMS-11 a révélé une attribution catégorique à partir de causes possibles. Le reçu final `docs/benchmarks/m4_blind_verified.json` conserve 15 réponses citées sur 27 questions traitables, 12 abstentions sur ces questions et quatre abstentions hors périmètre. SMS-11 et SMS-13 sont rejetées. SMS-14 cite les deux codes. Pour les 27 appels au modèle, la médiane de la réponse complète atteint 8 766,365 ms et son p95 12 762,248 ms. Le repère de 800 ms reste ouvert. Le contrôle natif sur une ligne fixe a accepté la traduction étayée et rejeté le conseil inversé ainsi que le délai inventé de 72 heures. Ragas 0.2.15 a produit et relu deux structures valides sur un exemple synthétique, avec verdicts 1 et 0 pour un fait étayé et sa contradiction. Le contrôle synthétique français des quatre métriques a également rendu quatre valeurs finies avec le juge local et les embeddings E5. La recherche utilise RRF sans réordonnancement par défaut.

Le jalon d’intégrité est enregistré localement dans `739bc5a`. Un contrôle Docker supplémentaire sur huit formulations sans étiquettes a refusé les quatre demandes étrangères au corpus et fourni trois extraits sur quatre questions de diagnostic. La paraphrase « veut dire » a déclenché une abstention erronée. Après correction, le même lot donne quatre réponses et quatre abstentions. Le build Docker sans cache a réussi. Le rejeu principal depuis cette image a reproduit les 31 prédictions avec leurs passages et citations.

## M3 — publié et fusionné

- `publication/m3-hybrid-retrieval` a été poussé puis fusionné normalement dans `main` par `58720316a4bf394fb77f296c0ccc10b67d66abec`.
- GitHub Actions `51675726586` et `51676363970` sont terminés avec les cinq jobs en succès.
- `backup/m3-before-review` et `backup/publication-m3` sont conservés.
- `docs/benchmarks/m3.json` est inchangé par M4 et reste la preuve M3.
- Le build Docker M3 et le benchmark réel ont utilisé les 34 documents et 239 passages existants sans supprimer de volume.

## M4 — historique des essais antérieurs au test aveugle

- M4 n’est ni publié ni fusionné.
- Le défaut P0 est corrigé : `ExtractiveGenerator` reçoit maintenant `question` et `list[Evidence]` structurés et ne parse plus le prompt complet, ce qui supprimait le premier marqueur `[C1]` de l’instruction et capturait la question.
- Le contrôle rejette désormais les échos de question, citations inconnues, codes absents, mauvais couples citation/code, affirmations sans support lexical, réponses multi-codes incomplètes et preuves absentes.
- Les 33 tests précédents ont été étendus à 39 tests : génération structurée, écho de question et de contexte, mapping de citation, multi-code incomplet, affirmation non étayée, hors périmètre avec retrieval non vide, et garde Ragas contre IDs/questions/receipt/citations invalides.
- Le paquet préparatoire contient maintenant 30 questions : 27 answerable réparties dans les six catégories du corpus et 3 hors périmètre. `human_reviewed` vaut `false` partout ; aucune golden set n’a été créée.
- `docs/review/M4-golden-review.md` contient les 30 lignes de relecture en français : question, réponse proposée, passage exact fourni, URL Twilio et décision `PENDING_HUMAN_REVIEW`.
- `scripts/ragas_eval.py` vérifie maintenant le hash des questions, le nombre et l’unicité des traces, l’égalité exacte des questions, les codes attendus, les marqueurs de citation, les passages et le mapping code/URL. Il configure explicitement un LLM et des embeddings Hugging Face locaux et refuse l’inférence externe.
- `scripts/m4_retrieval_compare.py` exécute dense et BM25 en parallèle avec `asyncio.gather` et enregistre dense, BM25, durée parallèle, fusion, reranking et total séparément.
- `scripts/m4_grounded_eval.py` sépare retrieval, fusion, reranking, premier jeton, génération et réponse complète. Le premier jeton est `null` pour l’extractif et mesuré par `TextIteratorStreamer` pour le modèle local.

### Receipts conservés

- Échec original conservé : `docs/benchmarks/m4_grounded_draft.json` contient les réponses qui capturaient la question ; `docs/benchmarks/m4_retrieval_draft.json` conserve l’ancienne comparaison sur 15 candidats. Ils ne sont pas écrasés.
- Nouveau smoke extractif : `docs/benchmarks/m4_grounded_corrected_extractive.json`, Docker, 239 passages, 26 réponses, 4 abstentions. Les 3 hors périmètre abstiennent ; les autres abstentions proviennent d’une preuve/couverture insuffisante.
- Nouveau modèle local réel : `docs/benchmarks/m4_grounded_corrected_transformer.json`, `google/flan-t5-small`, 0 réponse acceptée par les garde-fous, 30 abstentions après rejet des sorties qui copiaient les métadonnées du contexte. Ce décompte décrit le comportement du modèle et du filtre, pas une qualité humaine ou Ragas.
- Nouveau retrieval concurrent : `docs/benchmarks/m4_retrieval_corrected.json`, 30 candidats, 27 answerable. Dense recall@5 `0,778`, RRF `1,000`, reranked `0,981`; MRR dense `0,685`, RRF `0,781`, reranked `0,981`. Ces valeurs sont des mesures de candidats non relus.

### Latence Docker corrigée

- Retrieval concurrent : médiane `2,298 ms`, p95 `3,618 ms`; dense `2,256 / 3,579 ms`; BM25 `0,549 / 1,295 ms`.
- Reranking : `833,585 / 1 005,785 ms`; total recherche+reranking `838,859 / 1 012,602 ms`.
- Extractif : génération `0,014 ms` médiane, réponse complète `848,440 ms` médiane.
- Transformers local : premier jeton `94,510 ms` médiane sur 27 sorties, génération `12 188,390 ms`, réponse complète `13 070,726 ms`. Le repère de 800 ms n’est pas atteint pour une réponse complète.

## Blocages consignés avant la reprise aveugle

- `M4-01` reste ouvert : les 30 lignes attendent la relecture humaine et aucune réponse de référence n’est considérée validée.
- `M4-02` reste ouvert : Ragas n’a pas été lancé et aucun score n’est publié. Il sera lancé seulement après `data/benchmark_golden.json` accepté et traces cohérentes.
- `M4-03` reste ouvert : le modèle local réel est exécuté, mais ses réponses sont fortement rejetées par les garde-fous ; aucune validation de qualité n’est revendiquée.
- Le 800 ms complet reste non atteint. Les prochaines optimisations doivent conserver les mesures séparées et les échecs.

M3-01 est `VALIDÉ`. M4-01, M4-02 et M4-03 restent `OUVERTS`. Aucun merge ou push M4 n’est autorisé à ce stade.


## Prochaine étape M4

Les 30 références proposées attendent la relecture humaine. Après acceptation d’au moins 15 questions traitables, générer les traces depuis le fichier relu puis évaluer la couverture, les abstentions et les quatre métriques de contenu. La qualité française et la latence restent à vérifier sur ce jeu. Les sept reçus antérieurs à cette reprise sont identiques octet par octet à ceux du commit `2d8b474`. Les quatre services Docker sont sains. M4 reste sur la branche locale.
