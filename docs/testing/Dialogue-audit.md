# Audit de la génération et du classement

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

La nouvelle collecte exige le moteur Mac et le service de dialogue. Exécuter `bash scripts/run_ragas_v2.sh` sur la révision applicative `4110e6b`. Conserver les 27 questions, le même corpus, le même juge et les mêmes métriques. Le répertoire prévu est `data/cache/ragas-v2-e3e82ece60b636b0`. Après la notation, exécuter `PYTHONPATH=. python docs/testing/compare_dialogue.py data/cache/ragas-v2-e3e82ece60b636b0`. Le calcul compare les questions communes pour chaque métrique et signale les réponses perdues ou récupérées. Une nouvelle lecture indépendante est à faire sur les réponses révisées. Les scores publiés dans la fiche restent ceux de la campagne initiale.

## Contrôles locaux

La suite compte 292 réussites, trois tests facultatifs ignorés et 92,78 % de couverture de l’application. Le lint, le formatage, mypy et le contrôle des liens passent. La reproduction du filtre donne le même fichier octet pour octet. Le contrôle d’identité sur les résultats initiaux donne des écarts nuls pour les quatre métriques. Le test rejette une comparaison avec un autre juge.

## Plan du correctif après comparaison du 26 décembre

Les mesures de la révision `4110e6b` sont figées dans `2fd7538`. Sur plusieurs demandes de contrôle, les solutions figuraient dans les premiers résultats, mais la sélection finale ne conservait que les causes. Pour tester ce mécanisme, rejouer la sélection des cas avec un seul code et uniquement des causes retenues, sans relancer le modèle. Le thème du plan est une hypothèse à contrôler par reproduction des identifiants. Conserver les cinq passages déjà classés lorsque le thème indique une cause. Vérifier la présence des solutions, des sources initiales et des identifiants. Ne modifier aucune note observée.
