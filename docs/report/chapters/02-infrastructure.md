# 2. Le moteur natif et les services Docker

L’application associe une interface web et une API asynchrone à un moteur d’inférence sur le Mac. Cette séparation permet à l’API de rester disponible pendant le calcul. Elle introduit aussi une dépendance matérielle qui conditionne la reproduction de la démonstration.

## Du navigateur au modèle

| Composant | Responsabilité | Emplacement |
| --- | --- | --- |
| Next.js 14 et React | Recueillir la question, afficher les étapes, les réponses et les sources. | Docker, port 3000 |
| FastAPI et Pydantic v2 | Valider les paramètres, gérer le flux et transmettre les interruptions. | Docker, port 8000 |
| Moteur de conversation | Encoder la demande, combiner les classements et contrôler les propositions de Qwen. | Mac, port 18768 |
| Qdrant | Conserver les vecteurs et les passages associés à leurs métadonnées. | Docker, accès local sur 16333 |
| PostgreSQL | Conserver les tours terminés, les paramètres et les citations. | Réseau Docker interne |

## Deux chemins distincts

Lors de l’indexation, un conteneur ponctuel lit les fiches figées et publie une collection après vérification. Lors d’une consultation, FastAPI réserve une connexion au moteur natif. Pour un diagnostic, le moteur interroge la collection publiée, classe les passages et demande à Qwen3-4B de formuler des affirmations sourcées. Une demande de catalogue suit un chemin distinct. Les tests isolés utilisent les ports 23000 et 28000 pour préserver les installations existantes.

Ce choix exploite Metal sur Apple Silicon. Le moteur reste extérieur à Docker et doit fonctionner en même temps que les quatre services permanents. L’API distingue la vie de son propre processus de la disponibilité de toute la chaîne. Le chapitre 9 décrit l’essai de panne qui vérifie cette distinction.

> Configuration de production, docker-compose.prod.yml. Implémentation, app/api/routes/chat.py, scripts/chat_worker.py et scripts/production.py.
