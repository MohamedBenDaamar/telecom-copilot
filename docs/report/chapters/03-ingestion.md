# 3. Constitution du corpus et recherche vectorielle

## 3.1 Du catalogue à l’index

Le corpus comprend 34 fiches publiques du [dictionnaire des erreurs Twilio](https://www.twilio.com/docs/api/errors). Elles couvrent six familles de pannes liées à la destination, au filtrage, à l’expéditeur, à la capacité, au compte et au message. La collecte a fourni 102 sections. Les textes sont en anglais et les questions de diagnostic en français. Aucune donnée client n’entre dans l’index.

Le collecteur lit la version Markdown de chaque fiche et peut extraire le texte de sa page HTML. Il contrôle la présence du code attendu dans le titre, élimine les lignes répétées et conserve les sections avec leur provenance. L’instantané local contient la date de collecte et une empreinte calculée sur les documents normalisés. Un article manquant bloque la publication.

Chaque passage reste dans sa section. Le découpage privilégie les espaces et les retours à la ligne proches de la limite de taille. Deux passages consécutifs d’une même section partagent 64 caractères. Le titre et la section précèdent le contenu lors de l’encodage. Le modèle [multilingual-e5-small, version ONNX quantifiée](https://huggingface.co/Xenova/multilingual-e5-small/tree/761b726dd34fb83930e26aab4e9ac3899aa1fa78) distingue les préfixes `query:` et `passage:`. La moyenne des représentations hors remplissage, suivie d’une normalisation L2, produit un vecteur de 384 dimensions.

Qdrant 1.15.4 utilise la distance cosinus. La configuration HNSW fixe M à 16 et le paramètre de construction à 100. Le faible volume permet aussi à Qdrant de parcourir directement les vecteurs. Cet essai ne mesure donc pas le gain de HNSW à grande échelle.

## 3.2 Contrôle de la publication

Un identifiant UUID déterministe est calculé à partir du contenu et des métadonnées de chaque passage. Ces métadonnées incluent le document, le code, le titre, l’URL, la catégorie, la section et la position dans la section. Après chaque écriture par lots de 64 points au maximum, le programme attend la confirmation de Qdrant. En fin d’importation, il relit toutes les pages de résultats et compare les identifiants et les métadonnées aux valeurs attendues.

La seconde importation du découpage retenu a retrouvé les 239 mêmes passages, sans doublon. Une recherche limitée à la catégorie « destination » a renvoyé cinq passages par score décroissant. La consultation par l’alias `sms_current` a restitué les mêmes identifiants dans le même ordre. L’alias permet de publier une nouvelle collection vérifiée en conservant la précédente.

## 3.3 Comparaison des découpages

Le [jeu de développement](../../../data/retrieval_eval.json) comporte dix questions fixées avant l’essai. Quatre décrivent un symptôme sans fournir son code. Deux demandent deux fiches. Seuls les articles ont été indexés. Le rappel à cinq mesure, pour chaque question, la proportion des fiches attendues représentées dans les cinq premiers passages. Le MRR à cinq est la moyenne des inverses des rangs du premier passage pertinent. Une recherche sans résultat pertinent reçoit zéro pour les deux mesures.

| Taille maximale | Passages | Rappel à 5 | MRR à 5 | Encodage médian | Recherche médiane | Recherche p95 |
|---|---:|---:|---:|---:|---:|---:|
| 256 caractères | 239 | 0,80 | 0,80 | 5,027 ms | 4,052 ms | 44,414 ms |
| 512 caractères | 139 | 0,75 | 0,80 | 4,404 ms | 3,029 ms | 43,040 ms |

Chaque configuration a reçu une requête de préchauffage puis trois répétitions par question, soit 30 chronométrages. La durée de recherche inclut l’échange HTTP avec Qdrant sur le réseau Docker. La collecte, le démarrage du modèle et la génération d’une réponse sont exclus. Ces durées caractérisent l’hôte Ubuntu x86-64 de l’[exécution de référence](https://github.com/MohamedBenDaamar/telecom-copilot/actions/runs/51654518207/job/159668470439). Le [relevé complet](../../benchmarks/m2.json) contient les versions, les empreintes et les cinq codes retournés pour chaque question.

## 3.4 Décision et limites

**Le découpage de 256 caractères est retenu pour la suite.** Il nécessite 100 points supplémentaires. Son avantage de cinq points de rappel vient d’une seule question, Q06. Les deux découpages retrouvent 30023 en tête. Seul le découpage court retrouve également 30022 au quatrième rang, ce qui permet de comparer les deux limites d’envoi. Le premier rang utile étant identique, le MRR ne révèle pas cette différence.

Les quatre questions sans code retrouvent leur fiche dès le premier rang. En revanche, les deux configurations échouent sur Q05 et Q09. La question sur l’enregistrement de l’expéditeur cite 30034 mais la recherche classe 30035 en tête. La question sur la file saturée cite 30001 sans retrouver cette fiche parmi les cinq premières. Ces échecs motivent la comparaison avec une recherche lexicale sensible aux codes exacts.

Cet essai porte sur dix questions de développement. Il ne suffit pas pour estimer la qualité générale des réponses ni leur fidélité aux sources. La validation finale exige un jeu relu humainement et une évaluation distincte de la génération.

## 3.5 Recherche hybride et réordonnancement

La recette M3 a rejoué les dix mêmes questions sur l’alias `sms_current`, qui contenait 34 documents et 239 passages. BM25 a été construit en mémoire à partir des titres, sections et contenus. La recherche Qdrant et BM25 ont été lancées en parallèle pour les 20 premiers candidats, puis fusionnées par identifiant de passage avec RRF (`k=60`). Le modèle `BAAI/bge-reranker-base` a ensuite ordonné ces 20 candidats et cinq passages ont été conservés. Les questions ne sont pas entrées dans l’index.

| Mode | Rappel à 5 | MRR à 5 |
|---|---:|---:|
| Dense seul | 0,90 | 0,82 |
| BM25 + RRF | 1,00 | 0,95 |
| RRF + réordonnancement | 0,90 | 1,00 |

La fusion améliore le rappel sur le jeu de développement : elle retrouve notamment le code 30001 de Q09 en première position et les deux codes de Q06 dans les cinq premiers. Le réordonnancement améliore le rang réciproque moyen mais réduit le rappel de Q03, où 30005 sort des cinq premiers malgré sa présence dans la fusion. Les scores cosinus, BM25 et du cross-encoder ne sont pas comparables directement ; seul leur ordre est interprété.

Sur l’hôte local ARM64 avec modèle déjà chargé, les médianes et p95 mesurés sont respectivement 6,499 / 8,005 ms pour l’encodage, 3,929 / 8,142 ms pour la recherche parallèle et la fusion, 1 489,975 / 1 811,194 ms pour le réordonnement, et 1 500,229 / 1 820,930 ms au total. Le chargement du modèle et le téléchargement sont exclus. Le coût dominant est donc le cross-encoder ; le repère de 800 ms n’est pas atteint pour le parcours complet. Le relevé complet par question, les 20 rangs avant fusion et les cinq rangs finaux sont conservés dans [m3.json](../../benchmarks/m3.json). Cette mesure n’est pas une évaluation humaine et ne valide pas encore la fidélité des réponses.
