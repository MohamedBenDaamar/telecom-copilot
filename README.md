# TelecomCopilot

Aide au diagnostic des échecs de livraison de SMS à partir de la documentation publique de Twilio. Projet fédérateur BI-AI-3. Développement individuel.

**M1 · Consultation locale** — Rechercher un code ou un symptôme parmi quatre fiches Twilio résumées en français. Ce filtre textuel sert à valider le parcours entre le navigateur et l’API. La recherche hybride et la génération de réponses seront évaluées séparément.

- [Plan de réalisation et critères de recette](docs/planning/Plan-TelecomCopilot.md)
- [Introduction du rapport](docs/report/chapters/01-cadrage.md)
- [Catalogue de 34 sources et protocole de collecte](docs/data/corpus.md)
- [Références proposées pour relecture humaine](data/benchmark_candidates.json)
- [Contrôles du cadrage](docs/testing/M0.md)

## Démarrer en local

Prérequis : Python 3.11 ou plus récent, Docker et Docker Compose v2 ou plus récent. Depuis la racine du dépôt, avec le moteur Docker actif, exécuter les commandes suivantes.

```bash
python3 scripts/init_env.py
docker compose up --build -d --wait --wait-timeout 150
docker compose ps
```

La première commande crée `.env` avec un mot de passe aléatoire et préserve tout fichier existant. En cas de configuration manuelle, renseigner les valeurs de `.env.example` dans `.env`, y compris un mot de passe non vide. Conserver ce fichier privé. Les ports hôtes sont configurables et limités à la boucle locale.

1. Ouvrir [Diagnostic SMS](http://127.0.0.1:3000). Saisir « filtre » pour retrouver 30007 puis ouvrir sa fiche Twilio.
2. Effacer la recherche, sélectionner 30003 et comparer les vérifications proposées.
3. Consulter [Swagger](http://127.0.0.1:8000/docs) et le [tableau de bord Qdrant](http://127.0.0.1:6333/dashboard). L’index de recherche sera alimenté en M2.

| Service | Accès par défaut | Fonction |
|---|---|---|
| Next.js | 127.0.0.1:3000 | Interface et lecture des états à chaque chargement |
| FastAPI | 127.0.0.1:8000 | `/health` pour le processus, `/ready` pour les deux bases, `/api/v1/examples` pour les fiches |
| PostgreSQL | 127.0.0.1:5435 | Base relationnelle persistante, réservée à l’historique |
| Qdrant | 127.0.0.1:6333 | Stockage vectoriel persistant |

Pour arrêter les services en conservant les données, exécuter `docker compose down`. Pour tester la persistance dans un projet temporaire indépendant, lancer `python3 scripts/check_storage.py`. Seuls les volumes de ce projet temporaire sont supprimés à la fin du contrôle.

## Vérifications du socle

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt pytest==8.4.1 ruff==0.12.5
ruff check .
ruff format --check .
python -m pytest -v
python scripts/check_scope.py
python scripts/check_catalog.py
```

Le [protocole de recette](docs/testing/M1.md) décrit les contrôles de panne et de reprise. Le [chapitre 2](docs/report/chapters/02-infrastructure.md) distingue les mesures du socle des objectifs de recherche.

## Parcours cible

```mermaid
flowchart TD
    A[Documentation Twilio] --> B[Découpage par section]
    B --> C[Qdrant HNSW]
    B --> D[BM25]
    E[Next.js] --> F[FastAPI]
    F --> C
    F --> D
    C --> G[Fusion RRF]
    D --> G
    G --> H[Réordonnancement de 20 à 5 extraits]
    H --> I[Génération avec citations]
    I -->|SSE| E
    I --> J[Historique PostgreSQL]
```

## Contrôle du cadrage

Depuis la racine, exécuter `python3.12 scripts/check_scope.py`. L'option `--release` exige aussi un jeu de référence relu et les preuves des critères obligatoires. Les contrôles structurels ne remplacent ni l'évaluation des réponses ni les essais de déploiement.

## Méthode de travail

Une branche par tâche. Définir les critères avant de coder, tester, documenter, vérifier les preuves et intégrer les résultats au rapport avant fusion. Conserver la configuration locale hors Git. Versionner les exemples de configuration, les scripts et les résultats reproductibles expurgés de toute donnée client.
