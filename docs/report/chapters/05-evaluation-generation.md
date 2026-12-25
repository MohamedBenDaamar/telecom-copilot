# 5. Évaluation et génération fondée

## Intégrité du protocole

Le premier extracteur a renvoyé la question dans chacune des quinze réponses. Un second défaut touchait le banc d’essai suivant. La valeur attendue `answerable` commandait directement l’abstention. Les trois abstentions hors périmètre enregistrées par ce banc ne mesurent donc pas la capacité du système à détecter une question sans réponse. Les sorties originales et les essais intermédiaires restent consultables. [Premières réponses](../../benchmarks/m4_grounded_draft.json) · [Essai extractif avec fuite](../../benchmarks/m4_grounded_corrected_extractive.json) · [Essai FLAN avec fuite](../../benchmarks/m4_grounded_corrected_transformer.json)

Le nouveau parcours reçoit uniquement la question et les passages retrouvés. L’identifiant sert à rattacher le résultat à la question. La décision d’abstention vérifie les codes demandés ou recherche un symptôme de messagerie corroboré dans le texte anglais. Ce filtre de vocabulaire peut manquer une formulation inhabituelle. Les références et les catégories attendues interviennent dans le dépouillement après génération.

## Essai aveugle sur le corpus Docker

La collection existante `sms_current` contient 239 passages. Le protocole utilise cinq résultats RRF par question. La première exécution utilise le fichier candidat complet. La seconde utilise uniquement les identifiants et les questions, avec une question supplémentaire sur la météo par SMS. Sur les 30 entrées communes, les textes, les motifs d’abstention, les contextes et les citations concordent exactement. Les quatre contrôles hors périmètre ont tous récupéré cinq passages et entraîné une abstention. [Essai sur le fichier candidat](../../benchmarks/m4_extractive_verified.json) · [Contrôle sans étiquettes](../../benchmarks/m4_questions_only_verified.json)

Le repli extractif a fourni 23 réponses sur 27 questions proposées comme traitables. SMS-11 est rejetée pour un code absent des résultats, SMS-13 faute de vérification initiale pour chaque code, SMS-14 pour une comparaison incomplète et SMS-26 faute de phrase exploitable pour le code demandé. L’extracteur vérifie les offsets dans la section source, étend les bords de la fenêtre jusqu’à une phrase complète et conserve les points internes de « E.164 ». Il cite la phrase anglaise d’origine. La présence d’une citation exacte ne garantit pas que l’extrait réponde à toute la question. Dans la passe précédente, SMS-14 décrivait la ligne fixe et omettait la destination inconnue. Le contrôle final exige désormais deux sources distinctes pour cette comparaison et conserve le motif d’abstention.

Un contrôle supplémentaire a présenté huit formulations sans étiquettes. Les quatre questions sur une facture, un quai de gare, un mot de passe Wi-Fi et la population d’une commune ont déclenché une abstention malgré cinq passages retrouvés chacune. Trois des quatre formulations de diagnostic ont reçu un extrait. Le filtre a manqué « Que veut dire 30007 pour un SMS non distribué ? ». Ce résultat initial est conservé pour distinguer la détection au premier essai du réglage effectué ensuite. Après prise en compte de cette formulation, le même lot contient quatre réponses et quatre abstentions. La reconstruction Docker sans cache a reproduit en outre les 31 décisions, passages et citations du contrôle précédent. [Contrôle supplémentaire](../../benchmarks/m4_extra_blind_docker.json) · [Rejeu après correction](../../benchmarks/m4_extra_docker_retest.json)

## Recherche et délai de réponse

Sur les 27 cas candidats, la comparaison antérieure donne les mesures suivantes. La décision d’abstention n’intervient pas dans ce calcul de recherche. [Classements par question](../../benchmarks/m4_retrieval_corrected.json)

| Recherche | Rappel@5 | MRR@5 |
| --- | ---: | ---: |
| Dense | 0,778 | 0,685 |
| Hybride RRF | 1,000 | 0,781 |
| Hybride avec réordonnancement | 0,981 | 0,981 |

Le réordonnancement coûtait 833,585 ms en médiane dans cette comparaison. Le nouvel essai laisse RRF seul par défaut. Dans le parcours extractif Docker, l’encodage prend 6,997 ms en médiane, la recherche dense et BM25 en parallèle 4,388 ms et la réponse complète 11,934 ms (p95 au rang le plus proche, 17,670 ms). Ces mesures excluent le chargement initial des modèles et le transport vers un navigateur. Le repli extractif ne produit pas de premier jeton de modèle.

## Essais génératifs sur Apple Silicon

Le Mac M4 dispose de 16 Gio de mémoire unifiée et exécute macOS 15.7.3. Les essais natifs emploient MLX 0.33.0 et mlx-lm 0.32.2. Le chargement des poids précède le chronométrage. Qwen2.5-3B-Instruct quantifié sur quatre bits a produit du français en local. Dans le premier essai de texte libre, une réponse sur 30 a passé le contrôle. Pour SMS-04, le modèle a transformé une possibilité en certitude. Les essais de sélection puis de traduction d’une seule phrase source ont aussi révélé des contresens sur le vocabulaire télécom. Le passage libre de l’anglais au français reste une transformation à vérifier. [Texte libre](../../benchmarks/m4_blind_native.json) · [Sélection des preuves](../../benchmarks/m4_native_evidence_selection.json) · [Traductions contrôlées](../../benchmarks/m4_checked_native.json)

Le parcours par code demande au modèle des phrases françaises et leur identifiant source. Le moteur lie la phrase à cet identifiant, vérifie sa langue avant d’ajouter le libellé du code et teste l’appui de chaque affirmation. Sur les 31 entrées sans étiquettes, Qwen2.5-3B a passé ces contrôles pour deux questions traitables sur 27. SMS-05 contient le contrôle du format E.164. SMS-17 décrit un refus en période de congestion, avec une formulation française maladroite. Ces résultats ont motivé une comparaison locale avec un second modèle. [Sorties et refus du modèle 3B](../../benchmarks/m4_french_qwen3b.json)

Les essais avec sortie structurée ont révélé deux problèmes distincts. Les modèles renvoient parfois directement une liste JSON au lieu de l’envelopper dans un objet. Les deux formes sont acceptées lorsque chaque identifiant correspond exactement à un passage fourni. Un premier reçu Qwen3 compte 27 rejets de génération et quatre abstentions de pertinence. Le reçu suivant compte 21 réponses retenues sur 27 cas traitables, mais SMS-11 attribue à tort le blocage à un acteur précis. Le contrôle renforcé tient compte de la section « Possible causes » et refuse les imputations catégoriques non étayées. Le contrôle de langue intervient avant tout ajout du code ou de la citation. Dans la passe de qualification, SMS-11 déclenche une abstention. SMS-13 conserve les deux codes mais remplace une vérification initiale par une escalade en cas de persistance. Le contrôle final vérifie aussi que la comparaison répond à chaque partie de la question. [Passe de qualification](../../benchmarks/m4_qualified_qwen4b.json) [Échec de format du 4B](../../benchmarks/m4_paired_qwen4b.json) · [Essai avant contrôle des causes](../../benchmarks/m4_french_qwen4b.json)

### Résultat retenu pour la relecture technique

Sur les 27 cas candidats traitables, le parcours natif Qwen3-4B a produit **15 réponses citées et 12 abstentions**. Sept refus concernent une affirmation insuffisamment étayée, quatre une génération inexploitable ou une abstention du générateur, et un l’absence de contrôle initial pour chaque code. Les trois demandes hors périmètre et le témoin météo par SMS ont déclenché quatre abstentions de pertinence après récupération de cinq passages. Les 31 décisions proviennent d’une exécution avec identifiants et questions uniquement. [Reçu natif final](../../benchmarks/m4_blind_verified.json)

SMS-05 précise le format E.164 avec la source 30005. SMS-14 cite 30005 et 30006 pour distinguer une destination inconnue d’une ligne fixe. Pour SMS-13, le seul passage 30003 demande de contacter le support si l’incident persiste. Il manque la vérification initiale demandée. Le contrôle final refuse la comparaison. SMS-15 reste traitable dans la table de référence et le modèle s’abstient. Des formulations grammaticalement défectueuses subsistent, notamment sur SMS-04. Ces exemples expliquent la différence entre obtenir une réponse citée et établir sa qualité.

| Étape native, 27 requêtes ayant lancé le modèle | Médiane (ms) | p95 (ms) |
| --- | ---: | ---: |
| Encodage de la question | 5,698 | 13,874 |
| Recherches dense et BM25 en parallèle | 8,204 | 12,194 |
| Fusion RRF | 0,062 | 0,123 |
| Réordonnancement | 0 | 0 |
| Premier jeton brut du modèle | 2 176,441 | 2 937,306 |
| Génération | 7 124,322 | 10 791,423 |
| Validation des affirmations | 1 772,425 | 3 084,630 |
| Réponse complète | 8 766,365 | 12 762,248 |

Le premier jeton est mesuré à partir de l’appel de génération et peut être un délimiteur JSON. La réponse destinée au technicien attend les contrôles. Le repère de 800 ms est dépassé dès le premier jeton médian. Les quantiles portent sur une passe avec les poids chargés. Le temps de réponse complète est mesuré directement et inclut la génération et la validation. Ce relevé ne permet pas de conclure sur la variabilité entre exécutions.

## Références proposées et évaluation

Le jeu candidat comprend 27 questions traitables dans six catégories et trois questions hors périmètre. Le tableau de relecture présente les propositions françaises saisies indépendamment des prédictions. Chaque source renvoie au texte complet de ses sections. SMS-15 présente les deux fiches 30005 et 30007. Les 30 décisions sont en attente. [Table de relecture](../../review/M4-golden-review.md)

Le lecteur Ragas vérifie l’empreinte du jeu relu, les identifiants, les questions, les codes, les marqueurs et les passages cités. Il sépare les réponses traitables effectivement produites, les abstentions sur questions traitables, les abstentions correctes hors périmètre et les réponses indues. Seules les premières alimentent les métriques de contenu. Le compte des cas exclus accompagne ces métriques. Le seuil de fidélité de 0,85 reste un objectif en attente de références relues.

Le test synthétique utilise les véritables schémas de Ragas 0.2.15 pour décomposer une réponse et juger ses affirmations. En décodage glouton, le serveur Qwen sur la boucle locale a renvoyé un objet JSON analysable pour chaque étape. Il a attribué le verdict 1 au colis situé à Paris et le verdict 0 au colis situé à Londres. Le premier essai avec la température par défaut de Ragas a atteint la limite de génération. Cette vérification porte sur le format et sur cet exemple simple. Un deuxième contrôle a exercé toute la chaîne sur une question synthétique française avec un contexte anglais. Les quatre métriques ont chacune retourné une valeur finie, embeddings compris. Les métriques sur les questions télécoms attendent le jeu relu. [Contrôle des quatre métriques](../../benchmarks/m4_ragas_pipeline_smoke.json) [Sorties structurées du contrôle](../../benchmarks/m4_ragas_smoke.json)

## Reproduire les contrôles sur le Mac

Pour rejouer les 31 requêtes de contrôle, extraire leurs deux champs publics depuis le reçu. La commande Docker écrit dans un dossier temporaire du conteneur. Monter un dossier de résultats si le reçu doit être conservé.

```sh
jq '[.traces[] | {id, question}]' docs/benchmarks/m4_questions_only_verified.json > /tmp/m4-questions.json
docker compose run --rm --build --no-deps -v /tmp/m4-questions.json:/srv/questions.json:ro ingest python scripts/m4_grounded_eval.py --dataset /srv/questions.json --output /tmp/blind.json
```

Le moteur de génération natif utilise MLX sur Apple Silicon. Les deux modèles candidats sont disponibles au format MLX sur quatre bits. [Qwen2.5-3B-Instruct](https://huggingface.co/mlx-community/Qwen2.5-3B-Instruct-4bit) · [Qwen3-4B-Instruct-2507](https://huggingface.co/mlx-community/Qwen3-4B-Instruct-2507-4bit). Le modèle d’embeddings reste `Xenova/multilingual-e5-small` en ONNX sur CPU. Le téléchargement initial des poids nécessite le réseau. Les requêtes d’inférence sont traitées sur la machine.

Avec Docker Compose actif, placer dans `data/cache` une copie de `twilio.json` et du dossier de l’encodeur provenant du volume `source_cache`. Le récupérateur natif interroge le port Qdrant local. Les commandes suivantes utilisent des fichiers de sortie neufs. L’option `--dataset` accepte aussi un JSON contenant uniquement `id` et `question`.

```sh
uv run --isolated --python 3.12 --with-requirements requirements.m4-native.txt python scripts/m4_grounded_eval.py --native --dataset data/benchmark_candidates.json --output data/cache/candidates-native.json
```

Pour le contrôle synthétique Ragas, lancer le serveur local dans un terminal et le contrôle dans un second terminal.

```sh
uv run --isolated --python 3.12 --with mlx-lm==0.32.2 mlx_lm.server --model mlx-community/Qwen2.5-3B-Instruct-4bit --host 127.0.0.1 --port 8767
uv run --isolated --python 3.12 --with-requirements requirements.m4.txt python scripts/ragas_eval.py --smoke --output data/cache/ragas-smoke.json
```

Après une relecture humaine effective, utiliser la même version du fichier pour produire les prédictions et calculer les métriques. Le contrôle d’empreinte rejette une trace calculée sur une autre version des références.

```sh
uv run --isolated --python 3.12 --with-requirements requirements.m4-native.txt python scripts/m4_grounded_eval.py --native --dataset data/benchmark_golden.json --output data/cache/golden-native.json
uv run --isolated --python 3.12 --with-requirements requirements.m4.txt python scripts/ragas_eval.py --golden data/benchmark_golden.json --traces data/cache/golden-native.json --output data/cache/golden-ragas.json
```
