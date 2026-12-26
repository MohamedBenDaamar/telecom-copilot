# twilioCopilot · Recette du 26 décembre 2026

## Périmètre et historique

Les [preuves brutes](../benchmarks/deployment-en/environment.json) concernent macOS arm64, Docker Desktop, un moteur MLX natif et les poids locaux disponibles. Les ports 23000 et 28000 évitent de toucher aux services déjà en cours. Les volumes et le projet Compose de chaque installation de test sont distincts. Aucune requête vers un compte Twilio, aucun SMS et aucune donnée client ne sont nécessaires.

| Révision ou archive | Ce qu’elle permet de vérifier |
| --- | --- |
| ab846af puis 89b3f6f, 9418f5e, 3845bb1, 6c75e46 | Sauvegarde des travaux locaux par sujet. Les commits de sauvegarde ne datent pas la rédaction initiale. |
| b8bae36 | [Résultats anglais](../benchmarks/sms-en/TelecomCopilot-SMS-Checkpoint.json) et avis conservés séparément de l’index. Le nom des fichiers désigne la version évaluée. |
| a40a790 et bb49946 | Correction du cache, essai réel et reconstruction depuis une archive Git. |
| 557f023 et 9504650 | Conservation des essais sans réponse et du contrôle de reprise. |
| 4b34339 puis f0928bc | Nouveau nom dans la conversation, l’aide et l’API, puis actualisation de la page de référence. |
| 685c103 | [Nouvelle réponse](../benchmarks/deployment-en/branded/first.json), [redémarrage](../benchmarks/deployment-en/branded/restart.json) et [contrôles logiciels](../benchmarks/deployment-en/branded/checks.txt). |

## Architecture contrôlée

- M1 à M3. Les 34 fiches sélectionnées figurent dans data/sources.csv. Le conteneur ingest prépare 239 passages. L’alias sms_current désigne la collection publiée. L’indexeur de découverte cible une autre collection. Les exemples et les références de test restent hors de cette collection. Les valeurs de segmentation et de classement sont des paramètres techniques documentés.
- M4. app/services/rag_engine.py orchestre le classement et la sélection. E5 et BM25 alimentent RRF, puis BGE reclasse au plus vingt passages. Le réglage initial en retient cinq. La sélection peut privilégier le début d’une section et répartir les extraits entre les sujets. Le moteur ne filtre pas les sections d’après une liste de titres. app/generation.py et app/inference/conversation.py contrôlent les affirmations et leur couverture. La question SMS-08 montre qu’une clarification peut précéder toute recherche.
- La revue du code de production et le test test_production_modules_never_read_benchmark_or_reference_data distinguent les réponses du banc d’essai. Les exemples de l’interface, les paramètres, les messages de repli et les contrôles de format sont définis dans le code. Aucun corrigé par numéro d’erreur n’a été trouvé dans le chemin de génération. Les définitions du catalogue proviennent des fiches.
- M5 et M6. FastAPI sait transporter des fragments provisoires. Le générateur employé ici renvoie une réponse contrôlée. Pour la comparaison mesurée, le flux contient les états, les sources, le texte final et la fin du tour. L’ancien scénario browser_chat.cjs suppose un brouillon et utilise un sélecteur ambigu. Le [contrôle de reprise](../../tests/release_check.cjs) et le [compte rendu applicatif](../benchmarks/deployment-en/application.html) ont des périmètres distincts. Ce dernier décrit aussi les erreurs simulées et les annulations.
- M7. Les [contrôles avant renommage](../benchmarks/deployment-en/checks.txt) et les [contrôles après renommage](../benchmarks/deployment-en/branded/checks.txt) mesurent 88,27 % de couverture. Trois tests dépendent de modules facultatifs ou de MLX. Le résultat de la session dépend de la préparation du code Python. Voir les mesures ci-dessous.
- M8. Les [images](../benchmarks/deployment-en/images.json) du premier déploiement distinguent la taille du backend des poids natifs. Le premier appel échouait après le chargement de BGE car le processus ne retrouvait plus Qwen. Le lanceur transmet le cache vérifié. Les 14 tests de production passent après la correction. Sans moteur, la vie de l’API reste mesurable mais le service complet est indisponible.

## Reproduction sur un poste dédié

Préparer l’archive et le moteur natif selon le [README](../../README.md). Utiliser des ports libres, des poids compatibles et un projet isolé. Prévoir Docker Compose avec prise en charge de !override, Node, Playwright et Chromium. Dans le dossier de l’archive, moteur lancé, exécuter les commandes suivantes. La variable de projet doit rester la même pendant toute la recette.

```bash
export COMPOSE_PROJECT_NAME="twilio-check-$(date +%s)"
export COMPOSE_FILE=docker-compose.prod.yml:docs/benchmarks/deployment-en/ports.yml
docker compose up -d --build --wait
curl -fsS http://127.0.0.1:28000/ready
tools_dir=$(mktemp -d)
npm install --prefix "$tools_dir" --no-audit --no-fund playwright@1.56.1
export NODE_PATH="$tools_dir/node_modules"
"$tools_dir/node_modules/.bin/playwright" install chromium
node tests/release_check.cjs first "$tools_dir/proof" SMS-13
docker compose restart frontend backend postgres qdrant
docker compose up -d --wait
node tests/release_check.cjs restart "$tools_dir/proof"
```

Le fichier local session permet de rouvrir la conversation. Ne pas le publier. Le scénario starter utilise une autre formulation et exige son propre dossier. Arrêter uniquement la pile de test avec `docker compose stop` puis le moteur de cette installation. Ne pas réindexer la collection de travail pour rejouer cette expérience.

## Résultats et limites

Le [bouton de comparaison](../benchmarks/deployment-en/starter.json) a donné deux abstentions sur la première pile de production. La question SMS-13 a abouti en 62,14 s, puis en 56,70 s dans une autre installation après renommage. Aucun gain causal ne peut être attribué au changement de nom. Le bouton avait aussi abouti sur une installation applicative distincte en 65,07 s.

Avant renommage, comparer [premier tour](../benchmarks/deployment-en/first.json), [redémarrage](../benchmarks/deployment-en/restart.json), [recréation](../benchmarks/deployment-en/recreate.json), [réindexation isolée](../benchmarks/deployment-en/reindex.json) et [reconstruction](../benchmarks/deployment-en/archive.json). Le dernier contrôle emploie le mode de relecture recreate avec le code de l’archive bb49946. Après renommage, seul le redémarrage a été rejoué. Dans chaque série, l’empreinte du tour est stable, les cinq citations restent accessibles et les 239 contenus et identifiants correspondent. Les empreintes excluent les vecteurs. Les deux conversations distinctes possèdent des identifiants différents.

La recette ne démontre ni une installation sans cache, ni un déploiement public, ni une réussite systématique. Les 27 réponses anglaises ne sont pas régénérées pendant ce contrôle. La pile de développement sur 13000 et 18000 indiquait un moteur indisponible lors de l’observation. Elle n’a pas été modifiée.

## Contrôle de durée M7 sur la branche publiée

Le [contrôle initial](https://github.com/MohamedBenDaamar/telecom-copilot/actions/runs/51911001891/job/160496045078) sur b77078c a échoué au seuil strict de trois secondes avec 3,470 s. La modification 5c5d8d7 prépare les modules avec `python -m compileall -q app scripts` avant Pytest. La sélection, les assertions, la couverture globale et le contrôle JUnit sont inchangés. Le [contrôle suivant](https://github.com/MohamedBenDaamar/telecom-copilot/actions/runs/51911233540/job/160496766113) a réussi en 2,481 s. La [répétition sur 2987da1](https://github.com/MohamedBenDaamar/telecom-copilot/actions/runs/51911463894/job/160497498637) a pris 3,264 s. La précompilation ne garantit donc pas le respect du seuil. Les [extraits des journaux](../benchmarks/deployment-en/ci-python.txt) confirment 334 réussites, trois tests ignorés et 88,27 % de couverture dans les trois cas.

Sur Mac, trois extractions neuves de 5c5d8d7 ont donné 2,93 s, 2,71 s et 2,69 s dans Pytest. Les durées de [préparation et exécution cumulées](../benchmarks/deployment-en/python-clean.txt) sont de 3,800 s, 3,569 s et 3,529 s. Le critère M7-01 porte sur la durée de la session. Il ne démontre pas un délai de bout en bout sous trois secondes. Ces exécutions de branche ne remplacent pas les contrôles sur demande de fusion et sur main.
