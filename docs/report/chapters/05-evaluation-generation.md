# 5. Évaluation et génération fondée — état M4

## Correction P0 de la génération

Le premier receipt M4 a révélé un défaut réel : le fallback extractif cherchait `[C1]` dans le prompt complet. Le premier marqueur appartenait aux instructions, puis le texte capturé était la question. `app/generation.py` reçoit maintenant la question et les objets `Evidence` séparément ; le fallback choisit directement les passages structurés et ne lit plus le prompt.

Le validateur rejette un écho de question, une citation inconnue, un code absent des preuves, un mauvais mapping citation/code, une phrase non citée, une affirmation sans terme de support et une réponse multi-code incomplète. Un retrieval non vide ne suffit donc pas à empêcher l’abstention hors périmètre.

Le receipt défectueux [m4_grounded_draft.json](../../benchmarks/m4_grounded_draft.json) est conservé comme preuve d’échec. Les receipts corrigés sont [m4_grounded_corrected_extractive.json](../../benchmarks/m4_grounded_corrected_extractive.json) et [m4_grounded_corrected_transformer.json](../../benchmarks/m4_grounded_corrected_transformer.json).

## Questions préparatoires et relecture

`data/benchmark_candidates.json` contient maintenant 30 cas : 27 answerable couvrant destination, filtrage, expéditeur, capacité, compte et message, ainsi que 3 questions hors périmètre. Les décisions restent `PENDING_HUMAN_REVIEW`. La table française [M4-golden-review.md](../../review/M4-golden-review.md) présente la question, la réponse proposée, le passage exact fourni, l’URL Twilio et la décision attendue. Elle ne constitue pas une validation humaine.

## Génération locale

Le chemin extractif corrigé a produit 26 réponses et 4 abstentions sur Docker et 239 passages ; les trois hors périmètre abstiennent. Le modèle réel `google/flan-t5-small` a été exécuté localement avec `TextIteratorStreamer` : ses 30 sorties ont été refusées après rejet des sorties qui copiaient les métadonnées du contexte. Ces nombres décrivent l’exécution du modèle et du filtre, pas la fidélité humaine, la pertinence ou un score Ragas.

## Comparaison des recherches et latence

Le receipt corrigé [m4_retrieval_corrected.json](../../benchmarks/m4_retrieval_corrected.json) exécute dense et BM25 en parallèle, puis conserve les durées séparées. Sur les 27 cas answerable encore non relus : dense recall@5 / MRR@5 `0,778 / 0,685`, RRF `1,000 / 0,781`, reranked `0,981 / 0,981`.

La recherche parallèle a une médiane / p95 de `2,298 / 3,618 ms`. Le reranking coûte `833,585 / 1 005,785 ms` et le total recherche+reranking `838,859 / 1 012,602 ms`. Pour le générateur local, le premier jeton est `94,510 ms` médian sur 27 sorties, la génération `12 188,390 ms` et la réponse complète `13 070,726 ms`. Le repère de 800 ms pour la réponse complète n’est pas atteint. Les mesures précédentes qui excluaient la génération ne sont pas utilisées pour conclure sur ce repère.

## Ragas et limites

`scripts/ragas_eval.py` refuse les candidats non relus et vérifie désormais le hash de questions, l’identité exacte des questions, l’unicité des IDs, les traces fraîches, les codes attendus et le mapping citation/URL/passage. Après relecture, il passera explicitement `google/flan-t5-small` et `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` à Ragas via des wrappers Hugging Face locaux ; l’inférence externe est refusée. Aucun score Ragas, seuil de 0,85 ou statut M4 validé n’est publié.
