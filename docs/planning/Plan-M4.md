# M4 · Plan d’évaluation et de génération fondée

## État

M4 est en cours d’implémentation indépendante. Les 30 candidats sont préparés, mais aucun triplet n’est déclaré relu, aucune mesure Ragas n’est déclarée et aucune réponse générée n’est présentée comme validée. Les critères M4-01 à M4-03 restent ouverts dans le registre principal.

La tranche corrigée fournit `app/generation.py`, les scripts `m4_grounded_eval.py`, `m4_retrieval_compare.py`, `build_review_table.py` et `ragas_eval.py`. Les receipts brouillons `docs/benchmarks/m4_grounded_draft.json` et `docs/benchmarks/m4_retrieval_draft.json` sont conservés comme échecs ; les receipts corrigés portent le suffixe `_corrected`. Les runs Docker utilisent 34 documents et 239 passages, mais leurs sources attendues restent celles des candidats non relus.

La reprise aveugle utilise RRF par défaut et sépare la génération des étiquettes attendues. Le paquet de relecture reprend les références françaises et le texte du corpus. Les résultats actuels, les échecs historiques et le protocole de génération depuis le futur jeu relu figurent dans le [chapitre 5](../report/chapters/05-evaluation-generation.md).

## 1. Jeu d’or de 15 questions

Créer `data/benchmark_golden.json` à partir des 30 candidats, sans copier les réponses dans l’index. Le paquet préparatoire contient 27 cas answerable répartis entre les six catégories, trois cas hors périmètre, des questions symptomatiques et explicites, et trois cas multi-sources. Au moins 15 cas answerable doivent être acceptés par la relecture humaine. Chaque cas doit séparer :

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

## Protocole A–D prévu avant exécution

1. Examiner les douze refus de la référence RRF et modifier la proposition de réponse en conservant tous les contrôles finaux. Les 30 candidats restent en attente de relecture.
2. Figer pour chaque question les cinq preuves ordonnées et les durées de recherche dense, hybride RRF et hybride réordonnée. Exécuter Qwen3-4B localement avec ces trois configurations.
3. Relier D au reçu B par empreinte. L’appel OpenAI de comparaison et le juge OpenAI de Ragas nécessitent chacun une activation explicite. Cette campagne utilise uniquement des doubles de test pour les appels hébergés.
4. Comparer après inférence couverture, abstentions et latences. Réserver les quatre mesures Ragas du projet au jeu relu. Vérifier les tests, renseigner la fiche d’évaluation, le chapitre 5, la matrice et STATUS, puis enregistrer les changements dans Git local.

### Reproduction de la campagne

Avec le cache local des poids, le serveur Qdrant de Compose et un nouveau chemin de sortie par essai, exécuter les trois recherches séparément. Les fichiers du cache peuvent inclure les téléchargements initiaux des poids. Qwen utilise MLX, le réordonnanceur utilise PyTorch sur CPU.

```sh
uv run --isolated --python 3.12 --with-requirements requirements.m4-native.txt --with torch python scripts/m4_grounded_eval.py --native --dense-only --output data/cache/run-A.json
uv run --isolated --python 3.12 --with-requirements requirements.m4-native.txt --with torch python scripts/m4_grounded_eval.py --native --output data/cache/run-B.json
uv run --isolated --python 3.12 --with-requirements requirements.m4-native.txt --with torch python scripts/m4_grounded_eval.py --native --rerank --output data/cache/run-C.json
python scripts/m4_hosted_compare.py --from-b data/cache/run-B.json --check-only
python scripts/m4_evaluation_sheet.py --a data/cache/run-A.json --b data/cache/run-B.json --c data/cache/run-C.json --output data/cache/fiche.md
```

Le contrôle de D fonctionne hors ligne. Après autorisation de dépense, son exécution réelle prend les options `--from-b`, `--dataset`, `--model`, `--allow-openai` et un nouveau chemin `--output`. Son environnement est celui du générateur natif avec le SDK `openai==2.54.0`. La clé est fournie par la variable d’environnement `OPENAI_API_KEY`. Le modèle choisi doit accepter les instructions et les sorties textuelles en streaming via Responses. La requête porte uniquement sur la question et le contexte public sélectionné. Toute comparaison de D référence le reçu B par son SHA-256.

Après relecture effective d’au moins quinze cas traitables, passer le même `--dataset data/benchmark_golden.json` aux générateurs. Avec `requirements.m4.txt`, la commande `scripts/ragas_eval.py --golden ... --traces ... --output ...` utilise le juge local. Pour une évaluation indépendante autorisée, ajouter ensemble `--openai-judge-model` et `--allow-openai`, avec un modèle compatible Chat Completions. Ce juge reçoit la question, les passages, la prédiction et, selon la métrique, la référence relue. Les embeddings E5 restent locaux. La fiche accepte les reçus associés via `--ragas-a`, `--ragas-b`, `--ragas-c`, `--ragas-s` et `--ragas-d` avec le même fichier relu. La CI bloque les clients hébergés réels.

La règle finale autorise au plus une nouvelle proposition sur les mêmes preuves après une sortie inutilisable. Une abstention explicite du modèle, une affirmation non étayée ou une vérification manquante terminent la requête. Après le premier essai de reformulation, le contrôle ciblé porte sur SMS-03 (sortie initiale en anglais) et SMS-17 (consigne déduite d’une description). Sur les cinq passages figés de B, alterner une et deux tentatives autorisées pendant trois paires par question. Les deux variantes emploient le même modèle et le même validateur. Mesurer du début de la proposition à la décision finale. Cet essai isole le coût de la seconde tentative sur ces deux cas.

La comparaison hébergée horodate le premier événement de texte non vide et attend un événement terminal pour accepter la proposition. Un flux interrompu rend l’essai inexploitable. [Documentation du streaming Responses](https://developers.openai.com/api/docs/guides/streaming-responses)

## Itération corrective avant évaluation hébergée

1. Archiver les candidats précédents pour relire leurs reçus. Auditer chaque question, son périmètre et sa réponse proposée uniquement sur les sections Twilio du corpus. Rattacher les propositions corrigées aux extraits exacts et garder la décision humaine en attente.
2. Conserver A, B et C puis ajouter S, une variante de B qui privilégie la section adaptée à la demande. Fixer la règle avant les mesures. Refuser les explications de segmentation déduites d’un simple essai de SMS court.
3. Rejouer les quatre modes locaux à l’aveugle sur les mêmes 30 entrées. Comparer S à B sur les rangs, les preuves, les décisions et les durées. D reste un rejeu hors ligne pour le contrôle des entrées.
4. Séparer les populations Ragas. Évaluer le contexte sur toutes les questions traitables, y compris les abstentions, et la réponse sur les seules questions traitables ayant reçu une réponse. Distinguer valeurs manquantes et cas hors population.
5. Vérifier les régressions, les empreintes, le rejeu Docker et les fiches. Consigner les écarts, les limites et les blocages du jalon avant le commit local.

S conserve les vingt candidats de B et leurs scores. Pour un code explicite, la priorité va au premier extrait RRF de la section demandée pour chaque code. Une demande mixte réserve successivement une place à la solution et à la description. Les autres correspondances de section précèdent les extraits restants du code. Sans code, la place de chaque code reste celle de B et les passages de ce code sont ordonnés par section. Le contrôle de recherche mesure la présence du couple code et section et celle de l’extrait exact dans les cinq premiers passages. Trois répétitions sur le même matériel serviront au contrôle du coût du classement.

La commande native avec `--section-aware` produit S. Ajouter `--s data/cache/run-S.json` à la commande de génération de la fiche. Les reçus A, B, C et S portent la même empreinte du fichier candidat corrigé. Pour les reçus antérieurs à cette itération, utiliser `docs/review/M4-candidates-1be2886.json`.

La campagne exploratoire utilise le préfixe `m4_audit_`. La campagne corrigée utilise `m4_sections_`. Après examen des refus, la campagne de confirmation utilise `m4_confirm_` avec la distinction entre un test de réception simple et un diagnostic explicitement prévu par le passage. Le script `scripts/m4_section_compare.py --output data/cache/ecarts.json` recalcule les rangs des extraits, les écarts par question et les trois répétitions de la sélection à partir des candidats RRF archivés. Chaque répétition chronomètre le choix des cinq premiers sans reclassement puis avec le classement par section. Les temps de recherche et de génération restent dans les reçus complets.
