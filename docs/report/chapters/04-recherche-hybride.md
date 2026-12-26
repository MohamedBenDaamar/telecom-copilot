# 4. Pourquoi fusionner deux classements ?

La recherche dense rapproche le sens de la question des descriptions en anglais. BM25 exploite les mots et les codes exacts. Pour une demande sur une file saturée, le code 30001 permet ainsi de distinguer la fiche recherchée d’autres incidents de capacité.

## Une mesure de couverture et une mesure de rang

Pour chaque question, le rappel à cinq est la proportion des fiches attendues qui figurent dans les cinq premiers passages. Le MRR à cinq donne la moyenne de l’inverse du rang du premier passage pertinent. Une absence vaut zéro. Lorsqu’il faut deux codes, classer le premier en tête peut donc masquer la perte du second.

Les deux recherches s’exécutent en parallèle. La fusion RRF additionne, pour chaque identifiant, les contributions 1 / (60 + rang) des listes où il apparaît. Le modèle BGE de réordonnancement évalue ensuite les vingt premiers candidats au maximum dans la version actuelle.

| Essai M3 sur dix questions | Rappel à 5 | MRR à 5 |
| --- | ---: | ---: |
| Recherche dense seule | 0,90 | 0,82 |
| Recherche dense et BM25 avec RRF | 1,00 | 0,95 |
| Fusion puis réordonnancement BGE | 0,90 | 1,00 |

## Un meilleur premier rang peut coûter une fiche

BGE place un passage utile en tête des dix classements. En revanche, il perd 30005 pour Q03 et 30022 pour Q06. Sa durée médiane atteint 1 629 ms sur le conteneur ARM64, modèle déjà chargé. À elle seule, cette étape dépasse le repère de 800 ms.

La version actuelle utilise BGE. Pour une comparaison, elle classe les extraits par fiche puis alterne les codes et privilégie un début de section disponible. Le modèle reçoit jusqu’à cinq passages par défaut. Aucun filtre final ne supprime une section d’après son titre. Le tableau M3 décrit une expérience antérieure à cette sélection.

> Expérience de recherche hybride, docs/benchmarks/m3.json. Protocole et contrôles par question, docs/testing/M3.md.
