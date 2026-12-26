# 3. Constituer et découper le corpus

Le 24 décembre 2026, la collecte a figé 34 fiches publiques du dictionnaire Twilio. Cette sélection ne couvre pas tout le dictionnaire. Le catalogue recense cinq fiches de destination, quatre de filtrage, dix liées à l’expéditeur, six à la capacité, trois au compte et six au message. Les 102 sections conservent leur URL d’origine. Le script de découverte conserve les nouvelles fiches candidates dans une collection distincte. Aucune extension du corpus ni réponse de référence ne figure dans les 239 passages évalués.

## Préserver l’identité d’un passage

Le découpage respecte les limites de section. Deux passages voisins se recouvrent sur 64 caractères. Le titre et le nom de section précèdent le contenu lors de l’encodage. Le modèle multilingue E5 produit des vecteurs normalisés de 384 dimensions. Qdrant les compare par similarité cosinus.

Un identifiant déterministe dépend du contenu et de ses métadonnées. L’indexeur écrit au plus 64 points à la fois. Avant de modifier l’alias sms_current, il relit toutes les pages de la collection et compare chaque identifiant et chaque contenu à l’instantané prévu.

## Choisir la taille des passages

| Taille maximale | Passages | Rappel à 5 | MRR à 5 | Recherche médiane |
| --- | ---: | ---: | ---: | ---: |
| 256 caractères | 239 | 0,80 | 0,80 | 4,052 ms |
| 512 caractères | 139 | 0,75 | 0,80 | 3,029 ms |

Sur dix questions de développement, chaque configuration a reçu une requête de préchauffage puis trois répétitions par question. Ces temps incluent l’échange avec Qdrant sur un hôte Ubuntu x86-64. Ils excluent l’encodage et la génération.

Le découpage court représente cent points supplémentaires. Son avantage de cinq points de rappel tient à Q06. Les deux index trouvent 30023 au premier rang, mais seul le découpage court retrouve aussi 30022. Cela explique pourquoi le rang du premier résultat utile ne départage pas les configurations. J’ai retenu la limite de 256 caractères.

> Catalogue, data/sources.csv. Essai de segmentation M2, docs/benchmarks/m2.json. Les dix questions figurent dans data/retrieval_eval.json.
