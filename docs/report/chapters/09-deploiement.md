# 9. Reproduire le déploiement et vérifier la reprise

Le déploiement associe Docker Desktop et un moteur MLX sur Mac Apple Silicon. La recette utilise deux volumes neufs, un projet Compose distinct et des poids déjà disponibles. Les cinq images exécutent leur service sous l’utilisateur 10001. Docker affiche 278 Mo pour le backend, sous la cible de 350 Mo. Les poids restent sur le Mac.

## Un contrôle de santé positif peut masquer une panne

Le premier démarrage a pris environ 40 secondes pour la construction puis 29 secondes pour les services, avec les caches disponibles. Le contrôle initial des modèles a réussi. La première demande a pourtant échoué. Après le chargement de BGE, le processus de conversation cherchait Qwen dans un autre répertoire. Aucun tour n’a été enregistré.

Le correctif a40a790 transmet au nouveau processus le cache vérifié au démarrage. Un test reproduit l’échec avant le correctif. Les 14 tests de production passent ensuite. Lorsque le moteur est arrêté, /health répond 200 tandis que /ready répond 503.

## La même conversation après chaque opération

| Opération | Historique PostgreSQL | 239 passages Qdrant |
| --- | --- | --- |
| Redémarrage des quatre services | Identique | Identiques |
| Recréation sur les mêmes volumes | Identique | Identiques |
| Réindexation isolée | Identique | Identiques |
| Reconstruction depuis bb49946 | Identique | Identiques |

Chaque lecture a retrouvé la réponse SMS-13 et ses cinq citations sans envoyer de nouvelle question. Les empreintes portent sur le tour complet et sur les identifiants et contenus des passages. Elles ne comparent pas les vecteurs numériques. La pile de développement sur 13000 et 18000 a signalé son moteur indisponible. Elle est restée inchangée.

Après le changement de nom en 4b34339, un nouvel essai SMS-13 a pris 56,70 s, avec cinq citations. Au redémarrage, les deux empreintes sont restées identiques. Le dossier branded conserve cette seconde série séparément.

> Preuves dans docs/benchmarks/deployment-en, fichiers first, restart, recreate, reindex et archive au format JSON. Images Docker, images.json. Protocole, docs/testing/Production-EN.md.
