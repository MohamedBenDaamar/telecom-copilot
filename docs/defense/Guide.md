# Soutenance de twilioCopilot

[Texte à prononcer](Discours.md) · [Version imprimable](../../output/pdf/Discours_twilioCopilot.pdf) · [Diapositives avec notes](twilioCopilot.pptx) · [Diapositives PDF](../../output/pdf/Soutenance_twilioCopilot.pdf) · [Rapport](../report/Rapport.md)

[Discours court de deux minutes](Discours-court.md) · [Fiche à imprimer sur une page](../../output/pdf/Discours_court_twilioCopilot.pdf)

[Discours de cinq minutes sur l’architecture](Discours-architecture.md) · [Version imprimable sur deux pages](../../output/pdf/Discours_5min_twilioCopilot.pdf)

## Exposé de dix minutes

Les durées sont des repères de répétition. Les dix parties du discours suivent les dix diapositives. Tester le débit à voix haute et noter le temps réel. La note de fidélité sur les 26 réponses notées, la comparaison sur 21 cas communs et la décision du relecteur mesurent trois choses différentes.

## Démonstration de dix minutes

Préparer le Mac et les poids selon le [README](../../README.md). Vérifier /ready, le nom de la branche et la révision avec `git status -sb` puis `git log -1`. Ouvrir le [contrôle de déploiement](../testing/Production-EN.md), GitHub Actions sur la révision présentée et les captures avant de commencer. Ne présenter aucune donnée client.

1. **0 à 2 min.** Montrer les 34 fiches. Dans une nouvelle session, cliquer sur Compare two codes et envoyer la [question vérifiée](../testing/Citations-multiples.md) avec les cinq passages par défaut.
2. **2 à 4 min.** Pendant la génération, montrer les services et expliquer le rôle des deux bases. Ouvrir le passage sur le signal et celui sur la conformité. Les identifiants peuvent changer. Lire les extraits avant de les interpréter.
3. **4 à 6 min.** Actualiser, retrouver le tour puis démarrer une seconde question. Appuyer sur Stop pendant le calcul et vérifier après actualisation que le tour interrompu n’a pas été ajouté.
4. **6 à 8 min.** Exécuter `python3.12 scripts/check_catalog.py` puis `python3.12 scripts/check_scope.py`. Dans l’environnement des dépendances de développement, exécuter `python -m compileall -q app scripts` puis `python -m pytest -q --cov=app`. Montrer le temps, la couverture et les tests ignorés, puis l’état de la CI correspondant à la révision.
5. **8 à 10 min.** Pour la reprise, distinguer la campagne antérieure SMS-13 de la comparaison affichée. Comparer le [premier tour](../benchmarks/deployment-en/branded/first.json) et la [relecture après redémarrage](../benchmarks/deployment-en/branded/restart.json). Expliquer pourquoi l’historique est identique malgré l’absence de nouvelle requête.

Si le moteur s’abstient ou reste indisponible, annoncer le résultat observé, puis montrer la [capture datée](../benchmarks/multi-source/first.png) comme archive. La suggestion Compare two codes a connu deux abstentions dans une installation isolée. Un essai sur le moteur 287e16c a ensuite abouti avec quatre citations. Aucun succès n’est garanti.

## Questions du jury pendant dix minutes

- **Pourquoi deux méthodes de recherche ?** BM25 exploite les codes et les mots exacts. E5 rapproche des formulations différentes. RRF combine leurs rangs sans supposer que les scores sont sur la même échelle.
- **Pourquoi conserver BGE ?** Sur les dix cas historiques, le premier résultat s’améliore et le rappel recule. La sélection actuelle équilibre les sujets. Son effet sur de nouvelles questions reste à mesurer.
- **Les réponses sont-elles écrites à l’avance ?** Les suggestions, les limites et les textes de repli existent dans le code. Les diagnostics utilisent les passages et le modèle. Les références servent à la comparaison après génération.
- **Pourquoi le juge et la relecture divergent-ils ?** L’utilité, la présence d’un passage et l’appui de chaque affirmation sont distincts. SMS-24 montre une erreur d’interprétation acceptée par le juge.
- **Que se passe-t-il en cas de panne ?** Sans moteur, /health répond 200 et /ready répond 503. La reprise de l’historique ne garantit pas le succès d’une nouvelle génération.
- **Et en cas de concurrence ?** Sur une même session occupée, l’API a rejeté la seconde demande et la suppression avec HTTP 409. La recette n’est pas un test de charge multi-utilisateur.
