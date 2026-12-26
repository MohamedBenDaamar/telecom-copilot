# twilioCopilot | Plan de réalisation individuel

**Objectif prioritaire** — Un technicien demande « Quelle différence entre 30003 et 30007 et que dois-je vérifier dans chaque cas ? ». La progression est visible avant la publication du texte contrôlé, distingue les deux diagnostics et permet d'ouvrir les deux passages justificatifs. L'interface affiche les temps mesurés et permet d'interrompre la génération.

Le périmètre porte sur les SMS sortants Twilio. Quatre fiches servent de point de départ. Élargir aux incidents voisins jusqu'à disposer d'au moins 20 passages distincts et utiles pour la comparaison des rangs. Compter les documents et les passages réellement indexés. Aucun accès aux comptes clients, aucun envoi de SMS.

## Budget de temps

Fenêtre annoncée inférieure à 24 h. Les durées ci-dessous sont des plafonds de travail pour un scénario de 16 h disponibles. L'heure de passage reste inconnue. Réserver les deux dernières heures avant le passage pour la répétition et les exports. Sous forte contrainte, réduire le nombre de fournisseurs et les finitions. Signaler tout critère incomplet.

| Temps cumulé | Jalons | Résultat à vérifier avant de poursuivre |
|---|---|---|
| 0–1 h | M0, M1 | Cadrage, environnement, accès Docker, disponibilité du modèle et vérification des sources. Lancer les téléchargements nécessaires au plus tôt. |
| 1–4 h | M2, M3 | Ingestion, index lexical et dense. Afficher pour chaque question les rangs avant et après fusion puis réordonnancement. |
| 4–7 h | M4, M5, M6 | Première réponse réelle dans le navigateur. Deux citations, bouton d'arrêt et historique. Tester chaque module pendant sa réalisation. |
| 7–10 h | M2–M4 | Comparer les découpages puis les modes de recherche. Lancer les mesures sur les références relues. Conserver aussi les échecs. |
| 10–12 h | M7 | Mesurer la couverture et la durée. Vérifier la CI et documenter ses résultats. |
| 12–14 h | M8 | Reconstruire la pile de production et refaire la démonstration sur les conteneurs. Geler les fonctionnalités. |
| 14–16 h | M9 | Consolider les chapitres déjà rédigés, exporter les PDF, répéter 10 + 10 + 10 min et contrôler les fichiers. |

**Si le premier parcours échoue à 7 h**, arrêter toute extension du corpus. Isoler la première rupture avec la recherche en console, le flux HTTP puis le navigateur. Si Docker reste inaccessible, avancer sur les tests isolés et conserver un statut bloqué pour le déploiement. Ne jamais présenter une réponse simulée comme un résultat mesuré.

## Backlog MoSCoW

- **Must** — Tous les critères obligatoires du tableau. Les contrôles de qualité et les chapitres du rapport font partie de chaque tâche.
- **Should** — Précharger les modèles, préparer une question de secours et conserver des captures du dernier essai réussi.
- **Could** — Manifests Kubernetes après validation du parcours local. Le syllabus cite Kubernetes, la séance 7 et la grille le classent en option d'excellence.
- **Won't** — Authentification, espace administrateur, intégration aux comptes réels, eSIM, agents autonomes et second fournisseur en production. La comparaison M4 autorise un fournisseur hébergé sur preuves figées et un juge indépendant après accord explicite.

## Registre de recette

Chaque ligne associe un contrôle à une preuve et à un chapitre. Remplacer le libellé de preuve par un chemin relatif au dépôt quand le résultat est disponible. États admis : OUVERT, BLOQUÉ, VALIDÉ ou OPTION. Un résultat technique doit être lié à une exécution identifiable et intégré au rapport.

| ID | Séance | Contrôle | Preuve | Chapitre | État |
|---|---|---|---|---|---|
| M0-01 | S1 | Persona, données, risques, architecture, calendrier, priorités et critères explicités | docs/testing/M0.md | 01 | VALIDÉ |
| M1-01 | S1 | Dépôt GitHub accessible, README avec architecture, exemples de configuration sans secrets, échantillon traçable dans data/raw/ | docs/testing/M1.md | 02 | VALIDÉ |
| M1-02 | S2 | Qdrant et PostgreSQL persistants et sains sous Compose, redémarrage vérifié | docs/testing/M1.md | 02 | VALIDÉ |
| M2-01 | S2 | Indexer le corpus complet par lots de 64 avec doc_id, source, page ou section, catégorie, contenu, identifiant stable et recherche filtrée Top 5 | docs/testing/M2.md | 03 | VALIDÉ |
| M2-02 | S2 | Comparer deux tailles sur les mêmes 10 questions. Fixer modèle, unité de découpage, chevauchement et méthode de calcul | docs/testing/M2.md | 03 | VALIDÉ |
| M3-01 | S3 | Exécuter en parallèle Qdrant cosinus HNSW et BM25, fusion RRF k=60 par identifiant, puis BAAI/bge-reranker-base sur les 20 premiers vers 5 | docs/benchmarks/m3.json | 04 | VALIDÉ |
| M4-01 | S3 | Conserver 15 triplets minimum relus humainement dans data/benchmark_golden.json, sans indexer les questions ni les réponses | data/benchmark_golden.json | 05 | VALIDÉ |
| M4-02 | S3 | Mesurer avec Ragas fidélité, pertinence de la réponse, précision et rappel du contexte. Viser une fidélité de 0,85. Décomposer la latence et comparer au repère de 800 ms en indiquant le périmètre | [Campagnes françaises](../testing/Dialogue-audit.md) et [série anglaise, fidélité 0,562 sur 26](../../fiche_evaluation_ia.md) | 05 | OUVERT |
| M4-03 | S3 | Générer des réponses appuyées sur les extraits et s'abstenir si la réponse manque. Comparer recherche dense seule et hybride avec puis sans réordonnancement | [Revue des 120 essais et sélection de preuves M8](../testing/M4-evaluation.md), [comparaison ciblée](../testing/Citations-multiples.md), évaluation finale en attente | 05 | OUVERT |
| M5-01 | S4 | Python 3.11+, FastAPI async, Pydantic v2, UUID, filtres, bornes du prompt et de top_k, erreurs 422 et 500 gérées | docs/testing/M5.md | 06 | VALIDÉ |
| M5-02 | S4 | POST /api/v1/chat/stream via sse-starlette, status → sources → token → done, annulation et absence de blocage de la boucle | docs/testing/M5.md | 06 | VALIDÉ |
| M5-03 | S4 | SQLAlchemy 2 async et asyncpg enregistrent session, question, réponse et identifiants cités dans PostgreSQL | docs/testing/M5.md | 06 | VALIDÉ |
| M6-01 | S5 | Next.js 14, React, Tailwind et fetch-event-source. Historique, progression, citations ouvrant nom, section, extrait exact et score normalisé | docs/testing/M6.md | 07 | VALIDÉ |
| M6-02 | S5 | Stop via AbortController coupe aussi le traitement serveur. Afficher délai du premier jeton, temps total et score moyen | docs/testing/M6.md | 07 | VALIDÉ |
| M7-01 | S6 | Pytest async isolé avec mocks, 422, top_k de 1 à 20, RRF et événements SSE. Tous les tests passent en moins de 3 s, couverture minimale de 80 %, aucun appel payant | docs/testing/Production-EN.md | 08 | OUVERT |
| M7-02 | S6 | Ruff, format, mypy et Pytest dans GitHub Actions. Exécution réussie sur PR et main | [CI historique](../testing/M7.md) et [contrôles actuels](../testing/Production-EN.md) | 08 | OUVERT |
| M8-01 | S7 | Images multi-étapes, UID 10001, image backend cible sous 350 Mo. Mesurer séparément les poids des modèles | docs/testing/Production-EN.md | 09 | VALIDÉ |
| M8-02 | S7 | docker compose -f docker-compose.prod.yml up --build -d depuis un état vierge, contrôles de santé, interface 3000, API 8000 et parcours complet | docs/testing/Production-EN.md | 09 | VALIDÉ |
| M8-03 | S7 | Deployment, Services, Ingress et HPA Kubernetes si le temps le permet | Manifests et contrôle du cluster | 09 | OPTION |
| M9-01 | S7 | Soutenance chronométrée, deux erreurs comparées, citation, arrêt, tests en direct, CI, limites et compromis | [Support et scénario](../defense/Guide.md), répétition chronométrée attendue | 10 | OUVERT |
| M9-02 | S7 | Vérifier que le dépôt partagé, le rapport PDF et les diapositives sont lisibles et prêts pour le portail | [Contrôles locaux des deux PDF](../testing/M9.md), accès du jury et remise à vérifier | 10 | OUVERT |

Les cases M8 incluent les essais sur les ports standards de la [recette initiale](../testing/M8.md). Le contrôle du 26 décembre a utilisé 23000 et 28000 avec des volumes neufs et des caches disponibles. La session Pytest de 5c5d8d7 passe sous trois secondes avec précompilation. Une répétition sur 2987da1 dépasse de nouveau le seuil. La préparation et le lancement portent le total local au-delà de trois secondes. La demande de fusion et main restent à vérifier.

## Mesures et évaluation

Mesurer pour chaque question la fraction des documents attendus retrouvés dans les cinq premiers passages, après déduplication par document. Calculer la moyenne par question. Pour les comparaisons de découpage, tester 256 et 512 caractères avec chevauchement de 64, en conservant les titres. Vérifier les différences sur les textes réels avant de conclure. Séparer la recherche, le réordonnancement, le premier jeton et la fin de génération. Préciser le matériel, le modèle, le nombre d'essais, les échecs et l'état du cache.

## Soutenance et remise

La note se répartit entre les audits S1–S6 (30 %), la soutenance (40 %) et le dépôt avec le rapport (30 %). La soutenance attribue 10 points à l'architecture et aux mesures, 10 à la démonstration, 8 à la qualité et à la CI, 6 au déploiement et 6 à l'oral.

- **Exposé de 10 min** — incident, corpus, architecture, compromis précision et latence, mesures et limites.
- **Démonstration de 10 min** — comparer 30003 et 30007, ouvrir les deux citations, interrompre une seconde question, montrer les tests et la CI.
- **Questions de 10 min** — justifier la fusion des rangs, le coût du réordonnancement, le comportement en panne et la concurrence.
- **Avant minuit le jour de S7** — déposer le lien GitHub accessible, le rapport individuel Rapport_Projet_AI_BD_BI_Mohamed_Ben_Daamar.pdf et le PDF de présentation. Aucun envoi automatique.

Références pédagogiques — Guide étudiant, syllabus du projet, grille du jury et consignes de la séance 7.
