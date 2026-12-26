# Audit de la génération et du classement

## Sélection actuelle des passages

Le moteur transmet à la génération tous les passages retenus par le classement, dans leur ordre et avec leurs identifiants de citation. La limite reste réglable avec `top_k` (cinq par défaut). Le classement réserve toujours une place aux codes demandés. Le contrôle des citations et des affirmations reste actif. Le filtre final par section est conservé uniquement dans le script de rejeu historique `scripts.audit_grounding` pour reproduire les mesures ci-dessous.

## Protocole avant modification

1. Geler les références, les traces et les scores de la campagne de départ. Distinguer les mesures Ragas d’une seconde lecture par un agent distinct, sans accès aux notes ni aux références. Cette lecture ne constitue pas une relecture humaine. Aucun service payant.
2. Relever les refus par motif et examiner les parcours qui peuvent les produire. Tester les citations absentes, inconnues, hors sujet, les citations de plusieurs codes et les réponses sans fondement.
3. Conserver les vingt candidats et la sélection initiale des cinq passages. Réduire le contexte transmis à la génération selon l’intention, sans perdre de code demandé. Mesurer les effets sur le classement enregistré avant une nouvelle collecte.
4. Pour les questions ciblées, séparer le texte de chaque affirmation de son identifiant de passage. Conserver le contrôle de source, de rôle, de complétude et de fidélité. Ne pas exposer le format interne au navigateur.
5. Reprendre les 27 mêmes questions en sessions indépendantes. Comparer les décisions, les dénominateurs, les mesures par question et les réponses communes. Distinguer le rejeu hors ligne de la génération réelle. Préserver la campagne initiale et mettre à jour le rapport sans substituer une note à une autre.

## Seconde lecture indépendante

Un agent distinct a reçu les [27 tours](../benchmarks/v2-reviewed-blind.json), leurs questions, les réponses, les passages et les citations. Il n’a pas reçu les références humaines, les notes Ragas ni le rapport. Sa [grille par question](../benchmarks/v2-blind-assessment.json) sépare l’appui des affirmations sur les citations, l’utilité pour le demandeur et la suffisance des passages disponibles. Cette appréciation qualitative par modèle conserve ses propres limites. Elle ne remplace aucune décision humaine ni aucun score Ragas.

| Observation | Nombre |
|---|---:|
| Réponses dont les affirmations sont jugées étayées | 13/13 |
| Demandes entièrement satisfaites | 8/13 |
| Réponses utiles mais incomplètes | 4/13 |
| Réponse qui manque la demande | 1/13 |
| Abstentions malgré des passages jugés suffisants | 11/13 |
| Abstentions avec des passages partiels | 2/13 |
| Clarification sans recherche | 1/27 |

Sur SMS-09, les deux évaluations signalent une réponse peu utile. Elle explique le code mais omet le lieu de suivi. Sur SMS-01, SMS-04, SMS-10, SMS-16, SMS-24 et SMS-27, la seconde lecture juge la réponse entièrement utile alors que la pertinence Ragas vaut zéro. Pour SMS-04, SMS-15, SMS-16, SMS-23 et SMS-25, le juge local attribue zéro en fidélité alors que le second lecteur juge les assertions étayées. Un accord sur le fondement d’une phrase ne garantit pas la couverture de la demande.

### Sensibilité du juge

Ragas 0.2.15 produit trois questions inverses pour la pertinence de réponse. Dans la méthode `ResponseRelevancy._calculate_score`, une seule sortie marquée évasive annule la similarité moyenne. Le [contrôle synthétique](../benchmarks/relevance-control.json) garde les mêmes questions et le même encodeur E5. La note passe de 0,874 à 0 lorsque seul le deuxième indicateur change. La campagne n’a conservé ni les questions inverses ni ces indicateurs. Ce mécanisme ne permet donc pas d’attribuer chaque zéro à une cause précise. Le calcul de fidélité utilise tous les passages retenus, alors que la seconde lecture vérifie ceux de chaque citation. Aucun résultat n’a été remplacé.

## Diagnostic de la génération

Les neuf refus `missing_citation` concernent SMS-03, 05, 06, 07, 11, 12, 17, 18 et 21. Le validateur les produit quand il ne trouve aucun marqueur reconnu dans la proposition finale. Le journal conserve la décision et les passages, pas le brouillon rejeté. Il ne permet pas de distinguer une omission d’une erreur de syntaxe. Le lecteur indépendant estime les passages suffisants dans huit de ces neuf cas. Pour SMS-06, ils décrivent un test sans établir sa cause.

Dans le parcours ciblé, la révision `4110e6b` demande au modèle des affirmations avec un identifiant de source séparé du texte. Le service vérifie chaque identifiant avant de construire les marqueurs. L’absence de source, un code incompatible ou une affirmation non étayée empêchent la publication. Le format interne ne passe pas dans le flux du navigateur. Le parcours par sections reste disponible pour les définitions et les comparaisons. Le routage distingue une demande de localisation d’une définition et permet une recherche sur deux symptômes SMS même en l’absence de numéro.

## Sélection des passages sur les traces figées

Le nouveau filtre s’applique après le classement des vingt candidats et la première sélection de cinq passages au maximum. Le rejeu utilise les passages réellement sélectionnés dans la campagne initiale. Le thème exact du plan n’étant pas journalisé, il est estimé à partir de la question. Les références interviennent uniquement après la sélection. Un passage correspond à une section si son code et le nom de sa section figurent ensemble dans une preuve de référence. Ce critère structurel est plus large qu’une preuve sémantique.

| Rejeu | Passages | Même code et même section | Extraits intacts sur 51 |
|---|---:|---:|---:|
| Sélection initiale | 124 | 73/124 (58,9 %) | 33 |
| [Filtre initial écarté](../benchmarks/claims-focus-first.json) | 53 | 47/53 (88,7 %) | 26 |
| [Filtre conservé](../benchmarks/claims-focus.json) | 82 | 65/82 (79,3 %) | 33 |

Le premier filtre supprimait sept extraits utiles. La version retenue conserve les indices complémentaires des descriptions et les candidats sans code explicite. Les 33 correspondances intégrales initiales demeurent présentes et le nombre de passages baisse de 33,9 %. Les 18 autres extraits ne sont toujours pas retrouvés intégralement dans un passage. Les résultats ont servi au réglage sur les mêmes questions. Ils ne mesurent pas la généralisation à de nouveaux incidents.

## Reproduction et comparaison

Depuis la racine du projet, le rejeu de sélection utilise `python -m scripts.audit_grounding`. Le contrôle de sensibilité utilise `PYTHONPATH=. python docs/testing/check_relevance.py` dans l’environnement de Ragas 0.2.15 avec le cache E5. Il n’appelle aucun modèle de langage.

La nouvelle collecte exige le moteur Mac et le service de dialogue. Exécuter `bash scripts/run_ragas_v2.sh` sur la révision applicative `4110e6b`. Conserver les 27 questions, le même corpus, le même juge et les mêmes métriques. Le répertoire prévu est `data/cache/ragas-v2-e3e82ece60b636b0`. Après la notation, exécuter `PYTHONPATH=. python docs/testing/compare_dialogue.py data/cache/ragas-v2-e3e82ece60b636b0`. Le calcul compare les questions communes pour chaque métrique et signale les réponses perdues ou récupérées. La comparaison achevée figure ci-dessous.

## Contrôles locaux

La suite compte 292 réussites, trois tests facultatifs ignorés et 92,78 % de couverture de l’application. Le lint, le formatage, mypy et le contrôle des liens passent. La reproduction du filtre donne le même fichier octet pour octet. Le contrôle d’identité sur les résultats initiaux donne des écarts nuls pour les quatre métriques. Le test rejette une comparaison avec un autre juge.

## Plan du correctif après comparaison du 26 décembre

Les mesures de la révision `4110e6b` sont figées dans `2fd7538`. Sur plusieurs demandes de contrôle, les solutions figuraient dans les premiers résultats, mais la sélection finale ne conservait que les causes. Pour tester ce mécanisme, rejouer la sélection des cas avec un seul code et uniquement des causes retenues, sans relancer le modèle. Le thème du plan est une hypothèse à contrôler par reproduction des identifiants. Conserver les cinq passages déjà classés lorsque le thème indique une cause. Vérifier la présence des solutions, des sources initiales et des identifiants. Ne modifier aucune note observée.


## Nouvelle campagne du 26 décembre 2026

Le moteur Qwen3-4B a traité les mêmes 27 questions sur la révision applicative `4110e6b`. Le juge local Qwen2.5-3B, Ragas 0.2.15, E5 et les références sont inchangés. Le contrôle a rapproché les 88 notes de leurs 44 fichiers intermédiaires, puis recalculé les moyennes. Les 29 citations sont reliées à des passages vérifiés. Les données historiques restent intactes.

[Traces](../benchmarks/claims-blind.json) · [Notes par question](../benchmarks/claims-ragas.json) · [Comparaison appariée](../benchmarks/claims-paired.json) · [Seconde lecture indépendante](../benchmarks/claims-assessment.json)

| Indicateur | Avant | Après | Population commune, avant → après |
|---|---:|---:|---|
| Couverture | 13/27 (48,1 %) | 17/27 (63,0 %) | 27 demandes |
| Précision du contexte | 0,335 | 0,322 | 26 recherches · 0,335 → 0,335 |
| Rappel du contexte | 0,879 | 0,909 | 26 recherches · 0,879 → 0,905 |
| Fidélité | 0,519 | 0,353 | 12 réponses · 0,479 → 0,417 |
| Pertinence de la réponse | 0,188 | 0,338 | 12 réponses · 0,203 → 0,201 |
| Délai médian complet | 28,15 s | 24,69 s | 27 demandes |

La couverture progresse de 14,8 points. La pertinence moyenne augmente sur des ensembles de réponses différents. Elle reste presque stable sur les douze demandes traitées dans les deux versions. La fidélité recule également sur ces douze demandes. La cible de 0,85 reste hors d’atteinte et un gain de précision du contexte n’est pas établi.

Cinq questions ont reçu une réponse supplémentaire (SMS-02, 03, 08, 12 et 22). SMS-09 a perdu sa réponse, qui se limitait auparavant à une définition hors sujet. SMS-14 a déclenché la recherche puis un refus pour comparaison incomplète. Les dix abstentions comprennent six affirmations jugées non étayées, trois contrôles insuffisamment justifiés et cette comparaison incomplète. Le motif de citation manquante disparaît, sans garantir que toutes les affirmations soient correctes.

Sur onze des douze réponses communes, les phrases et les passages cités sont identiques une fois les marqueurs remplacés par leurs identifiants de passage. Sur SMS-10 et SMS-13, la fidélité passe néanmoins de 1 à 0. La composition et l’ordre du contexte ont changé. Le juge utilise tout le contexte et les traces ne permettent pas d’isoler la cause exacte de la variation.

Un autre agent a lu les 27 tours révisés sans les notes ni les références humaines. Il a jugé les affirmations des 17 réponses appuyées par leurs citations et douze réponses entièrement utiles. Cinq réponses restent partielles (SMS-19, 20, 22, 23 et 25). SMS-22 répond en anglais à une question française et omet la répartition de la charge. Six abstentions disposaient de passages jugés suffisants, deux de passages partiels et deux de preuves insuffisantes. Les deux lectures indépendantes sont des appréciations de modèles distincts. Elles ne remplacent pas les mesures Ragas.

Les médianes sur 27 tours sont de 9,28 s pour la planification, 5,26 s pour la recherche et le reclassement, 6,08 s pour la génération et 1,72 s pour la validation. Le premier fragment public arrive à 21,28 s contre 16,47 s auparavant. Le délai complet reste au-dessus du repère de 800 ms.

### Perte de passages et contrôle du correctif

Le rejeu précédent estimait le thème de la question. En conditions réelles, le filtre conserve 78 passages dont 28 extraits intacts sur les 51 attendus, contre 124 passages et 33 extraits intacts au départ. Les réglages et les mesures portent sur le même jeu, ce qui limite la généralisation.

Sur SMS-05, 06, 07, 17 et 21, seules des causes ont été transmises au générateur alors que les cinq premiers résultats comprenaient des solutions. Le [rejeu des rangs](../benchmarks/claims-cause-ranks.json) reproduit exactement les identifiants retenus en supposant un thème de cause. Le correctif `149d2d9` conserve la sélection classée, plafonnée par le nombre de passages demandé. Le [test de régression](../../tests/test_source_binding.py) confirme qu’une solution reste disponible dans chacun de ces cinq cas. Les correspondances intégrales sur ce sous-ensemble passent de zéro à cinq. Aucun nouveau résultat de génération ou de notation n’est attribué au correctif.

### Détail de la campagne révisée

Un tiret indique qu’aucune réponse n’était admissible pour cette mesure. Chaque note est arrondie après calcul.

| Cas | Décision | Précision | Rappel | Fidélité | Pertinence | Utilité selon la seconde lecture |
|---|---|---:|---:|---:|---:|---|
| SMS-01 | Réponse | 1,000 | 0,500 | 1,000 | 0,000 | Complète |
| SMS-02 | Réponse | 0,000 | 1,000 | 0,000 | 0,845 | Complète |
| SMS-03 | Réponse | 0,000 | 1,000 | 0,000 | 0,000 | Complète |
| SMS-04 | Réponse | 0,000 | 0,500 | 1,000 | 0,000 | Complète |
| SMS-05 | Non étayé | 0,000 | 1,000 | — | — | — |
| SMS-06 | Non étayé | 0,000 | 1,000 | — | — | — |
| SMS-07 | Non étayé | 0,500 | 0,833 | — | — | — |
| SMS-08 | Réponse | 0,000 | 0,200 | 0,000 | 0,851 | Complète |
| SMS-09 | Contrôle insuffisant | 0,000 | 1,000 | — | — | — |
| SMS-10 | Réponse | 1,000 | 1,000 | 0,000 | 0,000 | Complète |
| SMS-11 | Non étayé | 0,200 | 1,000 | — | — | — |
| SMS-12 | Réponse | 0,000 | 1,000 | 1,000 | 0,847 | Complète |
| SMS-13 | Réponse | 0,000 | 1,000 | 0,000 | 0,830 | Complète |
| SMS-14 | Comparaison incomplète | 0,000 | 1,000 | — | — | — |
| SMS-15 | Réponse | 0,000 | 1,000 | 0,000 | 0,788 | Complète |
| SMS-16 | Réponse | 0,000 | 1,000 | 0,000 | 0,000 | Complète |
| SMS-17 | Non étayé | 1,000 | 1,000 | — | — | — |
| SMS-18 | Contrôle insuffisant | 1,000 | 1,000 | — | — | — |
| SMS-19 | Réponse | 1,000 | 1,000 | 1,000 | 0,000 | Partielle |
| SMS-20 | Réponse | 1,000 | 1,000 | 0,000 | 0,794 | Partielle |
| SMS-21 | Non étayé | 0,000 | 1,000 | — | — | — |
| SMS-22 | Réponse | 0,000 | 0,500 | 0,000 | 0,795 | Partielle |
| SMS-23 | Réponse | 0,000 | 1,000 | 0,000 | 0,000 | Partielle |
| SMS-24 | Réponse | 1,000 | 1,000 | 1,000 | 0,000 | Complète |
| SMS-25 | Réponse | 0,000 | 1,000 | 0,000 | 0,000 | Partielle |
| SMS-26 | Contrôle insuffisant | 0,000 | 1,000 | — | — | — |
| SMS-27 | Réponse | 1,000 | 1,000 | 1,000 | 0,000 | Complète |

### Vérification après le correctif

La suite complète compte 297 tests réussis et trois tests facultatifs ignorés, avec 92,78 % de couverture de l’application. Ruff, le contrôle de formatage et mypy passent. Le fichier archivé `claims-ragas.json` est identique octet pour octet au résultat de la campagne `e3e82ece60b636b0` réalisée avant le correctif.
