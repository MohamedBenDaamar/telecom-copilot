# Fiche d’évaluation de TelecomCopilot

Mohamed BEN DAAMAR · Projet fédérateur individuel · 25 décembre 2026

## Objet et protocole

Le test porte sur l’aide au diagnostic des SMS sortants à partir de 34 fiches Twilio et de 239 passages. Le moteur reçoit seulement la question et les données de la session de test. Chaque question de référence démarre une nouvelle session. Les réponses de référence restent en dehors du moteur.

| Indicateur | Population | Résultat V2 |
|---|---|---:|
| Fidélité | 13 réponses | 0,519 |
| Pertinence de la réponse | 13 réponses | 0,188 |
| Précision du contexte | 26 recherches | 0,335 |
| Rappel du contexte | 26 recherches | 0,879 |
| Couverture | 13 réponses sur 27 questions | 48,1 % |
| Refus corrects | Aucun contrôle négatif dans ce jeu | Non mesuré |

La fidélité reste sous la cible de 0,85. Les 13 abstentions et la demande de clarification comptent parmi les 14 échecs de couverture. Un score de fidélité de 0,519 ne signifie pas que 51,9 % des questions ont reçu une réponse correcte.

## Conditions de validation

La revue documentaire des 30 propositions reste distincte du jugement humain. Le jeu officiel doit comporter au moins 15 cas métier acceptés répartis sur six catégories, avec dates, sources, identifiants et références distinctes. Les contrôles négatifs ne comptent pas dans ce minimum. La [relecture individuelle](docs/review/M4-relecture-individuelle.md) compte 27 cas métier acceptés. Les trois autres décisions demandent une aide externe. Elles sont exclues du score SMS. Des références dépassent la portée des passages ou omettent des actions. La clarification SMS-14 a interrompu la première conversion. Le journal confirme que le moteur n’a demandé aucun passage. La notation reprend les 27 tours inchangés et signale explicitement cette absence de recherche.

La [campagne locale](docs/testing/Ragas-V2.md) utilise Ragas 0.2.15, Qwen2.5-3B comme juge et E5 multilingue. Un juge de la même famille que le générateur peut introduire un biais. Le contrôle des 78 valeurs confirme les moyennes du fichier de résultats. Les trois demandes Web restent hors périmètre.

[Jeu relu](data/benchmark_golden.json) · [Traces](docs/benchmarks/v2-reviewed-blind.json) · [Scores par question](docs/benchmarks/v2-reviewed-ragas.json)

## Seconde lecture des 27 demandes

Un [agent indépendant](docs/testing/Dialogue-audit.md) a examiné les passages, questions et réponses sans les notes ni les références. Il juge huit réponses entièrement utiles, quatre partielles et une hors sujet. Six réponses jugées entièrement utiles ont reçu zéro en pertinence Ragas. Ce désaccord impose une lecture par cas. Les scores du tableau restent ceux du juge local de la campagne initiale.

## Contrôle technique distinct

Le test de conservation des numéros porte sur 72 demandes explicites et applique des filtres par code. Il ne permet de conclure ni à la pertinence du diagnostic ni à la qualité de la formulation. Les essais comparatifs A, B et C du chapitre 5 concernent la version antérieure. Pour comparer les quatre configurations sur le jeu définitif, reproduire les trois variantes avec les mêmes références et joindre la trace du parcours V2.
