# Une phrase peut citer plusieurs passages

Le 26 décembre 2026, seul le bouton **Compare two codes** a été rejoué. La question exacte était « How do errors 30003 and 30007 differ, and what should I check for each one? ». Chaque essai dans Chromium a démarré sans historique, avec cinq passages et sans filtre. Le moteur local utilise Qwen3-4B Instruct. Les services web et les bases existants de d212350 sont restés en place. Seul le processus de conversation a été remplacé.

## Défaut reproduit

Le [premier tour](../benchmarks/multi-source/before.json) a retrouvé les deux descriptions et les deux solutions parmi cinq extraits. Le statut enregistré était empty_generation. Dans un rejeu isolé sur les mêmes extraits, Qwen a réuni les deux codes sous une seule référence. L’ancienne conversion du résultat en phrases citées a alors renvoyé une chaîne vide. La mention « Insufficient evidence » ne distinguait pas cet échec d’une absence de documentation.

## Correction et contrôles

Le format accepte une liste d’identifiants explicites par phrase ainsi que l’ancien format à une seule référence. Le serveur refuse les identifiants absents, inconnus ou dupliqués. Pour une comparaison, les codes cités et les codes nommés doivent correspondre. Le modèle juge ensuite la phrase entière sur les seuls passages cités et contrôle la couverture de la question. Une tentative de correction est permise. Le moteur ne déduit jamais un identifiant du seul rang dans les résultats.

Les quatre nouveaux cas qui échouaient avant correction ont été vérifiés avec les autres tests ciblés. Ils couvrent la correction d’une référence manquante, le refus d’une phrase non justifiée, le refus d’une réponse incomplète et deux passages sur le même sujet. Les 95 tests ciblés ont réussi avec les verdicts simulés. Ruff et mypy ont également réussi.

```bash
python -m pytest -q tests/test_source_binding.py tests/test_generation.py tests/test_semantic_diagnosis.py tests/test_pipeline.py
node tests/release_check.cjs first "$nouveau_dossier" starter
```

Le scénario navigateur nécessite les ports de la [recette locale](Production-EN.md), Playwright, Chromium et un chemin de sortie encore inexistant. Il ne transmet aucune référence attendue au modèle.

Le [premier correctif 0d7ad54](../benchmarks/multi-source/attempt-0d7ad54.json) a encore donné wrong_citation_mapping. Le rejeu a montré des références pour un seul sujet. Les essais locaux du format ont aussi produit des sorties JSON invalides. La version 287e16c demande d’écrire la phrase avant ses références. En cas de code sans appui, elle fournit à la nouvelle tentative les identifiants candidats pour le sujet manquant, sans valider le contenu à sa place.

## Résultat du moteur 287e16c

La [réponse enregistrée](../benchmarks/multi-source/first.json) et la [capture Chromium](../benchmarks/multi-source/first.png) montrent une seule requête dans cette session, 36,45 s avant le premier texte et 36,46 s au total. Les cinq passages de la [sélection finale](../benchmarks/multi-source/after-selection.json) ont les mêmes identifiants dans le même ordre que dans le premier tour. Le test a ouvert les quatre références distinctes, comparé le contenu avec Qdrant et contrôlé les adresses Twilio. La première phrase utilise C1 et C2, la deuxième C3, la dernière C2 et C5.

Le texte donne trop de certitude au motif du filtrage. La fiche 30007 présente une infraction comme un motif possible. Le contrôle des citations a réussi sur cette question. Le contrôle sémantique peut encore accepter une conclusion trop affirmative. Les résultats sur 27 cas et les temps de CI antérieurs ne sont pas recalculés.
