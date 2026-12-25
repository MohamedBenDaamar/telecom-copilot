# 5. Évaluation et génération fondée

La [relecture individuelle](../../review/M4-relecture-individuelle.md) du 25 décembre 2026 est terminée. Elle donne 27 références SMS sur les six catégories. Les trois attentes générales sont séparées des mesures métier. Les décisions ont été conservées sans réécriture. Certaines références dépassent les preuves ou omettent des actions. Les mentions de relecture en attente ci-dessous décrivent les essais antérieurs.

Le [protocole Ragas V2](../../testing/Ragas-V2.md) prévoit un juge local Qwen2.5-3B distinct du générateur Qwen3-4B. Sur les 27 questions relues, le moteur a répondu à 13 demandes (48,1 %), s’est abstenu 13 fois et a demandé une précision sans recherche pour SMS-14. Neuf abstentions résultent d’une citation manquante. La clarification compte comme un échec de couverture. Les 26 recherches sont admissibles pour la précision et le rappel du contexte. Les 13 réponses sont admissibles pour la fidélité et la pertinence. Le juge obtient 0,335 en précision du contexte, 0,879 en rappel, 0,519 en fidélité et 0,188 en pertinence. La [fiche de résultats](../../../fiche_evaluation_ia.md) distingue la couverture de la qualité des réponses. La cible de fidélité de 0,85 reste hors d’atteinte sur cette campagne.

Le [second examen des 27 tours](../../testing/Dialogue-audit.md) utilise un agent distinct, sans les références ni les notes du juge local. Sur treize réponses, huit couvrent la demande, quatre sont partielles et une manque l’action demandée. Le lecteur juge les preuves suffisantes pour huit des neuf refus liés aux citations. La nouvelle génération associe chaque affirmation ciblée à une source vérifiée et conserve les contrôles factuels. Un rejeu structurel ramène le contexte de 124 à 82 passages sur le lot, sans nouvelle perte d’extrait intégral. La [campagne révisée](../../testing/Dialogue-audit.md) conserve en réalité 78 passages et 28 extraits intacts sur 51. Elle produit 17 réponses et dix abstentions. La précision du contexte atteint 0,322, le rappel 0,909, la fidélité 0,353 et la pertinence 0,338. Sur les douze questions communes, la pertinence reste proche de 0,20. Le correctif ultérieur qui rétablit les solutions dans cinq sélections est vérifié hors ligne uniquement.

## Analyse complémentaire après déploiement

La [revue technique des 120 essais historiques](../../testing/M4-evaluation.md) distingue les réponses complètes des réponses partielles et des affirmations à corriger. Sur les 27 demandes traitables, A obtient 5 réponses jugées complètes, B et C en obtiennent chacun 8 et S en obtient 11. Cette appréciation assistée par modèle porte sur la campagne de développement antérieure aux corrections de la conversation. Elle ne constitue ni une décision humaine ni un score Ragas.

Le rejeu sur CPU du sélecteur de production retrouve tous les codes attendus pour les 27 questions. Les cinq premiers passages contiennent 46 des 51 extraits de référence. Après réduction du contexte, il reste 36 extraits intacts. Une phrase courte peut rester suffisante. En revanche, pour SMS-09, le modèle reçoit une consigne sur Lookup à la place du contrôle demandé dans les journaux. Ce cas justifie de mesurer séparément la récupération et la préparation du contexte.

La [confirmation des quatre suggestions](../../testing/M6-starters.md) comporte 12 envois et 33 citations vérifiées. La suggestion sur 30007 reçoit une explication exacte du filtrage, mais le contrôle de conformité proposé ne répond que partiellement à la demande de confirmation pour un SMS précis. Le délai médian de 16,91 s dépasse le repère de 800 ms. La [recette M8](../../testing/M8.md) reproduit la comparaison entre 30003 et 30007 en 15,80 s avec quatre citations.


## Résultats de confirmation après audit des références

Sur les cinq premiers résultats, le classement par section S retrouve onze extraits supplémentaires sur les 51 extraits proposés par rapport à la fusion RRF seule B. Les deux modes retiennent chacun 18 réponses sur les 27 questions traitables. Quatre réponses gagnées avec S compensent quatre autres refus. Le délai médian de réponse complète de S dépasse celui de B de 669 ms sur cette exécution. Le choix par défaut reste B. Les quatre modes ont déclenché une abstention sur les trois demandes hors périmètre. Aucune des trente décisions humaines n’est acquise. [Fiche par question](../../testing/M4.md) · [Table de relecture](../../review/M4-golden-review.md)

La [relecture technique des 30 cas](../../review/M4-relecture-technique.md) a retrouvé les 51 occurrences de passages dans les sections attendues de l’instantané Twilio du 24 décembre. Elles correspondent à 43 extraits distincts issus de 16 fiches. Le tableau mesure donc la présence des preuves demandées pour chaque question, y compris lorsqu’un même passage sert à plusieurs questions. Six ajustements sont proposés avant la relecture humaine. Par exemple, la fiche 30005 recommande de tester un message d’un segment sans attribuer l’échec à la segmentation. Les questions et les résultats présentés ici conservent leur version initiale de la campagne de confirmation.

| Configuration Qwen3-4B | Rappel des codes à 5 | MRR à 5 | Sections retrouvées | Extraits exacts retrouvés | Questions avec tous les extraits | Réponses retenues | Médiane complète |
|---|---:|---:|---:|---:|---:|---:|---:|
| [A · dense](../../benchmarks/m4_confirm_A.json) | 0,926 | 0,787 | 27/44 | 23/51 | 12/27 | 16/27 | 7 609,8 ms |
| [B · RRF](../../benchmarks/m4_confirm_B.json) | 1,000 | 0,927 | 33/44 | 27/51 | 13/27 | 18/27 | 8 109,7 ms |
| [C · RRF avec BAAI](../../benchmarks/m4_confirm_C.json) | 0,981 | 0,981 | 37/44 | 36/51 | 18/27 | 15/27 | 8 751,4 ms |
| [S · RRF par section](../../benchmarks/m4_confirm_S.json) | 1,000 | 0,981 | 39/44 | 38/51 | 18/27 | 18/27 | 8 779,0 ms |

Le rappel est la moyenne, sur les 27 questions traitables, de la fraction des codes attendus présents dans les cinq premiers passages. Le MRR est la moyenne de l’inverse du premier rang pertinent, avec zéro pour une absence. Les 44 sections correspondent aux couples code et section dédoublonnés par question. Les 51 extraits sont comptés individuellement. Les trois répétitions de sélection sur chacun des trente classements figés donnent une médiane de 0,166 µs pour la simple prise des cinq premiers et de 21,584 µs pour le classement S. Cet écart de sélection est trop faible pour expliquer à lui seul les écarts de durée complète. Le repère de 800 ms reste hors d’atteinte sur ces mesures.

### Changements de décision

Les trois premières lignes comparent les prédictions de confirmation à celles de la version `1be2886`. Huit questions ont changé de formulation et le contrôle de support a évolué. La dernière ligne compare S au nouveau B sur les mêmes entrées. Le fichier détaillé conserve les écarts par question de texte, de citation, de preuve, de motif et de durée, avec les rangs des extraits et les changements par rapport aux essais intermédiaires. [Écarts par question](../../benchmarks/m4_confirm_differences.json)

| Comparaison | Abstention devenue réponse | Réponse devenue abstention |
|---|---|---|
| A avant et après correction | SMS-23, SMS-25, SMS-27 | SMS-06 |
| B avant et après correction | SMS-17, SMS-18, SMS-23, SMS-25 | SMS-22 |
| C avant et après correction | SMS-17, SMS-25 | SMS-03, SMS-19 |
| De B à S après correction | SMS-01, SMS-10, SMS-21, SMS-22 | SMS-07, SMS-17, SMS-18, SMS-24 |

Pour SMS-06, seul C a donné une réponse. Elle reprend le test de réception d’un message limité à un segment et la possibilité d’essayer un autre numéro Twilio. La formulation reste maladroite, mais la cause de segmentation avancée lors de la première campagne a disparu. A, B et S s’abstiennent. Entre l’essai par section et la confirmation, le contrôle plus précis du type d’expéditeur et du contenu récupère SMS-02 pour A, B et S. Sur C, le motif du refus de SMS-13 devient l’absence de première vérification. Les preuves de chaque mode coïncident sur ses 30 questions entre ces deux exécutions. Les limites de français et l’omission du caractère obsolète de 30010 dans S restent à examiner lors de la relecture.

## Campagne initiale avant audit des références

Sur les 27 questions candidates proposées comme traitables, Qwen3-4B obtient 14 réponses retenues en recherche dense, 15 en hybride RRF et 15 avec réordonnancement. Les trois demandes hors périmètre ont entraîné une abstention dans chaque mode. La latence complète médiane sur les 30 questions atteint respectivement 7,85 s, 8,47 s et 9,09 s. Aucun mode n’atteint le repère de 800 ms. En mode B, l’encodage et la recherche prennent chacun moins de 10 ms en médiane, contre 6,81 s pour la génération et 1,66 s pour la validation. La fiche précise les populations, les p95 et les décisions individuelles. [Fiche initiale](../../testing/M4-1be2886.md) · [Reçu dense](../../benchmarks/m4_campaign_final_A.json)

Les quatre métriques Ragas du projet attendent la relecture des références. Le générateur hébergé D et le juge indépendant ont été testés avec des réponses de transport simulées. Seule la vérification hors ligne des preuves figées de D a été effectuée sur les 30 questions. Les observations ci-dessous retracent les essais qui ont conduit à la politique finale.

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

Le lecteur Ragas vérifie l’empreinte du jeu relu, les identifiants, les questions, les codes, les marqueurs et les passages cités. Il sépare les réponses traitables effectivement produites, les abstentions sur questions traitables, les abstentions correctes hors périmètre et les réponses indues. La fidélité et la pertinence de la réponse portent sur les questions traitables ayant reçu une réponse. La précision et le rappel du contexte portent sur toutes les questions traitables, y compris celles ayant déclenché une abstention. Le juge de contexte reçoit la question, la référence et les passages récupérés. La réponse et le texte d’abstention sont exclus de ce lot. Chaque moyenne est accompagnée du nombre de scores finis et du nombre de cas admissibles. Les échecs de mesure sont consignés par identifiant. Le seuil de fidélité de 0,85 reste un objectif en attente de références relues.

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

## Comparaison de la génération sur les mêmes candidats

La campagne utilise les 30 questions en attente de relecture. Qwen3-4B-Instruct-2507 produit les propositions sur le Mac M4. A interroge l’index dense seul. B fusionne les rangs d’E5 et de BM25. C réordonne les vingt premiers résultats de cette fusion avec BAAI puis transmet cinq passages. Pour D, le programme vérifie les empreintes du reçu B et de ses preuves ordonnées avant de transmettre la question et les passages au générateur hébergé. Le validateur de citations et de support reste local dans les quatre configurations.

Le premier essai de reformulation a repris exactement les passages du [témoin historique](../../benchmarks/m4_blind_verified.json) pour les 30 questions communes. Sept des douze refus sur questions traitables concernaient une affirmation insuffisamment étayée, quatre une proposition inutilisable et un la première vérification manquante dans une comparaison. Le [premier essai RRF](../../benchmarks/m4_campaign_B.json) a retenu 19 réponses sur 27. SMS-03 et SMS-12 citent respectivement le test de réception et les exemples de Message SID demandés. Pour SMS-17, le modèle a transformé une description de congestion en consigne de surveillance. Pour SMS-18, il a énuméré des causes possibles à la place de la vérification demandée. Ces deux cas ont motivé un contrôle supplémentaire de l’action décrite dans la réponse et dans son passage cité. L’examen technique de ces sorties laisse les décisions du dossier de relecture à la personne chargée de valider les références.

### Origine des douze abstentions du témoin RRF

| Questions | Observation sur la proposition initiale |
|---|---|
| SMS-01, SMS-06 | Le modèle a ajouté des causes à un diagnostic ou tiré une conclusion sur la longueur du message au-delà du passage cité. |
| SMS-10, SMS-11 | La formulation attribuait le filtrage à un acteur alors que plusieurs origines restaient possibles. |
| SMS-17, SMS-21, SMS-23 | Le contrôle de support a rejeté respectivement une consigne sur le trafic, des vérifications d’enregistrement réunies sous une citation et des causes de dépassement de capacité. |
| SMS-03 | Le modèle a copié des instructions en anglais. |
| SMS-12, SMS-18 | La limite de génération a interrompu la réponse structurée. |
| SMS-15 | Le modèle a produit un identifiant de passage abrégé qui ne correspondait à aucune citation admissible. |
| SMS-13 | Pour l’un des deux codes, le texte proposait une escalade en cas de persistance alors que la question demandait une première vérification. |

Le contrôle d’action complète le contrôle sémantique existant. Il cherche, pour les demandes de vérification détectées, une action dans la réponse et dans un passage cité du code concerné. La présence d’un verbe à elle seule ne démontre pas que le geste est approprié. La pertinence de la réponse et la qualité du français restent à évaluer sur les références relues.

Le [deuxième essai RRF](../../benchmarks/m4_campaign_checked_B.json) a refusé SMS-17 et SMS-18. Sur SMS-01, la seconde proposition a introduit un problème de réseau de l’opérateur. C1 indique de vérifier la compatibilité du forfait avec les numéros courts et d’examiner le risque de filtrage pour d’autres types d’envoi. L’affirmation supplémentaire a franchi le juge local. La politique finale réserve une seconde tentative aux sorties inutilisables. Après rejet d’une proposition factuelle, la décision est l’abstention. Les témoins intermédiaires restent disponibles pour reproduire ce défaut.

### Effet de la reformulation à preuves constantes

Sur SMS-03, les trois essais à une seule tentative ont déclenché une abstention. Les trois essais autorisant la reprise ont donné une instruction en français citant le passage sur le test de réception. La médiane du temps écoulé entre les preuves disponibles et la décision est passée de 6 061,645 à 10 633,675 ms. Sur SMS-17, le rejet de la proposition factuelle a clos chacun des six essais à la première tentative. Les médianes correspondantes sont de 5 417,219 et 5 389,453 ms. Ces mesures portent sur deux questions sélectionnées pour des défauts différents. Les latences de la campagne complète incluent aussi la recherche. [Trois paires par question](../../benchmarks/m4_campaign_retry_pairs.json)

La campagne native utilise Python 3.12.13, MLX-LM 0.32.2, ONNX Runtime 1.32.0, PyTorch 2.16.0 et Transformers 5.27.1. Le réordonnanceur est chargé depuis la révision locale `2cfc18c9415c912f9d8155881c133215df768a70`. Les requêtes sont traitées une à une avec les modèles chargés. Le premier jeton mesuré est du contenu brut qui précède la validation. Pour D, le point de départ est la disponibilité des passages figés. La comparaison à 800 ms porte sur la réponse complète des modes locaux.

### Résultat final du mode hybride sans réordonnancement

Sur les 30 questions communes, le reçu B final contient les mêmes passages ordonnés que le témoin historique. Deux des douze abstentions initiales sont récupérées. SMS-03 propose de tester la réception depuis un autre émetteur et SMS-12 demande au moins trois Message SID au statut « undelivered ». Dix refus initiaux subsistent. Deux réponses auparavant retenues sont désormais refusées. Pour SMS-25, la description du paramètre MaxPrice explique le calcul par segment et le blocage, mais ne prescrit pas explicitement le contrôle formulé. Pour SMS-26, la réponse décrivait un dépassement de taille sans indiquer la vérification demandée. Le bilan reste de 15 réponses sur 27. Il documente une modification des réponses retenues, sans établir un gain global de couverture ou un score de fidélité. [Reçu B final](../../benchmarks/m4_campaign_final_B.json)

### Effet du réordonnancement

B et C donnent chacun 15 réponses sur les 27 cas proposés comme traitables. B seul répond à SMS-12, SMS-22 et SMS-27. C seul répond à SMS-01, SMS-06 et SMS-10. Sur C, l’inspection technique des premières propositions acceptées révèle trois limites de la vérification automatique. Dans SMS-01, C1 est une consigne d’escalade et ne justifie pas à lui seul la précision sur le téléphone éteint. Dans SMS-06, les passages prescrivent un essai avec un message court, mais ne démontrent pas le problème de segmentation avancé. Dans SMS-10, la première phrase attribue le filtrage à l’opérateur avant que la seconde n’évoque aussi Twilio. Le comptage des réponses retenues surestime donc la qualité pour ces exemples. Le juge indépendant et la relecture restent nécessaires. [Reçu C final](../../benchmarks/m4_campaign_final_C.json)

## Audit documentaire et classement par section

Les références ont été relues techniquement à partir des sections du corpus Twilio indexé. La révision conserve les trente identifiants, les six catégories, les seize fiches sources et les trois demandes étrangères au corpus. Les 27 questions traitables sont accompagnées de 51 extraits vérifiés et des URL correspondantes. Les décisions humaines sont en attente. La version antérieure permet de contrôler les empreintes des premières campagnes. [Table de relecture](../../review/M4-golden-review.md) · [Candidats antérieurs](../../review/M4-candidates-1be2886.json)

Pour les diagnostics, S recherche en priorité la description. Pour une vérification ou un dépannage, il privilégie les solutions. Si la question comporte les deux intentions, la sélection réserve une place pour chaque section disponible et chaque code demandé. La sélection reste limitée aux vingt résultats de la fusion RRF. Les demandes sans code conservent la succession des codes de B. Une section absente des vingt candidats ne peut donc pas être récupérée par cette méthode.

Le contrôle Docker avec l’extracteur a reproduit les 60 prédictions B et S après retrait de toutes les annotations. B a donné 17 réponses et S en a donné 19. La comparaison générative utilise séparément Qwen3-4B sur le Mac. [Contrôle B](../../benchmarks/m4_audit_docker_B.json) · [Contrôle S](../../benchmarks/m4_audit_docker_S.json)

### Contrôle de l’explication du test de réception

La fiche 30005 décrit un test avec un message plus court d’un segment, un autre numéro Twilio et un service tiers. Le premier essai de correction a encore accepté une interprétation sur le format ou le traitement du message. La nouvelle consigne demande de décrire le résultat à observer. Le validateur vérifie séparément les indices de segmentation et les indices d’encodage dans les passages effectivement cités. Les tests rejettent les deux anciennes formulations erronées et acceptent une consigne de réception. Une fiche qui mentionne explicitement des segments supplémentaires ou des limites propres à un encodage permet de conserver ces précisions. Ce contrôle linguistique peut manquer une paraphrase. [Essai exploratoire B](../../benchmarks/m4_audit_B.json) · [Audit par question](../../review/M4-audit.md)

### Essai du classement S avec B avant vérification des refus

La présence d’un extrait exige que le texte anglais complet sélectionné pendant l’audit figure dans un même passage restitué, avec le bon code et la bonne section. Cet indicateur est sensible aux limites de découpage et aux preuves équivalentes formulées autrement. Il complète le suivi des codes avant la mesure sémantique Ragas.

Avec les 30 mêmes questions corrigées, B retrouve 27 des 51 extraits dans les cinq premiers passages. S en retrouve 38. Toutes les preuves demandées sont présentes pour 13 questions sur 27 avec B et 18 sur 27 avec S. Les 30 listes de cinq résultats de B ont été reproduites depuis les candidats RRF conservés pour S. Les contrôles Docker séparés donnent respectivement 28 et 39 extraits retrouvés. Ces écarts entre environnements justifient le rejeu des passages figés pour la future comparaison hébergée.

Chaque variante retient 17 réponses sur 27 et s’abstient sur les trois questions étrangères au corpus. S répond à SMS-01, SMS-10, SMS-21 et SMS-22 lorsque B s’abstient. La situation inverse concerne SMS-07, SMS-17, SMS-18 et SMS-24. Sur SMS-22, le texte de S associe bien Queue Insights à la répartition entre plusieurs expéditeurs. Il emploie toutefois « envoyeurs » et SMS-01 contient encore un mot anglais. Dans SMS-25, le modèle omet que le code est obsolète. La médiane de réponse complète passe de 8 091,912 ms pour B à 8 384,234 ms pour S. B reste le mode par défaut. [B corrigé](../../benchmarks/m4_sections_B.json) · [S corrigé](../../benchmarks/m4_sections_S.json)

L’analyse des abstentions de ce premier essai a mis en évidence un rejet excessif. Dans la fiche 30003, le passage sur le SMS court précise que le test peut isoler un problème lié au type d’expéditeur ou au contenu. La fiche 30005 donne une consigne de test plus limitée. Le contrôle distingue maintenant ces deux situations à partir du texte cité. Il maintient le refus de toute extrapolation sur la segmentation. [Première comparaison](../../testing/M4-sections.md) · [Écarts avant confirmation](../../benchmarks/m4_sections_differences.json)

### Contrôle des populations de mesure

Deux exemples synthétiques ont été soumis à Ragas 0.2.15 avec le juge local Qwen2.5-3B et les embeddings E5. Le premier comportait une réponse, le second une abstention. Le calcul a produit deux valeurs finies pour chacune des métriques de contexte et une pour chacune des métriques de réponse. Ce contrôle confirme le traitement des dénominateurs. Les scores télécoms attendent des références relues. [Reçu du contrôle synthétique](../../benchmarks/m4_sections_ragas_synthetic.json)

### Relecture individuelle hors ligne

Le [formulaire de relecture](../../review/Evaluer.html) s’ouvre directement dans un navigateur. Il présente les passages du corpus sans les réponses proposées. Le relecteur rédige sa référence puis choisit une décision. Une modification du texte annule la décision précédente. Les brouillons restent dans le navigateur. « Sauvegarder mes décisions » conserve aussi les refus et les demandes de révision.

« Exporter le jeu de référence » devient disponible à partir de 15 cas métier acceptés couvrant les six catégories. Les contrôles hors périmètre restent hors du décompte. Le fichier téléchargé doit être vérifié avant son intégration. Le test DOM avec des valeurs fictives a contrôlé la reprise après rechargement, le seuil et les exclusions. Les contrôles d’entrée du projet ont accepté le format de cet export temporaire. Aucune décision réelle ni mesure Ragas n’en découle.

### Revue des références à partir de la documentation publique

Le 25 décembre 2026, la [revue documentaire assistée par modèle](../../review/Evaluer-Web.html) a confronté les 27 questions métier à 16 fiches publiques Twilio. La comparaison a retrouvé les 51 occurrences après suppression du balisage, de la ponctuation et des espaces, sans tenir compte de la casse. Un contrôle distinct vérifie les passages à l’identique dans leur section de l’instantané local. Les réponses françaises restent limitées aux extraits de la question. Le [dictionnaire des erreurs Twilio](https://www.twilio.com/docs/api/errors) sert à délimiter le domaine des trois contrôles négatifs.

La décision porte sur la possibilité de répondre correctement à la question à partir des passages indiqués. La revue retient 24 cas métier répartis entre les six catégories, ainsi que trois contrôles de refus. Aucun cas n’est rejeté. Les trois questions suivantes appellent une révision.

- **SMS-06**. La [fiche 30005](https://www.twilio.com/docs/api/errors/30005) propose un test de réception sur un seul segment. Elle ne démontre pas que la segmentation a provoqué l’échec.
- **SMS-13**. Les fiches [30003](https://www.twilio.com/docs/api/errors/30003) et [30007](https://www.twilio.com/docs/api/errors/30007) permettent de distinguer les deux incidents. Les extraits retenus ne fixent pas un ordre impératif de contrôle.
- **SMS-15**. Vérifier le format E.164 est une action de diagnostic. Le code 30005 seul ne confirme pas un mauvais format.

Parmi les six ajustements suggérés lors de la première relecture, les réponses actuelles traitent les cas SMS-08 et SMS-19 en précisant leurs conditions. Pour SMS-21, la réponse distingue le contrôle général du cas particulier des numéros américains 10DLC. La question peut donc rester générale. Les formulations d’origine restent disponibles pour reproduire les mesures antérieures.

Le [jeu documentaire](../../review/M4-revue-web.json) ne contient aucune décision attribuée à une personne. Les contrôles hors périmètre appellent une abstention et restent hors du minimum de 15 références métier. La proportion de cas retenus ne mesure pas la qualité de Qwen. Aucun score officiel n’a été déduit de ces décisions.
