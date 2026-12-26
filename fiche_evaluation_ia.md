# Fiche d’évaluation de twilioCopilot

## Série anglaise du 26 décembre 2026

Les [27 traces](docs/benchmarks/sms-en/TelecomCopilot-SMS-Checkpoint.json) comprennent 26 réponses techniques et une clarification, contre 22 réponses techniques, quatre abstentions et une réponse générale auparavant. Les passages sélectionnés couvrent intégralement 43 extraits attendus sur 53, contre 40. La médiane de 32,68 s concerne le moteur seul.

La fidélité Ragas passe de 0,437 sur 21 réponses à 0,562 sur 26. Sur les 21 questions communes, elle passe de 0,437 à 0,494. Le premier jugement SMS-22 est incomplet. Les quatre cas signalés ont été repris et comparés aux références après les 23 avis favorables initiaux. La clôture humaine ne fournit pas une nouvelle série de 27 notes individuelles. Voir le [rapport](docs/report/chapters/05-evaluation-generation.md).

## Historique des campagnes françaises

Mohamed BEN DAAMAR · Projet fédérateur individuel · 26 décembre 2026

### Objet et protocole

Le test porte sur l’aide au diagnostic des SMS sortants à partir de 34 fiches Twilio et de 239 passages. Le moteur reçoit seulement la question et les données de la session de test. Chaque question de référence démarre une nouvelle session. Les réponses de référence restent en dehors du moteur.

| Indicateur | Avant | Après | Population commune, avant → après |
|---|---:|---:|---|
| Couverture | 13/27 (48,1 %) | 17/27 (63,0 %) | 27 demandes |
| Précision du contexte | 0,335 | 0,322 | 26 recherches · 0,335 → 0,335 |
| Rappel du contexte | 0,879 | 0,909 | 26 recherches · 0,879 → 0,905 |
| Fidélité | 0,519 | 0,353 | 12 réponses · 0,479 → 0,417 |
| Pertinence de la réponse | 0,188 | 0,338 | 12 réponses · 0,203 → 0,201 |
| Délai médian complet | 28,15 s | 24,69 s | 27 demandes |

La couverture progresse de 14,8 points. La pertinence moyenne augmente sur des ensembles de réponses différents. Elle reste presque stable sur les douze demandes traitées dans les deux versions. La fidélité recule également sur ces douze demandes. La cible de 0,85 reste hors d’atteinte et un gain de précision du contexte n’est pas établi.

## Périmètre et contrôles

La [relecture individuelle](docs/review/M4-relecture-individuelle.md) fournit 27 références SMS sur six catégories. Les trois demandes générales sont exclues. Le jeu ne mesure donc pas les refus corrects hors périmètre. Quelques références dépassent les passages ou omettent un contrôle.

Avant modification, 26 recherches et 13 réponses étaient admissibles. La clarification SMS-14 comptait comme un échec de couverture. Après modification, 27 recherches et 17 réponses sont admissibles. Les dix autres demandes ont donné lieu à une abstention. Les 78 notes de départ et les 88 notes révisées ont été vérifiées. Les deux campagnes utilisent Ragas 0.2.15, le juge Qwen2.5-3B et E5 multilingue.

[Jeu relu](data/benchmark_golden.json) · [Campagne initiale](docs/testing/Ragas-V2.md) · [Traces révisées](docs/benchmarks/claims-blind.json) · [Scores révisés](docs/benchmarks/claims-ragas.json) · [Comparaison et limites](docs/testing/Dialogue-audit.md)

## Seconde lecture indépendante

Les lecteurs distincts ont examiné les réponses et les passages sans les références ni les notes. Ils jugent huit réponses entièrement utiles au départ et douze après modification. Leurs appréciations ne remplacent pas les scores Ragas. Sur SMS-10, la même réponse appuyée par le même passage reçoit deux notes de fidélité différentes lorsque le contexte change.

La campagne révisée mesure la version `4110e6b`. Le correctif ultérieur `149d2d9` a été vérifié sur cinq classements enregistrés. Son effet sur la qualité des réponses reste à mesurer.

## Contrôle technique distinct

Le test de conservation des numéros porte sur 72 demandes explicites et applique des filtres par code. Il ne permet de conclure ni à la pertinence du diagnostic ni à la qualité de la formulation. Les essais comparatifs A, B et C du chapitre 5 concernent la version antérieure. Pour comparer les quatre configurations sur le jeu définitif, reproduire les trois variantes avec les mêmes références et joindre la trace du parcours V2.
