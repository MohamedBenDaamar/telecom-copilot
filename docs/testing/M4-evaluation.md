# TelecomCopilot · Évaluation technique du 25 décembre 2026

**Conclusion.** La recherche retrouve la bonne fiche plus souvent que le système ne fournit une réponse complète. La sélection des phrases après la recherche peut écarter l’instruction attendue. Les essais navigateur confirment aussi qu’une réponse avec des liens valides peut laisser une question en suspens.

Cette revue assistée par modèle suit le [plan d’évaluation](../planning/Plan-evaluation-M4.md). Elle distingue les réponses historiques, la recherche actuelle et les essais navigateur. Aucun exemple n’a reçu de décision humaine. Les quatre scores officiels Ragas restent à mesurer. Les données de développement ont déjà servi aux corrections, ce qui limite la généralisation des résultats.

## 1. Relecture de la campagne historique

Le [jeu candidat](../../data/benchmark_candidates.json) contient 27 demandes traitables et trois contrôles. Les quatre modes utilisent les mêmes questions, soit 120 essais. Pour chacune des 67 réponses produites, la revue compare la question, le texte et les passages cités. Une réponse complète couvre les éléments demandés et garde les conditions essentielles. Une réponse partielle laisse un élément important de côté. La mention « à corriger » prime si une affirmation dépasse la portée de sa citation. Les maladresses de langue seules ne pénalisent pas le contenu.

| Mode | Complètes sur 27 | Partielles | À corriger | Abstentions sur 27 | Refus hors périmètre |
|---|---:|---:|---:|---:|---:|
| A · dense | 5 | 8 | 3 | 11 | 3/3 |
| B · fusion RRF | 8 | 8 | 2 | 9 | 3/3 |
| C · fusion et réordonnancement BGE | 8 | 3 | 4 | 12 | 3/3 |
| S · priorité par section | 11 | 5 | 2 | 9 | 3/3 |

B et S répondent chacun à 18 questions. S obtient trois réponses complètes de plus selon cette grille. L’écart porte sur un petit jeu déjà connu. Il ne suffit pas à prouver la supériorité de S sur de nouveaux incidents. Le moteur de production a changé depuis la collecte des 120 essais.

- **SMS-04, mode A.** Vérifier la syntaxe E.164 ne démontre pas qu’un numéro existe encore.
- **SMS-10, mode C.** La première phrase accuse l’opérateur. La fiche laisse aussi la possibilité d’un blocage par Twilio.
- **SMS-25, tous les modes.** Les quatre réponses expliquent le prix et les caractères spéciaux. Elles omettent toutes que le code est obsolète.
- **SMS-11, 13, 15 et 26.** Les quatre modes s’abstiennent sur chacune de ces demandes traitables. Ces cas méritent une nouvelle mesure avec le moteur de production.

Les [annotations détaillées](../review/M4-diagnostic.csv) regroupent les réponses qui partagent un constat. Le [bilan calculé](../benchmarks/m4-technical-review.json) garde un résultat par mode et par question. Le script contrôle les pièces et les comptes. Les appréciations sémantiques sont celles de cette revue, avec les limites d’un seul évaluateur automatique.

## 2. Rejeu de la sélection de preuves M8

Le rejeu du code de production `f13b8e6` utilise les 239 passages de 256 caractères, E5 sur CPU, BM25 et la fusion RRF. Une recherche cosinus exhaustive remplace le service Qdrant. La sélection par code et section, le contrôle de pertinence et la réduction du contexte suivent le chemin du moteur de conversation. Seule la question alimente la recherche. Le rapprochement avec les références candidates intervient après la sélection. Les [résultats par question](../benchmarks/m4-chat-retrieval.json) ne comportent aucune nouvelle génération Qwen.

| Mesure sur les 27 questions traitables | Cinq passages récupérés | Contexte préparé pour Qwen |
|---|---:|---:|
| Tous les codes attendus présents | 27/27 | 27/27 |
| Occurrences complètes des extraits attendus | 46/51 | 36/51 |
| Questions avec tous leurs extraits intacts | 24/27 | 17/27 |

Les trois contrôles ont été écartés avant génération. Le comptage exige une correspondance textuelle intégrale dans la bonne section. Les 51 occurrences représentent 43 extraits distincts. Un passage raccourci peut suffire à répondre même si la correspondance exacte disparaît.

- **SMS-10.** La phrase conservée précise que le filtrage peut provenir de Twilio ou de l’opérateur. Elle suffit à expliquer le code malgré la perte du paragraphe complet.
- **SMS-09.** Le texte sur les journaux et StatusCallback est retrouvé puis écarté en faveur de Lookup. Pour une question sur le suivi, privilégier l’action de consultation des événements.
- **SMS-16.** La première étape dans les journaux est remplacée par la vérification du téléphone. Préserver le contrôle spécifique à la question avant de réduire les passages.

## 3. Essais du navigateur et de production

Les séries M6 numérotées 3 à 5 répètent les quatre mêmes formulations. Les 12 essais ont produit un texte, avec 33 citations conformes à l’instantané. Les trois réponses à chaque formulation sont identiques. La médiane complète atteint 16,91 s. Aucun essai ne respecte 800 ms. La réduction du délai ne doit pas exposer de texte brut avant validation.

| Suggestion | Avis sur les trois répétitions | Motif |
|---|---|---|
| Comparer 30003 et 30007 | Complète | Les deux diagnostics et les deux contrôles sont présents. Le tutoiement et le vouvoiement alternent. |
| Téléphone 30003 | Complète | La vérification du signal et la reprise sous condition sont explicites. |
| Filtrage 30007 | Partielle | Le sens du code est juste. Le conseil de conformité ne précise pas comment confirmer le filtrage du message concerné. |
| Destination 30005 et 30006 | Complète | Les deux hypothèses de 30006 sont préservées et le contrôle de la ligne est conditionnel. |

**Point à corriger pour 30007.** Préciser que si le message concerné porte le code 30007, ce code indique un filtrage. Le code seul ne permet pas d’attribuer le blocage à un acteur précis. Pour décrire la recherche du code dans une console, ajouter une source qui documente cette opération. Ne pas présenter la conformité du contenu comme une preuve de l’issue de cet envoi.

Le [reçu de production M8](../benchmarks/m8/receipt.json) contient la même réponse à la comparaison, quatre citations contrôlées et une durée complète de 15,80 s. La question météo déclenche une abstention. Cet essai supplémentaire du même cas ne constitue pas une cinquième question de démonstration.

## 4. Reproduction et limites

Depuis la racine, utiliser l’environnement natif avec E5 déjà en cache pour la première commande. Les deux autres commandes utilisent les dépendances de développement. Les deux scripts écrivent sur la sortie standard afin de préserver les preuves.

```bash
python -m scripts.eval_chat_retrieval > /tmp/rejeu-recherche.json
python -m scripts.eval_recorded > /tmp/revue-m4.json
python -m pytest -q tests/test_evaluation_review.py
```

Le [protocole officiel](../planning/Plan-M4.md) exige au moins 15 réponses de référence rédigées et relues par une personne. La [relecture des 30 propositions](../review/M4-relecture-technique.md) conserve les six corrections suggérées. Les décisions sont toujours en attente. Le calcul final devra reprendre les questions figées dans la version relue et distinguer qualité des réponses, couverture et abstentions.

La [grille de saisie](../review/M4-saisie.csv) présente les 30 questions et leurs passages sans les prédictions du modèle. Les quatre dernières colonnes sont réservées à la personne qui relit les cas. Renseigner la réponse, la décision (`ACCEPTED`, `REVISE` ou `REJECTED`), le nom et la date. Les cas à réviser restent en dehors du jeu accepté jusqu’à une nouvelle relecture. Couvrir les six catégories avec au moins 15 cas traitables.

## Revue documentaire complémentaire du 25 décembre

La [page préremplie](../review/Evaluer-Web.html) est autonome et en lecture seule. Les 30 lignes du [fichier JSON](../review/M4-revue-web.json) ont été vérifiées contre les questions et les liens du jeu candidat. Les passages sont repris du corpus de travail. Le contrôle en ligne a trouvé les 51 occurrences sur les 16 fiches Twilio après normalisation typographique. La vérification hors ligne contrôle le texte original par section et ne répète pas la consultation en ligne.

Avec les dépendances de développement installées et jsdom 25 disponible pour Node, exécuter depuis la racine du dépôt les commandes suivantes.

```bash
python scripts/build_web_review.py
python -m pytest -q tests/test_web_review.py
node tests/web_review_dom.cjs
```

Les deux tests Python et le contrôle DOM ont réussi. Le contrôle DOM parcourt les 30 champs de référence, décisions, motifs, liens et reformulations, puis vérifie les filtres. Le chargeur Ragas refuse ces références sans relecture humaine. La suite isolée a produit 189 réussites, trois tests facultatifs ignorés, un avertissement et 90,12 % de couverture. Les résultats de génération, le formulaire de saisie initial et les données candidates restent inchangés.
