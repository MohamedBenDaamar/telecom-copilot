# Fiche d’évaluation de TelecomCopilot

Mohamed BEN DAAMAR · Projet fédérateur individuel · 25 décembre 2026

## Objet et protocole

Le test porte sur l’aide au diagnostic des SMS sortants à partir de 34 fiches Twilio et de 239 passages. Le moteur reçoit seulement la question et les données de la session de test. Chaque question de référence démarre une nouvelle session. Les réponses de référence restent en dehors du moteur.

| Indicateur | Population | Résultat V2 |
|---|---|---|
| Fidélité | Réponses produites aux questions traitables | À mesurer, cible ≥ 0,85 |
| Pertinence de la réponse | Mêmes réponses | À mesurer |
| Précision du contexte | Questions traitables avec leurs contextes récupérés | À mesurer |
| Rappel du contexte | Mêmes questions et références humaines | À mesurer |
| Couverture | Cas traitables ayant reçu une réponse / total traitable | À mesurer |
| Refus corrects | Contrôles de refus compatibles avec le protocole | Aucun dans ce jeu |

## Conditions de validation

La revue documentaire des 30 propositions reste distincte du jugement humain. Le jeu officiel doit comporter au moins 15 cas métier acceptés répartis sur six catégories, avec dates, sources, identifiants et références distinctes. Les contrôles négatifs ne comptent pas dans ce minimum. La [relecture individuelle](docs/review/M4-relecture-individuelle.md) compte 27 cas métier acceptés. Les trois autres décisions demandent une aide externe. Elles sont exclues du score SMS. Des références dépassent la portée des passages ou omettent des actions. Conserver le nombre de refus et de demandes de clarification. Un contexte manquant doit interrompre la mesure et faire l’objet d’une analyse.

Le [protocole V2](docs/testing/V2.md) indique les commandes de collecte. Joindre le jeu accepté, les reçus aveugles, les quatre scores, la version du juge et les cas d’échec avant signature. Un juge local utilisant la même famille que le générateur peut introduire un biais. Les contrôles synthétiques antérieurs restent des tests du calcul.

## Contrôle technique distinct

Le test de conservation des numéros porte sur 72 demandes explicites et applique des filtres par code. Il ne permet de conclure ni à la pertinence du diagnostic ni à la qualité de la formulation. Les essais comparatifs A, B et C du chapitre 5 concernent la version antérieure. Pour comparer les quatre configurations sur le jeu définitif, reproduire les trois variantes avec les mêmes références et joindre la trace du parcours V2.
