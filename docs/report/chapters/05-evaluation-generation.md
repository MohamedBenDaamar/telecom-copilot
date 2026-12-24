# 5. Évaluation et génération fondée — état M4

## Jeu de questions

Le paquet de relecture préparatoire est `data/benchmark_candidates.json`. Il contient 15 questions, dont des questions sans code explicite et trois questions multi-sources. Les champs `human_reviewed` valent `false` et aucune date de relecture n’est renseignée. Ce fichier est donc une liste de candidats, pas un jeu d’or : aucune validation humaine ni métrique de fidélité n’est revendiquée.

## Garde-fous de génération

`app/generation.py` transforme les passages récupérés en preuves numérotées `[C1]`, `[C2]`, etc. Le prompt borne le modèle à ces passages. Après génération, le contrôle vérifie que les citations existent dans le contexte, que les codes mentionnés sont présents dans les preuves et que chaque phrase non vide porte une citation. Une citation inconnue, une affirmation non citée ou l’absence de preuve provoque une abstention explicite.

Le chemin extractif a été exécuté avec Docker par `scripts/m4_grounded_eval.py` contre `sms_current`. Les 15 candidats ont produit une réponse citée et aucune abstention sur les 239 passages. C’est un test d’intégration des garde-fous et de la conservation des contextes, pas une mesure de qualité et pas une validation humaine. Le relevé est conservé dans [m4_grounded_draft.json](../../benchmarks/m4_grounded_draft.json).

## Comparaison des recherches

Le receipt [m4_retrieval_draft.json](../../benchmarks/m4_retrieval_draft.json) conserve les rangs complets et les durées par question pour dense, RRF et reranking. Sur les références encore candidates, les valeurs moyennes recall@5 / MRR@5 sont respectivement : dense `1,000 / 0,933`, RRF `1,000 / 0,933`, reranked `0,967 / 1,000`. Ces chiffres ne sont pas des scores du jeu d’or.

Le temps total médian est de `909,750 ms` et son p95 de `1 090,818 ms`. Le reranking représente `902,865 ms` en médiane, contre `1,943 ms` pour la recherche dense, `0,281 ms` pour BM25 et `0,025 ms` pour la fusion. Le repère de 800 ms pour la réponse complète n’est pas atteint dans cette exécution. Les prochaines expériences doivent comparer la taille de la liste de candidats, le cache des requêtes et le reranker sur le même jeu avec au moins trois répétitions.

## Ragas et limites

`scripts/ragas_eval.py` prépare `faithfulness`, `answer_relevancy`, `context_precision` et `context_recall`, mais refuse de démarrer avec les candidats non relus. Les versions et les modèles devront être figés après la relecture. Aucun seuil de 0,85, aucune moyenne Ragas et aucune validation M4 ne sont annoncés à ce stade.
