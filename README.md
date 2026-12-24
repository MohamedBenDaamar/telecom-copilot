# TelecomCopilot

Aide au diagnostic des échecs de livraison de SMS à partir de la documentation publique de Twilio. Projet fédérateur BI-AI-3. Développement individuel.

**État initial** — Cadrage et jeu de questions préparatoire. Le logiciel et ses performances restent à valider.

- [Plan de réalisation et critères de recette](docs/planning/Plan-TelecomCopilot.md)
- [Introduction du rapport](docs/report/chapters/01-cadrage.md)
- [Catalogue de 34 sources et protocole de collecte](docs/data/corpus.md)
- [Références proposées pour relecture humaine](data/benchmark_candidates.json)
- [Contrôles du cadrage](docs/testing/M0.md)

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
