# Évaluation Ragas de la V2

## Protocole avant mesure

1. Vérifier la révision 171, ses 27 références métier et les 239 passages figés. Garder les trois demandes de recherche Web hors du jeu SMS. Conserver les [limites des références](../review/M4-relecture-individuelle.md).
2. Envoyer chaque question seule à l’API du profil de dialogue local dans une session distincte. Conserver le résultat final, le classement, les citations et les temps. Vérifier la persistance. Sauvegarder chaque tour séparément pour reprendre après interruption.
3. Reconstituer les passages réellement sélectionnés. Vérifier les références, les identifiants, le texte et les citations avant toute notation. Signaler explicitement toute absence de contexte, sans injecter de passages de substitution.
4. Évaluer hors ligne avec Ragas 0.2.15, Qwen2.5-3B comme juge distinct du générateur Qwen3-4B et E5 multilingue. Mesurer la précision et le rappel du contexte sur les cas métier, la fidélité et la pertinence sur les réponses produites. Conserver les abstentions dans le calcul de couverture. Afficher les dénominateurs, les valeurs absentes et la comparaison au seuil de fidélité de 0,85.
5. Vérifier les reçus et les moyennes avant mise à jour de la matrice et du rapport. Un contrôle synthétique ou un essai sur les anciens candidats ne valide pas cette campagne.

## Exécution sur le Mac

Laisser ouvert le terminal du moteur de dialogue. Si nécessaire, démarrer le profil avec `bash scripts/try_dialogue.sh` et attendre que le moteur écoute sur le port 18769. Le service API doit répondre sur le port 18000 et le port 8767 doit être libre. Le lanceur suppose que les dépendances de `requirements.m4.txt`, MLX LM 0.32.2 et les poids du juge sont en cache.

Dans un second terminal, à la racine du projet, exécuter la commande suivante.

```bash
bash scripts/run_ragas_v2.sh
```

Le lanceur utilise deux environnements Python 3.12 isolés, sans téléchargement. Il envoie les seules questions à l’API, qui crée une nouvelle session par question dans la base locale. Le juge est lancé sur la boucle locale après validation des traces et arrêté à la fin de la notation. Les passages sont en anglais et les réponses en français. Le juge est un autre modèle de la même famille que le générateur. Une vérification humaine reste utile pour les erreurs de traduction ou d’attribution.

Le répertoire de reprise `data/cache/ragas-v2-*` dépend des empreintes des données, des sources et des modèles. Relancer la même commande sur la même révision après une interruption. Ne pas lancer deux campagnes simultanément dans ce répertoire. Les fichiers `turn-*.json` conservent les tours, `blind.json` réunit les traces admises et `ragas.json` contient les mesures et leurs dénominateurs. Un tour sans contexte mesuré bloque la notation. Un score non fini est signalé comme absent et conservé. Il ne faut pas présenter une campagne incomplète comme validée.

## Contrôles préalables

La révision `a905c80` passe 274 tests, avec trois tests facultatifs ignorés et une couverture de 92,64 %. Les tests simulent une interruption, une abstention et un tour sans contexte. Le contrôle local a vérifié les entrées, la présence des poids et le chargement des composants Ragas et E5. Ces contrôles ne mesurent pas la qualité des réponses.

## Incident de collecte et plan de reprise

Sur la révision `95b496f`, les 27 tours ont été enregistrés. La conversion des traces s’est arrêtée avant la notation. Pour SMS-14, le moteur a demandé une précision sans lancer la recherche. Le protocole initial bloquait tout tour sans passage. La correction prévue avant le premier calcul est la suivante.

1. Reprendre exclusivement les fichiers enregistrés, à partir de la révision d’origine et des empreintes du jeu, du corpus et des modèles. Interdire tout nouvel appel au dialogue en reprise de notation.
2. Compter une clarification explicite sans recherche comme une question manquée. Vérifier l’absence de classement, de passages et de citations. Continuer à rejeter un diagnostic dont les preuves manquent.
3. Conserver 27 cas au dénominateur de couverture. Évaluer le contexte pour les 26 recherches et la réponse pour les 13 réponses produites. Identifier séparément le cas sans recherche. Aucune note artificielle.
4. Vérifier les 27 empreintes avant et après la conversion, tester les refus et la reprise, puis présenter les effectifs dans le rapport.
