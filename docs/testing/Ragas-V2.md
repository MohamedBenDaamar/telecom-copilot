# Évaluation Ragas de la V2

## Protocole avant mesure

1. Vérifier la révision 171, ses 27 références métier et les 239 passages figés. Garder les trois demandes de recherche Web hors du jeu SMS. Conserver les [limites des références](../review/M4-relecture-individuelle.md).
2. Envoyer chaque question seule à l’API du profil de dialogue local dans une session distincte. Conserver le résultat final, le classement, les citations et les temps. Vérifier la persistance. Sauvegarder chaque tour séparément pour reprendre après interruption.
3. Reconstituer les passages réellement sélectionnés. Vérifier les références, les identifiants, le texte et les citations avant toute notation. Signaler explicitement toute absence de contexte, sans injecter de passages de substitution.
4. Évaluer hors ligne avec Ragas 0.2.15, Qwen2.5-3B comme juge distinct du générateur Qwen3-4B et E5 multilingue. Mesurer la précision et le rappel du contexte sur les cas métier, la fidélité et la pertinence sur les réponses produites. Conserver les abstentions dans le calcul de couverture. Afficher les dénominateurs, les valeurs absentes et la comparaison au seuil de fidélité de 0,85.
5. Vérifier les reçus et les moyennes avant mise à jour de la matrice et du rapport. Un contrôle synthétique ou un essai sur les anciens candidats ne valide pas cette campagne.

## Reprise de la campagne du 25 décembre

Pour noter uniquement les 27 tours conservés sur le Mac, exécuter la commande suivante à la racine du projet.

```bash
bash scripts/run_ragas_v2.sh --score-only 95b496f
```

La révision indiquée identifie les sources de la collecte. La notation utilise le correctif `52596f4`. Les empreintes désignent le dossier d’origine. Si un tour manque, la commande s’arrête sans appeler le service de conversation. Ajouter `--check-inputs` pour s’arrêter avant le lancement du juge.

## Nouvelle collecte sur le Mac

Laisser ouvert le terminal du moteur de dialogue. Si nécessaire, démarrer le profil avec `bash scripts/try_dialogue.sh` et attendre que le moteur écoute sur le port 18769. Le service API doit répondre sur le port 18000 et le port 8767 doit être libre. Le lanceur suppose que les dépendances de `requirements.m4.txt`, MLX LM 0.32.2 et les poids du juge sont en cache.

Dans un second terminal, à la racine du projet, exécuter la commande suivante.

```bash
bash scripts/run_ragas_v2.sh
```

Le lanceur utilise deux environnements Python 3.12 isolés, sans téléchargement. Il envoie les seules questions à l’API, qui crée une nouvelle session par question dans la base locale. Le juge est lancé sur la boucle locale après validation des traces et arrêté à la fin de la notation. Les passages sont en anglais et les réponses en français. Le juge est un autre modèle de la même famille que le générateur. Une vérification humaine reste utile pour les erreurs de traduction ou d’attribution.

Le répertoire de reprise `data/cache/ragas-v2-*` dépend des empreintes des données, des sources et des modèles. Relancer la même commande sur la même révision après une interruption. Ne pas lancer deux campagnes simultanément dans ce répertoire. Les fichiers `turn-*.json` conservent les tours, `blind.json` réunit les traces admises et `ragas.json` contient les mesures et leurs dénominateurs. Un diagnostic sans contexte mesuré bloque la notation. Seule une clarification explicite sans recherche ni citation peut être comptée comme un échec sans entrer dans les métriques de contexte. Un score non fini est signalé comme absent et conservé. Il ne faut pas présenter une campagne incomplète comme validée.

## Contrôles préalables

La révision `a905c80` passe 274 tests, avec trois tests facultatifs ignorés et une couverture de 92,64 %. Les tests simulent une interruption, une abstention et un tour sans contexte. Le contrôle local a vérifié les entrées, la présence des poids et le chargement des composants Ragas et E5. Ces contrôles ne mesurent pas la qualité des réponses.

## Incident de collecte et plan de reprise

Sur la révision `95b496f`, les 27 tours ont été enregistrés. La conversion des traces s’est arrêtée avant la notation. Pour SMS-14, le moteur a demandé une précision sans lancer la recherche. Le protocole initial bloquait tout tour sans passage. La correction prévue avant le premier calcul est la suivante.

1. Reprendre exclusivement les fichiers enregistrés, à partir de la révision d’origine et des empreintes du jeu, du corpus et des modèles. Interdire tout nouvel appel au dialogue en reprise de notation.
2. Compter une clarification explicite sans recherche comme une question manquée. Vérifier l’absence de classement, de passages et de citations. Continuer à rejeter un diagnostic dont les preuves manquent.
3. Conserver 27 cas au dénominateur de couverture. Évaluer le contexte pour les 26 recherches et la réponse pour les 13 réponses produites. Identifier séparément le cas sans recherche. Aucune note artificielle.
4. Vérifier les 27 empreintes avant et après la conversion, tester les refus et la reprise, puis présenter les effectifs dans le rapport.


## Résultats de la reprise avant notation

Les 27 empreintes des fichiers de tours sont inchangées après la conversion. Les 27 sessions et les 27 identifiants de requête sont distincts. La [trace de la campagne](../benchmarks/v2-reviewed-blind.json) écarte ces identifiants et conserve les passages sélectionnés, les réponses, les citations et les temps.

| Observation | Mesure |
|---|---:|
| Couverture des réponses | 13/27 (48,1 %) |
| Abstentions | 13/27 |
| Clarification sans recherche | 1/27 (SMS-14) |
| Recherches avec passages | 26/27 |
| Passages retenus, répétitions comprises | 124 |
| Citations associées aux réponses | 21 |

Neuf abstentions portent le motif `missing_citation`, trois `unsupported_claim` et une `generator_abstained`. Le lien entre chaque citation et le passage a été contrôlé. Ce contrôle ne mesure pas la fidélité sémantique.

Sur les 27 tours, les médianes sont de 9,14 s pour la planification, 5,29 s pour la recherche avec reclassement, 7,96 s pour la génération et 0,83 s pour la validation. Le premier fragment public arrive à 16,47 s et le total médian atteint 28,15 s, au-dessus du repère de 800 ms. Les médianes des étapes ne s’additionnent pas.

Le contrôle des entrées Ragas passe avec les 27 références relues. La suite locale compte 276 réussites, trois tests facultatifs ignorés et 92,64 % de couverture. Ruff et mypy passent également. Les mesures définitives suivent.

Empreinte SHA-256 de la trace consolidée `09701d4df6e3ad509825689bfba8d4ec57f3db64f17a8b72e08b70c4220a0506`.

## Résultats du juge local

Une seule campagne de notation sur les [27 tours](../benchmarks/v2-reviewed-blind.json) a produit les [résultats détaillés](../benchmarks/v2-reviewed-ragas.json). La reprise a relu les réponses sur disque sans réinterroger le moteur. Les 39 fichiers intermédiaires correspondent à 26 paires de mesures de contexte et 13 paires de mesures de réponse. Les 78 valeurs sont finies. Après ajout des deux tests sur les reçus, 278 tests passent et trois sont ignorés. La couverture est de 92,64 %. Le [test de contrôle](../../tests/test_ragas_receipt.py) recalcule les moyennes, contrôle les populations et vérifie l’empreinte des traces.

| Indicateur | Population | Résultat V2 |
|---|---|---:|
| Fidélité | 13 réponses | 0,519 |
| Pertinence de la réponse | 13 réponses | 0,188 |
| Précision du contexte | 26 recherches | 0,335 |
| Rappel du contexte | 26 recherches | 0,879 |
| Couverture | 13 réponses sur 27 questions | 48,1 % |
| Refus corrects | Aucun contrôle négatif dans ce jeu | Non mesuré |

La fidélité reste sous la cible de 0,85. Les 13 abstentions et la demande de clarification comptent parmi les 14 échecs de couverture. Un score de fidélité de 0,519 ne signifie pas que 51,9 % des questions ont reçu une réponse correcte.

Le juge reçoit les passages sélectionnés, y compris ceux qui ne sont pas cités. Le rappel compare les passages à la référence humaine. La précision tient compte du rang des passages utiles. Une bonne couverture des informations de référence peut donc coexister avec des passages peu utiles en tête de liste.

### Limites d’interprétation

- SMS-09 obtient 1 en fidélité et 0 en pertinence. Le système explique la signification du code 30006, mais la question demande où surveiller les incidents. La réponse omet cette information et contient une erreur de français.
- SMS-01 obtient également 1 et 0, alors que la réponse explique directement le code 30003 à partir de C5. Dix réponses sur treize obtiennent 0 en pertinence. Ragas 0.2.15 génère trois questions inverses et peut annuler la similarité si le juge signale une réponse évasive. Les sorties intermédiaires du juge ne permettent pas de déterminer ici la cause de chaque zéro. Les notes originales sont conservées.
- Le petit échantillon, les extraits anglais face aux réponses françaises et les incohérences de certaines références limitent la portée de ces mesures. La campagne porte sur la V2 seule. Les configurations historiques ne sont pas comparables sur ce jeu sans nouvelle collecte.

### Détail par question

Un tiret indique une mesure hors population. Les résultats s’affichent à trois décimales. Les moyennes utilisent les valeurs non arrondies.

| Cas | Décision | Précision | Rappel | Fidélité | Pertinence |
|---|---|---:|---:|---:|---:|
| SMS-01 | Réponse | 0,700 | 1,000 | 1,000 | 0,000 |
| SMS-02 | Affirmation non étayée | 0,000 | 1,000 | — | — |
| SMS-03 | Citation absente | 0,000 | 1,000 | — | — |
| SMS-04 | Réponse | 0,000 | 1,000 | 0,000 | 0,000 |
| SMS-05 | Citation absente | 1,000 | 1,000 | — | — |
| SMS-06 | Citation absente | 0,000 | 1,000 | — | — |
| SMS-07 | Citation absente | 0,325 | 0,167 | — | — |
| SMS-08 | Abstention du modèle | 0,000 | 0,200 | — | — |
| SMS-09 | Réponse | 0,000 | 1,000 | 1,000 | 0,000 |
| SMS-10 | Réponse | 0,887 | 1,000 | 1,000 | 0,000 |
| SMS-11 | Citation absente | 0,200 | 1,000 | — | — |
| SMS-12 | Citation absente | 0,000 | 1,000 | — | — |
| SMS-13 | Réponse | 0,000 | 1,000 | 1,000 | 0,855 |
| SMS-14 | Clarification | — | — | — | — |
| SMS-15 | Réponse | 0,000 | 0,000 | 0,000 | 0,792 |
| SMS-16 | Réponse | 0,000 | 1,000 | 0,000 | 0,000 |
| SMS-17 | Citation absente | 0,887 | 1,000 | — | — |
| SMS-18 | Citation absente | 1,000 | 1,000 | — | — |
| SMS-19 | Réponse | 1,000 | 1,000 | 0,250 | 0,000 |
| SMS-20 | Réponse | 0,700 | 1,000 | 0,500 | 0,794 |
| SMS-21 | Citation absente | 0,000 | 1,000 | — | — |
| SMS-22 | Affirmation non étayée | 0,000 | 0,500 | — | — |
| SMS-23 | Réponse | 0,000 | 1,000 | 0,000 | 0,000 |
| SMS-24 | Réponse | 1,000 | 1,000 | 1,000 | 0,000 |
| SMS-25 | Réponse | 0,000 | 1,000 | 0,000 | 0,000 |
| SMS-26 | Affirmation non étayée | 0,000 | 1,000 | — | — |
| SMS-27 | Réponse | 1,000 | 1,000 | 1,000 | 0,000 |
