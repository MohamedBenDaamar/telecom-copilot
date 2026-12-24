# M4 · Plan d’évaluation et de génération fondée

## État

M4 est en cours d’implémentation indépendante. Les 15 candidats sont préparés, mais aucun triplet n’est déclaré relu, aucune mesure Ragas n’est déclarée et aucune réponse générée n’est présentée comme validée. Les critères M4-01 à M4-03 restent ouverts dans le registre principal.

La première tranche implémentée fournit `app/generation.py`, les scripts `m4_grounded_eval.py`, `m4_retrieval_compare.py` et `ragas_eval.py`, ainsi que les receipts brouillons `docs/benchmarks/m4_grounded_draft.json` et `docs/benchmarks/m4_retrieval_draft.json`. Ces receipts proviennent d’un run Docker sur 34 documents et 239 passages, mais leurs sources attendues restent celles des candidats non relus.

## 1. Jeu d’or de 15 questions

Créer `data/benchmark_golden.json` à partir de questions nouvelles, sans copier les réponses dans l’index. Le jeu doit contenir au moins 15 cas répartis entre les six catégories du corpus, avec au moins trois questions sans code explicite et au moins trois questions demandant deux incidents. Chaque cas doit séparer :

- `id`, question et catégorie de diagnostic ;
- les sources Twilio attendues, avec URL, code, section et passage exact ;
- une réponse de référence rédigée par un humain ;
- les vérifications conseillées et les limites connues ;
- `human_reviewed`, `reviewed_on` et l’identité du relecteur.

Procédure : sélectionner les candidats, lire les passages originaux, rédiger la réponse de référence, puis faire relire chaque cas avec une grille : exactitude du code, couverture des sources, absence d’affirmation non étayée, séparation des incidents et qualité de l’abstention. Tant que ces champs ne sont pas renseignés par un humain, le fichier ne doit pas être créé comme preuve et aucun score de fidélité ne doit être publié.

## 2. Évaluation Ragas

Après la relecture, figer les versions de Python, Ragas, modèle d’embedding, modèle de génération et paramètres de recherche. Pour chaque question, conserver la question, les passages récupérés, la réponse, les citations et la réponse de référence. Mesurer au minimum :

- fidélité (`faithfulness`) entre réponse et contextes cités ;
- pertinence de la réponse (`answer_relevancy`) ;
- rappel et précision du contexte (`context_recall`, `context_precision`) par rapport aux sources du jeu d’or.

Publier les résultats par question, la moyenne, les échecs, le nombre d’essais, le cache et le périmètre d’évaluation. Les appels payants sont interdits dans les tests CI ; utiliser un modèle local ou un mode explicitement isolé pour l’évaluation. Aucun seuil, notamment 0,85 de fidélité, ne doit être annoncé avant l’exécution.

## 3. Génération fondée et prévention des hallucinations

Le générateur reçoit uniquement les passages sélectionnés et leurs identifiants. Le prompt impose une réponse en français, une citation par affirmation vérifiable, la distinction entre les codes demandés et une phrase d’abstention lorsque les preuves manquent. Les citations doivent pointer vers des passages réellement fournis au modèle ; les identifiants inconnus sont rejetés.

Ajouter un contrôle après génération : extraire les affirmations et les citations, vérifier que chaque citation appartient au contexte, vérifier que les codes cités figurent dans les sources, et refuser ou dégrader la réponse si une affirmation n’est pas couverte. Tester explicitement un cas sans preuve, un cas avec deux codes et un cas où le reranker a perdu une source attendue, notamment Q03 et Q06 de M3.

## 4. Latence et expérimentation

Chronométrer séparément : encodage, dense, BM25, fusion, réordonnancement, premier jeton, fin de génération et enregistrement. Comparer dense seul, hybride sans réordonnement et hybride avec réordonnement. Optimisations à tester sans modifier les preuves M3 : conserver le BM25 en mémoire, mutualiser l’encodage, limiter les candidats selon une expérience contrôlée, précharger les modèles, exécuter les appels indépendants en parallèle et mettre en cache les requêtes répétées.

Chaque optimisation doit avoir un avant/après sur le même jeu, le même matériel, trois répétitions minimum et les échecs conservés. Le repère de 800 ms doit préciser s’il concerne le premier jeton ou la réponse complète ; il ne sera pas déclaré atteint sans mesure.

## 5. Livrables et sortie

1. `data/benchmark_golden.json` relu et contrôlé par `check_scope.py` ;
2. tests de schéma, de citations, d’abstention et de réponses multi-sources ;
3. relevé Ragas par question et comparaison des trois modes de recherche ;
4. traces de latence et exemples de réponses fondées, sans preuve et corrigées ;
5. mise à jour du chapitre 5 du rapport et du registre de recette.

M4 ne pourra être marqué `VALIDÉ` qu’après conservation de ces preuves. La préparation de ce plan ne constitue pas une validation humaine ni une mesure de qualité.
